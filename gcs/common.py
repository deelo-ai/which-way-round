"""What row.py and loops.py share: contact regions as convex polygons, ranges of the period, and the search for the least deviation per time."""
import numpy as np

INF = float("inf")
RAYS = 720


def circle(x, y):
    """Position on a unit circle; phase 0 points to the right, phases grow counter-clockwise."""
    return lambda s: np.stack([x + np.cos(2 * np.pi * s), y + np.sin(2 * np.pi * s)], -1)


def contact(path_a, path_b, radius, corners=8):
    """The rendezvous region {(p, q): |path_a(p) - path_b(q)| <= radius}, which must be one convex piece (nearly convex is enough).
    Returns its centre and a polygon of phase pairs, relative to the centre, that lies inside the region; None if the two never meet.
    Everything planned with such polygons is in range.  What is lost is the thin rim between polygon and region."""
    s = np.arange(RAYS) / RAYS
    near = np.linalg.norm(path_a(s)[:, None] - path_b(s)[None], axis=2) <= radius
    if not near.any():
        return None
    centre = np.array([np.angle(np.exp(2j * np.pi * s[k]).mean()) / (2 * np.pi) % 1 for k in np.nonzero(near)])

    def inside(offsets):
        p = centre + offsets
        return np.linalg.norm(path_a(p[:, 0]) - path_b(p[:, 1]), axis=1) <= radius
    angle = 2 * np.pi * np.arange(RAYS) / RAYS                     # the rim, seen from the centre in 720 directions
    ray = np.stack([np.cos(angle), np.sin(angle)], 1)
    least, most = np.zeros(RAYS), np.full(RAYS, 0.5)
    for _ in range(50):
        middle = (least + most) / 2
        ok = inside(ray * middle[:, None])
        least, most = np.where(ok, middle, least), np.where(ok, most, middle)
    rim = ray * least[:, None]
    keep = [int(least.argmax()), int((least.argmax() + RAYS // 2) % RAYS)]
    while len(keep) < corners:                                     # add the point of the rim that is farthest outside
        keep.sort()
        far = (-1.0, None)
        for i, j in zip(keep, keep[1:] + [keep[0] + RAYS]):
            k, d = np.arange(i, j) % RAYS, rim[j % RAYS] - rim[i]
            out = np.abs((rim[k] - rim[i]) @ [d[1], -d[0]]) / (np.hypot(*d) + 1e-15)
            far = max(far, (out.max(), int(k[out.argmax()])))
        keep.append(far[1])
    polygon = rim[sorted(keep)] * (1 - 1e-6)
    turn = np.roll(polygon, -1, 0) - polygon
    side = [a + t * (b - a) for a, b in zip(polygon, np.roll(polygon, -1, 0)) for t in np.linspace(0, 1, 60)]
    if least.min() < 1e-6 or (turn[:, 0] * np.roll(turn[:, 1], -1) < turn[:, 1] * np.roll(turn[:, 0], -1)).any() or not inside(np.array(side)).all():
        raise ValueError("this contact region is not one convex piece")
    return centre, polygon


def sides(polygon, turn_a=1, turn_b=1):
    """The polygon as [(a, b)], meaning a.x <= b, after the phases of robots with turn -1 have been counted the other way."""
    V = polygon * [turn_a, turn_b]
    if turn_a != turn_b:
        V = V[::-1]                                                # counter-clockwise again
    d = np.roll(V, -1, 0) - V
    a = np.stack([d[:, 1], -d[:, 0]], 1) / np.hypot(*d.T)[:, None]
    return list(zip(a, (a * V).sum(1)))


def periods(shortest, longest, cuts):
    """Ranges (from, to) that cover all periods from the shortest to the longest one, cut at the given places."""
    ends = [shortest, *(c for c in cuts if shortest + 1e-9 < c < longest - 1e-9), longest]
    return [(float(a), float(b)) for a, b in zip(ends, ends[1:]) if b > a]


def least_rate(solve, ranges, start, gap=1e-3, log=None):
    """Least deviation per time.  Deviation divided by period is not linear, so (Dinkelbach's method) minimise

        deviation in one period - rate * period

    lower the rate to that of the plan found, and repeat until nothing is gained.  solve(range, rate) returns an object with value, bound
    and, if there is a plan, period and plan.  start: a rate that is known to be possible.
    Returns (rate, lower limit, plan or None); the limit holds for all plans that `solve` can describe."""
    rate, limit, plan = start, start, None
    for r in ranges:
        for _ in range(10):
            s = solve(r, rate)
            low = rate + min(s.bound, 0.0) / r[0]
            if log:
                found = "no" if s.value > -1e-6 else "%.4f" % (rate + s.value / s.period)
                log("period %.2f to %.2f, better than %.4f? %s  (%.1f s)" % (*r, rate, found, s.seconds))
            if s.value > -1e-6:
                break
            done = s.value > -gap * rate * r[0]
            rate, plan = rate + s.value / s.period, s.plan
            if done:
                break
        limit = min(limit, low)
    return rate, max(min(limit, rate), 0.0), plan
