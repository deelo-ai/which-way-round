"""Second opinion on every saved run, from the recorded robot positions alone.

    python code/recheck.py [runs folder] [results.csv]       about 30 s for the whole study

Nothing is imported from express_wave_robotarium.py.  Only the file of positions, the loop shapes copied below and the
limits printed in the official simulator are used.  For every run this recomputes
  * the age of the oldest news in the team (the IROS paper's system information staleness),
  * the total deviation from the preferred lap rates,
  * wheel speeds and the simulator's three error counts (too close, outside, wheels too fast),
  * the smallest distance between two robot centres,
and compares them with the numbers in results.csv.
"""
import argparse
import csv
import os
import sys

import numpy as np

DT = 0.033                     # s, simulator time step
HALF_AXLE = 0.055              # m, half the distance between the wheels
WHEEL_LIMIT = 0.2              # m/s
ARENA = (1.6, 1.0)             # m, half width and half height
NOSE, TOO_CLOSE = 0.025, 0.135  # m, the simulator compares points this far ahead of the centres
TALK = 0.30                    # m, communication range of the study
SETTLED = 240.0                # s, results are averaged over the end of the run

LOOPS = {  # centre x, centre y, half width, half height
    "fig9": [(-.546, -.102, .320, .431), (.041, .513, .273, .227), (.525, -.074, .314, .286), (.071, -.682, .274, .227)],
    "chain8": [(-1.215, .63, .3, .3), (-.395, .63, .3, .3), (.425, .63, .3, .3), (1.215, .41, .3, .3),
               (1.215, -.41, .3, .3), (.425, -.63, .3, .3), (-.395, -.63, .3, .3), (-1.215, -.63, .3, .3)],
}


def news_age(xy):
    """xy[run, robot, 2, step] -> age of the oldest news in each team at every step.

    stamp[r, i, j] is the date of the latest news robot i has from robot j.  Robots that are in range at the same step,
    directly or through others, share everything they know."""
    runs, n, _, steps = xy.shape
    stamp = np.zeros((runs, n, n))
    me = np.arange(n)
    age = np.empty((runs, steps))
    for k in range(steps):
        now = k * DT
        p = xy[..., k]
        gap = p[:, :, None] - p[:, None]
        linked = (gap ** 2).sum(-1) <= TALK ** 2
        stamp[:, me, me] = now
        busy = np.flatnonzero(linked.sum((1, 2)) > n)
        if len(busy):
            group = linked[busy]
            for _ in range(3):                       # who is reachable through others (8 robots: three doublings)
                group = np.matmul(group, group)
            s = stamp[busy]
            stamp[busy] = np.where(group[:, :, :, None], s[:, None], -1.0).max(2)
        age[:, k] = now - stamp.min((1, 2))          # a robot's own stamp is `now`, so it never is the smallest
    return age


def lap_position(loop, xy):
    """Laps driven, from the angle on the ellipse.  One lap is the distance rolled by the outer wheel."""
    cx, cy, rx, ry = loop
    a = np.linspace(0, 2 * np.pi, 20001)
    speed = np.hypot(rx * np.sin(a), ry * np.cos(a))
    turn = rx * ry / speed ** 2                      # heading change per unit of a
    roll = speed + HALF_AXLE * turn
    laps = np.concatenate([[0], np.cumsum((roll[1:] + roll[:-1]) / 2)])
    laps /= laps[-1]
    angle = np.unwrap(np.arctan2((xy[1] - cy) / ry, (xy[0] - cx) / rx))
    whole = np.floor(angle / (2 * np.pi))
    return whole + np.interp(angle - 2 * np.pi * whole, a, laps)


def one_run(poses, pref, scenario):
    """everything except the age of news"""
    n, steps = poses.shape[1:]
    x, y, h = poses
    half = round(0.25 / DT)                          # lap rates are measured over half a second
    dev = np.zeros(steps - 2 * half)
    for i in range(n):
        laps = lap_position(LOOPS[scenario][i], poses[:2, i])
        dev += np.abs((laps[2 * half:] - laps[:-2 * half]) / (2 * half * DT) - pref[i])
    first = int((steps * DT - SETTLED) / DT)
    # wheel speeds behind each step: the simulator moves a robot along its old heading, then turns it
    v = ((x[:, 1:] - x[:, :-1]) * np.cos(h[:, :-1]) + (y[:, 1:] - y[:, :-1]) * np.sin(h[:, :-1])) / DT
    w = ((h[:, 1:] - h[:, :-1] + np.pi) % (2 * np.pi) - np.pi) / DT
    wheel = np.abs(v) + HALF_AXLE * np.abs(w)
    centre = nose = np.inf
    close = 0
    for i in range(n):
        for j in range(i):
            centre = min(centre, np.hypot(x[i] - x[j], y[i] - y[j]).min())
            d = np.hypot(x[i] - x[j] + NOSE * (np.cos(h[i]) - np.cos(h[j])), y[i] - y[j] + NOSE * (np.sin(h[i]) - np.sin(h[j])))
            nose = min(nose, d.min())
            close += int((d <= TOO_CLOSE).sum())
    outside = int(((np.abs(x) > ARENA[0]) | (np.abs(y) > ARENA[1])).any(0).sum())
    return dict(deviation=60 * dev[first - half:].mean(), wheel=wheel.max(), slowest=v[:, 100:].min(), centre=centre, nose=nose,
                close=close, outside=outside, fast=int((wheel > WHEEL_LIMIT + 1e-5).any(0).sum()), first=first)


def main(folder="runs", table="results.csv"):
    rows = list(csv.DictReader(open(table)))
    files = {}
    for r in rows:                                   # two slowed rows may share one run
        if os.path.exists(os.path.join(folder, r["positions"])):
            files.setdefault((r["scenario"], r["positions"]), []).append(r)
    if not files:
        sys.exit("no recorded runs in %s; code/study.py makes them" % folder)
    worst = dict(age=0.0, peak=0.0, dev=0.0)
    total = dict(close=0, outside=0, fast=0)
    wheel, slow, centre, nose, reported = 0.0, 1.0, 9.0, 9.0, 0
    for scenario in LOOPS:
        names = [f for s, f in files if s == scenario]
        for start in range(0, len(names), 40):
            block, found = [], []
            for name in names[start:start + 40]:
                z = np.load(os.path.join(folder, name))
                poses = z["poses"].astype(float)
                found.append(one_run(poses, z["pref"], scenario))
                block.append(np.moveaxis(poses[:2], 1, 0))
            ages = news_age(np.array(block))
            for name, r, age in zip(names[start:start + 40], found, ages):
                tail = age[r["first"]:]
                for row in files[scenario, name]:
                    worst["age"] = max(worst["age"], abs(tail.mean() - float(row["stale_mean"])))
                    worst["peak"] = max(worst["peak"], abs(tail.max() - float(row["stale_peak"])))
                    worst["dev"] = max(worst["dev"], abs(r["deviation"] / (60 * float(row["dev_mean"])) - 1))
                for k in total:
                    total[k] += r[k]
                reported += sum(int(files[scenario, name][0][k]) for k in ("sim_too_close", "sim_outside", "sim_actuator"))
                wheel, slow = max(wheel, r["wheel"]), min(slow, r["slowest"])
                centre, nose = min(centre, r["centre"]), min(nose, r["nose"])
    print("%d runs (%d rows of results.csv) recomputed from positions" % (len(files), sum(map(len, files.values()))))
    print("largest difference to results.csv: mean news age %.4f s, peak news age %.4f s, deviation %.2f %%"
          % (worst["age"], worst["peak"], 100 * worst["dev"]))
    print("steps too close %d, outside the arena %d, wheel above %.2f m/s %d; error counts reported by the simulator: %d"
          % (total["close"], total["outside"], WHEEL_LIMIT, total["fast"], reported))
    print("fastest wheel %.4f m/s; slowest forward speed after 3 s %.4f m/s; smallest distance of centres %.3f m, of the points the"
          " simulator tests %.3f m (limit %.3f m)" % (wheel, slow, centre, nose, TOO_CLOSE))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", metavar="runs", nargs="?", default="runs", help="folder of the positions files")
    p.add_argument("table", nargs="?", default="results.csv")
    main(**vars(p.parse_args()))
