"""Shortest paths in graphs of convex sets, for polyhedral sets and piecewise linear costs.  Small, and written for one purpose: row.py.

The program is that of T. Marcucci, J. Umenberger, P. A. Parrilo and R. Tedrake, "Shortest paths in graphs of convex sets" (SIAM Journal on
Optimization, 2024).  Every edge has a flow y in [0, 1] and its own copy, scaled by y, of the points at its two ends.  What flows into a vertex
flows out again, points included.  With whole y the program is exact; with real y it is their convex relaxation, a lower limit.

    g = Graph()
    u = g.vertex(low, high, rows)              the set {x : low <= x <= high, a.x <= b for (a, b) in rows}
    x, y = g.ends(u, v)                        coordinates of the points at the two ends, as linear forms
    g.edge(u, v, zero=[...], below=[...],      these forms must be = 0, and <= 0
           absolute=[...], linear=form)        cost: the sum of |form|, plus one form as it is
    r = g.solve(source, target)                the best path by branch and bound:  r.value, r.bound, r.path, r.points
    r = g.solve(source, target, whole=False)   the relaxation:  r.value, r.flow;  then g.rounded(source, target, r.flow)

Two vertices may be joined by several edges.  The solver is HiGHS as it comes with SciPy."""
import time
from types import SimpleNamespace
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_matrix, vstack

INF = float("inf")


class Linear:
    """u . (point at the tail) + v . (point at the head) + c"""
    __slots__ = ("u", "v", "c")

    def __init__(self, u, v, c=0.0):
        self.u, self.v, self.c = u, v, c

    def __add__(self, other):
        if isinstance(other, Linear):
            return Linear(self.u + other.u, self.v + other.v, self.c + other.c)
        return Linear(self.u, self.v, self.c + other)

    def __mul__(self, k):
        return Linear(self.u * k, self.v * k, self.c * k)

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + -other

    def at(self, x, y):
        return float(self.u @ x + self.v @ y + self.c)


class Graph:
    def __init__(self):
        self.sets, self.edges = [], []

    def vertex(self, low, high, rows=(), info=None):
        self.sets.append(SimpleNamespace(low=np.array(low, float), high=np.array(high, float), n=len(low), info=info,
                                         rows=[(np.asarray(a, float), float(b)) for a, b in rows]))
        return len(self.sets) - 1

    def ends(self, u, v):
        nu, nv = self.sets[u].n, self.sets[v].n
        return [Linear(e, np.zeros(nv)) for e in np.eye(nu)], [Linear(np.zeros(nu), e) for e in np.eye(nv)]

    def edge(self, u, v, zero=(), below=(), absolute=(), linear=None, info=None):
        self.edges.append(SimpleNamespace(u=u, v=v, zero=zero, below=below, absolute=absolute, linear=linear, info=info, k=len(self.edges)))

    def prune(self, source, target):
        """Drops the edges that lie on no way from source to target."""
        def reached(start, tail, head):
            follow = {}
            for e in self.edges:
                follow.setdefault(getattr(e, tail), []).append(getattr(e, head))
            seen, todo = {start}, [start]
            while todo:
                for w in follow.get(todo.pop(), ()):
                    if w not in seen:
                        seen.add(w)
                        todo.append(w)
            return seen
        ahead, behind = reached(source, "u", "v"), reached(target, "v", "u")
        self.edges = [e for e in self.edges if e.u in ahead and e.v in behind]
        for k, e in enumerate(self.edges):
            e.k = k

    # ---- the program ------------------------------------------------------------------------------------------------
    def _program(self, source, target):
        """Columns of an edge: flow y, scaled point at the tail, scaled point at the head, one for every |form|."""
        first, n = [], 0
        for e in self.edges:
            first.append(n)
            n += 1 + self.sets[e.u].n + self.sets[e.v].n + len(e.absolute)
        P = SimpleNamespace(first=np.array(first, int), n=n, cost=np.zeros(n), low=np.full(n, -INF), high=np.full(n, INF))
        rows, cols, vals, least, most = [], [], [], [], []

        def add(c, v, low, high):
            rows.extend([len(least)] * len(c))
            cols.extend(c)
            vals.extend(v)
            least.append(low)
            most.append(high)
        into, out = [[] for _ in self.sets], [[] for _ in self.sets]
        for e, y in zip(self.edges, first):
            P.low[y], P.high[y] = 0, 1
            tail = y + 1
            head = tail + self.sets[e.u].n
            extra = head + self.sets[e.v].n

            def scaled(f):
                i, j = np.flatnonzero(f.u), np.flatnonzero(f.v)
                return [*(tail + i), *(head + j), y], [*f.u[i], *f.v[j], f.c]
            for x, s in ((tail, self.sets[e.u]), (head, self.sets[e.v])):              # both points in their sets, times y
                for k in range(s.n):
                    if s.low[k] == s.high[k]:
                        add([x + k, y], [1, -s.low[k]], 0, 0)
                        continue
                    if s.low[k] > -INF:
                        add([x + k, y], [1, -s.low[k]], 0, INF)
                    if s.high[k] < INF:
                        add([x + k, y], [1, -s.high[k]], -INF, 0)
                for a, b in s.rows:
                    i = np.flatnonzero(a)
                    add([*(x + i), y], [*a[i], -b], -INF, 0)
            for f in e.zero:
                add(*scaled(f), 0, 0)
            for f in e.below:
                add(*scaled(f), -INF, 0)
            for k, f in enumerate(e.absolute):
                P.cost[extra + k], P.low[extra + k] = 1, 0
                for g in (f, -f):
                    c, v = scaled(g)
                    add(c + [extra + k], v + [-1], -INF, 0)
            if e.linear is not None:
                np.add.at(P.cost, *scaled(e.linear))
            out[e.u].append((y, tail))
            into[e.v].append((y, head))
        for v, s in enumerate(self.sets):
            if v == source:
                add([y for y, _ in out[v]], [1] * len(out[v]), 1, 1)
            elif v == target:
                add([y for y, _ in into[v]], [1] * len(into[v]), 1, 1)
            elif into[v]:
                sign = [1] * len(into[v]) + [-1] * len(out[v])
                add([y for y, _ in into[v] + out[v]], sign, 0, 0)
                add([y for y, _ in into[v]], [1] * len(into[v]), -INF, 1)
                for k in range(s.n):
                    add([x + k for _, x in into[v] + out[v]], sign, 0, 0)
        P.matrix = csr_matrix((np.array(vals, float), (rows, cols)), (len(least), n))
        P.least, P.most = np.array(least, float), np.array(most, float)
        return P

    def solve(self, source, target, whole=True, seconds=60.0, gap=1e-4):
        """whole=True: r.value is the cost of the best path found (infinite if none), r.bound a lower limit; both agree to `gap` unless the
        time ran out.  whole=False: r.value = r.bound is the relaxation, r.flow its flow on every edge."""
        begin = time.perf_counter()
        r = SimpleNamespace(value=INF, bound=INF, path=None, points=None, flow=None, columns=0, finished=True)
        if self.edges:
            P = self._program(source, target)
            r.columns = P.n
            z = _branch_and_bound(P, r, seconds, gap) if whole else _relaxation(P, r)
            if z is not None:
                r.flow = z[P.first]
                if whole:                                          # solved once more on the path alone, which removes rounding errors
                    after = {e.u: e for e in self.edges if r.flow[e.k] > 0.5}
                    path = [after[source]]
                    while path[-1].v != target:
                        path.append(after[path[-1].v])
                    value, points = self.along(path)
                    if points is not None:
                        r.value, r.path, r.points = value, path, points
        r.seconds = time.perf_counter() - begin
        return r

    def along(self, path):
        """The linear program that is left when the path is fixed: (cost, points), or (infinity, None)."""
        g = Graph()
        g.sets = [self.sets[path[0].u]] + [self.sets[e.v] for e in path]
        for k, e in enumerate(path):
            g.edge(k, k + 1, e.zero, e.below, e.absolute, e.linear)
        P, r = g._program(0, len(path)), SimpleNamespace(value=INF, bound=INF)
        z = _relaxation(P, r)
        if z is None:
            return INF, None
        points = [z[y + 1:y + 1 + g.sets[k].n] for k, y in enumerate(P.first)]
        y = P.first[-1] + 1 + g.sets[-2].n
        return r.value, points + [z[y:y + g.sets[-1].n]]

    def rounded(self, source, target, flow, tries=20, seed=0):
        """Walks at random from the source, each edge with the chance that its flow gives it, and solves every new path.
        Returns the best (cost, path, points)."""
        rng, seen, best, out = np.random.default_rng(seed), set(), (INF, None, None), {}
        for e in self.edges:
            if flow[e.k] > 1e-5:
                out.setdefault(e.u, []).append(e)
        for k in range(tries):
            v, path = source, []
            while v != target and v in out:
                p = np.array([flow[e.k] for e in out[v]])
                path.append(out[v][int(p.argmax()) if k == 0 else rng.choice(len(p), p=p / p.sum())])
                v = path[-1].v
            key = tuple(e.k for e in path)
            if v == target and key not in seen:
                seen.add(key)
                value, points = self.along(path)
                if value < best[0]:
                    best = value, path, points
        return best


def _branch_and_bound(P, r, seconds, gap):
    whole = np.zeros(P.n)
    whole[P.first] = 1
    s = milp(P.cost, integrality=whole, bounds=Bounds(P.low, P.high), constraints=LinearConstraint(P.matrix, P.least, P.most),
             options=dict(time_limit=seconds, mip_rel_gap=gap))
    r.finished = s.status in (0, 2)                                # solved, or shown to have no solution
    if s.status != 2:
        r.bound = -INF if s.mip_dual_bound is None else s.mip_dual_bound
    return s.x


def _relaxation(P, r):
    same = P.least == P.most
    up, down = ~same & (P.most < INF), ~same & (P.least > -INF)
    s = linprog(P.cost, vstack([P.matrix[up], -P.matrix[down]]), np.r_[P.most[up], -P.least[down]], P.matrix[same], P.most[same],
                np.c_[P.low, P.high], method="highs")
    if s.status == 0:
        r.value = r.bound = s.fun
    elif s.status != 2:
        raise RuntimeError(s.message)
    return s.x if s.status == 0 else None
