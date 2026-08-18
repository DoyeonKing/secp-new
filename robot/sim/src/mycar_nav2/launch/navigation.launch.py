import os

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory


'''
你敲 ros2 launch mycar_nav2 navigation.launch.py
        │
        ▼
navigation.launch.py 的 generate_launch_description() 被调用
        │  它创建 IncludeLaunchDescription，指向 nav2_bringup 的 bringup_launch.py
        ▼
bringup_launch.py（官方总开关，读我们传的 3 个参数）
        │  内部又包了两个 launch：
        ├─ localization_launch.py   → map_server + amcl（定位）
        └─ navigation_launch.py     → planner + controller + bt_navigator + behavior
        │  这两个子 launch 通过 params_file 读你的 nav2_params_amcl.yaml，
        │  把参数塞给每一个节点（15 个段名 = 15 个节点的配置）
        ▼
lifecycle_manager 按顺序 activate 所有节点 → 导航栈跑起来

'''

def generate_launch_description():
    # 1. 找到两个包在install的路径
    pkg_mycar_nav2 = get_package_share_directory('mycar_nav2')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')

    # 2. 地图和参数文件绝对路径
    map_file = '/home/xiaojindaodao/secp-new/robot/sim/maps/house_map.yaml'
    params_file = os.path.join(pkg_mycar_nav2, 'config', 'nav2_params_amcl.yaml')

    # 3. 包含nav2官方总开关 launch，把三样东西传进去
    bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup,'launch','bringup_launch.py')
        ),
        launch_arguments = {
            'map': map_file,
            'params_file':params_file,
            'use_sim_time':'true',
        }.items(),
    )

    return LaunchDescription([
        bringup
    ])