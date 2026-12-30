# wonder_dash_gazebo

Gazebo (Harmonic, ROS 2 Jazzy first) simulation of the Wonder Workshop Dash.
Unofficial, not affiliated with Wonder Workshop.

```bash
ros2 launch wonder_dash_gazebo gazebo.launch.py            # empty floor, GUI
ros2 launch wonder_dash_gazebo gazebo.launch.py world:=room
ros2 launch wonder_dash_gazebo gazebo.launch.py headless:=true
```

The simulated robot uses the same topics as the real driver, so code written
against the robot runs unchanged:

| Topic | Type | Direction |
|---|---|---|
| `/dash/cmd_vel` | `geometry_msgs/Twist` | in (Twist only, no TwistStamped) |
| `/dash/odom` | `nav_msgs/Odometry` | out, plus `odom -> base_link` on `/tf` |
| `/dash/imu` | `sensor_msgs/Imu` | out |
| `/dash/range/front_left`, `front_right`, `rear` | `sensor_msgs/Range` | out, 0.062-0.30 m |
| `/dash/joint_states` | `sensor_msgs/JointState` | out, 4 joints |

Velocity and acceleration limits match the driver configuration and the fake
backend. The head is held at 0: the real driver has no head command
interface, so simulation does not expose one either.

## What is not simulated

This package bypasses the driver node (DiffDrive drives the wheels
directly), so driver-only behaviour is absent: the DriveDistance/Turn
actions, e_stop, set_light/play_sound, buttons, diagnostics, and the
cmd_timeout/pause/settle safety logic. Use the fake backend
(`wonder_dash_bringup` with `backend:=fake`) to test driver logic; use
Gazebo to test physics, environment interaction, and navigation algorithms.

The range sensors are `gpu_lidar` sensors (Harmonic has no CPU lidar)
and need a working Gazebo render engine (a GPU desktop, or software GL
that ogre2 can initialize). On headless machines without one they stay
silent while the other topics work. A no-return reading is `+inf`,
matching the real driver; the bridge's finite `max_range + 1.0`
sentinel is normalized away before publishing (the raw bridged topics
are `/dash/range_raw/*`).

The model geometry is approximate (see `wonder_dash_description`), so
simulation results are approximate too and must not be used to calibrate
real-robot parameters. One robot only; frame prefix is not supported in
simulation yet.
