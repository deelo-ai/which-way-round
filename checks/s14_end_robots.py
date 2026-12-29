"""S14: one common speed in a row of circles.  Turning the two end robots round makes the news .115 laps fresher at gap .02 and range .25,
whatever the length of the row, and no choice of directions and places gives more.
  1. Straight rows of 3 to 40 robots, played from the positions.
  2. Attack: straight and winding rows, random directions, places moved at random to lower the peak.
About 30 seconds.

    python s14_end_robots.py [rows attacked] [changes per row] [seed]"""
import numpy as np
from grids_player import Drive, contacts, staleness
from options import counts

STEP, RANGE = 2.02, 0.25
OPPOSITE = np.arccos((STEP - RANGE) / 2) / np.pi                   # contact in laps of two robots that turn opposite ways as mirror images
SAME = np.arccos((STEP ** 2 + 4 - RANGE ** 2) / (4 * STEP)) / np.pi     # ... that turn the same way, half a lap apart


def team(turn, bearing):
    """Circle i + 1 lies at angle bearing[i] (laps) from circle i, and both robots of every pair are at their nearest points at the same time."""
    centres = np.r_[[(0.0, 0.0)], STEP * np.cumsum(np.c_[np.cos(2 * np.pi * bearing), np.sin(2 * np.pi * bearing)], 0)]
    start = [0.0]
    for i, b in enumerate(bearing):
        moment = (b - start[-1]) * turn[i]                         # laps until robot i is at the nearest point
        start.append(b + 0.5 - turn[i + 1] * moment)
    return centres, np.array(turn), np.array(start)


def drives(turn, start):
    return [Drive([0.0, 1.0], [s, s + d], 1.0) for s, d in zip(start, turn)]


def limit(centres, turn, start):
    """(n - first contact - last contact) / 2, contact times measured from the positions; None unless every pair meets."""
    time = np.zeros(len(turn))
    for a, b, i, j in contacts(drives(turn, start), centres, RANGE, 0.004):
        time[i] += (b - a) * (j == i + 1)
    return (len(turn) - time[0] - time[-2]) / 2 if (time[:-1] > 0).all() else None


def winding(n, r):
    """Bearings of a row without contacts between robots that are not next to each other."""
    while True:
        bearing = np.cumsum(r.uniform(-0.2, 0.2, n - 1))
        far = np.hypot(*(team([1] * n, bearing)[0][:, None] - team([1] * n, bearing)[0][None]).transpose(2, 0, 1))
        if (far[np.triu_indices(n, 2)] > 2 + RANGE).all():
            return bearing


def attack(n, straight, tries, r):
    """(smallest peak found, how far the peaks stayed above their own limit)."""
    turn = r.choice([-1, 1], n)
    centres, turn, start = team(turn, np.zeros(n - 1) if straight else winding(n, r))
    now, best, margin = np.inf, np.inf, np.inf
    for i in range(tries):
        trial = start + (r.random(n) < 1.5 / n) * r.normal(0, 0.05 * 0.1 ** (i / tries), n) * (i > 0)
        peak = staleness(drives(turn, trial), centres, RANGE, most=6 * n)[0]
        if np.isfinite(peak):
            low = limit(centres, turn, trial)
            margin = min(margin, peak - low)
            if peak <= now + 0.02 * (1 - i / tries):
                start, now, best = trial, peak, min(best, peak)
    return best, margin


if __name__ == "__main__":
    rows, tries, seed = counts(__doc__, 8, 150, 0)
    ok = True
    for n in (3, 5, 11, 30, 40):
        ends = np.ones(n, int)
        ends[[0, -1]] = -1
        same, turned = (staleness(drives(d, s), c, RANGE)[0] for c, d, s in (team([1] * n, np.zeros(n - 1)), team(ends, np.zeros(n - 1))))
        print("%2d robots: all the same way %.3f laps, end robots turned round %.3f, difference %.4f (%.1f%%)" % (n, same, turned, same - turned, 100 * (1 - turned / same)))
        ok &= abs(same - (n / 2 - SAME)) < 1e-6 and abs(turned - (n / 2 - OPPOSITE)) < 1e-6
    r = np.random.default_rng(seed)
    above, margin = [], []
    for case in range(rows):
        n = int(r.integers(3, 9))
        best, own = attack(n, case % 2 == 0, tries, r)
        above.append(best - (n / 2 - OPPOSITE))
        margin.append(own)
    print("attack on %d rows of 3 to 8 robots, half of them winding: best peak minus (n/2 - %.4f) between %+.4f and %+.4f laps;" % (rows, OPPOSITE, min(above), max(above)))
    print("   peak minus the limit from its own two end contacts never below %+.1e" % min(margin))
    ok &= min(above) > -1e-6 and min(margin) > -1e-6
    raise SystemExit(not ok)
