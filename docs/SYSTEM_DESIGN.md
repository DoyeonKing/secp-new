# SECP 智能巡检系统 · 重建设计（多地点 · 定时巡检 · 多车）

> 版本：v2.0 · 2026-08-19
> 性质：**全新重建**，替换旧导航域，不迁移旧数据
> 目标：设置 N 个巡检地点 → 组成路线 → 绑定机器人 + cron 定时 → 自动生成任务执行；支持多车独立调度
> 前身：本文件 v1.0 已作废；导航 API 逐字段合同的详细说明见 `frontend/mobile/lib/features/inspection_map/BACKEND_NAVIGATION_INTEGRATION_PLAN.md`（仅作为历史参考，本文件是唯一现行设计）

---

## 0. 目标与范围

### 0.1 三个核心需求 → 设计落点

| 需求 | 落点 |
| --- | --- |
| 设定很多巡检地点 | `inspection_point`（全局命名地点，可复用）+ `inspection_route` / `inspection_route_point`（有序组合，坐标快照） |
| 定时开始巡检 | `inspection_plan`（cron + 机器人 + 路线）+ 调度器定时触发生成任务实例 |
| 多车 | `robot` 表（多车注册）+ 每车独立计划 + 每车单任务锁（车队无全局锁） |

### 0.2 现状核对（修正后的事实，与仓库一致）

| 项 | 事实 |
| --- | --- |
| 后端导航域 | **已存在**：`api/navigation`（NavigationTaskController/Service + RobotNavigationTask/RobotStatus）+ `api/control`（RobotControlController/Service + HttpRobotGatewayClient 等）+ `api/entertainment/RobotCommandLog`，本方案决定**删除重建** |
| 旧表 | `robot_navigation_task` / `robot_status` / `robot_command_log` 已在 `table_initial_merged_v15.sql` 中，一并删除 |
| 迁移机制 | pom.xml **无 flyway**；`application.yml` dev 为 `hibernate.ddl-auto: update`。现靠手写 SQL + Hibernate 自动建表维护 |
| 安全现状 | `SecurityConfig` 对 `/navigation/**`、`/robot/control/**`、`/inspection/**`、`/entertainment/**` 全部 `permitAll()`（不登录可调） |
| 后端→机器人通道 | `HttpRobotGatewayClient`（发 `{type, cmd}` → `:7000/api/command`，GET `/api/state`）已实现 |
| 机器人网关 | `robot/gateway/app_control_gateway.py`（1063 行，**Flask + rclpy 双身份**，已 import Twist/Bool/String，含 `_run_shell_command` subprocess 通道） |
| 仿真 | **Ignition（ros_gz_sim）**，非经典 Gazebo；车型 `stm32_4w`；地图 **house_map**（yahboomcar 是 bridge/真车那套） |
| 核数 | 开发机实测 `nproc=20`（历史 ROS VMware guest 为 8 核，绑核按实际环境核数） |
| 前端已知问题 | `ros_navigation_models.dart` 取 `status_list.last`（需改 goal UUID 关联）；`poseMaxAge` 两处已改 `Duration(seconds:2)` |

### 0.3 删旧清单

| 删除对象 | 位置 | 说明 |
| --- | --- | --- |
| `NavigationTaskController` / `NavigationTaskService` / `RobotNavigationTask` / `RobotStatus` / Repository | `api/navigation/` | 旧单目标导航域 |
| `RobotControlController` / `RobotControlService` | `api/control/` | 旧控制域 |
| `robot_navigation_task` / `robot_status` / `robot_command_log` | 合并版 SQL 及实体 | 旧三张表 |
| SecurityConfig 中 `/navigation/**`、`/robot/control/**` 放行白名单 | `security/SecurityConfig.java` | 阶段 0 同步清理 |

### 0.4 保留清单（不动的正确基础设施）

| 保留对象 | 理由 |
| --- | --- |
| `HttpRobotGatewayClient` + `RobotGatewayProperties` + `RobotGatewayClient` 接口 + `RobotGatewayCommandRequest` | 后端→7000 网关通道已实现，**从 `api/control` 迁到新包 `infra/robot/` 后复用**，不造平行通道 |
| `app_control_gateway.py` | 机器人侧受控网关（需去 shell 透传，见 §7.3） |
| `inspection_map_bridge` | 靠近 Nav2 的单任务状态机 + topic 合同，**语义一字不改** |
| `patrol_ai`（跌倒/人脸/裂纹） | 巡检 AI 不变 |
| 仿真环境（Ignition + Nav2，stm32_4w，house_map） | 离线联调环境 |
| `ApiClient.dio` + 鉴权基础设施 | 前端统一网络层 |

---

## 1. 总体架构

```text
┌────────────────────────────────────────────────────────────┐
│ Flutter App                                                 │
│  地点管理 / 路线编排 / 计划设置(cron) / 任务监控 / 地图显示 │
└───────┬──────────────────────────────┬─────────────────────┘
        │ HTTP(Bearer+Idempotency-Key)  │ rosbridge ws(只读遥测)
        ▼                              ▼
┌───────────────────────────┐   ┌───────────────────────────┐
│ web_api (Spring Boot)     │   │ ROS2 topics               │
│  鉴权→地点/路线/计划 CRUD │   │ /map /scan /amcl_pose /tf │
│  调度器(定时触发)          │   └───────────────────────────┘
│  任务编排→命令下发→对账   │
└───────┬───────────────────┘
        │ HttpRobotGatewayClient → :7000/api/command
        ▼
┌───────────────────────────┐
│ app_control_gateway.py    │  Flask + rclpy 受控网关
│  (goal/stop → ROS publish)│
└───────┬───────────────────┘
        │ /inspection_map/goal_pose / stop_navigation
        ▼
┌───────────────────────────┐   ┌──────────────────────────┐
│ inspection_map_bridge     │──▶│ Nav2 (planner/controller)│
│ (IDLE/NAVIGATING/CANCELING│   └──────────────────────────┘
│  /COOLDOWN 单任务状态机)   │
└───────────────────────────┘
        ▲
        │ /scan
┌───────────────────────────┐
│ lidar_safety (C++, 多线程)│  旁路障碍检测(§8)
└───────────────────────────┘
```

命令链原则：

- **写命令与业务必走后端**；高频遥测走 rosbridge 直连，不经过后端。
- `inspection_map_bridge` 的单任务状态机是最后一道防护，**不能删、不能改语义**，只把命令来源从「前端 rosbridge 直发」改成「后端 gateway 发布」。

---

## 2. 数据库设计

> 迁移机制：**沿用现有 SQL 链**，新增 `V16__inspection_domain.sql` 手动执行（不引入 Flyway，除非后续需要版本化回滚）。dev 库 `ddl-auto: update` 只用于开发迭代，生产用 `none` + SQL 文件。

### 2.1 机器人（多车）

```sql
CREATE TABLE robot (
  id                   BIGINT PRIMARY KEY AUTO_INCREMENT,
  robot_id             VARCHAR(64)  NOT NULL,
  name                 VARCHAR(128) NOT NULL,
  org_id               BIGINT       NOT NULL,
  online_status        VARCHAR(16)  NOT NULL DEFAULT 'OFFLINE',
  last_seen_at         DATETIME(3)  NULL,
  current_map_id       VARCHAR(64)  NULL,
  current_map_revision VARCHAR(128) NULL,
  created_at           DATETIME(3)  NOT NULL,
  updated_at           DATETIME(3)  NOT NULL,
  UNIQUE KEY uk_robot_id (robot_id),
  KEY idx_robot_org (org_id)
);
```

### 2.2 巡检点（很多个，可复用）

```sql
CREATE TABLE inspection_point (
  id           BIGINT PRIMARY KEY AUTO_INCREMENT,
  point_id     VARCHAR(64)  NOT NULL,
  org_id       BIGINT       NOT NULL,
  name         VARCHAR(128) NOT NULL,
  map_id       VARCHAR(64)  NOT NULL,
  map_revision VARCHAR(128) NOT NULL,   -- 点位落图版本快照
  x            DOUBLE       NOT NULL,
  y            DOUBLE       NOT NULL,
  yaw          DOUBLE       NOT NULL,
  description  VARCHAR(512) NULL,
  created_at   DATETIME(3)  NOT NULL,
  updated_at   DATETIME(3)  NOT NULL,
  UNIQUE KEY uk_point_id (point_id),
  KEY idx_point_org (org_id),
  KEY idx_point_map (map_id)
);
```

### 2.3 巡检路线（有序点组合，坐标快照）

```sql
CREATE TABLE inspection_route (
  id          BIGINT PRIMARY KEY AUTO_INCREMENT,
  route_id    VARCHAR(64)  NOT NULL,
  org_id      BIGINT       NOT NULL,
  name        VARCHAR(128) NOT NULL,
  description VARCHAR(512) NULL,
  created_at  DATETIME(3)  NOT NULL,
  updated_at  DATETIME(3)  NOT NULL,
  UNIQUE KEY uk_route_id (route_id)
);

CREATE TABLE inspection_route_point (
  id       BIGINT PRIMARY KEY AUTO_INCREMENT,
  route_id BIGINT       NOT NULL,
  point_id VARCHAR(64)  NOT NULL,
  seq      INT          NOT NULL,
  -- 快照坐标：地点后续移动也不影响历史路线
  x        DOUBLE       NOT NULL,
  y        DOUBLE       NOT NULL,
  yaw      DOUBLE       NOT NULL,
  UNIQUE KEY uk_route_seq (route_id, seq),
  CONSTRAINT fk_route_point FOREIGN KEY (route_id) REFERENCES inspection_route(id)
);
```

### 2.4 巡检计划（定时调度核心）

```sql
CREATE TABLE inspection_plan (
  id             BIGINT PRIMARY KEY AUTO_INCREMENT,
  plan_id        VARCHAR(64)  NOT NULL,
  org_id         BIGINT       NOT NULL,
  name           VARCHAR(128) NOT NULL,
  robot_id       VARCHAR(64)  NOT NULL,
  route_id       VARCHAR(64)  NOT NULL,
  cron_expr      VARCHAR(64)  NOT NULL,          -- Spring 6 段：秒 分 时 日 月 周
  timezone       VARCHAR(64)  NOT NULL DEFAULT 'Asia/Shanghai',
  enabled        TINYINT(1)   NOT NULL DEFAULT 1,
  misfire_policy VARCHAR(16)  NOT NULL DEFAULT 'RUN_ONCE',  -- RUN_ONCE / SKIP
  next_run_at    DATETIME(3)  NULL,
  last_run_at    DATETIME(3)  NULL,
  last_task_id   VARCHAR(64)  NULL,
  created_at     DATETIME(3)  NOT NULL,
  updated_at     DATETIME(3)  NOT NULL,
  UNIQUE KEY uk_plan_id (plan_id),
  KEY idx_plan_robot (robot_id, enabled),
  KEY idx_plan_next_run (enabled, next_run_at)
);
```

### 2.5 巡检任务实例（每次触发生成一条）

```sql
CREATE TABLE inspection_task (
  id               BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id          VARCHAR(64) NOT NULL,
  plan_id          VARCHAR(64) NULL,            -- 定时触发关联；手动触发可为空
  robot_id         VARCHAR(64) NOT NULL,
  route_id         VARCHAR(64) NOT NULL,
  trigger_type     VARCHAR(16) NOT NULL DEFAULT 'SCHEDULED',  -- SCHEDULED / MANUAL
  status           VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  current_step_seq INT         NOT NULL DEFAULT 0,
  created_at       DATETIME(3) NOT NULL,
  started_at       DATETIME(3) NULL,
  finished_at      DATETIME(3) NULL,
  UNIQUE KEY uk_task_id (task_id),
  KEY idx_task_robot (robot_id, status)
);

CREATE TABLE inspection_task_step (
  id                 BIGINT PRIMARY KEY AUTO_INCREMENT,
  inspection_task_id BIGINT      NOT NULL,
  seq                INT         NOT NULL,
  point_id           VARCHAR(64) NOT NULL,
  name               VARCHAR(128) NULL,
  x                  DOUBLE      NOT NULL,
  y                  DOUBLE      NOT NULL,
  yaw                DOUBLE      NOT NULL,
  map_id             VARCHAR(64) NOT NULL,
  map_revision       VARCHAR(128) NOT NULL,     -- 执行开始时的地图快照（固化）
  status             VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  navigation_task_id VARCHAR(64) NULL,
  UNIQUE KEY uk_step (inspection_task_id, seq),
  CONSTRAINT fk_task_step FOREIGN KEY (inspection_task_id) REFERENCES inspection_task(id)
);
```

### 2.6 单目标导航任务（每步一个）

```sql
CREATE TABLE navigation_task (
  id                       BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id                  VARCHAR(64) NOT NULL,
  robot_id                 VARCHAR(64) NOT NULL,
  inspection_task_id       VARCHAR(64) NULL,
  inspection_task_step_id  BIGINT      NULL,
  command_id               VARCHAR(64) NULL,
  goal_id                  VARCHAR(64) NULL,     -- bridge/Nav2 goal UUID
  map_id                   VARCHAR(64) NOT NULL,
  map_revision             VARCHAR(128) NOT NULL,
  x                        DOUBLE      NOT NULL,
  y                        DOUBLE      NOT NULL,
  yaw                      DOUBLE      NOT NULL,
  state                    VARCHAR(20) NOT NULL DEFAULT 'QUEUED',
  reason_code              VARCHAR(64) NULL,
  nav2_status_code         INT         NULL,
  active_flag              VARCHAR(64) GENERATED ALWAYS AS
    (CASE WHEN state NOT IN ('SUCCEEDED','CANCELED','ABORTED','REJECTED','UNKNOWN')
          THEN robot_id ELSE NULL END) STORED,
  created_at               DATETIME(3) NOT NULL,
  accepted_at              DATETIME(3) NULL,
  terminal_at              DATETIME(3) NULL,
  UNIQUE KEY uk_nav_task_id (task_id),
  UNIQUE KEY uk_nav_robot_active (active_flag),   -- 每车最多一个活动任务
  KEY idx_nav_robot (robot_id, state)
);
```

> **每车最多一个活动任务**用生成列 `active_flag` + `UNIQUE` 实现：非 terminal 时 `active_flag=robot_id`（同一车只能一行非 NULL，即最多一个活动任务），terminal 时为 NULL（不参与唯一约束）。配合应用层行锁/乐观锁，双重兜底，不能只靠前端按钮禁用。

### 2.7 基础设施表

```sql
navigation_command(command_id, task_id, robot_id, type, state, payload_json, created_at, sent_at)
idempotency_record(idempotency_key, actor_id, robot_id, operation, request_hash, response_json, created_at)
audit_event(actor_id, role, org_id, robot_id, task_id, command_id, action, target_json, decision, result, created_at)
outbox_event(command_id, robot_id, payload_json, status, created_at, sent_at)
map_metadata(map_id, name, width, height, resolution, origin_x, origin_y, origin_yaw, frame_id, image_path, activated_at)
map_revision(map_id, revision, yaml_path, pgm_path, metadata_json, created_at)
```

---

## 3. 后端设计（Spring Boot）

### 3.1 模块划分（新建巡检/导航域，替换旧域）

```text
backend/.../inspection/
  entity/        Point, Route, RoutePoint, Plan, Task, TaskStep,
                 NavigationTask, Robot, MapMetadata, MapRevision, ...
  repository/    Spring Data JPA 接口
  service/
    PointService             # 地点 CRUD + 坐标↔地图版本校验
    RouteService             # 路线编排（有序点 + 坐标快照）
    PlanService              # 计划 CRUD + cron 校验 + 计算 next_run_at
    SchedulerService         # 定时触发：扫 next_run_at → 生成 Task（§4）
    InspectionTaskService    # 任务编排：逐航点下发（§5）
    NavigationCommandService # 单目标下发：校验→占活动槽→outbox→202
    RobotPresenceService     # 多车在线状态/readiness
    ReconcileService         # 对账卡住的任务
  controller/
    PointController          # /api/v1/points
    RouteController          # /api/v1/routes
    PlanController           # /api/v1/plans
    TaskController           # /api/v1/inspection-tasks
    NavigationController     # /api/v1/robots/{robotId}/navigation/*
  infra/robot/               # ← 从 api/control 迁来的 gateway 类
    RobotGatewayClient.java (接口)
    HttpRobotGatewayClient.java
    RobotGatewayProperties.java
    RobotGatewayCommandRequest.java
  infra/
    RobotCommandAdapter      # 复用 HttpRobotGatewayClient
    OutboxDispatcher         # 按 robotId 串行消费
    ReconcileScheduler       # 定时对账
```

### 3.2 API 草案

```text
# 巡检点
POST/GET/PUT/DELETE   /api/v1/points[/{pointId}]

# 巡检路线
POST/GET/PUT/DELETE   /api/v1/routes[/{routeId}]

# 巡检计划（定时）
POST/GET/PUT/DELETE   /api/v1/plans[/{planId}]
POST                  /api/v1/plans/{planId}/enable|disable
GET                   /api/v1/plans/{planId}/next-run   # 预览下次触发

# 任务实例
GET                   /api/v1/inspection-tasks?robotId=&status=
GET                   /api/v1/inspection-tasks/{taskId}
POST                  /api/v1/inspection-tasks/{taskId}/start   # 手动触发
POST                  /api/v1/inspection-tasks/{taskId}/cancel

# 单目标导航
POST                  /api/v1/robots/{robotId}/navigation/goals
POST                  /api/v1/robots/{robotId}/navigation/stop
GET                   /api/v1/robots/{robotId}/navigation/status
POST                  /api/v1/robots/{robotId}/initial-pose
GET                   /api/v1/robots/{robotId}/maps/current
GET                   /api/v1/maps/{mapId}/metadata
```

### 3.3 安全与权限（提前到阶段 1-2，不拖到最后）

- 阶段 0 清理旧白名单的同时，**约定：新端点默认 `authenticate`，不落入 permitAll**。
- 权限拆分：

| Permission | 能力 |
| --- | --- |
| `robot.navigation.read` | 查看任务与状态 |
| `robot.telemetry.read` | rosbridge 只读连接授权 |
| `robot.navigation.command` | 创建导航 goal |
| `robot.navigation.stop` | 停止当前 goal |
| `robot.localization.initialize` | 设置 initial pose（更严格） |
| `robot.navigation.operate` | 受控运维（不授予普通 App） |

- 每次操作校验「用户 ↔ 机构 ↔ 机器人」三方资源关系，不只检查 token 有效。
- 权限校验随阶段 2 各 controller 一起加，不是阶段 7 才补。

---

## 4. 调度机制（定时触发）

**方案**：Spring `@Scheduled` 每 30s 轮询 `inspection_plan`，命中 `enabled=1 AND next_run_at <= now` 后**原子认领**再生成任务。简单、可调试、无额外依赖；生产多实例可换 Quartz，表结构不变。

```text
1. SELECT 命中计划（enabled=1 AND next_run_at <= now）
2. 原子认领（乐观锁，命中才继续，避免多实例/重复触发）：
   UPDATE inspection_plan
      SET last_run_at = now, next_run_at = 计算下次(cron), last_task_id = ?
      WHERE id = ? AND next_run_at <= now AND enabled = 1
3. 认领成功 → 生成 inspection_task(SCHEDULED) + 快照路线所有 step
4. 提交 InspectionTaskService 排队执行
```

- **cron**：Spring 6 段（秒 分 时 日 月 周），用 `CronExpression` 按 `timezone` 字段算 `next_run_at`，不按服务器时区。
- **misfire**：服务器停机错过触发，恢复后按 `misfire_policy`：`RUN_ONCE` 补跑一次 / `SKIP` 跳过。

---

## 5. 状态机（四层分离，不混成一个枚举）

### 5.1 inspection_plan

```text
ENABLED ──disable──▶ DISABLED ──enable──▶ ENABLED
```

### 5.2 inspection_task（一次巡检）

```text
PENDING ──车空闲取走──▶ RUNNING ──▶ 逐航点循环(见 5.5)
                          │
            全部 step DONE ──▶ COMPLETED
            某步 ABORTED(策略=中止) ──▶ ABORTED
            收到取消 ──▶ CANCELING ──▶ CANCELED
```

### 5.3 inspection_task_step

```text
PENDING → IN_PROGRESS → DONE | SKIPPED | FAILED
```

### 5.4 navigation_task（单目标）

```text
QUEUED → DISPATCHING → ACCEPTED → NAVIGATING → SUCCEEDED | ABORTED | CANCELING
CANCELING → CANCELED | ABORTED | UNKNOWN
```

### 5.5 执行循环（InspectionTaskService）

```text
RUNNING:
  for seq in 1..N:
    取 step[seq]，执行前校验 step.map_revision == 机器人当前地图版本
    (不一致 → step=FAILED，任务按策略中止/跳过)
    → NavigationCommandService 下发 goal(step 坐标) → 生成 navigation_task
    → 轮询 navigation_task.state:
        SUCCEEDED → step=DONE，进入下一航点
        ABORTED   → 策略: 中止(FAILED) / 跳过(SKIPPED)
        CANCELED  → 任务=CANCELED，结束
        UNKNOWN   → 进入 reconcile，不自动判定
  全部完成 → COMPLETED
```

- 执行开始时把 `map_revision` **快照固化**到 `inspection_task_step`（不是只「校验」）。
- 取消语义：取消任务 = 停当前 `navigation_task`（走 bridge Stop 合同），不删历史。

### 5.6 多车并发

- 车队 = 一个机构下多台 `robot`，**无全局锁**，每车独立。
- 计划绑死车：每台车可有多个 `inspection_plan`，调度器按 plan 各自触发。
- 车忙时新任务 `PENDING` 入队，`InspectionTaskService` 按 robotId 串行消费，车空闲自动取下一个。
- **演进扩展**（暂不默认）：计划不绑死车，触发时从「空闲机器人池」抢一台，需任务分配器 + 车队状态聚合。

---

## 6. 导航集成（命令链）

### 6.1 命令通道（复用 gateway，替换 shell 透传）

后端 → `HttpRobotGatewayClient`（迁到 `infra/robot/`）→ `:7000/api/command` → `app_control_gateway.py` 发布 ROS topic。

- **gateway 现有隐患**：`_run_shell_command`（subprocess）是任意 shell 命令透传，是危险面，**必须移除**。
- **改造后**：goal/stop 走类型化 ROS publish，不再有 shell 通道；`RobotGatewayCommandRequest` 从 `{type, cmd}` 字符串改为结构化命令（如 `{type: "GOAL", pose: {...}}`）。
- gateway 已是 Flask+rclpy 双身份，加 PoseStamped/Empty 发布器是纯增量，可行。

### 6.2 bridge 适配（不改语义）

- `inspection_map_bridge` 的 `IDLE/NAVIGATING/CANCELING/COOLDOWN` 状态机与 `/inspection_map/goal_pose`、`/inspection_map/stop_navigation` topic 合同**一字不动**。
- 只把命令来源从「前端 rosbridge 直发」改成「后端 gateway 发布」——适配调用方，不重写状态机。

### 6.3 命令下发流程

```text
1. NavigationController 收请求
2. 鉴权 + 三方资源授权 + 幂等去重
3. 参数/地图/readiness 校验
4. 事务内：建 navigation_task + command + 占活动槽(生成列 UNIQUE) + 写 outbox
5. 返回 202 QUEUED
6. OutboxDispatcher 按 robotId 串行消费 → RobotCommandAdapter → gateway → bridge → Nav2
7. 机器人回报 → NavigationStateService 推进 state（按 goal UUID 关联，不取 last）
8. ReconcileScheduler 对账 DISPATCHING/CANCELING/UNKNOWN 长停留任务
```

### 6.4 校验与错误合同

下发前校验：权限 / 三方资源 / 坐标与 frame / `mapId+mapRevision` 一致 / 目标在边界内 / 无活动任务 / freshness / adapter 可用。错误码沿用导航方案 §9（`ACTIVE_GOAL_EXISTS`、`MAP_VERSION_MISMATCH`、`ROBOT_COOLDOWN`、`DISPATCH_TIMEOUT` 等）。

---

## 7. C++ 多线程组件（面试证据）

`lidar_safety` 节点：`std::thread / std::mutex / std::condition_variable / std::queue` 有界队列生产者-消费者（雷达采集线程 push → 消费者线程 pop 判定障碍）。定位为**旁路检测**（只发 `Bool`，不触发停机）。

```cpp
template <typename T>
class BoundedQueue {
public:
    explicit BoundedQueue(size_t capacity) : capacity_(capacity) {}
    void push(T item) {
        std::unique_lock<std::mutex> lk(mtx_);
        not_full_.wait(lk, [this] { return queue_.size() < capacity_ || closed_; });
        if (closed_) return;
        queue_.push(std::move(item));
        not_empty_.notify_one();
    }
    std::optional<T> pop() {
        std::unique_lock<std::mutex> lk(mtx_);
        not_empty_.wait(lk, [this] { return !queue_.empty() || closed_; });
        if (queue_.empty()) return std::nullopt;
        T item = std::move(queue_.front());
        queue_.pop();
        not_full_.notify_one();
        return item;
    }
    void close() {
        { std::lock_guard<std::mutex> lk(mtx_); closed_ = true; }
        not_empty_.notify_all();
        not_full_.notify_all();
    }
private:
    std::mutex mtx_;
    std::condition_variable not_empty_, not_full_;
    std::queue<T> queue_;
    size_t capacity_;
    bool closed_ = false;
};
```

```cpp
class LidarSafetyNode : public rclcpp::Node {
public:
    LidarSafetyNode() : Node("lidar_safety"), queue_(64) {
        sub_ = create_subscription<sensor_msgs::msg::LaserScan>(
            "/scan", rclcpp::SensorDataQoS(),
            [this](const sensor_msgs::msg::LaserScan::SharedPtr msg) { queue_.push(msg); });
        pub_ = create_publisher<std_msgs::msg::Bool>("/lidar_safety/obstacle", 10);
        worker_ = std::thread(&LidarSafetyNode::run, this);
    }
    ~LidarSafetyNode() override {
        queue_.close();
        if (worker_.joinable()) worker_.join();
    }
private:
    void run() {
        while (rclcpp::ok()) {
            auto maybe = queue_.pop();
            if (!maybe) break;
            auto msg = std_msgs::msg::Bool();
            msg.data = minRange(**maybe) < 0.35;
            pub_->publish(msg);
        }
    }
    static float minRange(const sensor_msgs::msg::LaserScan& s) {
        float m = std::numeric_limits<float>::infinity();
        for (float r : s.ranges) if (std::isfinite(r) && r < m) m = r;
        return m;
    }
    BoundedQueue<sensor_msgs::msg::LaserScan::SharedPtr> queue_;
    rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr sub_;
    rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr pub_;
    std::thread worker_;
};
```

面试考点映射：`std::thread`（worker 线程）/ `std::mutex`（保护队列）/ `std::condition_variable`（`not_empty_`+`not_full_` 同步）/ `std::queue`（缓冲）/ 背压（容量上限 + `wait`）/ 优雅退出（`close()`+`notify_all`+`join`）/ 避免忙等（`wait(lock, pred)` 代替轮询）。

---

## 8. 前端设计（Flutter）

```text
地点管理页 —— 地图点选建点 / 编辑坐标
路线编排页 —— N 个地点拖拽排序成路线
计划设置页 —— 选车 + 选路线 + cron 输入/可视化 + 下次执行预览
任务监控页 —— 任务列表 / 当前步骤 / 机器人位置 / 进度
地图页     —— rosbridge 只读遥测 + 地点/路线叠加显示
```

- transport 抽象：命令走 `BackendNavigationCommandGateway`（复用 `ApiClient.dio`），遥测直连 rosbridge。
- 状态解析改为按 goal UUID 关联，不再取 `status_list.last`（改 `ros_navigation_models.dart`）。

---

## 9. 实施路线图（修正版）

| 阶段 | 内容 |
| --- | --- |
| **0 清旧** | ① 先读 `robot/ros2/inspection_map_bridge` README/代码，确认 topic 合同与状态机语义；② 删 `api/navigation`、`api/control` 的 Controller/Service；③ 把 gateway 4 个类迁到 `infra/robot/`；④ 删三张旧表及实体；⑤ 清 SecurityConfig 白名单，**同时约定新端点默认 authenticate**；⑥ 跑通编译，确认无残留引用 |
| **1 数据库** | 建 §2 全量表 + 生成列「每车一活动任务」约束 + 迁移机制选型（沿用 SQL 链加 V16） |
| **2 后端 CRUD** | 实体/Repository + 地点/路线/计划/机器人/地图 CRUD，权限校验随 controller 一起加 |
| **3 命令链** | RobotCommandAdapter（复用迁来的 gateway）+ gateway 去 shell 透传改结构化命令 + OutboxDispatcher + NavigationCommandService + 幂等 + NavigationStateService + ReconcileScheduler + **mock adapter + 契约测试** + 导航 API |
| **4 任务与调度** | InspectionTaskService 执行循环 + 地图版本快照固化 + SchedulerService + 原子认领 + misfire + 手动触发 + 四层状态机 + 多车串行消费 + 取消语义 |
| **5 前端** | transport 抽象 + 四页 + 地图 + 改 goal UUID 关联 |
| **6 机器人/仿真** | Ignition 仿真构建（stm32_4w/house_map）+ bridge 复用适配（不改状态机）+ gateway 导航扩展联调 + `lidar_safety` C++ 包 + `/scan` 联调 + patrol_ai 接入事件流 |
| **7 联调加固** | 全链路联调 + 多车独立并发验证 + 定时/misfire 验证 + 权限三方校验 + rosbridge 只读鉴权 + 对账/审计/限流/监控 |

> 并行关系：阶段 5（前端）、阶段 6 的 `lidar_safety` C++、阶段 2-4（后端）三者大部分可并行，缩短工期。

---

## 10. 决策表（默认值）

| 决策 | 默认 |
| --- | --- |
| 旧导航域处理 | 删除重建，不迁移旧数据 |
| 迁移机制 | 沿用现有 SQL 链 + 手写 V16（不引入 Flyway） |
| 调度器 | Spring `@Scheduled` 轮询 `next_run_at`（生产可换 Quartz） |
| misfire | `RUN_ONCE` 补跑一次 |
| 路线坐标 | 建路线时快照，不引用实时坐标 |
| 多车分配 | 计划绑死车（演进期再做空闲池抢单） |
| 每车并发 | 每车最多一个活动导航任务（生成列 UNIQUE + 应用锁） |
| 权限 | 新端点默认 authenticate，三方校验随 controller 加（阶段 2，不拖后） |
| 命令通道 | 复用 HttpRobotGatewayClient + gateway，去 shell 透传改结构化 ROS publish |
| bridge | 状态机与 topic 合同不改，只改命令来源 |
| C++ 多线程载体 | `lidar_safety` 生产者-消费者，旁路检测 |
