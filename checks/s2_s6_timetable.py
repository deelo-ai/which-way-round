"""S2 and S6: builds the wave timetable from the text, plays it, and checks speed limits, deviation, peak staleness
for every hub, the claim about the best hub, and on chains how many robots carry a wave at once.

    python s2_s6_timetable.py [trees, 60] [seed, 1]"""
import numpy as np
from options import counts
from player import periodic, staleness


def random_tree(r, kind, coincident):
    """phase[i][j]: where on its loop robot i meets robot j."""
    n = int(r.integers(2, 15))
    lowest = {"chain": lambda j: j - 1, "long": lambda j: max(0, j - 3), "bushy": lambda j: 0}[kind]
    edges = [(int(r.integers(lowest(j), j)), j) for j in range(1, n)]
    phase = [{} for _ in range(n)]
    for i, j in edges:
        phase[i][j], phase[j][i] = r.random(), r.random()
    if coincident:                                                 # some contacts of a robot at one and the same phase
        for p in phase:
            shared = r.random()
            p.update({j: shared for j in p if r.random() < 0.35})
    return phase, edges


def relay_times(phase):
    """f[u, v] for point contacts and top speed 1."""
    f = np.zeros((len(phase), len(phase)))
    for u in range(len(phase)):
        todo = [(u, None, 0.0)]
        while todo:
            k, came, t = todo.pop()
            f[u, k] = t
            todo += [(j, k, t + (0 if came is None else (phase[k][j] - phase[k][came]) % 1)) for j in phase[k] if j != came]
    return f


def timetable(phase, hub, K, w, wmin):
    """One period of every robot as a list of legs (time, laps, sprint?), starting at the outward wave; W = 1."""
    legs, begin = {}, {}
    todo = [(hub[0], hub[1], 0.0, 0.0), (hub[1], hub[0], 0.0, 0.0)]
    while todo:
        j, parent, out, back = todo.pop()                          # the two waves at j's contact with its parent
        x = {c: (phase[j][c] - phase[j][parent]) % 1 for c in phase[j] if c != parent}
        todo += [(c, j, out + x[c], back - (1 - x[c]) if x[c] else back) for c in x]
        D = round(out - back) % K
        offsets = sorted(v for v in x.values() if v)
        plan = []

        def wait(duration, fraction):
            """A whole number of laps plus `fraction`, as near the preferred distance as the limits allow."""
            if duration > 1e-9:
                laps = np.arange(int(duration) + 2) + fraction
                laps = laps[(laps <= duration + 1e-9) & (laps >= wmin[j] * duration - 1e-9)]
                d = laps[np.argmin(np.abs(laps - w[j] * duration))]
                assert abs(d - w[j] * duration) < 1
                plan.append((duration, d, False))
        if not offsets:
            wait(K - D, 0)
        elif D == K - 1:                                           # both sprints are one and the same lap
            plan.append((1, 1, True))
        else:
            first, last = offsets[0], offsets[-1]
            plan.append((last, last, True))
            wait(K - D - 1 + first - last, (first - last) % 1)
            plan.append((1 - first, 1 - first, True))
        wait(D, 0)
        legs[j], begin[j] = plan, (out, phase[j][parent])
    return legs, begin


def side(phase, i, j):
    """Which robots lie on i's side of the contact (i, j)."""
    seen, todo = {i}, [i]
    for k in todo:
        for c in phase[k]:
            if (k, c) != (i, j) and c not in seen:
                seen.add(c)
                todo.append(c)
    return np.isin(np.arange(len(phase)), list(seen))


def staleness_and_deviation(trees, seed):
    r = np.random.default_rng(seed)
    played, over = 0, -9.0
    for _ in range(trees):
        kind = ("chain", "long", "bushy")[r.integers(3)]
        phase, edges = random_tree(r, kind, r.random() < 0.3)
        n, K = len(phase), int(r.integers(1, 6))
        w = r.uniform(0.02, 1, n) ** r.choice([0.2, 1])
        wmin = w * r.random(n)
        f = relay_times(phase)
        S = f.max() + 1
        contacts = [(i, j, [(phase[i][j], phase[j][i])]) for i, j in edges]
        laps = np.array([{1: 2, 2: 3}.get(len(p), 4) for p in phase])
        best, sums = np.inf, []
        for i, j in edges:
            near = side(phase, i, j)
            U = np.where(near, f[:, j], f[:, i]).max()             # slowest way to the hub contact
            V = np.where(near, f[j], f[i]).max()                   # and from it
            sums.append(U + V)
            legs, begin = timetable(phase, (i, j), K, w, wmin)
            T = S + 3 * K + n
            motions = []
            for k in range(n):
                t, s, _ = np.array(legs[k]).T
                assert (s <= t + 1e-9).all() and (s >= wmin[k] * t - 1e-9).all() and abs(t.sum() - K) < 1e-9
                assert np.abs(s - w[k] * t).sum() < laps[k]
                motions.append(periodic(begin[k][0] % K + np.r_[0, np.cumsum(t)], begin[k][1] + np.r_[0, np.cumsum(s)], K, 0, T + 2 * K))
            peak = staleness(n, contacts, motions, T, T + K)[0].max()
            allowed = min(S + (K - 1 if kind == "chain" else np.inf), S + 2 * K - 2, U + V + K)
            assert S - 1e-6 <= peak <= allowed + 1e-6, (peak, allowed, S, K)
            best = min(best, peak)
            played += 1
        assert min(sums) <= S + 1e-9                               # the claim about the best hub
        over = max(over, best - S - K + 1)
    print(f"S2: {trees} trees, {played} timetables (every hub) played; limits, deviation and peak as stated, on chains S* + K - 1 from every hub; best hub at most {over:.2f} laps above S* + K - 1 (proved: 1)")


def instants(phase, hub, K, w, wmin):
    """Team deviation and number of inner robots carrying a wave, at an instant between every two successive events."""
    n = len(phase)
    legs, begin = timetable(phase, (hub, hub + 1), K, w, wmin)
    rows = []
    for k in range(n):
        t = begin[k][0] % K
        for length, laps, sprint in legs[k]:
            rows.append((t, t + length, abs(laps / length - w[k]), sprint and 0 < k < n - 1))
            t += length
    a, b, dev, sprint = np.array(rows).T
    cuts = np.unique(np.round(np.r_[a, b] % K, 9))
    length = np.diff(np.r_[cuts, cuts[0] + K])
    out = []
    for t in cuts[length > 1e-7] + 0.5 * length[length > 1e-7]:
        on = ((a < t) & (t < b)) | ((a < t + K) & (t + K < b)) | ((a < t - K) & (t - K < b))
        out.append((dev[on].sum(), sprint[on].sum()))
    mean = (dev * (b - a)).sum() / K
    return mean, *np.max(out, 0)


def carriers(chains, seed):
    """S6."""
    r = np.random.default_rng(seed)
    tight = 0.0
    for _ in range(chains):
        n, K = int(r.integers(3, 200)), int(r.integers(1, 40))
        phase = [{} for _ in range(n)]
        for i in range(n - 1):
            phase[i][i + 1], phase[i + 1][i] = r.random(), r.random()
        w = r.uniform(0.001, 1, n) if r.random() < 0.5 else np.full(n, r.uniform(0.001, 1))
        hub = 0 if r.random() < 0.6 else int(r.integers(n - 1))
        _, worst, carry = instants(phase, hub, K, w, 0.01 * w)
        cap = -(-(n - 2) // K) + (hub > 0)
        H = sum(1 / m for m in range(1, K))
        assert carry <= cap
        tight = max(tight, worst / (cap * (1 + H) + 2))
    assert tight <= 1
    print(f"S6: {chains} chains, never more carriers than stated; deviation at any instant at most {tight:.2f} of its bound")


def example():
    """The example under S6: half-lap chains, preferred speeds U[.35, 1.5] over the fastest, peak staleness 1.1 S*."""
    print("S6 example: robots, K, deviation mean, worst instant, carriers | one common speed at the same peak, ideal max-consensus (units of W)")
    for n in (100, 1000, 3000):
        w = np.random.default_rng(0).uniform(0.35, 1.5, n)
        w /= w.max()
        phase = [{i - 1: 0.0, i + 1: 0.5} for i in range(n)]
        del phase[0][-1], phase[-1][n]
        K = 1 + n // 20
        mean, worst, carry = instants(phase, 0, K, w, 0.1 * w)
        print("   %5d %4d %6.1f %6.1f %4d | %7.1f %7.1f" % (n, K, mean, worst, carry, np.abs(max(n / 2 / (n / 2 + K - 1), np.median(w)) - w).sum(), (1 - w).sum()))


if __name__ == "__main__":
    count, seed = counts(__doc__, 60, 1)
    staleness_and_deviation(count, seed)
    carriers(5 * count, seed)
    example()
