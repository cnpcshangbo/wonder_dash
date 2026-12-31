"""Start headless Gazebo in the room world and drive over ROS topics.

Motion intervals are measured in simulation time (odometry header
stamps), not wall time: Gazebo's real-time factor is only a target, so
a wall-clock drive can cover far less ground on a loaded machine.
Wall-clock timeouts remain, to catch a stalled simulator.
"""
import math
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

RANGE_TOPICS = tuple(
    f'/dash/range/{name}' for name in ('front_left', 'front_right', 'rear'))


def generate_test_description():
    launch_file = PathJoinSubstitution(
        [FindPackageShare('wonder_dash_gazebo'), 'launch', 'gazebo.launch.py'])
    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(launch_file),
            launch_arguments={'world': 'room', 'headless': 'true'}.items()),
        ReadyToTest(),
    ])


def stamp_seconds(message):
    stamp = message.header.stamp
    return stamp.sec + stamp.nanosec * 1e-9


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
        for topic in RANGE_TOPICS:
            listen(Range, topic, qos_profile_sensor_data)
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

    def odom(self):
        return self.latest['/dash/odom']

    def publish_for_sim_seconds(self, message, seconds, timeout=120.0):
        """Publish message until odometry time advances by seconds."""
        start = stamp_seconds(self.odom())
        end = time.monotonic() + timeout
        while stamp_seconds(self.odom()) - start < seconds:
            self.assertLess(
                time.monotonic(), end,
                f'simulator stalled: odometry time advanced only '
                f'{stamp_seconds(self.odom()) - start:.2f} of {seconds} s')
            self.cmd_vel.publish(message)
            time.sleep(0.05)

    def assert_stops(self):
        """Publish a stop command; velocity must reach ~0 and stay put."""
        stop = Twist()
        # Deceleration limit is 0.5 m/s^2, so 0.1 m/s stops in ~0.2 sim s;
        # allow 3 sim s for the velocity to settle near zero.
        start = stamp_seconds(self.odom())
        end = time.monotonic() + 120.0
        while True:
            self.cmd_vel.publish(stop)
            twist = self.odom().twist.twist
            if (abs(twist.linear.x) < 0.005
                    and abs(twist.linear.y) < 0.005
                    and abs(twist.angular.z) < 0.01):
                break
            self.assertLess(
                stamp_seconds(self.odom()) - start, 3.0,
                f'still moving 3 sim s after stop command: '
                f'vx={twist.linear.x:.3f} wz={twist.angular.z:.3f}')
            self.assertLess(time.monotonic(), end, 'simulator stalled')
            time.sleep(0.05)
        position = self.odom().pose.pose.position
        settled = (position.x, position.y)
        self.publish_for_sim_seconds(stop, 2.0)
        position = self.odom().pose.pose.position
        drift = math.hypot(position.x - settled[0], position.y - settled[1])
        self.assertLess(
            drift, 0.01, f'moved {drift:.3f} m in 2 sim s after stopping')

    def test_1_topics_driving_and_stopping(self):
        for topic in ('/dash/odom', '/dash/joint_states', '/dash/imu'):
            self.wait(lambda t=topic: t in self.latest, topic)
        joints = set(self.latest['/dash/joint_states'].name)
        self.assertTrue(
            {'left_wheel_joint', 'right_wheel_joint',
             'head_pan_joint', 'head_tilt_joint'} <= joints, joints)

        start_x = self.odom().pose.pose.position.x
        message = Twist()
        message.linear.x = 0.1
        self.publish_for_sim_seconds(message, 4.0)
        moved = self.odom().pose.pose.position.x - start_x
        self.assertGreater(moved, 0.1, f'only moved {moved:.3f} m')
        self.assert_stops()

    def test_2_range_topics(self):
        # The gpu_lidar sensors need a working render engine, which
        # headless machines without a GPU may not provide; then the
        # streams stay silent while other topics work. Skip explicitly
        # in that case, but validate all three streams when they flow.
        end = time.monotonic() + 30.0
        while not all(topic in self.latest for topic in RANGE_TOPICS):
            if time.monotonic() >= end:
                missing = [t for t in RANGE_TOPICS if t not in self.latest]
                if len(missing) == len(RANGE_TOPICS):
                    self.skipTest(
                        'no range streams available (rendering?)')
                # Some streams flow, so rendering works; a missing one
                # is a sensor/bridge regression, not a skip.
                self.fail(f'range streams missing: {missing}')
            time.sleep(0.05)

        for topic in RANGE_TOPICS:
            message = self.latest[topic]
            self.assertAlmostEqual(message.min_range, 0.062, places=3)
            self.assertAlmostEqual(message.max_range, 0.30, places=3)
            # No-return must be +inf like the real driver, never the
            # bridge's finite max_range + 1.0 sentinel.
            self.assertTrue(
                math.isinf(message.range)
                or message.min_range <= message.range <= message.max_range,
                f'{topic}: range {message.range} outside '
                f'[{message.min_range}, {message.max_range}] and not inf')

        # Obstacle-dependent reading: the room wall ahead is beyond
        # max_range at spawn, so the front sensors read +inf; driving
        # toward it must produce a finite in-range reading.
        message = Twist()
        message.linear.x = 0.1
        end = time.monotonic() + 180.0
        while True:
            front = [self.latest[t].range for t in RANGE_TOPICS[:2]]
            if any(math.isfinite(value) for value in front):
                break
            self.assertLess(
                time.monotonic(), end,
                f'front range never became finite driving at the wall: '
                f'{front}')
            self.cmd_vel.publish(message)
            time.sleep(0.05)
        self.assert_stops()
        for topic in RANGE_TOPICS[:2]:
            value = self.latest[topic].range
            if math.isfinite(value):
                self.assertGreaterEqual(value, 0.062)
                self.assertLessEqual(value, 0.30)
        # The wall behind is still far beyond max_range.
        self.assertTrue(
            math.isinf(self.latest[RANGE_TOPICS[2]].range),
            f'rear range {self.latest[RANGE_TOPICS[2]].range}, expected inf')
