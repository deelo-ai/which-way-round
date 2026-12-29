"""Four robots on four loops: turn two opposite robots round, and the news gets fresher at the same speeds.

Tested in the official Robotarium simulator only, not on real robots.

Robots drive for ever on fixed closed loops and exchange all their news whenever two of them are within RANGE.  The loops
are ellipses fitted to the photograph in Fig. 9 of J. Cha and D. A. Shell, IROS 2026; they are not the authors' data.
"same" lets all robots circle anticlockwise, "turned" lets robots 2 and 4 circle clockwise.  Each side has its own table of
agreed places on the loops, the best we found for it; the gain depends on them.  Nothing else differs: same loops, same
starting points, same preferred lap rates, same controller, same noise.

  python four_loops.py                      one team in the simulator window, in real time.  This file alone, called like
                                            this, is what one would upload to the Robotarium; CONFIG below picks the run
  python four_loops.py compare --seed 3     the same team with both directions, no window, noise on; 20 seconds
  python four_loops.py run --directions same --method published --seed 3 --disturb 1 --headless --skip-init
  python four_loops.py places --reach 0.28  agreed places for other loops (edit MAPS) or another talking range; 10 seconds
  python four_loops.py study [part ...]     all runs behind the tables, about 45 minutes on one core: four_loops.csv,
                                            and the positions in runs/four_loops
  python four_loops.py table                the tables, from four_loops.csv; if the positions are there, also a second
                                            opinion on every run by code/recheck.py

Methods.  All end at the fastest preferred lap rate, so in the end all deviate equally from the preferred rates.
  given       everybody has the common lap rate from the start and moves to its agreed place in the first laps
  published   max-consensus as published: two robots that meet both take the larger lap rate; places are left to chance
  kept        the same rule, but a robot that takes over a lap rate also takes its agreed place relative to the robot it
              met.  It needs nothing but the table of agreed places

Controllers.  "path" steers to the nearest point of the loop and makes up lateness along it; "point" chases a point that
moves along the loop.  They also differ in what a steady lap rate means: a steady outer wheel, or a steady ground speed.
"""

import argparse
import contextlib
import csv
import io
import itertools
import json
import os
import sys

import numpy as np

CONFIG = dict(
    map='fig9',
    directions='turned',
    method='given',
    controller='path',
    seed=0,  # draws the preferred lap rates and the starting points
    duration=780.0,
    disturb=0,
    barrier='emergency',
    gap=0.22,  # m, between the loops of the map 'square'
    redraw=0,  # above 0: the loops are drawn a little differently
    place_error=0.0,  # laps, every place is wrong by up to this much
    show=True,
    realtime=True,
    skip_init=False,
    log='four_loops_log',
)

RANGE = 0.30  # m, robots at most this far apart exchange everything they know
AXLE, WHEEL_TOP = 0.11, 0.20  # m and m/s, from the simulator
WHEEL_CAP = 0.195  # m/s, largest wheel speed we ever command
RATE_SHARE = 0.90  # preferred lap rates are at most this share of what the longest loop allows
SLOWEST = 0.5  # on its way to its place a robot does at least this share of its lap rate
SETTLED = 240.0  # s, results are taken over the end of the run
HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, 'runs', 'four_loops')
TABLE = os.path.join(HERE, 'four_loops.csv')


def block(k, m, gap, r=0.30):
    """k x m circles, row by row from the upper left"""
    step = 2 * r + gap
    return [((i - (k - 1) / 2) * step, ((m - 1) / 2 - j) * step, r, r) for j in range(m) for i in range(k)]


# Loops: centre x, centre y, half width, half height in metres.  pairs: loops that come into range.  turn: the side "turned".
# places: agreed phases, in laps from the rightmost point of the loop in the robot's own direction, for each direction and
# controller.  They come from trying all phases on a grid and moving to the middle of the good region (command "places").
MAPS = {
    'fig9': dict(
        loops=[
            (-0.546, -0.102, 0.320, 0.431),
            (0.041, 0.513, 0.273, 0.227),
            (0.525, -0.074, 0.314, 0.286),
            (0.071, -0.682, 0.274, 0.227),
        ],
        pairs=[(0, 1), (1, 2), (2, 3), (0, 3)],
        turn=[1, -1, 1, -1],
        places={
            'path': dict(same=[0, 0.4844, 0.0079, 0.5304], turned=[0, 0.2468, 0.4959, 0.7194]),
            'point': dict(same=[0, 0.4833, 0, 0.5167], turned=[0, 0.2667, 0.5, 0.7167]),
        },
    ),
    'square': dict(
        loops=block(2, 2, 0.22),
        pairs=[(0, 1), (2, 3), (0, 2), (1, 3)],
        turn=[1, -1, -1, 1],
        places={'path': dict(same=[0, 0.5, 0.5, 0], turned=[0, 0.5, 0, 0.5])},
    ),
    'block': dict(
        loops=block(4, 2, 0.22),
        pairs=[(0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (6, 7), (0, 4), (1, 5), (2, 6), (3, 7)],
        turn=[1, -1, 1, -1, -1, 1, -1, 1],
        places={
            'path': dict(
                same=[0.8631, 0.2166, 0.6583, 0.0142, 0.5085, 0.1398, 0.7297, 0.3739], turned=[0, 0.5, 0, 0.5, 0, 0.5, 0, 0.5]
            )
        },
    ),
}


# ---------------------------------------------------------------------------------------------- loops and teams
class Loop:
    """An ellipse as a table over one lap.  Phase grows in the robot's own direction, evenly with the distance rolled by the
    outer wheel (steady='wheel') or with the distance driven by the robot's centre (steady='ground')."""

    def __init__(self, cx, cy, rx, ry, turn=1, steady='wheel', m=4000):
        a = np.linspace(0, 2 * np.pi, m + 1)
        speed = np.hypot(rx * np.sin(a), ry * np.cos(a))
        curve = rx * ry / speed**3
        rolled = speed * (1 + AXLE / 2 * curve)
        even = rolled if steady == 'wheel' else speed
        along = np.r_[0, np.cumsum((even[1:] + even[:-1]) / 2)] * a[1]
        self.m, self.turn, self.span = m, turn, along[-1]
        self.rolled = ((rolled[1:] + rolled[:-1]) / 2).sum() * a[1]  # m that the outer wheel rolls in one lap

        def table(y):
            return np.interp(np.arange(m) / m, along / along[-1], y)

        order = np.arange(m) if turn > 0 else -np.arange(m) % m
        self.xy = np.c_[table(cx + rx * np.cos(a)), table(cy + ry * np.sin(a))][order]
        self.head = table(np.unwrap(np.arctan2(ry * np.cos(a), -rx * np.sin(a))))[order] + (0 if turn > 0 else np.pi)
        self.curve = turn * table(curve)[order]

    def index(self, phase):
        return np.floor(np.asarray(phase) * self.m + 0.5).astype(int) % self.m

    def project(self, xy, near=None, width=0.06):
        """phase of the closest point of the loop, looked for near a previous phase if one is given"""
        if near is None:
            i = np.arange(self.m)
        else:
            reach = int(width * self.m)
            i = (int(round(near % 1 * self.m)) + np.arange(-reach, reach + 1)) % self.m
        return i[np.argmin(((self.xy[i] - xy) ** 2).sum(1))] / self.m


def gaps(ellipses, pairs):
    """smallest distance between the loops of each pair"""
    xy = [Loop(*e, m=500).xy for e in ellipses]
    return [np.hypot(*(xy[i][:, None] - xy[j][None]).transpose(2, 0, 1)).min() for i, j in pairs]


def redrawn(ellipses, pairs, number):
    """The loops drawn a little differently: centres moved by up to 4 cm, half axes changed by up to 10 %."""
    r = np.random.default_rng(300 + number)
    while True:
        new = [
            (x + r.uniform(-0.04, 0.04), y + r.uniform(-0.04, 0.04), a * r.uniform(0.9, 1.1), b * r.uniform(0.9, 1.1))
            for x, y, a, b in ellipses
        ]
        inside = all(abs(x) + a < 1.5 and abs(y) + b < 0.94 for x, y, a, b in new)
        if inside and all(0.185 <= g <= 0.27 for g in gaps(new, pairs)):  # apart by a safe gap, and still in range
            return new


class World:
    def __init__(self, c):
        layout = MAPS[c['map']]
        self.pairs = layout['pairs']
        self.ellipses = block(2, 2, c['gap']) if c['map'] == 'square' else layout['loops']
        if c['redraw']:
            self.ellipses = redrawn(self.ellipses, self.pairs, c['redraw'])
        self.n = len(self.ellipses)
        self.turn = layout['turn'] if c['directions'] == 'turned' else [1] * self.n
        steady = 'wheel' if c['controller'] == 'path' else 'ground'
        self.loops = [Loop(*e, turn=t, steady=steady) for e, t in zip(self.ellipses, self.turn)]
        self.span = np.array([p.span for p in self.loops])
        self.rolled = np.array([p.rolled for p in self.loops])
        if c['controller'] not in layout['places']:
            sys.exit('no agreed places for the map "%s" and the controller "%s" in MAPS; see the command places' % (c['map'], c['controller']))
        self.place = np.array(layout['places'][c['controller']][c['directions']], float)
        self.rate_cap = RATE_SHARE * WHEEL_TOP / self.rolled.max()

    def draw(self, seed):
        """Preferred lap rates and starting phases.  Both directions get the same starting points."""
        r = np.random.default_rng(1000 + seed)
        while True:
            pref = self.rate_cap * r.uniform(0.3, 1, self.n)
            if pref.max() / pref.min() > 1.8:
                break
        while True:
            q = r.random(self.n)
            p = np.array([loop.xy[loop.index(a * loop.turn)] for loop, a in zip(self.loops, q)])
            if (np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + 9 * np.eye(self.n)).min() > 0.36:
                return pref, q * self.turn % 1

    def poses(self, phase):
        at = [loop.index(p) for loop, p in zip(self.loops, phase)]
        head = [(loop.head[i] + np.pi) % (2 * np.pi) - np.pi for loop, i in zip(self.loops, at)]
        return np.c_[[loop.xy[i] for loop, i in zip(self.loops, at)], head].T


# ---------------------------------------------------------------------------------------------- who drives how fast, and where
class Rule:
    """Lap rate and reference phase of every robot.  shift: laps a robot still has to gain, or lose, to be at its place."""

    def __init__(self, world, method, pref, phase, place):
        self.world, self.method, self.place = world, method, place
        self.rate, self.ref = pref.copy(), phase.copy()
        self.shift, self.owner = np.zeros(world.n), np.arange(world.n)  # owner: whose lap rate a robot has
        self.top = 0.97 * WHEEL_CAP / world.rolled
        if method == 'given':
            for i in range(world.n):
                self.join(i, int(pref.argmax()))

    def join(self, i, j):
        """Robot i takes over the lap rate of robot j and its agreed place relative to j, by hurrying or by waiting,
        whatever is quicker."""
        self.rate[i], self.owner[i] = self.rate[j], self.owner[j]
        if i == j:
            return
        ahead = (self.place[i] - self.place[j] + self.ref[j] + self.shift[j] - self.ref[i]) % 1
        hurry, wait = max(self.top[i] - self.rate[i], 1e-9), (1 - SLOWEST) * self.rate[i]
        self.shift[i] = ahead if ahead / hurry < (1 - ahead) / wait else ahead - 1

    def meet(self, near):
        for a, b in itertools.compress(self.world.pairs, near):
            if self.method == 'published':
                self.rate[a] = self.rate[b] = max(self.rate[a], self.rate[b])
            elif self.owner[a] != self.owner[b]:
                a_leads = (self.rate[a], -self.owner[a]) > (self.rate[b], -self.owner[b])
                self.join(*((b, a) if a_leads else (a, b)))

    def step(self, dt):
        move = np.clip(self.shift, (SLOWEST - 1) * self.rate * dt, np.maximum(self.top - self.rate, 0) * dt)
        self.shift -= move
        self.ref += self.rate * dt + move
        return self.ref, self.rate + move / dt


# ---------------------------------------------------------------------------------------------- steering
class PathController:
    """Steers to the nearest point of the robot's own loop; lateness is made up along the loop only."""

    HURRY, SIDE, HEADING = 1.2, 60.0, 9.0

    def __init__(self, world, x):
        self.world = world
        self.phase = np.array([loop.project(x[:2, i]) for i, loop in enumerate(world.loops)])

    def locate(self, x):
        for i, loop in enumerate(self.world.loops):
            self.phase[i] += (loop.project(x[:2, i], self.phase[i]) - self.phase[i] + 0.5) % 1 - 0.5

    def command(self, x, ref, rate, dt):
        self.locate(x)
        u = np.zeros((2, self.world.n))
        for i, loop in enumerate(self.world.loops):
            f = min(max(rate[i] + self.HURRY * (ref[i] - self.phase[i]), 0), WHEEL_CAP / loop.span)
            here = int(self.phase[i] % 1 * loop.m) % loop.m
            soon = int((self.phase[i] + f * dt / 2) % 1 * loop.m) % loop.m
            curve, head, off = loop.curve[soon], loop.head[here], x[:2, i] - loop.xy[here]
            side = -np.sin(head) * off[0] + np.cos(head) * off[1]
            turned = (x[2, i] - loop.head[soon] + np.pi) % (2 * np.pi) - np.pi
            v = f * loop.span / (1 + AXLE / 2 * abs(curve)) * max(np.cos(turned), 0)
            w = v * curve * np.cos(turned) / max(1 - curve * side, 0.3)
            w -= self.SIDE * v * side * np.sinc(turned / np.pi) + self.HEADING * max(v, 0.03) * turned
            u[:, i] = v, w
        return within_wheels(u)


class PointController:
    """Chases a point that moves along the loop at a steady ground speed."""

    AHEAD, SIDE, HEADING = 1.2, 40.0, 1.8

    def __init__(self, world, x):
        self.world = world
        self.phase = np.array([loop.project(x[:2, i]) for i, loop in enumerate(world.loops)])

    def command(self, x, ref, rate, dt):
        u = np.zeros((2, self.world.n))
        for i, loop in enumerate(self.world.loops):
            k = loop.index(ref[i])
            v0 = rate[i] * loop.span
            off = loop.xy[k] - x[:2, i]
            ahead = np.cos(x[2, i]) * off[0] + np.sin(x[2, i]) * off[1]
            side = -np.sin(x[2, i]) * off[0] + np.cos(x[2, i]) * off[1]
            turn = (loop.head[k] - x[2, i] + np.pi) % (2 * np.pi) - np.pi
            v = max(v0 * np.cos(turn) + self.AHEAD * ahead, 0)
            w = v0 * loop.curve[k] + v0 * self.SIDE * side * np.sinc(turn / np.pi) + self.HEADING * turn
            u[:, i] = v, w
        return within_wheels(u)


CONTROLLERS = {'path': PathController, 'point': PointController}


def wheel_speed(u):
    """speed of the faster wheel of each robot, for commands u = (forward speed, turning rate)"""
    return np.abs(u[0]) + AXLE / 2 * np.abs(u[1])


def within_wheels(u):
    return u / np.maximum(1, wheel_speed(u) / WHEEL_CAP)


class Barrier:
    """emergency   the simulator's certificate with a small radius, asked only when two robots are closer than 0.155 m
                   (expected never to act)
    default     the certificate as it comes, always on.  It keeps robots 0.32 m apart, so at 0.30 m range nobody talks
    walls       the version that also guards the walls, as it comes (smaller radius), always on.  It acts at every meeting
    none        no certificate"""

    def __init__(self, kind):
        self.kind, self.used = kind, 0
        if kind == 'none':
            return
        from rps.utilities import barrier_certificates as stock

        if kind == 'emergency':
            self.certificate = stock.create_uni_barrier_certificate(
                barrier_gain=1e5, safety_radius=0.095, projection_distance=0.025, velocity_magnitude_limit=0.2
            )
        elif kind == 'walls':
            self.certificate = stock.create_uni_barrier_certificate_with_boundary()
        else:
            self.certificate = stock.create_uni_barrier_certificate()

    def __call__(self, u, x):
        if self.kind == 'none' or self.kind == 'emergency' and nearest(noses(x)) > 0.155:
            return u
        safe = self.certificate(u, x)
        self.used += bool(np.abs(safe[0] - u[0]).max() > 0.005)  # counted if it changes a forward speed by over 5 mm/s
        return within_wheels(safe)


def noses(x):
    """the points 25 mm ahead of the robots' centres, which the simulator compares"""
    return x[:2] + 0.025 * np.array([np.cos(x[2]), np.sin(x[2])])


def nearest(p):
    return (np.hypot(*(p[:, :, None] - p[:, None])) + 9 * np.eye(p.shape[1])).min()


class Disturb:
    """Pose noise of 3 mm and 0.02 rad, a fixed error of up to 4 % per wheel plus 3 % per step, two steps of delay."""

    def __init__(self, n, seed, on):
        self.on, self.random = on, np.random.default_rng(5000 + seed)
        self.bias = 1 + self.random.uniform(-0.04, 0.04, (2, n))
        self.waiting = [np.zeros((2, n))] * 2

    def pose(self, x):
        return x + self.on * self.random.normal(0, 1, x.shape) * np.array([[0.003], [0.003], [0.02]])

    def drive(self, u):
        if not self.on:
            return u
        self.waiting.append(u)
        u = self.waiting.pop(0)
        wheels = np.array([u[0] - AXLE / 2 * u[1], u[0] + AXLE / 2 * u[1]])
        wheels = np.clip(wheels * self.bias * (1 + self.random.normal(0, 0.03, u.shape)), -0.1999, 0.1999)
        return np.array([(wheels[0] + wheels[1]) / 2, (wheels[1] - wheels[0]) / AXLE])


# ---------------------------------------------------------------------------------------------- scores, from positions only
def news_age(xy, dt, reach=RANGE):
    """xy[robot, 2, step] -> age in seconds of the oldest news anybody has of anybody, at every step; who is in range; pairs"""
    n, _, steps = xy.shape
    u, v = np.triu_indices(n, 1)
    near = np.hypot(xy[u, 0] - xy[v, 0], xy[u, 1] - xy[v, 1]) <= reach
    date, me, others = np.zeros((n, n)), np.arange(n), ~np.eye(n, dtype=bool)
    age, oldest = np.empty(steps), 0.0
    for k in range(steps):
        meeting = np.flatnonzero(near[:, k])
        if len(meeting):
            date[me, me] = k * dt
            for _ in meeting:  # news may cross several contacts at once
                for e in meeting:
                    date[u[e]] = date[v[e]] = np.maximum(date[u[e]], date[v[e]])
            oldest = date[others].min()
        age[k] = k * dt - oldest
    return age, near, list(zip(u.tolist(), v.tolist()))


def lap_rates(world, poses, dt, half=8):
    """lap rate of every robot at every step, measured over half a second, and its distance from its loop"""
    n, steps = poses.shape[1:]
    rate, side = np.empty((n, steps - 2 * half)), np.empty((n, steps))
    for i, loop in enumerate(world.loops):
        x, y = poses[:2, i]
        k = np.concatenate(
            [
                ((loop.xy[::4, 0, None] - x[a : a + 2000]) ** 2 + (loop.xy[::4, 1, None] - y[a : a + 2000]) ** 2).argmin(0) * 4
                for a in range(0, steps, 2000)
            ]
        )
        off = np.array([x, y]).T - loop.xy[k]
        side[i] = np.hypot(*off.T)
        along = np.cos(loop.head[k]) * off[:, 0] + np.sin(loop.head[k]) * off[:, 1]
        even = 1 + AXLE / 2 * abs(loop.curve[k]) if loop.span == loop.rolled else 1
        phase = np.unwrap(k / loop.m + along * even / loop.span, period=1)
        rate[i] = (phase[2 * half :] - phase[: -2 * half]) / (2 * half * dt)
    return rate, side


def score(world, poses, pref, dt):
    """Ages in laps of the fastest preferred lap rate, deviation in laps per minute summed over the robots."""
    x = poses.astype(float)
    steps, fastest = x.shape[2], pref.max()
    age, near, pairs = news_age(np.moveaxis(x[:2], 1, 0), dt)
    first = steps - int(min(SETTLED, steps * dt / 2) / dt)
    rate, side = lap_rates(world, x, dt)
    contact = near[[pairs.index(tuple(sorted(p))) for p in world.pairs]]
    heard = np.flatnonzero(np.diff(age) < 0)
    late = age[first:] * fastest
    centre = min(np.hypot(*(x[:2, i] - x[:2, j])).min() for i, j in pairs)
    nose = noses(x)
    return dict(
        mean=late.mean(),
        peak=late.max(),
        least=late.min(),
        lap_seconds=1 / fastest,
        cut=int(late.max() > 8 or not len(heard)),  # news of somebody is more than 8 laps old
        all_heard=heard[0] * dt if len(heard) else -1.0,  # s, when everybody has heard of everybody; -1: never
        deviation=60 * np.abs(rate - pref[:, None]).sum(0)[first - 8 :].mean(),
        contact=contact[:, first:].mean(),  # share of the time that a pair of neighbours is in range
        nearest_centres=centre,
        nearest_noses=min(np.hypot(*(nose[:, i] - nose[:, j])).min() for i, j in pairs),
        beside_loop=side[:, int(5 / dt) :].max(),
    )


# ---------------------------------------------------------------------------------------------- one run
class Picture:
    """drawn in the simulator window, which the Robotarium projects onto the floor"""

    def __init__(self, arena, world, title):
        ax = arena._axes_handle
        for loop in world.loops:
            ax.plot(*np.r_[loop.xy[::40], loop.xy[:1]].T, color='0.8', lw=3, zorder=0)
        self.links = [ax.plot([], [], color='tab:green', lw=5, zorder=1)[0] for _ in world.pairs]
        self.text = ax.text(-1.55, 0.9, '', fontsize=13, family='monospace', va='center')
        self.world, self.title, self.date = world, title, np.zeros((world.n, world.n))

    def update(self, x, t, near, draw):
        np.fill_diagonal(self.date, t)
        meeting = list(itertools.compress(self.world.pairs, near))
        for a, b in meeting * len(meeting):
            self.date[a] = self.date[b] = np.maximum(self.date[a], self.date[b])
        if draw:
            for (a, b), link, on in zip(self.world.pairs, self.links, near):
                link.set_data(x[0, [a, b]] if on else [], x[1, [a, b]] if on else [])
            self.text.set_text('%s   t = %3.0f s   oldest news %4.1f s' % (self.title, t, t - self.date.min()))


def official_arena(poses, c):
    try:
        from rps.robotarium import Robotarium
    except ModuleNotFoundError as e:
        if e.name != 'rps':
            raise
        raise SystemExit('this needs the official Robotarium simulator; robotarium/README.md says how to install it') from None

    return Robotarium(
        number_of_robots=poses.shape[1],
        show_figure=c['show'],
        initial_conditions=poses,
        sim_in_real_time=c['realtime'],
        skip_initialization=c['skip_init'],
    )


def run(make_arena=official_arena, **options):
    """One run.  Returns its options and scores; saves positions to the file `log` if one is named."""
    c = dict(CONFIG, **options)
    world = World(c)
    n = world.n
    pref, start = world.draw(c['seed'])
    poses = world.poses(start)
    if c['skip_init']:  # placed at once, but as roughly as the arena's own start-up drive does it
        r = np.random.default_rng(7000 + c['seed'])
        angle, far = r.uniform(0, 2 * np.pi, n), 0.04 * np.sqrt(r.random(n))
        poses = poses + np.array([far * np.cos(angle), far * np.sin(angle), r.uniform(-0.18, 0.18, n)])
    place = world.place + c['place_error'] * np.random.default_rng(8000 + c['seed']).uniform(-1, 1, n)
    np.random.seed(c['seed'])
    arena = make_arena(poses, c)
    dt = getattr(arena, 'TIME_STEP', 0.033)
    start_up = getattr(arena, '_iteration', 0) * dt
    noise, barrier = Disturb(n, c['seed'], c['disturb']), Barrier(c['barrier'])
    picture = Picture(arena, world, '%s, %s' % (c['directions'], c['method'])) if c['show'] else None
    u, v = np.array(world.pairs).T
    steps = int(c['duration'] / dt)
    log, wheel = np.empty((3, n, steps), np.float32), 0.0
    for k in range(steps):
        x = arena.get_poses()
        log[:, :, k] = x
        seen = noise.pose(x)
        near = np.hypot(*(seen[:2, u] - seen[:2, v])) <= RANGE
        if k == 0:
            controller = CONTROLLERS[c['controller']](world, seen)
            rule = Rule(world, c['method'], pref, controller.phase, place)
        rule.meet(near)
        ref, rate = rule.step(dt) if k else (rule.ref, rule.rate)
        command = noise.drive(barrier(controller.command(seen, ref, rate, dt), seen))
        wheel = max(wheel, wheel_speed(command).max())
        arena.set_velocities(np.arange(n), command)
        if picture:
            picture.update(x, k * dt, near, k % 10 == 0)
        arena.step()
    if c['show'] or c['realtime']:
        arena.debug()
    errors = getattr(arena, '_errors', {})
    result = dict(
        {k: v for k, v in c.items() if k not in ('show', 'realtime', 'log')},
        start_up_seconds=start_up,
        **score(world, log, pref, dt),
        fastest_wheel=wheel,
        barrier_steps=barrier.used,
        too_close=errors.get('robots_too_close', 0),
        outside=errors.get('robots_outside_boundaries', 0),
        wheels_too_fast=errors.get('exceeded_actuator_limits', 0),
    )
    result = json.loads(json.dumps(result, default=float))
    if c['log']:
        np.savez_compressed(c['log'], poses=log, pref=pref, ellipses=world.ellipses, turn=world.turn, pairs=world.pairs)
        with open(c['log'] + '.json', 'w') as f:
            json.dump(result, f)
    return result


def line(a):
    return (
        '%-6s %-9s %-5s team %2d%s | age of the oldest news: mean %.3f, peak %.3f laps of %.1f s | deviation %.2f laps/min | '
        'nearest %.3f m | errors %d %d %d, barrier %d%s'
        % (
            a['directions'],
            a['method'],
            a['controller'],
            a['seed'],
            ', noisy' if a['disturb'] else '',
            a['mean'],
            a['peak'],
            a['lap_seconds'],
            a['deviation'],
            a['nearest_centres'],
            a['too_close'],
            a['outside'],
            a['wheels_too_fast'],
            a['barrier_steps'],
            ' | CUT' if a['cut'] else '',
        )
    )


# ---------------------------------------------------------------------------------------------- the table of agreed places
class PlaceSearch:
    """Ages of the oldest news for many tables of places at once, everybody at one lap rate, from the loop shapes alone."""

    def __init__(self, ellipses, pairs, turn, reach, steady='wheel', ticks=120):
        self.n, self.pairs, self.ticks = len(ellipses), pairs, ticks
        xy = [Loop(*e, turn=t, steady=steady, m=ticks * 20).xy[::20] for e, t in zip(ellipses, turn)]
        self.near = [np.hypot(*(xy[a][:, None] - xy[b][None]).transpose(2, 0, 1)) <= reach for a, b in pairs]

    def ages(self, places, warm=4):
        """places[case, robot] in ticks -> (time mean, peak) of the oldest news in laps, for each case"""
        cases, everybody, others = len(places), np.arange(self.n), ~np.eye(self.n, dtype=bool)
        date = np.full((cases, self.n, self.n), -9999, np.int32)
        total, peak = np.zeros(cases), np.zeros(cases)
        warm = max(warm, self.n)
        for t in range((warm + 1) * self.ticks):
            date[:, everybody, everybody] = t
            if t >= warm * self.ticks:
                age = t - date[:, others].min(1)
                peak = np.maximum(peak, age)
            at = (places + t) % self.ticks
            for _ in range(2):  # news may cross two contacts at once
                for (a, b), near in zip(self.pairs, self.near):
                    k = np.flatnonzero(near[at[:, a], at[:, b]])
                    date[k, a] = date[k, b] = np.maximum(date[k, a], date[k, b])
            if t >= warm * self.ticks:
                total += t - date[:, others].min(1) + 0.5
        return np.c_[total, peak] / [self.ticks**2, self.ticks]

    def best(self, grid=30, keep=60, rounds=40, error=0.02, seed=0):
        """The places with the least time mean when every robot is wrong by up to `error` laps, averaged over fixed draws."""
        r = np.random.default_rng(seed)
        steps = np.arange(grid) * (self.ticks // grid)
        cases = np.array([(0, *p) for p in itertools.product(steps, repeat=self.n - 1)])
        value = np.concatenate([self.ages(part)[:, 0] for part in np.array_split(cases, max(1, len(cases) // 20000))])
        now = cases[np.argsort(value, kind='stable')[:keep]]
        errors = np.round(r.uniform(-error, error, (12, self.n)) * self.ticks).astype(int)

        def judged(p):
            return self.ages((p[:, None] + errors).reshape(-1, self.n))[:, 0].reshape(len(p), -1).mean(1)

        value = judged(now)
        for _ in range(rounds):
            trial = now + np.c_[np.zeros(keep, int), r.integers(-3, 4, (keep, self.n - 1))]
            other = judged(trial)
            better = other < value
            now[better], value[better] = trial[better], other[better]
        return now[value.argmin()] % self.ticks


def places(c, reach):
    """Prints agreed places for the loops of c['map'] at this range, for both directions.  They are chosen to stand errors of 0.02 lap;
    places that must be met exactly can be fresher, above all for the same turn at longer ranges (docs/STATEMENTS.md, S18)."""
    layout = MAPS[c['map']]
    if len(layout['loops']) != 4:
        sys.exit('this search is for four loops')
    print('gaps between the loops: %s m; range %.2f m' % (', '.join('%.2f' % g for g in gaps(layout['loops'], layout['pairs'])), reach))
    for directions in ('same', 'turned'):
        turn = layout['turn'] if directions == 'turned' else [1] * 4
        search = PlaceSearch(layout['loops'], layout['pairs'], turn, reach, 'wheel' if c['controller'] == 'path' else 'ground')
        found = search.best()
        mean, peak = search.ages(found[None])[0]
        wrong = np.random.default_rng(1).uniform(-0.02, 0.02, (200, 4)) * search.ticks
        print(
            '%-6s=[%s]   age of the oldest news: mean %.2f, peak %.2f laps; mean %.2f if places are wrong by up to 0.02 lap'
            % (directions, ', '.join('%.4f' % p for p in found / search.ticks), mean, peak, search.ages(found + np.round(wrong).astype(int))[:, 0].mean())
        )


# ---------------------------------------------------------------------------------------------- study
def jobs():
    """part -> list of options.  The teams were fixed before the first run: draws 0 to 11, and 12 to 23 for the second controller."""
    both = ('same', 'turned')
    noisy = dict(disturb=1)
    second = dict(controller='point', disturb=1)
    return {
        'main': [dict(directions=d, seed=s, disturb=q) for q in (0, 1) for s in range(12) for d in both]
        + [dict(second, directions=d, seed=s) for s in range(12, 24) for d in both],
        'random': [dict(noisy, directions=d, method=m, seed=s) for m in ('kept', 'published') for s in range(12) for d in both]
        + [dict(second, directions=d, method='kept', seed=s) for s in range(12, 24) for d in both],
        'places': [dict(noisy, directions=d, seed=s, place_error=e) for e in (0.03, 0.05) for s in range(12) for d in both],
        'redrawn': [dict(noisy, directions=d, seed=s, redraw=s + 1) for s in range(12) for d in both],
        'block': [dict(noisy, map='block', directions=d, seed=s) for s in range(12) for d in both],
        'barrier': [dict(noisy, directions=d, seed=s, barrier=b) for b, k in (('default', 3), ('walls', 6)) for s in range(k) for d in both],
        'gap': [
            dict(noisy, map='square', gap=g, directions=d, seed=s, barrier='none', duration=400.0)
            for g in (0.22, 0.16, 0.15)
            for s in range(6)
            for d in both
        ],
        'start-up': [dict(directions=d, seed=s, skip_init=False) for s in range(4) for d in both],
    }


def study(parts):
    """Runs what is not there yet, then writes four_loops.csv from everything that is."""
    todo = jobs()
    os.makedirs(RUNS, exist_ok=True)
    for part in parts or todo:
        for k, options in enumerate(todo[part]):
            path = os.path.join(RUNS, '%s_%03d' % (part, k))
            if not os.path.exists(path + '.json'):
                with contextlib.redirect_stdout(io.StringIO()):
                    a = run(**dict(dict(show=False, realtime=False, skip_init=True), log=path, **options))
                print(part, line(a), flush=True)
    rows = []
    for part in todo:
        for k in range(len(todo[part])):
            path = os.path.join(RUNS, '%s_%03d.json' % (part, k))
            if os.path.exists(path):
                with open(path) as f:
                    rows.append(dict(part=part, run=k, **{a: round(b, 5) if isinstance(b, float) else b for a, b in json.load(f).items()}))
    with open(TABLE, 'w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('wrote %s, %d runs' % (os.path.basename(TABLE), len(rows)))


# ---------------------------------------------------------------------------------------------- tables
TITLES = {
    'main': ('1. Best places given, one common lap rate', ('controller', 'disturb')),
    'random': ('2. From random starts, with noise', ('controller', 'method')),
    'places': ('3. Every place wrong by up to this many laps, with noise', ('place_error',)),
    'redrawn': ('4. Loops redrawn (centres up to 4 cm, half axes up to 10 %, gaps 0.185 to 0.27 m), with the old places, with noise', ()),
    'block': ('5. Eight circles in a 4 x 2 block, with noise', ()),
    'barrier': ("6. The simulator's own barrier certificates, always on, with noise", ('barrier',)),
    'gap': (
        '7. Four circles in a square with this gap in m, no certificate, with noise.  A test of clearance, not of the gain: all have the\n'
        '   places chosen for a gap of 0.22 m; places chosen for the small gaps would make the same turn fresher (README, "What limits it")',
        ('gap',),
    ),
    'start-up': ("8. With the arena's own start-up drive, no noise", ()),
}


def spread(x, form='%.3f'):
    x = np.asarray(x, float)
    return ' '.join([form % np.median(x), '(' + form % x.min(), 'to', form % x.max() + ')']) if len(x) else '-'


def tables():
    with open(TABLE, newline='') as f:
        rows = list(csv.DictReader(f))
    print('Four loops in the official Robotarium simulator.  Simulation, not hardware.  Written by "python four_loops.py table".')
    print('Median (smallest to largest) over the teams that are not cut, last 240 s of each run; laps of the common lap rate.')
    for part, (title, keys) in TITLES.items():
        groups = {}
        for r in rows:
            if r['part'] == part:
                groups.setdefault(tuple(r[k] for k in keys), {}).setdefault(r['directions'], {})[r['seed']] = r
        if groups:
            print('\n%s\n  %-20s %-7s %-6s %-26s %-26s %-10s %-8s %-9s %s' % (
                title, ', '.join(keys), 'turn', 'cut', 'mean age, laps', 'peak age, laps', 'all heard', 'contact', 'nearest', 'errors; barrier'))
        for group, sides in groups.items():
            for directions, teams in sides.items():
                good = [r for r in teams.values() if r['cut'] == '0']
                heard = [float(r['all_heard']) if float(r['all_heard']) >= 0 else np.inf for r in teams.values()]
                print('  %-20s %-7s %-6s %-26s %-26s %-10s %-8s %-9s %d %d %d; %d' % (
                    ', '.join(group), directions, '%d/%d' % (len(teams) - len(good), len(teams)),
                    spread([r['mean'] for r in good]), spread([r['peak'] for r in good]), '%.0f s' % np.median(heard),
                    '%.0f %%' % (100 * np.median([float(r['contact']) for r in teams.values()])),
                    '%.3f m' % min(float(r['nearest_centres']) for r in teams.values()),
                    *(sum(int(r[k]) for r in teams.values()) for k in ('too_close', 'outside', 'wheels_too_fast', 'barrier_steps'))))
            ratio = {}
            for seed in sides['same']:
                a, b = sides['same'][seed], sides['turned'].get(seed)
                if b and a['cut'] == b['cut'] == '0':
                    ratio[seed] = [float(b[k]) / float(a[k]) for k in ('mean', 'peak', 'deviation')]
            if ratio:
                mean, peak, deviation = np.array(list(ratio.values())).T
                print('  %-20s turned over same, team by team: mean x %s, peak x %s, deviation x %s' % (
                    '', spread(mean, '%.2f'), spread(peak, '%.2f'), spread(deviation, '%.3f')))
    recheck(rows)


def recheck(rows):
    """Scores the saved positions again with code/recheck.py, which shares no code with this file."""
    sys.path.insert(0, os.path.join(HERE, 'code'))
    import recheck as second

    worst, total = np.zeros(3), np.zeros(3, int)
    wheel, centre, count = 0.0, 9.0, 0
    for r in rows:
        path = os.path.join(RUNS, '%s_%03d.npz' % (r['part'], int(r['run'])))
        if not os.path.exists(path):
            continue
        saved = np.load(path)
        poses, ellipses = saved['poses'].astype(float), [tuple(e) for e in saved['ellipses']]
        mirrored = poses.copy()  # recheck.py counts anticlockwise laps, so a clockwise robot is looked at in a mirror
        for i in np.flatnonzero(saved['turn'] < 0):
            mirrored[1, i] = 2 * ellipses[i][1] - mirrored[1, i]
        second.LOOPS['now'], second.SETTLED = ellipses, min(SETTLED, float(r['duration']) / 2)
        found = second.one_run(poses, saved['pref'], 'now')
        deviation = second.one_run(mirrored, saved['pref'], 'now')['deviation']
        age = second.news_age(np.moveaxis(poses[:2], 1, 0)[None])[0, found['first']:] / float(r['lap_seconds'])
        steady = r['controller'] == 'path'  # recheck.py knows the steady outer wheel only
        worst = np.maximum(worst, [abs(age.mean() - float(r['mean'])), abs(age.max() - float(r['peak'])),
                                   steady * abs(deviation / float(r['deviation']) - 1)])
        total += found['close'], found['outside'], found['fast']
        wheel, centre, count = max(wheel, found['wheel']), min(centre, found['centre']), count + 1
    if count:
        reported = [sum(int(r[k]) for r in rows) for k in ('too_close', 'outside', 'wheels_too_fast')]
        print('\nSecond opinion by code/recheck.py on the positions of %d of %d runs' % (count, len(rows)))
        print('  largest difference: mean age %.4f laps, peak age %.4f laps, deviation %.2f %% (controller "path" only)' % (
            worst[0], worst[1], 100 * worst[2]))
        print('  steps too close, outside, wheels too fast: %d %d %d; reported by the simulator: %d %d %d' % (*total, *reported))
        print('  fastest wheel %.4f m/s, nearest centres %.3f m' % (wheel, centre))


# ---------------------------------------------------------------------------------------------- command line
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', nargs='?', default='run', choices=['run', 'compare', 'places', 'study', 'table'])
    p.add_argument('parts', nargs='*', metavar='part', help='study: only these parts (%s)' % ', '.join(jobs()))
    p.add_argument('--map', choices=list(MAPS))
    p.add_argument('--directions', choices=['same', 'turned'])
    p.add_argument('--method', choices=['given', 'published', 'kept'])
    p.add_argument('--controller', choices=list(CONTROLLERS))
    p.add_argument('--seed', type=int, help='team: preferred lap rates and starting points')
    p.add_argument('--duration', type=float, help='seconds')
    p.add_argument('--disturb', type=int, choices=[0, 1], help='pose noise, wheel error and delay')
    p.add_argument('--barrier', choices=['emergency', 'default', 'walls', 'none'])
    p.add_argument('--gap', type=float, help="m, between the circles of the map 'square'")
    p.add_argument('--redraw', type=int, help='any number above 0: loops drawn a little differently')
    p.add_argument('--place-error', type=float, dest='place_error', help='laps, every place is wrong by up to this much')
    p.add_argument('--reach', type=float, default=RANGE, help='places: talking range in m')
    p.add_argument('--log', help='save positions to this file')
    p.add_argument('--headless', action='store_true', help='no window, as fast as possible')
    p.add_argument('--skip-init', action='store_true', dest='skip_init', default=None, help="without the arena's own start-up drive")
    a = vars(p.parse_args())
    what, parts, headless, reach = (a.pop(k) for k in ('what', 'parts', 'headless', 'reach'))
    unknown = [q for q in parts if what != 'study' or q not in jobs()]
    if unknown:
        p.error('cannot use: ' + ' '.join(unknown))
    options = {k: q for k, q in a.items() if q is not None}
    if what == 'study':
        study(parts)
    elif what == 'table':
        tables()
    elif what == 'places':
        places(dict(CONFIG, **options), reach)
    elif what == 'run':
        if headless:
            options.update(show=False, realtime=False)
        print(line(run(**options)))
    else:
        options = dict(dict(disturb=1, duration=400.0), **options, show=False, realtime=False, skip_init=True, log='')
        got = []
        for d in ('same', 'turned'):
            with contextlib.redirect_stdout(io.StringIO()):
                got.append(run(**dict(options, directions=d)))
            print(line(got[-1]), flush=True)
        print('two robots turned round: mean age x %.2f, peak x %.2f, deviation x %.2f' % tuple(got[1][k] / got[0][k] for k in ('mean', 'peak', 'deviation')))


if __name__ == '__main__':
    main()
