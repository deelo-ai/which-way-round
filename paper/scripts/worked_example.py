"""Two small examples: twenty robots, a team for which waves are optimal (Section 3 of the paper), and five robots, small enough to follow by hand.
Prints the numbers quoted.

Robots 1 and n prefer top speed W; the robots in between prefer W/2, W, W/2, repeated.  Wave period K = 3.  Time in laps at top speed, speeds as shares of W.
The timetable is the one of statement S2 (checks/s2_s6_timetable.py); its staleness is measured from the positions (checks/player.py).
Usage: python worked_example.py"""
import sys

import numpy as np

from common import CHECKS

sys.dont_write_bytecode = True
sys.path.insert(0, str(CHECKS))
from player import periodic, staleness  # noqa: E402
from s2_s6_timetable import timetable  # noqa: E402
from s3_s4_deviation import s3  # noqa: E402

K = 3


def example(w, hub):
    """Team deviation, peak staleness and legs (time, laps) of the timetable whose waves meet where robots hub and hub + 1 meet."""
    n = len(w)
    phase = [{i - 1: 0.0, i + 1: 0.5} for i in range(n)]
    del phase[0][-1], phase[-1][n]
    contacts = [(i, i + 1, [(phase[i][i + 1], phase[i + 1][i])]) for i in range(n - 1)]
    T = 4.0 * n
    legs, begin = timetable(phase, (hub - 1, hub), K, w, 0.25 * w)
    motions, deviation = [], 0.0
    for i in range(n):
        t, s, _ = np.array(legs[i]).T
        deviation += np.abs(s - w[i] * t).sum() / K
        motions.append(periodic(begin[i][0] % K + np.r_[0, np.cumsum(t)], begin[i][1] + np.r_[0, np.cumsum(s)], K, 0, T + 2 * K))
    return deviation, staleness(n, contacts, motions, T, T + K)[0].max(), legs, begin


def report(name, w):
    n = len(w)
    waves, peak, legs, begin = example(w, 1)
    v = n / 2 / peak                                      # the slowest common speed that is as fresh
    common = np.abs(np.linspace(v, 1, 1001)[:, None] - w).sum(1).min()
    print("%s, K = %d, waves meet where robots 1 and 2 meet" % (name, K))
    print("  peak staleness %.6g laps (least possible %g), team deviation %.6g W" % (peak, n / 2, waves))
    print("  best common speed that is as fresh: %.4g W, team deviation %.4g W; ideal max-consensus %.6g W" % (v, common, (1 - w).sum()))
    sweep = [example(w, h) for h in range(1, n)]
    print("  other hubs: peak %s laps, deviation by hub %s W" % (sorted({round(float(p), 6) for _, p, _, _ in sweep}), " ".join("%.4g" % d for d, *_ in sweep)))
    return peak, legs, begin


w = np.array([1.0] + [0.5, 1.0, 0.5] * 6 + [1.0])
peak, _, _ = report("Twenty robots", w)
print("  least deviation of any strategy at that peak (S3): %.6g W\n" % s3(np.full(20, 0.5), np.ones(20), w, peak))

w = np.array([1.0, 0.5, 1.0, 0.5, 1.0])
_, legs, begin = report("Five robots", w)
for i in range(len(w)):
    print("  robot %d prefers %g W, one period from time %g: %s" % (i + 1, w[i], begin[i][0] % K, ", ".join("%g laps in %g" % (s, t) for t, s, _ in legs[i])))
