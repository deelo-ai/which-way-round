"""S10 and S11: the floor for general connected graphs with point contacts, attacked by hill-climbing over periodic orders of
meetings; the example that disproves the simpler floor "one lap for any separating robot"; and one meeting per period.

    python s10_s11_graphs.py [graphs, 10] [seed, 1]"""
import heapq
import numpy as np
from options import counts
from player import periodic, staleness


def relay(phase, P):
    """Fastest relay time between all pairs, over all routes."""
    n = len(P)
    f = np.full((n, n), np.inf)
    for u in range(n):
        f[u, u], done, heap = 0, set(), [(0.0, v, u) for v in phase[u]]
        while heap:
            t, k, came = heapq.heappop(heap)
            if (k, came) in done or k == u:
                continue
            done.add((k, came))
            f[u, k] = min(f[u, k], t)
            for v in phase[k]:
                if v != came:
                    heapq.heappush(heap, (t + (phase[k][v] - phase[k][came]) % 1 * P[k], v, k))
    return f


def floor(phase, P):
    """S10a."""
    n, P = len(P), np.asarray(P, float)
    rare = P / np.array([len(p) for p in phase])
    extra = np.maximum(rare[:, None], rare[None])
    for k in range(n):                                             # k separates u from v if they lie in different parts
        part, parts = np.full(n, -1), 0
        for s in range(n):
            if s != k and part[s] < 0:
                part[s], todo = parts, [s]
                for a in todo:
                    for b in phase[a]:
                        if b != k and part[b] < 0:
                            part[b] = parts
                            todo.append(b)
                parts += 1
        order = [part[c] for _, c in sorted((x, c) for c, x in phase[k].items())]
        for A in range(parts):
            for B in range(parts):
                if A != B:
                    seen = [c for c in order if c in (A, B)]
                    switches = sum(a == A and b == B for a, b in zip(seen, seen[1:] + seen[:1]))
                    pairs = np.ix_(part == A, part == B)
                    extra[pairs] = np.maximum(extra[pairs], P[k] / switches)
    total = relay(phase, P) + extra
    np.fill_diagonal(total, 0)
    return total.max()


def attack(graphs, steps, seed):
    r = np.random.default_rng(seed)
    ratio = []
    for _ in range(graphs):
        n = int(r.integers(3, 7))
        edges = {(int(r.integers(0, v)), v) for v in range(1, n)}
        for _ in range(int(r.integers(0, 4))):
            edges.add(tuple(sorted(int(q) for q in r.choice(n, 2, replace=False))))
        edges = sorted(edges)
        phase = [{} for _ in range(n)]
        for u, v in edges:
            phase[u][v], phase[v][u] = r.random(), r.random()
        if r.random() < 0.4:                                       # evenly spread contacts
            phase = [{int(v): i / len(p) for i, v in enumerate(r.permutation(list(p)))} for p in phase]
        P = np.ones(n) if r.random() < 0.5 else 1 / r.uniform(0.4, 1, n)

        def play(word, times=14):
            """Every meeting of the periodic word as early as both robots can be there; the earlier one drives slower."""
            now, at, laps = np.zeros(n), [None] * n, np.zeros(n)
            path = [[] for _ in range(n)]
            for u, v in word * times:
                go = [0 if at[a] is None else (phase[a][b] - at[a]) % 1 or 1.0 for a, b in ((u, v), (v, u))]
                t = max(now[u] + go[0] * P[u], now[v] + go[1] * P[v])
                for (a, b), g in zip(((u, v), (v, u)), go):
                    laps[a] = phase[a][b] if at[a] is None else laps[a] + g
                    now[a], at[a] = t, phase[a][b]
                    path[a].append((t, laps[a]))
            if None in at:
                return np.inf
            half = max(p[len(p) // 2][0] for p in path)
            end = min(p[-1][0] for p in path)
            peak = staleness(n, [(u, v, [(phase[u][v], phase[v][u])]) for u, v in edges], [np.array(p).T for p in path], half, end)[0].max()
            return peak if peak < 1e8 and end > half + 1 else np.inf
        best = np.inf
        for _ in range(2):
            word = [edges[i] for i in r.permutation(len(edges))] * int(r.integers(1, 3))
            cur = play(word)
            for _ in range(steps):
                q, z = list(word), r.random()
                i, j = r.integers(len(q), size=2)
                if z < 0.4:
                    q[i], q[j] = q[j], q[i]
                elif z < 0.65 and len(q) < 16:
                    q.insert(i, edges[r.integers(len(edges))])
                elif z < 0.9 and len(q) >= n:
                    q.pop(i)
                else:
                    q[i] = edges[r.integers(len(edges))]
                new = play(q)
                if new <= cur:
                    word, cur = q, new
            best = min(best, cur)
        low = floor(phase, P)
        assert best >= low - 1e-6, (best, low)
        ratio.append(best / low)
    print(f"S10a: {graphs} graphs attacked, none below the floor; lowest found / floor {min(ratio):.4f}, median {np.median(ratio):.2f}")


def two_squares():
    """Two 4-cycles share a robot that meets the two sides alternately; everybody drives at one common speed."""
    u, a1, a2, k, b1, b2, v = range(7)
    edges = [(u, a1, 0, 0), (u, a2, .5, 0), (a1, k, .9, 0), (a2, k, .9, .5), (k, b1, .25, 0), (k, b2, .75, 0), (b1, v, .9, 0), (b2, v, .9, .5)]
    phase = [{} for _ in range(7)]
    for i, j, x, y in edges:
        phase[i][j], phase[j][i] = x, y
    start = np.array([0, 0, -.5, -.9, -1.15, -1.65, -2.05])
    motions = [(np.array([0.0, 30.0]), np.array([s, s + 30.0])) for s in start]
    peak = staleness(7, [(i, j, [(x, y)]) for i, j, x, y in edges], motions, 12, 20)[0].max()
    low = floor(phase, np.ones(7))
    assert abs(peak - low) < 1e-6
    print(f"S10a: two squares sharing a robot: played {peak:.2f} = floor {low:.2f}; 'one lap for any separating robot' would say {relay(phase, np.ones(7)).max() + 1:.2f}")


def once_per_period(chains, seed):
    r = np.random.default_rng(seed)
    low = np.inf
    for _ in range(chains):
        n, G = int(r.integers(2, 9)), r.uniform(1, 5)
        x, t = r.uniform(0.01, 0.99, n), r.uniform(0, G, n - 1)
        motions = []
        for i in range(n):
            ev = sorted([(t[i - 1], 0.0)] * (i > 0) + [(q, x[i]) for q in t[i:i + 1]])
            a, s = [ev[0][0]], [ev[0][1]]
            for (_, s1), (t2, s2) in zip(ev, ev[1:] + [(ev[0][0] + G, ev[0][1])]):
                a.append(t2)
                s.append(s[-1] + ((s2 - s1) % 1 or 1.0))
            motions.append(periodic(a, s, G, 0, (n + 4) * G))
        peak = staleness(n, [(i, i + 1, [(x[i], 0.0)]) for i in range(n - 1)], motions, (n + 1) * G, (n + 2) * G + 1e-6)[0].max()
        d = np.diff(t) % G
        assert abs(peak - G - max(d.sum(), (G - d).sum())) < 1e-5
        low = min(low, peak / (n * G / 2))
    print(f"S11: {chains} random timetables with one meeting per period: peak as stated; lowest peak / (n G / 2) {low:.4f}")


if __name__ == "__main__":
    count, seed = counts(__doc__, 10, 1)
    two_squares()
    attack(count, 80, seed)
    once_per_period(10 * count, seed)
