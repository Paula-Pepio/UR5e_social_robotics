"""Start the local gesture manager and, optionally, the table transform."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory
from pathlib import Path
import re


def gesture_manager(context):
    value = LaunchConfiguration('gesture_file').perform(context)
    path = Path(value).expanduser()
    if not path.is_absolute():
        if not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.yaml)?', value):
            raise ValueError('gesture_file must be a gesture name or an absolute YAML path')
        name = value if value.endswith('.yaml') else value + '.yaml'
        path = Path(get_package_share_directory('ur5e_gesture_control')) / 'motions' / name
    if not path.is_file():
        raise ValueError(f'Gesture file not found: {path}. Rebuild and source the workspace.')
    return [Node(
        package='social_robot_behaviors', executable='gesture_manager_node',
        output='screen', parameters=[{
            'gesture_file': str(path),
            'execute': ParameterValue(LaunchConfiguration('execute'), value_type=bool),
        }],
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gesture_file', default_value='my_gesture_moveit.yaml',
                              description='Gesture name or absolute YAML path'),
        DeclareLaunchArgument('execute', default_value='false'),
        DeclareLaunchArgument('publish_table_tf', default_value='true'),
        Node(
            package='tf2_ros', executable='static_transform_publisher',
            name='gesture_table_tf', output='screen',
            condition=IfCondition(LaunchConfiguration('publish_table_tf')),
            arguments=['0', '0', '0', '0', '0', '1', '0', 'base_link', 'table'],
        ),
        OpaqueFunction(function=gesture_manager),
    ])
