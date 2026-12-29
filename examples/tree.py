"""A tree of touching loops of different sizes; contacts sit wherever two loops touch.  Speeds are metres per second,
so small loops are lapped faster, and every robot has its own top speed.

    python examples/tree.py
"""
import sys
from pathlib import Path
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Robot, Team, circle, plan


def team(n=14, seed=3, radio=2.0):
    """Loops of radius 6 to 12 m added one after the other, each touching an earlier one and nothing else."""
    r = np.random.default_rng(seed)
    centre, size, degree = [np.zeros(2)], [10.0], [0]
    while len(centre) < n:
        k, q, a = int(r.integers(len(centre))), r.uniform(6, 12), r.uniform(0, 2 * np.pi)
        c = centre[k] + (size[k] + q + 0.5) * np.array([np.cos(a), np.sin(a)])
        gap = np.array([np.linalg.norm(c - d) - q - s for d, s in zip(centre, size)])
        gap[k] = np.inf
        if degree[k] < 4 and gap.min() > radio + 1:
            centre.append(c), size.append(q), degree.append(1)
            degree[k] += 1
    robots = []
    for c, s in zip(centre, size):
        top = r.uniform(1.0, 1.4)
        robots.append(Robot(circle(*c, s, direction=int(r.choice([-1, 1]))), preferred=top * r.uniform(0.35, 1), minimum=0.1, maximum=top, unit="distance"))
    return Team.from_robots(robots, radius=radio, time_unit="s")


if __name__ == "__main__":
    t = team()
    for factor in (1.3, 1.6, 2.2):
        print(plan(t, times_floor=factor), "\n")
