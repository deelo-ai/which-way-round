"""Frozen phases for one common speed: with everybody at the same speed the staleness, in laps, depends on the phases only.

Good phases are one-way streets: along a street every contact is made at the rim of its region, so that news in one direction
hardly waits, and news in the other direction uses the street next door.  They are found by annealing in the C++ core (ew_phases),
in many runs: from phases that use the contacts at their centres (neighbours half a lap apart on a grid), from relay trees, from
random phases, and from the best ones so far.  Where the team is symmetric (a square of equal loops, say), some runs keep to phases
that repeat under the symmetry, up to a shift in time.  That is a restriction of the search only: every result is measured without it.
"""
from concurrent.futures import ThreadPoolExecutor
import math
import os
import threading
import numpy as np
from . import _native, clock
from .regions import area
from .timetable import Meetings

THREADS = int(os.environ.get("EXPRESSWAVES_THREADS", min(4, os.cpu_count() or 1)))      # of every search in this package
INNER = 6                                # extra instants per contact window; only the time mean needs them
SMALL = 6                                # up to this many robots the search needs them too
ALIKE = 2e-3                             # laps: contacts that differ by less are taken for equal in the search for symmetries


# ---- what frozen phases exchange -------------------------------------------------------------------------------------
def _cuts(team, phi):
    """Contact windows of frozen phases at speed 1, period 1: (contact, patch, start in [0, 1), length, phase of its robot i at the
    start, phase of i - phase of j).  phi[i]: phase of robot i at time 0."""
    out = []
    for e in team.live:
        c = team.contacts[e]
        off = phi[c.i] - phi[c.j]
        for p, V in enumerate(c.patches):
            d = V[:, 0] - V[:, 1]
            low, high = float(d.min()), float(d.max())
            for k in range(math.ceil(low - off - 1e-9), math.floor(high - off + 1e-9) + 1):
                q, x = min(max(off + k, low), high), []
                for a in range(len(V)):
                    b = (a + 1) % len(V)
                    g, h = d[a] - q, d[b] - q
                    if g * h <= 0:
                        x += [V[a, 0], V[b, 0]] if abs(g - h) < 1e-14 else [V[a, 0] + (V[b, 0] - V[a, 0]) * g / (g - h)]
                if x:
                    s = float(min(x) - phi[c.i])
                    out.append((e, p, s - math.floor(s), min(float(max(x) - min(x)), 1.0), float(min(x)), q))
    return out


def windows(team, phi, inner=0):
    """The same as meetings: arrays (contact, time, phase of i, phase of j, patch).  At the start and end of every window, and at
    `inner` instants in between, all robots joined by open windows share their news.  Nothing new reaches them from outside at any
    other time, so the staleness of this list is that of the motion itself."""
    W, of, ends = _cuts(team, phi), [[] for _ in range(team.n)], team.ends
    for w, cut in enumerate(W):
        for r in ends[cut[0]]:
            of[r].append(w)
    found = {}

    def meet(w, t):
        e, p, start, length, x, d = W[w]
        x += min((t - start) % 1.0, length) if length > 0 and (t - start) % 1.0 < 1 - 1e-9 else 0.0
        found.setdefault((e, round(t, 11) % 1.0), (t, x, x - d, p))
    for w, (e, _, start, length, _, _) in enumerate(W):
        i, j = ends[e]
        alone = len(of[i]) == len(of[j]) == 1
        for u in np.linspace(0, length, inner + 2) if length > 1e-12 else (0.0,):
            t = (start + u) % 1.0
            meet(w, t)
            if alone:
                continue
            seen, todo = {i, j}, [i, j]                            # everybody joined to this pair by open windows
            for r in todo:
                for v in of[r]:
                    if (t - W[v][2] + 1e-11) % 1.0 <= W[v][3] + 2e-11:
                        a, b = ends[W[v][0]]
                        s = b if a == r else a
                        if s not in seen:
                            seen.add(s), todo.append(s)
                            meet(v, t)
    E = np.array([k[0] for k in found], int)
    T, X, Y, Q = (np.array(v) for v in zip(*found.values())) if found else (np.zeros(0),) * 4
    return E, T, X, Y, np.asarray(Q, int)


def measure(team, phi, mean=False, inner=None):
    """Staleness of frozen phases, in laps: dict(peak=, mean=).  Double precision, independent of the search in the core."""
    if inner is None:
        inner = INNER if mean and team.n <= SMALL and not team.points else 0
    E, T, X, Y, Q = windows(team, phi, inner)
    if len(np.unique(team.ends[E])) < team.n:
        return dict(peak=np.inf, mean=np.inf)
    return Meetings(team, E, T, X, Y, 1.0, Q).staleness(mean=mean)


# ---- the core ----------------------------------------------------------------------------------------------------------
def table(team):
    """The live contacts as arrays for the core: robots, first patch, first corner, corners."""
    if "patch table" not in team.cache:
        C = [team.contacts[e] for e in team.live]
        P = [V for c in C for V in c.patches]
        xy, i32 = np.vstack(P), lambda v: np.array(v, np.int32)
        team.cache["patch table"] = (
            i32([c.i for c in C]),
            i32([c.j for c in C]),
            i32(np.cumsum([0] + [len(c.patches) for c in C])),
            i32(np.cumsum([0] + [len(V) for V in P])),
            np.ascontiguousarray(xy[:, 0]),
            np.ascontiguousarray(xy[:, 1]),
        )
    return team.cache["patch table"]


def sources(team):
    """Robots whose news decides: the leaves of a tree, otherwise all."""
    return np.array([len(x) == 1 for x in team.nb]) if team.is_tree else np.ones(team.n, bool)


def anneal(team, phi, judge, seconds, seed=0, heat=0.05, cool=1e-2, symmetry=None, turns=0.0):
    """One run of the annealer.  Returns (staleness in laps, phases); with a symmetry the first is not exact.
    turns > 0: a share `turns` of the moves turns robots with a free direction round, and a third result tells which of them drive backwards; the phases
    then belong to team.turned(third result)."""
    rep, off = symmetry or (np.arange(team.n), np.zeros(team.n))
    phi, back = np.array(phi, float), np.zeros(team.n, np.int32)
    v = _native.lib().ew_phases(team.n, len(team.live), *table(team), sources(team).astype(np.uint8), int(judge == "mean"),
                            INNER if judge == "mean" and team.n <= SMALL else 0, float(seconds), int(seed), float(heat), float(cool),
                            np.array(rep, np.int32), np.array(off, float), phi, float(turns), team.free.astype(np.uint8), back)
    v = v if v < 1e14 else np.inf
    return (v, phi, back.astype(bool)) if turns else (v, phi)


def laps(team, phi, judge="peak"):
    """Staleness of the phases phi, in laps, to about seven digits; measure() computes it in double precision."""
    return anneal(team, phi, judge, 0.0)[0]


# ---- starts -----------------------------------------------------------------------------------------------------------
def _centres(team):
    """For every live contact: robots i and j, and the middle of its largest patch across the diagonal (phase i - phase j)."""
    out = []
    for e in team.live:
        c = team.contacts[e]
        V = max(c.patches, key=area)
        d = V[:, 0] - V[:, 1]
        out.append((c.i, c.j, 0.5 * (d.min() + d.max())))
    return out


def centred(team):
    """Phases that use all contacts as near to their centres as possible; on a grid of equal circles, neighbours half a lap apart."""
    C = _centres(team)
    i, j = (np.array([c[k] for c in C]) for k in (0, 1))
    d = np.array([c[2] for c in C])
    nb = [[] for _ in range(team.n)]
    for a, b, x in C:
        nb[a].append((b, -x)), nb[b].append((a, x))
    phi, seen, todo = np.zeros(team.n), {0}, [0]
    for r in todo:
        for v, x in nb[r]:
            if v not in seen:
                seen.add(v), todo.append(v)
                phi[v] = phi[r] + x
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import lsqr
    m = len(C)
    A = coo_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[np.arange(m), np.arange(m)], np.r_[i, j])), (m, team.n)).tocsr()
    for _ in range(5):                                            # least squares, whole laps chosen anew every time
        miss = d - (phi[i] - phi[j])
        miss -= np.rint(miss)
        if np.abs(miss).max() < 1e-9:
            break
        phi = phi + lsqr(A, miss, atol=1e-10, btol=1e-10)[0]
    return phi


def random_phases(team, rng, spread=1.0):
    """Phases that use every contact of a random spanning tree, each at a random offset inside its patch."""
    phi, seen = np.zeros(team.n), np.zeros(team.n, bool)
    r = int(rng.integers(team.n))
    seen[r] = True
    rim = [(r, v, e) for v, e in team.nb[r]]
    while rim:
        k = int(rng.integers(len(rim)))
        rim[k], rim[-1] = rim[-1], rim[k]
        u, v, e = rim.pop()
        if seen[v]:
            continue
        seen[v] = True
        c = team.contacts[e]
        V = c.patches[int(rng.integers(len(c.patches)))]
        d = V[:, 0] - V[:, 1]
        x = 0.5 * (d.min() + d.max()) + 0.499 * spread * np.ptp(d) * rng.uniform(-1, 1)
        phi[v] = phi[u] - x if c.i == u else phi[u] + x
        rim += [(v, w, k) for w, k in team.nb[v] if not seen[w]]
    return phi


# ---- symmetries ------------------------------------------------------------------------------------------------------
def symmetries(team, most=6, tries=60):
    """Relabellings of the robots that map every contact to one of the same shape, up to a shift of each robot's phase.
    Returns [(order, image of every robot, phase shift of every robot)], highest order first; the identity is left out."""
    near = lambda x: abs(x - round(x)) < ALIKE
    view = [[] for _ in range(team.n)]                            # (own phase, other's phase, shape, other)
    for e in team.live:
        c = team.contacts[e]
        V = np.vstack(c.patches)
        m = 0.5 * (V.min(0) + V.max(0))
        d = V[:, 0] - V[:, 1] - (m[0] - m[1])
        w = np.ptp(V, axis=0)
        view[c.i].append((m[0], m[1], (w[0], w[1], d.min(), d.max()), c.j))
        view[c.j].append((m[1], m[0], (w[1], w[0], -d.max(), -d.min()), c.i))
    kinds = np.array([len(v) for v in view])
    size = np.bincount(kinds)
    root = int(np.flatnonzero(kinds == min(set(kinds), key=lambda q: (size[q], q)))[0])

    def extend(b, c0):
        """The relabelling that sends the root to b with phase shift c0, or None."""
        image, shift, todo = {root: b}, {root: c0}, [root]
        for r in todo:
            left = list(view[image[r]])
            if len(view[r]) != len(left):
                return None
            for x, y, shape, v in view[r]:
                hit = [k for k, o in enumerate(left) if near(x + shift[r] - o[0]) and all(abs(a - z) < ALIKE for a, z in zip(shape, o[2]))]
                if v in image:
                    hit = [k for k in hit if left[k][3] == image[v]]
                if len(hit) != 1:
                    return None                                   # nothing fits, or it is not clear what does
                x1, y1, _, u = left.pop(hit[0])
                if v in image:
                    if not near(y + shift[v] - y1):
                        return None
                else:
                    image[v], shift[v] = u, y1 - y
                    todo.append(v)
        if len(set(image.values())) < team.n:
            return None
        return np.array([image[r] for r in range(team.n)]), np.array([shift[r] for r in range(team.n)])
    out = []
    for b in np.flatnonzero(kinds == kinds[root])[:tries]:
        for x in view[b]:
            got = extend(int(b), x[0] - view[root][0][0])
            if got is None or (got[0] == np.arange(team.n)).all():
                continue
            order, q = 1, got[0]
            while (q != np.arange(team.n)).any() and order <= 8:
                q, order = got[0][q], order + 1
            if order <= 8 and not any(
                set(zip(got[0], range(team.n))) == set(zip(range(team.n), o[1])) for o in out
            ):  # not the inverse of a known one
                out.append((order, *got))
    return sorted(out, key=lambda s: -s[0])[:most]


def folded(symmetry, turn):
    """(representative, offset) for phases that repeat under a symmetry, every image `turn` / order laps ahead in time."""
    order, image, shift = symmetry
    n = len(image)
    rep, off = np.full(n, -1), np.zeros(n)
    for r in range(n):
        q, x = r, 0.0
        while rep[q] < 0:
            rep[q], off[q] = r, x
            q, x = image[q], x + shift[q] + turn / order
    return rep, off


# ---- the search ------------------------------------------------------------------------------------------------------
def search(team, starts, judge="peak", seconds=1.0, seed=0, threads=THREADS):
    """Best phases found within `seconds` (see clock.py), by several runs on each thread.  starts: [(staleness in laps, phases)], all kept
    in the race, so the result is never worse than the best of them.  Returns (staleness in laps, phases)."""
    t0, rng, lock = clock.now(), np.random.default_rng(seed), threading.Lock()
    pool = sorted([(v, k, phi, None) for k, (v, phi) in enumerate(starts) if np.isfinite(v)], key=lambda p: p[:2])
    if not pool:
        return np.inf, None
    if seconds <= 0:
        return pool[0][0], pool[0][2]
    base, folds = centred(team), []
    if not team.is_tree and team.n > SMALL:
        for s in symmetries(team):
            folds += [folded(s, k) for k in range(s[0])]
        folds.sort(key=lambda f: len(set(f[0])))
    size = team.n * (0.4 if folds else 1.0) * (sources(team).mean() if team.is_tree else 1.0) * (1.5 if judge == "mean" else 1.0)
    natural = 0.08 * max(size / 16, 0.7) ** 1.5                      # seconds after which a run has settled
    length = float(np.clip(natural, seconds * threads / 60, seconds * threads / 10))
    strict = [f for f in folds if len(set(f[0])) == len(set(folds[0][0]))]
    first = [(base, strict[k], 0.05) for k in rng.permutation(len(strict))]
    if not folds or seconds * threads > 40 * length:               # otherwise the time is better spent on symmetric phases
        first += [(p[2], None, 0.1) for p in pool[:3]] + [(base, None, 0.05)]

    def job(done):
        """(phases, symmetry, heat) of the next run."""
        with lock:
            r = np.random.default_rng(int(rng.integers(1 << 62)))
            ranked = list(pool)
            if done < 0.8 and first and r.random() < 0.9:
                return (*first.pop(0), r)
        if done > 0.88:
            return ranked[0][2], None, 0.004, r
        if done > 0.78 or r.random() < (0.3 * done if folds else 0.3 + 0.6 * done):      # symmetric teams gain more from new starts
            p = ranked[min(int(r.exponential(1.5)), len(ranked) - 1)]
            return p[2], p[3], float(r.choice([0.01, 0.02, 0.04])), r
        if folds and r.random() < 0.85:
            some = strict if r.random() < 0.85 else folds
            return base, some[int(r.integers(len(some)))], float(r.choice([0.03, 0.06, 0.12])), r
        return random_phases(team, r), None, float(r.choice([0.05, 0.1, 0.2])), r

    def work(_):
        while True:
            left = seconds - (clock.now() - t0)
            if left < 0.02 * seconds:
                return
            done = 1 - left / seconds
            phi, fold, heat, r = job(done)
            run = min(length * (1 if fold is not None or done < 0.5 else 2), 0.95 * left)
            v, phi = anneal(team, phi, judge, run, int(r.integers(1 << 31)), heat, symmetry=fold)
            if fold is not None:
                v = laps(team, phi, judge)
            with lock:
                if np.isfinite(v) and not any(abs(v - p[0]) < 1e-7 for p in pool):
                    pool.append((v, clock.now(), phi, fold))
                    pool.sort(key=lambda p: p[:2])
                    del pool[12:]
    with ThreadPoolExecutor(threads) as workers, clock.side_by_side(threads):
        list(workers.map(work, range(threads)))
    return pool[0][0], pool[0][2]
