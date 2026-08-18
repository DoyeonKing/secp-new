import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction, RegisterEventHandler
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessStart
from ament_index_python.packages import get_package_share_directory


from launch_ros.actions import Node

def generate_launch_description():
    this_pkg = get_package_share_directory('demo_gazebo_sim')
    ##功能包
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    world_file = os.path.join(this_pkg, 'world', 'house.sdf')
    ## ros2 launch ros_gz_sim.launch.py gz_args:="-v 4 -r vosualization_demo.sdf"
    gz_sim = IncludeLaunchDescription(
        launch_description_source = PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': '-r ' + world_file}.items(),)

    #RVIZ
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(this_pkg, 'rviz', 'house.rviz')],
        prefix=['env LIBGL_ALWAYS_SOFTWARE=1'],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    #Bridge
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/model/mycar/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist',
            '/model/mycar/odometry@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/model/mycar/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/world/empty/model/mycar/joint_state@sensor_msgs/msg/JointState@gz.msgs.Model',
            '/clock@rosgraph_msgs/msg/Clock@gz.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan',
            '/scan/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked',
            '/image_raw@sensor_msgs/msg/Image@gz.msgs.Image',
            '/camera_info@sensor_msgs/msg/CameraInfo@gz.msgs.CameraInfo',
            '/depth_camera@sensor_msgs/msg/Image@gz.msgs.Image',
            '/depth_camera/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked',
        ],
        parameters=[
            {'qos_overrides./model/mycar.subscriber.reliability': 'reliable'}
            ],
        remappings=[
            ('/model/mycar/cmd_vel', '/cmd_vel'),
            ('/model/mycar/tf', '/tf'),
            ('/model/mycar/odometry', '/odom'),
            ('/world/empty/model/mycar/joint_state', '/joint_states'),],
        output='screen'
    )

    #加载robot_description
    robot_desc_launch = IncludeLaunchDescription(
        launch_description_source = PythonLaunchDescriptionSource(
            launch_file_path= os.path.join(get_package_share_directory('mycar_description'), 'launch', 'mycar_desc_sim.launch.py')
        )
    )
    #生成机器人模型
    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'mycar', '-x', '-4.0', '-y', '1.0', '-z', '0.01', '-topic', "/robot_description"],
    )

    # 延迟spawn，等待Gazebo和robot_state_publisher准备好
    spawn_delayed = TimerAction(
        period=3.0,
        actions=[spawn]
    )

    return LaunchDescription([
        gz_sim,
        robot_desc_launch,
        spawn_delayed,  # 使用延迟的spawn
        DeclareLaunchArgument('rviz', default_value='true',
        description='Open RVIZ automatically'),
        bridge,
        rviz,
    ])