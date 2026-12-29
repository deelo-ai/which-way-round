"""Any contact graph, also with loops: meetings, speeds and turning directions of the whole team in one ordinary mixed-integer program.

This is NOT a graph of convex sets.  Where the contact graph has loops, news has a choice of ways, and one path along the robots cannot plan it.
So each pair gets a fixed number of meetings (`meetings`) per period, and yes-no variables choose
  - the order in which every robot passes its meetings, and its whole laps,
  - its turning direction, which mirrors its phases,
  - for every robot and every one of its meetings, a tree of relays that brings the news of that moment to everybody within S.
News dated just after a robot leaves a meeting is the oldest there is, so nothing else needs to be checked.  Conditions that hold only if a
yes-no variable is 1 are written with large constants.  That makes the relaxation useless as a limit, and the program slow beyond a few robots.

    team = circles(2, 2, w, low, high)             a block of circles; Loops.of(paths, ...) takes other loops
    r = freshest(team)                             least peak at one lap per time unit for everybody:  r.peak, r.turn
    r = best(team, S)                              least deviation for peak staleness at most S:  r.deviation, r.period, r.times, r.laps, r.turn"""
import itertools
import time
from types import SimpleNamespace
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix
from common import INF, circle, contact, least_rate, periods, sides

EPS = 1e-4                                       # least time per hand-over: makes "just after" strict and forbids news that runs in circles
APART = 1e-3                                     # least time between two meetings of one pair


class Loops:
    """contacts: (i, j, centre, polygon) for every pair that can meet, see common.contact."""

    def __init__(self, w, low, high, contacts):
        self.w, self.low, self.high = (np.asarray(v, float) for v in (w, low, high))
        self.n, self.contacts = len(self.w), contacts

    @classmethod
    def of(cls, paths, radius, w, low, high, corners=8):
        """paths[i]: phases -> positions (k, 2).  Every pair must meet in one convex contact region or not at all."""
        found = [(i, j, contact(paths[i], paths[j], radius, corners)) for i, j in itertools.combinations(range(len(paths)), 2)]
        return cls(w, low, high, [(i, j, *c) for i, j, c in found if c])


def circles(columns, rows, w, low, high, gap=0.02, radius=0.98 * 0.25, corners=8):
    """Unit circles, `gap` apart, row by row."""
    at = [circle((2 + gap) * (k % columns), (2 + gap) * (k // columns)) for k in range(columns * rows)]
    return Loops.of(at, radius, w, low, high, corners)


# ---- a very small modelling language ----------------------------------------------------------------------------------
class Term:
    """A linear expression.  a <= b and a >= b give a form that must be at most 0."""

    def __init__(self, of, c=0.0):
        self.of, self.c = of, c

    def __add__(self, other):
        if not isinstance(other, Term):
            return Term(self.of, self.c + other)
        of = dict(self.of)
        for k, v in other.of.items():
            of[k] = of.get(k, 0.0) + v
        return Term(of, self.c + other.c)

    def __mul__(self, a):
        return Term({k: v * a for k, v in self.of.items()}, self.c * a)

    def __neg__(self):
        return self * -1.0

    def __sub__(self, other):
        return self + -other

    def __rsub__(self, other):
        return -self + other

    def __le__(self, other):
        return self - other

    def __ge__(self, other):
        return other - self
    __radd__, __rmul__ = __add__, __mul__


class Program:
    def __init__(self):
        self.low, self.high, self.whole, self.rows, self.least = [], [], [], [], []

    def real(self, low, high, whole=0):
        self.low.append(low)
        self.high.append(high)
        self.whole.append(whole)
        return Term({len(self.low) - 1: 1.0})

    def yes(self):
        return self.real(0, 1, 1)

    def need(self, *forms):
        self.rows += forms
        self.least += [-INF] * len(forms)

    def same(self, a, b):
        self.rows.append(a - b)
        self.least.append(0.0)

    def minimise(self, form, seconds, gap):
        n = len(self.low)
        cost = np.zeros(n)
        for k, v in form.of.items():
            cost[k] = v
        at = [(i, k, v) for i, f in enumerate(self.rows) for k, v in f.of.items()]
        i, k, v = zip(*at)
        shift = np.array([f.c for f in self.rows])
        rows = LinearConstraint(csr_matrix((v, (i, k)), (len(self.rows), n)), np.array(self.least) - shift, -shift)
        s = milp(cost, integrality=self.whole, bounds=Bounds(self.low, self.high), constraints=rows,
                 options=dict(time_limit=seconds, mip_rel_gap=gap))
        value = INF if s.x is None else s.fun + form.c
        bound = INF if s.status == 2 else -INF if s.mip_dual_bound is None else s.mip_dual_bound + form.c
        return value, bound, s.x, s.status in (0, 2)


# ---- the program ------------------------------------------------------------------------------------------------------
def solve(team, limits, S=None, rate=0.0, meetings=1, turn=None, seconds=60.0, gap=1e-3, longest_peak=None):
    """limits: range of the period.  Without S the least peak is sought (which must be at most `longest_peak`), else the least
    deviation in one period - rate * period with peak at most S.  turn: 1 or -1 per robot; None lets the program choose."""
    begin, n, (g0, g1), m = time.perf_counter(), team.n, limits, Program()
    fresh = S is None
    top = S if not fresh else longest_peak or n * g1
    period, peak = m.real(g0, g1), m.real(0, top)
    back = [m.real(0, 1, 1) for _ in range(n)]                     # 1: the robot drives its loop the other way
    for i in range(n):                                             # robot 0 keeps its direction: run backwards in time, a plan is as good
        if turn is not None or i == 0:
            m.same(back[i], 0.0 if turn is None or turn[i] > 0 else 1.0)
    large = top + g1 + 0.5                                         # no time below is larger

    # Meetings: from time F to L, with phases (relative to the centre of the contact) at both moments.
    all_, own = [], [[] for _ in range(n)]
    for c, (i, j, centre, polygon) in enumerate(team.contacts):
        case = [(a, b, m.yes()) for a in (0, 1) for b in (0, 1)]                    # the polygon depends on the two directions
        m.same(sum(on for _, _, on in case), 1.0)
        for a, b, on in case:
            m.need(on <= (back[i] if a else 1 - back[i]), on <= (back[j] if b else 1 - back[j]))
        for number in range(meetings):
            M = SimpleNamespace(k=len(all_), c=c, robots=(i, j), F=m.real(0, g1), L=m.real(0, g1 + 0.5), at={})
            m.need(M.F <= period, M.L >= M.F)
            for end in "FL":
                x, y = m.real(-0.5, 0.5), m.real(-0.5, 0.5)
                M.at[i, end], M.at[j, end] = x, y
                for a, b, on in case:
                    m.need(*(x * v[0] + y * v[1] <= most + (1 - on) for v, most in sides(polygon, 1 - 2 * a, 1 - 2 * b)))
            if number:                                             # apart in time; at the same instant, a robot could leave out the drive between
                m.need(M.F >= all_[-1].L + APART)                  # two pairs and split its tour in two
            all_.append(M)
            own[i].append(M)
            own[j].append(M)
    m.same(all_[0].F, 0.0)

    # Robots: every robot drives one closed tour through its meetings.
    deviation, route = Term({}), {}

    def drive(i, dt, ds):
        nonlocal deviation
        m.need(ds >= dt * team.low[i], ds <= dt * team.high[i])
        if not fresh:
            z = m.real(0, INF)
            m.need(z >= ds - dt * team.w[i], z >= dt * team.w[i] - ds)
            deviation = deviation + z
    for i in range(n):
        most = int(team.high[i] * g1 + 1e-9)
        follows, total = {}, Term({})
        for a in own[i]:
            dt, ds, laps, last, wrap = m.real(0, g1), m.real(0, most), m.real(0, most, 1), m.yes(), m.real(0, g1)
            m.need(wrap <= last * g1, wrap <= period, wrap >= period - (1 - last) * g1)                # wrap = period if this drive is the last one
            for b in own[i]:
                if b is a and len(own[i]) > 1:
                    continue
                x = follows[a.k, b.k] = m.yes()
                ca, cb = (team.contacts[M.c][2][M.robots.index(i)] for M in (a, b))
                way = (cb - ca) % 1.0 if a.c != b.c else 0.0
                way = way + back[i] * ((1 - way) % 1.0 - way)
                late = b.F - a.L + wrap - dt
                off = b.at[i, "F"] - a.at[i, "L"] + way + laps - ds
                m.need(late <= (1 - x) * 2 * large, late >= (x - 1) * 2 * large, off <= (1 - x) * (most + 2.0), off >= (x - 1) * (most + 2.0))
            drive(i, dt, ds)
            drive(i, a.L - a.F, a.at[i, "L"] - a.at[i, "F"])
            total = total + dt + a.L - a.F
            route[i, a.k] = dt, ds
        for a in own[i]:
            m.same(sum(x for (k, _), x in follows.items() if k == a.k), 1.0)
            m.same(sum(x for (_, k), x in follows.items() if k == a.k), 1.0)
        m.same(total, period)                                      # one tour, not several

    # News: for robot u and its meeting M, heard[b] is a time by which b has news of u that is dated just after M.
    for u in range(n):
        for M in own[u]:
            heard = {b: M.L if b == u else m.real(0, large) for b in range(n)}
            told = {b: [] for b in range(n) if b != u}
            for X in all_:
                for a, b in (X.robots, X.robots[::-1]):
                    if b == u:
                        continue
                    for k in range(int(np.ceil((top + 0.5) / g0)) + 1):              # a tells b at meeting X, k periods later
                        if a == u and X is M and k != 1:
                            continue
                        x = m.yes()
                        told[b].append(x)
                        m.need(heard[b] >= X.F + period * k - (1 - x) * (k + 1) * g1, heard[b] >= heard[a] + EPS - (1 - x) * (large + EPS),
                               heard[a] + EPS <= X.L + period * k + (1 - x) * (large + EPS))
            for b, x in told.items():
                m.same(sum(x), 1.0)
                m.need(heard[b] <= M.L + (peak if fresh else S))

    r = SimpleNamespace()
    r.value, r.bound, z, r.finished = m.minimise(peak if fresh else deviation - period * rate, seconds, gap)
    r.seconds = time.perf_counter() - begin
    if z is None:
        return r
    val = lambda f: sum(v * z[k] for k, v in f.of.items()) + f.c
    r.period = val(period)
    r.plan = SimpleNamespace(period=r.period, times=[], laps=[], turn=[1 - 2 * round(val(b)) for b in back])
    for i in range(n):
        order = sorted(own[i], key=lambda M: val(M.F))
        M = order[0]
        t, s = [val(M.F)], [team.contacts[M.c][2][M.robots.index(i)] * r.plan.turn[i] + val(M.at[i, "F"])]
        for M in order:
            dt, ds = route[i, M.k]
            for step, way in ((M.L - M.F, M.at[i, "L"] - M.at[i, "F"]), (dt, ds)):
                if val(step) > 1e-7:
                    t.append(t[-1] + val(step))
                    s.append(s[-1] + val(way))
        r.plan.times.append(np.array(t))
        r.plan.laps.append(np.array(s))
    return r


def freshest(team, turn=None, seconds=120.0, longest_peak=None):
    """The least peak if everybody drives one lap per time unit and each pair meets once per lap."""
    still = Loops(np.ones(team.n), np.ones(team.n), np.ones(team.n), team.contacts)
    r = solve(still, (1.0, 1.0), turn=turn, seconds=seconds, longest_peak=longest_peak)
    r.peak, r.turn = r.value, r.plan.turn if hasattr(r, "plan") else None
    return r


def best(team, S, rate=None, meetings=1, turn=None, seconds=60.0, gap=1e-3, longest=1.25, width=0.25, log=None):
    """The plan of this kind with the least deviation.  On loops the period may be LONGER than S: with opposite turns on a 2 x 2 block and one
    lap per period the peak is .85 periods.  We try periods up to longest * S.  (Beyond S times the number of meetings per period of the
    robot that has fewest there is nothing to find, apart from the short time that robots stay in contact.)
    rate: as in row.best; r.bound: a limit for plans of this kind with the periods tried."""
    begin, lap = time.perf_counter(), 1 / team.high.max()
    rate = float(np.maximum(team.high - team.w, team.w - team.low).sum()) if rate is None else rate
    ranges = periods(1 / team.high.min(), longest * S, np.arange(1, longest * S / lap, width) * lap)
    rate, bound, plan = least_rate(lambda limits, rate: solve(team, limits, S, rate, meetings, turn, seconds), ranges, rate, gap, log)
    r = plan or SimpleNamespace(period=None, times=None, laps=None, turn=None)
    r.deviation, r.bound, r.seconds = rate, bound, time.perf_counter() - begin
    return r
