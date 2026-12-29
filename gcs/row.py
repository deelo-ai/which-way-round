"""Waves on a row of robots, planned for the whole team by one shortest path through a graph of convex sets.

A courier's path runs through time, from meeting to meeting of one robot.  But a meeting time belongs to two robots.  On a row the path can run
ALONG THE ROBOTS instead: every vertex is a pair of neighbours, every edge is one robot, and every meeting is shared by two edges.

  period     The plan repeats after a time G, which the program chooses.
  meetings   We give each pair one meeting per period for each direction of news.  News that travels to the right always uses the first kind
             ("right"), news that travels to the left the second ("left").  News is never held: a robot that carries it drives straight on to
             its other neighbour.  Where the two waves cross, both use the same contact, one just before the other.
  vertex     x = (G, A, B, D, p, q, P, Q)
                 A, B    how long the news to the right / to the left has been under way between the left end of the row and this pair
                 D       time from the right meeting to the left meeting
                 p, q    phases of the pair's left and right robot at the right meeting, (p, q) in the contact region
                 P, Q    the same at the left meeting
  edge       one robot, driving through its meetings for one period and back to its starting phase.  Its limits on speed are the slope
             constraint of the courier planner.  Whole laps are parallel edges, one for every way to spread them.
  cost       the sum of |ds - w dt| over the drives of all robots.  Divided by G this is the team deviation.
  staleness  G + A and G + B must be at most S at the right end of the row.
  turning    With free directions there is one vertex for every choice of directions of the two robots.

    team = Row.circles(w, low, high)               unit circles in a row; Row.of_loops(...) takes other loops
    r = best(team, S)                              r.deviation, r.bound, r.period, r.times, r.laps, r.turn"""
import itertools
import time
from types import SimpleNamespace
import numpy as np
from common import circle, contact, least_rate, periods, sides
from gcs import Graph

G, A, B, D, p, q, P, Q = range(8)
# How the two meetings of a pair lie: two contacts, or one contact for both, right or left meeting first.
APART, RIGHT_FIRST, LEFT_FIRST = 0, 1, 2


class Row:
    """w, low, high: preferred, lowest and highest lap rates.  left[i], right[i]: phases at which robot i is nearest to its neighbours, on the
    path as given.  polygons[i]: contact region of robots i and i + 1, relative to these phases."""

    def __init__(self, w, low, high, left, right, polygons):
        self.w, self.low, self.high, self.left, self.right = (np.asarray(v, float) for v in (w, low, high, left, right))
        self.n, self.polygons = len(self.w), polygons
        if self.n < 3 or not (0 < self.low).all() or not (self.low <= self.w).all() or not (self.w <= self.high).all():
            raise ValueError("need at least three robots, and 0 < lowest <= preferred <= highest")

    @classmethod
    def of_loops(cls, paths, radius, w, low, high, corners=8):
        """paths[i]: phases -> positions (k, 2).  Only neighbours in the list may meet, each pair in one convex contact region."""
        found = [contact(a, b, radius, corners) for a, b in zip(paths, paths[1:])]
        if None in found:
            raise ValueError("two neighbours never meet")
        return cls(w, low, high, [0.0] + [c[1] for c, _ in found], [c[0] for c, _ in found] + [0.0], [V for _, V in found])

    @classmethod
    def circles(cls, w, low, high, gap=0.02, radius=0.98 * 0.25, corners=8):
        """Unit circles, `gap` apart.  The radius is 98% of a talking range of .25."""
        n = len(w)
        centre, polygon = contact(circle(0, 0), circle(2 + gap, 0), radius, corners)
        return cls(w, low, high, [centre[1]] * n, [centre[0]] * n, [polygon] * (n - 1))

    def across(self, i, turn):
        """Way from the left to the right contact of robot i, in laps along its drive."""
        return (self.right[i] - self.left[i]) * turn % 1.0


def build(team, S, limits, rate=0.0, free=False):
    """The graph for staleness S and periods within `limits`: (graph, source, target).  A path costs deviation in one period - rate * period.
    free: robots may turn either way.  The first one keeps its direction: a plan run backwards in time turns everybody round and changes neither
    speeds nor staleness."""
    n, (g0, g1), g = team.n, limits, Graph()
    turns = [[1]] + [[1, -1] if free else [1]] * (n - 1)
    reach = max(np.abs(V).max() for V in team.polygons)
    # The least time that each wave needs from the left end to pair e, whatever the plan.  This keeps the sets small.
    inner = range(1, n - 1)
    fastest = lambda i, there: max(0, min((team.across(i, t) if there else -team.across(i, t) % 1.0) for t in turns[i]) - 2 * reach) / team.high[i]
    needed = [np.cumsum([0.0] + [fastest(i, there) for i in inner]) for there in (True, False)]

    source, target = g.vertex([g0], [g1]), None
    pairs = []
    for e in range(n - 1):
        together = min(g1, 2 * reach / max(team.low[e], team.low[e + 1]))            # no contact lasts longer
        pairs.append({})
        for l, r in itertools.product(turns[e], turns[e + 1]):
            region = sides(team.polygons[e], l, r)
            rows = [(np.r_[np.zeros(4), a, 0, 0], b) for a, b in region] + [(np.r_[np.zeros(6), a], b) for a, b in region]
            rows += [(np.eye(8)[G] + np.eye(8)[k], S - (need[-1] - need[e])) for k, need in ((A, needed[0]), (B, needed[1]))]
            rows += [(np.eye(8)[D] - np.eye(8)[G], 0.0)]
            for kind, d0, d1 in ((APART, 0, g1), (RIGHT_FIRST, 0, together), (LEFT_FIRST, -together, 0)):
                first = [need[e] for need in needed]
                last = [S - g0 - (need[-1] - need[e]) if e else 0.0 for need in needed]
                if last[0] < first[0] - 1e-9 or last[1] < first[1] - 1e-9:
                    continue
                pairs[e][l, r, kind] = g.vertex([g0, *first, d0] + [-reach] * 4, [g1, *last, d1] + [reach] * 4, rows, info=(e, l, r, kind))
    target = g.vertex([g0], [g1])

    def drive(i, u, v, period, turn, meetings, extra, zero=(), below=()):
        """One edge.  meetings: (time, phase) in the order in which robot i passes them; extra: whole laps added to each drive from one to
        the next, the last of which leads back to the first meeting one period later."""
        back = [(meetings[0][0] + period, meetings[0][1])]
        legs = [(t1 - t0, s1 - s0 + m) for (t0, s0), (t1, s1), m in zip(meetings, meetings[1:] + back, extra)]
        limits = [f for dt, ds in legs for f in (-dt, dt * team.low[i] - ds, ds - dt * team.high[i])]
        g.edge(u, v, zero, [*below, *limits], [ds - dt * team.w[i] for dt, ds in legs], period * -rate if v == target else None,
               SimpleNamespace(robot=i, turn=turn, start=meetings[0], legs=legs))

    def laps(i):
        return range(max(1, int(np.ceil(team.low[i] * g0 - 1e-9))), int(team.high[i] * g1 + 1e-9) + 1)

    # The left end: robot 0 meets robot 1 twice.  Times count from its right meeting.
    for (l, _, kind), v in pairs[0].items():
        (period,), x = g.ends(source, v)
        right, left = (x[D] * 0.0, x[p]), (x[D], x[P])
        for k in laps(0):
            for m in range(k + 1) if kind == APART else [0]:
                drive(0, source, v, x[G], l, [left, right] if kind == LEFT_FIRST else [right, left], [m, k - m], [period - x[G]])
    # Inner robots.  Times count from robot i's right meeting with its left neighbour, phases from its left contact.
    for i in inner:
        for ((_, turn, before), u), ((turn_out, _, here), v) in itertools.product(pairs[i - 1].items(), pairs[i].items()):
            if turn != turn_out:
                continue
            x, y = g.ends(u, v)
            across = team.across(i, turn)
            to_right, to_left = y[A] - x[A], y[B] - x[B]                             # time that robot i carries each wave
            until = x[D] if before == APART else x[D] + x[G]                         # from its right to its left meeting on the left side
            zero, below = [x[G] - y[G], y[D] - until + to_right + to_left], [-to_right, -to_left]
            take = (x[D] * 0.0, x[q])                                                # takes the wave to the right from the left neighbour,
            give = (to_right, y[p] + across)                                         # gives it to the right neighbour,
            fetch = (to_right + y[D], y[P] + across)                                 # fetches the wave to the left there,
            bring = (until, x[Q])                                                    # brings it to the left neighbour
            if before == RIGHT_FIRST:
                bring = (x[D], x[Q])                                                 # (the one fetched a period ago)
            for k in laps(i):
                if before == RIGHT_FIRST and here == LEFT_FIRST:
                    if k == 1:
                        drive(i, u, v, x[G], turn, [take, bring, fetch, give], [0, 0, 0, 1], zero, below)
                elif before == RIGHT_FIRST:
                    drive(i, u, v, x[G], turn, [take, bring, give, fetch], [0, 0, k - 1, 1], zero, below)
                elif here == LEFT_FIRST:
                    drive(i, u, v, x[G], turn, [take, fetch, give, bring], [0, 0, 1, k - 1], zero, below)
                else:
                    for m in range(k):                                               # m free laps on the right side, k - 1 - m on the left
                        drive(i, u, v, x[G], turn, [take, give, fetch, bring], [0, m, 1, k - 1 - m], zero, below)
    # The right end.
    for (_, turn, kind), u in pairs[-1].items():
        x, (period,) = g.ends(u, target)
        right, left = (x[D] * 0.0, x[q]), (x[D], x[Q])
        for k in laps(n - 1):
            for m in range(k + 1) if kind == APART else [0]:
                drive(n - 1, u, target, x[G], turn, [left, right] if kind == LEFT_FIRST else [right, left], [m, k - m], [x[G] - period])
    g.prune(source, target)
    return g, source, target


def read(team, path, points):
    """The timetable behind a path: for every robot the times and the unwrapped phases (along its drive) at which its speed changes.  The last
    entry is the first one a period later."""
    r = SimpleNamespace(period=float(points[0][G]), times=[], laps=[], turn=[])
    for e, x, y in zip(path, points, points[1:]):
        i = e.info.robot
        began = 0.0 if i == 0 else x[A]
        nearest = team.right[0] if i == 0 else team.left[i]
        t, s = [began + e.info.start[0].at(x, y)], [nearest * e.info.turn + e.info.start[1].at(x, y)]
        for dt, ds in e.info.legs:
            if dt.at(x, y) > 1e-9:
                t.append(t[-1] + dt.at(x, y))
                s.append(s[-1] + ds.at(x, y))
        r.times.append(np.array(t))
        r.laps.append(np.array(s))
        r.turn.append(e.info.turn)
    return r


def ranges(team, S):
    """All periods worth a look: no robot does a lap faster than its highest speed allows, and with a period above S no plan of this kind keeps S.
    Cut at 1.5, 2.5, 3.5 ... laps of the fastest robot: good periods are often near whole laps, and with cuts at whole laps rounding did worse in
    our example."""
    lap = 1 / team.high.max()
    return periods(1 / team.high.min(), S, (np.arange(1, S / lap) + 0.5) * lap)


def best(team, S, free=False, rate=None, seconds=60.0, gap=1e-3, log=None):
    """The plan of this kind with the least deviation among those with peak staleness at most S.
    rate: a deviation known to be possible, for example that of the best common speed; if nothing better is found, r.times is None.  Without it
    the search starts from the largest deviation that the speed limits allow, and r.times is None if no plan of this kind keeps S.
    r.bound: no plan of this kind deviates less.  It says nothing about other plans, such as those with more meetings per period.
    seconds: time limit for each graph; there are several per range of periods."""
    begin = time.perf_counter()

    def solve(limits, rate):
        g, s, t = build(team, S, limits, rate, free)
        r = g.solve(s, t, True, seconds)
        if r.path:
            r.plan, r.period = read(team, r.path, r.points), r.points[0][G]
        return r
    rate = float(np.maximum(team.high - team.w, team.w - team.low).sum()) if rate is None else rate
    rate, bound, plan = least_rate(solve, ranges(team, S), rate, gap, log)
    r = plan or SimpleNamespace(period=None, times=None, laps=None, turn=None)
    r.deviation, r.bound, r.seconds = rate, bound, time.perf_counter() - begin
    return r
