"""S5: contact regions.  Equal constant speeds (random patches), the examples that show why a patch must reach less than
one lap across the diagonal, and the waves that hand over at the corners of the patches.

    python s5_regions.py [teams, 40] [seed, 1]"""
import math
import numpy as np
from scipy.spatial import ConvexHull
from options import counts
from player import periodic, staleness, windows


def hull(q):
    q = np.asarray(q, float)
    return q[ConvexHull(q).vertices]


def equal_speeds(contacts, phase):
    """Peak staleness at speed 1, and the longest window per lap at the two end edges."""
    n = len(phase)
    T = 2 * n + 2
    motions = [(np.array([0.0, 2 * T]), np.array([p, p + 2 * T])) for p in phase]
    w = [[b - a for a, b, i, _ in windows([contacts[e]], motions) if 1 < a and b < 2 * T - 1] for e in (0, n - 2)]
    return (staleness(n, contacts, motions, T, T + 3)[0].max(), max(w[0]), max(w[1])) if all(w) else None


def twice_per_lap():
    """Two robots and a patch that reaches 1.8 laps, or exactly one lap, across the diagonal: contact twice per lap."""
    strip = hull([(0, 0.89), (0, 0.9), (0.01, 0.9), (0.89, 0), (0.9, 0), (0.9, 0.01)])
    peak, b, _ = min(filter(None, (equal_speeds([(0, 1, strip)], [0, -d]) for d in np.linspace(0, 1, 41))))
    print(f"S5a without its condition: two robots, peak {peak:.2f} laps although 1 - b = {1 - b:.2f}")
    assert peak < 0.5
    band = hull([(0.5, 0), (0.6, 0.1), (0.1, 0.6), (0, 0.5)])
    peak, b, _ = equal_speeds([(0, 1, band)], [0, 0.5])
    print(f"S5a with a patch of exactly one lap: two robots, peak {peak:.2f} laps although 1 - b = {1 - b:.2f}")
    assert abs(peak - 0.4) < 1e-6 and abs(b - 0.1) < 1e-6


def limit_of_equal_speeds(teams, seed):
    r = np.random.default_rng(seed)
    closest, done = np.inf, 0
    while done < teams:
        n = int(r.integers(2, 8))
        left, right = [], []
        for i in range(n):
            z, c = r.random(), np.sort(r.random(3))
            a, b = (z, z + c[0]), (z + c[1], z + c[2])
            if i in (0, n - 1):
                a = b = (z, z + c[1])
            elif r.random() < 0.5:
                a, b = b, a
            left.append(a)
            right.append(b)
        contacts, phase = [], [r.random()]
        for i in range(n - 1):
            while True:
                q = np.c_[r.uniform(*right[i], 8), r.uniform(*left[i + 1], 8)]
                if np.ptp(q[:, 0] - q[:, 1]) < 1:
                    break
            V = hull(q)
            contacts.append((i, i + 1, V))
            c = r.dirichlet(np.full(len(V), 0.4)) @ V              # phases such that the pair does meet
            phase.append(phase[i] - c[0] + c[1])
        res = equal_speeds(contacts, phase)
        if res is None:
            continue
        peak, b1, b2 = res
        low = 1 - b1 if n == 2 else (n - b1 - b2) / 2
        assert peak >= low - 1e-7, (peak, low)
        closest, done = min(closest, peak - low), done + 1
    print(f"S5a: {teams} teams, none below the limit, closest {closest:.1e} laps above")


def corner_waves(n, J, V, r, slowest=0.5):
    """Plays the timetable of S5b for the symmetric patch V.  Lap counts of the waits: any legal ones."""
    k = np.argmin(V[:, 0] - V[:, 1])                               # the corner for outward news; its mirror image for inward
    centre = V[k].mean()
    X, Y = V[k] - centre
    Wd = 2 * (Y - X)
    G = J - (J - 3) * Wd
    use = [(X, Y) if e % J not in (0, 1, J - 1) else (0.0, 0.0) for e in range(n - 1)]
    out, back = [0.0], [0.0]
    for e in range(1, n - 1):
        hop = 0.5 + use[e][0] - use[e - 1][1]
        out.append(out[-1] + hop)
        back.append(back[-1] - hop)                                # mirror image: the same length the other way
    T, motions = n + 3 * G, []
    for i in range(n):
        ev = []
        if i > 0:
            ev += [(out[i - 1], use[i - 1][1]), (back[i - 1], use[i - 1][0])]
        if i < n - 1:
            ev += [(out[i], 0.5 + use[i][0]), (back[i], 0.5 + use[i][1])]
        ev = sorted((t % G if G - t % G > 1e-9 else 0.0, s) for t, s in ev)
        t, s = [ev[0][0]], [ev[0][1]]
        for (t1, s1), (t2, s2) in zip(ev, ev[1:] + [(ev[0][0] + G, ev[0][1])]):
            f = (s2 - s1) % 1
            f = 0.0 if f > 1 - 1e-9 else f
            if t2 - t1 < 1e-9:
                assert f < 1e-7
                continue
            laps = np.arange(int(t2 - t1) + 2) + f
            laps = laps[(laps <= t2 - t1 + 1e-9) & (laps >= slowest * (t2 - t1) - 1e-9)]
            assert len(laps), "illegal wait"
            t.append(t2)
            s.append(s[-1] + r.choice(laps))
        motions.append(periodic(t, s, G, 0, T + G))
    contacts = [(e, e + 1, V - centre + [0.5, 0]) for e in range(n - 1)]
    formula = (n - 2) / 2 + G - Wd / 2 * (n - 3 - 3 * math.ceil((n - 1) / J))
    return staleness(n, contacts, motions, T, T + G)[0].max(), formula


def waves_through_corners(cases, seed):
    r = np.random.default_rng(seed)
    gap = []
    for _ in range(cases):
        q = r.uniform(-0.24, 0.24, (int(r.integers(2, 5)), 2))
        if r.random() < 0.5:                                       # thin and long
            q[:, 1] = np.clip(-q[:, 0] + r.uniform(-0.03, 0.03, len(q)), -0.24, 0.24)
        peak, formula = corner_waves(int(r.integers(3, 30)), int(r.integers(3, 10)), hull(np.r_[q, q[:, ::-1]]), r)
        assert peak <= formula + 1e-6, (peak, formula)
        gap.append(formula - peak)
    print(f"S5b: {cases} chains with symmetric patches, every wait legal, none above the formula, closest {min(gap):.3f} laps below")


if __name__ == "__main__":
    count, seed = counts(__doc__, 40, 1)
    twice_per_lap()
    limit_of_equal_speeds(2 * count, seed)
    waves_through_corners(count, seed)
