"""Launch file for auto_serial_bridge lower-controller serial bridge."""

import os
import yaml

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_name = 'auto_serial_bridge'
    protocol_config_path = os.path.join(
        get_package_share_directory(package_name), 'config', 'protocol.yaml'
    )

    with open(protocol_config_path, 'r', encoding='utf-8') as f:
        node_params = yaml.safe_load(f)
    for key in ('serial_controller', 'ros__parameters'):
        if not isinstance(node_params, dict) or key not in node_params:
            raise ValueError(
                f'{protocol_config_path}: expected serial_controller.ros__parameters mapping'
            )
        node_params = node_params[key]
    if not isinstance(node_params, dict):
        raise ValueError(
            f'{protocol_config_path}: expected serial_controller.ros__parameters mapping'
        )
    port = node_params.get('port')
    baudrate = node_params.get('baudrate')
    if not isinstance(port, str) or not port.strip():
        raise ValueError(f'{protocol_config_path}: port must be a non-empty string')
    if type(baudrate) is not int or not 0 < baudrate <= 0xFFFFFFFF:
        raise ValueError(f'{protocol_config_path}: baudrate must be a positive uint32 integer')

    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)

    serial_node = Node(
        package=package_name,
        executable='serial_node',
        name='serial_controller',
        output='screen',
        emulate_tty=True,
        parameters=[node_params, {'use_sim_time': use_sim_time}],
        arguments=[
            '--ros-args', '--log-level',
            ['serial_controller:=', LaunchConfiguration('log_level')],
        ],
    )

    declare_log_level = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Logging level for serial_controller',
    )
    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation clock if true',
    )

    return LaunchDescription([
        declare_log_level,
        declare_use_sim_time,
        serial_node,
    ])
