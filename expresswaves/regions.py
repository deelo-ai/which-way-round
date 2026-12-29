"""Rendezvous regions Gamma_ij = {(theta_i, theta_j) : |tau_i(theta_i) - tau_j(theta_j)| <= C}, from the paths alone.

Method.  Both paths are cut at sample phases and replaced by chords.  Inside one grid cell the distance of two
chords is a convex function of the two phases, therefore
  * a convex polygon lies inside the region if the distance is small enough at its corners, where its sides cross
    grid lines, and at the grid nodes it contains.  This is checked exactly, for the radius C minus the chord error.
  * a cell can be excluded if its nearest corner is farther than C plus chord error plus half a chord of each path.
So `patches` (used for planning) are inside the true region and `outer` hulls (used for floors) contain it.
Nothing is assumed about convexity or the number of components.
"""
from dataclasses import dataclass, field
import numpy as np
from scipy import ndimage
from scipy.optimize import linprog


@dataclass
class Region:
    """patches: convex polygons (k, 2) of phases (i, j) inside the region; outer: one convex hull per component, containing it."""
    patches: list
    outer: list
    component: list = field(default_factory=list)     # component number of every patch
    coverage: float = 1.0                             # share of the sampled region covered by the patches
    margin: float = 0.0                               # chord error taken off the radius (distance)
    convex: bool = True                               # every component is covered by a single patch
    certified: bool = True                            # False if a chord error had to be estimated


def hull(P):
    """Convex hull, counter-clockwise."""
    P = np.unique(np.round(np.asarray(P, float), 13), axis=0)
    if len(P) < 3:
        return P

    def half(Q):
        r = []
        for p in Q:
            while len(r) > 1 and (r[-1][0] - r[-2][0]) * (p[1] - r[-2][1]) - (r[-1][1] - r[-2][1]) * (p[0] - r[-2][0]) <= 1e-15:
                r.pop()
            r.append(p)
        return r
    a, b = half(P), half(P[::-1])
    return np.array(a[:-1] + b[:-1])


def area(V):
    return 0.5 * abs(np.dot(V[:, 0], np.roll(V[:, 1], -1)) - np.dot(V[:, 1], np.roll(V[:, 0], -1))) if len(V) > 2 else 0.0


def scaled(V, share):
    """The convex polygon V shrunk towards its centre."""
    V = np.asarray(V, float)
    centre = V.mean(0)
    return centre + share * (V - centre)


def _sides(V):
    """Outward normals of the sides of a convex counter-clockwise polygon, scaled so that |a| + |b| = 1, and their right sides:
    V = {(x, y): a x + b y <= c for every side}."""
    step = np.roll(V, -1, axis=0) - V
    size = np.abs(step).sum(1)
    ok = size > 1e-12
    A = np.c_[step[ok, 1], -step[ok, 0]] / size[ok, None]
    return A, (A * V[ok]).sum(1)


def trimmed(V, late):
    """The part of the convex polygon V in which both phases may be wrong by up to `late` laps without leaving V, or None if there is
    none.  The errors fill a square around the planned pair, which stays inside V if it does not cross any side a x + b y <= c:
    every side moves inwards by late (|a| + |b|)."""
    if late <= 0:
        return V
    if len(V) < 3:
        return None
    out = V
    for a, c in zip(*_sides(V)):
        out = _clip(out, a, c - late)
        if out is None:
            return None
    out = hull(out)
    return out if len(out) > 2 and area(out) > 1e-10 else None


def largest_error(V):
    """The largest `late` for which trimmed(V, late) is not empty: the half width of the largest square inside V; 0 for a point."""
    if len(V) < 3:
        return 0.0
    A, c = _sides(V)
    best = linprog([0, 0, -1], A_ub=np.c_[A, np.ones(len(c))], b_ub=c, bounds=[(None, None), (None, None), (0, None)])
    return float(best.x[2]) if best.status == 0 else 0.0


def _inside(V, Q, tol=1e-12):
    """Which points Q lie in the convex counter-clockwise polygon V."""
    ok = np.ones(len(Q), bool)
    for a, b in zip(V, np.roll(V, -1, axis=0)):
        ok &= (b[0] - a[0]) * (Q[:, 1] - a[1]) - (b[1] - a[1]) * (Q[:, 0] - a[0]) >= -tol
    return ok


def _simplify(V, tol):
    """Drop corners of a convex polygon; the result stays inside it."""
    A = np.asarray(V, float)
    while len(A) > 4:
        a, b = np.roll(A, 1, axis=0), np.roll(A, -1, axis=0)
        lose = 0.5 * np.abs((a[:, 0] - A[:, 0]) * (b[:, 1] - A[:, 1]) - (a[:, 1] - A[:, 1]) * (b[:, 0] - A[:, 0]))
        small = lose <= tol
        if len(A) > 60:                                        # many at once, but never two neighbours
            small &= (lose < np.roll(lose, 1)) & (lose <= np.roll(lose, -1))
            small[-1] &= not small[0]
        else:
            small &= np.arange(len(A)) == lose.argmin()
        if not small.any():
            break
        A = A[~small]
    return A


class _Window:
    """One rectangular piece of the phase plane, sampled on a grid (unwrapped phases)."""

    def __init__(self, pi, pj, s, t, C):
        self.pi, self.pj, self.s, self.t = pi, pj, s, t
        self.X, self.Y = pi.at(s), pj.at(t)
        self.delta = pi.chord_error(s) + pj.chord_error(t)
        self.C_in, self.C_out = C - self.delta, C + self.delta
        self.D = np.sqrt(np.maximum(((self.X[:, None] - self.Y[None]) ** 2).sum(-1), 0))
        li = np.linalg.norm(np.diff(self.X, axis=0), axis=1)
        lj = np.linalg.norm(np.diff(self.Y, axis=0), axis=1)
        low = np.minimum(np.minimum(self.D[:-1, :-1], self.D[1:, :-1]), np.minimum(self.D[:-1, 1:], self.D[1:, 1:]))
        self.possible = low - 0.5 * (li[:, None] + lj[None]) <= self.C_out

    def dist(self, Q):
        """Chord distance at arbitrary phases inside the window."""
        a = np.stack([np.interp(Q[:, 0], self.s, self.X[:, k]) for k in range(self.X.shape[1])], -1)
        b = np.stack([np.interp(Q[:, 1], self.t, self.Y[:, k]) for k in range(self.Y.shape[1])], -1)
        return np.linalg.norm(a - b, axis=1)

    def contains(self, V, tol=1e-10):
        """Exact test (up to rounding) that the convex polygon V lies in the chord region of radius C_in."""
        s, t = self.s, self.t
        if V[:, 0].min() < s[0] - 1e-12 or V[:, 0].max() > s[-1] + 1e-12 or V[:, 1].min() < t[0] - 1e-12 or V[:, 1].max() > t[-1] + 1e-12:
            return False
        pts = [V]
        for a, b in zip(V, np.roll(V, -1, axis=0)):
            for axis, g in ((0, s), (1, t)):
                lo, hi = sorted((a[axis], b[axis]))
                if hi - lo > 1e-14:
                    g = g[np.searchsorted(g, lo):np.searchsorted(g, hi, side="right")]
                    u = (g - a[axis]) / (b[axis] - a[axis])
                    pts.append(a + u[:, None] * (b - a))
        if (self.dist(np.vstack(pts)) > self.C_in + tol).any():
            return False
        i0, i1 = np.searchsorted(s, V[:, 0].min()), np.searchsorted(s, V[:, 0].max(), side="right")
        j0, j1 = np.searchsorted(t, V[:, 1].min()), np.searchsorted(t, V[:, 1].max(), side="right")
        I, J = np.nonzero(self.D[i0:i1, j0:j1] > self.C_in + tol)
        return not _inside(V, np.c_[s[i0 + I], t[j0 + J]], -1e-12).any() if len(I) else True


def _label(M, periodic=False):
    """Connected components (sides only) of a boolean array: labels from 0, -1 outside, and their number."""
    lab, k = ndimage.label(M)
    if periodic and k:
        root = np.arange(k + 1)

        def find(x):
            while root[x] != x:
                x = root[x]
            return x
        for a, b in list(zip(lab[0], lab[-1])) + list(zip(lab[:, 0], lab[:, -1])):
            if a and b:
                root[find(a)] = find(b)
        lab = np.array([find(x) for x in range(k + 1)])[lab]
    names = np.unique(lab[lab > 0])
    out = np.full(M.shape, -1)
    out[lab > 0] = np.searchsorted(names, lab[lab > 0])
    return out, len(names)


def _roots(pa, qa, qb, C):
    """Fractions u in [0,1] at which the chord qa->qb crosses the circle of radius C around pa (vectorised, one crossing)."""
    d, e = qb - qa, qa - pa
    A, B, G = (d * d).sum(-1), (d * e).sum(-1), (e * e).sum(-1) - C * C
    r = np.sqrt(np.maximum(B * B - A * G, 0))
    A = np.maximum(A, 1e-300)
    u1, u2 = (-B - r) / A, (-B + r) / A
    return np.clip(np.where((u1 >= -1e-9) & (u1 <= 1 + 1e-9), u1, u2), 0, 1)


def _boundary(w, M):
    """Points where grid lines leave the component M (boolean on nodes)."""
    P = []
    for axis in (0, 1):
        A, B = (M[:-1], M[1:]) if axis == 0 else (M[:, :-1], M[:, 1:])
        DA, DB = (w.D[:-1], w.D[1:]) if axis == 0 else (w.D[:, :-1], w.D[:, 1:])
        for inside, other, flip in ((A, DB, False), (B, DA, True)):
            I, J = np.nonzero(inside & (other > w.C_in))
            if len(I) == 0:
                continue
            if axis == 0:
                a, b = (I + 1, I) if flip else (I, I + 1)
                u = _roots(w.Y[J], w.X[a], w.X[b], w.C_in)
                P.append(np.c_[w.s[a] + u * (w.s[b] - w.s[a]), w.t[J]])
            else:
                a, b = (J + 1, J) if flip else (J, J + 1)
                u = _roots(w.X[I], w.Y[a], w.Y[b], w.C_in)
                P.append(np.c_[w.s[I], w.t[a] + u * (w.t[b] - w.t[a])])
    return np.vstack(P) if P else np.zeros((0, 2))


def _clip(V, m, c):
    """Part of the convex polygon V with m.x <= c."""
    out = []
    g = V @ m - c
    for k in range(len(V)):
        a, b = V[k], V[(k + 1) % len(V)]
        if g[k] <= 0:
            out.append(a)
        if g[k] * g[(k + 1) % len(V)] < 0:
            out.append(a + (b - a) * g[k] / (g[k] - g[(k + 1) % len(V)]))
    return np.array(out) if len(out) > 2 else None


def _inflate(seed, obstacles, box):
    """Large convex polygon around `seed` with no obstacle point in its interior (half-plane inflation, three rounds)."""
    E = np.eye(2)
    V = box
    for _ in range(3):
        V, left = box, obstacles
        while len(left):
            r = (left - seed) @ E
            k = int((r ** 2).sum(1).argmin())
            m = E @ r[k]
            if np.linalg.norm(m) < 1e-14:
                return None
            m = m / np.linalg.norm(m)
            c = m @ left[k]
            V = _clip(V, m, c)
            if V is None:
                return None
            left = left[left @ m < c - 1e-12]
        ctr = V.mean(0)
        cov = np.cov((V - ctr).T) + 1e-16 * np.eye(2)
        val, vec = np.linalg.eigh(cov)
        E = vec @ np.diag(1 / np.sqrt(np.maximum(val, 1e-14))) @ vec.T
    return V


def _patches(w, M, cover=0.97, most=16):
    """Convex polygons inside component M; the first try is its hull, which is exact for a convex region."""
    B = _boundary(w, M)
    I, J = np.nonzero(M)
    nodes = np.c_[w.s[I], w.t[J]]
    rim = (I == 0) | (I == M.shape[0] - 1) | (J == 0) | (J == M.shape[1] - 1)
    H = hull(np.vstack([B, nodes[rim]] if len(B) else [nodes]))
    if len(H) < 3:
        near = ((nodes - H.mean(0)) ** 2).sum(1).argmin()      # hardly larger than a grid cell: one safe point, coverage unknown
        return [nodes[near][None]], 0.0, True
    full = area(H)
    for shrink in (1.0, 0.9999, 0.999, 0.995, 0.99):
        V = H.mean(0) + shrink * (_simplify(H, 1e-4 * full) - H.mean(0))
        if w.contains(V):
            return [V], 1.0, True
    box = np.array([[w.s[0], w.t[0]], [w.s[-1], w.t[0]], [w.s[-1], w.t[-1]], [w.s[0], w.t[-1]]])
    left = np.ones(len(nodes), bool)
    scale = np.array([max(np.ptp(nodes[:, 0]), 1e-9), max(np.ptp(nodes[:, 1]), 1e-9)])
    out = []
    wall = B[:: max(1, len(B) // 1500)]
    tries = 0
    while left.mean() > 1 - cover and len(out) < most and tries < 3 * most:
        tries += 1
        cand = nodes[left]
        cand = cand[:: max(1, len(cand) // 300)]
        clear = np.min((((cand[:, None] - wall[None]) / scale) ** 2).sum(-1), axis=1)
        seed = cand[int(clear.argmax())]
        V = _inflate(seed, wall, box)
        if V is not None:
            V = _simplify(hull(V), 1e-4 * full)
            for shrink in (1.0, 0.99, 0.97, 0.94, 0.9, 0.8, 0.65, 0.5):
                U = seed + shrink * (V - seed)
                if len(U) > 2 and w.contains(U):
                    out.append(U)
                    left &= ~_inside(U, nodes, 1e-9 + 0.5 * max(np.diff(w.s).max(), np.diff(w.t).max()) * 0.02)
                    break
        near = (((nodes - seed) / scale) ** 2).sum(1) < 1e-3      # never try the same corner twice
        left &= ~near
    covered = np.zeros(len(nodes), bool)
    for U in out:
        covered |= _inside(U, nodes, 1e-9)
    order = np.argsort([-area(U) for U in out])
    return [out[k] for k in order], float(covered.mean()) if len(nodes) else 0.0, False


def _grid(path, lo, hi, n):
    """n+1 phases from lo to hi plus the corners of the path."""
    g = np.linspace(lo, hi, n + 1)
    k = np.concatenate([path.knots + q for q in range(int(np.floor(lo)) - 1, int(np.ceil(hi)) + 1)]) if len(path.knots) else np.zeros(0)
    k = k[(k > lo) & (k < hi)]
    g = np.unique(np.concatenate([g, k]))
    return g[np.r_[True, np.diff(g) > 1e-10]]


def _span(hit):
    """Shortest cyclic run of indices covering all True entries: (first index, count)."""
    n = len(hit)
    k = np.flatnonzero(hit)
    gaps = np.diff(np.r_[k, k[0] + n])
    a = int(gaps.argmax())
    return int(k[(a + 1) % len(k)]), int(n - gaps[a] + 1)


def extract(pi, pj, radius, coarse=160, fine=192, cover=0.97, most=16):
    """Rendezvous region of two paths for the given radio range, or None if they are never in range."""
    if np.linalg.norm(pi.centre - pj.centre) > pi.radius + pj.radius + radius:
        return None
    w = _Window(pi, pj, _grid(pi, 0, 1, coarse), _grid(pj, 0, 1, coarse), radius)
    if not w.possible.any():
        return None
    lab, k = _label(w.possible, periodic=True)
    patches, outer, comp, cov, wt, margin, convex = [], [], [], [], [], 0.0, True
    for q in range(k):
        M = lab == q
        spans = []
        for axis, g in ((0, w.s), (1, w.t)):
            a, c = _span(M.any(1 - axis))
            n = len(g) - 1
            lo = g[a]
            hi = g[(a + c) % n] + (a + c) // n if c < n else lo + 1.0
            spans.append((lo, hi))
        f = _Window(pi, pj, _grid(pi, *spans[0], fine), _grid(pj, *spans[1], fine), radius)
        margin = max(margin, f.delta)
        if not f.possible.any():
            continue
        cells, nc = _label(f.possible)
        nodes, nn = _label(f.D <= f.C_in)
        cs = np.searchsorted(w.s, np.mod(0.5 * (f.s[1:] + f.s[:-1]), 1.0), side="right") - 1
        ct = np.searchsorted(w.t, np.mod(0.5 * (f.t[1:] + f.t[:-1]), 1.0), side="right") - 1
        for c in range(nc):                                   # outer hull of everything that cannot be excluded
            I, J = np.nonzero(cells == c)
            if not M[cs[I], ct[J]].any():                     # belongs to a neighbouring component whose window overlaps
                continue
            outer.append(hull(np.vstack([np.c_[f.s[I + a], f.t[J + b]] for a in (0, 1) for b in (0, 1)])))
            home = len(outer) - 1
            inside = np.unique(np.concatenate([nodes[I + a, J + b] for a in (0, 1) for b in (0, 1)]))
            for m in inside[inside >= 0]:
                P, cv, one = _patches(f, nodes == m, cover, most)
                size = int((nodes == m).sum())
                patches += P
                comp += [home] * len(P)
                cov.append(cv)
                wt.append(size)
                convex &= one
    if not outer:
        return None
    return Region(patches, outer, comp, float(np.average(cov, weights=wt)) if cov else 0.0, margin, convex, pi.certified and pj.certified)
