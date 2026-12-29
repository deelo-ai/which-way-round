"""Teams to test on.  Every generator returns a dict: paths [n, 9], radius, preferred, phase, lo, hi, pairs (None: found from the geometry).

Units: loop radius 1, minutes, laps/min; Hz = value / 60.
"""

import numpy as np

from .simulator import Team, circle, lissajous, position

GRID = 0.006  # the IROS paper's frequency grid: 1e-4 Hz in laps/min


def team(instance):
    return Team(*(instance[k] for k in ("paths", "radius", "preferred", "phase", "lo", "hi", "pairs")))


def _speeds(rng, n, lo, hi, grid):
    """grid=None: continuous, so that two robots are never equally fast."""
    return grid * rng.integers(lo, hi + 1, n) if grid else GRID * rng.uniform(lo, hi, n)


def _finish(rng, paths, radius, lo, hi, headroom, own_limits=False, pairs=None, grid=GRID):
    n = len(paths)
    preferred = _speeds(rng, n, lo, hi, grid)
    low, top = np.full(n, lo * GRID), np.full(n, hi * GRID * headroom)
    if own_limits:
        top = np.maximum(preferred, GRID * np.round(preferred / GRID * rng.uniform(1.0, 1.8, n)))
        low = np.minimum(preferred, GRID * np.round(preferred / GRID * 0.5) + GRID)
    return dict(paths=paths, radius=radius, preferred=preferred, phase=rng.random(n), lo=low, hi=top, pairs=pairs)


def paper11(seed, n=11, radius=0.25, lo=4, hi=15, headroom=1.0, phase=None):
    """The family calibrated against the IROS paper's Fig. 7 and 8 (docs/SIMULATOR.md): a chain of touching unit circles, all counter-clockwise,
    preferred frequencies uniform on {4, ..., 15} * 1e-4 Hz, common limits [4, 15] * 1e-4 Hz, random phases."""
    r = np.random.default_rng(10**6 + seed)
    preferred, random_phase = _speeds(r, n, lo, hi, GRID), r.random(n)
    return dict(
        paths=[circle(2.0 * i, 0) for i in range(n)],
        radius=radius,
        preferred=preferred,
        phase=random_phase if phase is None else phase,
        lo=np.full(n, lo * GRID),
        hi=np.full(n, hi * GRID * headroom),
        pairs=[(i, i + 1) for i in range(n - 1)],
    )


def _shape(rng, x, y, r, kind):
    """A closed loop about r wide."""
    if kind == "circle":
        return circle(x, y, r, 1)
    if kind == "mixed":
        return circle(x, y, r, rng.choice([-1, 1]))
    k = rng.integers(3) if kind == "lissajous" else 0
    height = r * rng.uniform(0.7, 1.0)
    if k == 0:  # ellipse
        return lissajous(x, y, r, height)
    if k == 1:  # figure eight, upright or lying
        return lissajous(x, y, r, height, 2, 1, 0.0, 0.0, np.pi / 2 * rng.integers(2))
    return lissajous(x, y, r, height, da=rng.uniform(1.1, 2.0))  # sheared ellipse


def chain(n, seed=0, radius=0.25, shape="circle", lo=4, hi=15, headroom=1.0, own_limits=False, grid=GRID):
    r = np.random.default_rng(seed)
    paths = [_shape(r, 2.0 * i, 0, 1.0, shape) for i in range(n)]
    return _finish(r, paths, radius, lo, hi, headroom, own_limits, grid=grid)


def grid(nx, ny, seed=0, radius=0.25, shape="circle", lo=4, hi=15, headroom=1.0, own_limits=False):
    r = np.random.default_rng(seed)
    paths = [_shape(r, 2.0 * i, 2.0 * j, 1.0, shape) for j in range(ny) for i in range(nx)]
    return _finish(r, paths, radius, lo, hi, headroom, own_limits)


def tree(n, seed=0, radius=0.25, lo=4, hi=15, headroom=1.0, own_limits=False, max_degree=4, rmin=0.5, rmax=1.0, sense="mixed"):
    """Random tree of touching circles of different sizes; contacts anywhere on the loops; only tree neighbours come within range."""
    r = np.random.default_rng(seed)
    centers, radii, degree, edges = [np.zeros(2)], [1.0], [0], []
    while len(centers) < n:
        k = len(centers)
        p = int(r.integers(k)) if r.random() < 0.5 else k - 1 - int(r.integers(min(k, 5)))
        if degree[p] >= max_degree:
            continue
        q, angle = r.uniform(rmin, rmax), r.uniform(0, 2 * np.pi)
        c = centers[p] + (radii[p] + q) * np.array([np.cos(angle), np.sin(angle)])
        gap = np.hypot(*(np.array(centers) - c).T) - np.array(radii) - q
        gap[p] = np.inf
        if gap.min() > radius + 0.02:
            edges.append((p, k))
            centers.append(c)
            radii.append(q)
            degree[p] += 1
            degree.append(1)
    paths = [circle(*c, q, 1 if sense == "same" else int(r.choice([-1, 1]))) for c, q in zip(centers, radii)]
    return _finish(r, paths, radius, lo, hi, headroom, own_limits, edges)


def random_graph(n, seed=0, radius=0.25, density=0.30, shape="lissajous", lo=4, hi=15, headroom=1.0, own_limits=False):
    """Loops scattered at random; they may cross, so contact regions are non-convex and come in several pieces.  n connected robots are cut out."""
    r = np.random.default_rng(seed)
    box = np.sqrt(n / density)
    centers = r.uniform(0, box, (4 * n, 2))
    paths = [_shape(r, *c, r.uniform(0.6, 1.0), shape) for c in centers]
    near = Team(paths, radius, np.ones(len(paths)), np.zeros(len(paths))).pairs  # perhaps a few too many
    P = [position(p, np.arange(160) / 160) for p in paths]
    clearance = lambda a, b: np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]).min()
    sure = [(i, j) for i, j in near if clearance(P[i], P[j]) <= 0.97 * radius]
    neighbours = [[] for _ in paths]
    for i, j in sure:
        neighbours[i].append(j)
        neighbours[j].append(i)
    kept = [int(np.argsort(np.hypot(*(centers - box / 2).T))[0])]  # breadth-first from the middle
    for u in kept:
        for v in neighbours[u]:
            if v not in kept and len(kept) < n:
                kept.append(v)
    if len(kept) < n:
        return random_graph(n, seed + 7919, radius, density * 1.3, shape, lo, hi, headroom, own_limits)
    number = {v: k for k, v in enumerate(kept)}
    pairs = sorted(tuple(sorted((number[i], number[j]))) for i, j in near if i in number and j in number)
    return _finish(r, [paths[v] for v in kept], radius, lo, hi, headroom, own_limits, pairs)
