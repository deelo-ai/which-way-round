"""The table of S10b (measured): the timetable of S2 on one relay tree of a random graph, played with all contacts of the graph.

Graphs.  geometric: random points in a square, joined within a radius, and by the shortest further links until connected;
grid; cycle; mesh: a random tree in which robot i hangs on one of the four before it, plus random further links.
Contacts of a robot lie at random phases, at least .4 / (number of contacts) laps apart.  Point contacts, equal top speed.

    python relay_trees.py [graphs per row, 10]"""
import heapq
import numpy as np
from options import counts
from player import periodic, staleness
from s10_s11_graphs import floor
from s2_s6_timetable import timetable


def links(r, kind, n, more):
    if kind == "geometric":                                        # `more`: the mean number of neighbours far from the border
        X, part = r.random((n, 2)), np.arange(n)
        d = np.linalg.norm(X[:, None] - X[None], axis=2)
        out = set()
        for z, i, j in sorted((d[i, j], i, j) for i in range(n) for j in range(i + 1, n)):
            if z < (more / np.pi / n) ** 0.5 or part[i] != part[j]:
                out.add((i, j))
                part[part == part[j]] = part[i]
        return sorted(out)
    if kind == "grid":
        a = round(n ** 0.5)
        return [(k, k + 1) for k in range(n) if (k + 1) % a] + [(k, k + a) for k in range(n - a)]
    if kind == "cycle":
        return [(i, (i + 1) % n) for i in range(n)]
    out = {(int(r.integers(max(0, i - 4), i)), i) for i in range(1, n)}
    while len(out) < n - 1 + more:
        i, j = sorted(int(x) for x in r.integers(0, n, 2))
        if i != j:
            out.add((i, j))
    return sorted(out)


def contacts(r, n, edges):
    near = [[] for _ in range(n)]
    for i, j in edges:
        near[i].append(j)
        near[j].append(i)
    phase = []
    for p in near:
        gaps = 0.4 / len(p) + 0.6 * r.dirichlet(np.full(len(p), 1.5))
        phase.append(dict(zip(p, r.permutation((np.cumsum(gaps) + r.random()) % 1).tolist())))
    return phase


def in_plus_out(parent, phase, root, partner):
    """U + V for the relay tree `parent` whose waves meet at the contact (root, partner)."""
    kids = [[] for _ in parent]
    for k, p in enumerate(parent):
        if p >= 0:
            kids[p].append(k)
    todo, U, V = [(root, phase[root][partner], 0.0, 0.0)], 0.0, 0.0
    while todo:
        j, start, inward, outward = todo.pop()
        U, V = max(U, inward), max(V, outward)
        for c in kids[j]:
            x = (phase[j][c] - start) % 1
            x = 0.0 if min(x, 1 - x) < 1e-10 else x
            todo.append((c, phase[c][j], inward + (1 - x if x else 0), outward + x))
    return U + V


def best_tree(r, phase, swaps=1500):
    """Relay tree with small U + V: shortest-path trees for several mixtures of the two directions from every contact, then
    random changes of one parent.  Returns (U + V, root, partner, parent of every robot)."""
    n, best = len(phase), (np.inf,)
    for root in range(n):
        for partner in phase[root]:
            for mix in (0, 0.25, 0.5, 0.75, 1):
                parent, heap = [-2] * n, [(0.0, root, -1)]
                while heap:
                    t, k, p = heapq.heappop(heap)
                    if parent[k] == -2:
                        parent[k], start = p, phase[k][p] if p >= 0 else phase[root][partner]
                        for c in phase[k]:
                            if parent[c] == -2:
                                x = (phase[k][c] - start) % 1
                                heapq.heappush(heap, (t + (mix * x + (1 - mix) * (1 - x) if 1e-10 < x < 1 - 1e-10 else 0), c, k))
                if parent[partner] == root:
                    total = in_plus_out(parent, phase, root, partner)
                    if total < best[0]:
                        best = (total, root, partner, parent)
    for _ in range(swaps):
        _, root, partner, parent = best
        k = int(r.integers(n))
        p = above = int(r.choice(list(phase[k])))
        while above not in (-1, k):
            above = parent[above]
        if k in (root, partner) or above == k:
            continue
        new = parent[:k] + [p] + parent[k + 1:]
        total = in_plus_out(new, phase, root, partner)
        if total <= best[0]:
            best = (total, root, partner, new)
    return best


def play(phase, tree, K, w):
    """Peak staleness when the tree's timetable is played, with all contacts and with those of the tree alone."""
    total, root, partner, parent = tree
    n = len(phase)
    used = [{c: x for c, x in phase[k].items() if parent[k] == c or parent[c] == k} for k in range(n)]
    legs, begin = timetable(used, (root, partner), K, w, np.minimum(w, 0.2))
    T, motions = total + 3 * K + 2, []
    for k in range(n):
        t, s, _ = np.array(legs[k]).T
        motions.append(periodic(begin[k][0] % K + np.r_[0, np.cumsum(t)], begin[k][1] + np.r_[0, np.cumsum(s)], K, 0, T + 2 * K))
    peaks = [staleness(n, [(i, j, [(p[i][j], p[j][i])]) for i in range(n) for j in p[i] if i < j], motions, T, T + K)[0].max()
             for p in (phase, used)]
    assert peaks[0] <= peaks[1] + 1e-6 and peaks[1] <= total + K + 1e-6
    return peaks


def two_chains(m):
    """Two parallel chains of m robots between two robots; one is quick from left to right, the other from right to left."""
    phase = [{} for _ in range(2 * m + 2)]
    for first, offset, end in ((2, 0.05, 0.0), (m + 2, 0.95, 0.5)):
        line = [0, *range(first, first + m), 1]
        for a, k, b in zip(line, line[1:], line[2:]):
            phase[k][a], phase[k][b] = 0.0, offset
        phase[0][line[1]] = phase[1][line[-2]] = end
    return phase


def main(graphs):
    print(f"S10b: played peak / (floor + (K - 1) P), K = 1, 3, 6, {graphs} graphs per row")
    print("graph           robots  neighbours   mean   95%  largest   graphs in which contacts outside the tree lower a peak")
    for kind, n, more in (("geometric", 20, 5), ("geometric", 40, 6), ("geometric", 40, 10), ("grid", 25, 0), ("grid", 49, 0),
                          ("cycle", 20, 0), ("cycle", 40, 0), ("mesh", 30, 5), ("mesh", 30, 30)):
        ratio, degree, helped = [], [], 0
        for seed in range(graphs):
            r = np.random.default_rng(seed)
            edges = links(r, kind, n, more)
            phase = contacts(r, n, edges)
            low, tree, w = floor(phase, np.ones(n)), best_tree(r, phase), r.uniform(0.25, 1, n)
            peaks = np.array([play(phase, tree, K, w) for K in (1, 3, 6)])
            assert peaks.min() >= low - 1e-6
            ratio += list(peaks[:, 0] / (low + np.array([0, 2, 5])))
            degree.append(2 * len(edges) / n)
            helped += (peaks[:, 0] < peaks[:, 1] - 1e-6).any()
        print("%-15s %6d %11.1f %6.2f %5.2f %8.2f %10d" % (kind, n, np.mean(degree), np.mean(ratio), np.percentile(ratio, 95), max(ratio), helped), flush=True)
    phase, w = two_chains(40), np.full(82, 0.5)
    print("two parallel chains of 40, floor %.2f laps; U + V of the best tree found and played peaks at K = 1, 3, 6, for several search seeds:" % floor(phase, np.ones(82)))
    for seed in range(max(2, graphs // 16)):
        tree = best_tree(np.random.default_rng(seed), phase, 1500 if seed else 0)
        print("   %.1f:" % tree[0], *("%.1f" % play(phase, tree, K, w)[0] for K in (1, 3, 6)), flush=True)


if __name__ == "__main__":
    main(*counts(__doc__, 10))
