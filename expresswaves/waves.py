"""Closed-form timetables: one common speed, express waves on chains and trees, waves through region corners,
waves with every robot at its own limit, and waves that keep exact preferred lap rates.

A wave plan has one inward and one outward wave per period.  A robot sprints only while it carries news; between two
sprints it drives whole laps, as near to its preferred speed as whole laps allow.
"""
import numpy as np
from . import _native, clock, phases
from .bounds import chord
from .timetable import ExactRateTimetable, Meetings, Timetable, TOL


def frac(x):
    x = x - np.floor(x)
    return np.where(x > 1 - 1e-9, 0.0, x) if np.ndim(x) else (0.0 if x > 1 - 1e-9 else float(x))


def rooted(team, root):
    """Robots in breadth-first order from `root`, parent of each, and the contact to the parent."""
    par, con, order = np.full(team.n, -1), np.full(team.n, -1), [root]
    seen = np.zeros(team.n, bool)
    seen[root] = True
    for r in order:
        for v, e in team.nb[r]:
            if not seen[v]:
                seen[v] = True
                par[v], con[v] = r, e
                order.append(v)
    return order, par, con


def _side(team, e, i):
    """(own phase, other's phase) at the centre of contact e, seen from robot i."""
    c = team.contacts[e]
    m = c.patches[0].mean(0)
    return (m[0], m[1]) if c.i == i else (m[1], m[0])


# ---- one common speed ---------------------------------------------------------------------------------------------
class CommonSpeed:
    """All robots at one constant speed v with frozen phases.  `laps` / v is the peak staleness, `mean_laps` / v its mean."""

    def __init__(self, team, offsets, windows, laps, mean_laps):
        self.team, self.offsets, self.windows, self.laps, self.mean_laps = team, offsets, windows, laps, mean_laps

    def limits(self):
        return float(self.team.wmin.max()), float(self.team.wmax.min())

    def feasible(self, v):
        lo, hi = self.limits()
        return lo * (1 - 1e-12) <= v <= hi * (1 + 1e-12)

    def deviation(self, v):
        return float(np.abs(v - self.team.pref).sum())

    def best(self, staleness=None, deviation=None, judge="peak"):
        """Speed of least deviation with at most the given staleness, or of least staleness with at most the given
        deviation; None if no legal common speed does it."""
        L, (lo, hi), w = self.laps if judge == "peak" else self.mean_laps, self.limits(), self.team.pref
        if lo > hi * (1 + 1e-12):
            return None
        if staleness is not None:                                # least deviation: a median preference, the fastest one if there are two
            v = max(L / staleness, lo, min(float(np.sort(w)[len(w) // 2]), hi))
            return min(v, hi) if v <= hi * (1 + 1e-9) else None
        cand = np.unique(np.r_[lo, hi, w[(w > lo) & (w < hi)]])   # the cost is piecewise linear in v
        cost = np.array([self.deviation(v) for v in cand])
        ok = np.flatnonzero(cost <= deviation + 1e-12)
        if len(ok) == 0:
            return None
        k = ok[-1]
        if k + 1 < len(cand) and cost[k + 1] > cost[k]:
            return float(cand[k] + (cand[k + 1] - cand[k]) * (deviation - cost[k]) / (cost[k + 1] - cost[k]))
        return float(cand[k])

    def meetings(self, v):
        """Its meetings as a plan of period 1/v.  Used as a start for the search: robots may then drive several laps per
        period where others drive one."""
        e, t, x, y, q = self.windows
        return Meetings(self.team, e, t / v, x, y, 1 / v, q)

    def timetable(self, v):
        m = self.meetings(v)
        t = np.mod(m.t, m.H)
        o = np.argsort(t, kind="stable")
        met = [(int(m.e[k]), float(t[k]), float(m.x[k] % 1), float(m.y[k] % 1)) for k in o]
        times, laps = [], []                                      # breakpoints at every robot's own meetings
        who, when = np.r_[m.a, m.b], np.r_[t, t]
        s = np.lexsort((when, who))
        for phi, own in zip(self.offsets, np.split(when[s], np.cumsum(np.bincount(who, minlength=self.team.n))[:-1])):
            own = own[np.r_[True, np.diff(own) > 1e-9 * m.H]]
            times.append(np.r_[own, own[0] + m.H])
            start = (phi + v * own[0]) % 1.0
            laps.append(start + v * (times[-1] - own[0]))
        return Timetable(self.team, m.H, times, laps, met, "one common speed", speed=float(v))


def _laps(team, phi, judge):
    return phases.laps(team, phi, judge) if _native.available() else phases.measure(team, phi, judge == "mean")[judge]


def _slow_climb(team, value, phi, judge, seconds, seed=0):
    """Without the C++ core: a plain hill climb on frozen phases.  Returns (staleness in laps, phases)."""
    rng, stop = np.random.default_rng(seed), clock.now() + seconds
    while clock.now() < stop:
        q = phi.copy()
        q[rng.integers(team.n, size=rng.integers(1, 3))] += rng.normal() * 10 ** rng.uniform(-2.5, -0.5)
        v = _laps(team, q, judge)
        if v <= value:
            value, phi = v, q
    return value, phi


def _tree_phases(team, tree, judge):
    """Frozen phases that use every contact of a relay tree.  Returns (staleness in laps, phases)."""
    value = lambda phi: _laps(team, phi, judge)
    order, par, con = rooted(tree, (tree.chain_order() or [0])[0])
    inner_edges = order[2:-1]
    lo, hi, mid, sign = (np.zeros(team.n) for _ in range(4))      # range and best chord of x - y at each contact
    for r in order[1:]:
        c = team.contacts[con[r]]
        d = c.patches[0][:, 0] - c.patches[0][:, 1]
        lo[r], hi[r], mid[r], sign[r] = d.min(), d.max(), chord(c.patches[0])[0], -1 if c.i == par[r] else 1

    def offsets(shift):
        phi = np.zeros(team.n)
        for r in order[1:]:
            phi[r] = phi[par[r]] + sign[r] * shift[r]
        return phi

    def slide(z):  # all inner windows of a chain moved together: one direction gains, the other loses
        s = mid.copy()
        for r in inner_edges:
            s[r] = lo[r] + (hi[r] - lo[r]) * (z if sign[r] < 0 else 1 - z)
        return offsets(s)
    if team.n > 3000:
        return np.nan, offsets(mid)
    best = value(offsets(mid)), offsets(mid)
    if tree.chain_order() and team.n > 3 and (hi - lo).max() > 1e-9:
        at = {float(z): (value(slide(z)), slide(z)) for z in np.linspace(0.02, 0.98, 9)}
        h = 0.06
        for _ in range(12):
            z = min(at, key=lambda q: at[q][0])
            for q in (z - h, z + h):
                q = float(np.clip(q, 0.001, 0.999))
                at[q] = value(slide(q)), slide(q)
            h /= 2
        best = min(best, min(at.values(), key=lambda v: v[0]), key=lambda v: v[0])
    return best


def common_speed(team, trees=(), judge="peak", climb=1.0, seed=0, start=()):
    """Good frozen phases for a team at one speed, for the peak or the time mean of the staleness: the two differ on graphs with
    cycles.  Starts: phases that use every contact of a relay tree, the phases in `start`, and with contact regions those that use all
    contacts near their centres; the result is never staler than the best of these.  With contact regions `climb` seconds of search
    over all phases follow (phases.search); with point contacts and cycles, exchanges of single contacts of the tree."""
    trees = list(trees or [team])
    found = [(*_tree_phases(team, t, judge), k) for k, t in enumerate(trees)]
    if team.n > 3000:
        return _huge_common(team, found[0][1])
    more = list(start) + ([] if team.points else [phases.centred(team)])
    found = sorted((f for f in found + [(_laps(team, q, judge), q, 0) for q in more] if np.isfinite(f[0])), key=lambda f: f[0])
    if not found:
        return None
    value, phi, k = found[0]
    if not team.points:
        if not _native.available():
            value, phi = _slow_climb(team, value, phi, judge, climb, seed)
        elif climb > 0:
            value, phi = phases.search(team, [f[:2] for f in found], judge, climb, seed)
    elif not team.is_tree:
        rng, stop, cur = np.random.default_rng(seed), clock.now() + climb, set(trees[k].live)
        while clock.now() < stop:
            new = exchange(team, cur, rng)
            v, q = _tree_phases(team, team.subteam(new), judge)
            if v <= value:
                value, phi, cur = v, q, new
    both = phases.measure(team, phi, mean=True)
    return CommonSpeed(team, phi, phases.windows(team, phi), float(both["peak"]), float(both["mean"]))


def exchange(team, edges, rng):
    """A spanning tree that differs from `edges` in one contact: add a random one, drop a random one of the cycle it closes."""
    add = int(rng.choice([e for e in team.live if e not in edges]))
    c = team.contacts[add]
    _, par, con = rooted(team.subteam(edges), c.i)
    path, r = [], c.j
    while par[r] >= 0:
        path.append(int(con[r]))
        r = par[r]
    return (set(edges) - {int(rng.choice(path))}) | {add}


def _huge_common(team, phi):
    """Closed form for very long chains with point contacts: one lap above the slower transit."""
    order = team.chain_order()
    if order is None or not team.points:
        raise ValueError("teams above 3000 robots are supported as chains with point contacts only")
    x = chain_offsets(team, order)
    tr = max(x.sum(), (1 - x).sum())
    return CommonSpeed(team, phi, phases.windows(team, phi), float(tr + 1), float(tr + 0.5))


# ---- plain express waves (S2) -------------------------------------------------------------------------------------
def chain_offsets(team, order):
    """Forward distance of each inner robot from its left to its right contact (contact centres)."""
    ends = {}
    for e in team.live:
        c = team.contacts[e]
        m = c.patches[0].mean(0)
        ends[c.i, c.j], ends[c.j, c.i] = m
    return np.array([frac(ends[k, b] - ends[k, a]) for a, k, b in zip(order, order[1:], order[2:])])


def wave(team, laps, speed, hub, first, gap=0):
    """S2: period `laps` (whole number) sprint laps, all sprints at the common `speed`, contacts used at their centres.

    hub, first: both waves meet at the contact of these two robots.  On a chain whose hub robot is an end the
    outward wave may leave `gap` whole laps after the inward one arrives (0 <= gap < laps), which moves the point
    where the waves meet without changing the staleness."""
    K, P = int(laps), 1.0 / speed
    order, par, con = rooted(team, hub)
    a, b = np.zeros(team.n), np.zeros(team.n)                    # inward and outward time at the contact with the parent, in laps
    at = np.zeros(team.n)                                        # own phase there
    e, t, x, y = [], [], [], []
    e0 = next(q for v, q in team.nb[hub] if v == first)
    at[hub] = _side(team, e0, hub)[0]
    b[hub] = gap
    for r in order[1:]:
        p = par[r]
        xp, at[r] = _side(team, con[r], p)
        u = frac(xp - at[p])
        b[r] = b[p] + u
        a[r] = a[p] - (1 - u) if u > 1e-9 else a[p]
        c = team.contacts[con[r]]
        for s in ((b[r], a[r]) if abs((b[r] - a[r]) % K) > 1e-9 and abs((b[r] - a[r]) % K - K) > 1e-9 else (b[r],)):
            e.append(con[r]), t.append(s * P)
            x.append(xp if c.i == p else at[r]), y.append(at[r] if c.i == p else xp)
    return Meetings(team, e, t, x, y, K * P)


def hubs(team, most=40):
    """Hub contacts (robot, neighbour) ordered by slowest way in plus slowest way out, in laps."""
    order = team.chain_order()
    if order:
        return [(order[0], order[1])]
    out = []
    robots = range(team.n)
    if team.n > 300:                                             # look near the middle only
        far = _levels(team, 0)[-1][0]
        L = _levels(team, far)
        robots = [r for lev in L[len(L) // 2 - 2:len(L) // 2 + 3] for r in lev][:40]
    for h in robots:
        for f, _ in team.nb[h]:
            m = wave(team, 10 ** 6, 1.0, h, f)
            into = -((m.t + 5e5) % 1e6 - 5e5).min()
            away = ((m.t + 5e5) % 1e6 - 5e5).max()
            out.append((into + away, h, f))
    return [(h, f) for _, h, f in sorted(out)[:most]]


def _levels(team, r):
    seen, out = {r}, [[r]]
    while True:
        nxt = [v for u in out[-1] for v, _ in team.nb[u] if v not in seen]
        nxt = list(dict.fromkeys(nxt))
        if not nxt:
            return out
        seen.update(nxt)
        out.append(nxt)


# ---- waves through region corners (S5b) ---------------------------------------------------------------------------
def corner_wave(team, J, speed=None):
    """S5b: a chain whose regions are all the same convex patch, symmetric under exchange of the two robots, contacts
    half a lap apart.  Blocks of J edges; the first edge of a block and its two neighbours are used at the patch centre,
    all others at the corners that shorten the hop.  Period J - (J-3) w laps, w = width across the diagonal."""
    order = team.chain_order()
    if order is None or J < 3:
        raise ValueError("corner_wave needs a chain and J >= 3")
    P = 1.0 / (speed or team.wmax.min())
    edge = []
    for u, v in zip(order, order[1:]):
        k = next(q for w, q in team.nb[u] if w == v)
        V = team.contacts[k].patches[0]
        edge.append((k, V if team.contacts[k].i == u else V[:, ::-1]))
    d = edge[0][1][:, 0] - edge[0][1][:, 1]
    w = float(np.ptp(d))
    G = J - (J - 3) * w
    use = lambda k: k % J not in (0, 1, J - 1)
    e, t, x, y = [], [], [], []
    b = a = 0.0
    prev = None
    for k, (q, V) in enumerate(edge):
        d = V[:, 0] - V[:, 1]
        mid = 0.5 * (V[d.argmin()] + V[d.argmax()])
        out, back = (V[d.argmin()], V[d.argmax()]) if use(k) else (mid, mid)
        if prev is not None:
            b += frac(out[0] - prev[0][1])
            a -= frac(prev[1][1] - back[0])
        prev = (out, back)
        flip = team.contacts[q].i != order[k]
        together = not use(k) and abs((b - a) / G - round((b - a) / G)) < 1e-9
        for s, m in ((b, out),) if together else ((b, out), (a, back)):
            e.append(q), t.append(s * P), x.append(m[1] if flip else m[0]), y.append(m[0] if flip else m[1])
    return Meetings(team, e, t, x, y, G * P)


# ---- every robot at its own limit (S8) ----------------------------------------------------------------------------
def landing_wave(team, G, hub, first):
    """S8, the rule used in its proof: any tree, one convex region per contact, own limits with wmin <= wmax/2.
    M = slowest fastest lap; needs G > 8 M.  Peak staleness <= S* + G + 8M + 16M(S* + 2M)/(G - 8M) from the best hub."""
    P = 1 / team.wmax
    M = float(P.max())
    if G <= 8 * M:
        raise ValueError(f"landing_wave needs a period above 8 slowest laps = {8 * M:.4g}")
    order, par, con = rooted(team, hub)
    kids = [[] for _ in range(team.n)]
    for r in order[1:]:
        kids[par[r]].append(r)

    def view(r, p):                                              # region with the parent's phase first
        c = team.contacts[con[r]]
        return c.patches[0] if c.i == p else c.patches[0][:, ::-1]
    a, b, D = np.zeros(team.n), np.zeros(team.n), np.zeros(team.n)
    pa, pb = np.zeros(team.n), np.zeros(team.n)                  # own phase at the inward and outward parent meeting
    e, t, x, y = [], [], [], []

    def add(r, p, when, m):
        c = team.contacts[con[r]]
        e.append(con[r]), t.append(when), x.append(m[0] if c.i == p else m[1]), y.append(m[1] if c.i == p else m[0])
    m = view(first, hub).mean(0)
    pa[hub] = pb[hub] = m[0]
    pa[first] = pb[first] = m[1]
    add(first, hub, 0.0, m)
    kids[hub].remove(first)
    for j in order:
        if not kids[j]:
            continue
        plan = None
        if D[j] > TOL:                                           # top speed, each wave through its best corner
            plan = {}
            for r in kids[j]:
                V, leaf = view(r, j), len(team.nb[r]) == 1
                out = V[int((P[j] * V[:, 0] - (0 if leaf else P[r]) * V[:, 1]).argmin())]
                back = V[int((-P[j] * V[:, 0] + (0 if leaf else P[r]) * V[:, 1]).argmin())]
                plan[r] = (out, back, frac(out[0] - pb[j]), frac(pa[j] - back[0]))
            Q, m = P[j], 0
            if not all(2 * M - TOL <= D[j] + (v[2] + v[3]) * Q <= G - 3 * M + TOL for v in plan.values()):
                plan = None
        if plan is None:                                         # restart (gap 2M) or landing (gap G) at the patch centres
            plan = {}
            for r in kids[j]:
                c = view(r, j).mean(0)
                plan[r] = (c, c, frac(c[0] - pb[j]), frac(pa[j] - c[0]))
            s = plan[kids[j][0]][2] + plan[kids[j][0]][3]
            land = D[j] > TOL
            T = (G if land else 2 * M) - D[j]
            ms = [m for m in range(int(T * team.wmax[j]) + 2) if P[j] - TOL <= T / max(m + s, 1e-12) <= 1 / team.wmin[j] + TOL]
            m = min(ms, key=lambda m: abs(m + s - team.pref[j] * T))
            Q = T / (m + s)
        else:
            land = False
        for r in kids[j]:
            out, back, u, v = plan[r]
            b[r], a[r] = b[j] + (m + u) * Q, a[j] - v * Q
            D[r] = 0.0 if land else D[j] + (m + u + v) * Q
            pb[r], pa[r] = out[1], back[1]
            add(r, j, b[r], out)
            if not land:
                add(r, j, a[r], back)
    return Meetings(team, e, t, x, y, G)


# ---- exact preferred lap rates (S7) -------------------------------------------------------------------------------
def exact_rates(team, meetings):
    """Same meetings, but lap counts re-chosen every period so that everybody keeps its preferred long-run lap rate.
    None if some robot cannot (S7a: its preferred distance per period must lie between its least and most)."""
    L = meetings.legs()
    if (L.bad > 2 * TOL).any() or len(L.start) < team.n:
        return None
    ends = np.r_[L.start[1:], len(L.robot)]
    F, lo, hi = [], [], []
    for i, (s, f) in enumerate(zip(L.start, ends)):
        keep = L.dur[s:f] > TOL
        F.append(L.frac[s:f][keep]), lo.append(L.m0[s:f][keep]), hi.append(L.m1[s:f][keep])
        need = team.pref[i] * meetings.H - F[i].sum()
        if need < lo[i].sum() - 1e-7 or need > hi[i].sum() + 1e-7:
            return None
    T = meetings.timetable(kind="express waves, exact preferred lap rates")
    return ExactRateTimetable(team, T.period, T.times, T.laps, T.meetings, F, lo, hi, kind=T.kind)
