"""A row of unit circles with a real radio range: the geometry for the measured tables of S5 and Section 2, and the S5 table.

Neighbouring circles are a gap apart and all robots turn the same way; two robots are in contact while their distance is at
most the radio range.  Phase 0 faces the next circle, phase 1/2 the previous one.  Contacts are found from the positions.

    python circle_world.py [teams of 11 robots, 200; the published numbers have 1000]"""
import numpy as np
from options import counts
from player import periodic, staleness

GAP, RANGE = 0.02, 0.25
PLANNED = 0.98 * RANGE                                             # timetables are planned with a slightly smaller range


def distance2(a, b):
    """Squared distance of a robot at phase a from its next neighbour at phase b."""
    a, b = 2 * np.pi * np.asarray(a), 2 * np.pi * np.asarray(b)
    return (2 + GAP + np.cos(b) - np.cos(a)) ** 2 + (np.sin(b) - np.sin(a)) ** 2


def region(reach, points=1601):
    """The contact region on a fine grid, as offsets of the two phases from 0 and from 1/2."""
    x = np.linspace(-0.2, 0.2, points)
    a, b = np.meshgrid(x, x, indexing="ij")
    inside = distance2(a, b + 0.5) <= reach ** 2
    return a[inside], b[inside]


def windows(_, motions, step=0.002):
    """Like player.windows: all stretches (start, end, i, i + 1) in which neighbours are in range."""
    out = []
    for i, ((ti, si), (tj, sj)) in enumerate(zip(motions, motions[1:])):
        start, end = max(ti[0], tj[0]), min(ti[-1], tj[-1])
        T = np.unique(np.r_[np.linspace(start, end, int((end - start) / step) + 2), ti, tj])
        T = T[(T >= start) & (T <= end)]
        near = lambda t: distance2(np.interp(t, ti, si), np.interp(t, tj, sj)) <= RANGE ** 2
        on = near(T)
        k = np.nonzero(on[1:] != on[:-1])[0]
        a, b, before = T[k], T[k + 1], on[k]
        for _ in range(40):                                        # bisection for all changes at once
            m = 0.5 * (a + b)
            same = near(m) == before
            a, b = np.where(same, m, a), np.where(same, b, m)
        edge = np.r_[[start] * int(on[0]), a, [end] * int(on[-1])]
        out += [(p, q, i, i + 1) for p, q in edge.reshape(-1, 2)]
    return out


def play(motions, G):
    """Peak and time mean of the largest staleness in the team, for motions given over one period G.
    On a chain nobody knows less about a nearer robot than about a farther one behind it, and a robot is in contact with one
    neighbour at a time: the news of the two end robots is enough, and it moves when a contact begins."""
    n = len(motions)
    meet = windows(None, [periodic(t, s, G, 0, 3 * G) for t, s in motions])
    meet = np.array([(a, b, i) for a, b, i, _ in meet if G <= a < 2 * G])
    meet = meet[meet[:, 0].argsort()]
    if len(set(meet[:, 2])) < n - 1:
        return np.inf, np.inf
    right, left = np.full(n, -np.inf), np.full(n, -np.inf)         # date of the news of the left / right end robot
    last, steps = None, 0
    while True:                                                    # until every arrival is exactly one period after the last one
        arrivals = [[], []]
        for a, b, i in meet:
            a, b, i = a + steps * G, b + steps * G, int(i)
            if i == 0:
                right[0] = a
            if i == n - 2:
                left[n - 1] = a
            right[i + 1], left[i] = max(right[i], right[i + 1]), max(left[i], left[i + 1])
            if i == n - 2:
                arrivals[0].append((a, right[n - 1]))
            if i == 0:
                arrivals[1].append((a, left[0]))
                right[1] = b                                       # in contact all the time from a to b
            if i == n - 2:
                left[n - 2] = b
        now = np.concatenate([np.array(x) for x in arrivals])
        if last is not None and np.isfinite(now).all() and np.abs(now - last - G).max() < 1e-9:
            break
        last, steps = now, steps + 1
    ends = []
    for x in arrivals:
        t, date = np.array(x).T
        ends.append((np.r_[t - G, t, t + G], np.r_[date - G, date, date + G]))
    t0 = arrivals[0][0][0]
    cut = np.unique(np.r_[t0, t0 + G, ends[0][0], ends[1][0]])
    cut = cut[(cut >= t0) & (cut <= t0 + G)]
    date = np.min([d[np.searchsorted(t, 0.5 * (cut[1:] + cut[:-1])) - 1] for t, d in ends], 0)
    a, b = cut[:-1] - date, cut[1:] - date
    return b.max(), ((a + b) / 2 * (b - a)).sum() / G


def equal_speed_team(n):
    """Everybody at speed 1, neighbours half a lap apart: always connected, and as fresh as such a chain can be."""
    return [(np.array([0.0, 1.0]), np.array([0.0, 1.0]) + 0.5 * (i % 2)) for i in range(n)]


def wait(t, fraction, w, low):
    """Legal distance (whole laps + fraction, at speeds in [low, 1]) nearest to the preferred one for a time t; nan if none."""
    d = np.arange(int(t) + 2) + (0.0 if fraction % 1 > 1 - 1e-7 else fraction % 1)
    d = d[(d > 1e-9) & (d <= t + 1e-7) & (d >= low * t - 1e-7)]
    return d[np.abs(d - w * t).argmin()] if len(d) else np.nan


def drive(x, y, out, back, G, w, low):
    """Motions over one period and team deviation, given the times x and y at which the rightward and the leftward wave cross
    each edge, and the phase offsets (left robot, right robot) at which they do."""
    n, motions, cost = len(w), [], 0.0
    for i in range(n):
        ev = [(x[i - 1], 0.5 + out[i - 1, 1]), (y[i - 1], 0.5 + back[i - 1, 1])] if i > 0 else []
        ev += [(x[i], out[i, 0]), (y[i], back[i, 0])] if i < n - 1 else []
        ev = sorted(((t + 1e-7) % G, s) for t, s in ev)
        t, s = [ev[0][0]], [ev[0][1]]
        for t2, s2 in ev[1:] + [(ev[0][0] + G, ev[0][1])]:
            if t2 - t[-1] > 1e-6:                                  # otherwise both waves are here at once
                d = wait(t2 - t[-1], s2 - s[-1], w[i], low[i])
                cost += abs(d - w[i] * (t2 - t[-1]))
                t.append(t2)
                s.append(s[-1] + d)
        t[-1] = t[0] + G
        motions.append((np.array(t), np.array(s)))
    return motions, cost / G


# ---- the table of S5 -----------------------------------------------------------------------------------------------
A, B = region(RANGE)
SMALL_A, SMALL_B = region(PLANNED)
RIGHTWARD, LEFTWARD = [(SMALL_A[k], SMALL_B[k]) for k in ((SMALL_A - SMALL_B).argmin(), (SMALL_A - SMALL_B).argmax())]
CENTRE = (np.array(RIGHTWARD) + LEFTWARD) / 2
WIDTH = (LEFTWARD[0] - LEFTWARD[1]) - (RIGHTWARD[0] - RIGHTWARD[1])
LONGEST = max(np.ptp(A[np.abs(A - B - c) < 2e-4]) for c in np.linspace((A - B).min(), (A - B).max(), 81))    # window at equal speeds


def corner_times(n, J, first):
    """The timetable of S5b, blocks of J edges starting `first` edges before the chain: G, crossing times of the two waves,
    and the phase offsets at which each edge is used."""
    corner = lambda e: e % J not in (0, 1, J - 1)
    use = np.array([corner(e + first) for e in range(n - 1)])[:, None]
    out, back = np.where(use, RIGHTWARD, CENTRE), np.where(use, LEFTWARD, CENTRE)
    D = sum(1 - (corner(e) + corner(e + 1)) * WIDTH / 2 for e in range(first))
    x = np.r_[0, np.cumsum(0.5 + out[1:, 0] - out[:-1, 1])]
    y = -D - np.r_[0, np.cumsum(0.5 + back[:-1, 1] - back[1:, 0])]
    G = J - (J - 3) * WIDTH
    return G, x, y, out, back, max(x[-1], y[0] - y[-1]) + G


def corner_waves(w, low, J, first):
    G, x, y, out, back, _ = corner_times(len(w), J, first)
    return *drive(x, y, out, back, G, w, low), G


def freshest(n):
    """All (J, first) with the least planned peak."""
    options = [(corner_times(n, J, first)[-1], J, first) for J in range(3, int(3 * n ** 0.5) + 9) for first in range(min(J, n))]
    least = min(options)[0]
    return [(J, first) for peak, J, first in options if peak < least + 1e-6]


def table(sizes, teams):
    print("S5 table.  Region %.3f laps across the diagonal (%.4f as planned), longest window at equal speeds %.4f laps" % (np.ptp(A - B), WIDTH, LONGEST))
    print("robots  J | floor S1 | best equal-speed peak  its deviation | waves: peak  deviation | equal speed slowed to the waves' peak")
    for n in sizes:
        floor = (n - 2) / 2 + (n - 3) * (A - B).min() - B.max() + A.min() + 1        # S1; the longest fastest lap is 1
        limit = (n - 2 * LONGEST) / 2                                                # S5a
        options, rows = freshest(n)[:12], []
        for seed in range(teams.get(n, 1)):
            w = np.random.default_rng(seed).uniform(0.25, 1, n)
            low = np.minimum(w, 0.2)
            motions, cost, G = min((corner_waves(w, low, *o) for o in options), key=lambda p: p[1])
            if seed == 0:                                          # the peak does not depend on the preferred speeds
                peak, _ = play(motions, G)
                assert floor <= peak
                if n == 11:
                    long = [periodic(t, s, G, 0, 60) for t, s in motions]
                    assert abs(staleness(n, None, long, 40, 40 + G, windows)[0].max() - peak) < 1e-6
            v = limit / peak
            rows.append(((1 - w).sum(), cost, np.abs(max(v, np.median(w)) - w).sum() if v <= 1 else np.nan))
        r = np.array(rows)
        print("%6d %2d | %8.2f | %10.2f %21.1f | %11.2f %10.2f | %s" % (
            n, options[0][0], floor, limit, r[0, 0], peak, r[0, 1], "%.2f" % r[0, 2] if v <= 1 else "impossible"), flush=True)
        if len(r) > 1 and v <= 1:
            q = np.percentile(r[:, 1] / r[:, 2], (5, 50, 95))
            print("         %d teams: waves deviate less in %.0f%%; waves / slowed equal speed %.2f, %.2f, %.2f (5%%, median, 95%%)" % (
                len(r), 100 * (r[:, 1] < r[:, 2]).mean(), *q), flush=True)
    peak, _ = play(equal_speed_team(11), 1.0)
    assert abs(peak - (11 - 2 * LONGEST) / 2) < 1e-3               # S5a is reached
    fresher = [min(corner_times(n, J, f)[-1] for J, f in freshest(n)[:1]) < (n - 2 * LONGEST) / 2 for n in range(40, 81)]
    print("waves fresher than any equal-speed team from %d robots on (as planned)" % (81 - fresher[::-1].index(False)))


if __name__ == "__main__":
    big, = counts(__doc__, 200)                                    # number of teams of 11 robots; 1000 for the published numbers
    table((11, 30, 60, 100, 200, 1000), {11: big, 30: big // 4})
