"""Start the driver and publish the robot model."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import (
    Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    arguments = [
        DeclareLaunchArgument(
            'backend', default_value='ble', choices=['ble', 'fake'],
            description='ble for a real robot, fake for a simulated one'),
        DeclareLaunchArgument(
            'address', default_value='',
            description='Bluetooth address; empty connects to the first Dash found'),
        DeclareLaunchArgument(
            'namespace', default_value='dash', description='Namespace of all topics'),
        DeclareLaunchArgument(
            'frame_prefix', default_value='',
            description='Prepended to every frame name, for several robots'),
        DeclareLaunchArgument(
            'params_file',
            default_value=PathJoinSubstitution(
                [FindPackageShare('wonder_dash_bringup'), 'config', 'dash.yaml']),
            description='Driver settings'),
    ]
    namespace = LaunchConfiguration('namespace')
    prefix = LaunchConfiguration('frame_prefix')
    model = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_description'), 'urdf', 'wonder_dash.urdf.xacro'])
    urdf = Command([FindExecutable(name='xacro'), ' ', model, ' prefix:=', prefix])

    driver = Node(
        package='wonder_dash_driver', executable='dash_driver', namespace=namespace,
        output='screen',
        # A crashed driver leaves the robot driving. Starting again stops it.
        respawn=True, respawn_delay=1.0,
        parameters=[LaunchConfiguration('params_file'), {
            'backend': LaunchConfiguration('backend'),
            'address': ParameterValue(LaunchConfiguration('address'), value_type=str),
            'frame_prefix': ParameterValue(prefix, value_type=str),
        }])
    model_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        namespace=namespace,
        parameters=[{'robot_description': ParameterValue(urdf, value_type=str)}])
    return LaunchDescription([*arguments, driver, model_publisher])
