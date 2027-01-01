#!/usr/bin/env python3
"""Republish bridged range readings with the real driver's semantics.

The Jazzy ros_gz_bridge LaserScan->Range converter turns a no-return
sample (+inf in Gazebo) into max_range + 1.0. The real driver publishes
+inf when nothing is seen (protocol.reflectance_to_range), and clients
may test for clear space with isinf(). Bridge output therefore lands on
/dash/range_raw/* and this node republishes /dash/range/* with any
reading beyond max_range (including the bridge sentinel) restored to
+inf. Radiation type and field of view are also set to the driver's
values, which the bridge does not carry over.
"""
import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Range

NAMES = ('front_left', 'front_right', 'rear')
# Match wonder_dash_driver.node.RANGE_FOV.
FIELD_OF_VIEW = 0.5


def normalize(message):
    """Return a copy of a bridged Range with driver no-return semantics."""
    out = Range()
    out.header = message.header
    out.radiation_type = Range.INFRARED
    out.field_of_view = FIELD_OF_VIEW
    out.min_range = message.min_range
    out.max_range = message.max_range
    if math.isnan(message.range) or message.range > message.max_range:
        out.range = math.inf
    elif message.range < message.min_range:
        # Includes -inf (too close): clamp to min_range so clients
        # never read a below-range obstacle as clear space.
        out.range = message.min_range
    else:
        out.range = message.range
    return out


class RangeNormalizer(Node):

    def __init__(self):
        super().__init__('range_normalizer')
        for name in NAMES:
            publisher = self.create_publisher(
                Range, f'/dash/range/{name}', qos_profile_sensor_data)
            self.create_subscription(
                Range, f'/dash/range_raw/{name}',
                lambda message, pub=publisher: pub.publish(
                    normalize(message)),
                qos_profile_sensor_data)


def main():
    rclpy.init()
    node = RangeNormalizer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        # rclpy's SIGINT handler may already have shut the context down.
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
