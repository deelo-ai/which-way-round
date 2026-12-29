"""S18: the four loops of Fig. 9 of Cha and Shell, two opposite robots turned round, everybody at one lap rate.  S18b: the two crossing
loops of their Fig. 4, one robot turned round.

The loops are fitted to the photograph, so this is a computation about four ellipses and a radio range, not a test on hardware;
collisions are not looked at here.  For each choice of directions all starts on a grid of 1/60 lap are played from the positions and the
best ones improved in small steps.  Then starts chosen for tolerance are played with every robot off schedule by a fixed amount.  Last,
because the loops are read off a photograph, the comparison is repeated with other radio ranges, with loops drawn a little
differently and with four equal circles.  Nearly the same loops (centres moved by up to 2 cm for clearance) with wheels, noise and
collision checks: ../robotarium/four_loops.py.

The two loops of Fig. 4 are played for every start on a grid of 1/2000 lap, with other ranges and with errors, and the same is done for
random pairs of loops that cross twice.  Needs g++.  Three minutes.

    python s18_four_loops.py [starts per lap, a divisor of 480] [seed]"""
import ctypes
import itertools
import os
import subprocess
import tempfile
import numpy as np
from options import counts, stop

HERE = os.path.dirname(os.path.abspath(__file__))
LOOPS = np.array([(-0.540, -0.105, 0.320, 0.431), (0.058, 0.502, 0.273, 0.227), (0.517, -0.077, 0.314, 0.286), (0.070, -0.681, 0.274, 0.227)])
RANGE = 0.30                                                       # metres; loops: centre x, y and half axes in metres
TICKS = 480                                                        # instants per lap
COARSE = 40, 60                                                    # starts per lap for the other readings; either alone misses good starts on some loops
SAME, TURNED = (1, 1, 1, 1), (1, -1, 1, -1)                        # everybody anticlockwise; robots 2 and 4 the other way round
WHOLE = np.ctypeslib.ndpointer(np.int32, flags="C")
REAL = np.ctypeslib.ndpointer(float, flags="C")
BYTES = np.ctypeslib.ndpointer(np.uint8, flags="C")


def compiled():
    out = os.path.join(tempfile.mkdtemp(), "four_loops.so")
    subprocess.run([os.environ.get("CXX", "g++"), "-O3", "-std=c++17", "-shared", "-fPIC", "-o", out, os.path.join(HERE, "s18_four_loops.cpp")], check=True)
    lib = ctypes.CDLL(out)
    lib.play_one.argtypes = [ctypes.c_int, BYTES, WHOLE, WHOLE, REAL]
    lib.search.argtypes = [ctypes.c_int, BYTES, WHOLE] + [ctypes.c_int] * 5 + [WHOLE]
    lib.search.restype = ctypes.c_double
    return lib


def in_range(loops, reach):
    """near[i, j, a, b]: are robots i and j in range when they are a and b ticks along their loops, both counted anticlockwise?"""
    angle = 2 * np.pi * np.arange(TICKS) / TICKS
    at = np.stack([np.c_[x + a * np.cos(angle), y + b * np.sin(angle)] for x, y, a, b in loops])
    return (np.hypot(*(at[:, None, :, None] - at[None, :, None]).transpose(4, 0, 1, 2, 3)) <= reach).astype(np.uint8)


class FourRobots:
    def __init__(self, lib, loops=LOOPS, reach=RANGE):
        self.lib, self.near = lib, in_range(loops, reach)
        self.pairs = [(i, j) for i, j in itertools.combinations(range(4), 2) if self.near[i, j].any()]

    def play(self, turn, start):
        """(peak, time mean) of the oldest news in the team, in laps.  start: in ticks."""
        age = np.zeros(2)
        self.lib.play_one(TICKS, self.near, np.array(turn, np.int32), np.array(start, np.int32), age)
        return age

    def best(self, turn, by_mean, steps, seed):
        """(value, starts) with the lowest peak or time mean found."""
        start = np.zeros(4, np.int32)
        return self.lib.search(TICKS, self.near, np.array(turn, np.int32), int(by_mean), TICKS // steps, 40, 300, seed, start), start

    def tolerant(self, turn, start, size, r, changes=300):
        """Moves the starts a little so that errors of up to `size` laps hurt least, judged by the mean peak over 24 fixed sets of errors."""
        errors = np.round(r.uniform(-size, size, (24, 4)) * TICKS)
        cost = lambda s: np.mean([self.play(turn, s + e)[0] for e in errors])
        now, value = start, cost(start)
        for _ in range(changes):
            trial = now + np.round(r.normal(0, 8, 4) * (r.random(4) < 0.5))
            other = cost(trial)
            now, value = (trial, other) if other <= value else (now, value)
        return now


def square(gap, radius=0.30):
    """four equal circles; neighbours in the list are neighbours in the square"""
    half = radius + gap / 2
    return np.array([(x * half, y * half, radius, radius) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))])


def other_readings(r):
    """(name, loops, range, largest expected ratio of the time means, starts per lap)"""
    for reach, limit in ((0.24, 0.6), (0.33, 0.6), (0.35, 0.6), (0.36, 0.7), (0.38, 0.7), (0.39, 0.95), (0.40, 0.95)):
        yield "fitted loops", LOOPS, reach, limit, COARSE + (96,) * (reach == 0.36)          # there the best places for the same turn are hard to find
    for case in range(5):
        moved = LOOPS + np.c_[r.uniform(-0.03, 0.03, (4, 2)), np.zeros((4, 2))]
        moved[:, 2:] *= r.uniform(0.95, 1.05, (4, 2))
        yield "loops moved %d" % (case + 1), moved, RANGE, 0.7, COARSE[:1]
    for gap in (0.16, 0.32):
        for beyond, limit in ((0.14, 0.6), (0.16, 0.95)):
            yield "circles, gap %.2f m" % gap, square(gap), gap + beyond, limit, COARSE


# ---- S18b: two loops -------------------------------------------------------------------------------------------------------
FINE = 2000                                                        # instants per lap, and starts tried
SQUARE = np.array([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)])                     # Fig. 4, unit: the side of the square
DIAMOND = np.array([(0.7, -0.6364), (1.3364, 0.0), (0.7, 0.6364), (0.0636, 0.0)])


def driven(corners):
    """FINE places along a closed line, evenly spaced, in the order of the corners"""
    closed = np.r_[corners, corners[:1]]
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(closed, axis=0).T))]
    return np.stack([np.interp(np.arange(FINE) / FINE * along[-1], along, closed[:, k]) for k in (0, 1)], 1)


def two_robots(a, b, reach):
    """(peak, time mean) of the older of the two robots' news, in laps, for each start of the second robot, in 1/FINE lap; inf if they
    never meet.  Both have the same news whenever they meet, so its age is the time since the last contact."""
    apart = np.empty((2, FINE))
    for start in range(FINE):
        met = np.flatnonzero(((a - np.roll(b, -start, 0)) ** 2).sum(1) <= reach**2)
        silent = np.diff(np.r_[met, met[:1] + FINE]) - 1 if len(met) else np.array([np.inf])
        apart[:, start] = silent.max() / FINE, (silent**2.0).sum() / 2 / FINE**2
    return apart


def random_loop(r, sizes, flattest):
    kind, size, angle = r.integers(3), r.uniform(*sizes), r.uniform(0, 2 * np.pi)
    a = 2 * np.pi * np.arange(200 if kind else 4) / (200 if kind else 4)
    corners = size * np.c_[np.cos(a), (r.uniform(flattest, 1) if kind == 2 else 1) * np.sin(a)]          # a square, a circle or an ellipse
    return corners @ np.array([(np.cos(angle), np.sin(angle)), (-np.sin(angle), np.cos(angle))])


def inside(points, corners):
    """which points lie inside a convex loop that runs anticlockwise"""
    edge = np.roll(corners, -1, 0) - corners
    away = points[:, None] - corners[None]
    return (edge[None, :, 0] * away[..., 1] - edge[None, :, 1] * away[..., 0] > 0).all(1)


def crossing_pairs(r, count, sizes, flattest):
    """For random pairs that cross twice: the larger share of a loop that lies inside the other, and peak and time mean with one robot
    turned round over those with the same turn, best starts for each.  inf: with the same turn the two never lose contact"""
    out = []
    while len(out) < count:
        a, b = random_loop(r, sizes, flattest), random_loop(r, sizes, flattest) + r.uniform(-2.2, 2.2, 2)
        p, q = driven(a), driven(b)
        in_b, in_a = inside(p, b), inside(q, a)
        if (in_b != np.roll(in_b, 1)).sum() == 2:
            reach = r.uniform(0.1, 0.3)
            same, turned = (two_robots(p, way, reach).min(1) for way in (q, q[::-1]))
            with np.errstate(divide="ignore"):
                out.append((max(in_b.mean(), in_a.mean()), *(turned / same)))
    return np.array(out).T


def figure_4(r, count):
    a, b = driven(SQUARE), driven(DIAMOND)
    print("Fig. 4, the unit of length is the side of the square: both turn the same way -> one turned round, best starts for each")
    ok = True
    for reach in (0.12, 0.16, 0.18, 0.24, 0.30):
        same, turned = (two_robots(a, way, reach) for way in (b, b[::-1]))
        (p, m), (q, k) = same.min(1), turned.min(1)
        print("   range %.2f   peak %.3f -> %.3f laps (x %.2f), time mean %.3f -> %.3f (x %.2f)" % (reach, p, q, q / p, m, k, k / m))
        if reach == 0.24:
            ok &= np.abs(np.subtract((p, m, q, k), (0.90, 0.40, 0.64, 0.22))).max() < 0.006
            for late in (0.01, 0.02, 0.03, 0.05):                  # both off schedule by up to this much, in the worst way
                shift = np.arange(-round(2 * late * FINE), round(2 * late * FINE) + 1)
                worst = [min(max(way[0, (start + shift) % FINE]) for start in np.flatnonzero(way[0] < 1.05 * way[0].min())) for way in (same, turned)]
                print("      both robots off by up to %.2f lap, starts chosen for it: peak at worst %.3f -> %.3f" % (late, *worst))
                ok &= late > 0.02 or worst[1] < 0.66
    for words, sizes, flattest in (("sizes .6 to 1.4", (0.6, 1.4), 0.45), ("sizes .9 to 1.1", (0.9, 1.1), 0.7)):
        share, peak, mean = crossing_pairs(r, count, sizes, flattest)
        print("%d random pairs that cross twice, %s, by the larger share of a loop inside the other: peak and time mean, turned over same" % (count, words))
        for low, high in ((0, 0.3), (0.3, 0.5), (0.5, 1)):
            k = (share >= low) & (share < high)
            print("   share %.1f to %.1f: %3d pairs, peak x %.2f in the median, %.2f at worst, higher by over 1%% in %d; time mean x %.2f in the median, %.2f at worst"
                  % (low, high, k.sum(), np.median(peak[k]), peak[k].max(), (peak[k] > 1.01).sum(), np.median(mean[k]), mean[k].max()), flush=True)
            ok &= low > 0 or peak[k].max() < 1.05
    return ok


def main(steps, seed):
    if TICKS % steps:
        stop("%d is not a divisor of %d" % (steps, TICKS), __doc__)
    lib = compiled()
    robots = FourRobots(lib)
    print("pairs that ever come into range:", ", ".join("%d-%d" % (i + 1, j + 1) for i, j in robots.pairs))
    found = {}
    for turn in itertools.product((1,), (1, -1), (1, -1), (1, -1)):
        found[turn] = robots.best(turn, False, steps, seed), robots.best(turn, True, steps, seed)
        print("directions %s   best peak found %.3f laps, best time mean found %.3f" % (" ".join("%+d" % d for d in turn), found[turn][0][0], found[turn][1][0]), flush=True)
    same, turned = ([value for value, _ in found[turn]] for turn in (SAME, TURNED))
    print("robots 2 and 4 turned round: peak %.2f -> %.2f laps, time mean %.2f -> %.2f" % (same[0], turned[0], same[1], turned[1]))
    ok = np.abs(np.subtract(same + turned, (1.17, 1.03, 0.85, 0.54))).max() < 0.01
    ok &= all(turned[judge] == min(f[judge][0] for f in found.values()) for judge in (0, 1))

    r = np.random.default_rng(seed)
    start = robots.tolerant(TURNED, found[TURNED][0][1], 0.03, r)
    print("starts moved to the middle of the contacts: peak %.3f laps, time mean %.3f" % tuple(robots.play(TURNED, start)))
    for size in (0.01, 0.02, 0.03):
        peak = [robots.play(TURNED, start + np.round(r.uniform(-size, size, 4) * TICKS))[0] for _ in range(300)]
        print("   every robot off schedule by its own fixed amount of up to %.2f lap: peak %.2f in the median, %.2f at worst of 300" % (size, np.median(peak), max(peak)))
    ok &= max(peak) < 1

    print("other ranges and loops, best starts found for each: all the same way -> robots 2 and 4 turned round")
    for name, loops, reach, limit, grids in other_readings(r):
        robots = FourRobots(lib, loops, reach)
        peak, mean = ([min(robots.best(turn, by_mean, steps, seed)[0] for steps in grids) for turn in (SAME, TURNED)] for by_mean in (False, True))
        print("   %-20s range %.2f m   peak %.2f -> %.2f laps (x %.2f), time mean %.2f -> %.2f (x %.2f)"
              % (name, reach, *peak, peak[1] / peak[0], *mean, mean[1] / mean[0]), flush=True)
        ok &= peak[1] < 0.85 * peak[0] and mean[1] < limit * mean[0]
    return ok & figure_4(r, 60)


if __name__ == "__main__":
    raise SystemExit(not main(*counts(__doc__, 60, 0)))
