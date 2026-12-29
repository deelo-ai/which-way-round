"""How much fresher is one common speed if robots may turn opposite ways?  (measured)

Max-consensus as published lets all robots turn the same way.  Here they may choose.  On a square grid every robot turns against its
neighbours, like the colours of a chessboard, and the phases are such that all neighbours come closest to each other once per lap.  In a row only the two end robots are turned round.
Prints the peak staleness of one common speed, in laps, and what that changes:
  - on grids, next to the best phases known if all turn the same way (grids_phases.csv);
  - in rows, and the size from which the waves of S5b are fresher than any equal-speed team (circle_world.py).
What free directions change for eleven robots is counted by paper_setting_planner.py.
Gap .02 and radio range .25 as in all tables.  Staleness is measured from the positions by grids_player.py.  A few seconds.

    python opposite_turns.py"""
import csv
import os
import numpy as np
import circle_world
from grids_player import Drive, staleness
from options import counts

HERE = os.path.dirname(os.path.abspath(__file__))
STEP, RANGE = 2 + circle_world.GAP, circle_world.RANGE


def peak(centres, turn, angle):
    """Everybody at one lap per time unit, from the given angle (in laps), counter-clockwise (turn 1) or clockwise (-1)."""
    return staleness([Drive([0.0, 1.0], [a, a + d], 1.0) for a, d in zip(angle, turn)], np.asarray(centres, float), RANGE)[0]


def chessboard(k):
    """Neighbours in a row have angles that add up to 1/2 (they face each other), neighbours in a column angles that add up to 0."""
    start = 0.1                                                    # any value: another one only shifts the clock
    column = lambda c: start if c % 2 == 0 else 0.5 - start
    cells = [(r, c) for r in range(k) for c in range(k)]
    return [(STEP * c, STEP * r) for r, c in cells], [1 - 2 * ((r + c) % 2) for r, c in cells], [column(c) if r % 2 == 0 else -column(c) for r, c in cells]


def row(n, ends_turned):
    """Neighbours half a lap apart; an end robot that is turned round mirrors its neighbour."""
    angle, turn = [0.5 * (i % 2) for i in range(n)], [1] * n
    if ends_turned:
        turn[0] = turn[-1] = -1
        angle[0], angle[-1] = 0.5 - angle[1], 0.5 - angle[-2]
    return [(STEP * i, 0.0) for i in range(n)], turn, angle


def same_turn_grids():
    """Peak staleness of the saved phases for the full radio range."""
    phases = {}
    for r in csv.DictReader(open(os.path.join(HERE, "grids_phases.csv"))):
        if float(r["range_margin"]) == 0:
            phases.setdefault(int(r["side"]), {})[int(r["robot"])] = float(r["phase"])
    return {k: peak([(STEP * (i % k), STEP * (i // k)) for i in range(k * k)], [1] * k * k, [p[i] for i in range(k * k)]) for k, p in phases.items()}


if __name__ == "__main__":
    counts(__doc__)                                                # takes no numbers
    print("Square grids, peak staleness of one common speed in laps")
    ok = True
    for k, same in same_turn_grids().items():
        opposite = peak(*chessboard(k))
        ok &= abs(opposite - {4: 1.846, 7: 3.346, 11: 5.346, 15: 7.346}[k]) < 1e-3 and opposite < same
        print("%5d robots: neighbours turn opposite ways %.3f, all the same way %.3f; twice the latter is %.2f times the former" % (k * k, opposite, same, 2 * same / opposite))

    print("Rows, the same")
    gain = []
    for n in (11, 30):
        same, opposite = peak(*row(n, False)), peak(*row(n, True))
        gain.append(same - opposite)
        print("%5d robots: end robots turned round %.3f, all the same way %.3f" % (n, opposite, same))
    ok &= abs(gain[0] - gain[1]) < 1e-3 and abs(gain[0] - 0.115) < 1e-3
    waves = {n: circle_world.corner_times(n, *circle_world.freshest(n)[0])[-1] for n in range(40, 81)}                # planned peak
    fresher = lambda less: 1 + max(n for n in waves if waves[n] >= (n - 2 * circle_world.LONGEST) / 2 - less)
    print("waves fresher than any equal-speed team from %d robots on, from %d on if the end robots may turn round" % (fresher(0), fresher(gain[0])))
    ok &= (fresher(0), fresher(gain[0])) == (56, 57)
    raise SystemExit(not ok)
