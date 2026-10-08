import os
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    package_name = 'auto_serial_bridge'
    source_config = '/home/rc4/fruit_ws/src/auto_serial_bridge/config/protocol.yaml'
    if os.path.exists(source_config):
        protocol_path = source_config
    else:
        pkg_share = get_package_share_directory(package_name)
        protocol_path = os.path.join(pkg_share, 'config', 'protocol.yaml')

    with open(protocol_path, 'r', encoding='utf-8') as f:
        protocol_config = yaml.safe_load(f)
    node_params = dict(protocol_config['serial_controller']['ros__parameters'])

    use_sim_time = LaunchConfiguration('use_sim_time')
    port = LaunchConfiguration('port')
    baudrate = LaunchConfiguration('baudrate')
    log_level = LaunchConfiguration('log_level')

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation clock if true',
    )
    port_arg = DeclareLaunchArgument(
        'port',
        default_value=str(node_params.get('port', '/dev/ttyACM0')),
        description='Serial device path',
    )
    baudrate_arg = DeclareLaunchArgument(
        'baudrate',
        default_value=str(node_params.get('baudrate', 115200)),
        description='Serial baud rate',
    )
    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Logging level for serial_controller',
    )

    node_params['port'] = port
    node_params['baudrate'] = baudrate

    serial_node = Node(
        package=package_name,
        executable='serial_node',
        name='serial_controller',
        output='screen',
        emulate_tty=True,
        parameters=[node_params, {'use_sim_time': use_sim_time}],
        # 只调整本节点的日志级别，不影响 rcl/rmw
        arguments=[
            '--ros-args', '--log-level',
            ['serial_controller:=', log_level],
        ],
    )

    ld = LaunchDescription()
    ld.add_action(use_sim_time_arg)
    ld.add_action(port_arg)
    ld.add_action(baudrate_arg)
    ld.add_action(log_level_arg)
    ld.add_action(serial_node)
    return ld
