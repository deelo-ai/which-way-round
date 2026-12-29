"""Nine guards around the blocks of a small town: real polylines, metres and seconds.

Neighbouring rounds run along the same street, so the rendezvous regions are long bands, some of them bent, and the
contact graph has many cycles.  Radio range 14 m, walking speed at most 1.6 m/s.

    python examples/patrol_map.py
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Robot, Team, frontier, frontier_table, plan, polyline

ROUNDS = {                                                        # corner points in metres
    "north-west": [(0, 90), (70, 90), (70, 130), (0, 130)],
    "north": [(80, 90), (150, 90), (150, 130), (110, 130), (110, 150), (80, 150)],
    "north-east": [(160, 90), (230, 90), (230, 150), (190, 150), (160, 120)],
    "west": [(0, 45), (0, 80), (70, 80), (70, 45)],
    "market": [(80, 45), (100, 35), (150, 45), (150, 80), (120, 70), (80, 80)],
    "east": [(160, 45), (160, 80), (230, 80), (230, 45)],
    "south-west": [(0, 0), (70, 0), (70, 35), (30, 35), (30, 20), (0, 20)],
    "station": [(80, 0), (150, 0), (150, 35), (100, 25), (80, 35)],
    "harbour": [(160, 0), (240, 0), (240, 35), (200, 15), (160, 35)],
}
SPEED = [0.6, 1.1, 0.8, 1.4, 0.7, 1.2, 0.9, 1.5, 0.5]             # preferred, m/s


def team():
    return Team.from_robots([Robot(polyline(P), preferred=v, minimum=0.2, maximum=1.6, name=k, unit="distance")
                             for (k, P), v in zip(ROUNDS.items(), SPEED)], radius=14.0, time_unit="s")


if __name__ == "__main__":
    t = team()
    print("regions:", ", ".join(f"{t.names[c.i]}/{t.names[c.j]} {len(c.patches)} patch{'es' * (len(c.patches) > 1)} {100 * c.coverage:.0f}%" for c in t.contacts), "\n")
    print(plan(t, times_consensus=1.3), "\n")
    print(frontier_table(frontier(t, points=6, effort=3.0)))
