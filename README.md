<p align="center">
  <img src="docs/assets/banner.png" width="100%"
       alt="A Dash robot with a phone held on by rubber bands, next to the map it explored">
</p>

# wonder_dash

Drive a Wonder Workshop Dash robot from ROS 2. Strap a phone to it with rubber bands, and you can
teach and test odometry, mapping and exploration with the pair. There's nothing to build.

[Demo](#demo) · [What works](#what-works-today) · [Hardware](#hardware) ·
[Quickstart](#quickstart) · [Results](#measured-results) · [Architecture](#architecture) ·
[Learn and teach](#learn-teach-research) · [Safety](docs/safety.md) · [Cite](#cite)

> [!NOTE]
> This project is unofficial. It isn't affiliated with, endorsed by or supported by Wonder Workshop.
> The manufacturer doesn't document the robot's protocol. Other open-source projects worked it out,
> and [NOTICE](NOTICE) credits them.

> [!WARNING]
> **If the program crashes or Bluetooth drops while Dash moves, expect it to keep moving.** Stay
> within reach, keep it away from stairs and table edges, and be ready to pick it up. Read
> [Safety](docs/safety.md) before the first drive.

## Demo

<p align="center">
  <img src="docs/assets/demo-exploration.gif" width="800"
       alt="Dash exploring a floor by itself, filmed by a fixed camera, next to its growing map. At
       the end a red obstacle appears on the map, and Dash stops at the foot of a stand.">
</p>

This is a real run from 2026-12-27, all in one piece. It plays at 8 times real speed, and at 2 times
for the end. Dash picks its own way here and always drives to the nearest edge of the floor it
hasn't covered. The map and the yellow line come from the robot's own odometry alone. The blue line
is the path the phone measured; it's turned to fit and wasn't used for steering.

Watch the end, because Dash doesn't get around the stand. After 1 minute 32 seconds its front
infrared sensors see it, which is where the red cells come from. Dash backs away, but only by 1 to
2 cm. Then it turns beside the stand, gets caught, reports a bump and stops by itself. The run
lasted 103 seconds of the 360 it was allowed and covered 177 cells, or 0.44 m². An earlier version
of the program drove here, not the one in this repository.
[More about this run](docs/results-exploration.md#the-run-in-the-demo).

<p align="center">
  <img src="docs/assets/demo-three-views.gif" width="800"
       alt="Dash exploring a floor by itself in three views: a fixed camera, the phone on the robot,
       and the growing map.">
</p>

Here's another run from the same day, in step and at 4 times real speed: the fixed camera, the phone
on the robot, and the map drawn afterwards from the recording. It's only the first half, 64 of 131.5
seconds without a cut, because the fixed camera was moved during the rest. No obstacle shows up on
the map in this run. The phone and the printed tags on the walls were recorded, but Dash didn't
steer by them. The whole run covered 240 cells, or 0.60 m². It ended by itself when the robot had
sent no data for half a second. An earlier version of the program drove here, too.
[A few more numbers](docs/results-exploration.md#the-run-in-three-views).

<p align="center">
  <img src="docs/assets/demo-phone-onboard.gif" width="360"
       alt="A printed tag close up, seen by the phone on the standing robot">
</p>

The last clip is the phone's view of a printed [tag](docs/obstacles.md) from close up. Dash stands
still there, and the clip runs at about six times real speed. Our tag finder reads the tag in
every frame, but we haven't had a real robot steer by one yet.

## What works today

| | State |
|---|---|
| Drive, sensors, lights and sounds through ROS 2 | Works. An older version drove one real Dash on 2026-12-25; the present one has only run with the simulated robot |
| Simulated robot | Works, and needs neither Bluetooth nor a robot. It lives on an empty floor, with no obstacles and no phone |
| Odometry | Works, with a wheel size that comes from a single measurement |
| Frontier exploration | Four full runs of 90 s on the real robot, all with earlier versions. Two more were stopped early. A first run before these, which wasn't recorded, left its map by its own odometry. The videos above show later runs that aren't counted here. The version here hasn't driven a real robot yet. It's a separate Python program in [`exploration/`](exploration), not a ROS 2 node |
| Seeing obstacles with the phone's camera | Only simulated. The tag finder has read drawn pictures and one real clip, a close-up. Every obstacle needs a [printed tag](docs/obstacles.md). One without a tag goes unseen, except by infrared at the last few centimetres |
| Phone pose from ARKit | Recorded and drawn, then compared with the odometry afterwards. It isn't fused. It helps to steer only around tagged obstacles, so only in simulation |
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

You don't have to assemble, solder, wire or print anything. The robot weighs 0.8 kg and the driver
limits it to 0.2 m/s, which makes it a low-risk base for a course about algorithms and experiments.
[Course](docs/course.md) lays out one such route, and [Hardware](docs/hardware.md) explains how to
mount the phone and which app to use.

## Quickstart

### Without a robot

All you need is Git, and Docker or Podman:

```bash
git clone https://github.com/cnpcshangbo/wonder_dash.git && cd wonder_dash
docker build -t wonder_dash_dev:jazzy docker
docker run --rm -it --name dash -v "$PWD":/src:ro wonder_dash_dev:jazzy
```

If Podman on Fedora says "Permission denied" for `/src`, add `--security-opt label=disable` to the
last command.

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

`x` should now be about 0.5.

### Watch the simulated robot explore

This one runs on plain Python, 3.10 or newer. It doesn't need ROS or a container:

```bash
python3 exploration/explorer.py --floor 1.8 --fake
```

Open <http://127.0.0.1:8770> and press *Prepare*. Once it says READY, press *Start* and watch the
map grow for 90 seconds. The [exploration program](exploration/README.md) has its own page with
all the options.

### With a robot

1. Read [Safety](docs/safety.md). Clear the floor and close it off.
2. [Install](docs/install.md) on Ubuntu 24.04, or start the container with access to Bluetooth.
3. Close the official app, because Dash accepts only one connection at a time.
4. Start the driver. It connects to the first Dash it finds and prints its address:

   ```bash
   ros2 launch wonder_dash_bringup dash.launch.py
   ```

   From then on add `address:=AA:BB:CC:DD:EE:FF` with that address. It picks the right robot, and
   without it the driver can't stop the robot after a crash.
5. Drive from the keyboard, in a second terminal. Hold the key down; the robot stops half a second
   after you let go.

   ```bash
   ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
     -r cmd_vel:=/dash/cmd_vel -p speed:=0.1 -p turn:=0.5
   ```

You can also turn by an angle, change the lights, play a sound, or hit the emergency stop:

```bash
ros2 action send_goal /dash/turn wonder_dash_msgs/action/Turn "{angle: 1.57}"
ros2 service call /dash/set_light wonder_dash_msgs/srv/SetLight "{light: neck, color: {r: 1.0}}"
ros2 service call /dash/play_sound wonder_dash_msgs/srv/PlaySound "{sound: hi}"
ros2 service call /dash/e_stop std_srvs/srv/SetBool "{data: true}"
```

[Interfaces](docs/interfaces.md) lists every topic, service, action and setting.

## Measured results

All of this comes from one robot. The exploration figures come from six recorded runs, and we have
only one or two of everything else. The runs in the videos above came later and aren't counted. No
distance was checked with a tape, and nobody else has repeated any of it. Where a number is only
the robot's own claim, the table says so.

| What | Result | How sure |
|---|---|---|
| Sensor rate | 25.0 per second, longest gap 0.12 s in 60 s | Noted by the tester, not recorded. The exploration runs had gaps of up to 0.48 s |
| One encoder tick | 0.192 mm, give or take 0.005 | One run on camera |
| Drive 0.5 m | 0.496 m | Its own claim, one run, with an older wheel size that reads 7% longer |
| Drive a 0.5 m square | Ends 0.176 m from the start | Its own claim, older wheel size; the real gap was not measured |
| New Bluetooth connections | 5 of 10 dropped within 2.6 s | Logged, cause unknown. The driver waits 3 s |
| Exploration, 90 s | 163 to 189 cells of 5 cm covered (0.41 to 0.47 m²), path 2.0 to 2.2 m | Four full runs, by odometry |
| Does it drive towards its goals? | 0.98 to 1.00 m closer per metre driven | Same runs. Median over stretches of half a second |
| Where the time went | 74 to 77% turning on the spot | Same runs. A rule meant to turn less has only been simulated |
| Phone against odometry | Median 2.0 and 4.2 cm apart, 7.4 cm at most | The first of these runs. Axes aligned on one half, tested on the other |
| Phone in an earlier 0.25 m square | Missed about 0.4 m of motion | One run. A covered camera is likely, not proven |

When phone and odometry agree, that doesn't show either of them is right. The first recorded
exploration run is [in this repository](data/frontier-run2), so you can check its numbers yourself:

```bash
python3 tools/analyze_exploration.py data/frontier-run2
```

There's more on the [driver tests](docs/results-driver.md), the
[exploration runs](docs/results-exploration.md) and the
[protocol](wonder_dash_driver/doc/protocol.md).

<p align="center">
  <img src="docs/assets/map-run2.png" width="480"
       alt="Map of the exploration run with covered cells, goals and the paths from wheels and
       phone">
</p>

## Architecture

![Dash talks over Bluetooth either to the ROS 2 driver or to the exploration program. The phone's pose is recorded; finding tagged obstacles in its picture is only simulated. Loop closure and fusion are planned.](docs/assets/architecture.svg)

| Package | Contents |
|---|---|
| [`wonder_dash_driver`](wonder_dash_driver) | The driver node, the protocol, the simulated robot |
| [`wonder_dash_msgs`](wonder_dash_msgs) | Services and actions |
| [`wonder_dash_description`](wonder_dash_description) | URDF model, with estimated dimensions |
| [`wonder_dash_bringup`](wonder_dash_bringup) | Launch file and settings |

Three folders sit outside the packages. [`exploration/`](exploration) is the exploration program,
[`data/frontier-run2/`](data/frontier-run2) holds the recording of one run, and [`tools/`](tools)
has the scripts that test the robot and work out the results.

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

The driver stops the robot when commands stop coming, when it's picked up, on emergency stop and
on exit. Every one of these needs a working program and a working connection. Without them, only a
person or a wall stops the robot. The infrared sensors don't stop it either, and it can't see
stairs. [Safety](docs/safety.md) has the details and the extra rules for exploring.

## Develop

```bash
docker run --rm --init -v "$PWD":/src:ro wonder_dash_dev:jazzy /src/docker/test.sh
```

This builds everything and runs the tests with the simulated robot, the same way the continuous
integration does. On Fedora, Podman needs the extra option from the Quickstart here too.

On another Linux distribution, [distrobox.ini](distrobox.ini) makes a Jazzy box that shares your
home directory, so a clone under it works inside the box at the same path. It needs
[Distrobox](https://distrobox.it/) and Podman on the host (Docker is untested). From the root of
the clone:

```bash
distrobox assemble create
distrobox enter wonder-dash-jazzy -- bash docker/test.sh
```

Tested on Fedora 42. Inside the box, bleak can reach the host's Bluetooth service and connect to
a real Dash; run `source /opt/ros/jazzy/setup.bash` before using `ros2` there.

| Tested with | |
|---|---|
| ROS 2 Jazzy, Python 3.12, bleak 0.21.1 | All tests except those for finding tags, which need OpenCV |
| ROS 2 Lyrical and Rolling, Python 3.14, bleak 2.1.1 | The same |
| Python 3.12 and 3.13, no ROS, with OpenCV | The parts that need no ROS, and the tests for finding tags |

Head movement, an obstacle stop and an RViz launch for the driver are still missing, and we
haven't tested several robots together. If you'd like to report a result or change the code, start
with [Contributing](CONTRIBUTING.md). The [hardware checklist](docs/hardware_checklist.md) says
what still has to be measured.

## Cite

There's no paper. To cite the software, use *Cite this repository* on GitHub, which reads
[CITATION.cff](CITATION.cff).

## License and credits

Copyright 2026 Bo Shang. Apache-2.0, see [LICENSE](LICENSE). [NOTICE](NOTICE) names the projects
whose work on the protocol made this possible.

Most of the code and documentation was written with an AI assistant, Anthropic's Claude, under the
direction of Bo Shang.

LEGO® is a trademark of the LEGO Group of companies, which does not sponsor, authorize or
endorse this project.
