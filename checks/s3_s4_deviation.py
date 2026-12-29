"""S3 and S4: lower bounds on team deviation for every strategy, attacked by a search that knows nothing of waves.

A strategy with N journeys per period each way is described by whole numbers: on which of its laps each robot meets each
journey.  Once these are fixed, the best meeting times are one linear program; simulated annealing varies the whole numbers.
Held messages, unequal speeds and any order of meetings are covered.  Period and journeys per period (1 to 3) are limited.
Some inner robots have both contacts at one phase (S3 only).  Also here: teams that attain the S3 bound exactly, three robots
that show why S4 needs different phases, and the search beating the S4 value once its condition is dropped.

    python s3_s4_deviation.py [size, 1: 2 attacks twice as many chains] [seed, 1]"""
import numpy as np
from scipy.optimize import linprog
from options import counts
from player import deviation, periodic, staleness
from s2_s6_timetable import timetable


def best_times(x, P, w, wmin, S, laps, period_laps):
    """Least deviation for given lap numbers, or None.  laps[way][k, i] = (lap at the left contact, lap at the right contact).
    The unknowns are the meeting times and 1/period, both scaled by the period, and one deviation per leg."""
    n, N = len(x), len(laps[0])
    E = n - 1
    col = lambda way, k, e: (way * N + k) * E + e
    Z = 2 * N * E                                                  # column of 1/period
    A, b, Aeq, beq, legs = [], [], [], [], []
    for i in range(n):
        ev = []
        for way in (0, 1):
            for k in range(N):
                a, c = laps[way][k, i]
                ev += [(a, col(way, k, i - 1))] * (i > 0) + [(c + x[i], col(way, k, i))] * (i < n - 1)
        turn = [np.floor((s + 1e-12) / period_laps[i]) for s, _ in ev]
        ev = sorted((s - q * period_laps[i], q, c) for (s, c), q in zip(ev, turn))
        for (s1, q1, c1), (s2, q2, c2), wrap in zip(ev, ev[1:] + ev[:1], [0] * (len(ev) - 1) + [1]):
            d, const = s2 - s1 + wrap * period_laps[i], q1 - q2 + wrap      # duration = row . y + const
            row = np.zeros(Z + 1)
            row[c2] += 1
            row[c1] -= 1
            if d < 1e-9:                                           # both at the same phase of the same lap: same time
                if c1 != c2:
                    Aeq.append(row)
                    beq.append(-const)
                elif abs(const) > 1e-9:
                    return None
                continue
            slow = row.copy()
            slow[Z] = -d / wmin[i] if wmin[i] else 0
            fast = -row
            fast[Z] = P[i] * d
            A += [fast] + [slow] * bool(wmin[i])
            b += [const] + [-const] * bool(wmin[i])
            legs.append((row, const, d, w[i]))
    for way in (0, 1):
        first, last = (0, E - 1)[::1 - 2 * way]
        for k in range(N):
            row = np.zeros(Z + 1)                                  # transit + gap to the next journey <= S
            row[col(way, (k + 1) % N, last)] += 1
            row[col(way, k, first)] -= 1
            row[Z] = -S
            A.append(row)
            b.append(-(k == N - 1))
            for e in range(E - 1):
                row = np.zeros(Z + 1)
                row[col(way, k, e + way)] = 1
                row[col(way, k, e + 1 - way)] = -1
                A.append(row)
                b.append(0)
    m = len(legs)
    A = np.c_[np.array(A), np.zeros((len(A), m))]
    for j, (row, const, d, wi) in enumerate(legs):
        for sign in (1, -1):
            r = np.zeros(Z + 1 + m)
            r[:Z + 1] = -sign * wi * row
            r[Z] += sign * d
            r[Z + 1 + j] = -1
            A = np.vstack([A, r])
            b.append(sign * wi * const)
    res = linprog(np.r_[np.zeros(Z + 1), np.ones(m)], A, b, np.c_[np.array(Aeq), np.zeros((len(Aeq), m))] if Aeq else None, beq or None,
                  [(None, None)] * Z + [(1e-6, None)] + [(0, None)] * m)
    return res.fun if res.status == 0 else None


def s3(x, P, w, S):
    """S3 for one chain; x is the offset from the left to the right contact (0: both at one phase), ends ignored."""
    total = 0.0
    for y in (x[1:-1], -x[1:-1] % 1):
        order = np.argsort(-w[1:-1])
        e, wi = (y * (1 - w[1:-1] * P[1:-1]))[order], w[1:-1][order]
        E = np.maximum(e.sum() - np.r_[0, np.cumsum(e)], 0)
        room = S - (y * P[1:-1]).sum() - np.r_[0, np.cumsum(e / wi)]
        total += (E[room > 1e-12] / room[room > 1e-12]).min()
    return total


def s4(x, P, w, wmin, S):
    """Value of S4 and the largest S to which it applies."""
    R, L = (x * P)[1:-1].sum(), ((1 - x) * P)[1:-1].sum()
    low = max(len(x) / (2 * S), 1 / (S - R), 1 / (S - L), wmin.max())
    return min(np.abs(v - w).sum() for v in np.r_[low, w[w >= low]]), min(R, L) + 2 * P.min()


def anneal(r, x, P, w, wmin, S, starts, steps):
    n, best = len(x), np.inf
    for _ in range(starts):
        N = int(r.integers(1, 4))
        for _ in range(30):                                        # a wave pattern, sometimes disturbed, as a start
            G, c = int(r.integers(1, 5)), int(r.integers(0, 5))
            M = np.full(n, N * G) if r.random() < 0.7 else r.integers(N, N * G + 1, n)
            laps = np.zeros((2, N, n, 2), int)
            D = 0                                                  # laps between the two waves: one more after each hop
            for i in range(n):
                base, turn = np.round(np.arange(N) * M[i] / N).astype(int), int(x[i] > 0)
                laps[0, :, i] = base[:, None]
                laps[1, :, i] = (base + c + 1 - D)[:, None] + [0, -turn]
                D += turn
            cur = best_times(x, P, w, wmin, S, laps, M)
            if cur is not None:
                break
        else:
            continue
        heat = 0.1
        for _ in range(steps):
            q, m = laps.copy(), M.copy()
            for _ in range(int(r.integers(1, 4))):
                z, i, d = r.random(), int(r.integers(n)), int(r.choice([-1, 1]))
                if z < 0.3:
                    q[r.integers(2), r.integers(N), i, r.integers(2)] += d
                elif z < 0.5:
                    q[r.integers(2), r.integers(N), i] += d
                elif z < 0.8:
                    m[i] = max(N, m[i] + d)
                else:
                    m = np.maximum(N, m + d)
            new = best_times(x, P, w, wmin, S, q, m)
            if new is not None and (new <= cur + 1e-9 or r.random() < np.exp((cur - new) / heat / max(cur, 0.1))):
                laps, M, cur = q, m, new
                best = min(best, cur)
            heat = max(heat * 0.97, 0.003)
    return best


def attack(which, instances, starts, steps, seed):
    r = np.random.default_rng(seed)
    ratio, together = [], 0
    while len(ratio) < instances:
        n = int(r.integers(3, 7))
        x = np.full(n, 0.5) if r.random() < 0.4 else r.uniform(0.05, 0.95, n)
        if which == "S3" and r.random() < 0.5:                     # both contacts of a robot at one phase
            x[r.integers(1, n - 1, 2)] = 0
        P = np.ones(n) if r.random() < 0.5 else 1 / r.uniform(0.85 if which == "S4" else 0.6, 1, n)
        w = (r.uniform(0.6, 1, n) if which != "S3" and r.random() < 0.6 else r.uniform(0.05, 1, n)) / P
        wmin = w * r.uniform(0, 1, n) * r.integers(2)
        lowest = max((x * P)[1:-1].sum(), (-x % 1 * P)[1:-1].sum()) + P.max()
        top = s4(x, P, w, wmin, lowest)[1] if which != "S3" else np.inf
        if which == "S3":
            S = lowest + r.uniform(0.2, 4)
            value = s3(x, P, w, S)
        elif which == "S4":
            if top <= lowest + 1e-3:
                continue
            S = lowest + (top - lowest) * r.choice([r.random(), 0.999, 0.5])
            value = s4(x, P, w, wmin, S)[0]
        else:                                                      # just above the range of S4
            S = top + r.uniform(0.3, 1.5)
            value = s4(x, P, w, wmin, S)[0]
        if value < 1e-3:
            continue
        best = anneal(r, x, P, w, wmin, S, starts, steps)
        if np.isfinite(best):
            ratio.append(best / value)
            together += (x[1:-1] == 0).any()
    ratio = np.array(ratio)
    below = (ratio < 1 - 1e-6).sum()
    if which == "S4 beyond its range":
        print(f"{which}: {below} of {instances} chains beat the S4 value, lowest found / value {ratio.min():.2f}: the condition is needed, and the search is able to win")
    else:
        assert not below
        extra = f" ({together} with both contacts of some robot at one phase)" if which == "S3" else ""
        print(f"{which}: {instances} chains attacked{extra}, none below the bound; found / bound lowest {ratio.min():.4f}, median {np.median(ratio):.2f}")


def exact_teams():
    """Teams on which the timetable costs exactly the S3 bound."""
    family = [(K, 2 + K * -(-K * (K - 1) // (K - 2)), (1 / (K - 1), *[1] * (K - 2), 1 / (K - 1)), 1 / K) for K in range(3, 9)]
    for K, n, inner, end in (*family, (5, 27, (0.25, 1, 0.5, 1, 0.25), 0.2), (5, 52, (0.25, 1, 0.5, 1, 0.25), 0.2), (3, 20, (0.5, 1, 0.5), 1.0)):
        phase = [{} for _ in range(n)]
        for i in range(n - 1):
            phase[i][i + 1], phase[i + 1][i] = 0.5, 0.0
        w = np.array([end] + [inner[k % len(inner)] for k in range(n - 2)] + [end])
        legs, begin = timetable(phase, (0, 1), K, w, 0.5 * w)
        T, motions = n + 3 * K, []
        for k in range(n):
            t, s, _ = np.array(legs[k]).T
            motions.append(periodic(begin[k][0] % K + np.r_[0, np.cumsum(t)], begin[k][1] + np.r_[0, np.cumsum(s)], K, 0, T + 2 * K))
        peak = staleness(n, [(i, i + 1, [(0.5, 0.0)]) for i in range(n - 1)], motions, T, T + K)[0].max()
        cost = sum(deviation(m, v, T, T + K) for m, v in zip(motions, w))
        S = n / 2 + K - 1
        bound = s3(np.full(n, 0.5), np.ones(n), w, S)
        slowed = np.abs(max(n / 2 / S, np.median(w)) - w).sum()
        assert abs(peak - S) < 1e-6 and abs(cost - bound) < 1e-9 and abs(bound - (1 - w[1:-1]).sum() / K) < 1e-9
        print(f"S3 exact: {n} robots, K = {K}: peak {peak:.4g} laps, timetable {cost:.4g} W = lower bound {bound:.4g} W; "
              f"slowed max-consensus at this peak {slowed:.3g} W, ideal max-consensus {(1 - w).sum():.3g} W")


def one_phase():
    """S4 needs two different phases on every inner robot: three robots that all meet at one instant once per lap."""
    v = 0.8
    motions = [(np.array([0.0, 20.0]), np.array([0.0, 20 * v]))] * 3
    peak = staleness(3, [(0, 1, [(0.0, 0.0)]), (1, 2, [(0.0, 0.0)])], motions, 5, 15)[0].max()
    assert abs(peak - 1 / v) < 1e-6
    print(f"S4 without its condition: three robots, all contacts at one phase, common speed {v}: peak {peak:.4g} laps, not n / (2 v) = {1.5 / v:.4g}")


if __name__ == "__main__":
    k, seed = counts(__doc__, 1, 1)
    exact_teams()
    one_phase()
    attack("S3", 4 * k, 3, 100, seed)
    attack("S4", 8 * k, 2, 100, seed)
    attack("S4 beyond its range", 12 * k, 3, 100, seed)
