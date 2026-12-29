"""Plays the drives of robots on equal circles and measures how old the news gets.  Needs numpy only and knows nothing of the planner:
it is given breakpoints (time, laps) over one period, the centres of the circles, the radio range and the speed limits.

Contacts are found from the positions: all pairs of circles that can come into range, on a grid of instants plus every
breakpoint of the two robots and every closest approach, then bisection for all changes at once.  While robots are in contact,
directly or through others, they share everything, all the time.  Contacts are the stretches between two changes, so a planned
meeting of zero length at the rim of the region counts, as it must."""
import numpy as np

ROUNDING = 1e-8                    # of the radio range: a planned meeting may lie exactly on the rim


def position(centre, laps):
    return centre + np.stack([np.cos(2 * np.pi * laps), np.sin(2 * np.pi * laps)], -1)


class Drive:
    """One robot's motion over one period, repeated for ever."""

    def __init__(self, t, s, period):
        self.t, self.s, self.period = np.asarray(t, float), np.asarray(s, float), period

    def laps(self, when):
        k = np.floor((when - self.t[0]) / self.period)
        return np.interp(when - k * self.period, self.t, self.s) + k * (self.s[-1] - self.s[0])


def closest(away, T, limit):
    """Instants of closest approach between the instants T, wherever two robots might come into range: contacts may be shorter than a step."""
    d = away(T)
    k = np.flatnonzero((d[:-1] < limit) | (d[1:] < limit))
    lo, hi = T[k], T[k + 1]                                        # no breakpoint inside: the distance falls and then rises, or does only one of the two
    for _ in range(60):
        a, b = lo + 0.382 * (hi - lo), lo + 0.618 * (hi - lo)
        left = away(a) <= away(b)
        lo, hi = np.where(left, lo, a), np.where(left, b, hi)
    return 0.5 * (lo + hi)


def contacts(drives, centres, reach, step):
    """Stretches (start, end, i, j) within one period; a stretch across the end of the period is cut in two.  step: laps between two instants."""
    G, out = drives[0].period, []
    fastest = max((np.diff(d.s) / np.diff(d.t)).max() for d in drives)
    even = np.linspace(0, G, int(np.ceil(G * fastest / step)) + 1)
    for i in range(len(drives)):
        near = np.flatnonzero(np.hypot(*(centres - centres[i]).T) <= 2 + reach)
        for j in near[near > i]:
            a, b = drives[i], drives[j]
            T = np.unique(np.r_[even, a.t % G, b.t % G])
            away = lambda t: np.hypot(*(position(centres[i], a.laps(t)) - position(centres[j], b.laps(t))).T)
            T = np.unique(np.r_[T, closest(away, T, reach + 4 * np.pi * step)])
            on = lambda t: away(t) <= reach * (1 + ROUNDING)
            now = on(T)
            k = np.flatnonzero(now[1:] != now[:-1])
            lo, hi, before = T[k], T[k + 1], now[k]
            for _ in range(45):
                mid = 0.5 * (lo + hi)
                same = on(mid) == before
                lo, hi = np.where(same, mid, lo), np.where(same, hi, mid)
            edge = np.r_[[0.0] * int(now[0]), np.where(before, lo, hi), [G] * int(now[-1])]     # the last / first instant in range
            out += [(p, q, i, int(j)) for p, q in edge.reshape(-1, 2)]
    return out


def groups(links):
    """Which robots are joined, directly or through others: {robot: array of its group}."""
    member = {}
    for i, j in links:
        a, b = member.get(i, {i}), member.get(j, {j})
        if a is not b:
            a = a | b
            for r in a:
                member[r] = a
    done = {id(g): np.array(sorted(g)) for g in member.values()}
    return {r: done[id(g)] for r, g in member.items()}


def staleness(drives, centres, reach, step=0.004, most=400):
    """(peak, time mean) of the largest age of anybody's news about anybody, over one period after everybody has heard of everybody."""
    n, G = len(drives), drives[0].period
    met = contacts(drives, centres, reach, step)
    ev = sorted([(p, 0, i, j) for p, q, i, j in met] + [(q, 1, i, j) for p, q, i, j in met])
    date = np.full((n, n), -np.inf)               # date[r, s]: date of the news robot r has of robot s; inf while they are in contact
    np.fill_diagonal(date, np.inf)
    oldest = np.full(n, -np.inf)                  # smallest entry of every row
    links, joined, measuring, peak, area, last = set(), {}, False, 0.0, 0.0, 0.0
    for turn in range(most):
        start = turn * G
        if not measuring and (oldest > -np.inf).all():
            measuring, last = True, start
        elif measuring:
            low = oldest.min()
            return (max(peak, start - low), (area + (start - last) * (0.5 * (start + last) - low)) / G) if low < np.inf else (peak, area / G)
        k = 0
        while k < len(ev):
            e = k
            while e < len(ev) and ev[e][0] <= ev[k][0] + 1e-10 * G:      # everything that happens at this instant: first contacts begin, then they end
                e += 1
            t = start + ev[k][0]
            if measuring:
                low = oldest.min()
                if low < np.inf:                                        # inf: everybody is in contact with everybody
                    peak, area = max(peak, t - low), area + (t - last) * (0.5 * (t + last) - low)
                last = t
            for kind in (0, 1):
                now = [(i, j) for _, what, i, j in ev[k:e] if what == kind]
                if not now:
                    continue
                old, touched = joined, {r for link in now for r in link}
                links = links | set(now) if kind == 0 else links - set(now)
                joined = groups(links)
                rows = np.unique(np.concatenate([old.get(r, np.array([r])) for r in touched] + [joined.get(r, np.array([r])) for r in touched]))
                for r in rows:                                          # whoever was in contact until now has news of this very instant
                    if r in old:
                        date[r, old[r]] = t
                for g in {int(joined[r][0]): joined[r] for r in rows if r in joined}.values():
                    date[g] = date[g].max(0)
                    date[np.ix_(g, g)] = np.inf
                date[rows, rows] = np.inf
                oldest[rows] = date[rows].min(1)
            k = e
    return np.inf, np.inf


def play(times, laps, period, centres, reach, preferred, lowest, highest, step=0.004):
    """dict(peak, mean, deviation, broken): broken lists broken speed limits and drives that do not repeat."""
    broken, deviation = [], 0.0
    for r, (t, s) in enumerate(zip(times, laps)):
        t, s = np.asarray(t, float), np.asarray(s, float)
        dt, ds = np.diff(t), np.diff(s)
        deviation += np.abs(ds - preferred[r] * dt).sum() / period
        if (dt <= 0).any() or abs(t[-1] - t[0] - period) > 1e-7 * period:
            broken.append("robot %d: breakpoints" % r)
        if abs(s[-1] - s[0] - round(s[-1] - s[0])) > 1e-7 or s[-1] - s[0] < 0.5:
            broken.append("robot %d: not back where it started" % r)
        if (ds > highest[r] * dt + 1e-6).any() or (ds < lowest[r] * dt - 1e-6).any():
            broken.append("robot %d: speed limit" % r)
    if any("breakpoints" in b for b in broken):
        return dict(peak=np.inf, mean=np.inf, deviation=deviation, broken=broken)
    peak, mean = staleness([Drive(t, s, period) for t, s in zip(times, laps)], np.asarray(centres, float), reach, step)
    return dict(peak=peak, mean=mean, deviation=float(deviation), broken=broken)


if __name__ == "__main__":                        # two circles, checked by hand
    circles = np.array([[0.0, 0.0], [2.02, 0.0]])
    r = play([[0.0, 1.0]] * 2, [[0.0, 1.0], [0.5, 1.5]], 1.0, circles, 0.25, [1, 1], [0.5, 0.5], [1, 1])
    window = np.arccos((2.02 ** 2 + 4 - 0.25 ** 2) / (4 * 2.02)) / np.pi      # opposite phases: distance^2 = 2.02^2 + 4 - 4 * 2.02 cos
    print("two circles: news at most %.6f laps old, by hand %.6f; mean %.6f, by hand %.6f" % (r["peak"], 1 - window, r["mean"], (1 - window) ** 2 / 2))
    assert abs(r["peak"] - (1 - window)) < 1e-6 and abs(r["mean"] - (1 - window) ** 2 / 2) < 1e-6 and not r["broken"]
    late = np.arcsin((2.02 - 0.25 * (1 - 1e-7)) / 2) / np.pi                    # the least difference of phases that brings them in range, for an instant
    r = play([[0.0, 1.0]] * 2, [[0.0, 1.0], [late, late + 1]], 1.0, circles, 0.25, [1, 1], [0.5, 0.5], [1, 1])
    print("two circles that only touch the radio range: news at most %.4f laps old, by hand a little below 1" % r["peak"])
    assert 0.999 < r["peak"] < 1
