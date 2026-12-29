"""Express waves in the Robotarium simulator: synchronise the meetings, not the speeds.

Tested in the official simulator only, not on real robots.

Robots drive fixed closed loops and can talk only when they are within RANGE of each other.  Several ways to keep
the team informed can be run from the same initial state:

  waves      robots hurry only while carrying news and fill every wait with whole laps near their own preferred rate
  max        max-consensus: two robots that meet both take the larger of their two lap rates
  avg        average-consensus: two robots that meet both take the mean of their two lap rates
  max_ideal  the rate max-consensus ends with, granted from the start together with the best phases we found
  slowed     slowed max-consensus: the same with any lower common rate (--rate, in laps per minute)

This file alone is the submission (numpy, matplotlib, rps).  With no arguments it runs CONFIG below, inside the
15 minutes the Robotarium allows.  Command-line options are for local, headless studies only.

Collision safety: every robot stays on its own loop and loops are at least 0.22 m apart, more than the 0.185 m at
which the simulator could report two robots as too close whatever their headings.  A stock barrier certificate with
a tight radius stands behind that and is expected never to act.
"""

import argparse
import numpy as np

CONFIG = dict(
    scenario='chain8',
    method='waves',
    seed=4,
    duration=780.0,
    show=True,
    realtime=True,
    skip_init=False,
    disturb=0,
    log='express_wave_log',
    plan_iters=2500,
    target='avg*1.3',
    rate=0.0,
    quiet=False,
)

RANGE = 0.30  # m, robots at most this far apart exchange everything they know
PLAN_RANGE = 0.275  # m, the planner only counts on meetings at least this close
WHEEL_BASE, WHEEL_TOP = 0.11, 0.20  # m and m/s, from the simulator
WHEEL_CAP = 0.195  # m/s, largest wheel speed we ever command (limit is 0.2)
RATE_SHARE = 0.90  # share of the physically possible lap rate that preferences and plans may use
SLOWEST = 0.5  # no robot may run slower than this share of its preferred rate

# loops: centre x, centre y, half width, half height.  All robots drive counter-clockwise.
SCENARIOS = {
    'fig9': dict(
        loops=[
            (-0.546, -0.102, 0.320, 0.431),
            (0.041, 0.513, 0.273, 0.227),
            (0.525, -0.074, 0.314, 0.286),
            (0.071, -0.682, 0.274, 0.227),
        ],
        edges=[(0, 1), (1, 2), (2, 3), (0, 3)],
    ),
    'chain8': dict(
        loops=[
            (-1.215, 0.63, 0.3, 0.3),
            (-0.395, 0.63, 0.3, 0.3),
            (0.425, 0.63, 0.3, 0.3),
            (1.215, 0.41, 0.3, 0.3),
            (1.215, -0.41, 0.3, 0.3),
            (0.425, -0.63, 0.3, 0.3),
            (-0.395, -0.63, 0.3, 0.3),
            (-1.215, -0.63, 0.3, 0.3),
        ],
        edges=[(i, i + 1) for i in range(7)],
    ),
}

# Best fixed phases found for teams in which everybody drives the same lap rate (code/common_phases.py), and the mean and
# peak age of the oldest news that they give, in laps.
COMMON_PHASES = {
    'chain8': ([0.0, 0.5106, 0.8883, 0.2993, 0.7468, 0.1563, 0.5202, 0.9930], 3.410, 3.908),
    'fig9': ([0.0, 0.4850, 0.9928, 0.5274], 1.035, 1.175),
}


# ---------------------------------------------------------------------------------------------- loops
class Loop:
    """Closed path.  Phase in laps is proportional to the distance rolled by the OUTER wheel, so a constant lap rate
    is a constant outer-wheel speed and the largest lap rate is WHEEL_TOP / span everywhere on the loop."""

    def __init__(s, cx, cy, rx, ry, m=4000):
        t = np.linspace(0, 2 * np.pi, m + 1)
        dx, dy = -rx * np.sin(t), ry * np.cos(t)
        v = np.hypot(dx, dy)
        k = rx * ry / v**3
        w = v * (1 + 0.5 * WHEEL_BASE * k)
        g = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2)] * t[1]
        s.span = g[-1]
        s.length = np.sum((v[1:] + v[:-1]) / 2) * t[1]
        s.m = m
        f = lambda y: np.interp(np.arange(m) / m, g / g[-1], y)
        s.xy = np.c_[f(cx + rx * np.cos(t)), f(cy + ry * np.sin(t))]
        s.curv = f(k)
        s.head = f(np.unwrap(np.arctan2(dy, dx)))

    def at(s, p):
        i = (np.floor(np.asarray(p) * s.m + 0.5).astype(int)) % s.m
        return s.xy[i]

    def project(s, xy, near=None, width=0.12):
        """phase (mod 1) of the closest loop point, searched near a previous phase if one is given"""
        if near is None:
            i = np.arange(s.m)
        else:
            c = int(round((near % 1) * s.m))
            h = int(width * s.m)
            i = np.arange(c - h, c + h + 1) % s.m
        return i[np.argmin(((s.xy[i] - xy) ** 2).sum(1))] / s.m


class World:
    def __init__(s, name):
        S = SCENARIOS[name]
        s.name = name
        s.loops = [Loop(*l) for l in S['loops']]
        s.edges = S['edges']
        s.n = len(s.loops)
        s.span = np.array([l.span for l in s.loops])
        s.top = WHEEL_TOP / s.span
        s.rate_cap = RATE_SHARE * s.top.min()
        s.contact = []
        s.table = []
        s.h = 200
        s.w = 0.25  # distance tables around the closest point of each pair
        for u, v in s.edges:
            A, B = s.loops[u].xy[::10], s.loops[v].xy[::10]
            d = np.hypot(*(A[:, None] - B[None]).transpose(2, 0, 1))
            i, j = np.unravel_index(d.argmin(), d.shape)
            a, b = i / len(A), j / len(B)
            s.contact.append((a, b))
            x = np.linspace(-s.w, s.w, 2 * s.h + 1)
            P, Q = s.loops[u].at(a + x), s.loops[v].at(b + x)
            s.table.append(np.hypot(*(P[:, None] - Q[None]).transpose(2, 0, 1)))
        s.contact = np.array(s.contact)
        s.table = np.array(s.table)

    def draw(s, seed):
        """preferred lap rates and starting phases; starts are kept 0.36 m apart so the arena's own start-up can reach them"""
        r = np.random.default_rng(1000 + seed)
        while True:
            w = s.rate_cap * r.uniform(0.3, 1, s.n)
            if w.max() / w.min() > 1.8:
                break
        while True:
            th = r.random(s.n)
            p = np.array([l.at(a) for l, a in zip(s.loops, th)])
            d = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + 9 * np.eye(s.n)
            if d.min() > 0.36:
                return w, th


# ---------------------------------------------------------------------------------------------- planner
# Interface: a planner returns a Timetable.  Everything after it only reads .points, one (times, phases) pair per robot
# (unwrapped phase in laps, linear in between), and .meetings, a list of (time, robot, robot) for scoring.
class Timetable:
    def __init__(s, points, meetings, **info):
        s.points, s.meetings, s.info = [s.merge(*p) for p in points], meetings, info

    @staticmethod
    def merge(t, phase, shortest=0.01):
        """two meetings within 0.01 s of each other become one corner of the plan (this moves it by less than 2 mm);
        otherwise rounding could tell a robot to stand still for one time step"""
        keep = [0]
        for k in range(1, len(t)):
            if t[k] - t[keep[-1]] > shortest:
                keep.append(k)
        return t[keep], phase[keep]

    def phase(s, t):
        return np.array([np.interp(t, *p) for p in s.points])

    def rate(s, t):
        o = np.empty(len(s.points))
        for i, (T, P) in enumerate(s.points):
            k = min(max(np.searchsorted(T, t, 'right') - 1, 0), len(T) - 2)
            o[i] = (P[k + 1] - P[k]) / (T[k + 1] - T[k])
        return o


def legs(G, t, ph, pref, lo, hi):
    """robot i's cyclic list of meetings -> laps driven on each leg closest to its preferred rate, and rule violation in laps"""
    o = np.argsort(t, 1)
    t = np.take_along_axis(t, o, 1)
    ph = np.take_along_axis(ph, o, 1)
    dt = np.roll(t, -1, 1) - t
    dt[:, -1] += G
    d = (np.roll(ph, -1, 1) - ph) % 1.0
    a, b = np.ceil(lo * dt - d - 1e-9), np.floor(hi * dt - d + 1e-9)
    m = np.clip(np.round(pref * dt - d), a, np.maximum(a, b))
    m = np.maximum(m, 0)
    bad = b < a
    m1 = np.maximum(np.round((lo + hi) / 2 * dt - d), 0)
    m = np.where(bad, m1, m)
    x = d + m
    return (
        o,
        t,
        ph,
        dt,
        x,
        np.maximum(0, np.maximum(x - hi * dt, lo * dt - x)) * (np.maximum(x - hi * dt, lo * dt - x) > 1e-7),
    )


def freshness(n, u, v, G, t, periods):
    """mean and worst system staleness of a periodic list of instantaneous meetings (batch), by message passing"""
    B, E = t.shape
    o = np.argsort(t, 1)
    T = np.take_along_axis(t, o, 1)
    U, V = u[o], v[o]
    L = np.zeros((B, n, n)) - 1e3
    b = np.arange(B)
    eye = np.eye(n, dtype=bool)
    mean = np.zeros(B)
    peak = np.zeros(B)
    prev = None
    M = None
    for q in range(periods + 1):
        for k in range(E):
            now = T[:, k] + q * G
            if q * E + k > 0 and q * E + k > (periods - 1) * E - 1 and M is not None:
                mean += ((now - M) ** 2 - (prev - M) ** 2) / 2
                peak = np.maximum(peak, now - M)
                if q == periods:
                    return mean / G, peak
            a, c = U[:, k], V[:, k]
            L[b, a, a] = now
            L[b, c, c] = now
            m = np.maximum(L[b, a], L[b, c])
            L[b, a] = m
            L[b, c] = m
            if q * E + k >= (periods - 1) * E - 1:
                M = np.where(eye, 1e9, L).min((1, 2))
                prev = now


class Search:
    """Periodic timetables: every pair has a few meetings per period G; unknowns are G, meeting times and the two loop positions
    used.  Batch annealing from constructed start points.  Between meetings each robot takes the whole number of laps closest
    to its preferred rate, inside its limits."""

    def __init__(s, W, pref, sprint=None, lo=None):
        s.W, s.pref = W, pref
        s.hi = np.full(W.n, pref.max() if sprint is None else sprint)
        s.lo = SLOWEST * pref if lo is None else lo
        s.x = [
            (
                ((W.contact[W.edges.index((i, i + 1)), 0] - W.contact[W.edges.index((i - 1, i)), 1]) % 1)
                if (i, i + 1) in W.edges and (i - 1, i) in W.edges
                else None
            )
            for i in range(W.n)
        ]

    def seeds(s, r):
        """start points (per list of pairs): two waves of period K laps on a chain, one common lap on any graph, random"""
        W = s.W
        n = W.n
        P = 1 / s.hi[0]
        out = {}
        if W.name.startswith('chain'):
            e = np.r_[np.arange(n - 1), np.arange(n - 1)]
            S = []
            for K in range(1, 9):
                for a0 in range(K):
                    R = np.r_[0, np.cumsum(s.x[1 : n - 1])]
                    L = np.r_[np.cumsum((1 - np.array(s.x[1 : n - 1], float))[::-1])[::-1], 0] + R[-1] + a0
                    S.append((K * P, np.r_[R, L] * P))
            out[tuple(e)] = S
            f = [np.arange(k, n - 1) for k in range(n - 1)] + [
                np.arange(n - 1, n - 1 + k) for k in range(1, n)
            ]
            s.groups = {
                tuple(e): f
                + [np.arange(0, k) for k in range(1, n - 1)]
                + [np.arange(n - 1 + k, 2 * n - 2) for k in range(1, n - 1)]
            }
        else:
            s.groups = {}
            E = len(W.edges)
            for rep in ([1] * E, [2] * E, [1, 1, 2, 2], [2, 2, 1, 1], [1, 2, 1, 2], [2, 1, 2, 1]):
                e = np.repeat(np.arange(E), rep)
                S = []
                for _ in range(40):
                    G = P * r.uniform(1, 1.8 * max(rep) + 0.6)
                    S.append((G, r.random(len(e)) * G))
                out[tuple(e)] = S
                s.groups[tuple(e)] = [
                    np.flatnonzero([q in p for p in np.array(W.edges)[e]]) for q in range(n)
                ]
        return out

    def score(s, z, e, want):
        W = s.W
        G, t, a, b = z
        t = t % G[:, None]
        u, v = np.array(W.edges)[e].T
        dev = np.zeros(len(G))
        bad = np.zeros(len(G))
        for i in range(W.n):
            j = np.flatnonzero((u == i) | (v == i))
            ph = np.where(u[j] == i, W.contact[e[j], 0] + a[:, j], W.contact[e[j], 1] + b[:, j])
            _, _, _, dt, x, vio = legs(G, t[:, j], ph, s.pref[i], s.lo[i], s.hi[i])
            dev += np.abs(x - s.pref[i] * dt).sum(1)
            bad += vio.sum(1)
        f = lambda q: np.clip(np.round((q / W.w + 1) * W.h).astype(int), 0, 2 * W.h)
        d = W.table[e[None], f(a), f(b)]
        bad += np.maximum(0, d - PLAN_RANGE).sum(1) * 5
        bad += (np.maximum(0, np.abs(a) - W.w) + np.maximum(0, np.abs(b) - W.w)).sum(1)
        mean, peak = freshness(W.n, u, v, G, t, s.periods)
        dev /= G
        over = np.maximum(mean / want[0], peak / want[1]) - 1
        return dev / s.pref.sum() + 8 * np.maximum(0, over) + 12 * bad, dev, mean, peak, bad

    def run(s, want, iters=2500, seed=0, B=96):
        r = np.random.default_rng(seed)
        s.periods = 6 if s.W.n > 4 else 4
        best = None
        for key, S in s.seeds(r).items():
            e = np.array(key)
            E = len(e)
            grp = s.groups[key]
            t0 = np.array([q[1] for q in S])
            G0 = np.array([q[0] for q in S])
            q = np.arange(B) % len(S)
            z = [G0[q].copy(), t0[q].copy(), np.zeros((B, E)), np.zeros((B, E))]
            c = s.score(z, e, want)
            it = iters if len(s.groups) == 1 else iters // len(s.groups)
            b = np.arange(B)
            for k in range(it):
                T = 0.06 * (1 - k / it) ** 2 + 1e-5
                sg = 0.25 * (1 - k / it) + 0.004
                y = [q.copy() for q in z]
                mv = r.random(B)
                P = 1 / s.hi[0]
                g = r.integers(len(grp), size=B)
                step = r.normal(0, sg, B) * P
                one = r.integers(E, size=B)
                m = np.zeros((B, E), bool)
                for l in range(B):
                    m[l, grp[g[l]]] = True
                y[1] += np.where((mv < 0.35)[:, None] & m, step[:, None], 0)
                w = (mv >= 0.35) & (mv < 0.6)
                y[1][b[w], one[w]] += step[w]
                w = mv > 0.5
                y[2][b[w], one[w]] += r.normal(0, 0.3 * sg, w.sum())
                w = (mv > 0.4) & (mv < 0.9)
                y[3][b[w], one[w]] += r.normal(0, 0.3 * sg, w.sum())
                w = mv > 0.9
                f = np.exp(r.normal(0, 0.2 * sg, w.sum()))
                y[0][w] *= f
                y[1][w] *= f[:, None]
                d = s.score(y, e, want)
                ok = r.random(B) < np.exp(np.clip((c[0] - d[0]) / T, -50, 0))
                for p, q in zip(z, y):
                    p[ok] = q[ok]
                for p, q in zip(c, d):
                    p[ok] = q[ok]
                if k % 200 == 199:
                    o = np.argsort(c[0])
                    h = B // 4
                    for p in z:
                        p[o[-h:]] = p[o[:h]]
                    for p in c:
                        p[o[-h:]] = p[o[:h]]
            l = np.argmin(c[0])
            if best is None or c[0][l] < best[0]:
                best = (c[0][l], e, [q[l : l + 1].copy() for q in z], [float(q[l]) for q in c[1:]])
        s.best = best
        return best

    def cycle(s):
        """one period of the best timetable: per robot (times, phases, lap total), and the meetings"""
        _, e, (G, t, a, b), _ = s.best
        W = s.W
        t = t % G[:, None]
        u, v = np.array(W.edges)[e].T
        pts = []
        for i in range(W.n):
            j = np.flatnonzero((u == i) | (v == i))
            ph = np.where(u[j] == i, W.contact[e[j], 0] + a[:, j], W.contact[e[j], 1] + b[:, j])
            o, T, p, dt, x, _ = legs(G, t[:, j], ph, s.pref[i], s.lo[i], s.hi[i])
            pts.append((T[0], p[0, 0] + np.r_[0, np.cumsum(x[0])]))
        return float(G[0]), pts, [(float(q), int(i), int(j)) for q, i, j in zip(t[0], u, v)]


def join(cyc, start, pref, lo, hi, end):
    """from the given starting phases onto the periodic timetable: each robot steers for the first point of its schedule it can
    reach within its limits (at least one fast lap away); the timetable's start is shifted to make this short and gentle
    """
    G, pts, meet = cyc
    best = None
    for shift in np.arange(24) / 24 * G:
        out = []
        cost = 0
        late = 0
        for i, (T, P) in enumerate(pts):
            k = len(T)
            q = np.arange(-1, int(end / G) + 3)
            tt = (T[None] + q[:, None] * G + shift).ravel()
            ph = (P[None, :k] + q[:, None] * (P[k] - P[0])).ravel()
            for j in np.flatnonzero(tt > 0.6 / hi[i]):
                d = (ph[j] - start[i]) % 1
                a, b = np.ceil(lo[i] * tt[j] - d), np.floor(hi[i] * tt[j] - d)
                if b >= a:
                    break
            x = d + np.clip(np.round(pref[i] * tt[j] - d), a, b)
            out.append((np.r_[0, tt[j:]], np.r_[0, x + ph[j:] - ph[j]] + start[i]))
            cost += abs(x - pref[i] * tt[j])
            late = max(late, tt[j])
        c = late + 0.3 * cost / hi.max()
        if best is None or c < best[0]:
            best = (c, shift, out, late)
    _, shift, out, late = best
    m = sorted(
        (t + q * G + shift, i, j)
        for t, i, j in meet
        for q in range(-1, int(end / G) + 2)
        if late <= t + q * G + shift <= end
    )
    return Timetable(out, m, period=G, joined=late)


def common_rate(W, f, seed=0):
    """Simple reference that only sets how fresh the waves are asked to be: one common lap rate f, neighbours on the chain
    passing their closest points together, or the best of 4000 random phase sets on the four loops.  The baselines that
    the waves are compared with use the better COMMON_PHASES."""
    r = np.random.default_rng(seed)
    n = W.n
    T = np.arange(0, 1, 1 / 240.0)
    u, v = np.array(W.edges).T
    if W.name.startswith('chain'):  # neighbours reach their closest points together
        th = np.zeros(n)
        for i, (p, q) in enumerate(W.contact):
            th[i + 1] = q - (p - th[i])
        C = [th % 1]
    else:
        C = list(r.random((4000, n)))
    best = None
    for th in C:
        d = np.array([np.hypot(*(W.loops[a].at(th[a] + T) - W.loops[b].at(th[b] + T)).T) for a, b in W.edges])
        if (d.min(1) > PLAN_RANGE).any():
            continue
        s = staleness_from_contacts(n, u, v, np.tile(d <= PLAN_RANGE, 6), 1 / 240.0)[-480:]
        c = s.mean() + 0.2 * s.max()
        if best is None or c < best[0]:
            best = (c, th, s.mean() / f, s.max() / f)
    return best


def staleness_from_contacts(n, u, v, on, dt):
    """system staleness over time from the contact table on[pair, step]; everybody is informed at the start"""
    L = np.zeros((n, n))
    K = on.shape[1]
    out = np.empty(K)
    off = ~np.eye(n, dtype=bool)
    low = 0.0
    d = np.arange(n)
    anyon = on.any(0)
    for k in range(K):
        now = k * dt
        if anyon[k]:
            j = np.flatnonzero(on[:, k])
            L[d, d] = now
            for _ in range(len(j)):
                for q in j:
                    m = np.maximum(L[u[q]], L[v[q]])
                    L[u[q]] = m
                    L[v[q]] = m
            low = L[off].min()
        out[k] = now - low
    return out


def make_timetable(W, method, pref, start, end, target='avg', iters=2500, quiet=True, rate=0.0):
    """'waves', or a team at one common lap rate with the best phases, as a Timetable"""
    say = (lambda *a: None) if quiet else print
    hi = np.full(W.n, pref.max())
    lo = SLOWEST * pref
    if method in ('max_ideal', 'slowed'):
        f = pref.max() if method == 'max_ideal' else rate / 60
        if not 0 < f <= W.rate_cap:
            raise SystemExit('method slowed needs --rate, in laps per minute, above 0 and at most %.2f' % (60 * W.rate_cap))
        th, m, p = COMMON_PHASES[W.name]
        th, m, p = np.array(th), m / f, p / f
        say('common rate %.4f Hz: staleness mean %.1f s, peak %.1f s' % (f, m, p))
        pts = [(np.array([0.0]), np.array([th[i], th[i] + 1])) for i in range(W.n)]
        meet = []
        for a, b in W.edges:
            t = np.arange(240) / 240
            d = np.hypot(*(W.loops[a].at(th[a] + t) - W.loops[b].at(th[b] + t)).T)
            meet.append((d.argmin() / 240 / f, a, b))
        # a common rate may lie outside a robot's own [lo, hi]; consensus has no such rule, so none is applied here
        TT = join((1 / f, pts, meet), start, pref, np.minimum(lo, 0.5 * f), np.maximum(hi, f), end)
        TT.info.update(mean=m, peak=p, dev=np.abs(f - pref).sum())
        return TT
    if isinstance(target, str):
        k, x = target.split('*') if '*' in target else (target, 1)
        f = dict(avg=pref.mean(), max=pref.max())[k]
        _, _, m, p = common_rate(W, f)
        want = (float(x) * m, float(x) * p)
    else:
        want = target
    s = Search(W, pref)
    s.run(want, iters)
    dev, mean, peak, bad = s.best[3]
    say(
        'wave timetable: period %.1f s, mean staleness %.1f s, peak %.1f s, deviation %.4f Hz, rule violation %.1e'
        % (s.best[2][0][0], mean, peak, dev, bad)
    )
    TT = join(s.cycle(), start, pref, lo, hi, end)
    TT.info.update(mean=mean, peak=peak, dev=dev, bad=bad, want=want)
    return TT


# ---------------------------------------------------------------------------------------------- control
class Tracker:
    """Keeps each robot on its loop and on time.  Steering only looks at the nearest loop point, so a late robot never cuts
    across; lateness is removed along the loop by a slightly higher or lower lap rate within the wheel limit.
    """

    GAIN_TIME, GAIN_SIDE, GAIN_HEAD = 1.2, 60.0, 9.0

    def __init__(s, W, x):
        s.W = W
        s.phase = np.array([l.project(x[:2, i]) for i, l in enumerate(W.loops)])
        s.cap = WHEEL_CAP / W.span

    def locate(s, x):
        """unwrapped phase of every robot from its measured pose"""
        for i, l in enumerate(s.W.loops):
            p = l.project(x[:2, i], s.phase[i], 0.06)
            s.phase[i] += (p - s.phase[i] + 0.5) % 1 - 0.5
        return s.phase.copy()

    def command(s, x, ref, rate, dt):
        """wheel-feasible (v, w) for reference phase ref moving at lap rate `rate`"""
        u = np.zeros((2, s.W.n))
        s.late = ref - s.phase
        s.side = np.empty(s.W.n)
        for i, l in enumerate(s.W.loops):
            f = min(max(rate[i] + s.GAIN_TIME * s.late[i], 0.0), s.cap[i])
            k = int(s.phase[i] % 1 * l.m) % l.m
            kn = int((s.phase[i] + f * dt / 2) % 1 * l.m) % l.m
            c = l.curv[kn]
            h = l.head[k]
            q = x[:2, i] - l.xy[k]
            e = -np.sin(h) * q[0] + np.cos(h) * q[1]
            a = (x[2, i] - l.head[kn] + np.pi) % (2 * np.pi) - np.pi
            v = f * l.span / (1 + 0.5 * WHEEL_BASE * abs(c))
            v *= max(np.cos(a), 0.0)
            w = (
                v * c * np.cos(a) / max(1 - c * e, 0.3)
                - s.GAIN_SIDE * v * e * np.sinc(a / np.pi)
                - s.GAIN_HEAD * max(v, 0.03) * a
            )
            big = (abs(v) + 0.5 * WHEEL_BASE * abs(w)) / WHEEL_CAP
            u[:, i] = np.array([v, w]) / max(big, 1.0)
            s.side[i] = e
        return u


class Guard:
    """Last resort only: the stock barrier certificate on the points the simulator tests, switched on below 0.155 m."""

    def __init__(s, n):
        from rps.utilities.barrier_certificates import create_uni_barrier_certificate

        s.b = create_uni_barrier_certificate(
            barrier_gain=1e5, safety_radius=0.095, projection_distance=0.025, velocity_magnitude_limit=0.2
        )
        s.used = 0

    def __call__(s, u, x):
        c = x[:2] + 0.025 * np.array([np.cos(x[2]), np.sin(x[2])])
        d = np.hypot(*(c[:, :, None] - c[:, None]))
        np.fill_diagonal(d, 9)
        if d.min() > 0.155:
            return u
        s.used += 1
        u = s.b(u, x)
        return u / np.maximum(1, (np.abs(u[0]) + 0.5 * WHEEL_BASE * np.abs(u[1])) / WHEEL_CAP)


class Disturb:
    """Local studies only: pose noise (3 mm, 0.02 rad), wheel speed error (fixed 4 % per wheel plus 3 % per step), 2 steps of delay."""

    def __init__(s, n, seed, on):
        s.on = on
        s.r = np.random.default_rng(5000 + seed)
        s.bias = 1 + s.r.uniform(-0.04, 0.04, (2, n))
        s.q = [np.zeros((2, n))] * 2

    def pose(s, x):
        return x + s.r.normal(0, 1, x.shape) * np.array([[0.003], [0.003], [0.02]]) * s.on

    def drive(s, u):
        if not s.on:
            return u
        s.q.append(u)
        u = s.q.pop(0)
        h = 0.5 * WHEEL_BASE
        z = np.array([u[0] - h * u[1], u[0] + h * u[1]]) * s.bias * (1 + s.r.normal(0, 0.03, u.shape))
        z = np.clip(z, -0.1999, 0.1999)
        return np.array([(z[0] + z[1]) / 2, (z[1] - z[0]) / WHEEL_BASE])


def consensus(method, rate, u, v, near):
    """the IROS paper's rules, applied while two robots are in range: both take the larger, or the mean, of their lap rates"""
    for q in np.flatnonzero(near):
        a, b = u[q], v[q]
        rate[a] = rate[b] = max(rate[a], rate[b]) if method == 'max' else (rate[a] + rate[b]) / 2


# ---------------------------------------------------------------------------------------------- live picture
class Picture:
    """drawn in the simulator window, which the Robotarium projects onto the floor"""

    def __init__(s, r, W, pref):
        ax = r._axes_handle
        s.ax = ax
        s.W = W
        s.pref = pref
        for l in W.loops:
            p = np.r_[l.xy[::40], l.xy[:1]]
            ax.plot(p[:, 0], p[:, 1], color='0.8', lw=3, zorder=0)
        s.link = [ax.plot([], [], color='tab:green', lw=4, zorder=1)[0] for _ in W.edges]
        s.halo = [ax.plot([], [], 'o', ms=34, mfc='none', mew=4, zorder=1)[0] for _ in W.loops]
        y = -0.02 if W.name == 'chain8' else 0.93
        x = -0.45 if W.name == 'chain8' else -1.5
        s.txt = ax.text(x, y, '', fontsize=13, va='center', family='monospace', zorder=5)

    def update(s, x, t, near, age, stale, dev, name):
        import matplotlib

        cm = matplotlib.colormaps['viridis_r']
        for (a, b), l, on in zip(s.W.edges, s.link, near):
            l.set_data(([x[0, a], x[0, b]], [x[1, a], x[1, b]]) if on else ([], []))
        for i, h in enumerate(s.halo):
            h.set_data([x[0, i]], [x[1, i]])
            h.set_color(cm(min(age[i] / 120.0, 1.0)))
        s.txt.set_text(
            '%s  t=%4.0f s\nnews at most %4.0f s old\nrates off by %.3f laps/s' % (name, t, stale, dev)
        )


# ---------------------------------------------------------------------------------------------- scoring, from poses only
def evaluate(W, pref, poses, dt, meetings=(), settle=None):
    """Everything here is computed from the recorded poses (3, robots, steps); the plan enters only as the list of promised meetings.
    Settled figures cover the last 240 s (t >= settle); names ending in _all cover the whole run."""
    X = poses.astype(float)
    n, K = X.shape[1], X.shape[2]
    T = K * dt
    settle = max(T - 240, T / 2) if settle is None else settle
    k0 = int(settle / dt)
    t = np.arange(K) * dt
    P = [(i, j) for i in range(n) for j in range(i + 1, n)]
    u, v = np.array(P).T
    d = np.hypot(*(X[:2, u] - X[:2, v]))
    on = d <= RANGE
    c = X[:2] + 0.025 * np.array([np.cos(X[2]), np.sin(X[2])])
    dc = np.hypot(*(c[:, u] - c[:, v]))
    S = staleness_from_contacts(n, u, v, on, dt)
    ph = np.empty((n, K))
    side = np.empty((n, K))
    for i, l in enumerate(W.loops):
        q = np.empty(K, int)
        for a in range(0, K, 2000):
            z = X[:2, i, a : a + 2000]
            q[a : a + 2000] = ((l.xy[::4, 0, None] - z[0]) ** 2 + (l.xy[::4, 1, None] - z[1]) ** 2).argmin(
                0
            ) * 4
        e = l.xy[q] - X[:2, i].T
        h = l.head[q]
        q = q + (-(np.cos(h) * e[:, 0] + np.sin(h) * e[:, 1])) * l.m / l.span * (
            1 + 0.5 * WHEEL_BASE * l.curv[q]
        )
        ph[i] = np.unwrap(q / l.m, period=1)
        side[i] = np.hypot(*e.T)
    h = max(int(round(0.25 / dt)), 1)
    rate = np.empty_like(ph)
    rate[:, h:-h] = (ph[:, 2 * h :] - ph[:, : -2 * h]) / (2 * h * dt)
    rate[:, :h] = rate[:, h : h + 1]
    rate[:, -h:] = rate[:, -h - 1 : -h]
    dev = np.abs(rate - pref[:, None]).sum(0)
    mean = (ph[:, -1] - ph[:, k0]) / (T - dt - t[k0])
    E = {e: i for i, e in enumerate(P)}
    count = np.array([(np.diff(on[E[e]].astype(int)) == 1).sum() + on[E[e], 0] for e in W.edges])
    hit = 0
    gap = []
    for tm, a, b in meetings:
        k = int(round(tm / dt))
        q = E[min(a, b), max(a, b)]
        if k < K:
            gap.append(d[q, k])
            hit += on[q, max(0, k - int(0.5 / dt)) : k + int(0.5 / dt) + 1].any()
    m = S[k0:]
    drop = np.flatnonzero(np.diff(S) < 0)
    first = (
        float(t[drop[0] + 1]) if len(drop) else np.inf
    )  # first moment every robot has heard of every other
    return dict(
        stale_mean=m.mean(),
        stale_peak=m.max(),
        stale_mean_all=S.mean(),
        first_full=first,
        connected=bool(first < T and m.max() < 239),
        dev_mean=dev[k0:].mean(),
        dev_peak=np.percentile(dev[k0:], 99),
        dev_mean_all=dev.mean(),
        dev_longrun=np.abs(mean - pref).sum(),
        meetings=int(count.sum()),
        meetings_per_pair=count.tolist(),
        stray_contacts=int(sum(on[i].any() for i, e in enumerate(P) if e not in W.edges)),
        promised=len(gap),
        kept=int(hit),
        gap_at_promise=float(max(gap)) if gap else np.nan,
        separation=d.min(),
        separation_sim=dc.min(),
        side_max=side[:, int(5 / dt) :].max(),
        side_rms=np.sqrt((side[:, int(5 / dt) :] ** 2).mean()),
        max_abs_x=np.abs(X[0]).max(),
        max_abs_y=np.abs(X[1]).max(),
    ), dict(t=t, S=S, dev=dev, phase=ph, rate=rate, d=d, on=on, pairs=P)


# ---------------------------------------------------------------------------------------------- run
def run(c):
    try:
        import rps.robotarium as robotarium
    except ModuleNotFoundError as e:
        if e.name != 'rps':
            raise
        raise SystemExit('this needs the official Robotarium simulator; robotarium/README.md says how to install it') from None

    say = (lambda *a: None) if c['quiet'] else print
    W = World(c['scenario'])
    n = W.n
    pref, start = W.draw(c['seed'])
    dt = getattr(robotarium.Robotarium, 'TIME_STEP', 0.033)
    steps = int(c['duration'] / dt)
    u, v = np.array(W.edges).T
    say(
        'scenario %s, method %s, draw %d; preferred laps/min: %s'
        % (W.name, c['method'], c['seed'], (60 * pref).round(2))
    )
    TT = None
    x0 = np.array(
        [
            np.r_[l.at(p), (l.head[int(p * l.m) % l.m] + np.pi) % (2 * np.pi) - np.pi]
            for l, p in zip(W.loops, start)
        ]
    ).T
    # The plan needs only map, preferred rates and starting phases, so it is made before the robots are claimed.
    planned = c['method'] not in ('max', 'avg')
    if planned:
        TT = make_timetable(
            W, c['method'], pref, start, c['duration'] + 60, c['target'], c['plan_iters'], c['quiet'], c['rate']
        )
    if c['skip_init']:  # imitate the arena's start-up tolerance (5 cm, 0.2 rad) without spending time on it
        r = np.random.default_rng(7000 + c['seed'])
        a = r.uniform(0, 2 * np.pi, n)
        q = 0.04 * np.sqrt(r.random(n))
        x0 = x0 + np.array([q * np.cos(a), q * np.sin(a), r.uniform(-0.18, 0.18, n)])
    np.random.seed(c['seed'])
    import random

    random.seed(c['seed'])
    R = robotarium.Robotarium(
        number_of_robots=n,
        show_figure=c['show'],
        initial_conditions=x0,
        sim_in_real_time=c['realtime'],
        skip_initialization=c['skip_init'],
    )
    setup = R._iteration if hasattr(R, '_iteration') else 0
    noise = Disturb(n, c['seed'], c['disturb'])
    guard = Guard(n)
    pic = Picture(R, W, pref) if c['show'] else None
    log = np.empty((3, n, steps), np.float32)
    late = np.empty((n, steps), np.float32)
    rate = pref.copy()
    trk = None
    L = np.zeros((n, n))
    off = ~np.eye(n, dtype=bool)
    for k in range(steps):
        t = k * dt
        x = R.get_poses()
        log[:, :, k] = x
        z = noise.pose(x)
        near = np.hypot(*(z[:2, u] - z[:2, v])) <= RANGE
        if trk is None:
            trk = Tracker(W, z)
            ref = trk.phase.copy()
        trk.locate(z)
        if planned:
            if k == 0:
                base = np.round(start - trk.phase)
            ref = TT.phase(t) - base
            f = TT.rate(t)
        else:
            consensus(c['method'], rate, u, v, near)
            f = rate
            ref = ref + (f * dt if k else 0)
        R.set_velocities(np.arange(n), noise.drive(guard(trk.command(z, ref, f, dt), z)))
        late[:, k] = trk.late
        if pic:  # news book-keeping for the picture only
            L[np.arange(n), np.arange(n)] = t
            for q in np.flatnonzero(near):
                m = np.maximum(L[u[q]], L[v[q]])
                L[u[q]] = L[v[q]] = m
            if k % 10 == 0:
                pic.update(
                    x,
                    t,
                    near,
                    t - np.where(off, L, 1e9).min(1),
                    t - L[off].min(),
                    np.abs(f - pref).sum(),
                    c['method'],
                )
        R.step()
    if not c['quiet']:
        R.debug()
    A, series = evaluate(W, pref, log, dt, TT.meetings if TT else ())
    A.update(
        scenario=W.name,
        method=c['method'],
        seed=c['seed'],
        disturb=c['disturb'],
        duration=c['duration'],
        setup_seconds=setup * dt,
        late_max=float((np.abs(late[:, int(10 / dt) :]) * W.span[:, None]).max()),
        late_rms=float(np.sqrt(((late[:, int(10 / dt) :] * W.span[:, None]) ** 2).mean())),
        guard_steps=guard.used,
        sim_too_close=getattr(R, '_errors', {}).get('robots_too_close', 0),
        sim_outside=getattr(R, '_errors', {}).get('robots_outside_boundaries', 0),
        sim_actuator=getattr(R, '_errors', {}).get('exceeded_actuator_limits', 0),
    )
    if TT:
        A.update(
            {'plan_' + k: (float(q) if np.isscalar(q) else list(map(float, q))) for k, q in TT.info.items()}
        )
    for k in A:
        say('%-18s %s' % (k, A[k]))
    if c['log']:
        np.savez_compressed(
            c['log'],
            poses=log,
            dt=dt,
            pref=pref,
            late=late,
            scenario=W.name,
            method=c['method'],
            seed=c['seed'],
            meetings=np.array(TT.meetings if TT else np.zeros((0, 3))),
            period=TT.info.get('period', 0) if TT else 0,
            points=(
                np.array([(i, a, b) for i, p in enumerate(TT.points) for a, b in zip(*p)])
                if TT
                else np.zeros((0, 3))
            ),
        )
    return A


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = dict(CONFIG)
    p.add_argument('--scenario', choices=list(SCENARIOS))
    p.add_argument('--method', choices=['waves', 'max', 'avg', 'max_ideal', 'slowed'])
    p.add_argument('--rate', type=float, help='common lap rate for method slowed, in laps per minute')
    p.add_argument('--seed', type=int, help='team: preferred lap rates and starting points')
    p.add_argument('--duration', type=float, help='seconds')
    p.add_argument(
        '--target',
        help="staleness the waves must reach, relative to a team at its mean or largest preferred rate: 'avg', 'avg*1.3', 'max*1.5'",
    )
    p.add_argument('--plan-iters', type=int, dest='plan_iters', help='steps of the search for the timetable')
    p.add_argument('--log', help='save positions to this file')
    p.add_argument('--disturb', type=int, choices=[0, 1], help='pose noise, wheel error and delay')
    p.add_argument('--headless', action='store_true', help='no window, as fast as possible')
    p.add_argument(
        '--skip-init',
        action='store_true',
        dest='skip_init',
        help='place robots directly, within the start-up tolerance',
    )
    a = vars(p.parse_args())
    if a.pop('headless'):
        c.update(show=False, realtime=False)
    if not a['skip_init']:
        del a['skip_init']
    c.update({k: q for k, q in a.items() if q is not None})
    run(c)
