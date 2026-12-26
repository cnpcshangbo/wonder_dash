#!/usr/bin/env python3
"""
Compare the two rules for choosing a goal, in simulated time. No robot, no waiting.

    python3 exploration/simulate.py               # 80 runs of 90 s for each rule
    python3 exploration/simulate.py --runs 10

It runs explorer.py itself on the driver's simulated robot, on a clear square floor with bare
walls. The runs differ in start heading (165 to 195 degrees) and in how late the robot reacts to a
command (0.1 to 0.5 s). There is no wheel slip, no obstacle and no error in the odometry.
"""
import argparse
import contextlib
import io
import json
import math
from multiprocessing import Pool
from pathlib import Path
from statistics import median
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import explorer  # noqa: E402, I100
from wonder_dash_driver.fake import FakeDash  # noqa: E402
from wonder_dash_driver.kinematics import Pose2D  # noqa: E402


class Clock:
    """Takes the place of ``time``. ``hook`` runs at every sleep and plays people and faults."""

    def __init__(self):
        self.now, self.hook = 1000.0, lambda: None

    def monotonic(self):
        return self.now

    time = monotonic

    def sleep(self, seconds):
        self.now += seconds
        self.hook()


class WalledDash(FakeDash):
    """The driver's simulated robot in the middle of a square room, on simulated time."""

    def __init__(self, clock, heading_deg=180.0, room=1.8, latency=0.3):
        super().__init__(start_theta=math.radians(heading_deg), latency=latency)
        self.clock, self.room, self.nearest_wall = clock, room, math.inf
        self.middle = Pose2D(0.7, -0.4)      # its position is not zero, as after earlier driving
        self.pose = Pose2D(self.middle.x, self.middle.y, self.theta)

    def poll(self, now=None):
        self.look()
        return super().poll(self.clock.now)

    def look(self):
        """Set the front infrared sensors by the distance to the wall ahead."""
        x, y = self.pose.x - self.middle.x, self.pose.y - self.middle.y
        way = math.cos(self.theta), math.sin(self.theta)
        nose = x + 0.085 * way[0], y + 0.085 * way[1]
        ahead = min((math.copysign(self.room / 2, w) - a) / w
                    for a, w in zip(nose, way) if abs(w) > 1e-6)
        seen = min(255, round(5000 / max(1.0, 100 * ahead) ** 2))
        self.reflectance = (seen, seen, 0)
        self.nearest_wall = min(self.nearest_wall, self.room / 2 - max(abs(x), abs(y)))


def read(folder):
    """Read all files of a recording."""
    out = {p.stem: json.loads(p.read_text()) for p in folder.glob('*.json')}
    for p in folder.glob('*.jsonl'):
        out[p.stem] = [json.loads(line) for line in p.read_text().splitlines()]
    return SimpleNamespace(**out)


def turning(files):
    """Return the seconds in which the robot was told to turn on the spot."""
    d = files.decisions
    return sum(b['t'] - a['t'] for a, b in zip(d, d[1:]) if a['lin'] == 0)


def one(job):
    """Carry out one run and return what matters for the comparison."""
    goals, floor, heading, latency = job
    clock = explorer.time = Clock()
    dash = WalledDash(clock, heading, floor, latency)
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
        args = explorer.parse(['--floor', str(floor), '--fake', '--goals', goals, '--out', folder,
                               '--start-heading', str(heading)])
        run = explorer.Explorer(args, dash)
        run.start_asked.set()
        run.run()
        files = read(run.recording.folder)
    s = files.summary
    assert s['reason'] == 'time limit', s['reason']
    return s['covered_cells'], turning(files), s['path_m'], s['gain'], s['revisits']


def main():
    parser = argparse.ArgumentParser(description='Compare the rules for choosing a goal.')
    parser.add_argument('--runs', type=int, default=80, help='of each rule (default: 80)')
    parser.add_argument('--floor', type=float, default=1.8, help='metres (default: 1.8)')
    args = parser.parse_args()
    cases = [(165 + 2 * (n % 16), round(0.1 + 0.1 * (n % 5), 1)) for n in range(args.runs)]
    names = 'cells covered', 'turning on the spot, s', 'path, m', 'gain', 'revisits'
    with Pool() as pool:
        found = {rule: pool.map(one, [(rule, args.floor, *case) for case in cases], chunksize=1)
                 for rule in ('nearest', 'soonest')}
    print(f'{args.runs} simulated runs of each rule, floor {args.floor} m: '
          'lowest, median, highest')
    print(f'{"":24}{"nearest":^24}{"soonest":^24}')
    for k, name in enumerate(names):
        digits = 0 if k in (0, 1, 4) else 2
        cells = []
        for runs in found.values():
            values = [run[k] for run in runs]
            three = min(values), median(values), max(values)
            cells.append(' '.join(f'{v:6.{digits}f}' for v in three))
        print(f'{name:24}' + '    '.join(f'{c:20}' for c in cells).rstrip())


if __name__ == '__main__':
    main()
