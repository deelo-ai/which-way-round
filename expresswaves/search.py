"""Finding good wave plans: candidates, linear-programming polish, local search.

  1. closed-form waves for every period and sprint speed that meets the target,
  2. one-wave program on a tree (dynamic program over the gap between the two waves; stretched sprints, places inside
     the regions, own limits), for several periods, prices of time and relay trees,
  3. every promising plan is polished by linear programming (exact in time, place and period),
  4. on maps whose meetings at one common speed fall on the ticks of a clock (rows, square grids): that timetable with
     meetings left out (clockwork.py), polished; in large teams this takes the place of 6,
  5. on small rows and trees: connected parts of the team at different common speeds (gears.py), polished,
  6. local search over arbitrary meeting lists, started from the best plans, again polished.
Only 1 and 2 are waves by construction; 4 to 6 may return uneven waves, held messages or anything else that is legal.
"""
import ctypes as ct
import heapq
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import numpy as np
from . import _native, clock, clockwork
from .gears import Gears
from .phases import THREADS
from .polish import handed_over_twice, polish, polish_large, thin, value
from .timetable import Meetings
from .waves import exchange, frac, hubs, rooted, wave


SEARCH_ROBOTS = 80                       # local search up to this many robots
PRICE = dict(peak=3.0, mean=6.0)         # of a missed staleness in the local search; half or twice as much is clearly worse
LP_MEETINGS = 700                        # linear programs up to this many meetings


# ---- places ---------------------------------------------------------------------------------------------------------
def _options(team, r, p, e, leaf, most=6):
    """Places for the outward and inward meeting at contact e (child r, parent p): [(x_out, x_in, y_out, y_in, patch_out, patch_in)].
    The first option is the patch centre for both; the others use the corners that shorten the two hops."""
    c, P = team.contacts[e], 1 / team.wmax
    W = [V if c.i == p else V[:, ::-1] for V in c.patches]
    m = W[0].mean(0)
    out = [(m[0], m[0], m[1], m[1], 0, 0)]
    if len(W) == 1 and len(W[0]) == 1:
        return out
    size = np.argsort([-np.prod(np.ptp(V, axis=0) + 1e-9) for V in W], kind="stable")[:3]
    pairs = [(q, q) for q in size] + [(q, s) for q in size for s in size if q != s]
    for a, b in pairs:
        A, B = W[a], W[b]
        u = A[int((P[p] * A[:, 0] - (0 if leaf else P[r]) * A[:, 1]).argmin())]
        v = B[int((-P[p] * B[:, 0] + (0 if leaf else P[r]) * B[:, 1]).argmin())]
        for s in (1.0, 0.5) if a == b else (1.0,):
            x, y = A.mean(0) + s * (u - A.mean(0)), B.mean(0) + s * (v - B.mean(0))
            out.append((x[0], y[0], x[1], y[1], a, b))
    return out[:most]


class TreeProgram:
    """The one-wave dynamic program on a relay tree, prepared for one hub."""

    def __init__(self, team, hub, first=None, sprint=None):
        self.team, self.order, self.first = team, None, first
        order, par, con = rooted(team, hub)
        self.par, self.con = par, con
        self.P = 1 / np.minimum(team.wmax, sprint or np.inf)
        opts = [[]] * team.n
        for r in order[1:]:
            opts[r] = _options(team, r, par[r], con[r], len(team.nb[r]) == 1)
        k = max(len(o) for o in opts)
        self.nopt = np.array([max(len(o), 1) for o in opts], np.int32)
        self.table = np.zeros((team.n, k, 6))
        for r, o in enumerate(opts):
            if o:
                self.table[r, :len(o)] = o
        self.order = np.array(order, np.int32)
        # how much later the slowest relay may use each edge: edges off the critical routes are charged little for delays
        depth, reach = np.zeros(team.n), np.zeros(team.n)
        for r in order[1:]:
            depth[r] = depth[par[r]] + self.P[par[r]] * (par[r] != hub or first is None)
        for r in reversed(order):
            reach[r] = max(reach[r], depth[r])
            if par[r] >= 0:
                reach[par[r]] = max(reach[par[r]], reach[r])
        self.weight = np.clip(1 - (reach[hub] - reach) / (2.0 * self.P.max()), 0.05, 1.0)

    def solve(self, G, lam, res=20, steps=30):
        """Best plan of period G when a time unit of travel costs lam; None if there is none on the grid."""
        L, T = _native.lib(), self.team
        if L is None:
            return None
        g = int(np.clip(np.ceil(G * T.wmax.max() * res - 1e-6), 4, 1200))
        tout, tin, pick = np.zeros(T.n), np.zeros(T.n), np.zeros(T.n, np.int32)
        opt = np.ascontiguousarray(self.table[:, :, [0, 1, 2, 3]])
        c = L.ew_tree_dp(T.n, self.order, self.par.astype(np.int32), -1 if self.first is None else self.first, opt.shape[1], self.nopt, opt,
                         self.P, T.pref, T.wmin, T.wmax, lam * self.weight, float(G), g, steps, tout, tin, pick)
        if c > 1e14:
            return None
        e, t, x, y, q = [], [], [], [], []
        for r in self.order[1:]:
            o = self.table[r, pick[r]]
            i_is_parent = T.contacts[self.con[r]].i == self.par[r]
            gap = (tout[r] - tin[r]) / G
            both = abs(gap - np.rint(gap)) < 1e-7
            for s, a, b, k in ((tout[r], o[0], o[2], o[4]),) if both else ((tout[r], o[0], o[2], o[4]), (tin[r], o[1], o[3], o[5])):
                e.append(self.con[r]), t.append(s), q.append(int(k))
                x.append(a if i_is_parent else b), y.append(b if i_is_parent else a)
        return Meetings(T, e, t, x, y, G, q)


# ---- relay trees for general graphs -----------------------------------------------------------------------------------
def _reference(team, r, e):
    """Phase of robot r at the middle of the first patch of contact e."""
    known = team.cache.setdefault("reference", {})
    if (r, e) not in known:
        c = team.contacts[e]
        known[r, e] = float(c.patches[0][:, 0 if c.i == r else 1].mean())
    return known[r, e]


def _grow(team, hub, e0, blend, P):
    """Shortest-path tree from the hub contact; a hop costs blend * outward + (1 - blend) * inward travel time.
    Returns parent contacts and the travel times out of and into the hub."""
    n = team.n
    con, out, into = np.full(n, -1), np.full(n, np.inf), np.full(n, np.inf)
    done = np.zeros(n, bool)
    heap = [(0.0, hub, -1, _reference(team, hub, e0), 0.0, 0.0)]
    while heap:
        d, r, e, ph, o, i = heapq.heappop(heap)
        if done[r]:
            continue
        done[r], con[r], out[r], into[r] = True, e, o, i
        for v, k in team.nb[r]:
            if not done[v]:
                u = frac(_reference(team, r, k) - ph)
                w = 1 - u if u > 1e-9 else 0.0
                heapq.heappush(heap, (d + (blend * u + (1 - blend) * w) * P[r], v, k, _reference(team, v, k), o + u * P[r], i + w * P[r]))
    return con, out, into


def relay_trees(team, most=4, swaps=300, seed=0, budget=2.0):
    """Good relay trees of a general graph: blended shortest-path trees from every hub contact, then edge swaps.
    Returns [(slowest way in + slowest way out, contacts of the tree, hub, first neighbour)], best first."""
    if team.is_tree:
        return [(np.nan, tuple(team.live), None, None)]
    P, rng, t0 = 1 / team.wmax, np.random.default_rng(seed), clock.now()
    found = {}
    for hub in np.argsort([-len(x) for x in team.nb], kind="stable"):
        for f, e in team.nb[hub]:
            for blend in (0.5, 0.0, 0.25, 0.75, 1.0):
                con, out, into = _grow(team, hub, e, blend, P)
                key = tuple(sorted(int(k) for k in con if k >= 0))
                s = out.max() + into.max()
                if e in key and (key not in found or s < found[key][0]):
                    found[key] = (s, key, int(hub), int(f))
        if clock.now() - t0 > budget and found:
            break
    pool = sorted(found.values())[:most]

    def length(edges):
        """Slowest way in plus out of the best hub contact of a tree (exact for point contacts)."""
        sub = team.subteam(edges)
        best = (np.inf, None, None)
        for h, f in (
            ((pool[0][2], pool[0][3]),) if team.n > 60 else [(h, f) for h in range(team.n) for f, _ in sub.nb[h] if len(sub.nb[h]) > 1]
        ):
            if f not in [v for v, _ in sub.nb[h]]:
                continue
            _, o, i = _grow(sub, h, next(e for v, e in sub.nb[h] if v == f), 0.5, P)
            best = min(best, (o.max() + i.max(), h, f))
        return best
    out = []
    for s, key, h, f in pool:
        cur, best = set(key), (s, h, f)
        t1 = clock.now()
        for _ in range(swaps):
            if clock.now() - t1 > budget / most:
                break
            new = exchange(team, cur, rng)
            v = length(new)
            if v[0] < best[0] - 1e-9:
                cur, best = new, v
        out.append((best[0], tuple(sorted(cur)), best[1], best[2]))
    return sorted({o[1]: o for o in out + pool}.values())[:most]


def two_tree_plans(team, periods, most=3):
    """Separate gather and broadcast trees (S10b, 'the two waves should use different routes'): fastest way in and fastest
    way out of a hub, each on its own shortest-path tree.  Starting points only: lap counts may not fit yet."""
    P = 1 / team.wmax
    found = []
    for hub in range(team.n):
        for f, e in team.nb[hub]:
            c1, _, into = _grow(team, hub, e, 0.0, P)
            c2, out, _ = _grow(team, hub, e, 1.0, P)
            found.append((out.max() + into.max(), hub, e, c1, c2, into, out))
    found.sort(key=lambda r: r[0])
    for s, hub, e0, c1, c2, into, out in found[:most]:
        for G in periods:
            for delay in (0.0, 0.5 * P[hub], P[hub]):
                M = {}
                for r in range(team.n):
                    for con, when in ((c1, -into[r]), (c2, delay + out[r])):
                        if con[r] >= 0:
                            M[int(con[r]), round((when % G) % G, 9)] = when
                e = [k[0] for k in M]
                t = list(M.values())
                x, y = ([_reference(team, end, k) for end, k in zip(team.ends[e, side], e)] for side in (0, 1))
                yield s + G + delay, Meetings(team, e, t, x, y, G)


# ---- local search ---------------------------------------------------------------------------------------------------
def _places(T):
    """Corners (thinned) and centre of every patch: the places the local search may use."""
    if "places" not in T.cache:
        start, X, Y, Q = [0], [], [], []
        for c in T.contacts:
            for q, V in enumerate(c.patches):
                pts = np.vstack([V.mean(0), thin(V)]) if len(V) > 1 else V
                X += list(pts[:, 0])
                Y += list(pts[:, 1])
                Q += [q] * len(pts)
            start.append(len(X))
        T.cache["places"] = np.array(start, np.int32), np.array(X, float), np.array(Y, float), np.array(Q, int)
    return T.cache["places"]


TURNS = 0.08                             # local search: robots turn round in about 8% of the changes tried


def anneal(m, S=None, D=None, judge="peak", iters=60000, seed=0, heat=0.3):
    """Local search in the C++ core from plan m; returns a plan (limits may be missed slightly) or None.  Robots with a free direction may turn
    round on the way: the plan returned belongs to the same team in other directions."""
    L, T = _native.lib(), m.team
    if L is None:
        return None
    start, X, Y, Q = _places(T)
    k = np.zeros(len(m), np.int32)
    for a in range(len(m)):
        s, f = start[m.e[a]], start[m.e[a] + 1]
        near = (frac(X[s:f] - m.x[a] + 0.5) - 0.5) ** 2 + (frac(Y[s:f] - m.y[a] + 0.5) - 0.5) ** 2 + 1e3 * (Q[s:f] != m.q[a])
        k[a] = near.argmin()
    most = max(4 * len(m), 64)
    t, e, pl = np.zeros(most), np.zeros(most, np.int32), np.zeros(most, np.int32)
    t[:len(m)], e[:len(m)], pl[:len(m)] = m.t, m.e, k
    live = np.array(T.live)
    if len(live) < len(T.contacts) or (len(T.live) and not T.is_tree):
        col, dst = np.arange(T.n, dtype=np.int32), np.ones(T.n, np.uint8)
    else:
        col, dst = m._watch()
    unit, listeners = 1 / T.wmax.max(), int(col.max()) + 1
    H, count, out = ct.c_double(m.H), ct.c_int(len(m)), np.zeros(3)
    if S is not None:                                              # deviation counts, a missed staleness costs
        weights, caps = (1.0, 1e-4), (1e18, float(S))
        price, first, last = PRICE[judge] / unit / m.H, heat / m.H, 0.004 / m.H
    else:
        weights, caps = (1e-3, 1.0), (float(D), 1e18)
        price, first, last = 30.0, heat * unit, 0.004 * unit
    back = np.zeros(T.n, np.int32)
    L.ew_anneal(
        T.n,
        T.pref,
        T.wmin,
        T.wmax,
        len(T.contacts),
        np.ascontiguousarray(T.ends[:, 0]),
        np.ascontiguousarray(T.ends[:, 1]),
        start,
        X,
        Y,
        listeners,
        np.ascontiguousarray(col, np.int32),
        dst,
        int(judge == "mean"),
        *weights,
        *caps,
        price,
        int(iters),
        int(seed),
        first,
        last,
        unit,
        np.ascontiguousarray(T.free, np.uint8),
        TURNS if T.free.any() else 0.0,
        back,
        most,
        ct.byref(count),
        t,
        e,
        pl,
        ct.byref(H),
        out,
    )
    c = count.value
    e, t, at = e[:c].astype(int), t[:c], start[e[:c]] + pl[:c]
    if not back.any():
        return Meetings(T, e, t, X[at], Y[at], H.value, Q[at])
    new, sign = T.turned(back), 1.0 - 2.0 * back[T.ends[e]]
    middle = lambda team: np.array([team.contacts[a].patches[b].mean(0) for a, b in zip(e, Q[at])])
    xy = np.stack([X[at], Y[at]], 1) * sign
    xy -= np.rint(middle(T) * sign - middle(new))                  # patches of the turned team lie whole laps away
    return Meetings(new, e, t, xy[:, 0], xy[:, 1], H.value, Q[at])


# Settings of the local search, chosen by experiment on chains of 11 circles.  Every run of the annealer starts from
#   the common speed, several laps written as one period (share `common`, less when waves are far better anyway; `common_kept` if step 4
#   has supplied plans that grew from it),
#   a polished plan (`best`), or
#   an unpolished candidate of step 1 or 2 (share `raw` of the rest).
# heat_*: relative start temperatures; work_common: iterations; work_best, work_raw: iterations times meetings;
# reach: how far down the list of polished plans a start may lie; longest: most meetings per robot in a start made of several periods;
# worth: results up to this factor worse than the best plan are polished; first: share of the time for polishing candidates.
SETTINGS = dict(common=0.6, common_kept=0.15, copies=(3, 4, 5), heat_common=(0.35, 0.5), work_common=(3e4, 1.2e5),
                heat_best=(0.03, 0.1, 0.25), work_best=(2e5, 2e6), reach=3.0,
                raw=0.4, heat_raw=(0.1, 0.3, 0.8), work_raw=(2e5, 2e6), longest=12, worth=1.05, first=0.25,
                threads=THREADS)
# In large teams the gains add up robot by robot: long, cool runs from the best plans.
LARGE = 20
FAST, FAST_LIMIT = (
    dict(peak=20, mean=12),
    3.0,
)  # effort="fast" in smaller teams: linear programs (well below a second in all), and most seconds
MOST_REPEATED = 400                       # meetings: longer lists make linear programs too slow
SETTINGS_LARGE = dict(raw=0.3, heat_best=(0.02, 0.05, 0.1), work_best=(1e7, 3e7))


# ---- everything together ----------------------------------------------------------------------------------------------
def _equal_laps(m):
    """Does everybody make the same number of laps per period?"""
    L = m.legs()
    laps = np.zeros(m.team.n)
    np.add.at(laps, L.robot, L.dist)
    return np.ptp(np.rint(laps)) == 0


class Pool:
    """Best plans found so far for one target.  Plans in which everybody makes the same number of laps have a list of their own: they are
    easy to improve a little, and would push out the less regular plans from which the best ones grow."""

    def __init__(self, S, D, judge):
        self.S, self.D, self.judge, self.waves, self.equal, self.count = S, D, judge, [], [], 0

    @property
    def plans(self):
        """All plans, best first: (objective, number, kind, meetings)."""
        return sorted(self.waves + self.equal, key=lambda p: p[:2])

    def add(self, m, kind, rounds=4, fine=False):
        """Polish a plan and keep the result if it is legal; tells whether it is."""
        r = polish(m, self.S, self.D, self.judge, rounds, fine)
        if r is not None:
            self.keep(r[1], kind, r[0])
        return r is not None

    def add_large(self, m, kind, deadline):
        """The same with the linear program for large teams."""
        r = polish_large(m, self.S, deadline=deadline)
        if r is not None:
            self.keep(r[1], kind, r[0])
        return r is not None

    def keep(self, v, kind, m):
        """Keep a plan with objective v, unless one almost as good is there already; the list stays short and varied."""
        if not np.isfinite(v):
            return
        name = "equal" if _equal_laps(m) else "waves"
        have = getattr(self, name)
        same = [p for p in have if abs(p[0] - v) < 2e-3 * abs(v)]
        if same and same[0][0] <= v:
            return
        setattr(self, name, sorted([p for p in have if p not in same] + [(v, self.count, kind, m)], key=lambda p: p[:2])[:16])
        self.count += 1

    @property
    def best(self):
        return min(self.waves[:1] + self.equal[:1], key=lambda p: p[:2], default=None)

    def pick(self, rng, reach):
        """One of the better plans, mostly one with different numbers of laps."""
        have = self.waves if self.waves and (rng.random() < 0.85 or not self.equal) else self.equal
        return have[min(int(rng.exponential(reach)), len(have) - 1)][3] if have else None


def _promise(m, S, D, judge):
    """Rough rank of an unpolished plan: how good it would be if stretched to the target."""
    L = m.legs()
    if len(L.start) < m.team.n:
        return np.inf
    dev = (L.dev.sum() + 4 * L.bad.sum()) / m.H
    s = m.staleness(mean=judge == "mean")[judge]
    if not np.isfinite(s):
        return np.inf
    if S is not None:
        over = max(s / S, 1)                                       # linear programs rarely repair more than 7%
        return dev * over ** 4 * (1 + 20 * max(over - 1.06, 0)) + 0.02 * dev * max(1 - s / S, 0)
    return s * max(dev / max(D, 1e-9), 1) ** 1.5


def _local_search(team, pool, cand, rng, deadline, S, D, judge, common=None):
    """Restarts of the annealer until the deadline.  Raw starts are spread over the periods: one list per period, best
    first, because good uneven plans often grow from a period that looks poor at first."""
    use = dict(SETTINGS, **(SETTINGS_LARGE if team.n >= LARGE else {}))
    by_period = {}
    for c in cand:
        by_period.setdefault(round(c[3].H * team.wmax.max(), 2), []).append(c[3])
    lists, runs, kept = list(by_period.values()), 0, any(c[2] == KEPT for c in cand)

    level = value(common, S, D, judge)[0] if common is not None else np.inf

    copies = [c for c in use["copies"] if common is not None and c * len(common) <= MOST_REPEATED]

    def start():
        """Plan, iterations and temperature of the next run."""
        ratio = pool.best[0] / level if pool.best and np.isfinite(level) else 1.0
        share = use["common_kept"] if kept else use["common"]
        if common is not None and copies and rng.random() < share * np.clip(4 * ratio - 1, 0.05, 1.0):
            m = common.repeat(int(rng.choice(copies)))
            heat, iters = use["heat_common"], np.exp(rng.uniform(*np.log(use["work_common"])))
        else:
            m = pool.pick(rng, use["reach"]) if rng.random() > use["raw"] else None
            if m is not None:
                sort = "best"
            else:
                same = lists[min(int(rng.exponential(max(len(lists) / 4, 1))), len(lists) - 1)]
                m, sort = same[min(int(rng.exponential(0.7)), len(same) - 1)], "raw"
            m = m.repeat(int(rng.integers(1, max(1, min(5, int(use["longest"] * team.n / len(m)))) + 1)))
            heat, iters = use["heat_" + sort], np.exp(rng.uniform(*np.log(use["work_" + sort]))) / (len(m) * (1 if team.is_tree else 6))
        return m, S, D, judge, int(np.clip(iters, 3000, 200000)), int(rng.integers(1 << 30)), float(rng.choice(heat))

    with (
        ThreadPoolExecutor(use["threads"]) as workers,
        clock.side_by_side(use["threads"]),
    ):  # the C++ core runs outside the interpreter lock
        busy = {workers.submit(anneal, *start()) for _ in range(use["threads"])}
        while busy:
            done, busy = wait(busy, return_when=FIRST_COMPLETED)
            for job in done:
                r, runs = job.result(), runs + 1
                if r is not None and _promise(r, S, D, judge) < use["worth"] * _to_beat(pool, r):
                    if S is not None and judge == "peak" and team.n > LARGE:
                        pool.add_large(r, "searched plan", deadline)
                    else:
                        pool.add(r, "searched plan", rounds=3)
                if clock.now() < deadline:
                    busy.add(workers.submit(anneal, *start()))
    return runs


def _to_beat(pool, m):
    have = pool.equal if _equal_laps(m) else pool.waves
    return have[0][0] if have else np.inf


def _closed_forms(sub, hubs_, S, judge, dense):
    """1. Waves at a common sprint speed for every period that can meet the target, stretched to meet it exactly."""
    W = sub.wmax.min()
    share = 2.0 if judge == "mean" else 1.0                      # a period G adds G to the peak but only about G / 2 to the mean
    for h, f in hubs_:
        base = wave(sub, 1, 1.0, h, f).staleness(mean=judge == "mean")[judge]
        top = 60 if S is None else int(np.floor(share * (S * W - base) + 1 + 1e-9))
        if top < 2:
            continue
        for K in np.unique(np.r_[2:min(top, 14) + 1, np.geomspace(14, max(top, 14), 8).astype(int)]):
            if K > top:
                break
            gaps = [0]
            if sub.chain_order() is not None:
                gaps = sorted({int(q) for q in np.linspace(0, K, min(K, 8 if dense else 3), endpoint=False)})
            for g in gaps:
                m = wave(sub, K, W, h, f, g)
                if S is not None:
                    v = m.staleness(mean=judge == "mean")[judge] * W / S
                    if v > W * (1 + 1e-9):
                        continue
                    m = wave(sub, K, min(v, W), h, f, g)
                yield m


def _one_waves(sub, roots, S, judge, dense, deadline):
    """2. The dynamic program for a range of periods and prices of travel time."""
    unit, slow = 1 / sub.wmax.max(), 1 / sub.wmax.min()
    share = 2.0 if judge == "mean" else 1.0
    for h, f in roots:
        program = TreeProgram(sub, h, f)
        fast = program.solve(12 * slow, 1e3)
        if fast is None:
            continue
        transit = fast.staleness()["peak"] - 12 * slow
        room = share * (S - transit) if S is not None else 14 * slow
        if room < unit:
            continue
        periods = np.r_[np.linspace(max(unit, 0.35 * room), room, 14 if dense else 5), np.arange(1, 9) * slow]
        for G in np.unique(np.round(periods, 6)):
            if G > room * (1 + 1e-9) or clock.now() > deadline:
                break
            for price in np.geomspace(0.03, 8, 6 if dense else 3) * sub.wmax.max() * sub.n / 30:
                m = program.solve(G, price, res=20 if dense else 12)
                if m is not None:
                    yield m, (program, G, price)


def _refine(team, tried, score, deadline):
    """Closer look around the best periods and prices: `tried` holds (score, plan, (program, period, price)).  Yields plans."""
    tried = sorted(tried, key=lambda c: c[0])
    for best in tried[:1] + tried[4:5] + tried[12:13]:
        for step in (0.08, 0.04, 0.02, 0.01):
            _, _, (program, G, price) = best
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                if clock.now() > deadline:
                    return
                at = program, G * (1 + step * a), price * (1 + 10 * step) ** b
                m = program.solve(*at[1:], res=30)
                if m is not None:
                    m.team = team
                    yield m
                    best = min(best, (score(m), m, at), key=lambda c: c[0])


def _candidates(team, S, D, judge, seconds, trees, t0):
    """Steps 1 and 2 on every relay tree: [(promise, number, kind, plan)], best first."""
    out, dense = [], team.n <= SEARCH_ROBOTS

    def add(kind, plans):
        for m in plans:
            m.team = team
            score = _promise(m, S, D, judge)
            if np.isfinite(score):
                out.append((score, len(out), kind, m))
    for rank, (_, edges, hub, first) in enumerate(trees):
        sub = team if team.is_tree else team.subteam(edges)
        common_sprint = team.wmax.min() >= team.wmin.max()         # otherwise the closed form does not apply
        at = [(hub, first)] if hub is not None else hubs(sub, 4 if dense or not common_sprint else 2)
        if common_sprint:
            add("express waves", _closed_forms(sub, at, S, judge, dense))
        chain = sub.chain_order()
        roots = [(chain[0], None)] if chain else at[:3 if dense else 1]
        if _native.available() and rank < 2 and team.n <= 3000:
            tried = []
            for m, at in _one_waves(sub, roots, S, judge, dense, t0 + 0.35 * seconds + 0.5):
                add("stretched waves", [m])
                tried.append((_promise(m, S, D, judge), m, at))
            if dense and seconds > 0:
                add("stretched waves", _refine(team, tried, lambda m: _promise(m, S, D, judge), t0 + 0.5 * seconds))
    if not team.is_tree and dense:
        periods = np.unique(np.round(np.linspace(1.0, 6.0, 9), 3)) / team.wmax.min()
        add("waves on two trees", (m for _, m in two_tree_plans(team, periods)))
    return sorted(out, key=lambda c: c[:2])


def _polish_candidates(pool, cand, deadline, most, tries=60):
    """3. Linear programs for at most `tries` promising ones, until `most` of them gave a legal plan."""
    seen, legal = set(), 0
    for score, _, kind, m in cand:
        if seen and clock.now() > deadline or len(seen) >= tries or legal >= most:
            break
        key = len(m), f"{score:.4g}", f"{m.H:.4g}"
        if key in seen:
            continue
        seen.add(key)
        if len(m) <= LP_MEETINGS:
            legal += pool.add(m, kind)
        else:                                                     # large teams: keep the plan as it is if it is legal
            pool.keep(value(m, pool.S, pool.D, pool.judge)[0], kind, m)


# Shares of the search time for the clockwork: small teams; teams where the local search still follows; large teams.  And most of its plans to polish.
CLOCKWORK, CLOCKWORK_PLANS = (0.12, 0.3, 0.7), (12, 6, 4)
KEPT = "one clock, meetings left out"


def _from_clockwork(team, pool, S, judge, seconds, seed):
    """4. The timetable of one common speed without the meetings nobody needs.  Returns the unpolished plans as further starts for step 6."""
    size = int(team.n > LARGE) + int(team.n > SEARCH_ROBOTS)
    t0, most = clock.now(), CLOCKWORK_PLANS[size]
    if team.n <= LARGE:
        raw = []
        for m in clockwork.varied(team, S, judge, np.random.default_rng(seed)):
            if m is not None:
                raw.append(m)
                for x in (m, handed_over_twice(m)):
                    pool.add(x, KEPT, rounds=2)
            if clock.now() > t0 + CLOCKWORK[0] * seconds:
                break
        return sorted(raw, key=lambda m: _promise(m, S, None, judge))[:most]
    found = clockwork.plans(team, S, judge, CLOCKWORK[size] * seconds, seed, most)
    for _, m in found:
        for x in (m, handed_over_twice(m)):
            if judge == "peak" and team.n > LARGE:
                pool.add_large(x, KEPT, t0 + 2 * seconds)
            elif len(x) <= LP_MEETINGS:
                pool.add(x, KEPT)
        if clock.now() > t0 + (1.3 if size == 2 else 0.6) * seconds:
            break
    return [m for _, m in found]


GEARS, GEARS_DRAWN = 0.4, 0.3  # share of an attempt for step 5, and share of that for drawing patterns; the rest is for polishing
IN_GEAR = "parts at different speeds"


def _from_gears(pool, gears, level, seconds):
    """5. Small trees: parts of the team at different speeds (gears.py), polished.  level: deviation to beat."""
    t0, drawing = clock.now(), 0.0
    while clock.now() < t0 + GEARS * seconds:
        now = clock.now()
        if drawing <= GEARS_DRAWN * (now - t0) or now - t0 < 0.1 * GEARS * seconds:
            gears.draw()
            drawing += clock.now() - now
            continue
        pattern, m = gears.best(1.1 * level) or (None, None)
        if m is None:
            drawing = 0.0                                          # nothing to polish: draw on
            gears.draw()
            continue
        r = polish(m, pool.S, None, pool.judge, 3, False)
        if r is not None:
            pattern.result = min(pattern.result, r[1])
            pool.keep(r[1], IN_GEAR, r[0])


ATTEMPT, LAST_WORD = 1.5, 0.3             # seconds per attempt in _improve; share of the time for going on from all of them together


def _improve(team, pool, cand, rng, deadline, common, seed):
    """Steps 4 to 6.  Where small teams have clockwork plans the time is cut into attempts that know nothing of each other, before the search
    goes on from the best plans of all: one long search settles on the first good pattern, and more time does not get it away from there."""
    S, D, judge = pool.S, pool.D, pool.judge
    local = team.n <= SEARCH_ROBOTS and _native.available()
    clocked = S is not None and _native.available() and clockwork.read_clock(team) is not None
    gears = (
        Gears(team, S, judge, common, rng) if S is not None and local and team.is_tree and team.n <= LARGE and common is not None else None
    )
    total = deadline - clock.now()
    attempts = int(np.clip((1 - LAST_WORD) * total / ATTEMPT, 1, 12)) if (clocked or gears) and team.n <= LARGE else 1
    raw = list(cand)
    for k in range(attempts if clocked or gears else 0):
        own = Pool(S, D, judge)
        own.waves, own.equal = list(pool.waves), list(pool.equal)
        left = (deadline - clock.now() - (LAST_WORD * total if attempts > 1 else 0)) / (attempts - k)
        end = clock.now() + left
        share = left if attempts > 1 else total
        if gears:
            _from_gears(own, gears, value(common, S, D, judge)[0], share)
        kept = []
        if clocked:
            kept = _from_clockwork(team, own, S, judge, share, seed + 1000 * k)
        kept = [(_promise(m, S, D, judge), len(raw) + q, KEPT, m) for q, m in enumerate(kept)]
        raw += kept
        if attempts > 1:
            _local_search(team, own, cand + kept, rng, end, S, D, judge, common)
        for v, _, kind, m in own.waves + own.equal:
            pool.keep(v, kind, m)
    if local and raw:
        pool.runs = _local_search(team, pool, raw, rng, deadline, S, D, judge, common)


def find_waves(team, S=None, D=None, judge="peak", seconds=3.0, seed=0, trees=None, start=()):
    """Best wave plan found for a target staleness S or a target deviation D.  Returns the pool (possibly empty).
    `start`: plans to try as well (for example from a neighbouring target); the last one, if any, is taken for the common speed."""
    t0, rng = clock.now(), np.random.default_rng(seed)
    pool = Pool(S, D, judge)
    if trees is None:
        trees = relay_trees(team, budget=min(2.0, 0.3 * seconds + 0.2))
    cand = _candidates(team, S, D, judge, seconds, trees, t0)
    for m in start:
        pool.add(m, "searched plan")
    if team.n > LARGE:                                             # polishing the common speed alone can take longer than the whole search
        t0 = clock.now()
    if seconds == 0 and team.n < LARGE:  # effort="fast": a fixed amount of work, so that a busy machine changes nothing
        _polish_candidates(pool, cand, clock.now() + FAST_LIMIT, FAST[judge], FAST[judge])
    else:
        _polish_candidates(pool, cand, clock.now() + max(0.3, SETTINGS["first"] * seconds), 12 if team.n >= LARGE else 60)
    if seconds > 0:
        _improve(team, pool, cand, rng, t0 + seconds, start[-1] if len(start) else None, int(seed))
    if pool.best and len(pool.best[3]) <= (LP_MEETINGS if team.is_tree else MOST_REPEATED):
        pool.add(pool.best[3], pool.best[2], rounds=10, fine=True)
    if pool.best and S is not None and judge == "peak" and team.n > SEARCH_ROBOTS and seconds > 0:
        pool.add_large(handed_over_twice(pool.best[3]), pool.best[2], clock.now() + 0.5 * seconds)
    return pool
