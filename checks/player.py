"""Plays motions and measures how old the news gets.  It is given positions only, never the plan behind them.

A motion is a pair of arrays (t, s): times and unwrapped phase in laps, constant speed in between.
A contact is (i, j, V): robots i and j can talk while (phase of i, phase of j), modulo whole laps, lies in the convex
polygon V (corners counter-clockwise).  A polygon with one corner is a point contact.
"""
import math
import numpy as np

SAME = 1e-7                       # two passages closer than this are one point meeting
POINT, START, END = 0, 1, 2


def _passages(motion, phase):
    t, s = motion
    laps = np.arange(math.ceil(s[0] - phase - 1e-9), math.floor(s[-1] - phase + 1e-9) + 1)
    return np.interp(laps + phase, s, t)


def _clip(V, p, v, length):
    """Part of [0, length] in which p + t v lies in the polygon, or None."""
    lo, hi = 0.0, length
    for (ax, ay), (bx, by) in zip(V, np.roll(V, -1, 0)):
        nx, ny = ay - by, bx - ax
        c, m = nx * (p[0] - ax) + ny * (p[1] - ay), nx * v[0] + ny * v[1]
        if abs(m) < 1e-14:
            if c < -1e-12:
                return None
        elif m > 0:
            lo = max(lo, -c / m)
        else:
            hi = min(hi, -c / m)
    return (lo, max(lo, hi)) if hi >= lo - 1e-10 else None


def windows(contacts, motions):
    """All stretches (start, end, i, j) in which a pair is in contact, found from the positions."""
    out = []
    for i, j, V in contacts:
        V = np.atleast_2d(np.asarray(V, float))
        if len(V) == 1:
            a, b = _passages(motions[i], V[0, 0]), _passages(motions[j], V[0, 1])
            if len(a) and len(b):
                k = np.searchsorted(b, a)
                gap = np.minimum(np.abs(b[np.minimum(k, len(b) - 1)] - a), np.abs(b[np.maximum(k - 1, 0)] - a))
                out += [(x, x, i, j) for x in a[gap < SAME]]
            continue
        (ti, si), (tj, sj) = motions[i], motions[j]
        T = np.unique(np.r_[ti, tj])
        T = T[(T >= max(ti[0], tj[0])) & (T <= min(ti[-1], tj[-1]))]
        A, B = np.interp(T, ti, si), np.interp(T, tj, sj)
        (x0, y0), (x1, y1) = V.min(0), V.max(0)
        found = []
        for k in range(len(T) - 1):
            dt = T[k + 1] - T[k]
            if dt < 1e-12:
                continue
            v = ((A[k + 1] - A[k]) / dt, (B[k + 1] - B[k]) / dt)
            for a in range(math.floor(A[k] - x1 - 1e-9), math.ceil(A[k + 1] - x0 + 1e-9) + 1):
                for b in range(math.floor(B[k] - y1 - 1e-9), math.ceil(B[k + 1] - y0 + 1e-9) + 1):
                    r = _clip(V, (A[k] - a, B[k] - b), v, dt)
                    if r:
                        found.append([T[k] + r[0], T[k] + r[1]])
        found.sort()
        merged = []
        for a, b in found:
            if merged and a <= merged[-1][1] + 1e-9:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        out += [(a, b, i, j) for a, b in merged]
    return out


def staleness(n, contacts, motions, t0, t1, find=windows):
    """Peak and time-mean staleness in [t0, t1] of what each robot (row) knows about each other robot (column).
    t0 must leave time for the start-up.  With regions, one robot may be in contact with one other at a time.
    `find` may be another function that finds the contacts from the positions, for regions that are not polygons."""
    marks = []
    for a, b, i, j in find(contacts, motions):
        marks += [(a, POINT, i, j)] if b <= a else [(a, START, i, j), (b, END, i, j)]
    marks.sort()
    date = np.full((n, n), -1e18)                 # date[v, u]: date of the news about u that v has
    peak, area, since = np.zeros((n, n)), np.zeros((n, n)), np.full((n, n), float(t0))
    live = np.eye(n, dtype=bool)                  # pairs in contact right now know each other's present

    def settle(v, u, t):                          # account for the time since the last change of date[v, u]
        t, a = min(t, t1), since[v, u]
        age = np.where((t > a) & ~live[v, u], t - date[v, u], 0)
        peak[v, u] = np.maximum(peak[v, u], age)
        area[v, u] += np.where(age > 0, age - 0.5 * (t - a), 0) * np.maximum(t - a, 0)
        since[v, u] = np.maximum(a, t)

    k = 0
    while k < len(marks) and marks[k][0] <= t1:
        t, group = marks[k][0], []
        while k < len(marks) and marks[k][0] <= t + 1e-9:
            group.append(marks[k])
            k += 1
        pairs = {(i, j) for _, _, i, j in group}
        for _ in range(len(pairs)):               # several meetings at one instant: news may cross them all
            for i, j in pairs:
                date[i, i] = date[j, j] = t
                for a, b in ((i, j), (j, i)):
                    u = np.nonzero(date[a] > date[b] + 1e-12)[0]
                    settle(b, u, t)
                    date[b, u] = date[a, u]
        for _, kind, i, j in group:
            v, u = np.array([i, j]), np.array([j, i])
            if kind == START:
                live[v, u] = True
            elif kind == END:
                settle(v, u, t)
                live[v, u] = False
                date[v, u] = t
    settle(*np.indices((n, n)), t1)
    return peak, area / (t1 - t0)


def periodic(t, s, period, start, end):
    """Repeats one period, given by breakpoints t[0..m], s[0..m] with t[m] = t[0] + period, over [start, end]."""
    t, s = np.asarray(t, float), np.asarray(s, float)
    r = np.arange(math.floor((start - t[0]) / period) - 1, math.ceil((end - t[0]) / period) + 2)
    lap = s[-1] - s[0]
    return (np.r_[(t[:-1] + r[:, None] * period).ravel(), t[0] + (r[-1] + 1) * period],
            np.r_[(s[:-1] + r[:, None] * lap).ravel(), s[0] + (r[-1] + 1) * lap])


def deviation(motion, preferred, t0, t1):
    """Time mean of |speed - preferred| over [t0, t1]."""
    t, s = motion
    T = np.unique(np.r_[t[(t > t0) & (t < t1)], t0, t1])
    return float(np.abs(np.diff(np.interp(T, t, s)) - preferred * np.diff(T)).sum() / (t1 - t0))
