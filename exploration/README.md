# Exploration program

Dash picks its own way over a small floor, keeps a map of where it has been, and records
everything. A plain Python program, **not a ROS 2 node**. It uses the driver files of this
repository without ROS.

> [!WARNING]
> **This version has not driven a real robot.** The run of 2026-12-26 used an earlier version with
> an older copy of the driver. Tests show that this one makes the same decisions from the same
> sensor data and sends the same commands. They do not show how a real robot reacts to it.

## Try it without a robot

Needs Python 3.10 or newer, nothing else. In the folder of this repository:

```bash
python3 exploration/explorer.py --floor 1.8 --fake
```

Open <http://127.0.0.1:8770> and press *Prepare*. The robot turns to its start heading. After
about 12 seconds the page says READY; press *Start*. The simulated robot explores for 90 seconds.
The recording is in `runs/`. End the program with Ctrl-C.

The simulated floor has no walls and no obstacles. To compare the two rules below in a room with
walls, 80 runs each, in a few seconds:

```bash
python3 exploration/simulate.py
```

## With a robot

1. Read [Safety](../docs/safety.md), also the part about programs that choose their own way.
2. Clear a square of at least 1.8 × 1.8 m and measure it. **Close it off on all sides with
   something solid.** The program also stops the robot 25 cm before the edge of that square, but
   do not rely on that: it goes by the robot's own estimate of where it is, knows nothing about
   narrower parts, and does nothing while Bluetooth is down.
3. `pip install bleak`. Close the official app and the ROS 2 driver: Dash accepts one connection.
4. Put the robot in the middle. An adult stays within reach the whole time:

   ```bash
   python3 exploration/explorer.py --floor 1.8 --prediction 'about 200 cells, 65 s of turning'
   ```

5. *Prepare* connects, waits 3 seconds and turns the robot to its start heading. Mark the start
   with tape. Then *Start*.
6. Afterwards measure where it really is, and write that into `truth.json` in the recording.

If the page says PICK UP THE ROBOT, do it at once. Hold it by the body, not by the wheels.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--floor` | none, required | Shorter side of the clear floor in metres, 1.8 to 4 |
| `--goals` | `nearest` | How to choose the next goal, see below |
| `--phone` | no phone | Network address of a phone that runs iMuninn. Its position is recorded and drawn, **never used for steering** |
| `--address` | first robot found | Bluetooth address, if there are several robots |
| `--out` | `./runs` | Where to record |
| `--seconds` | 90 | Time limit, at most 300 |
| `--start-heading` | 180 | Direction to turn to before the start, in the robot's own degrees |
| `--prediction` | none | What you expect. Stored before the run begins |
| `--port` | 8770 | Port of the page |
| `--listen` | `127.0.0.1` | Who can open the page. By default only this computer. **`0.0.0.0` lets everyone on your network drive the robot** |

The phone needs the Python package of [iMuninn](https://github.com/Bardreamaster/imuninn).

## The two rules for choosing a goal

| Rule | Takes the frontier cell that is | Tried on |
|---|---|---|
| `nearest` | Nearest | One real run, with the earlier version: [Results](../docs/results-exploration.md) |
| `soonest` | Reached soonest, turning included | **Simulation only** |

The robot turns slowly, so the nearest goal, when it lies behind, can take longer than a farther
one ahead. [Experiment 3](../docs/experiments.md#3-frontier-exploration) compares them.

## What ends a run

The time limit, the Stop button, Ctrl-C, or one of these: the robot is lifted, reports a bump,
turns without its wheels, does not move although it should, jumps in position, leaves the allowed
area, or sends nothing for half a second; Bluetooth drops; the recording fails. The program then
sends stop until the wheels stand still, for up to a minute. **Without Bluetooth, nothing it sends
arrives.**

## The recording

One folder per run:

| File | Contents |
|---|---|
| `meta.json` | Settings, prediction, start time, checksums of the source |
| `packets.jsonl` | Everything the robot sent, undecoded |
| `commands.jsonl` | Every drive command |
| `decisions.jsonl` | Position, goal and reason, about 20 times a second |
| `events.jsonl` | New goals, returns to old places, the end |
| `snapshots.jsonl` | The whole map, twice a second |
| `phone_pose.jsonl` | Every position of the phone |
| `summary.json` | Results |
| `truth.json` | For your tape measurements |
| `source/` | The program and driver files that ran |

Bluetooth and network addresses are left out. The packets do contain the level of the robot's
microphone, without any sound, and the times of day are recorded. Think about both before you
share a recording.

To work out the results and draw the map, turn the recording into simpler files first. These have
no microphone level and no times of day, so they are also the better form for sharing:

```bash
python3 exploration/export.py runs/<your run> data/my-run
python3 tools/analyze_exploration.py data/my-run --svg map.svg
```

[data/frontier-run2](../data/frontier-run2/README.md) explains the simpler files. It holds the
real run.

## Good to know

- **The speeds are not what they say.** The program asks for 0.12 m/s and 0.7 rad/s; the robot
  drove 0.10 and turned 0.4. The earlier driver had a wrong scale for turning. It is kept on
  purpose, so that the robot gets the same commands. With the driver's present scale it would turn
  about twice as fast, which nobody has tried.
- **"Covered" is where the robot has been**, not what it has seen.
- **Obstacles are hardly handled.** The infrared limits are guesses, and in the real run something
  about 10 cm away went unnoticed.
- **Nothing corrects the position.** It is odometry. There is no loop closure and no SLAM;
  `revisits` counts only what odometry believes.

## Tests

```bash
python3 -m pytest exploration
```

They take half a minute to a minute and need no robot. One of them gives the program the sensor
data of the real run and expects the same 18 goals and 1,782 decisions.
