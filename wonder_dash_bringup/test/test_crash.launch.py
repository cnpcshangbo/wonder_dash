"""Kill the driver while the robot drives. It has to come back without driving on."""
import os
import signal
import time
import unittest

from geometry_msgs.msg import Twist
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessStart
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_testing.actions import ReadyToTest
from nav_msgs.msg import Odometry
import rclpy

PIDS = []       # of every driver process that was started


def remember(event, _context):
    if 'dash_driver' in event.process_name:
        PIDS.append(event.pid)


def generate_test_description():
    launch_file = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_bringup'), 'launch', 'dash.launch.py'])
    return LaunchDescription([
        RegisterEventHandler(OnProcessStart(on_start=remember)),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(launch_file),
                                 launch_arguments={'backend': 'fake'}.items()),
        ReadyToTest(),
    ])


class TestCrash(unittest.TestCase):

    def setUp(self):
        rclpy.init()
        self.node = rclpy.create_node('crash_test')
        self.speeds = []
        self.node.create_subscription(
            Odometry, '/dash/odom', lambda m: self.speeds.append(m.twist.twist.linear.x), 10)
        self.cmd_vel = self.node.create_publisher(Twist, '/dash/cmd_vel', 10)

    def tearDown(self):
        self.node.destroy_node()
        rclpy.shutdown()

    def drive_until(self, condition, what, timeout=15.0):
        message = Twist()
        message.linear.x = 0.15
        end = time.monotonic() + timeout
        while not condition():
            self.assertLess(time.monotonic(), end, f'timed out waiting for {what}')
            self.cmd_vel.publish(message)
            rclpy.spin_once(self.node, timeout_sec=0.05)

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=0.05)

    def test_the_driver_returns_but_does_not_drive_on(self):
        self.drive_until(lambda: self.speeds, 'the first driver')
        self.wait(4.0)
        self.drive_until(lambda: self.speeds[-1] > 0.1, 'the robot to drive')
        os.kill(PIDS[0], signal.SIGKILL)
        self.wait(0.5)
        self.speeds.clear()
        self.drive_until(lambda: self.speeds, 'the second driver')
        self.assertEqual(len(PIDS), 2)
        end = time.monotonic() + 5.0        # past settle_time, with commands all along
        self.drive_until(lambda: time.monotonic() > end, 'five seconds')
        self.assertEqual(set(self.speeds), {0.0})
        self.wait(0.7)
        self.drive_until(lambda: self.speeds[-1] > 0.1, 'the robot to drive again')
