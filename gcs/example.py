"""First look: four robots on circles in a row, planned by one shortest path along the row.  About half a minute.

    python example.py"""
import numpy as np
from replay import circles, common_speed, replay
from row import Row, best

w = np.array([0.87, 0.69, 0.45, 0.27])           # preferred lap rates; time unit: one lap at top speed
low, high = np.minimum(w, 0.27), np.ones(4)
S = 3.6                                          # news may be so old

team = circles(w, low, high)
common = common_speed(team)
v = common.best(S)
print("one common speed: %.2f laps per time unit, deviation %.4f" % (v, common.deviation(v)))

r = best(Row.circles(w, low, high), S, rate=common.deviation(v), log=lambda line: print("   ", line, flush=True))
print("graph of convex sets: deviation %.4f, limit for plans of this kind %.4f, %.0f s" % (r.deviation, r.bound, r.seconds))
if r.times is None:
    raise SystemExit("no better plan than the common speed")
print("the plan repeats after %.3f; robot by robot:" % r.period)
for i, (t, s) in enumerate(zip(r.times, r.laps)):
    speeds = np.diff(s) / np.diff(t)
    print("    prefers %.2f, drives %d lap(s) per period, speeds %s" % (w[i], round(s[-1] - s[0]), " ".join("%.2f" % x for x in speeds)))
print("played from positions:", replay(team, r))
