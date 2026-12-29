"""What no strategy can beat.  Numbers S1, S3, S4, S5, S10 refer to docs/STATEMENTS.md.

Every function says under which conditions its bound is proved and returns None (or a weaker, still valid bound)
otherwise.  The arithmetic is ordinary floating point.
"""
from dataclasses import dataclass
import heapq
import numpy as np


SAME_PHASE = 1e-6                         # contacts of one robot closer than this (in laps) count as coincident


@dataclass
class Floor:
    """No strategy has a smaller peak (time mean) staleness than `peak` (`mean`)."""
    peak: float
    mean: float
    source: str


def _frac(x):
    x = x - np.floor(x)
    return 0.0 if x > 1 - 1e-9 else float(x)


# ---- one region per contact ----------------------------------------------------------------------------------------
def _merged_outer(team):
    """One outer polygon per contact, or None where the hulls of several components cannot be joined."""
    out = []
    for c in team.contacts:
        if len(c.outer) == 1:
            out.append(c.outer[0])
        else:                                                   # shift the components next to the first one and join them
            ref = c.outer[0].mean(0)
            out.append(np.vstack([V - np.rint(V.mean(0) - ref) for V in c.outer]))
    return out


def _single_patch_model(team):
    """(centre phase, offset polygon) data for S1: contact arcs of one robot disjoint, one convex set per contact.
    Returns cen[(i, j)], poly[(i, j)] (offsets, own robot first), or None if S1 does not apply."""
    cen, poly = {}, {}
    arcs = [[] for _ in range(team.n)]
    for c, V in zip(team.contacts, _merged_outer(team)):
        m = 0.5 * (V.min(0) + V.max(0))
        w = V.max(0) - V.min(0)
        if w.max() >= 1:
            return None
        cen[c.i, c.j], cen[c.j, c.i] = m
        poly[c.i, c.j], poly[c.j, c.i] = V - m, (V - m)[:, ::-1]
        arcs[c.i].append((V[:, 0].min(), w[0]))
        arcs[c.j].append((V[:, 1].min(), w[1]))
    for A in arcs:
        A = sorted((a - np.floor(a), w) for a, w in A)
        for k in range(len(A)):
            a, w = A[k]
            b = A[(k + 1) % len(A)][0] + (k + 1 == len(A))
            if len(A) > 1 and a + w > b + 1e-12:
                return None
    return cen, poly


def _neighbours(team):
    nb = [[] for _ in range(team.n)]
    for c in team.contacts:
        nb[c.i].append(c.j)
        nb[c.j].append(c.i)
    return nb


# ---- staleness ------------------------------------------------------------------------------------------------------
def floor(team):
    """Least peak and mean staleness of any strategy.  Best of the proved bounds that apply:
    S1 for trees with one convex region per contact and disjoint arcs; S10a for graphs with point contacts at different
    phases; otherwise the fastest relay time plus the longest stretch in which one of the two robots reaches nobody.
    Robots with a free direction (team.free) count at every place with the direction that is faster there, so the bound holds for every
    choice of one direction per robot, kept for ever.  Robots that reverse on the way are not covered: they can be fresher."""
    if "floor" not in team.cache:
        P = 1 / team.wmax
        nb = _neighbours(team)
        tree = len(team.contacts) == team.n - 1
        model = _single_patch_model(team) if tree else None
        if model:
            team.cache["floor"] = _floor_tree(team, P, nb, *model)
        else:
            team.cache["floor"] = _floor_graph(team, P, nb)
    return team.cache["floor"]


def _floor_tree(team, P, nb, cen, poly):
    """S1.  Only pairs of leaves are needed: along a route the travel time and the longest inner lap can only grow."""
    low, ways = {}, lambda i: (1.0, -1.0) if team.free[i] else (1.0,)
    for (i, j), V in poly.items():
        x, y = [P[i] * s * V[:, 0] for s in ways(i)], [P[j] * s * V[:, 1] for s in ways(j)]
        low[i, j] = dict(arrive=float(min(a.min() for a in x)), leave=float(min((-b).min() for b in y)),
                         both=float(min((a - b).min() for a in x for b in y)), width=float(np.ptp(V[:, 0])))

    def ahead(k, p, j):
        """Way of robot k from its contact with p to that with j, in laps."""
        d = _frac(cen[k, j] - cen[k, p])
        return min(d, _frac(cen[k, p] - cen[k, j])) if team.free[k] else d
    best = max((1 - low[i, j]["width"]) * P[i] for i, j in low)
    mean = 0.0
    for u in range(team.n):
        if len(nb[u]) != 1:
            continue
        r = nb[u][0]
        out = (1 - low[u, r]["width"]) * P[u]
        stack = [(r, u, low[u, r]["leave"], 0.0)]                # robot, where the news came from, time so far, longest inner lap
        while stack:
            k, p, f, lap = stack.pop()
            lap = max(lap, P[k])
            for j in nb[k]:
                if j == p:
                    continue
                go = f + ahead(k, p, j) * P[k]
                if len(nb[j]) == 1:
                    f_uv = go + low[k, j]["arrive"]
                    best = max(best, f_uv + max(lap, out, (1 - low[j, k]["width"]) * P[j]))
                    mean = max(mean, f_uv + 0.5 * lap)              # inner robots only, as in S1
                else:
                    stack.append((j, k, go + low[k, j]["both"], lap))
    return Floor(float(best), float(mean), "S1: fastest relay plus one lap, any strategy (proved)")


def fastest_relay(team):
    """F[u, v]: lower bound on the travel time of news from u to v over any route (Dijkstra over robot and contact patch).
    Inside a robot's contact arc no time is charged; between disjoint arcs the gap at the robot's top speed."""
    n, P = team.n, 1 / team.wmax
    port = [[] for _ in range(n)]                              # (contact, component, neighbour, arc start, arc length)
    for e, c in enumerate(team.contacts):
        for q, V in enumerate(c.outer):
            for r, s, k in ((c.i, c.j, 0), (c.j, c.i, 1)):
                port[r].append((e, q, s, float(V[:, k].min()), float(min(np.ptp(V[:, k]), 1.0))))
    hop = [{} for _ in range(n)]
    for r in range(n):
        for e, q, _, a, w in port[r]:
            L = []
            for e2, q2, s2, a2, w2 in port[r]:
                gap = _frac(a2 - a)                            # from the start of the first arc to the start of the second
                wait = 0.0 if (gap <= w + 1e-12 or gap + w2 >= 1 - 1e-12) else min(gap - w, 1 - gap - w2) if team.free[r] else gap - w
                if e2 != e:
                    L.append((wait * P[r], (s2, e2, q2)))
            hop[r][e, q] = L
    F = np.full((n, n), np.inf)
    for u in range(n):
        F[u, u] = 0
        done = set()
        heap = [(0.0, s, e, q) for e, q, s, _, _ in port[u]]
        heapq.heapify(heap)
        while heap:
            t, r, e, q = heapq.heappop(heap)
            if (r, e, q) in done:
                continue
            done.add((r, e, q))
            F[u, r] = min(F[u, r], t)
            for dt, (s, e2, q2) in hop[r][e, q]:
                if (s, e2, q2) not in done and s != u:
                    heapq.heappush(heap, (t + dt, s, e2, q2))
    return F


def _separators(team, nb, P, cen):
    """S10a: largest P_k / m_k over robots k separating u from v; m_k = times per lap k turns from u's side to v's side."""
    n = team.n
    X = np.zeros((n, n))
    for k in range(n):
        side = np.full(n, -1)
        parts = 0
        for s in range(n):
            if s == k or side[s] >= 0:
                continue
            side[s] = parts
            todo = [s]
            for x in todo:
                for y in nb[x]:
                    if y != k and side[y] < 0:
                        side[y] = parts
                        todo.append(y)
            parts += 1
        if parts < 2:
            continue
        order = [side[y] for _, y in sorted((_frac(cen[k, y]), y) for y in nb[k])]
        for a in range(parts):
            for b in range(parts):
                if a != b:
                    z = [s for s in order if s in (a, b)]
                    m = sum(z[i] == a and z[(i + 1) % len(z)] == b for i in range(len(z)))
                    w = np.ix_(side == a, side == b)
                    X[w] = np.maximum(X[w], P[k] / m)
    return X


def _quiet(team):
    """Longest stretch of each robot's loop, in laps, on which it can reach nobody."""
    arcs = [[] for _ in range(team.n)]
    for c in team.contacts:
        for V in c.outer:
            arcs[c.i].append((V[:, 0].min(), V[:, 0].max()))
            arcs[c.j].append((V[:, 1].min(), V[:, 1].max()))
    out = np.zeros(team.n)
    for i, A in enumerate(arcs):
        A = sorted((a - np.floor(a), a - np.floor(a) + min(b - a, 1.0)) for a, b in A)
        end = max(b for _, b in A) - 1                             # arcs that run over phase 1
        for a, b in A:
            out[i] = max(out[i], a - end)
            end = max(end, b)
        out[i] = min(max(out[i], A[0][0] + 1 - end), 1.0)
    return out


def _floor_graph(team, P, nb):
    F = fastest_relay(team)
    off = ~np.eye(team.n, dtype=bool)
    base = float(F[off].max())
    if team.points:
        cen = {}
        for c in team.contacts:
            cen[c.i, c.j], cen[c.j, c.i] = c.outer[0][0]
        different = all(len({round(_frac(cen[i, j]), 9) for j in nb[i]}) == len(nb[i]) for i in range(team.n))
        if different:
            d = P / np.array([len(x) for x in nb])
            extra = np.maximum(np.maximum(d[:, None], d[None]), _separators(team, nb, P, cen))
            return Floor(float((F + extra)[off].max()), base, "S10a: fastest relay plus the refresh gap, any strategy (proved)")
    # A robot out of everybody's range for a time g sends nothing dated inside that stretch and receives nothing in it, so
    # some news from it (or to it) is f + g old: the end-robot argument of S1, which needs no tree.
    g = _quiet(team) * P
    peak = float((F + np.maximum(g[:, None], g[None]))[off].max())
    return Floor(peak, base, "fastest relay plus the longest stretch out of range; not in STATEMENTS.md, see PLANNER.md")


# ---- team deviation ------------------------------------------------------------------------------------------------
@dataclass
class DeviationBound:
    """No strategy with the given peak staleness has a smaller team deviation than `value`."""
    value: float
    source: str
    optimal_common_speed: float = None      # S4: this constant common speed attains the bound


def common_speed_cost(pref, v_low, v_high=np.inf):
    """Least sum |v - w_i| over common speeds v in [v_low, v_high], and that v."""
    v = float(np.clip(np.median(pref), v_low, max(v_low, v_high)))
    return float(np.abs(v - pref).sum()), v


def _routes(team):
    """Leaf-to-leaf routes of a tree, as lists of robots."""
    order = team.chain_order()
    if order:
        return [order]
    out = []
    for u in team.leaves():
        stack = [(u, [u])]
        while stack:
            k, path = stack.pop()
            for v, _ in team.nb[k]:
                if len(path) < 2 or v != path[-2]:
                    if len(team.nb[v]) == 1:
                        if v > u:
                            out.append(path + [v])
                    else:
                        stack.append((v, path + [v]))
    return out


def _least_rate(distance, w, P, D):
    """S3 for one direction: least deviation per time unit that the journeys in this direction cost.

    A journey that follows its predecessor after a time g <= D (D = allowed staleness minus fastest transit) has a slack of
    D - g to hand out.  Robot i covers `distance` d_i on it and exceeds its preferred distance by e_i = d_i (1 - w_i P_i)
    minus w_i times its slack, but by no less than 0.  The least total E(slack) gives slack to the largest w_i first, so it
    is piecewise linear, and E(D - g) / g is monotone on every piece: the minimum over g is at a corner."""
    k = np.argsort(-w, kind="stable")
    e = (distance * (1 - w * P))[k]
    used = np.r_[0.0, np.cumsum(e / w[k])]                       # slack that brings the first j robots down to excess 0
    rest = np.maximum(e.sum() - np.r_[0.0, np.cumsum(e)], 0.0)
    ok = used < D * (1 - 1e-12)
    return float((rest[ok] / (D - used[ok])).min())


def _same_both_ways(team, r):
    """Are the ways between the contacts of robot r as long in one direction as in the other?"""
    at = [c.patches[0][0, 0 if c.i == r else 1] for c in team.contacts if r in (c.i, c.j)]
    way = np.mod(np.array(at) - at[0], 1.0)
    return (np.minimum(np.abs(way - 0.5), np.minimum(way, 1 - way)) < 1e-9).all()


def deviation_bound(team, S, most_routes=2000):
    """Best of S3 and S4 over all leaf-to-leaf routes; None if neither says anything (contact regions, cycles, S too large).
    S4 needs the two contacts of every inner robot of the route at different phases.  In S3 a robot with coincident contacts
    counts as distance 0 in both directions: news can pass it at once."""
    if not (team.is_tree and team.points and len(team.live) == len(team.contacts)):
        return None
    if any(team.free[r] and len(team.nb[r]) > 1 and not _same_both_ways(team, r) for r in range(team.n)):
        return None                                                # other directions might need less
    if S < floor(team).peak * (1 - 1e-9):
        return DeviationBound(np.inf, "below the staleness floor: impossible (S1)")
    at = {}
    for c in team.contacts:
        at[c.i, c.j], at[c.j, c.i] = c.patches[0][0]
    best = None
    chain = team.chain_order() is not None
    for route in _routes(team)[:most_routes]:
        r = np.array(route)
        k = r[1:-1]
        if len(k) == 0:
            continue
        x = np.array([_frac(at[r[i], r[i + 1]] - at[r[i], r[i - 1]]) for i in range(1, len(r) - 1)])
        same = np.minimum(x, 1 - x) < SAME_PHASE
        ahead, back = np.where(same, 0.0, x), np.where(same, 0.0, 1 - x)
        P, w = 1 / team.wmax[k], team.pref[k]
        R, L = float((ahead * P).sum()), float((back * P).sum())
        if not same.any() and S < min(R, L) + 2 * (1 / team.wmax[r]).min() * (1 - 1e-12) and S > max(R, L):
            low = max(len(r) / (2 * S), 1 / (S - R), 1 / (S - L), team.wmin[r].max())
            val, v = common_speed_cost(team.pref[r], low)
            half = abs(x.sum() - (len(r) - 2) / 2) < 1e-9
            fits = v <= team.wmax[r].min() * (1 + 1e-12) and v >= len(r) / (2 * S) * (1 - 1e-12)
            cand = DeviationBound(val, "S4: less than one lap above the minimum one common speed is optimal (proved, any strategy)",
                                  v if chain and half and fits else None)
        elif S > max(R, L):
            value = _least_rate(ahead, w, P, S - R) + _least_rate(back, w, P, S - L)
            if value <= 0:
                continue
            cand = DeviationBound(value, "S3: price of fresh news (proved, any strategy)")
        else:
            continue
        if best is None or cand.value > best.value:
            best = cand
    return best


def common_speed_limit(team):
    """S5a: on a chain with one convex region per contact and disjoint arcs, a team at one constant common speed w has
    peak staleness at least (n - b_1 - b_{n-1}) / (2 w), b = longest contact per lap at the two end edges.  Needs regions
    that extend less than one lap across the diagonal: otherwise a pair may meet twice per lap, and the bound is false.
    Returns the bound in laps, or None."""
    order = team.chain_order()
    if order is None or any(len(c.outer) != 1 for c in team.contacts) or _single_patch_model(team) is None:
        return None
    if max(np.ptp(c.outer[0][:, 0] - c.outer[0][:, 1]) for c in team.contacts) >= 1 - 1e-9:
        return None
    b = []
    for u, v in (order[:2], order[-2:]):
        e = next(e for w, e in team.nb[u] if w == v)
        b.append(max(chord(V)[1] for V in team.contacts[e].outer))
    return (team.n - sum(b)) / 2


def chord(V, c=None):
    """Contact of two robots at equal speed: the line x - y = c through the convex polygon V.
    Returns (c, length); without c the line with the longest chord."""
    V = np.asarray(V, float)
    if len(V) == 1:
        return float(V[0, 0] - V[0, 1]), 0.0
    d = V[:, 0] - V[:, 1]

    def cut(c):
        x = []
        for k in range(len(V)):
            a, b = d[k] - c, d[(k + 1) % len(V)] - c
            if a * b <= 0:
                if abs(a - b) < 1e-15:
                    x += [V[k, 0], V[(k + 1) % len(V), 0]]
                else:
                    x.append(V[k, 0] + (V[(k + 1) % len(V), 0] - V[k, 0]) * a / (a - b))
        return max(x) - min(x) if x else 0.0
    if c is not None:
        return c, cut(c)
    best = max(((cut(q), q) for q in d), default=(0.0, d[0]))    # the chord length is concave between corners, piecewise linear
    return float(best[1]), float(best[0])


def exact_rate_floor(team):
    """S7d: least peak staleness of any strategy in which every robot keeps exactly its preferred long-run lap rate
    (trees, point contacts): fastest relay plus the longest preferred lap on the route.  None if it does not apply."""
    if not (team.is_tree and team.points and len(team.live) == len(team.contacts)):
        return None
    at = {}
    for c in team.contacts:
        at[c.i, c.j], at[c.j, c.i] = c.patches[0][0]
    P, lap, best = 1 / team.wmax, 1 / team.pref, 0.0
    for u in team.leaves():
        v = team.nb[u][0][0]
        stack = [(v, u, 0.0, max(lap[u], lap[v]))]
        while stack:
            k, p, f, longest = stack.pop()
            best = max(best, f + longest)
            stack += [(j, k, f + _frac(at[k, j] - at[k, p]) * P[k], max(longest, lap[j])) for j, _ in team.nb[k] if j != p]
    return float(best)
