"""A thousand robots in a row, point contacts half a lap apart; and a hundred thousand, to show the closed form.

    python examples/chain1000.py
"""
import sys
import time
from pathlib import Path
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Team, plan


def team(n, seed=0):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
    w /= w.max()                                                  # top speed = 1 = fastest preferred speed
    return Team.chain(w, minimum=0.1 * w, time_unit="lap times")


if __name__ == "__main__":
    t = team(1000)
    for factor in (1.001, 1.004, 1.02, 1.05):
        print(plan(t, times_floor=factor, effort="fast"), "\n")
    a = time.time()
    p = plan(team(100_000), times_floor=1.02)
    print(f"100000 robots: {time.time() - a:.0f} s including the team, {p.recommendation}, deviation {p.deviation:.1f} against {p.slowed.deviation:.1f} at one slower common speed")
