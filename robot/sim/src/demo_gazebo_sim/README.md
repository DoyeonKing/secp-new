# demo_gazebo_sim 包说明与命令速查

> 本包用于学习：**ROS2 + Ignition Gazebo (Fortress, 即 ros_gz_sim) 联合仿真**。
> 环境：Ubuntu 22.04 + ROS2 Humble + ros_gz（ros-gz 系列包）。

---

## 一、包结构

```
src/demo_gazebo_sim/
├── CMakeLists.txt              # 构建配置：把 launch/ world/ rviz/ 安装到 install/share/
├── package.xml                 # 包元信息：包名、依赖
├── launch/
│   └── gazebo_sim_demo.launch.py   # 一键启动：Gazebo + RViz + 话题桥
├── world/
│   └── visualize_lidar.sdf     # 仿真世界文件（当前只有这个）
└── rviz/                       # 本应放 RViz 配置文件（当前为空）
```

> ⚠️ **当前不一致提醒（重要）**：
> launch 文件里引用的是 `world/demo_world.sdf` 和 `rviz/demo.rviz`，
> 但这两个文件**目前不存在**。实际存在的 SDF 是 `world/visualize_lidar.sdf`。
> 所以现在的 launch 直接跑会报"找不到世界文件"。学习时请以本 README 为准，先理解再修。

---

## 二、编译

```bash
cd ~/Desktop/ros2-nav-learning
colcon build --packages-select demo_gazebo_sim
```

| 部分 | 意思 |
|---|---|
| `colcon build` | 编译整个工作区 |
| `--packages-select demo_gazebo_sim` | 只编译这一个包，省时间 |

> 重新 build 后**必须重新 source**，否则用的是旧版本：
> ```bash
> source /opt/ros/humble/setup.bash
> source install/setup.bash
> ```

---

## 三、启动命令

```bash
ros2 launch demo_gazebo_sim gazebo_sim_demo.launch.py
```

这**一条命令**实际会启动 3 样东西（见第四节展开）：

1. Gazebo 仿真器（加载世界文件）
2. RViz 可视化工具（加载 rviz 配置）
3. ros_gz_bridge 话题桥（连通 ROS2 ↔ Gazebo）

---

## 四、launch 文件逐段拆解（组合生成的命令）

### 4.1 准备工作（找文件路径）

```python
this_pkg = get_package_share_directory('demo_gazebo_sim')
pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
world_file = os.path.join(this_pkg, 'world', 'demo_world.sdf')
```

- `get_package_share_directory('包名')`：返回该包安装后的 `share/包名/` 绝对路径（编译后 `install/share/...`）。
- `os.path.join`：把路径拼接成完整路径。
- 这三行的作用是：**不管你在哪个目录运行，都能找到世界的绝对路径**。

### 4.2 启动 Gazebo（IncludeLaunchDescription）

```python
gz_sim = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(
        os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')),
    launch_arguments={'gz_args': '-r ' + world_file}.items(),)
```

- `IncludeLaunchDescription`：**套娃**——把我们包里的 launch 去 include ros_gz_sim 官方包自带的一个 launch。
- `PythonLaunchDescriptionSource(...)`：指定要 include 的 launch 文件（来自 ros_gz_sim 包）。
- `launch_arguments={'gz_args': '...'}`：给那个被 include 的 launch 传参数。

**它实际生成的命令是**（gz_sim.launch.py 内部逻辑）：

```bash
ruby /usr/bin/ign gazebo -r /home/xiaojindaodao/Desktop/ros2-nav-learning/install/demo_gazebo_sim/share/demo_gazebo_sim/world/demo_world.sdf --force-version 6
```

| 参数 | 意思 |
|---|---|
| `ruby ... ign gazebo` | 启动 Ignition Gazebo 仿真器（旧名 ign gazebo，对应 Fortress 版） |
| `-r` | **run**：启动后立即开始仿真（不暂停）。不带 -r 会停在初始时刻 |
| `demo_world.sdf` | 要加载的世界文件 |
| `--force-version 6` | 强制使用 Ignition 版本 6（Fortress） |

> `ign` 是旧命名；新版本命令是 `gz sim`。在 Humble + Fortress 上，ros_gz_sim 的 launch 内部仍调 `ign gazebo`。

### 4.3 启动 RViz（Node）

```python
rviz = Node(
    package='rviz2',
    executable='rviz2',
    arguments=['-d', os.path.join(this_pkg, 'rviz', 'demo.rviz')],
    condition=IfCondition(LaunchConfiguration('rviz')),
)
```

它实际生成的命令等价于：

```bash
ros2 run rviz2 rviz2 -d /path/to/demo.rviz
```

| 部分 | 意思 |
|---|---|
| `-d 路径` | 加载指定的 RViz 配置文件（`.rviz` 是文本格式的布局） |
| `condition=IfCondition(LaunchConfiguration('rviz'))` | **条件启动**：只有 rviz 参数为 true 才开 RViz |
| `launch_arguments={'rviz': 'false'}` | 可以在启动时传 `rviz:=false` 关闭 RViz |

用 `rviz:=false` 关闭 RViz 的启动方式：

```bash
ros2 launch demo_gazebo_sim gazebo_sim_demo.launch.py rviz:=false
```

### 4.4 启动话题桥（Node，parameter_bridge）

```python
bridge = Node(
    package='ros_gz_bridge',
    executable='parameter_bridge',
    arguments=[...],
    parameters=[...],
    remappings=[...],
)
```

等价于运行：

```bash
ros2 run ros_gz_bridge parameter_bridge \
    /model/vehicle_blue/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist \
    /model/vehicle_blue/odometry@nav_msgs/msg/Odometry@gz.msgs.Odometry \
    '/model/vehicle_blue/tf@tf2_msgs/msg/TFMessage@gz.msgs.TFMessage[gz.msgs.Pose_V'
```

---

## 五、parameter_bridge 语法详解（重点）

```
格式：  <话题名> <连接符> <ROS类型> <连接符> <GZ类型>
```

**连接符三种，决定方向**：

| 符号 | 方向 | 适用场景 |
|---|---|---|
| `@` | 双向（ROS ↔ GZ） | 既能发又能收 |
| `[` | 单向 GZ → ROS | 传感器数据（雷达、里程计） |
| `]` | 单向 ROS → GZ | 指令数据（cmd_vel） |

**桥接话题逐个说明**：

| 桥接的 Topic | 桥接方向 | ROS 类型 | GZ 类型 | 数据内容 |
|---|---|---|---|---|
| `/model/vehicle_blue/cmd_vel` | `@` 双向 | `geometry_msgs/msg/Twist` | `gz.msgs.Twist` | 小车速度指令（线速度+角速度），给 DiffDrive 插件用 |
| `/model/vehicle_blue/odometry` | `@` 双向 | `nav_msgs/msg/Odometry` | `gz.msgs.Odometry` | 小车里程计（位置+姿态+速度），来自 Gazebo |
| `/model/vehicle_blue/tf` | `[` GZ→ROS | `tf2_msgs/msg/TFMessage` | `gz.msgs.TFMessage` | 坐标变换数据 |

> ⚠️ 第三条命令里 `gz.msgs.TFMessage[gz.msgs.Pose_V` 末尾的 `[gz.msgs.Pose_V` 是**残留的乱码/半截参数**，语法上不对，会影响该条桥接。正确写法应为：
> ```
> /model/vehicle_blue/tf@tf2_msgs/msg/TFMessage@gz.msgs.TFMessage
> ```

### 为什么 cmd_vel 用 @ 双向？

DiffDrive 插件在 Gazebo 里订阅小车话题接收指令；同时 ROS 侧 teleop 键盘也要往它发。双向桥让两边都能读写。

---

## 六、Node 的其他参数

### 6.1 parameters（QoS 覆盖）

```python
parameters=[{'qos_overrides./model/vehicle_blue.subscriber.reliability': 'reliable'}]
```

- 作用：给该话题的**订阅者**设置 QoS（服务质量）为 `reliable`（可靠传输）。
- 为什么需要：Gazebo 的某些话题默认 QoS 与 ROS2 默认不同，不设置可能收不到数据。
- 语法：`qos_overrides.<话题名>.<策略>`，这里 `subscriber` 指 ROS 侧订阅方，`reliability` 是可靠性策略。

### 6.2 remappings（话题重映射）

```python
remappings=[
    ('/model/vehicle_blue/cmd_vel', '/cmd_vel'),
    ('/model/vehicle_blue/tf', '/tf'),
]
```

- 作用：**改话题名**。把超长的 `/model/vehicle_blue/cmd_vel` 在 ROS 侧改名为 `/cmd_vel`。
- 效果：键盘控制时发 `/cmd_vel`，就被自动送到 Gazebo 的小车话题；`/tf` 也方便 RViz 直接读取。

> 等价手动命令写法：
> ```bash
> ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=/cmd_vel
> ```

---

## 七、世界文件 visualize_lidar.sdf 里有什么

这是官方示例世界（直接从 `/usr/share/ignition/ignition-gazebo6/worlds/visualize_lidar.sdf` 拷贝而来，未改动）：

| SDF 里的元素 | 说明 |
|---|---|
| `<world name="visualize_lidar_world">` | 世界根节点，名字叫 visualize_lidar_world |
| `<model name="ground_plane">` | 地面（静态，20×20 平板） |
| `<model name="box">` | 一个红色方块（障碍物，用来给雷达测距） |
| `<model name="model_with_lidar">` | 带一个 GPU 雷达的静止模型 |
| `<model name="vehicle_blue">` | **蓝色差速小车**：chassis 底盘 + left/right 轮 + caster 万向轮 + lidar 雷达 |
| `<plugin ... DiffDrive>` | 差速驱动插件：接收 cmd_vel，驱动左右轮转速差来控制方向 |
| `<sensor name="gpu_lidar">` | GPU 激光雷达传感器 |

**关键结论**：launch 里桥接的 `/model/vehicle_blue/...` 正是这个小车。

---

## 八、R12 相关：启动空世界

R12-3 要求先认识**空世界**。Ignition 自带空世界，直接：

```bash
ros2 launch ros_gz_sim gz_sim.launch.py gz_args:="-v 4 empty.sdf"
```

或直接命令行（不经过 ROS）：

```bash
ign gazebo empty.sdf -v 4
```

| 参数 | 意思 |
|---|---|
| `-v 4` | 详细日志等级（0 静默 ~ 4 最详细） |

空世界 = 只有 `<world>` + 地面，没有模型。用来理解 **World / Model / Link / Joint / Plugin** 概念。

---

## 九、常用排查命令

```bash
# 看当前有哪些 ROS2 话题
ros2 topic list

# 看 Gazebo 侧有哪些话题（注意：GZ 和 ROS 话题不互通）
ign topic -l

# 实时看某条话题数据
ros2 topic echo /cmd_vel

# 只看一帧、不看数组（雷达数据规整输出）
ros2 topic echo /lidar --once --no-arr

# 看一条话题的发布/订阅情况
ros2 topic info /cmd_vel
```

### Gazebo 模型搜索路径（环境变量）

```bash
# 让 Gazebo 额外从 ~/ign_models 目录里找模型
export IGN_GAZEBO_RESOURCE_PATH=~/ign_models
```

| 说明 | 内容 |
|---|---|
| 变量名 | `IGN_GAZEBO_RESOURCE_PATH`（新版改名 `GZ_SIM_RESOURCE_PATH`，Fortress 两者都认） |
| 作用 | 告诉 Gazebo 除了系统自带模型，还要去 `~/ign_models` 找 `<include><uri>模型名</uri></include>` 引用的模型 |
| 什么时候需要 | 你从 fuel.ignitionrobotics.org 下载了模型放到自己目录时 |
| 注意 | ⚠️ 目录必须真实存在（`~/ign_models`），否则设置了也不生效 |
| 注意2 | ⚠️ 建议用**绝对路径** `~/ign_models`，不要写 `ign_models`（相对路径只对"当前目录"有效） |
| 持久化 | 只对当前终端生效。想永久生效，把这行追加到 `~/.bashrc` |

```bash
# 永久生效：追加到 bashrc（下次开终端自动带）
echo 'export IGN_GAZEBO_RESOURCE_PATH=~/ign_models' >> ~/.bashrc
source ~/.bashrc
```

> 验证当前值：`echo $IGN_GAZEBO_RESOURCE_PATH` 应输出 `/home/xiaojindaodao/ign_models`。
> 如果是 `ign_models`（没有 `~`），说明写的是相对路径，Gazebo 会到"当前目录"找模型，换个目录就失效——建议补上 `~/`。

> 验证当前值：`echo $IGN_GAZEBO_RESOURCE_PATH`

### 模型下载来源（Fuel 模型库）

网课配套模型库（codyh426 的 Fuel 模型集合）：

```
https://app.gazebosim.org/codyh426/fuel/models
```

| 用途 | 说明 |
|---|---|
| 这是什么 | Gazebo 官方 Fuel 模型库里的一个模型合集页面，可以浏览/下载别人分享的模型 |
| 和上面变量的关系 | Fuel 是**下载源**，`IGN_GAZEBO_RESOURCE_PATH` 是**存放/查找路径**。流程：去 Fuel 下载模型 → 放到 `~/ign_models` → Gazebo 靠环境变量找到它 |
| 下载方式 | 在页面上点模型进详情页 → Download 按钮下载 zip → 解压到 `~/ign_models` |

> 注意：Fuel 网站登录/下载需要 Gazebo 账号；下载的是模型 zip，解压后每个模型是一个文件夹（里面有 `model.sdf`、`model.config`）。

### 进程排查（Gazebo 相关）

```bash
# 查看当前所有含 ign 的进程（Gazebo 仿真器 server / gui）
ps aux | grep ign

# 只精确匹配 Gazebo 进程（排除 grep 自身，比 ps 写法更干净）
pgrep -af "ign gazebo"

# 查 bridge 是否在跑
pgrep -af "parameter_bridge"

# 查 RViz 是否在跑
pgrep -af "rviz2"
```

> `ps aux | grep ign` vs `pgrep -af "ign gazebo"` 的区别：
> - `ps aux | grep X`：打印所有含 X 的进程行，结果里有 grep 自身（最后一行是多余的），输出长。
> - `pgrep -af`：只打印**匹配进程的 PID + 完整命令行**，更干净，常用于脚本判断"某个程序有没有在跑"。

---



## 十、当前需要修的问题清单

1. **launch 引用不存在的文件**：`world/demo_world.sdf` 应改为 `world/visualize_lidar.sdf`（或把世界文件改名/新建 demo_world.sdf）。
2. **`rviz/demo.rviz` 不存在**：需要先在 RViz 里调好布局，File → Save Config As 保存到 `rviz/demo.rviz`。
3. **第三条桥接参数有残留乱码**：`[gz.msgs.Pose_V` 是错误残留，应删除。

> 学习建议：先读明白本 README 的"每行命令在干嘛"，再动手修上面 3 个问题。改一处、跑一次、验证一次。
