"""Periodic meeting lists, whole-lap filling, and the timetable handed to the robots."""
import copy
import json
import math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from . import _native

TOL = 1e-7


class Meetings:
    """A periodic list of planned meetings: contact e, time t in [0, H), phases x (robot i) and y (robot j), patch q."""

    def __init__(self, team, e, t, x, y, H, q=None):
        self.team, self.H = team, float(H)
        self.e = np.asarray(e, int)
        t = np.mod(np.asarray(t, float), self.H)
        t[t > self.H * (1 - 1e-10)] = 0.0
        self.t, self.x, self.y = t, np.asarray(x, float), np.asarray(y, float)
        self.q = np.zeros(len(t), int) if q is None else np.asarray(q, int)
        ends = team.ends
        self.a, self.b = ends[self.e, 0], ends[self.e, 1]

    def __len__(self):
        return len(self.t)

    def repeat(self, k):
        """The same plan written with a k times longer period."""
        s = np.repeat(np.arange(k), len(self)) * self.H
        T = lambda v: np.tile(v, k)
        return Meetings(self.team, T(self.e), T(self.t) + s, T(self.x), T(self.y), k * self.H, T(self.q))

    # ---- who must hear from whom -----------------------------------------------------------------------------------
    def _watch(self):
        """Sources and listeners.  If the contacts in use form a tree, its leaves are enough: all news to and from
        an inner robot passes it on the way to and from some leaf, so the oldest news is always between two leaves."""
        n = self.team.n
        used = np.unique(self.e)
        known = self.team.cache.setdefault("watch", {})
        if used.tobytes() in known:
            return known[used.tobytes()]
        A, B = self.team.ends[used].T
        tree = len(used) == n - 1 and connected_components(coo_matrix((np.ones(len(used)), (A, B)), (n, n)), directed=False)[0] == 1
        pick = np.flatnonzero(np.bincount(np.r_[A, B], minlength=n) == 1) if tree else np.arange(n)
        col = np.full(n, -1, np.int32)
        col[pick] = np.arange(len(pick))
        if len(known) > 1000:
            known.clear()
        known[used.tobytes()] = col, (col >= 0).astype(np.uint8)
        return known[used.tobytes()]

    def staleness(self, mean=False, rows=False):
        """Exact staleness of the plan, counting planned meetings only (every other contact can only help)."""
        col, dst = self._watch()
        return _native.staleness(self.team.n, self.t, self.a, self.b, self.H, col, dst, mean, rows)

    # ---- legs ------------------------------------------------------------------------------------------------------
    def legs(self):
        """Every robot's drives between consecutive meetings, with the legal lap count nearest to its preference."""
        T, M = self.team, len(self)
        rob = np.r_[self.a, self.b]
        k = np.r_[np.arange(M), np.arange(M)]
        ph = np.r_[self.x, self.y]
        o = np.lexsort((k, self.t[k], rob))
        rob, k, ph = rob[o], k[o], ph[o]
        first = np.r_[True, rob[1:] != rob[:-1]]
        start = np.flatnonzero(first)
        last = np.r_[start[1:], len(rob)] - 1
        nxt = np.arange(1, len(rob) + 1)
        nxt[last] = start
        wrap = np.zeros(len(rob))
        wrap[last] = 1
        dur = self.t[k[nxt]] - self.t[k] + wrap * self.H
        L = Legs()
        L.robot, L.k0, L.k1, L.wrap, L.dur, L.start = rob, k, k[nxt], wrap, dur, start
        L.p0, L.p1 = ph, ph[nxt]
        gap = L.p1 - L.p0
        b = gap - np.floor(gap)
        b[b > 1 - TOL] = 0.0
        b[b < TOL] = 0.0
        p, lo, hi = T.pref[rob], T.wmin[rob], T.wmax[rob]
        least = (b == 0).astype(float)
        m0 = np.maximum(least, np.ceil(lo * dur - b - TOL))
        m1 = np.floor(hi * dur - b + TOL)
        m = np.clip(np.rint(p * dur - b), m0, np.maximum(m1, m0))
        up, down = m0 + b - hi * dur, np.where(m1 >= least, lo * dur - m1 - b, np.inf)
        miss = m1 < m0
        m = np.where(miss, np.where(up <= down, m0, m1), m)
        still = (dur <= TOL) & (b == 0)                      # two contacts at the same phase, met at the same instant
        m[still], miss[still] = 0, False
        L.bad = np.where(miss, np.maximum(np.minimum(up, down), 0), 0.0)
        L.m0, L.m1 = np.where(still, 0, m0), np.where(still, 0, m1)
        L.frac, L.laps, L.dist = b, m, m + b
        L.whole = np.rint(L.dist - gap)                      # dist = whole + p1 - p0 with the phases as stored
        L.dev = np.abs(L.dist - p * dur)
        return L

    def deviation(self, legs=None):
        """Time mean of the sum over robots of |speed - preferred speed|; inf if a robot cannot keep the plan."""
        L = legs or self.legs()
        if (L.bad > 2 * TOL).any() or len(L.start) < self.team.n:
            return np.inf
        return float(L.dev.sum() / self.H)

    def timetable(self, **info):
        """Breakpoints for every robot."""
        L = self.legs()
        if (L.bad > 5 * TOL).any() or len(L.start) < self.team.n:
            raise ValueError("this meeting list cannot be driven within the speed limits")
        times, laps = [], []
        ends = np.r_[L.start[1:], len(L.robot)]
        for s, f in zip(L.start, ends):
            keep = np.r_[True, L.dur[s:f] > TOL]
            times.append((self.t[L.k0[s]] + np.r_[0.0, np.cumsum(L.dur[s:f])])[keep])
            laps.append((np.mod(L.p0[s], 1.0) + np.r_[0.0, np.cumsum(L.dist[s:f])])[keep])
        o = np.argsort(self.t, kind="stable")
        met = [(int(self.e[k]), float(self.t[k]), float(self.x[k] % 1.0), float(self.y[k] % 1.0)) for k in o]
        return Timetable(self.team, self.H, times, laps, met, **info)


class Legs:
    pass


def _saved_turn(team, turn):
    """The directions listed in a saved timetable, if they are ones that this team may drive in."""
    if not isinstance(turn, (list, tuple)) or len(turn) != team.n or any(isinstance(d, bool) or d not in (1, -1) for d in turn):
        raise ValueError(f"the timetable's 'directions' must be a list with 1 or -1 for each of the {team.n} robots, not {turn!r}")
    for name, free, now, saved in zip(team.names, team.free, team.turn, turn):
        if saved != now and not free:
            raise ValueError(
                f"this timetable turns {name} round, but its direction is fixed; if it may drive either way, give it the direction 'free'"
            )
    return turn


class Timetable:
    """What the robots drive.

    period            the plan repeats after this time
    times[i], laps[i] breakpoints of robot i over one period: time and unwrapped phase; constant speed in between.
                      Phases count along the drive: if team.turn[i] is -1, phase s is the place -s on the path as given.
                      The last breakpoint is the first one a period later (plus a whole number of laps).
    meetings          planned meetings of one period: (contact, time, phase of its robot i, phase of its robot j)
    kind              how it was made
    """

    def __init__(self, team, period, times, laps, meetings, kind="", **info):
        self.team, self.period, self.times, self.laps, self.meetings, self.kind, self.info = (
            team,
            float(period),
            times,
            laps,
            meetings,
            kind,
            info,
        )

    def deviation(self):
        """Team deviation: time mean of the sum over robots of |speed - preferred speed|."""
        return float(sum(np.abs(np.diff(p) - w * np.diff(t)).sum() for t, p, w in zip(self.times, self.laps, self.team.pref)) / self.period)

    def robot_deviation(self):
        return np.array([np.abs(np.diff(p) - w * np.diff(t)).sum() / self.period for t, p, w in zip(self.times, self.laps, self.team.pref)])

    def lap_rates(self):
        """Long-run mean speeds."""
        return np.array([(p[-1] - p[0]) / self.period for p in self.laps])

    def unroll(self, t0, t1):
        """Breakpoints of every robot covering [t0, t1]."""
        out = []
        for t, p in zip(self.times, self.laps):
            k = np.arange(math.floor((t0 - t[0]) / self.period - 1e-9), math.ceil((t1 - t[0]) / self.period + 1e-9) + 1)
            step = p[-1] - p[0]
            T = np.r_[(t[:-1][None] + k[:, None] * self.period).ravel(), t[0] + (k[-1] + 1) * self.period]
            Q = np.r_[(p[:-1][None] + k[:, None] * step).ravel(), p[0] + (k[-1] + 1) * step]
            out.append((T, Q))
        return out

    def phase(self, robot, t):
        """Unwrapped phase of a robot at time(s) t."""
        t = np.atleast_1d(np.asarray(t, float))
        T, Q = self.unroll(t.min(), t.max())[robot]
        return np.interp(t, T, Q)

    def in_units_of(self, unit, team):
        """The same drive for `team`, the same robots with another clock: one of our time units is `unit` of theirs."""
        T = copy.copy(self)
        T.team, T.period, T.times = team, self.period * unit, [t * unit for t in self.times]
        T.meetings = [(e, t * unit, x, y) for e, t, x, y in self.meetings]
        T.info = {k: v / unit if k == "speed" else v * unit if k in ("peak", "mean") else v for k, v in self.info.items()}
        return T

    def check(self, **kw):
        """Replay with the independent checker (positions only); see checker.py."""
        from . import checker
        return checker.check(self, **kw)

    def to_dict(self):
        T, r = self.team, self._round
        return dict(
            kind=self.kind,
            time_unit=T.time_unit,
            period=self.period,
            directions=T.turn.tolist(),
            robots=[dict(name=T.names[i], times=r(self.times[i]).tolist(), laps=np.round(self.laps[i], 10).tolist()) for i in range(T.n)],
            meetings=[
                dict(robots=[T.contacts[e].i, T.contacts[e].j], time=float(r(t)), phases=[round(x, 10), round(y, 10)])
                for e, t, x, y in self.meetings
            ],
        )

    def _round(self, t):
        """Times to 1e-10 of the fastest lap, whatever the time unit."""
        return np.round(t, int(np.ceil(np.log10(self.team.wmax.max()))) + 10)

    def save(self, file):
        """JSON (default) or, with a .csv name, rows robot,direction,time,laps.  Laps count along the drive: a robot with direction 1 is at
        phase `laps` of its path as given, one with direction -1 at phase -laps."""
        if str(file).endswith(".csv"):
            with open(file, "w") as f:
                f.write("robot,direction,time,laps\n")
                for i, r in enumerate(self.to_dict()["robots"]):
                    t, p = r["times"], r["laps"]
                    f.writelines(f"{i},{self.team.turn[i]:d},{a!r},{b!r}\n" for a, b in zip(t, p))
        else:
            with open(file, "w") as f:
                json.dump(self.to_dict(), f)

    @classmethod
    def from_dict(cls, team, d):
        if not d.get("repeats", True):
            raise ValueError(
                "this file holds a finite stretch of a plan with exact lap rates; check that plan with Timetable.check() instead"
            )
        if "directions" in d:
            team = team.with_turn(_saved_turn(team, d["directions"]))
        ends = {(c.i, c.j): e for e, c in enumerate(team.contacts)}
        return cls(team, d["period"], [np.array(r["times"]) for r in d["robots"]], [np.array(r["laps"]) for r in d["robots"]],
                   [(ends[tuple(m["robots"])], m["time"], *m["phases"]) for m in d["meetings"]], d.get("kind", ""))

    def __repr__(self):
        return f"Timetable({self.kind or 'plan'}, period {self.period:.4g} {self.team.time_unit}, {len(self.meetings)} meetings per period)"


class ExactRateTimetable(Timetable):
    """A wave timetable whose lap counts are re-chosen every period so that every robot keeps exactly its preferred
    long-run lap rate (cumulative rounding).  The meetings repeat with `period`; the drives in between do not."""

    def __init__(self, team, period, times, laps, meetings, frac, low, high, kind="", **info):
        super().__init__(team, period, times, laps, meetings, kind, **info)
        self.frac, self.low, self.high = frac, low, high        # per robot and leg: fixed fraction, least and most whole laps

    def _choose(self, i, periods):
        """Whole laps of robot i's legs for periods 0..periods-1 (period 0 starts at times[i][0])."""
        w, dt, f, lo, hi = self.team.pref[i], np.diff(self.times[i]), self.frac[i], self.low[i], self.high[i]
        err, out, goal = 0.0, [], w * dt - f
        for _ in range(periods):
            total = round(w * self.period - f.sum() - err)
            c = np.clip(np.rint(goal), lo, hi)
            while c.sum() != total:                             # move the sum one lap at a time where it costs least
                s = 1 if c.sum() < total else -1
                ok = c < hi if s > 0 else c > lo
                if not ok.any():
                    raise ValueError(f"{self.team.names[i]} cannot keep its preferred lap rate with this period")
                price = np.where(ok, np.abs(c + s - goal) - np.abs(c - goal), np.inf)
                c[price.argmin()] += s
            err += c.sum() + f.sum() - w * self.period
            out.append(c)
        return np.array(out)

    def unroll(self, t0, t1):
        """Breakpoints covering [t0, t1], t0 >= 0 (the lap counts are chosen from time 0 on)."""
        out = []
        for i, (t, p) in enumerate(zip(self.times, self.laps)):
            k = max(1, math.ceil((t1 - t[0]) / self.period + 1e-9) + 1)
            c = self._choose(i, k) + self.frac[i]
            T = np.r_[(t[:-1][None] + np.arange(k)[:, None] * self.period).ravel(), t[0] + k * self.period]
            Q = p[0] + np.r_[0.0, np.cumsum(c.ravel())]
            if t[0] > t0:                                       # before the first meeting: lead in at the preferred speed
                T, Q = np.r_[min(t0, t[0] - self.period), T], np.r_[Q[0] - self.team.pref[i] * (t[0] - min(t0, t[0] - self.period)), Q]
            out.append((T, Q))
        return out

    def to_dict(self, periods=50):
        """Breakpoints of the first `periods` periods; they do not repeat."""
        d = super().to_dict()
        for r, (t, p) in zip(d["robots"], self.unroll(0.0, (periods - 1) * self.period)):
            r["times"], r["laps"] = self._round(t).tolist(), np.round(p, 10).tolist()
        d["repeats"] = False
        return d

    def deviation(self, periods=200):
        """Time mean over the first `periods` periods."""
        total = 0.0
        for i in range(self.team.n):
            dt = np.diff(self.times[i])
            total += np.abs(self._choose(i, periods) + self.frac[i] - self.team.pref[i] * dt).sum() / (periods * self.period)
        return float(total)

    def lap_rates(self):
        return self.team.pref.copy()
