"""S17: on large square grids one common speed is not the cheapest way to the freshest news.
  1. Saved plans for 15 x 15 and 21 x 21 robots, all neighbours turning opposite ways, radio range .25: speed limits, deviation, and the
     age of the news, played from the positions by grids_player.py.  Also with the errors the plans were made for: 2% less range, and every
     robot off schedule, by random amounts up to .015 lap or all by the full .015, early or late.  The rival is one common speed with
     opposite turns, slowed until its news is as old as the plan guarantees.
  2. The timetable of half_speed_timetable.py with point contacts: peak exactly k / 2 laps.
Preferred speeds U[.35, 1.5] over the fastest; a robot may slow down to the smaller of its preferred speed and .4 / 1.5 of top speed.
Without an option two plans of each kind are played, one of them with three sets of errors: about a minute.  "all" plays all 34 plans
with six sets each: about a quarter of an hour.

    python s17_large_grids.py [all]"""
import os
import numpy as np
from circle_grids import STEP, peak_in_ticks
from grids_player import Drive, staleness
from half_speed_timetable import frame, team_deviation, timetable
from options import flag

PLANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "s17_plans.npz")
RANGE, UNIT, ERROR = 0.25, 1e-7, 0.015
CONTACT = np.arccos((STEP - RANGE) / 2) / np.pi                    # laps two neighbours stay in range


def team(k, seed):
    """(preferred, lowest) speeds as shares of top speed; robot number = row * k + column."""
    w = np.random.default_rng((seed, k)).uniform(0.35, 1.5, k * k)
    w /= w.max()
    return w, np.minimum(w, 0.4 / 1.5)


class Plan:
    def __init__(self, name, saved):
        side, self.kind, seed = name.split("_")
        self.k = int(side)
        self.preferred, self.lowest = team(self.k, int(seed))
        period, promise = saved[name + "_head"]
        self.period, self.pattern = period * UNIT, self.k / 2 - CONTACT
        self.promise = promise * 1e-6 * self.pattern               # peak in laps that holds under the errors
        cut = np.cumsum(saved[name + "_count"])[:-1]
        self.t, self.s = (np.split(saved[name + part] * UNIT, cut) for part in ("_time", "_laps"))

    def share(self):
        """Team deviation as a share of that of ideal max-consensus; raises an error if a speed limit or the period is broken."""
        total = 0.0
        for t, s, w, low in zip(self.t, self.s, self.preferred, self.lowest):
            dt, ds = np.diff(t), np.diff(s)
            if dt.min() <= 0 or abs(t[-1] - t[0] - self.period) > UNIT or abs(s[-1] - s[0] - round(s[-1] - s[0])) > UNIT:
                raise ValueError("a drive does not repeat")
            if (ds > dt + 3 * UNIT).any() or (ds < low * dt - 3 * UNIT).any():
                raise ValueError("a speed limit is broken")
            total += np.abs(ds - w * dt).sum() / self.period
        return total / (1 - self.preferred).sum()

    def rival(self):
        """The same for one common speed that is as stale as this plan promises to be."""
        speed = max(self.pattern / self.promise, np.median(self.preferred))
        return np.abs(speed - self.preferred).sum() / (1 - self.preferred).sum()

    def lateness(self, r):
        """Laps by which every robot is off schedule, six cases: random amounts; then everybody by the full ERROR, early or late at
        random, by colour of the chessboard, by row, by column, by halves of the grid."""
        row, column = np.divmod(np.arange(self.k ** 2), self.k)
        full = [r.integers(0, 2, self.k ** 2), (row + column) % 2, row % 2, column % 2, 2 * column < self.k]
        return [r.uniform(-ERROR, ERROR, self.k ** 2)] + [ERROR * (2 * np.asarray(sign, int) - 1) for sign in full]

    def peak(self, reach=RANGE, late=None):
        """Played from the positions; late: laps by which every robot is behind its schedule."""
        row, column = np.divmod(np.arange(self.k ** 2), self.k)
        turn = 1 - 2 * ((row + column) % 2)
        late = np.zeros(self.k ** 2) if late is None else late
        return staleness([Drive(t, d * (s - e), self.period) for t, s, d, e in zip(self.t, self.s, turn, late)], STEP * np.c_[column, row], reach)[0]


if __name__ == "__main__":
    everything = flag("all", __doc__)
    saved, r, ok = np.load(PLANS), np.random.default_rng(0), True
    kinds = {}
    for name in sorted({key.rsplit("_", 1)[0] for key in saved.files}):
        plan = Plan(name, saved)
        kinds.setdefault((plan.k, plan.kind), []).append(plan)

    print("1. saved plans; peaks as multiples of the peak of one common speed at top speed (7.346 and 10.346 laps); shares: median")
    print("   grid     teams   promised   played     played with errors   deviation: plan   one common speed   ratio (worst)")
    for (k, _), plans in sorted(kinds.items()):
        share, rival = np.array([(p.share(), p.rival()) for p in plans]).T
        shown = plans if everything else plans[:2]
        plain = max(p.peak() / p.pattern for p in shown)
        rough = [p.peak(0.98 * RANGE, late) / p.promise for p in (plans if everything else plans[:1]) for late in p.lateness(r)[:None if everything else 3]]
        promise = max(p.promise / p.pattern for p in plans)
        print("   %d x %d   %3d     %.4f     %.4f     %.4f of promise    %.3f             %.3f              %.3f (%.3f)"
              % (k, k, len(plans), promise, plain, max(rough), np.median(share), np.median(rival), np.median(share / rival), (share / rival).max()), flush=True)
        ok &= max(rough) < 1.0005 and plain <= promise and (share < 0.99 * rival).all() and (promise > 1.005 or plain < 1.0005)

    print("2. point contacts, explicit timetable")
    for k, laps, spacing, depth in ((41, 2, 4, 6), (61, 3, 4, 8)):
        preferred, lowest = team(k, 1)
        meetings = timetable(k, laps, spacing, depth, preferred, lowest)
        peak = peak_in_ticks(k * k, meetings) / 4
        print("   %d x %d: peak %.2f laps, robots kept at full speed %.0f%%, deviation %.3f of ideal max-consensus (one team)"
              % (k, k, peak, 100 * frame(k, spacing, depth, 2).mean(), team_deviation(meetings, preferred, lowest) / (1 - preferred).sum()), flush=True)
        ok &= peak == k / 2
    raise SystemExit(not ok)
