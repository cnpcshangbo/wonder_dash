# Driver tests on a real robot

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

They come from the same day, from logs of a test script and one video:

| Setting | Default | Based on |
|---|---|---|
| `wheel_diameter`, `ticks_per_rev` | 0.0733 m, 1200: 0.192 mm per tick | One run on camera, give or take 3%. The robot's own position says 0.197 |
| `track_width` | 0.094 m | The robot's own heading, at 0.192 mm per tick |
| `packed_linear_lsb` | 0.0019 m/s per count | Proportional from 50 to 200 counts once up to speed |
| `packed_angular_lsb` | 0.008 rad/s per count | 0.0074 to 0.0080 at 60 and 120 counts |
| `settle_time` | 3 s | Five of ten new connections dropped, all within 2.6 s |
| `coast_time` | 0.1 s | Turns went on for 3 to 5° after the stop. Checked with the simulated robot only |
| Infrared distance | Formula from WonderPy | Not calibrated, see B11 |

More in [protocol.md](https://github.com/cnpcshangbo/wonder_dash/blob/main/wonder_dash_driver/doc/protocol.md).
