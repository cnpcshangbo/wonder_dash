# Driver tests on a real robot

## The driver on main

One Dash, 2026-12-30, ROS 2 Jazzy in a container on Fedora. Since release 0.1.0 the driver has a
new way to find the robot (commit 9b3e260): with no `address` set, it compares all the robots it
hears and skips a Dot or a Cue. The search was logged and the drives were recorded. Distances and
angles come from the robot's own sensors, times from when the computer received the data. No tape
was used, and nobody has repeated this independently.

Finding the robot worked. Without an address the driver connected to the right Dash. Then we
cut the connection from the computer while the robot stood still. After 2.4 s it was connected to
the same Dash again. No other robot was in reach, so skipping a Dot and choosing between two
robots have still only been tested without a robot.

The six moves were not completed. A script was to make six short moves, with `address` set,
and check after each one that Dash stood still within 1 s of the last `cmd_vel`. It gave up twice
because that took too long: at the third move of the first try and at the fifth of the second.

| Try | Move | In all | After the last `cmd_vel` | Still after |
|---|---|---|---|---|
| 1 | 0.1 m/s, blocked | 0.323 m by the wheels, too much | 6.6 cm by the wheels | 0.76 s |
| 1 | `angular.z` 0.5, bump reported | 103.8° left | 34° | 0.96 s |
| 1 | `angular.z` -0.5 | 98.8° right | 25° | **1.04 s** |
| 2 | 0.1 m/s | 0.324 m | 7.1 cm | 0.82 s |
| 2 | `angular.z` 0.5 | 93.4° left | 19° | 0.74 s |
| 2 | `angular.z` -0.5 | 95.2° right | 21° | 0.98 s |
| 2 | 0.1 m/s | 0.325 m | 6.6 cm | 0.82 s |
| 2 | `angular.z` 0.5 | 95.5° left | 24° | **1.30 s** |

The floor wasn't clear, and Dash ran into something. In the first move its right wheel stood
still after 0.20 m, while the left one went on to 0.45 m and the robot didn't turn. The odometry
averages the two wheels. In the second move the robot reported a bump or a stalled wheel. The front
infrared sensors showed 0.06 m in all three moves of the first try, which is what they show when
they touch something. The driver doesn't stop for any of this, and our script didn't check it.

For the second try Dash was picked up and put down again. In its first four moves the wheels turned
as they should and no bump was reported, and all four met the limit. In the fifth the front sensors
showed 0.06 m again. On 2026-12-28 they had seen nothing at all.

In both late cases the script then sent an emergency stop, 1.04 s and 1.02 s after the last
`cmd_vel`. Data that came in after the second one still showed Dash turning.

We don't know yet why those two took so long. Something was close to the front both times. The
sensor data also had longer gaps than on 2026-12-28, up to 0.44 s, and gaps of 0.40 s and 0.28 s
fell into the last stop. So Dash may have stopped earlier than the data says, or the command to
stop may have reached it late. Until that's settled, leave more room around a turning robot than
the figures of release 0.1.0 suggest.

## The driver of release 0.1.0

One Dash, 2026-12-28, ROS 2 Jazzy in a container on Fedora, a phone on the front. The driver
was commit 2c5eec8, and release 0.1.0 has the same driver code. Both runs were recorded, the second
one filmed as well. Distances and angles are the robot's own; no tape was used, and nobody has
repeated this independently.

| # | Test | First run | Second run |
|---|---|---|---|
| B1 | Odometry | 25.0 Hz, longest gap 0.32 s | 25.0 Hz, longest gap 0.20 s |
| B2 | `cmd_vel` at 0.1 m/s | 0.158 m, still after 0.80 s | 0.314 m, still after 0.82 s |
| B3 | `angular.z` 0.5 | 28.6° left, still after 0.69 s | 93.0° left, still after 0.78 s |
| B3 | `angular.z` -0.5 | 80.5° right, still after 0.89 s | 92.1° right, still after 0.84 s |

The first run sent each command for 3 s, or 30 messages. In the second a script went on until
the odometry had reached 0.26 m or 75°, which took 29 to 31 messages over 3.1 to 3.3 s.

"Still after" counts from the last `cmd_vel`. The driver waits 0.5 s of that before it stops the
robot. At 0.1 m/s Dash went on for 6 to 7 cm after the last command.

**The short moves of the first run were our mistake.** `ros2 topic pub` starts as soon as one
program listens. That was the recorder, and the driver missed the first second or two. The
recording shows it: 0.8 s after the first command of B2 and 1.4 s after that of B3 the driver was
still asking for no motion. Once it moved, the speed was right. In the second run the test program
was connected long before the first command, so nothing got lost. Why the driver took so long to
join, we don't know. The [checklist](hardware_checklist.md) has the option that avoids this.

In the second run three connections in a row dropped, 2.2 to 2.3 s after connecting. The driver
reconnected by itself every time, and the fourth connection held, also while the robot moved. No
program was asking for motion when they dropped. So this doesn't show whether the driver's wait of
3 s holds back a command at such a moment.

Not tried with this version: everything from B4 on, the restart after a crash, a drop while
driving, and a command during the wait of 3 s.

## An older version

One Dash, 2026-12-25, ROS 2 Jazzy in a container on Fedora. The driver was an
older version, without the 3-second wait after connecting, the restart after a crash and
the present calibration. The person testing noted the results; nothing was recorded.
Distances are the driver's own and were not checked with a tape. If the present wheel size
is right, they read 7% too long. Nobody has repeated any of this independently.

| # | Test | Result | |
|---|---|---|---|
| B1 | Odometry for 60 s | 25.0 Hz, longest gap 0.12 s | Works |
| B2 | `cmd_vel` at 0.1 m/s, then silence | Stopped by itself | Works |
| B3 | Turn with `angular.z` 0.5 and -0.5 | Left, then right | Works |
| B4 | `drive_distance` 0.5 m | Reported 0.496 m, one run | Repeat with a tape |
| B5 | `turn` by 90° both ways | Reported 88.1° and 88.6°, but before the robot stood still. Fixed since | Repeat |
| B6 | Square of 0.5 m | Odometry ended 0.176 m from the start. Real gap not measured | Repeat |
| B7 | Emergency stop while driving | Stopped, ignored `cmd_vel` until released | Works |
| B8 | Lifted while driving | Stopped and waited for `cmd_vel` to pause, but by eye the wheels ran on for about 5 s. **Keep fingers off them** | Cause unknown |
| B9 | Bluetooth cut while standing still | Connected again after about 1 s, odometry did not jump | Works. While driving: not tried |
| B10 | Ctrl-C while driving | Driver ended cleanly. Nobody saw for certain when the robot stopped | Repeat |
| B11 | Front infrared sensors, one obstacle | Touching 0.062 m, at 5 cm 0.067 and 0.064 m, at 20 cm 0.254 m, at 30 cm nothing | Not calibrated. Rear: not tried |
| B12 | Lights and sounds | Reported success | Button: not tried |

How to repeat them, and what is still to do: [hardware checklist](hardware_checklist.md). The
exploration run of 2026-12-26 has [its own page](results-exploration.md).

## Where the default settings come from

They come from 2026-12-25, from logs of a test script and one video:

| Setting | Default | Based on |
|---|---|---|
| `wheel_diameter`, `ticks_per_rev` | 0.0733 m, 1200: 0.192 mm per tick | One run on camera, give or take 3%. The robot's own position says 0.197 |
| `track_width` | 0.094 m | The robot's own heading, at 0.192 mm per tick |
| `packed_linear_lsb` | 0.0019 m/s per count | Proportional from 50 to 200 counts once up to speed |
| `packed_angular_lsb` | 0.008 rad/s per count | 0.0074 to 0.0080 at 60 and 120 counts |
| `settle_time` | 3 s | Five of ten new connections dropped, all within 2.6 s. Three of five more did on 2026-12-28 |
| `coast_time` | 0.1 s | Turns went on for 3 to 5° after the stop. Checked with the simulated robot only |
| Infrared distance | Formula from WonderPy | Not calibrated, see B11 |

More in
[protocol.md](https://github.com/cnpcshangbo/wonder_dash/blob/main/wonder_dash_driver/doc/protocol.md).
