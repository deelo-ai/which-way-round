"""S1: nobody beats the floor on staleness.  Random chains with convex contact regions (thin slanted ones too) or
point contacts and unequal speed limits; the speeds are hill-climbed to make the news as fresh as possible.

    python s1_floor.py [chains, 8] [steps per climb, 120] [seed, 1]"""
import numpy as np
from scipy.spatial import ConvexHull
from options import counts
from player import staleness


def random_chain(r):
    """Limits and contacts; on every inner robot the arcs towards its two neighbours do not overlap."""
    n = int(r.integers(2, 6))
    P = 1 / r.uniform(0.5, 1, n) if r.random() < 0.6 else np.ones(n)
    left, right = [], []
    for i in range(n):
        z, c = r.random(), np.sort(r.random(3))
        if i in (0, n - 1):
            a = b = (z, z + r.uniform(0.05, 0.95))
        else:
            a, b = (z, z + c[0]), (z + c[1], z + c[2])
            if r.random() < 0.5:
                a, b = b, a
        left.append(a)
        right.append(b)
    points = r.random() < 0.3
    contacts = []
    for i in range(n - 1):
        (a0, a1), (b0, b1) = right[i], left[i + 1]
        q = np.c_[r.uniform(a0, a1, 7), r.uniform(b0, b1, 7)]
        if r.random() < 0.4:                                       # a thin slanted strip
            s = r.random(7)
            q = np.c_[a0 + (a1 - a0) * np.clip(s + r.uniform(-0.03, 0.03, 7), 0, 1),
                      b0 + (b1 - b0) * s if r.random() < 0.5 else b1 - (b1 - b0) * s]
        contacts.append((i, i + 1, q[:1] if points else q[ConvexHull(q).vertices]))
    return P, contacts


def floor(P, contacts):
    """S1 for a chain, straight from the statement."""
    n, best = len(P), 0.0
    for u in range(n):
        for v in range(u + 1, n):
            out_u = (1 - np.ptp(contacts[u][2][:, 0])) * P[u]
            out_v = (1 - np.ptp(contacts[v - 1][2][:, 1])) * P[v]
            extra = max([out_u, out_v, *P[u + 1:v]])
            for way in (1, -1):
                f = 0.0
                for e in range(u, v):                              # best hand-over point of each edge
                    V = contacts[e][2]
                    giver, taker = ((e, 0), (e + 1, 1))[::way]
                    f += min((giver[0] not in (u, v)) * P[giver[0]] * V[:, giver[1]] - (taker[0] not in (u, v)) * P[taker[0]] * V[:, taker[1]])
                for k in range(u + 1, v):                          # whole laps that bring the next arc after the last one
                    came, goes = contacts[k - 1][2][:, 1], contacts[k][2][:, 0]
                    if way < 0:
                        came, goes = goes, came
                    f += P[k] * np.ceil(came.max() - goes.min() - 1e-12)
                best = max(best, f + extra)
    return best


def main(instances=8, steps=120, seed=1):
    r = np.random.default_rng(seed)
    ratios = []
    for _ in range(instances):
        P, contacts = random_chain(r)
        n, low, best = len(P), floor(P, contacts), np.inf

        def peak(phase, speed, length):
            T = 2 * n + 3
            times = int(np.ceil((2 * T + 8) / length.sum()))
            t = np.r_[0, np.cumsum(np.tile(length, times))]
            motions = [(t, phase[i] + np.r_[0, np.cumsum(np.tile(speed[i] * length, times))]) for i in range(n)]
            return staleness(n, contacts, motions, T, min(2 * T + 7, t[-1]))[0].max()
        for start in range(2):
            m = int(r.integers(1, 5))
            length = r.uniform(0.1, 1.5, m)
            speed = np.minimum(r.uniform(0.3, 1, (n, m)) if start else 1 / P.max(), 1 / P[:, None]) * np.ones((n, m))
            phase = np.zeros(n)                                    # start with everybody meeting, then climb
            for i, j, V in contacts:
                c = V.mean(0)
                phase[j] = phase[i] - c[0] + c[1]
            cur = peak(phase, speed, length)
            for _ in range(steps):
                a, b, c, size = phase.copy(), speed.copy(), length.copy(), 10 ** r.uniform(-3, -0.3)
                z, i, j = r.random(), r.integers(n), r.integers(m)
                if z < 0.4:
                    a[i] += r.normal(0, size)
                elif z < 0.8 and start:
                    b[i, j] = 1 / P[i] if r.random() < 0.2 else np.clip(b[i, j] + r.normal(0, size), 0.05, 1 / P[i])
                else:
                    c[j] *= np.exp(r.normal(0, size))
                new = peak(a, b, c)
                if new <= cur:
                    cur, phase, speed, length = new, a, b, c
            best = min(best, cur)
        ratios.append(best / low)
        assert best >= low - 1e-6, (best, low, P, contacts)
    print(f"S1: {instances} chains attacked, none fresher than the floor; lowest found / floor {min(ratios):.4f}, median {np.median(ratios):.2f}")


if __name__ == "__main__":
    main(*counts(__doc__, 8, 120, 1))
