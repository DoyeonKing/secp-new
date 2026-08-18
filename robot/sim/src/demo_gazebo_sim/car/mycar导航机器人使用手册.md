# MyCar导航机器人使用手册

## 1、简介

MyCar导航机器人是一款软硬件开源、专为教学设计的机器人，旨在帮助用户从零开始学习并构建导航机器人。作为《ROS2理论与实践》课程的配套硬件，可以帮助用户更方便、更快捷的入门机器人操作系统。

### 1.1 硬件介绍

![645a3df1f4599197a0512a501fe6654](mycar导航机器人使用手册.assets/645a3df1f4599197a0512a501fe6654-17512681477051.jpg)

MyCar系列导航机器人由底盘、主控、传感器等模块组成，同时不同模块还适配多种硬件。

* **底盘：**目前主要包括Arduino两轮差速、stm32两轮差速、stm32四轮差速三种；
* **主控：**主控可以使用树莓派或鲁班猫或旭日X3派等，如果使用四轮差速底盘那么也可以直接使用个人笔记本作为主控；
* **传感器：**激光雷达可以使用思岚A1或镭神N10，相机是使用的USB单目相机。

不同底盘、主控和传感器之间可以根据需求随意组合，且软硬件在设计上均已实现适配。除此之外，MyCar导航机器人还提供了电池充电器、螺丝刀、十字扳手、HDMI采集卡（可选）等配件。

**底盘之Arduino底盘**

![image-20230604163429063](mycar使用手册.assets/image-20230604163429063.png)

**底盘之Stm32底盘**

![image-20230604163457587](mycar使用手册.assets/image-20230604163457587.png)

**主控之树莓派**

![image-20230604163545068](mycar使用手册.assets/image-20230604163545068.png)

**主控之鲁班猫**

![image-20230604163521207](mycar使用手册.assets/image-20230604163521207.png)

**主控之旭日X3派**

![image-20230604163612553](mycar使用手册.assets/image-20230604163612553.png)

**激光雷达之思岚A1**

![image-20230604163655880](mycar使用手册.assets/image-20230604163655880.png)

**激光雷达之镭神N10**

![image-20230604163633487](mycar使用手册.assets/image-20230604163633487.png)

### 1.2 功能说明

MyCar导航机器人提供了多种功能，包括多种 SLAM 建图算法：Gmapping、Cartographer、slam_toolbox，以及导航和多点导航等功能。

SLAM（Simultaneous Localization and Mapping）建图算法是 MyCar 导航机器人的关键功能之一。它能够同时进行定位和地图构建，使机器人能够在未知环境中自主导航。通过 SLAM 算法，MyCar 可以使用激光雷达传感器数据，实时感知周围环境，并生成精确的地图，从而了解自身位置和周围物体的位置。

导航是 MyCar 导航机器人的另一个重要功能。通过导航功能，用户可以为机器人设置目标点，使其自主规划路径并导航到目标位置。此外，MyCar 还支持多点导航功能，允许用户设定多个目标点，机器人将按照预定顺序逐个导航到每个目标点。

## 2、准备工作

在使用MyCar系列机器人之前，需要大家先做一些软硬件方面的准备。

### 2.1 硬件准备

在正常运行机器人之前，需要您准备的硬件清单如下：

* mycar导航机器人一台；
* HDMI采集卡或者显示屏；
* 键盘鼠标；
* 一台装有ROS2的个人计算机。

HDMI采集卡与显示器的作用相同，主要用于显示机器人主控的桌面。

### 2.2 软件准备

在使用机器人之前，需要您搭建ROS2的一些开发环境，并具备ROS2的一些基础知识：

* 个人计算机已经安装了ROS2，并且建议使用ROS2 humble以及以上版本；
* 个人计算机已经使用VScode搭建了ROS2的集成开发环境 。

建议请先学习完毕《ROS2理论与实践——核心篇》的第一章内容。传送门：

https://www.bilibili.com/video/BV1VB4y137ys/

## 3、快速开始

本部分内容将介绍如何快速搭建个人计算机与MyCar的分布式开发环境并启动机器人，测试底盘以及传感器等模块是否能正常运行。

### 3.1 分布式环境搭建

请首先搭建分布式开发环境，方便后续操作。

#### 3.1.1 获取开发板IP地址

##### 1.连接开发板(根据开发板动态选择)

使用HDMI采集卡或显示器连接开发板，并打开底盘控制的电源开关。

鲁班猫或旭日X3派连接HDMI采集卡（HDMI采集卡的另一端连接个人计算机）。

![鲁班猫连接HDMI](mycar使用手册.assets/鲁班猫连接HDMI.jpg)

树莓派连接HDMI采集卡（HDMI采集卡的另一端连接个人计算机），树莓派与鲁班猫、旭日X3派使用的HDMI采集卡并不相同。

![树莓派连接HDMI](mycar使用手册.assets/树莓派连接HDMI.jpg)

打开Arduino电源开关示例。

![Arduino开关](mycar使用手册.assets/Arduino开关.jpg)

打开Stm32电源开关示例。

![Stm32开关](mycar使用手册.assets/Stm32开关.jpg)

##### 2.联网并获取 IP地址

打开电源开关后，启动windows上的相机，并反转相机(默认情况是个人计算机的相机)。

![image-20230604171309396](mycar使用手册.assets/image-20230604171309396.png)

正常情况下，将进入开发板的登陆界面(不同的开发板，显示界面也不相同，但操作类似)，以鲁班猫为例：

![image-20230604171548184](mycar使用手册.assets/image-20230604171548184.png)

此时为登录界面，输入密码`123456`，进入Ubuntu桌面，如下图：

![image-20230604171711784](mycar使用手册.assets/image-20230604171711784.png)

获取ip地址

**给小车连网，这里可以是wifi或者是手机热点！**

使用快捷键`Ctrl+alt+t`打开终端，输入指令：

~~~
ifconfig
~~~

![image-20230604172233880](mycar使用手册.assets/image-20230604172233880.png)

可以看到我们mycar导航机器人的ip是`192.168.31.66`，后续远程连接时会使用此IP地址。

获取IP地址后，如果不再切换网络，那么后续就不需要使用HDMI采集卡或显示屏了。

#### 3.1.2 SSH远程连接机器人

##### 1.安装ssh客户端

在本地**个人计算机端**请先安装ssh远程连接客户端，指令如下：

~~~
sudo apt-get install openssh-client 
~~~

##### 2.使用ssh远程登录

调用如下指令远程连接MyCar机器人主控：

~~~
ssh ros2ur@192.168.31.66 # ros2ur：用户名 ros2mr: 主机名  这里根据你鲁班猫、树莓派、旭日X3派 ifconfig 看到的ip保持一致
~~~

输入密码：`123456`

成功登陆后将显示如下界面：

![image-20230604174503116](mycar使用手册.assets/image-20230604174503116.png)

到这一步，就可以在此终端中，操作机器人了。

##### 3.ssh使用优化 

每次远程登录时，都需要输入密码，使用不方便，可以借助密钥简化登录过程，实现免密登录，提高操作效率。具

体实现步骤只有两步：

1. 本地生成密钥对；
2. 将公钥上传至远程主机。

**(1).生成密钥对**

本地客户端生成公私钥：（一路回车默认即可）

```
ssh-keygen
```

**(2).公钥上传**

上传指令如下：

```
ssh-copy-id -i ~/.ssh/id_rsa.pub 账号@ip
```

上面这条指令是将本地公钥上传到远程主机的ssh目录下，该目录下有文件authorized_keys保存了公钥内容。

以后再远程登录就无需录入密码了。

#### 3.1.3 搭建VSCode远程开发环境

##### 1.安装插件

启动VScode，首先点击侧边栏的扩展按钮，然后在扩展：商店的搜索栏输入Remote Development并点击同名插件，最后在右侧显示区中点击安装。

![1.1.3_01安装插件](mycar使用手册.assets/1.1.3_01安装插件.PNG)

##### 2.配置远程连接

步骤1：使用快捷键`ctrl + shift + p`打开命令输入窗口，并输入`Remote-SSH:Connect to Host...`，弹出列表中选择与之同名的选项。

![1.1.3_02配置01](mycar使用手册.assets/1.1.3_02配置01.PNG)

步骤2：步骤1完成将弹出一个新的命令窗口如下，选择下拉列表中的 `Add New SSH Host`。

![1.1.3_03配置02](mycar使用手册.assets/1.1.3_03配置02.PNG)

步骤3：步骤2完成又将弹出一个新的命令窗口，在其中输入：`ssh 账号@ip地址`，如下，**在MyCar系列机器人中账号默认为ros2ur**，`192.168.31.66` 则替换为被远程连接主机的ip地址。

![1.1.3_04配置03](mycar使用手册.assets/1.1.3_04配置03.PNG)

步骤4：选择步骤3完成后的弹窗列表中的第一个选项(或直接回车)，即可完成配置，配置成果后会有提示信息。

![1.1.3_05配置04](mycar使用手册.assets/1.1.3_05配置04.PNG)

![1.1.3_06配置05](mycar使用手册.assets/1.1.3_06配置05.PNG)

##### 3.使用

步骤1：点击VSCode侧边栏的`远程资源管理器`，在弹出的服务器列表中选择要连接的服务器，并右击，选择在本窗口或新窗口中实现远程连接。

![1.1.3_08使用02](mycar使用手册.assets/1.1.3_08使用02.PNG)

步骤2：选择菜单栏的`文件`下的`打开文件夹`，在弹窗列表中选择需要打开的文件夹（MyCar中默认的工作空间为ros2_ws）并点击确定即可。

![1.1.3_09使用03](mycar使用手册.assets/1.1.3_09使用03.PNG)

最终，我们就可以像操作本地文件一样实现远程开发了。

### 3.2 机器人启动

#### 3.2.1 环境配置

在VSCode远程开发环境中打开文件夹：/home/ros2ur。

![修改配置文件](mycar使用手册.assets/修改配置文件.PNG)

然后，修改 .bashrc 文件内容，该文件内容如下：

![设置机器人相关类型](mycar使用手册.assets/设置机器人相关类型.PNG)

![image-20250702123904188](mycar导航机器人使用手册.assets/image-20250702123904188.png)

根据底盘类型设置MYCAR_MODEL的值，可选项为arduino、stm32_2w、stm32_4w三种类型，根据雷达类型设置LIDAR的值，可选项由sl_A1和ls_N10两种类型。此处需要您根据自己实车情况自行选择，若使用摄像头功能设置USE_CAM=1,不使用则设为USE_CAM=0。

最后，在终端执行指令：

```
source .bashrc
```

使配置生效。

#### 3.2.2 启动机器人

##### 0.文件名修改

部分车型因为版本更新的问题在打开mycar_bringup.launch.py时无法找到my_usb_cam.launch.py的情况，若遇到该问题，请将/home/ros2ur/ros2_ws/src/mycar/camera/my_usb_cam/launch文件夹下的camera.launch.py名称修改成my_usb_cam.launch.py

下图为修改后的正确格式，如果文件名无误请忽略。

![image-20250702124837610](mycar导航机器人使用手册.assets/image-20250702124837610.png)

##### 1.启动机器人

在VSCode远程开发环境中打开文件夹：/home/ros2ur/ros2_ws。

使用快捷将打开终端，并输入如下指令：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

##### 2.rviz2查看运行结果

在本地计算机打开终端，输入指令：

```
rviz2
```

在启动的rviz2中，做如下操作：

* 将Global Options 中的 Fixed Frame 设置为 odom，将Frame Rate 设置为 5；
* 添加 TF 插件，即可显示机器人坐标系相对关系；
* 添加 LaserScan 插件并将Topic设置为/scan，即可显示雷达数据；
* 添加Odometry插件，并将Topic设置为/odom，即可显示里程计数据；
* 添加Image插件，并将话题设置为/image_raw，即可显示图像数据（图像会有延迟，且延迟较高，属于正常现象）。

![rviz2显示车辆数据](mycar使用手册.assets/rviz2显示车辆数据.PNG)

##### 3.启动键盘控制节点

在本地计算机打开终端，输入指令：

```
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

即可通过键盘上的` i`、`j`、`k`、`l`、`,`等按键控制机器人运动了。

## 4、机器人建图

在ROS2中，SLAM 建图和导航（Navigation2）是紧密相关的任务，通常在机器人系统中同时进行。

SLAM建图的目标是在未知环境中同时进行自主定位和地图构建。它使用传感器数据（如激光雷达、摄像头）来感知周围的环境，并估计机器人的位置和姿态。SLAM算法通过处理和融合传感器数据，生成机器人所处环境的地图。

导航任务的目标是使机器人能够在已知地图或动态环境中进行路径规划和移动控制，实现自主导航。导航系统利用先前建立的地图，结合机器人当前的位置信息，生成到达目标位置的最优路径。导航过程还涉及障碍物避障、局部路径规划、控制指令发送等。ROS提供了导航功能包（Navigation Stack或Navigation2）来实现这些功能。

SLAM建图和导航之间的关系如下：

1. 地图生成：SLAM建图为导航提供了地图数据。建图算法通过对环境进行探测和建模，将传感器数据转化为地图信息。这些地图数据可以被导航系统用于路径规划和障碍物避障。
2. 定位：SLAM建图在过程中估计机器人的位置和姿态，这些估计结果可以被导航系统用于机器人的定位。导航系统可以通过机器人当前的定位信息来规划路径和控制移动。
3. 地图更新：在导航过程中，机器人可能会不断移动并探索新的环境。当机器人探测到新的环境信息时，SLAM建图可以用于更新地图，保持地图的准确性和实时性。

因此，SLAM建图和导航是相互关联的，建立了地图后，导航系统可以使用该地图进行路径规划和移动控制。在实际应用中，SLAM和导航通常被集成到同一个机器人系统中，以实现自主导航的功能。

MyCar导航机器人使用了gmapping、cartographer、slam_toolbox三种算法，接下来将演示三种建图实现。

### 4.1 gmapping建图

#### 4.1.1 启动机器人（远程节点）

将机器人放置在平坦地面上，打开电源开关，使用vscode远程登录到MyCar导航机器人，`Ctrl + ~ `打开终端，输入如下指令，启动机器人：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

#### 4.1.2 启动建图节点（远程节点）

依旧是在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_slam_gmapping gmapping.launch.py 
```

该节点启动后，机器人开始建图。

#### 4.1.3 启动键盘控制节点（本地节点）

在本地新建终端，通过如下指令启动键盘控制节点：

```
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

#### 4.1.4 打开rviz2查看建图结果（本地节点）

启动rviz2，并做如下操作：

* 将Global Options 中的 Fixed Frame 设置为 map，将Frame Rate 设置为 5；
* 添加 TF 插件，即可显示机器人坐标系相对关系；
* 添加 LaserScan 插件并将Topic设置为/scan，即可显示雷达数据；
* 添加Odometry插件，并将Topic设置为/odom，即可显示里程计数据；
* 添加Map插件，并将Topic设置为/map，即可显示地图数据。

![Gmapping建图](mycar使用手册.assets/Gmapping建图.PNG)

#### 4.1.5 地图保存（远程节点）

在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_map_server map_saver.launch.py 
```

正常情况下，将在当前工作空间`ros2_ws`下的`map`目录中，生成`nav.pgm`以及`nav.yaml`两个文件，其中nav.pgm即为地图数据，如下图所示：

![gmapping地图保存](mycar使用手册.assets/gmapping地图保存.PNG)


### 4.2 cartographer建图

#### 4.2.1 启动机器人（远程节点）

将机器人放置在平坦地面上，打开电源开关，使用vscode远程登录到MyCar导航机器人，`Ctrl + ~ `打开终端，输入如下指令，启动机器人：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

#### 4.2.2 启动建图节点（远程节点）

依旧是在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_slam_cartographer cartographer.launch.py 
```

该节点启动后，机器人开始建图。

#### 4.2.3 启动键盘控制节点（本地节点）

在本地新建终端，通过如下指令启动键盘控制节点：

```
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

#### 4.2.4 打开rviz2查看建图结果（本地节点）

启动rviz2，并做如下操作：

* 将Global Options 中的 Fixed Frame 设置为 map，将Frame Rate 设置为 5；
* 添加 TF 插件，即可显示机器人坐标系相对关系；
* 添加 LaserScan 插件并将Topic设置为/scan，即可显示雷达数据；
* 添加Odometry插件，并将Topic设置为/odom，即可显示里程计数据；
* 添加Map插件，并将Topic设置为/map，即可显示地图数据。

![cartographer建图](mycar使用手册.assets/cartographer建图.PNG)

#### 4.2.5 地图保存（远程节点）

在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_map_server map_saver.launch.py 
```

正常情况下，将在当前工作空间`ros2_ws`下的`map`目录中，生成`nav.pgm`以及`nav.yaml`两个文件，重复执行时将覆盖之前的文件，其中nav.pgm即为地图数据，如下图所示：

![cartographer地图保存](mycar使用手册.assets/cartographer地图保存.PNG)


### 4.3 slam_toolbox建图

#### 4.3.1 启动机器人（远程节点）

将机器人放置在平坦地面上，打开电源开关，使用vscode远程登录到MyCar导航机器人，`Ctrl + ~ `打开终端，输入如下指令，启动机器人：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

#### 4.3.2 启动建图节点（远程节点）

依旧是在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_slam_slam_toolbox offline_launch.py 
```

或者

```
. install/setup.bash
ros2 launch mycar_slam_slam_toolbox online_async_launch.py
```

又或者

```
. install/setup.bash
ros2 launch mycar_slam_slam_toolbox online_sync_launch.py 
```

slam_toolbox提供了三种建图方式，先可以使用其中任意一种。

#### 4.3.3 启动键盘控制节点（本地节点）

在本地新建终端，通过如下指令启动键盘控制节点：

```
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

#### 4.3.4 打开rviz2查看建图结果（本地节点）

启动rviz2，并做如下操作：

* 将Global Options 中的 Fixed Frame 设置为 map，将Frame Rate 设置为 5；
* 添加 TF 插件，即可显示机器人坐标系相对关系；
* 添加 LaserScan 插件并将Topic设置为/scan，即可显示雷达数据；
* 添加Odometry插件，并将Topic设置为/odom，即可显示里程计数据；
* 添加Map插件，并将Topic设置为/map，即可显示地图数据。

![slam_toolbox建图](mycar使用手册.assets/slam_toolbox建图.PNG)

#### 4.3.5 地图保存（远程节点）

在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_map_server map_saver.launch.py 
```

正常情况下，将在当前工作空间`ros2_ws`下的`map`目录中，生成`nav.pgm`以及`nav.yaml`两个文件，重复执行时将覆盖之前的文件，其中nav.pgm即为地图数据，如下图所示：

![slam_toolbox地图保存](mycar使用手册.assets/slam_toolbox地图保存.PNG)


综上，三种建图方式，除了各自的建图节点有区别之外，其他流程基本类似。

## 5、机器人导航

### 5.1 导航实现
Nav2（Navigation2）是ROS 2中的导航堆栈，用于实现机器人的自主导航功能。它提供了一套灵活可配置的导航系统，使机器人能够在未知环境中进行路径规划、障碍物避障和目标导航等任务。

导航实现大致流程如下：

#### 5.1.1 启动机器人（远程节点）

将机器人放置在平坦地面上，打开电源开关，使用vscode远程登录到MyCar导航机器人，`Ctrl + ~ `打开终端，输入如下指令，启动机器人：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

#### 5.1.2 启动导航节点（远程节点）

依旧是在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_nav2 nav2.launch.py 
```

#### 5.1.3 打开rviz2进行导航（本地节点）

启动rviz2，并做如下操作：

##### 1.加载导航相关rviz文件

在rviz2中选择菜单栏的`File`并选择`open config`，然后选择ROS2系统自带的rviz文件，如下图所示：

![导航rviz](mycar使用手册.assets/导航rviz.PNG)

##### 2.设置初始位姿

rviz文件打开后，需要手动设置初始位姿。

![image-20230607125804677](mycar使用手册.assets/image-20230607125804677.png)

![image-20230607125847123](mycar使用手册.assets/image-20230607125847123.png)

设置完毕效果如上图所示。

##### 3.设置导航目标点

`Nav2 Goal`给定mycar导航机器人一个目标点。

![导航1](mycar使用手册.assets/导航1.gif)

设置完目标点之后，机器人将自动导航至该目标点。

### 5.2 边建图边导航

机器人也可以实现边建图边导航功能，具体操作如下：

#### 5.2.1 启动机器人（远程节点）

将机器人放置在平坦地面上，打开电源开关，使用vscode远程登录到MyCar导航机器人，`Ctrl + ~ `打开终端，输入如下指令，启动机器人：

```
. install/setup.bash
ros2 launch mycar_bringup bringup.launch.py
```

#### 5.2.2 启动导航节点（远程节点）

在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
ros2 launch mycar_nav2 nav2.launch.py 
```

#### 5.2.3 启动建图节点（远程节点）

依旧是在VSCode中，新建一个终端，输入如下指令：

```
. install/setup.bash
```

然后执行**4、 机器人建图**中的任意一个建图节点。

#### 5.2.4 打开rviz2进行导航（本地节点）

![image-20230607132319846](mycar使用手册.assets/image-20230607132319846.png)

给定MyCar导航机器人的一个导航目标点

![导航建图](mycar使用手册.assets/导航建图.gif)

![导航建图1](mycar使用手册.assets/导航建图1.gif)

可以看到地图在导航的同时也在更新。

## 6、小结

该手册主要介绍了MyCar导航机器人的基本使用，实现了诸如开发环境搭建、机器人启动、建图以及导航等基本功能。该阶段目标是以实操的方式让初学者迅速、简单的上手机器人，以建立对导航的宏观认知。但是另一方面，它基于已经安装、配置好的环境，隐藏了许多实现细节，并也已经解决了开发中的常见问题......如果您想更深入更完整的学习机器人相关知识，请参考我们的《ROS2理论与实践》系列课程。
