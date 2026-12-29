"""Eleven robots on tangent loops in a row, as in Fig. 7 of Cha and Shell (IROS 2026).

The loops are unit circles that touch, radio range 0.25 loop radii, speeds between 0.4 and 1.5 mHz.  Range and speeds
were calibrated against the published curves; the preferred speeds below are made up, they are not the authors' data.

    python examples/chain11.py          writes chain11_timetable.json to the current folder
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Robot, Team, circle, frontier, frontier_table, plan

PREFERRED = [0.7, 1.3, 0.5, 0.9, 1.5, 0.6, 1.1, 0.8, 1.4, 0.4, 1.0]           # mHz = laps per 1000 s
FILE = "chain11_timetable.json"


def team():
    return Team.from_robots([Robot(circle(2.0 * i, 0, 1), preferred=w, minimum=0.4, maximum=1.5) for i, w in enumerate(PREFERRED)],
                            radius=0.25, time_unit="ks")


if __name__ == "__main__":
    t = team()
    p = plan(t, times_consensus=1.4)
    print(p, "\n")
    print(frontier_table(frontier(t, points=8, effort=2.0)))
    p.timetable.save(FILE)
    print(f"\nthe plan is saved in {FILE}, in the current folder")
    print("robot 5 drives (time in ks, laps):", [(round(float(a), 3), round(float(b), 3)) for a, b in zip(p.timetable.times[5], p.timetable.laps[5])])
