"""S9: a limit on the team deviation of every strategy, for rows of 11 robots with point contacts.

Certified numerically, confirmed by a second program.  This is that second program, written afresh: the prices in s9_limits.npz
were found by another one, which is not included.  How they were found does not matter, any prices give a valid limit.

Every meeting has a price that depends on how old the news of the two end robots is before and after it, in the hands of the two
partners.  One partner pays it, the other receives it, so over the whole team the prices cancel.  Each robot is then looked at
alone: whatever it does, deviation plus prices cost it in the long run at least its stored share.  The shares add up to the limit.
Times are counted in whole steps of 1/8 lap; the argument why this loses nothing is in STATEMENTS.md, S9.  Prices and shares are
whole numbers, costs are rounded down to whole numbers, and all comparisons are made with whole numbers.

For every team the file also holds the best timetable found.  It is replayed from positions and set against the limit.

    python s9_limits.py [teams, 40]          needs a C++ compiler"""
import ctypes
import os
import subprocess
import tempfile
import numpy as np
from options import counts
from s3_s4_deviation import s3
from s9_certificate import replay, team

HERE = os.path.dirname(os.path.abspath(__file__))
N_ROBOTS, STEPS = 11, 8                                            # steps per lap at top speed
UNIT = 10 ** 10                                                    # whole numbers count 1/UNIT laps
PRICE = UNIT // 10 ** 4                                            # stored prices are multiples of 1e-4 laps
NEVER = 1 << 60


def compiled():
    out = os.path.join(tempfile.mkdtemp(), "limits.so")
    subprocess.run([os.environ.get("CXX", "g++"), "-O3", "-march=native", "-shared", "-fPIC", "-o", out, os.path.join(HERE, "s9_limits.cpp")], check=True)
    f = ctypes.CDLL(out).no_cheaper_motion
    whole = np.ctypeslib.ndpointer(np.int64, flags="C")
    f.argtypes = [ctypes.c_int, whole, whole, np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int64, ctypes.c_int]
    return f


def between(knots, last):
    """Weights that turn values at every knots-th step into values at the steps 0..last, on straight lines."""
    a = np.arange(last + 1)
    W = np.zeros((last + 1, last // knots + 2))
    W[a, a // knots] = 1 - a % knots / knots
    W[a, a // knots + 1] += a % knots / knots
    return W


def price_tables(p, S):
    """The price of a meeting at each contact: before[R, L] - after[R', L'] + right[R, R'] + left[L, L'].  R and L are the ages of the
    news of the left and of the right end robot in the hands of the partner who is told, R' and L' those after the meeting."""
    fine, coarse, age = between(3, S), between(4, S), np.arange(S + 1) / STEPS
    out = []
    for e in range(N_ROBOTS - 1):
        r, l = 1e-4 * fine @ p["R"][e] - 0.1 * age ** 2, 1e-4 * fine @ p["L"][e] + 0.1 * age ** 2
        t = [1e-4 * coarse @ p[k][e] @ coarse.T for k in ("F", "H", "QR", "QL")]
        t[0], t[1] = t[0] + r[:, None] + l, t[1] + r[:, None] + l
        for q in t[2:]:
            np.fill_diagonal(q, 0)
        out.append([np.ascontiguousarray(np.round(x * UNIT).astype(np.int64)) for x in t])       # rounding is harmless: both partners use the same table
    return out


def drives(w, tilt, S):
    """Cost of driving N or N + 1/2 laps in t steps, [side][has news for the other side][crosses][t], rounded down.  On the straight lines
    between whole steps the cost never exceeds the true |distance - w time|; next to the kink a tilted line is used, slope `tilt`."""
    t = np.arange(S + 1) / STEPS
    out = np.full((2, 2, 2, S + 1), NEVER, np.int64)
    for side, news, cross in np.ndindex(2, 2, 2):
        for N in range(S // STEPS + 1):
            d = N + cross / 2
            if d == 0:
                continue
            u = d - w * t
            slope = tilt[side, news, cross, N] / 1e4 if N < tilt.shape[3] else 0.0
            assert abs(slope) <= 1
            cost, legal = np.where(np.abs(u) < w / STEPS, -slope * u, np.abs(u)), t >= d         # nobody is faster than one lap per lap time
            at = np.r_[t[legal], d / w]
            at = at[at <= t[-1]]
            assert (np.interp(at, t[legal], cost[legal]) <= np.abs(d - w * at) + 1e-12).all()
            whole = np.floor(cost * UNIT).astype(np.int64) - 1
            out[side, news, cross] = np.where(legal, np.minimum(out[side, news, cross], whole), out[side, news, cross])
    return out


def end_robot(drive, before, after, arrives, leaves, sign, low, S, share):
    """The same test for an end robot.  It hands over its own news, aged 0; the state is the age a of the other end's news it holds."""
    ages, V = np.arange(low, S + 1), np.zeros(S + 1 - low, np.int64)
    # step[a, a'] = cheapest way from a to a': wait dt, meet with age a + dt, leave with a' <= a + dt
    step = np.full((len(ages), len(ages)), NEVER, np.int64)
    for i, a in enumerate(ages):
        for dt in range(1, S - a + 1):
            if drive[dt] < NEVER:
                to = ages[ages <= a + dt]
                step[i, :len(to)] = np.minimum(step[i, :len(to)], drive[dt] - share * dt + sign * (before[a + dt, dt] + leaves[dt, 0] + arrives[a + dt, to] - after[to, 0]))
    for _ in range(1000):
        new = np.minimum(V, (step + V).min(1))
        if (new == V).all():
            return True
        V = new
    return False


def holds(test, w, K, p, shares):
    """True if no motion of any robot costs less than its share."""
    n, S = N_ROBOTS, round(STEPS * allowed(K))
    tables = price_tables(p, S)
    half = STEPS // 2                                              # a fresh message needs half a lap over every robot on its way
    right = [(half * (e - 1), S - half * (n - 1 - e)) for e in range(1, n)]     # possible ages of the left end's news at contact e
    left = [(half * (n - 1 - e), S - half * (e - 1)) for e in range(1, n)]
    for i in range(n):
        drive, share = drives(w[i], p["K"][i], S), int(shares[i]) * PRICE // STEPS
        if i == 0:                                                 # meets only on its right
            b, a, r, l = tables[0]
            ok = end_robot(drive[1, 1, 0], b.T, a.T, l, r, -1, left[0][0], S, share)
        elif i == n - 1:
            b, a, r, l = tables[-1]
            ok = end_robot(drive[0, 1, 0], b, a, r, l, 1, right[-1][0], S, share)
        else:
            (b, a, r, l), (B, A, R, L) = tables[i - 1], tables[i]
            both = np.ascontiguousarray(np.stack([b, a, r, l, B.T, A.T, L, R]))
            window = np.array([*right[i - 1], *left[i - 1], *left[i], *right[i]], np.int32)
            ok = test(S + 1, drive, both, window, share, 1000) > 0
        if not ok:
            return False
    return True


def allowed(K):
    return N_ROBOTS / 2 + K - 1                                    # staleness allowed, in laps at top speed


def main(teams):
    test, data = compiled(), np.load(os.path.join(HERE, "s9_limits.npz"))
    print("Rows of 11, point contacts, nobody faster than the fastest preferred speed.  Deviations as a share of ideal max-consensus")
    for K in (2, 3, 4):
        p, rows = {k: data[k + str(K)] for k in ("R", "L", "F", "H", "QR", "QL", "K", "share")}, []
        for s in range(min(teams, len(p["share"]))):
            w, S = team(N_ROBOTS, s), allowed(K)
            assert holds(test, w, K, {k: p[k][s] for k in p}, p["share"][s]), (K, s)
            limit, ideal = p["share"][s].sum() / 1e4, (1 - w).sum()     # a limit may come out below S3, which is never negative
            key = "%d_%d" % (K, s)
            peak, plan = replay(w, data["e" + key], data["t" + key], float(data["g" + key]), S)
            assert peak <= S + 1e-5 and plan >= limit
            common = np.abs(max(N_ROBOTS / 2 / S, np.median(w)) - w).sum()
            hand = s3(np.full(N_ROBOTS, 0.5), np.ones(N_ROBOTS), w, S)
            rows.append(np.array([max(limit, hand), hand, min(plan, common), common]) / ideal)
        limit, hand, plan, common = np.array(rows).T
        with np.errstate(divide="ignore"):
            factor = plan / limit                                  # infinite where nothing better than zero is known
        saved, saved_common = (1 - plan) / (1 - limit), (1 - common) / (1 - limit)
        print("\npeak %.2f S* (K = %d), %d teams, all limits confirmed" % (allowed(K) / (N_ROBOTS / 2), K, len(rows)))
        print("  limit, the better of this one and S3: median %.3f (%.3f to %.3f), better than S3 (median %.3f) in %d teams" % (np.median(limit), limit.min(), limit.max(), np.median(hand), (limit > hand).sum()))
        print("  best plan: median %.3f, plan / limit %.2f; best common speed: median %.3f; plan at least 1%% below it in %d teams"
              % (np.median(plan), np.median(factor), np.median(common), (plan < 0.99 * common).sum()))
        print("  share of the largest possible saving, at least: plans median %.3f, worst %.3f; common speed median %.3f" % (np.median(saved), saved.min(), np.median(saved_common)))
        if len(rows) >= 3:
            print("  teams 0 to 2, plan / limit: " + ", ".join("%.2f" % x for x in factor[:3]))


if __name__ == "__main__":
    main(*counts(__doc__, 40))
