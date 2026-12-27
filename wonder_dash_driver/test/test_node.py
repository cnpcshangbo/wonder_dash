"""The ROS node, where a unit test is enough. The launch tests cover the rest."""
import time
from types import SimpleNamespace

import pytest

rclpy = pytest.importorskip('rclpy')


@pytest.fixture
def node():
    from wonder_dash_driver.node import DashNode
    rclpy.init(args=['--ros-args', '-p', 'backend:=fake'])
    dash = DashNode()
    yield dash
    dash.shutdown()
    dash.destroy_node()
    rclpy.shutdown()


def test_a_lost_connection_warns_that_the_robot_may_drive_on(node, monkeypatch):
    warnings = []
    monkeypatch.setattr(node.get_logger(), 'warning', lambda text, **_: warnings.append(text))
    node._on_poll()
    assert not warnings
    node.link.drop()
    node._on_poll()
    assert len(warnings) == 1 and 'keep moving' in warnings[0]


def test_diagnostics_say_that_cmd_vel_has_to_pause(node, monkeypatch):
    from diagnostic_msgs.msg import DiagnosticStatus
    sent = []
    monkeypatch.setattr(node, '_diagnostics_pub', SimpleNamespace(publish=sent.append))
    monkeypatch.setattr(node.core, 'blocked_reason', lambda: '')
    node._on_poll()
    node.core._refused, node.core._velocity_stamp = True, time.monotonic()
    node._on_diagnostics()
    assert 'cmd_vel to pause' in sent[0].status[0].message
    assert sent[0].status[0].level == DiagnosticStatus.WARN


def test_only_a_restarted_driver_finds_the_restart_file(node, tmp_path):
    file = tmp_path / 'made_by_the_first_driver'
    assert not node._restarted(file)
    assert node._restarted(file)
    assert node._restarted(tmp_path / 'missing' / 'file')       # unknown, so be careful
