import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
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
        arguments=['-d', os.path.join(this_pkg, 'rviz', 'demo.rviz')],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    #Bridge
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/model/vehicle_blue/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist',
            '/model/vehicle_blue/odometry@nav_msgs/msg/Odometry@gz.msgs.Odometry',
            '/model/vehicle_blue/tf@tf2_msgs/msg/TFMessage@gz.msgs.Pose_V',
        ],
        parameters=[
            {'qos_overrides./model/vehicle_blue.subscriber.reliability': 'reliable'}
            ],
        remappings=[
            ('/model/vehicle_blue/cmd_vel', '/cmd_vel'),
            ('/model/vehicle_blue/tf', '/tf'),],
        output='screen'
    )

    return LaunchDescription([
        gz_sim,
        DeclareLaunchArgument('rviz', default_value='true', 
        description='Open RVIZ automatically'),
        bridge,
        rviz,
    ])