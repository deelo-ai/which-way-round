"""Two robots on two loops that cross: turn one robot round, and the news gets fresher at the same speeds.

Tested in the official Robotarium simulator only, not on real robots.

The loops are the square and the diamond drawn in Fig. 4 of J. Cha and D. A. Shell, IROS 2026, read off the picture, with rounded
corners so that wheeled robots can drive them.  There the figure explains a method; it is not an experiment.  Two robots circle for
ever and exchange all their news whenever they are within RANGE.  "same": both circle anticlockwise.  "turned": robot 2 circles
clockwise.  With the same turn the robots can meet at one of the two crossings per lap, with one robot turned round at both.

  python two_loops.py                      one team in the simulator window, in real time.  This file alone, called like this, is
                                           what one would upload to the Robotarium; CONFIG below picks the run
  python two_loops.py compare --seed 3     the same team with both directions, no window, noise on; 10 seconds
  python two_loops.py places               the agreed places, computed from the loops
  python two_loops.py study                12 teams, both directions, three ways to start, with noise: two_loops.csv; 10 minutes
  python two_loops.py table                the table, from two_loops.csv

WARNING.  These loops cross, so the robots can collide.  Agreed places keep them apart.  Do not start robots anywhere on such loops.
Max-consensus as published leaves the places to chance; in the simulator robots then came too close (same turn), or the safety
certificate pushed them out of the arena (one robot turned).  Even robots on the way to their agreed places came too close in one of 24
runs.  Started near these places they never did.

How the robots start ("start"):
  places      near their agreed places, at the common lap rate.  Everything else is judged against this one
  anywhere    at random, at the common lap rate; each moves to its agreed place in the first laps.  The certificate is needed on the way
  published   at random, each at its own lap rate; max-consensus as published: when they meet both take the larger lap rate
"""

import argparse
import contextlib
import csv
import io
import os
import sys

import numpy as np

CONFIG = dict(
    directions='turned',
    start='places',
    seed=0,  # draws the preferred lap rates and the random starts
    duration=780.0,
    disturb=0,
    show=True,
    realtime=True,
    skip_init=False,
)

SIDE = 1.4  # m, side of the square in Fig. 4; the arena is 3.2 m x 2 m
ROUND = 0.16  # m, radius of the corners
RANGE = 0.24 * SIDE  # m, talking range as drawn in Fig. 4
APART = 0.17  # m, agreed places never bring the centres closer than this
RESERVE = 0.03  # share of the range that the agreed places leave unused
AXLE, WHEEL_TOP = 0.11, 0.20  # m and m/s, from the simulator
WHEEL_CAP = 0.195  # m/s, largest wheel speed we ever command
RATE_SHARE = 0.90  # preferred lap rates are at most this share of what the longer loop allows
SLOWEST = 0.5  # on its way to its place a robot does at least this share of its lap rate
SETTLED = 240.0  # s, results are taken over the whole laps in the end of the run
HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, 'two_loops.csv')

LEFT = -0.418  # moves the drawing to the middle of the arena
SQUARE = np.array([(0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (-0.5, -0.5)]) + [LEFT, 0]  # unit: the side of the square
DIAMOND = np.array([(1.3364, 0), (0.7, 0.6364), (0.0636, 0), (0.7, -0.6364)]) + [LEFT, 0]


# ---------------------------------------------------------------------------------------------- loops and places
class Loop:
    """A polygon with rounded corners as a table over one lap.  Phase grows in the robot's own direction, evenly with the distance
    rolled by the outer wheel, so a steady lap rate is a steady wheel."""

    def __init__(self, corners, turn=1, m=4000, step=0.0005):
        xy, head, curve = [], [], []
        for a, b, c in zip(np.roll(corners, 1, 0), corners, np.roll(corners, -1, 0)):
            length = np.hypot(*(b - a))
            u, side = (b - a) / length, np.array([a[1] - b[1], b[0] - a[0]]) / length
            along = np.arange(ROUND, length - ROUND, step)
            xy.append(a + np.outer(along, u))
            angle = np.arange(0, np.pi / 2, step / ROUND)  # all corners are right angles
            xy.append(b - ROUND * u + ROUND * side + ROUND * (np.outer(np.sin(angle), u) - np.outer(np.cos(angle), side)))
            now = np.arctan2(u[1], u[0])
            head += [np.full(len(along), now), now + angle]
            curve += [np.zeros(len(along)), np.full(len(angle), 1 / ROUND)]
        xy, head, curve = np.concatenate(xy), np.unwrap(np.concatenate(head)), np.concatenate(curve)
        rolled = np.hypot(*(np.roll(xy, -1, 0) - xy).T) * (1 + AXLE / 2 * curve)
        along = np.r_[0, np.cumsum(rolled)]
        self.m, self.turn, self.span = m, turn, along[-1]  # span: m that the outer wheel rolls in one lap
        at = np.arange(m) / m * self.span
        order = np.arange(m) if turn > 0 else -np.arange(m) % m
        self.xy = np.stack([np.interp(at, along, np.r_[xy[:, k], xy[0, k]]) for k in (0, 1)], 1)[order]
        self.head = np.interp(at, along, np.r_[head, head[0] + 2 * np.pi])[order] + (0 if turn > 0 else np.pi)
        self.curve = turn * curve[np.searchsorted(along, at, side='right') - 1][order]

    def index(self, phase):
        return int(np.floor(phase * self.m + 0.5)) % self.m

    def project(self, xy, near=None, width=0.06):
        """phase of the closest point of the loop, looked for near a previous phase if one is given"""
        reach = int(width * self.m)
        i = np.arange(self.m) if near is None else (int(round(near % 1 * self.m)) + np.arange(-reach, reach + 1)) % self.m
        return i[np.argmin(((self.xy[i] - xy) ** 2).sum(1))] / self.m


def loops(directions):
    return [Loop(SIDE * SQUARE), Loop(SIDE * DIAMOND, 1 if directions == 'same' else -1)]


def agreed_places(pair, thin=10):
    """All places of robot 2 relative to robot 1 are tried.  Of those that keep the robots APART the one with the least peak plus mean
    age of the news.  Returns (its phase when robot 1 is at phase 0, peak, mean, smallest distance)."""
    a, b = (loop.xy[::thin] for loop in pair)
    n, best = len(a), None
    for k in range(n):
        apart = np.hypot(*(a - np.roll(b, -k, 0)).T)
        met = np.flatnonzero(apart <= (1 - RESERVE) * RANGE)
        if len(met) and apart.min() >= APART:
            silent = np.diff(np.r_[met, met[0] + n]) - 1
            found = k / n, silent.max() / n, (silent**2).sum() / 2 / n**2, apart.min()
            best = found if best is None or sum(found[1:3]) < sum(best[1:3]) else best
    if best is None:
        sys.exit('no places keep the robots %.2f m apart and in range once per lap' % APART)
    return best


class Team:
    def __init__(self, c):
        self.loops = loops(c['directions'])
        self.span = np.array([loop.span for loop in self.loops])
        self.place = np.array([0, agreed_places(self.loops)[0]])
        r = np.random.default_rng(1000 + c['seed'])
        while True:  # the same draws for both directions
            self.pref = RATE_SHARE * WHEEL_TOP / self.span.max() * r.uniform(0.3, 1, 2)
            if self.pref.max() / self.pref.min() > 1.8:
                break
        while True:
            q = r.random(2) * [loop.turn for loop in self.loops]
            if np.hypot(*(self.poses(q)[:2] @ [1, -1])) > 0.36:
                break
        self.start = self.place if c['start'] == 'places' else q % 1

    def poses(self, phase):
        at = [loop.index(p) for loop, p in zip(self.loops, phase)]
        head = [(loop.head[i] + np.pi) % (2 * np.pi) - np.pi for loop, i in zip(self.loops, at)]
        return np.c_[[loop.xy[i] for loop, i in zip(self.loops, at)], head].T


# ---------------------------------------------------------------------------------------------- who drives how fast, and where
class Rule:
    """Lap rate and reference phase of both robots.  shift: laps that robot 2 still has to gain, or lose, to be at its place"""

    def __init__(self, team, start, phase):
        self.rate, self.ref, self.shift = team.pref.copy(), phase.copy(), np.zeros(2)
        self.top = 0.97 * WHEEL_CAP / team.span
        if start != 'published':
            self.rate[:] = team.pref.max()
            ahead = (team.place[1] + phase[0] - phase[1]) % 1
            hurry, wait = max(self.top[1] - self.rate[1], 1e-9), (1 - SLOWEST) * self.rate[1]
            self.shift[1] = ahead if ahead / hurry < (1 - ahead) / wait else ahead - 1

    def step(self, dt, near):
        if near:  # changes nothing if both have the common lap rate
            self.rate[:] = self.rate.max()
        move = np.clip(self.shift, (SLOWEST - 1) * self.rate * dt, np.maximum(self.top - self.rate, 0) * dt)
        self.shift -= move
        self.ref += self.rate * dt + move
        return self.ref, self.rate + move / dt


# ---------------------------------------------------------------------------------------------- steering, as in four_loops.py
class Controller:
    """Steers to the nearest point of the robot's own loop; lateness is made up along the loop only."""

    HURRY, SIDEWAYS, HEADING = 1.2, 60.0, 9.0

    def __init__(self, team, x):
        self.team = team
        self.phase = np.array([loop.project(x[:2, i]) for i, loop in enumerate(team.loops)])

    def command(self, x, ref, rate, dt):
        u = np.zeros((2, 2))
        for i, loop in enumerate(self.team.loops):
            self.phase[i] += (loop.project(x[:2, i], self.phase[i]) - self.phase[i] + 0.5) % 1 - 0.5
            f = min(max(rate[i] + self.HURRY * (ref[i] - self.phase[i]), 0), WHEEL_CAP / loop.span)
            here, soon = (int(p % 1 * loop.m) % loop.m for p in (self.phase[i], self.phase[i] + f * dt / 2))
            curve, head, off = loop.curve[soon], loop.head[here], x[:2, i] - loop.xy[here]
            side = -np.sin(head) * off[0] + np.cos(head) * off[1]
            turned = (x[2, i] - loop.head[soon] + np.pi) % (2 * np.pi) - np.pi
            v = f * loop.span / (1 + AXLE / 2 * abs(curve)) * max(np.cos(turned), 0)
            w = v * curve * np.cos(turned) / max(1 - curve * side, 0.3)
            w -= self.SIDEWAYS * v * side * np.sinc(turned / np.pi) + self.HEADING * max(v, 0.03) * turned
            u[:, i] = v, w
        return within_wheels(u)


def wheel_speed(u):
    """speed of the faster wheel of each robot, for commands u = (forward speed, turning rate)"""
    return np.abs(u[0]) + AXLE / 2 * np.abs(u[1])


def within_wheels(u):
    return u / np.maximum(1, wheel_speed(u) / WHEEL_CAP)


def noses(x):
    """the points 25 mm ahead of the robots' centres, which the simulator compares"""
    return x[:2] + 0.025 * np.array([np.cos(x[2]), np.sin(x[2])])


class Certificate:
    """The simulator's safety certificate with a small radius, asked only when the robots are closer than 0.155 m.  As it comes it keeps
    robots 0.32 m apart, nearly the talking range."""

    def __init__(self):
        from rps.utilities.barrier_certificates import create_uni_barrier_certificate as make

        with contextlib.redirect_stdout(io.StringIO()):
            self.safe = make(barrier_gain=1e5, safety_radius=0.095, projection_distance=0.025, velocity_magnitude_limit=0.2)
        self.used = 0

    def __call__(self, u, x):
        if np.hypot(*(noses(x) @ [1, -1])) > 0.155:
            return u
        safe = self.safe(u, x)
        self.used += bool(np.abs(safe[0] - u[0]).max() > 0.005)  # counted if it changes a forward speed by over 5 mm/s
        return within_wheels(safe)


class Disturb:
    """Pose noise of 3 mm and 0.02 rad, a fixed error of up to 4 % per wheel plus 3 % per step, two steps of delay."""

    def __init__(self, seed, on):
        self.on, self.random = on, np.random.default_rng(5000 + seed)
        self.bias = 1 + self.random.uniform(-0.04, 0.04, (2, 2))
        self.waiting = [np.zeros((2, 2))] * 2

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
def news_age(poses, dt):
    """Age of the older robot's news in seconds at every step.  Two robots have the same news whenever they meet, so it is the time since
    they last did."""
    t = np.arange(poses.shape[2])
    return (t - np.maximum.accumulate(np.where(np.hypot(*(poses[:2, 0] - poses[:2, 1])) <= RANGE, t, 0))) * dt


def lap_rates(team, poses, dt, half=8):
    """lap rate of both robots, measured over half a second, and their distance from their loops, at every step"""
    rates, sides = [], []
    for i, loop in enumerate(team.loops):
        k = np.concatenate([((loop.xy[::4, :, None] - part) ** 2).sum(1).argmin(0) * 4 for part in np.array_split(poses[:2, i], 20, axis=1)])
        off = poses[:2, i].T - loop.xy[k]
        ahead = (np.cos(loop.head[k]) * off[:, 0] + np.sin(loop.head[k]) * off[:, 1]) * (1 + AXLE / 2 * abs(loop.curve[k]))
        phase = np.unwrap(k / loop.m + ahead / loop.span, period=1)
        rates.append((phase[2 * half :] - phase[: -2 * half]) / (2 * half * dt))
        sides.append(np.hypot(*off.T))
    return np.array(rates), np.array(sides)


def score(team, poses, dt):
    """Ages in laps of the common lap rate, deviation in laps per minute summed over both robots."""
    steps, fastest = poses.shape[2], team.pref.max()
    laps = max(1, np.floor(min(SETTLED, steps * dt / 2) * fastest))
    first = max(8, steps - round(laps / fastest / dt))
    age, (rate, side) = news_age(poses, dt)[first:] * fastest, lap_rates(team, poses, dt)
    centres = np.hypot(*(poses[:2, 0] - poses[:2, 1]))
    return dict(
        mean=age.mean(),
        peak=age.max(),
        lap_seconds=1 / fastest,
        deviation=60 * np.abs(rate - team.pref[:, None]).sum(0)[first - 8 :].mean(),
        nearest_centres=centres.min(),
        nearest_settled=centres[first:].min(),
        beside_loop=side[:, int(5 / dt) :].max(),
    )


# ---------------------------------------------------------------------------------------------- one run
class Picture:
    """drawn in the simulator window, which the Robotarium projects onto the floor"""

    def __init__(self, arena, team, title):
        ax = arena._axes_handle
        for loop in team.loops:
            ax.plot(*np.r_[loop.xy[::40], loop.xy[:1]].T, color='0.8', lw=3, zorder=0)
        self.link = ax.plot([], [], color='tab:green', lw=5, zorder=1)[0]
        self.text = ax.text(-1.55, 0.92, '', fontsize=13, family='monospace', va='center')
        self.title, self.met = title, 0.0

    def update(self, x, t, near, draw):
        self.met = t if near else self.met
        if draw:
            self.link.set_data(*(x[:2] if near else ([], [])))
            self.text.set_text('%s   t = %3.0f s   news %4.1f s old' % (self.title, t, t - self.met))


def official_arena(poses, c):
    try:
        from rps.robotarium import Robotarium
    except ModuleNotFoundError as e:
        if e.name != 'rps':
            raise
        raise SystemExit('this needs the official Robotarium simulator; robotarium/README.md says how to install it') from None

    return Robotarium(
        number_of_robots=2, show_figure=c['show'], initial_conditions=poses, sim_in_real_time=c['realtime'], skip_initialization=c['skip_init']
    )


def run(make_arena=official_arena, certificate=Certificate, positions=None, **options):
    """One run.  Returns its options and scores; positions: a list to which the recorded poses are added."""
    c = dict(CONFIG, **options)
    team = Team(c)
    poses = team.poses(team.start)
    if c['skip_init']:  # placed at once, but as roughly as the arena's own start-up drive does it
        r = np.random.default_rng(7000 + c['seed'])
        angle, far = r.uniform(0, 2 * np.pi, 2), 0.04 * np.sqrt(r.random(2))
        poses = poses + np.array([far * np.cos(angle), far * np.sin(angle), r.uniform(-0.18, 0.18, 2)])
    np.random.seed(c['seed'])
    arena = make_arena(poses, c)
    dt = getattr(arena, 'TIME_STEP', 0.033)
    start_up = getattr(arena, '_iteration', 0) * dt
    noise, safe = Disturb(c['seed'], c['disturb']), certificate()
    picture = Picture(arena, team, c['directions']) if c['show'] else None
    steps = int(c['duration'] / dt)
    log, wheel = np.empty((3, 2, steps)), 0.0
    for k in range(steps):
        x = arena.get_poses()
        log[:, :, k] = x
        seen = noise.pose(x)
        near = np.hypot(*(seen[:2, 0] - seen[:2, 1])) <= RANGE
        if k == 0:
            controller = Controller(team, seen)
            rule = Rule(team, c['start'], controller.phase)
        ref, rate = rule.step(dt, near)
        command = noise.drive(safe(controller.command(seen, ref, rate, dt), seen))
        wheel = max(wheel, wheel_speed(command).max())
        arena.set_velocities(np.arange(2), command)
        if picture:
            picture.update(x, k * dt, near, k % 10 == 0)
        arena.step()
    if c['show'] or c['realtime']:
        arena.debug()
    if positions is not None:
        positions.append((log, team))
    errors = getattr(arena, '_errors', {})
    return dict(
        {k: v for k, v in c.items() if k not in ('show', 'realtime')},
        start_up_seconds=start_up,
        **score(team, log, dt),
        fastest_wheel=wheel,
        certificate_steps=getattr(safe, 'used', 0),
        too_close=errors.get('robots_too_close', 0),
        outside=errors.get('robots_outside_boundaries', 0),
        wheels_too_fast=errors.get('exceeded_actuator_limits', 0),
    )


def line(a):
    return (
        '%(directions)-6s %(start)-9s team %(seed)2d | age of the news: mean %(mean).3f, peak %(peak).3f laps of %(lap_seconds).1f s | deviation '
        '%(deviation).2f laps/min | nearest %(nearest_centres).3f m | errors %(too_close)d %(outside)d %(wheels_too_fast)d, certificate %(certificate_steps)d' % a
    )


# ---------------------------------------------------------------------------------------------- study and table
QUIET = dict(show=False, realtime=False, skip_init=True)


def quiet_run(**options):
    with contextlib.redirect_stdout(io.StringIO()):
        return run(**dict(QUIET, **options))


def study():
    rows = []
    for start in ('places', 'anywhere', 'published'):
        for seed in range(12):  # fixed before the first run
            for directions in ('same', 'turned'):
                rows.append(quiet_run(directions=directions, start=start, seed=seed, disturb=1))
                print(line(rows[-1]), flush=True)
    with open(TABLE, 'w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows({k: round(float(v), 5) if isinstance(v, float) else v for k, v in row.items()} for row in rows)


def table():
    with open(TABLE, newline='') as f:
        rows = list(csv.DictReader(f))
    spread = lambda x: '%.2f (%.2f to %.2f)' % (np.median(x), min(x), max(x))
    print('Two crossing loops as in Fig. 4, official Robotarium simulator, with noise.  Simulation, not hardware.')
    print('Median (smallest to largest) over 12 teams, whole laps in the last %.0f s of %.0f s; ages in laps of the common lap rate.' % (SETTLED, CONFIG['duration']))
    print('Steps too close / outside / wheels too fast are the simulator\'s own error counts, added up over the teams.\n')
    print('%-10s %-7s %-21s %-21s %-10s %-9s %-14s %s' % ('start', 'turn', 'mean age', 'peak age', 'deviation', 'nearest', 'errors', 'certificate'))
    for start in ('places', 'anywhere', 'published'):
        for directions in ('same', 'turned'):
            r = [q for q in rows if (q['start'], q['directions']) == (start, directions)]
            g = lambda k: [float(q[k]) for q in r]
            errors = ' / '.join('%d' % sum(g(k)) for k in ('too_close', 'outside', 'wheels_too_fast'))
            print('%-10s %-7s %-21s %-21s %-10.2f %.3f m   %-14s %d steps' % (
                start, directions, spread(g('mean')), spread(g('peak')), np.median(g('deviation')), min(g('nearest_centres')), errors, sum(g('certificate_steps'))))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', nargs='?', default='run', choices=['run', 'compare', 'places', 'study', 'table'])
    p.add_argument('--directions', choices=['same', 'turned'])
    p.add_argument('--start', choices=['places', 'anywhere', 'published'])
    p.add_argument('--seed', type=int, help='team: preferred lap rates and random starts')
    p.add_argument('--duration', type=float, help='seconds')
    p.add_argument('--disturb', type=int, choices=[0, 1], help='pose noise, wheel error and delay')
    p.add_argument('--headless', action='store_true', help='no window, as fast as possible')
    p.add_argument('--skip-init', action='store_true', dest='skip_init', default=None, help="without the arena's own start-up drive")
    a = vars(p.parse_args())
    what, headless = a.pop('what'), a.pop('headless')
    options = {k: q for k, q in a.items() if q is not None}
    if what == 'study':
        study()
    elif what == 'table':
        table()
    elif what == 'places':
        for directions in ('same', 'turned'):
            place, peak, mean, apart = agreed_places(loops(directions))
            print('%-6s robot 2 at %.4f when robot 1 is at 0: peak %.2f, mean %.2f laps, never closer than %.3f m' % (directions, place, peak, mean, apart))
    elif what == 'compare':
        same, turned = (quiet_run(**dict(dict(disturb=1, duration=400.0), **options, directions=d)) for d in ('same', 'turned'))
        print(line(same), line(turned), sep='\n')
        print('one robot turned round: mean age x %.2f, peak x %.2f, deviation x %.2f' % tuple(turned[k] / same[k] for k in ('mean', 'peak', 'deviation')))
    else:
        print(line(run(**dict(options, **(dict(show=False, realtime=False) if headless else {})))))


if __name__ == '__main__':
    main()
