"""Unit-test the range no-return normalization without Gazebo.

The launch test can only check the published range streams when a
render engine is available, and it skips on headless machines without
one. The normalization itself needs no simulator, so it is tested
here directly: the Jazzy bridge's finite max_range + 1.0 sentinel
(and +inf / NaN) must come back as +inf, matching the real driver,
while finite in-range readings pass through unchanged.
"""
import importlib.util
import math
from pathlib import Path

from sensor_msgs.msg import Range

SCRIPT = Path(__file__).parents[1] / 'scripts' / 'range_normalizer.py'
_spec = importlib.util.spec_from_file_location('range_normalizer', SCRIPT)
range_normalizer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(range_normalizer)
normalize = range_normalizer.normalize


def bridged(value):
    message = Range()
    message.header.frame_id = 'range_front_left_link'
    message.min_range = 0.062
    message.max_range = 0.30
    message.range = value
    return message


def test_no_return_becomes_infinity():
    # 1.30 is the Jazzy bridge sentinel: max_range + 1.0.
    for value in (1.30, math.inf, math.nan):
        assert math.isinf(normalize(bridged(value)).range), value


def test_finite_readings_pass_through():
    for value in (0.062, 0.15, 0.30):
        assert normalize(bridged(value)).range == value


def test_driver_fields_are_set():
    out = normalize(bridged(0.15))
    assert out.header.frame_id == 'range_front_left_link'
    assert out.radiation_type == Range.INFRARED
    assert out.field_of_view == 0.5
    assert out.min_range == 0.062
    assert out.max_range == 0.30


def test_below_range_clamps_to_min_range():
    for value in (-math.inf, -1.0, 0.0, 0.03):
        assert normalize(bridged(value)).range == 0.062, value
