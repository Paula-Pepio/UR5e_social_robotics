"""Start the Teacher-side gesture server and the table transform."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_share = Path(get_package_share_directory('ur5e_gesture_control'))
    workspace_motions = (
        package_share.parents[3] / 'src' / 'ur5e_gesture_control' / 'motions'
    )
    # Classroom gestures are copied into the workspace source tree.  The
    # installed package remains a useful fallback outside a colcon workspace.
    default_gestures_dir = workspace_motions if workspace_motions.is_dir() else package_share / 'motions'
    gestures_dir = LaunchConfiguration('gestures_dir')
    execute = LaunchConfiguration('execute')
    publish_table_tf = LaunchConfiguration('publish_table_tf')
    return LaunchDescription([
        DeclareLaunchArgument(
            'gestures_dir',
            default_value=str(default_gestures_dir),
            description='Teacher directory containing gesture YAML files'),
        DeclareLaunchArgument('execute', default_value='false'),
        DeclareLaunchArgument('publish_table_tf', default_value='true'),
        Node(
            package='tf2_ros', executable='static_transform_publisher',
            name='gesture_table_tf', output='screen',
            condition=IfCondition(publish_table_tf),
            arguments=['0', '0', '0', '0', '0', '1', '0', 'base_link', 'table'],
        ),
        Node(
            package='ur5e_gesture_control', executable='ur5e_gesture_server',
            name='ur5e_gesture_server', output='screen',
            parameters=[{
                'gestures_dir': gestures_dir,
                'execute': ParameterValue(execute, value_type=bool),
            }],
        ),
    ])
