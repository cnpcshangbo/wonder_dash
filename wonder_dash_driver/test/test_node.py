"""The ROS node, where a unit test is enough. The launch tests cover the rest."""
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
