"""S7: every robot keeps exactly its preferred long-run lap rate.  The lap counts of the waits are chosen anew in every
period, by the exchange rule of the argument from an unfavourable start.  Then the table for half-lap chains.

    python s7_exact_rates.py [teams, 80; above 200 the table also has rows for 300 and 1000 robots] [seed, 1]"""
import math
import numpy as np
from options import counts
from player import staleness
from s2_s6_timetable import random_tree, relay_times, timetable


def choices(t, fraction, lowest):
    """All legal distances for a wait of length t that covers whole laps plus `fraction`, at speeds in [lowest, 1]."""
    s = np.arange(int(t) + 2) + fraction
    return s[(s <= t + 1e-9) & (s >= lowest * t - 1e-9) & (s > 1e-9)]


def split(total, waits, r, rng=None):
    """Distances for one or two waits with the given sum.  waits: (length, legal distances).
    With rng: a random legal start, then the exchanges of the argument; without: the cheapest split."""
    if len(waits) < 2:
        return [total] * len(waits)
    (t1, A), (t2, B) = waits
    ok = [a for a in A if np.abs(B - (total - a)).min() < 1e-6]
    a = ok[rng.integers(len(ok))] if rng else min(ok, key=lambda a: abs(a - r * t1) + abs(total - a - r * t2))
    b = total - a
    while True:                                                    # move one lap from the wait that is a lap or more above
        if a >= r * t1 + 1 - 1e-12 and b < r * t2 - 1e-12:
            a, b = a - 1, b + 1
        elif b >= r * t2 + 1 - 1e-12 and a < r * t1 - 1e-12:
            a, b = a + 1, b - 1
        else:
            return [a, b]
        assert np.abs(A - a).min() < 1e-6 and np.abs(B - b).min() < 1e-6, "illegal exchange"


def random_teams(teams, seed):
    rng = np.random.default_rng(seed)
    worst_error, worst_cost, played = {2: 0.0, 3: 0.0}, 0.0, 0
    for _ in range(teams):
        kind = ("chain", "long", "bushy")[rng.integers(3)]
        phase, edges = random_tree(rng, kind, False)
        n = len(phase)
        r = rng.uniform(0.2, 1, n)
        q = r * rng.choice([0.1, 0.5, 0.7])
        contacts_of = np.array([len(p) for p in phase])
        K = math.ceil((3 if contacts_of.max() <= 2 else 4) / (r - q).min())
        S = relay_times(phase).max() + 1
        legs, begin = timetable(phase, edges[0], K, r, q)
        periods = int((n + 2 * K) / K) + 4
        motions = []
        for i in range(n):
            free = [(t, choices(t, s % 1 if min(s % 1, 1 - s % 1) > 1e-7 else 0.0, q[i])) for t, s, sprint in legs[i] if not sprint]
            fixed = sum(s for _, s, sprint in legs[i] if sprint)
            least = fixed + sum(A[0] for _, A in free)
            assert least <= K * r[i] + 1e-9                        # (a): this K is always enough
            t, s, error, cost, big = [begin[i][0] % K - K], [begin[i][1]], 0.0, 0.0, 0.0
            for p in range(periods):
                total = math.floor(K * r[i] * (p + 1) + 0.5) - math.floor(K * r[i] * p + 0.5)
                chosen = iter(split(total - fixed, free, r[i], rng))
                for length, laps, sprint in legs[i]:
                    d = laps if sprint else next(chosen)
                    t.append(t[-1] + length)
                    s.append(s[-1] + d)
                    error += d - r[i] * length
                    big, cost = max(big, abs(error)), cost + abs(d - r[i] * length)
            few = contacts_of[i] <= 2
            bound = {1: 2, 2: 4 - 2 * r[i]}.get(int(contacts_of[i]), 6 - 4 * r[i])
            assert big <= (2.5 if few else 3.5) + 1e-9 and cost / periods <= bound + 1 / periods
            worst_error[2 if few else 3] = max(worst_error[2 if few else 3], big)
            worst_cost = max(worst_cost, cost / periods / bound)
            motions.append((np.array(t), np.array(s)))
        t1 = min(m[0][-1] for m in motions)
        peak = staleness(n, [(i, j, [(phase[i][j], phase[j][i])]) for i, j in edges], motions, t1 - K, t1)[0].max()
        assert peak <= S + (K - 1 if kind == "chain" else 2 * K - 2) + 1e-6
        played += 1
    print(f"S7: {played} teams; largest lap error {worst_error[2]:.2f} (up to two contacts, bound 2.5), {worst_error[3]:.2f} (more, bound 3.5); "
          f"largest deviation / bound (c) {worst_cost:.2f}")


def table(sizes, teams=10):
    """Half-lap chains, preferred speeds U[.35, 1.5] over the fastest, lowest speed a tenth of the preferred one."""
    print("S7 table: robots, mean K, peak, S*, floor (d), deviation at exact lap rates, one common speed at the same peak")
    for n in sizes:
        rows = []
        for seed in range(teams):
            r = np.random.default_rng(seed).uniform(0.35, 1.5, n)
            r /= r.max()
            q, i, K, hub = 0.1 * r, np.arange(1, n - 1), 0, None
            fewest = lambda m, q: np.where(m > 0, np.maximum(1, np.ceil(q * m - 1e-9)), 0)
            while hub is None:                                     # the least period, over all places where the waves meet
                K += 1
                for h in range(min(K, n - 1)):
                    D = (i - 1 - h) % K
                    ends = [(-h) % K, (n - 2 - h) % K]
                    if (1 + fewest(D, q[1:-1]) + fewest(K - 1 - D, q[1:-1]) <= K * r[1:-1] + 1e-9).all() and all(
                            fewest(d, q[e]) + fewest(K - d, q[e]) <= K * r[e] + 1e-9 for d, e in zip(ends, (0, -1))):
                        hub = h
                        break
            cost, N = 0.0, 20
            for k in range(n):
                inner = 0 < k < n - 1
                d = (k - 1 - hub if inner else (0 if k == 0 else n - 2) - hub) % K
                waits = [(m, choices(m, 0.0, q[k])) for m in ((d, K - 1 - d) if inner else (d, K - d)) if m]
                for p in range(N):
                    total = math.floor(K * r[k] * (p + 1) + 0.5) - math.floor(K * r[k] * p + 0.5) - inner
                    cost += (inner * (1 - r[k]) + sum(abs(a - r[k] * m) for a, (m, _) in zip(split(total, waits, r[k]), waits))) / N / K
            S = n / 2 + K - 1
            v = max(n / 2 / S, np.median(r))
            rows.append((K, S, n / 2, (n - 2) / 2 + 1 / r.min(), cost, np.abs(v - r).sum()))
        print("   %5d %6.1f %7.1f %6.1f %6.1f %7.2f %7.2f" % (n, *np.mean(rows, 0)))


if __name__ == "__main__":
    count, seed = counts(__doc__, 80, 1)
    random_teams(count, seed)
    table((11, 30, 100, 300, 1000) if count > 200 else (11, 30, 100))
