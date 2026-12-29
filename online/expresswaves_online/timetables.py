"""Centrally timed references for a chain of touching loops that all turn the same way (phase 0 = right contact, .5 = left contact).

Both start in perfect phase with a shared clock and a known team: they show the steady state only.  For planning on general teams use the
planner package `expresswaves`; for robots that must find the timetable themselves use protocol.py.
"""

import numpy as np

from .simulator import Plan


def _laps(preferred, top, m, lo):
    """Whole number of laps to drive in the time of m laps at top speed: as close as possible to the preferred speed."""
    if m == 0:
        return 0
    mean = preferred / top * m
    options = {max(1, int(np.floor(mean))), min(m, int(np.ceil(mean - 1e-12)))}
    return min((abs(k - mean), k) for k in options if lo / top * m - 1e-9 <= k <= m)[1]


def chain_waves(preferred, top, K, offset=0, lo=0.0):
    """One wave each way every K laps.  `offset`: at which lap of the cycle the two waves cross at robot 0."""
    n, lap = len(preferred), 1 / top
    lo = np.broadcast_to(lo, n)
    knots = []
    for i in range(n):
        spare = lambda m: (m, _laps(preferred[i], top, m, lo[i]))
        if i == 0:
            a = offset % K
            legs, t, phase = [spare(a), spare(K - a)], 0.0, 0.0
        elif i == n - 1:
            a = (offset - (n - 2)) % K
            legs, t, phase = [spare(a), spare(K - a)], (n - 2) / 2, 0.5
        else:
            a = (offset - i) % K
            legs, t, phase = [(0.5, 0.5), spare(a), (0.5, 0.5), spare(K - 1 - a)], (i - 1) / 2, 0.5
        own = [(t * lap, phase)]
        for duration, laps in legs:
            if duration > 0:
                t, phase = t + duration, phase + laps
                own.append((t * lap, phase))
        own = np.array(own)
        early = np.ceil(own[0, 0] / (K * lap))
        own[:, 0] -= early * K * lap
        own[:, 1] -= early * (own[-1, 1] - own[0, 1])
        knots.append(own)
    return Plan(knots, period=K * lap)


def deviation(preferred, plan):
    return sum((np.abs(np.diff(k[:, 1]) - w * np.diff(k[:, 0]))).sum() / T for k, w, T in zip(plan.knots, preferred, plan.period))


def best_chain_waves(preferred, top, K, lo=0.0):
    return min((chain_waves(preferred, top, K, a, lo) for a in range(K)), key=lambda plan: deviation(preferred, plan))


def common_speed(n, speed):
    """Everybody at the same speed in ideal phases: the plainest rival, max-consensus slowed to the staleness one is willing to accept."""
    return Plan([[(0, 0.5 * i), (1 / speed, 0.5 * i + 1)] for i in range(n)], period=1 / speed)


def gentlest_common_speed(preferred, least):
    """Least total deviation of a common speed that is at least `least`."""
    return min(np.abs(v - preferred).sum() for v in np.r_[least, preferred[preferred > least]])
