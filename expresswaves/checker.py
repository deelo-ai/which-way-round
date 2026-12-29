"""Independent checker.  It knows only where the robots are; it never looks at the planned meetings.

Nothing here is imported from the planner.  Input: for every robot the breakpoints (time, unwrapped phase) of its
motion, and the world: either its path (a function from phase to position) with a radio range, or abstract contact
regions in phase-phase space.  At a dense set of instants (every breakpoint and a regular grid) all pairs in range
exchange everything they know.  Contacts that begin and end between two instants are missed, so the reported
staleness is never too small.
"""
from dataclasses import dataclass, field
import numpy as np


@dataclass
class Report:
    """peak, mean: staleness (age of the oldest news anybody has about anybody else) over one period in steady state;
    deviation: time mean of the summed |speed - preferred speed|; problems: broken rules, empty if none."""
    peak: float
    mean: float
    deviation: float
    settled: float                              # time after which everybody had news of everybody
    problems: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.problems

    def __str__(self):
        return (f"peak staleness {self.peak:.4f}, mean {self.mean:.4f}, team deviation {self.deviation:.4f}: "
                + ("all rules kept" if self.ok else "; ".join(self.problems[:5])))


# ---- worlds ---------------------------------------------------------------------------------------------------------
class PlaneWorld:
    """Robots on paths; two robots are in contact while their distance is at most `radius`."""

    def __init__(self, paths, radius, tol=1e-7):
        self.paths, self.r2 = paths, (radius * (1 + tol)) ** 2
        s = np.arange(512) / 512
        P = np.array([p(s) for p in paths])
        mid = P.mean(1)
        reach = np.linalg.norm(P - mid[:, None], axis=2).max(1) + np.linalg.norm(np.diff(P, axis=1, append=P[:, :1]), axis=2).max(1)
        i, j = [], []
        for k in range(len(paths) - 1):
            near = np.flatnonzero(np.linalg.norm(mid[k + 1:] - mid[k], axis=1) <= reach[k] + reach[k + 1:] + radius) + k + 1
            i += [k] * len(near)
            j += list(near)
        self.i, self.j = np.array(i, int), np.array(j, int)

    def contacts(self, phase):
        """phase: (instants, robots).  Boolean (instants, pairs)."""
        X = np.stack([p(phase[:, k] % 1.0) for k, p in enumerate(self.paths)], 1)
        return ((X[:, self.i] - X[:, self.j]) ** 2).sum(-1) <= self.r2


class PhaseWorld:
    """Contacts given as (robot i, robot j, list of convex polygons of phase pairs); one corner = point contact."""

    def __init__(self, contacts, tol=1e-6):
        self.i, self.j = np.array([c[0] for c in contacts], int), np.array([c[1] for c in contacts], int)
        self.tol = tol
        self.simple = all(len(c[2]) == 1 and len(c[2][0]) == 1 for c in contacts)
        self.shapes = [[np.atleast_2d(np.asarray(V, float)) for V in c[2]] for c in contacts]
        if self.simple:
            self.at = np.array([V[0][0] for V in self.shapes])

    def contacts(self, phase):
        near = lambda x: np.abs((x + 0.5) % 1.0 - 0.5) <= self.tol
        if self.simple:
            return near(phase[:, self.i] - self.at[:, 0]) & near(phase[:, self.j] - self.at[:, 1])
        out = np.zeros((len(phase), len(self.i)), bool)
        for k, shapes in enumerate(self.shapes):
            x, y = phase[:, self.i[k]], phase[:, self.j[k]]
            for V in shapes:
                if len(V) == 1:
                    out[:, k] |= near(x - V[0, 0]) & near(y - V[0, 1])
                    continue
                lo, hi = V.min(0) - self.tol, V.max(0) + self.tol
                for a in range(int(np.ceil(hi[0] - lo[0]))):       # representatives of the phase pair inside the box
                    for b in range(int(np.ceil(hi[1] - lo[1]))):
                        u, v = lo[0] + (x - lo[0]) % 1.0 + a, lo[1] + (y - lo[1]) % 1.0 + b
                        inside = (u <= hi[0]) & (v <= hi[1])
                        if len(V) == 2:
                            d = V[1] - V[0]
                            inside &= np.abs(d[0] * (v - V[0, 1]) - d[1] * (u - V[0, 0])) <= self.tol * np.hypot(*d)
                        else:
                            turn = np.sign(sum(V[q - 1, 0] * V[q, 1] - V[q, 0] * V[q - 1, 1] for q in range(len(V))))
                            for q in range(len(V)):
                                d = V[q] - V[q - 1]
                                inside &= turn * (d[0] * (v - V[q, 1]) - d[1] * (u - V[q, 0])) >= -self.tol * np.hypot(*d)
                        out[:, k] |= inside
        return out


# ---- replay ---------------------------------------------------------------------------------------------------------
class _News:
    """date[i, k]: date of the freshest news robot i has about robot k."""

    def __init__(self, n):
        self.date = np.full((n, n), -np.inf)
        np.fill_diagonal(self.date, np.inf)                      # one's own state is never old
        self.row = self.date.min(1)
        self.oldest = -np.inf

    def exchange(self, t, pairs):
        D = self.date
        who = set()
        for i, j in pairs:
            who.add(i), who.add(j)
        for i in who:
            D[i, i] = t
        changed = set()
        while True:
            again = False
            for i, j in pairs:
                m = np.maximum(D[i], D[j])
                a, b = (m > D[i]).any(), (m > D[j]).any()
                if a:
                    D[i] = m
                    changed.add(i)
                if b:
                    D[j] = m
                    changed.add(j)
                again |= a or b
            if not again or len(pairs) == 1:
                break
        for i in who:
            D[i, i] = np.inf
        for i in changed:
            self.row[i] = D[i].min()
        if changed:
            self.oldest = self.row.min()


def _instants(curves, a, b, dt):
    T = np.concatenate([t for t, _ in curves])
    T = np.unique(np.concatenate([T[(T >= a) & (T < b)], np.arange(a, b, dt)]))
    return T[np.r_[True, np.diff(T) > 1e-12 * max(abs(a), abs(b))]] if len(T) else T


def _events(curves, world, a, b, dt, chunk=2000):
    """[(time, pairs in contact)] for all instants in [a, b) with at least one contact."""
    T = _instants(curves, a, b, dt)
    out = []
    for k in range(0, len(T), chunk):
        t = T[k:k + chunk]
        near = world.contacts(np.stack([np.interp(t, *c) for c in curves], 1))
        for q in np.flatnonzero(near.any(1)):
            out.append((t[q], [(int(world.i[e]), int(world.j[e])) for e in np.flatnonzero(near[q])]))
    return out


def replay(curves, world, period=None, dt=None, longest=None, worst=np.inf):
    """Staleness of the motion.  With `period` the motion repeats and one period in steady state is measured exactly;
    otherwise everything after the team has settled is measured.  Returns (peak, mean, settling time), with an infinite peak as soon
    as it exceeds `worst`."""
    n = len(curves)
    a = 0.0 if period else max(c[0][0] for c in curves)
    b = period if period else min(c[0][-1] for c in curves)
    if dt is None:
        dt = 0.01 / max(np.max(np.diff(p) / np.maximum(np.diff(t), 1e-300)) for t, p in curves if len(t) > 1)
    ev = _events(curves, world, a, b, dt)
    news, start, last, peak, area = _News(n), None, 0.0, 0.0, 0.0
    if not ev:
        return np.inf, np.inf, np.inf
    longest = longest or (6 * n + 60) * (period or 1.0)
    turn, heard = 0, 0
    while True:
        for t0, pairs in ev:
            t = t0 + turn * (period or 0.0)
            if start is not None:
                stop = period and t >= start + period
                if stop:
                    t = start + period
                area += (t - last) * (0.5 * (t + last) - news.oldest)
                peak, last = max(peak, t - news.oldest), t
                if peak > worst:
                    return np.inf, np.inf, start
                if stop:
                    return peak, area / period, start
            news.exchange(t, pairs)
            if start is None and news.oldest > -np.inf:
                start = last = t
        turn += 1
        if not period:
            if start is None or last <= start:
                return np.inf, np.inf, np.inf
            return peak, area / (last - start), start
        if start is None:
            before, heard = heard, int((news.date > -np.inf).sum())
            if turn * period > longest or heard == before:       # a whole period without a first word from anybody: the rest never comes
                return np.inf, np.inf, np.inf


def _repeat(times, laps, period):
    """Breakpoints covering [0, period] of a motion given over one period."""
    t, p = np.asarray(times, float), np.asarray(laps, float)
    lap = p[-1] - p[0]
    k0 = int(np.floor(t[0] / period)) + 1
    T = np.concatenate([t[:-1] + k * period for k in range(-k0, 2 - k0 + 1)] + [[t[0] + (3 - k0) * period]])
    Q = np.concatenate([p[:-1] + k * lap for k in range(-k0, 2 - k0 + 1)] + [[p[0] + (3 - k0) * lap]])
    return T, Q


def rules(times, laps, period, preferred, lowest, highest, names=None, tol=1e-6):
    """Broken rules of a periodic motion, and its deviation."""
    bad, dev = [], 0.0
    for i, (t, p) in enumerate(zip(times, laps)):
        name = names[i] if names else f"robot {i}"
        t, p = np.asarray(t, float), np.asarray(p, float)
        dt, dp = np.diff(t), np.diff(p)
        dev += np.abs(dp - preferred[i] * dt).sum() / period
        if (dt <= 0).any():
            bad.append(f"{name}: time does not increase")
        if abs(t[-1] - t[0] - period) > tol * period:
            bad.append(f"{name}: breakpoints do not cover one period")
        if abs(p[-1] - p[0] - round(p[-1] - p[0])) > tol or round(p[-1] - p[0]) < 1:
            bad.append(f"{name}: not back at its starting phase after one period")
        slack = tol * (1 + highest[i] * dt)
        if (dp > highest[i] * dt + slack).any():
            bad.append(f"{name}: too fast ({(dp / dt).max():.6g} > {highest[i]:.6g})")
        if (dp < lowest[i] * dt - slack).any():
            bad.append(f"{name}: too slow ({(dp / dt).min():.6g} < {lowest[i]:.6g})")
    return bad, dev


def world_of(team, share=1.0):
    """The checker's own view of a team: paths and radius if known, otherwise its contact regions.  Always the full ones, whatever
    safety margin was planned with; `share` replays with less: that share of the radius, or regions shrunk towards their centres."""
    if team.robots:
        return PlaneWorld([r.path.at for r in team.robots], share * team.radius)
    shrink = lambda V: V if share == 1 else np.mean(V, axis=0) + share * (np.asarray(V) - np.mean(V, axis=0))
    return PhaseWorld([(c.i, c.j, [shrink(V) for V in (c.patches if c.full is None else c.full)]) for c in team.contacts])


def check(plan, world=None, dt=None, periods=None, worst=np.inf):
    """Check a timetable (anything with team, period, times, laps).  Plans whose lap counts change from period to period
    are replayed over a finite horizon taken from `plan.unroll`.  A replay stops, as failed, once the peak exceeds `worst`."""
    team = plan.team
    world = world or world_of(team)
    if hasattr(plan, "frac"):                                    # exact lap rates: not periodic
        horizon = (periods or 12) * plan.period + 3 * plan.info.get("peak", 3 * plan.period)
        curves = plan.unroll(0.0, horizon)
        bad, dev = [], 0.0
        for i, (t, p) in enumerate(curves):
            k = (t >= 0) & (t <= horizon)
            dt_, dp = np.diff(t[k]), np.diff(p[k])
            dev += np.abs(dp - team.pref[i] * dt_).sum() / dt_.sum()
            if (dp > team.wmax[i] * dt_ + 1e-6 * (1 + dt_)).any() or (dp < team.wmin[i] * dt_ - 1e-6 * (1 + dt_)).any():
                bad.append(f"{team.names[i]}: speed limit broken")
        cut = [
            (np.r_[0.0, t[(t > 0) & (t < horizon)], horizon], np.interp(np.r_[0.0, t[(t > 0) & (t < horizon)], horizon], t, p))
            for t, p in curves
        ]
        peak, mean, settled = replay(cut, world, None, dt, worst=worst)
    else:
        bad, dev = rules(plan.times, plan.laps, plan.period, team.pref, team.wmin, team.wmax, team.names)
        if any("time" in b or "breakpoints" in b for b in bad):
            return Report(np.inf, np.inf, float(dev), np.inf, bad)
        peak, mean, settled = replay(
            [_repeat(t, p, plan.period) for t, p in zip(plan.times, plan.laps)], world, plan.period, dt, worst=worst
        )
    if not np.isfinite(peak):
        bad.append(
            "the team never becomes connected: somebody never hears of somebody"
            if worst == np.inf
            else f"peak staleness above {worst:.6g}, or no connection"
        )
    return Report(float(peak), float(mean), float(dev), float(settled), bad)


def with_errors(plan, late, share=1.0, draws=6, periods=6, seed=0, step=0.01):
    """Replays with robots off schedule.  Robot i is e_i(t) laps ahead of its timetable, |e_i(t)| <= late: in even draws e_i is a constant
    late or -late, in odd draws it jumps at random between the two about every .15 laps, faster than a real robot could.  Only `share` of
    the radio range is used.  Returns [(peak, mean)], infinite where the team falls apart.  Contacts are sampled every `step` laps at the
    highest speed: a coarse step makes the peak look up to about one step older than it is."""
    T, world, r, out = plan, world_of(plan.team, share), np.random.default_rng(seed), []
    top = max(np.max(np.diff(p) / np.diff(t)) for t, p in zip(T.times, T.laps))
    end = periods * T.period + 3 * T.info.get("peak", T.period)
    knots = np.arange(-1.0 / top, end + 1.0 / top, 0.15 / top)
    for k in range(draws):
        curves = []
        for t, p in T.unroll(0.0, end):
            e = r.choice([-late, late], len(knots)) if k % 2 else np.full(len(knots), r.choice([-late, late]))
            u = np.union1d(t, knots[(knots > t[0]) & (knots < t[-1])])
            curves.append((u, np.interp(u, t, p) + np.interp(u, knots, e)))
        out.append(replay(curves, world, None, step / top)[:2])
    return out


def range_needed(plan, staleness, judge="peak", least=0.5, step=1e-3):
    """Smallest share of the radio range (or of the size of the given regions) with which a replay still keeps the staleness, to within
    `step`; not below `least`.  None if the replay misses it even with the full range."""
    def fine(share):
        most = staleness * (1 + 1e-6)
        rep = check(plan, world_of(plan.team, share), worst=most if judge == "peak" else np.inf)
        return rep.ok and getattr(rep, judge) <= most
    good, down = 1 - plan.team.margin, step
    if not fine(good):
        good = 1.0
        if not fine(good):
            return None
    bad = None
    while bad is None and good > least:                          # larger and larger steps down, then halving
        x = max(good - down, least)
        if fine(x):
            good, down = x, 4 * down
        else:
            bad = x
    while bad is not None and good - bad > 1.01 * step:
        x = 0.5 * (good + bad)
        good, bad = (x, bad) if fine(x) else (good, x)
    return round(good, 6)
