import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
from ament_index_python.packages import get_package_share_directory

from launch_ros.actions import Node

def generate_launch_description():
    this_pkg = get_package_share_directory('demo_gazebo_sim')
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    world_file = os.path.join(this_pkg, 'world', 'empty_test.sdf')

    # 启动 Gazebo
    gz_sim = IncludeLaunchDescription(
        launch_description_source = PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': '-r ' + world_file}.items(),)

    # Bridge - 桥接 Gazebo 和 ROS2
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/model/mycar/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist',
            '/model/mycar/odometry@nav_msgs/msg/Odometry@gz.msgs.Odometry',
            '/model/mycar/tf@tf2_msgs/msg/TFMessage@gz.msgs.Pose_V',
            '/clock@rosgraph_msgs/msg/Clock@gz.msgs.Clock',
        ],
        remappings=[
            ('/model/mycar/cmd_vel', '/cmd_vel'),
            ('/model/mycar/tf', '/tf'),
            ('/model/mycar/odometry', '/odom'),
        ],
        output='screen'
    )

    # 加载 robot_description
    robot_desc_launch = IncludeLaunchDescription(
        launch_description_source = PythonLaunchDescriptionSource(
            launch_file_path= os.path.join(get_package_share_directory('mycar_description'), 'launch', 'mycar_desc_sim.launch.py')
        )
    )

    # 生成机器人模型
    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'mycar', '-x', '0.0', '-y', '0.0', '-z', '0.1', '-topic', "/robot_description"],
    )

    # 延迟 5 秒生成机器人，确保 Gazebo 完全启动
    spawn_delayed = TimerAction(
        period=5.0,
        actions=[spawn]
    )

    # RViz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(this_pkg, 'rviz', 'house.rviz')],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    return LaunchDescription([
        gz_sim,
        robot_desc_launch,
        bridge,
        spawn_delayed,
        DeclareLaunchArgument('rviz', default_value='true',
        description='Open RVIZ automatically'),
        rviz,
    ])
