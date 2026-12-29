"""Timetables of whole laps for a poor radio, as the robots of a row compute them on board (cpp/whole_laps.hpp).

t = timetable(preferred)                 # speeds in laps/min, robots in the order of the row
t.period, t.meetings[e], t.laps[i]       # minutes; times of the meetings of robots e and e + 1; laps per period of robot i
t.staleness, t.deviation                 # promised mean staleness (minutes) at the planned share of lost meetings; deviation in Hz
"""

import ctypes as ct

import numpy as np

from .protocol import OPTIONS, _D, _I, _library, check_speeds, check_whole_laps
from .simulator import Result

_plan = _library.whole_laps_plan
_plan.restype = ct.c_int
_plan.argtypes = [ct.c_int, _D, _D, _D, _D, _D, _D, _D, _I, _D, ct.c_int]

MOST_ROBOTS = 40  # as in cpp/whole_laps.hpp


def timetable(preferred, lo=None, hi=None, left=0.5, right=0.0, common_speed=False, reserve=0.02, **options):
    """left, right: own phase at the contact with the left and the right neighbour (defaults: touching circles in a row).
    options: planned_loss, planned_staleness, search_steps, as in protocol.OPTIONS.  Rows of up to MOST_ROBOTS robots; 40 of them take half a minute."""
    n = len(preferred)
    column = lambda x: np.ascontiguousarray(np.broadcast_to(x, n), float)
    preferred = column(preferred)
    lo, hi = column(0.5 * preferred if lo is None else lo), column(preferred.max() if hi is None else hi)
    left, right = column(left), column(right)
    known = ("planned_loss", "planned_staleness", "search_steps")
    if not set(options) <= set(known):
        raise TypeError(f"options: {known}")
    if not 2 <= n <= MOST_ROBOTS:
        raise ValueError(f"a row of 2 to {MOST_ROBOTS} robots")
    o = {**OPTIONS, **options}
    check_whole_laps(o)
    check_speeds(preferred, lo, hi)
    summary, counts, times = np.zeros(3), np.zeros(n - 1, np.int32), np.zeros(1000 * n)
    values = np.array([2 if common_speed else 1, o["planned_loss"], o["planned_staleness"], reserve, o["search_steps"]], float)
    written = _plan(n, preferred, lo, hi, left, right, values, summary, counts, times, len(times))
    if written == -2:
        raise ValueError("found no timetable that keeps all speed limits")
    if written < 0:
        raise RuntimeError("more meetings than expected")
    meetings = np.split(times[: counts.sum()], np.cumsum(counts)[:-1])
    legs = [_legs(i, preferred[i], meetings, summary[0], (right[i] - left[i]) % 1) for i in range(n)]
    return Result(
        period=summary[0],
        meetings=meetings,
        laps=[round(sum(laps for laps, _ in own)) for own in legs],
        legs=legs,  # of each robot, one after the other: (laps, minutes)
        staleness=summary[1],
        deviation=summary[2] / 60,
    )


def _legs(i, preferred, meetings, period, across):
    """What robot i drives from each of its meetings to the next: the possible number of laps closest to its preferred speed."""
    stops = [(t, side) for side, e in ((0, i - 1), (1, i)) if 0 <= e < len(meetings) for t in meetings[e]]
    stops.sort()
    legs = []
    for k, (t, side) in enumerate(stops):
        after, other = stops[(k + 1) % len(stops)]
        minutes = after - t + (period if k + 1 == len(stops) else 0)
        gap = 1 if side == other else (across if other else 1 - across)
        legs.append((gap + max(0, round(preferred * minutes - gap)), minutes))
    return legs
