"""Which way should every robot drive its loop?  Everybody drives at one common speed; only the directions and the starting places change.

First two loops that cross, as drawn in Fig. 4 of Cha and Shell (read off the picture; there it explains a method, it is not an experiment).
Then sixteen patrol robots on a square grid of loops, and for them a plan in which slower robots leave out laps, with 1% of a lap in
reserve for robots that are late.  About half a minute.

The paper gives .22 for the time mean after turning one of the two robots; here it is .23.  Both are right: the paper plays every start from
the positions (.2235), the planner counts only meetings inside its convex patches, which cover 96% of the region of contact (.2253).

    python examples/turn_round.py
"""
import sys
from pathlib import Path
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Robot, Team, circle, freshest, plan, polyline

SIDE, GAP = 4, 0.02                                                 # the grid: unit circles, .02 between neighbours, radio range .25
SQUARE = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]       # Fig. 4 in units of the square's side, both loops counter-clockwise
DIAMOND = [(1.336, 0.0), (0.7, 0.636), (0.064, 0.0), (0.7, -0.636)]
DRAWN_RANGE = 0.24


def crossing_loops(**options):
    return Team.from_robots([Robot(polyline(SQUARE), preferred=1.0), Robot(polyline(DIAMOND), preferred=0.6)], radius=DRAWN_RANGE, **options)


def grid(**options):
    """Preferred speeds are made up, in laps per time unit."""
    speeds = np.random.default_rng(1).uniform(0.35, 1.5, SIDE * SIDE)
    return Team.from_robots([Robot(circle((2 + GAP) * (i % SIDE), (2 + GAP) * (i // SIDE), 1), preferred=w, minimum=min(w, 0.4), maximum=1.5)
                             for i, w in enumerate(speeds)], radius=0.25, **options)


if __name__ == "__main__":
    print("Two crossing loops as in Fig. 4, best starts for each, age of the oldest news in laps:")
    for directions, words in (("given", "both turn the same way"), ("free", "directions chosen     ")):
        peak, mean = (freshest(crossing_loops(directions=directions, range_margin=0), judge=j, effort=1) for j in ("peak", "mean"))
        turned = "one robot turned round" if peak.direction.prod() < 0 else "nobody turned round"
        print(f"    {words}   peak {peak.peak_laps:.2f}, time mean {mean.mean_laps:.2f}" + (f"   ({turned})" if directions == "free" else ""))

    best = freshest(grid(directions="free", range_margin=0), effort=8)
    print(f"\n{SIDE} x {SIDE} loops: news at most {best.as_given:.3f} laps old if everybody turns the same way, {best.peak_laps:.3f} laps with these directions:\n")
    for row in best.direction.reshape(SIDE, SIDE)[::-1]:
        print("    " + "  ".join("left " if d > 0 else "right" for d in row))
    print("\nstart, in laps from the rightmost point of every loop, counter-clockwise:\n")
    for row in best.start.reshape(SIDE, SIDE)[::-1]:
        print("    " + "  ".join(f"{s:.3f}" for s in row))
    print("\n" + str(plan(grid(directions="free", late=0.01), times_consensus=2.2)))
