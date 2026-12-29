"""The convex part of the problem.

Fix the order of every robot's meetings, the whole laps it drives between them and the convex patch used at each
meeting.  What is left - meeting times, meeting places inside the patches, the period - is a linear program once
everything is divided by the period: distances, durations and staleness are linear, the deviation is a sum of
absolute values, and the news relays that exist now stay valid as long as the order of meetings is kept.
(In the language of Cha and Shell: the order and the lap counts are the path through the graph, the rest is the convex set.)
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from . import clock
from .timetable import Meetings, TOL


MOST_RELAYS = 25000                      # larger linear programs take many seconds; see polish_large
OLD = 0.85                               # polish_large: rows for news older than this share of the target


def _penalty(team):
    """Price of a missed target or a broken limit while a plan is repaired: more than what a large team can save by it."""
    return 20.0 * max(1.0, team.n / 20)


def _halfplanes(V):
    """A u <= b for a convex polygon (counter-clockwise, or a segment)."""
    step = np.roll(V, -1, axis=0) - V
    size = np.hypot(step[:, 0], step[:, 1])
    ok = size > 1e-13
    A = np.c_[step[ok, 1], -step[ok, 0]] / size[ok, None]
    b = (A * V[ok]).sum(1)
    if len(V) == 2:                                              # segment: close it at both ends
        t = (V[1] - V[0]) / np.linalg.norm(V[1] - V[0])
        A, b = np.vstack([A, t, -t]), np.r_[b, t @ V[1], -t @ V[0]]
    return A, b


def thin(V, corners=10):
    """A polygon inside the convex patch V with at most about `corners` of its corners: extreme points first."""
    if len(V) <= corners:
        return V
    pick = np.unique(np.r_[[f(V @ d) for d in np.array([[1, 0], [0, 1], [1, -1], [1, 1]]) for f in (np.argmin, np.argmax)]])
    step = max(1, int(np.ceil(len(V) / max(corners - len(pick), 1))))
    return V[np.union1d(pick, np.arange(0, len(V), step))]


def _patch_sides(team, e, q, place, fine):
    """Half-planes A u <= b of a patch, or of a simpler polygon inside it if `place` allows and no precision is needed."""
    known = team.cache.setdefault("sides", {})
    if (e, q) not in known:
        V = team.contacts[e].patches[q]
        known[e, q] = _halfplanes(V), _halfplanes(thin(V))
    full, simple = known[e, q]
    return full if fine or (simple[0] @ place > simple[1] + 1e-9).any() else simple


class _Rows:
    """Collects the rows of A v <= b."""

    def __init__(self):
        self.r, self.c, self.v, self.b, self.count = [], [], [], [], 0

    def add(self, rows, cols, vals):
        """Coefficients; `rows` count from the start of the present block."""
        rows = np.asarray(rows)
        self.r.append(rows + self.count)
        self.c.append(np.asarray(cols))
        self.v.append(np.broadcast_to(np.asarray(vals, float), rows.shape))

    def close(self, rhs):
        """End of a block of len(rhs) rows."""
        self.b.append(np.asarray(rhs, float))
        self.count += len(rhs)

    def matrix(self, columns):
        at = np.concatenate(self.r), np.concatenate(self.c)
        return coo_matrix((np.concatenate(self.v), at), shape=(self.count, columns)).tocsr(), np.concatenate(self.b)


def _both_ends(m):
    """For a chain, where nobody has older news than an end robot has of the other end: when the oldest news changes in the course of one period.
    Rows (event, date of the news from the first end, date of that from the last end) in the order of time, all as event numbers
    period * M + meeting; between two events the oldest news is the older of the two.  None if some news never arrives."""
    order, n, M, H = m.team.chain_order(), m.team.n, len(m), m.H
    contact = {frozenset(pair): e for e, pair in enumerate(m.team.ends.tolist())}
    route = [contact[frozenset(pair)] for pair in zip(order, order[1:])]
    at = []
    for e in route:                                              # meetings of every contact over some periods, by time
        k = np.flatnonzero(m.e == e)
        k = k[np.argsort(m.t[k], kind="stable")]
        if not len(k):
            return None
        lap = np.repeat(np.arange(-n - 3, 3), len(k))
        at.append((m.t[np.tile(k, n + 6)] + lap * H, np.tile(k, n + 6) + lap * M))

    def news(way):
        """{arrival at the far end: the newest departure that reaches it}"""
        now, start = way[0]
        last = start                                             # a team of two has only this contact
        for times, event in way[1:]:
            q = np.searchsorted(times, now - 1e-9 * H)
            now, start, q = now[q < len(times)], start[q < len(times)], q[q < len(times)]
            now, last = times[q], event[q]
        return dict(zip(last.tolist(), start.tolist()))          # later departures overwrite earlier ones
    sides = news(at), news(at[::-1])
    date, rows = [None, None], []
    for event in sorted(set(sides[0]) | set(sides[1]), key=lambda k: (m.t[k % M] + (k // M) * H, k)):
        date = [side.get(event, old) for side, old in zip(sides, date)]
        if 0 <= event < M:
            if None in date:
                return None
            rows.append((event, *date))
    return np.array(rows) if rows else None


def _program(m, S=None, D=None, judge="peak", trust=None, guess=None, fine=True, relays=None):
    """One linear program around the plan m; returns a new plan or None.  relays: only these pairs (arrival, news it replaces) get a row,
    and an interior point method is used.
    S given: least deviation with staleness <= S.  D given: least (staleness - guess/period) with deviation <= D.

    With z = (old period) / (new period), everything is multiplied by z; then times, places and z enter linearly:
      columns                       meaning (all times z)
      0 .. M-1                      time of each meeting
      Z                             z itself
      X + k, Y + k                  phases of the two robots at the k-th meeting that has a choice of place (`wide`)
      U + l                         |distance - preferred distance| of leg l
      A                             staleness
      rows, in blocks
      four per leg                  U >= +-(distance - preferred distance), lowest and highest speed
      a few per wide meeting        its place lies in its patch
      one per relay (peak)          arrival - date of the news it replaces <= staleness;   (mean) one linear model, on chains with columns for
                                    the date of the oldest news, so that the model knows when another news becomes the oldest
      one                           the target: staleness <= S, or sum of U <= D"""
    T, M, H = m.team, len(m), m.H
    L = m.legs()
    if len(L.start) < T.n:
        return None
    if relays is None:
        info = m.staleness(mean=judge == "mean", rows=True)
        if not np.isfinite(info["peak"]) or (judge == "peak" and len(info["relays"]) > MOST_RELAYS):
            return None
    legs = len(L.robot)
    wide = np.array([len(T.contacts[e].patches[q]) > 1 for e, q in zip(m.e, m.q)])
    pos = np.full(M, -1)
    pos[wide] = np.arange(wide.sum())
    nw = int(wide.sum())
    Z, X, Y, U, A = M, M + 1, M + 1 + nw, M + 1 + 2 * nw, M + 1 + 2 * nw + legs
    columns = A + 3                                              # and two that measure how much the target and the limits are broken
    OVER, FAST = A + 1, A + 2
    R, leg = _Rows(), np.arange(legs)

    # distance of a leg = whole z + place(end) - place(start);  duration = time(end) - time(start) + wrap H
    from_i = {k: m.a[at] == L.robot for k, at in (("start", L.k0), ("end", L.k1))}

    def leg_rows(per_time, per_lap):
        """Coefficients of per_time * duration + per_lap * distance; returns the constant part."""
        R.add(leg, L.k1, per_time), R.add(leg, L.k0, -per_time)
        fixed = per_lap * L.whole
        for name, at, sign in (("end", L.k1, 1.0), ("start", L.k0, -1.0)):
            i, w = from_i[name], wide[at]
            place = np.where(i, m.x[at], m.y[at])
            fixed = fixed + np.where(w, 0.0, sign * per_lap * place)
            R.add(leg[w], (np.where(i, X, Y) + pos[at])[w], sign * per_lap)
        R.add(leg, np.full(legs, Z), fixed)
        return per_time * L.wrap * H
    pref, lowest, highest = T.pref[L.robot], T.wmin[L.robot], T.wmax[L.robot]
    for per_time, per_lap, is_cost in ((-pref, 1.0, True), (pref, -1.0, True), (-highest, 1.0, False), (lowest, -1.0, False)):
        const = leg_rows(per_time, per_lap)
        R.add(leg, U + leg if is_cost else np.full(legs, FAST), -1.0)
        R.close(-const - (0 if is_cost else 1e-10))

    if judge == "peak":
        r = info["relays"] if relays is None else relays
        rows = np.arange(len(r))
        R.add(rows, r[:, 0] % M, 1.0), R.add(rows, r[:, 1] % M, -1.0), R.add(rows, np.full(len(r), A), -1.0)
        R.close(-(r[:, 0] // M - r[:, 1] // M) * H)
    elif (ends := _both_ends(m) if T.chain_order() else None) is not None:
        # Time mean on a chain.  With the events t_k and the dates d_k of the oldest news after them,
        # period x mean = period x t_0 + period^2 / 2 - sum of d_k (t_k+1 - t_k); only these products have to be linearised.
        count, dates = len(ends), columns
        columns += count
        rows, after = np.arange(count), np.roll(np.arange(count), -1)
        when = m.t[ends[:, 0]]
        gap = np.r_[when[1:], when[0] + H] - when
        first, last = (m.t[ends[:, c] % M] + (ends[:, c] // M) * H for c in (1, 2))
        now = np.minimum(first, last)
        for c in (1, 2):
            R.add(rows, dates + rows, 1.0), R.add(rows, ends[:, c] % M, -1.0)
            R.close((ends[:, c] // M) * H)
        R.add(rows, ends[:, 0], 1.0), R.add(rows, ends[after, 0], -1.0)                   # the order of the events stays
        R.close(np.r_[np.zeros(count - 1), H] + 1e-12)
        slope = np.zeros(M)
        slope[ends[0, 0]] = H
        np.add.at(slope, ends[after, 0], -now), np.add.at(slope, ends[:, 0], now)
        R.add(np.zeros(M + count + 1, int), np.r_[np.arange(M), dates + rows, A], np.r_[slope, -gap, -H])
        R.close([-H * H / 2 + now[-1] * H - now @ gap])
    else:                                                        # first-order model of the time mean around the present times
        q = info["oldest"]
        when, news = m.t[q[:, 0] % M] + (q[:, 0] // M) * H, m.t[q[:, 1] % M] + (q[:, 1] // M) * H
        before, stop = np.r_[news[-1] - H, news[:-1]], np.r_[when[1:], when[0] + H]
        slope = np.zeros(M)
        np.add.at(slope, q[:, 0] % M, (news - before) / H)
        np.add.at(slope, q[:, 1] % M, -(stop - when) / H)
        R.add(np.zeros(M + 1, int), np.r_[np.arange(M), A], np.r_[slope, -1.0])
        R.close([slope @ m.t - info["mean"]])
    cost, W = np.zeros(columns), T.wmax.max()
    cost[OVER], cost[FAST] = _penalty(T) * (1 if S is None else W * W), _penalty(T) * (1 / W if S is None else 1) * T.n
    if S is not None:
        cost[U:U + legs] = 1.0
        R.add([0, 0, 0], [A, Z, OVER], [1.0, -S, -1.0])
        R.close([-1e-9 * S])
    else:
        cost[A], cost[Z] = 1.0, -guess
        cost[U:U + legs] = 1e-6
        R.add(np.zeros(legs + 1, int), np.r_[U + leg, OVER], np.r_[np.ones(legs), -1.0])
        R.close([D * H])
    low, up = np.full(columns, -np.inf), np.full(columns, np.inf)
    low[Z], up[Z] = 0.2, 5.0
    low[U:U + legs] = low[OVER] = low[FAST] = 0.0
    low[0] = up[0] = m.t[0]
    if trust is not None:
        low[:M], up[:M] = np.maximum(low[:M], m.t - trust), np.minimum(up[:M], m.t + trust)
        low[Z], up[Z] = max(0.2, 1 - trust / H), min(5.0, 1 + trust / H)

    for k in np.flatnonzero(wide):
        G, g = _patch_sides(T, int(m.e[k]), int(m.q[k]), (m.x[k], m.y[k]), fine)
        rows = np.arange(len(g))
        (
            R.add(rows, np.full(len(g), X + pos[k]), G[:, 0]),
            R.add(rows, np.full(len(g), Y + pos[k]), G[:, 1]),
            R.add(rows, np.full(len(g), Z), -g),
        )
        R.close(np.zeros(len(g)))
    matrix, rhs = R.matrix(columns)
    if relays is not None:
        sol = linprog(cost, A_ub=matrix, b_ub=rhs, bounds=np.c_[low, up], method="highs-ipm")
    else:
        sol = linprog(cost, A_ub=matrix, b_ub=rhs, bounds=np.c_[low, up], method="highs",
                      options=dict(presolve=False, primal_feasibility_tolerance=1e-10, dual_feasibility_tolerance=1e-9,
                                   simplex_dual_edge_weight_strategy="devex" if judge == "peak" else None))
    if sol.status != 0 or sol.x is None:
        return None
    v, z = sol.x, sol.x[Z]
    x, y = m.x.copy(), m.y.copy()
    x[wide], y[wide] = v[X:X + nw] / z, v[Y:Y + nw] / z
    return Meetings(T, m.e, v[:M] / z, x, y, H / z, m.q)


def value(m, S=None, D=None, judge="peak"):
    """(objective, staleness, deviation); infinite if the plan breaks its target or a speed limit."""
    dev = m.deviation()
    if not np.isfinite(dev):
        return np.inf, np.inf, np.inf
    s = m.staleness(mean=judge == "mean")[judge]
    if S is not None:
        return (dev if s <= S * (1 + 1e-9) else np.inf), s, dev
    return (s if dev <= D * (1 + 1e-9) + 1e-12 else np.inf), s, dev


def _merit(m, S, D, judge):
    """(merit, objective): the merit is finite for plans that miss the target or a speed limit, so that repairs can be
    compared; the objective is infinite for them."""
    L, W = m.legs(), m.team.wmax.max()
    s = m.staleness(mean=judge == "mean")[judge]
    if len(L.start) < m.team.n or not np.isfinite(s):
        return np.inf, np.inf, s
    dev = L.dev.sum() / m.H
    legal = (L.bad <= 2 * TOL).all()
    price = _penalty(m.team)
    broken = price * L.bad[L.bad > 2 * TOL].sum() * W
    if S is not None:
        return dev + broken + price * W * max(0.0, s / S - 1), dev if legal and s <= S * (1 + 1e-9) else np.inf, s
    return s + broken / W ** 2 + price * max(0.0, dev - D) / W ** 2, s if legal and dev <= D * (1 + 1e-9) + 1e-12 else np.inf, s


def polish(m, S=None, D=None, judge="peak", rounds=6, fine=True):
    """Repeat: solve the linear program, choose lap counts and relays again.  Returns (plan, objective) or None.
    The start may break limits or targets; the result never does."""
    cur = m
    merit, best, guess = _merit(m, S, D, judge)
    if not np.isfinite(merit):
        return None
    out = m if np.isfinite(best) else None
    longest = 0.4 / m.team.wmax.max()                            # the program for the mean is only good near the present plan
    trust = None if judge == "peak" else longest
    for _ in range(rounds if judge == "peak" else 3 * rounds):
        new = _program(cur, S, D, judge, trust, guess, fine)
        now, obj, s = _merit(new, S, D, judge) if new is not None else (np.inf, np.inf, np.inf)
        if obj < best:
            best, out = obj, new
        if now < merit - 1e-6 * abs(merit):
            cur, merit, guess = new, now, min(guess, s) if S is None else guess
            if trust:
                trust = min(2 * trust, longest)
        elif trust and trust > 0.01 * longest:
            trust *= 0.3
        else:
            break
    return (out, best) if out is not None else None


def _ages(m, relays):
    r, M = relays, len(m)
    return m.t[r[:, 0] % M] - m.t[r[:, 1] % M] + (r[:, 0] // M - r[:, 1] // M) * m.H


def polish_large(m, S, rounds=5, deadline=np.inf):
    """polish() for the peak staleness S in large teams: only old news gets a row, and what becomes too old in one round has a row in
    the next; meetings move by at most a share of a lap per round.  Returns (plan, deviation) or None."""
    known, best, cur, step = np.zeros((0, 2), np.int64), None, m, 0.3 / m.team.wmax.max()
    _, objective, _ = _merit(m, S, None, "peak")
    if np.isfinite(objective):
        best = m, objective
    for _ in range(rounds):
        info = cur.staleness(rows=True)
        if not np.isfinite(info["peak"]):
            break
        new = info["relays"][_ages(cur, info["relays"]) > OLD * S]
        periods = len(m) * (new[:, 1] // len(m))                     # counted from the older of the two
        known = np.unique(np.vstack([known, new - periods[:, None]]), axis=0)
        cur = _program(cur, S, trust=step, relays=known)
        if cur is None:
            break
        _, objective, _ = _merit(cur, S, None, "peak")
        before = best[1] if best else np.inf
        if objective < before:
            best = cur, objective
        if objective > before * (1 - 2e-3) or clock.now() > deadline:
            if best is None or step < 0.1 / m.team.wmax.max() or clock.now() > deadline:
                break
            cur, step = best[0], 0.2 * step
    return best


def handed_over_twice(m, slack=0.13, apart=0.055):
    """Every meeting at which an oldest journey begins or ends becomes two: early in the contact, where old news is replaced, and late,
    where fresh news is taken along.  `slack`: journeys within so many laps of the oldest count; apart: laps from the middle."""
    v = m.team.wmax.max()
    info = m.staleness(rows=True)
    if not np.isfinite(info["peak"]):
        return m
    r = info["relays"][_ages(m, info["relays"]) > info["peak"] - slack / v]
    s = np.unique(r % len(m))
    wide = np.array([len(m.team.contacts[e].patches[q]) > 1 for e, q in zip(m.e[s], m.q[s])], bool)
    s = s[wide]
    t, x, y = (np.r_[a, a[s]] for a in (m.t, m.x, m.y))
    shift = np.zeros(len(t))
    shift[s], shift[len(m):] = -apart, apart
    return Meetings(m.team, np.r_[m.e, m.e[s]], t + shift / v, x + shift, y + shift, m.H, np.r_[m.q, m.q[s]])
