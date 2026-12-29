"""Best fixed phases for a team in which everybody drives the same lap rate.

    python code/common_phases.py

This decides how strong the baseline "slowed max-consensus" is, so it gets a search of its own.  At one common rate f the
phase differences never change, and the age of the oldest news is a pattern that repeats every lap, scaled by 1/f.  The
program looks for the phases with the smallest age (in laps) by random starts and local improvement.  As for the waves,
neighbours must come within PLAN_RANGE of each other.  The result is copied into express_wave_robotarium.py as
COMMON_PHASES.  1 to 2 minutes.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from express_wave_robotarium import PLAN_RANGE, RANGE, World

STEPS = 240          # time steps per lap
REACH = RANGE - .01  # m, one centimetre inside the communication range


def ages(world, phases, reach=REACH, laps=9):
    """phases[team, robot] -> mean and peak age of the oldest news, in laps, once running"""
    teams, n = phases.shape
    beat = np.arange(STEPS) / STEPS
    where = np.stack([world.loops[i].at(phases[:, i, None] + beat) for i in range(n)], 1)      # team, robot, step, xy
    gap = [np.hypot(*(where[:, a] - where[:, b]).transpose(2, 0, 1)) for a, b in world.edges]
    near = [d <= reach for d in gap]
    stamp = np.zeros((teams, n, n))
    me = np.arange(n)
    total, peak = np.zeros(teams), np.zeros(teams)
    for k in range(laps * STEPS):
        stamp[:, me, me] = k / STEPS
        on = [(e, np.flatnonzero(m[:, k % STEPS])) for e, m in enumerate(near)]
        for _ in range(2):                                    # forwards and backwards along the list of pairs
            for e, t in on:
                a, b = world.edges[e]
                stamp[t, a] = stamp[t, b] = np.maximum(stamp[t, a], stamp[t, b])
            on = on[::-1]
        if k >= (laps - 1) * STEPS:
            old = k / STEPS - stamp.min((1, 2))
            total += old / STEPS
            peak = np.maximum(peak, old)
    never = np.max([d.min(1) for d in gap], 0) > PLAN_RANGE   # some pair does not come close enough
    return np.where(never, 1e3, total), np.where(never, 1e3, peak)


def search(name, seed=0, teams=240, rounds=120):
    world, rng = World(name), np.random.default_rng(seed)
    phases = rng.random((teams, world.n))
    if name.startswith("chain"):                              # start from neighbours that pass their closest points together
        for i, (p, q) in enumerate(world.contact):
            phases[:, i + 1] = q - (p - phases[:, i])
        phases += rng.normal(0, .03, phases.shape) * (np.arange(teams) > 0)[:, None]
    score = lambda x: np.add(*ages(world, x))                 # mean plus peak
    best = score(phases)
    for r in range(rounds):
        step = .08 * (1 - r / rounds) + .003
        move = rng.normal(0, step, phases.shape) * (rng.random(phases.shape) < .4)
        new = score(phases + move)
        better = new < best
        phases[better] += move[better]
        best[better] = new[better]
        if r % 20 == 19:
            order = np.argsort(best)
            phases[order[-teams // 3:]], best[order[-teams // 3:]] = phases[order[:teams // 3]], best[order[:teams // 3]]
    top = phases[best.argmin()]
    top = (top - top[0]) % 1
    return world, top.round(4)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for name in ("chain8", "fig9"):
        for seed in range(2):
            world, x = search(name, seed)
            mean, peak = ages(world, x[None])
            print("%s: phases %s  mean age %.3f laps, peak %.3f laps" % (name, x.tolist(), mean[0], peak[0]), flush=True)
            for reach in (PLAN_RANGE, RANGE):
                m, p = ages(world, x[None], reach)
                print("   contact at %.3f m: mean %.3f, peak %.3f" % (reach, m[0], p[0]))
