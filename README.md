<p align="center">
  <img src="docs/assets/banner.png" width="100%"
       alt="A Dash robot with a phone held on by rubber bands, next to the map it explored">
</p>

# wonder_dash

**Drive a Wonder Workshop Dash robot from ROS 2, strap a phone to it with rubber bands, and use the
pair to teach and test odometry, mapping and exploration. Nothing to build.**

[Demo](#demo) · [What works](#what-works-today) · [Hardware](#hardware) ·
[Quickstart](#quickstart) · [Results](#measured-results) · [Architecture](#architecture) ·
[Learn and teach](#learn-teach-research) · [Safety](docs/safety.md) · [Cite](#cite)

> [!NOTE]
> **Unofficial.** Not affiliated with, endorsed by or supported by Wonder Workshop. The robot's
> protocol is not documented by the manufacturer; it was worked out by other open-source
> projects, credited in [NOTICE](NOTICE).

> [!WARNING]
> **If the program crashes or Bluetooth drops while Dash moves, expect it to keep moving.** Stay
> within reach, away from stairs and table edges, and be ready to pick it up. Read
> [Safety](docs/safety.md) before the first drive.

## Demo

| Dash with the phone | From the phone on the robot | Replay of the exploration run |
|---|---|---|
| ![Dash with a phone on its back drives forward and turns half round](docs/assets/demo-fixed-camera.gif) | ![Planned: the view from the phone on the robot, not recorded yet](docs/assets/demo-phone-onboard.gif) | ![The map growing as the robot explores, with the paths from wheels and phone](docs/assets/demo-replay.gif) |

**Left:** a real drive on 2026-12-25. The robot follows commands, forward 0.3 m and half a turn;
it is not exploring. **Middle:** planned, not recorded yet. **Right:** drawn from the recording of
2026-12-26, when the robot picked its own way: always to the nearest edge of the area it had not
covered yet. [Here are the numbers](docs/results-exploration.md).

## What works today

| | State |
|---|---|
| Drive, sensors, lights and sounds through ROS 2 | **Works.** An older version drove one real Dash on 2026-12-25; the present one has only run with the simulated robot |
| Simulated robot | **Works**, without Bluetooth or a robot. An empty floor, no obstacles, no phone |
| Odometry | **Works.** The wheel size comes from a single measurement |
| Frontier exploration | **Four full runs of 90 s on the real robot** with earlier versions. Two more were stopped early, and the very first one left its map. The version here has not driven a real robot yet. A separate Python program in [`exploration/`](exploration), not a ROS 2 node |
| Seeing obstacles with the phone's camera | **Only simulated and with drawn pictures.** Needs a [printed tag](docs/obstacles.md) on every obstacle. An obstacle without one goes unseen, except by infrared at the last few centimetres |
| Phone pose from ARKit | **Recorded and drawn**, compared with the odometry afterwards. It is not fused, and helps to steer only around tagged obstacles, so only in simulation |
| Loop closure with AprilTags | Planned |
| Sensor fusion, bundle adjustment, 3D map | Planned |
| Exploration that learns (reinforcement learning) | Idea |

**So this is not a SLAM system yet.** The map rests on odometry alone, and nothing corrects its
drift.

## Hardware

| Part | Tried with |
|---|---|
| Wonder Workshop Dash | One robot, unchanged |
| Computer with Bluetooth LE | Fedora with Podman |
| Phone, only for pose and camera | iPhone 13, no LiDAR |
| Rubber bands | Phone sideways on the tail |

No assembly, soldering, wiring or printing. The robot weighs 0.8 kg, and the driver limits it to
0.2 m/s. That makes it a low-risk base for a course about algorithms and experiments;
[Course](docs/course.md) lays out such a route. How to mount the phone, and which app:
[Hardware](docs/hardware.md).

## Quickstart

### Without a robot

Needs only Git and Docker or Podman:

```bash
git clone https://github.com/cnpcshangbo/wonder_dash.git && cd wonder_dash
docker build -t wonder_dash_dev:jazzy docker
docker run --rm -it --name dash -v "$PWD":/src:ro wonder_dash_dev:jazzy
```

Inside the container, build and start the simulated robot:

```bash
mkdir -p /tmp/dash_ws/src && cp -r /src /tmp/dash_ws/src/wonder_dash
cd /tmp/dash_ws && colcon build && source install/setup.bash
ros2 launch wonder_dash_bringup dash.launch.py backend:=fake
```

In a second terminal, drive half a metre and ask where the robot is:

```bash
docker exec -it dash bash
source /tmp/dash_ws/install/setup.bash
ros2 action send_goal --feedback /dash/drive_distance \
  wonder_dash_msgs/action/DriveDistance "{distance: 0.5}"
ros2 topic echo /dash/odom --once --field pose.pose.position
```

`x` is now about 0.5.

### Watch the simulated robot explore

Needs only Python 3.10 or newer, no ROS and no container:

```bash
python3 exploration/explorer.py --floor 1.8 --fake
```

Open <http://127.0.0.1:8770>, press *Prepare*, wait for READY, and press *Start*. The map grows for
90 seconds. More: [exploration program](exploration/README.md).

### With a robot

1. Read [Safety](docs/safety.md). Clear the floor and close it off.
2. [Install](docs/install.md) on Ubuntu 24.04, or start the container with access to Bluetooth.
3. Close the official app, because Dash accepts one connection at a time.
4. Start the driver. It connects to the first Dash it finds and prints its address:

   ```bash
   ros2 launch wonder_dash_bringup dash.launch.py
   ```

   From then on add `address:=AA:BB:CC:DD:EE:FF`. It picks the right robot, and only with it can
   the driver stop the robot after a crash.
5. Drive from the keyboard, in a second terminal. Hold the key down; the robot stops half a second
   after you let go.

   ```bash
   ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
     -r cmd_vel:=/dash/cmd_vel -p speed:=0.1 -p turn:=0.5
   ```

More to try:

```bash
ros2 action send_goal /dash/turn wonder_dash_msgs/action/Turn "{angle: 1.57}"
ros2 service call /dash/set_light wonder_dash_msgs/srv/SetLight "{light: neck, color: {r: 1.0}}"
ros2 service call /dash/play_sound wonder_dash_msgs/srv/PlaySound "{sound: hi}"
ros2 service call /dash/e_stop std_srvs/srv/SetBool "{data: true}"
```

All topics, services, actions and settings: [Interfaces](docs/interfaces.md).

## Measured results

**One robot. Exploration has six recorded runs, everything else one or two. No distance was checked
with a tape, and nobody else has repeated any of it.** Where a number is the robot's own claim, the
table says so.

| What | Result | How sure |
|---|---|---|
| Sensor rate | 25.0 per second, longest gap 0.12 s in 60 s | Noted by the tester, not recorded. The exploration runs had gaps of up to 0.48 s |
| One encoder tick | 0.192 mm, give or take 0.005 | One run on camera |
| Drive 0.5 m | 0.496 m | Its own claim, one run, with an older wheel size that reads 7% longer |
| Drive a 0.5 m square | Ends 0.176 m from the start | Its own claim, older wheel size; the real gap was not measured |
| New Bluetooth connections | 5 of 10 dropped within 2.6 s | Logged, cause unknown. The driver waits 3 s |
| **Exploration, 90 s** | 163 to 189 cells of 5 cm covered (0.41 to 0.47 m²), path 2.0 to 2.2 m | Four full runs, by odometry |
| Does it drive towards its goals? | 0.98 to 1.00 m closer per metre driven | Same runs. Median over stretches of half a second |
| Where the time went | 74 to 77% turning on the spot | Same runs. A rule meant to turn less has only been simulated |
| Phone against odometry | Median 2.0 and 4.2 cm apart, 7.4 cm at most | The first of these runs. Axes aligned on one half, tested on the other |
| Phone in an earlier 0.25 m square | Missed about 0.4 m of motion | One run. A covered camera is likely, not proven |

Phone and odometry agreeing does not show that either is right. The first recorded
exploration run is [in this repository](data/frontier-run2), so its numbers can be checked:

```bash
python3 tools/analyze_exploration.py data/frontier-run2
```

Details:
[driver tests](docs/results-driver.md), [exploration run](docs/results-exploration.md),
[protocol](wonder_dash_driver/doc/protocol.md).

<p align="center">
  <img src="docs/assets/map-run2.png" width="480"
       alt="Map of the exploration run: covered cells, goals, and the paths from wheels and phone">
</p>

## Architecture

![Dash talks over Bluetooth either to the ROS 2 driver or to the exploration program. The phone's pose is recorded; finding tagged obstacles in its picture is only simulated. Loop closure and fusion are planned.](docs/assets/architecture.svg)

| Package | Contents |
|---|---|
| [`wonder_dash_driver`](wonder_dash_driver) | The driver node, the protocol, the simulated robot |
| [`wonder_dash_msgs`](wonder_dash_msgs) | Services and actions |
| [`wonder_dash_description`](wonder_dash_description) | URDF model, with estimated dimensions |
| [`wonder_dash_bringup`](wonder_dash_bringup) | Launch file and settings |

Outside the packages: [`exploration/`](exploration) is the exploration program,
[`data/frontier-run2/`](data/frontier-run2) the recording of one run, and [`tools/`](tools) has the
scripts that test the robot and work out the results.

## Learn, teach, research

| Document | For |
|---|---|
| [Experiments](docs/experiments.md) | Step-by-step experiments: odometry calibration, infrared, exploration, phone against odometry, obstacles |
| [What students learn](docs/learning.md) | The ideas behind them, and the data each one produces |
| [Course](docs/course.md) | A route in nine modules, with what is ready and what is not |
| [Seeing obstacles](docs/obstacles.md) | How the phone's camera finds obstacles with a printed tag, and why infrared is not enough |
| [AprilTag loop closure](docs/apriltag-loop-closure.md) | Plan for the first loop closure |
| [Research directions](docs/research-directions.md) | Open questions this platform could help with, and what is missing |

## Safety

The driver stops the robot when commands stop coming, when it is picked up, on emergency stop and
on exit. **All of these need a working program and a working connection.** Without them, only
a person or a wall stops the robot. The infrared sensors do not stop it either, and it cannot see
stairs. [Safety](docs/safety.md) has the details and the extra rules for exploring.

## Develop

```bash
docker run --rm --init -v "$PWD":/src:ro wonder_dash_dev:jazzy /src/docker/test.sh
```

builds everything and runs all tests with the simulated robot, as the continuous integration does.

| Tested with | |
|---|---|
| ROS 2 Jazzy, Python 3.12, bleak 0.21.1 | All tests |
| ROS 2 Lyrical and Rolling, Python 3.14, bleak 2.1.1 | All tests |
| Python 3.12 and 3.13, no ROS, with OpenCV | The parts that need no ROS. Only here are the tests for finding tags run |

Not there yet: head movement, obstacle stop, an RViz launch for the driver, several robots tested
together. [Contributing](CONTRIBUTING.md) says how to report a result or change the code. What is
still to measure is in the [hardware checklist](docs/hardware_checklist.md).

## Cite

There is no paper. To cite the software, use *Cite this repository* on GitHub, which reads
[CITATION.cff](CITATION.cff).

## License and credits

Copyright 2026 Bo Shang. Apache-2.0, see [LICENSE](LICENSE). [NOTICE](NOTICE) names the projects
whose work on the protocol made this possible.

Most of the code and documentation was written with an AI assistant, Anthropic's Claude, under the
direction of Bo Shang.

LEGO® is a trademark of the LEGO Group of companies, which does not sponsor, authorize or
endorse this project.
