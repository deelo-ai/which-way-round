"""S9: how close to optimal the best timetables found are.  For every listed team and staleness limit, s9_certificate.npz holds
a timetable (meeting times) and two sets of prices.  This program
  1. replays the timetable from positions: peak staleness, speed limit, team deviation;
  2. proves, up to floating-point rounding, a lower bound on the deviation of every strategy that never holds a message
     (and, where listed, of every strategy at all): no cell may cost less than the prices it collects.
How the prices were found does not matter for the validity of the bound.  For 11 robots at K = 2, 3 and 4 the column for every strategy
uses the better limits stored in s9_limits.npz; s9_limits.py checks those.

    python s9_certificate.py [largest number of robots, 1000]          needs a C++ compiler"""
import ctypes
import os
import subprocess
import tempfile
import numpy as np
from options import counts
from player import deviation, periodic, windows
from s3_s4_deviation import s3

HERE = os.path.dirname(os.path.abspath(__file__))
TIME, RIGHT_LOW, RIGHT_UP, LEFT_LOW, LEFT_UP, CLUSTER_TIME, CUT, RESTART, BELOW, ABOVE, CUT_WAIT = range(11)
RIGHTWARD, LEFTWARD = -2, -1                                       # slack prices, at the end of the list


def compiled():
    out = os.path.join(tempfile.mkdtemp(), "cells.so")
    subprocess.run([os.environ.get("CXX", "g++"), "-O3", "-march=native", "-shared", "-fPIC", "-o", out, os.path.join(HERE, "s9_cells.cpp")], check=True)
    f = ctypes.CDLL(out).cheapest_cell
    f.restype = ctypes.c_double
    P = ctypes.POINTER(ctypes.c_double)
    return lambda w, h, U, z, hold: f(len(w), w.ctypes.data_as(P), h, U, z.ctypes.data_as(P), int(hold))


def team(n, seed):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
    return w / w.max()


def lower_bound(cheapest, w, K, h, prices, hold):
    """Sum of the time prices plus the two slack prices, after the prices have been made valid."""
    n, U = len(w), round(2 * h * K)
    z = np.zeros(11 * n + 2)
    z[:len(prices) - 2], z[-2:] = prices[:-2], prices[-2:]
    z[CLUSTER_TIME * n:-2] = np.maximum(z[CLUSTER_TIME * n:-2], 0)
    kind = lambda k: z[k * n:(k + 1) * n]
    for k in (RIGHT_LOW, RIGHT_UP, LEFT_LOW, LEFT_UP):             # no cell collects credits of an end robot
        kind(k)[[0, -1]] = 0
    while True:                                                    # the stored numbers are rounded: repair until all is valid
        z[RIGHTWARD] = (kind(RIGHT_LOW) + kind(RIGHT_UP)).sum() / K    # per journey: excess transit + gap to the next one <= K
        z[LEFTWARD] = (kind(LEFT_LOW) + kind(LEFT_UP)).sum() / K
        assert z[-2:].min() >= 0
        if hold:                                                   # what one extra lap has to pay for, see the text of S9
            kind(CLUSTER_TIME)[1:-1] = np.maximum(kind(CLUSTER_TIME), np.maximum(kind(TIME), 0))[1:-1]
            y, cut, again, below, above, wait = (kind(k)[1:-1] for k in range(CLUSTER_TIME, CUT_WAIT + 1))
            credit = np.maximum(kind(RIGHT_LOW) + kind(RIGHT_UP), kind(LEFT_LOW) + kind(LEFT_UP))[1:-1] + y / 2
            pay = z[-2:].min() - y - 2 * np.maximum(credit, 0)
            need = np.max([2 * (cut + again), cut + again + below + above, cut + 2 * again + wait], 0)
            if (need > pay).any():
                share = np.where(need > pay, np.maximum(pay, 0) / np.maximum(need, 1e-300) * (1 - 1e-9), 1)
                for k in range(CUT, CUT_WAIT + 1):
                    kind(k)[1:-1] *= share
                debt = np.maximum(-pay, 0) + 1e-12 * (pay < 0)
                for k in (TIME, CLUSTER_TIME, RIGHT_UP, LEFT_UP):
                    kind(k)[1:-1] -= debt
                kind(CLUSTER_TIME)[1:-1] = np.maximum(kind(CLUSTER_TIME)[1:-1], 0)
                continue
        c = cheapest(w, h, U, z, hold)
        if c >= 0:
            break
        kind(TIME)[:] += 4 * c - 1e-12                             # a cell with a negative balance pays for some time
        kind(CLUSTER_TIME)[1:-1] = np.maximum(kind(CLUSTER_TIME)[1:-1] + 4 * c - 1e-12, 0)
    return kind(TIME).sum() + z[-2:].sum()


def replay(w, edge, time, G, S):
    """Peak staleness and team deviation of the timetable with these meetings, repeated with period G."""
    n, motions = len(w), []
    T = S + 2 * G
    for i in range(n):
        ev = sorted([(t, 0.5) for t in time[edge == i - 1]] + [(t, 0.0) for t in time[edge == i]])
        t, s = [ev[0][0]], [ev[0][1]]
        for (t1, s1), (t2, s2) in zip(ev, ev[1:] + [(ev[0][0] + G, ev[0][1])]):
            if t2 - t1 > 1e-7:                                     # whole laps plus the way between the contacts, nearest to preferred
                laps = np.arange(int(t2 - t1) + 2) + (s2 - s1) % 1
                laps = laps[(laps > 1e-9) & (laps <= t2 - t1 + 1e-7)]
                t.append(t2)
                s.append(s[-1] + laps[np.abs(laps - w[i] * (t2 - t1)).argmin()])
            else:
                assert s1 == s2
        t[-1] = t[0] + G
        motions.append(periodic(t, s, G, 0, T + G))
        assert (np.diff(s) <= np.diff(t) * (1 + 1e-6)).all()
    # On a chain the news of the farther robot is never the fresher one, so the two ends are enough.
    right, left, peak = np.full(n, -np.inf), np.full(n, -np.inf), 0.0
    for t, _, i, j in sorted(windows([(i, i + 1, [(0.0, 0.5)]) for i in range(n - 1)], motions)):
        if t > T + G:
            break
        right[0] = left[n - 1] = t
        if t > T:
            peak = max(peak, t - right[n - 1] if j == n - 1 else 0, t - left[0] if i == 0 else 0)
        right[j], left[i] = max(right[i], right[j]), max(left[i], left[j])
    return peak, sum(deviation(m, v, T, T + G) for m, v in zip(motions, w))


def main(largest):
    cheapest = compiled()
    data, limits = np.load(os.path.join(HERE, "s9_certificate.npz")), np.load(os.path.join(HERE, "s9_limits.npz"))
    print("robots team  K  peak/S*   best found   never holding: bound factor   any strategy: S3   computed  factor")
    table = {}
    for key in sorted((k[1:] for k in data if k[0] == "e"), key=lambda k: [float(x) for x in k.split("_")]):
        n, seed, K = int(key.split("_")[0]), int(key.split("_")[1]), float(key.split("_")[2])
        if n > largest:
            continue
        w, S = team(n, seed), n / 2 + K - 1
        peak, found = replay(w, data["e" + key], data["t" + key], float(data["g" + key]), S)
        assert peak <= S + 1e-5, (key, peak, S)

        def bound(kind, hold):
            return lower_bound(cheapest, w, K, int(data["h" + kind + key]), data[kind + key].astype(float), hold) if kind + key in data else np.nan
        low, by_hand, every = bound("n", 0), s3(np.full(n, 0.5), np.ones(n), w, S), bound("a", 1)
        if n == 11 and K in (2, 3, 4):
            every = np.fmax(every, limits["share%d" % K][seed].sum() / 1e4)
        assert not (by_hand > found or every > found)
        common = np.abs(max(n / (2 * S), np.median(w)) - w).sum()  # best common speed; every wmin is taken to be low enough
        if n < 11:                                                 # here the timetable does hold messages, and beats the bound for not holding
            assert found < low
            print("%6d %4d %4.1f %7.3f %12.4f %20.4f        holding messages: %.0f%% below everything that never holds; best common speed %.4f" % (
                n, seed, K, S / (n / 2), found, low, 100 * (1 - found / low), common), flush=True)
            continue
        assert not low > found
        every = every if every > by_hand else np.nan
        with np.errstate(divide="ignore"):
            factors = found / np.array([low, by_hand, every])
        table.setdefault((n, K), []).append([*factors, *np.array([common, found, by_hand]) / (1 - w).sum()])
        line = "%6d %4d %4.1f %7.3f %12.4f %20.4f %6.3f %18.4f" % (n, seed, K, S / (n / 2), found, low, factors[0], by_hand)
        print(line + ("" if np.isnan(every) else "%11.4f %7.3f" % (every, factors[2])), flush=True)
    print("\nBest found / least possible, range over the teams (inf: no bound).  Never holding a message | any strategy, S3 | any strategy, computed")
    for (n, K), rows in sorted(table.items()):
        a, b, c = np.array(rows).T[:3]
        c = c[~np.isnan(c)]
        print("%6d robots, peak %.3f S*, K = %-4g %.2f-%.2f | %.2f-%.2f | %s" % (n, 1 + 2 * (K - 1) / n, K, a.min(), a.max(), b.min(), b.max(),
              "%.2f-%.2f (%d of %d teams)" % (c.min(), c.max(), len(c), len(a)) if len(c) else "-"))
    print("\nTeam deviation as a fraction of ideal max-consensus, range over the teams.  Best common speed | best found | S3, any strategy")
    for (n, K), rows in sorted(table.items()):
        a, b, c = np.array(rows).T[3:]
        print("%6d robots, peak %.3f S*, K = %-4g %.3f-%.3f | %.3f-%.3f | %.3f-%.3f" % (n, 1 + 2 * (K - 1) / n, K, a.min(), a.max(), b.min(), b.max(), c.min(), c.max()))


if __name__ == "__main__":
    main(*counts(__doc__, 1000))
