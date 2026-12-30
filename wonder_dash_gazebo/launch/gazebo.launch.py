"""Start Gazebo with a simulated Dash on the real driver's topics."""
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def _setup(context):
    world = LaunchConfiguration('world').perform(context)
    headless = LaunchConfiguration('headless').perform(context) == 'true'
    world_path = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_gazebo'), 'worlds', f'{world}.sdf'])
    # -r runs immediately; -s is server-only (no GUI) for headless/CI.
    gz_args = ['-r '] + (['-s '] if headless else []) + [world_path]
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution(
            [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])),
        launch_arguments={'gz_args': gz_args}.items())

    model = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_description'), 'urdf',
         'wonder_dash.urdf.xacro'])
    urdf = Command([FindExecutable(name='xacro'), ' ', model, ' gazebo:=true'])
    model_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        namespace='dash',
        parameters=[{
            'robot_description': ParameterValue(urdf, value_type=str),
            'use_sim_time': True,
        }])
    # The body collision box bottom is 8 mm above the floor; spawn slightly
    # high and let it settle instead of starting interpenetrated.
    spawn = Node(
        package='ros_gz_sim', executable='create',
        arguments=['-topic', '/dash/robot_description',
                   '-name', 'wonder_dash', '-z', '0.01'],
        parameters=[{'use_sim_time': True}], output='screen')
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge',
        parameters=[{
            'config_file': PathJoinSubstitution(
                [FindPackageShare('wonder_dash_gazebo'), 'config',
                 'bridge.yaml']),
            'use_sim_time': True,
        }],
        output='screen')
    # Restore +inf no-return semantics on /dash/range/* (bridge.yaml).
    range_normalizer = Node(
        package='wonder_dash_gazebo', executable='range_normalizer.py',
        parameters=[{'use_sim_time': True}], output='screen')
    rviz = Node(
        package='rviz2', executable='rviz2',
        condition=IfCondition(LaunchConfiguration('rviz')),
        parameters=[{'use_sim_time': True}])
    return [gazebo, model_publisher, spawn, bridge, range_normalizer, rviz]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value='empty', choices=['empty', 'room'],
            description='empty floor, or a 4x4 m room with boxes'),
        DeclareLaunchArgument(
            'headless', default_value='false', choices=['true', 'false'],
            description='server-only Gazebo, no GUI'),
        DeclareLaunchArgument(
            'rviz', default_value='false', choices=['true', 'false'],
            description='also start RViz'),
        OpaqueFunction(function=_setup),
    ])
