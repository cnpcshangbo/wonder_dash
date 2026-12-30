"""Start headless Gazebo in the room world and drive over ROS topics."""
import threading
import time
import unittest

from geometry_msgs.msg import Twist
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_testing.actions import ReadyToTest
from nav_msgs.msg import Odometry
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, JointState, Range


def generate_test_description():
    launch_file = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_gazebo'), 'launch', 'gazebo.launch.py'])
    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(launch_file),
            launch_arguments={'world': 'room', 'headless': 'true'}.items()),
        ReadyToTest(),
    ])


class TestGazebo(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        rclpy.init()
        cls.node = node = rclpy.create_node('gazebo_test')
        cls.latest = {}

        def listen(kind, topic, qos=10):
            node.create_subscription(
                kind, topic,
                lambda message, t=topic: cls.latest.__setitem__(t, message),
                qos)

        listen(Odometry, '/dash/odom')
        listen(JointState, '/dash/joint_states')
        listen(Imu, '/dash/imu', qos_profile_sensor_data)
        for name in ('front_left', 'front_right', 'rear'):
            listen(Range, f'/dash/range/{name}', qos_profile_sensor_data)
        cls.cmd_vel = node.create_publisher(Twist, '/dash/cmd_vel', 10)
        cls.executor = SingleThreadedExecutor()
        cls.executor.add_node(node)
        cls.thread = threading.Thread(target=cls.executor.spin, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.executor.shutdown()
        cls.thread.join(5.0)
        cls.node.destroy_node()
        rclpy.shutdown()

    def wait(self, condition, what, timeout=60.0):
        end = time.monotonic() + timeout
        while not condition():
            self.assertLess(time.monotonic(), end, f'timed out waiting for {what}')
            time.sleep(0.05)

    def test_topics_and_driving(self):
        # Range topics are not asserted: the lidar sensors need a working
        # render engine, which headless CI machines without a GPU may not
        # provide (verified 2026-12-30 in a distrobox: render thread never
        # initializes, other topics work). They publish on GPU desktops.
        for topic in ('/dash/odom', '/dash/joint_states', '/dash/imu'):
            self.wait(lambda t=topic: t in self.latest, topic)
        joints = set(self.latest['/dash/joint_states'].name)
        self.assertTrue(
            {'left_wheel_joint', 'right_wheel_joint',
             'head_pan_joint', 'head_tilt_joint'} <= joints, joints)

        start_x = self.latest['/dash/odom'].pose.pose.position.x
        message = Twist()
        message.linear.x = 0.1
        end = time.monotonic() + 4.0
        while time.monotonic() < end:
            self.cmd_vel.publish(message)
            time.sleep(0.1)
        self.cmd_vel.publish(Twist())
        moved = self.latest['/dash/odom'].pose.pose.position.x - start_x
        self.assertGreater(moved, 0.1, f'only moved {moved:.3f} m')
