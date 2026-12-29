"""S13d: on a very large square grid with a radio range, waves are fresher than opposite turns at one common speed.

All robots turn as in the pattern of S12, but each ring of robots around the centre has a clock of its own that says where in the
pattern it is: robot (x, y) is at centre + ((-1)^x cos 2 pi c, (-1)^y sin 2 pi c) with c = clock of ring max(|x|, |y|).  While a wave
runs outwards every ring is a little ahead of the ring inside it, so that news is handed over early in every window; while a wave runs
inwards it is the other way round.  This saves SAVED laps at five of every nine hand-overs.  Between the two waves a ring drives slowly
until its clock is behind by the right amount.  The clock never runs faster than time, so nobody exceeds top speed.

Checked here: the clocks, the contacts found from the positions, and an upper limit for the age of all news between all pairs of
robots: longest way to the centre + longest way from there + one period.  The waves win from about 410 robots per side on.

    python large_grid_waves.py [odd sides ...]"""
import sys
import numpy as np
from options import stop

STEP, RANGE = 2.02, 0.25
BLOCK, STRAIGHT, SAVED = 9, 2, 0.038                               # after every BLOCK rings 2 x STRAIGHT hops save nothing: there the two waves meet
FROM, UNTIL = 0.66, 1.59                                           # laps after a wave has reached the inner / outer hop of a ring in which its clock keeps its lead
PERIOD = BLOCK - 2 * SAVED * (BLOCK - 2 * STRAIGHT)
STEPS = 512                                                        # instants per lap at which contacts are looked for


def clocks(rings):
    """For every ring 0..rings its breakpoints (time, clock - time) over more than one period."""
    hop = np.arange(1, rings + 1)
    place = (hop - 1) % BLOCK
    saved = np.r_[0, np.where((place < STRAIGHT) | (place >= BLOCK - STRAIGHT), 0, SAVED)]
    lead = np.cumsum(saved)
    reached = np.r_[-0.5, (hop - 1) / 2 - lead[:-1] - saved[1:] / 2]                 # the outward wave crosses the hop into ring r
    reached = np.r_[reached, reached[-1] + 0.5]
    out = []
    for r in range(rings + 1):
        many = int(reached[r + 1] / PERIOD) + 5
        n = np.arange(-many, 5)
        outward = np.c_[n * PERIOD + reached[r] + FROM, n * PERIOD + reached[r + 1] + UNTIL, lead[r] - n * PERIOD]
        n = np.arange(-5, many)
        inward = np.c_[n * PERIOD - reached[r + 1] - 0.09, n * PERIOD - reached[r] + 0.84, -lead[r] - n * PERIOD]
        keep = np.r_[outward, inward]
        keep = keep[(keep[:, 1] > -2 * PERIOD) & (keep[:, 0] < 3 * PERIOD)]
        t, s = [], []
        for start, end, level in keep[keep[:, 0].argsort()]:
            if not t:
                level -= np.floor(level)
            else:
                fall = (s[-1] - level) % 1.0                       # whole laps do not matter
                fall = fall if 1e-7 < fall < 1 - 1e-7 else 0.0
                if fall and start - t[-1] < fall:
                    raise ValueError("ring %d has no time to fall back" % r)
                level = s[-1] - fall
                start = max(start, t[-1] + 1e-9)
            t += [start, max(end, start + 1e-9)]
            s += [level, level]
        out.append((np.array(t), np.array(s)))
    return out


def contacts(rings, clock):
    """List of (instant, robots a, robots b): the pairs that come into range or are about to leave it at this instant."""
    side = 2 * rings + 1
    x, y = np.meshgrid(np.arange(-rings, rings + 1), np.arange(-rings, rings + 1), indexing="ij")
    ring, name = np.maximum(abs(x), abs(y)), np.arange(side * side).reshape(side, side)
    near, far = (slice(0, -1), slice(None)), (slice(1, None), slice(None))
    kinds = {}
    for axis, along in enumerate((x, y)):
        a, b = (near, far) if axis == 0 else (near[::-1], far[::-1])
        kind = np.stack([ring[a], ring[b], np.full_like(ring[a], axis), along[a] % 2], -1).reshape(-1, 4)
        order = np.lexsort(kind.T)
        cut = np.flatnonzero((np.diff(kind[order], axis=0) != 0).any(1)) + 1
        for block in np.split(order, cut):
            kinds[tuple(kind[block[0]])] = name[a].ravel()[block], name[b].ravel()[block]
    events, cos, sin = [], np.cos(2 * np.pi * clock), np.sin(2 * np.pi * clock)
    for (r1, r2, axis, odd), (a, b) in kinds.items():
        along, across = (cos, sin) if axis == 0 else (sin, cos)
        sign = -1 if odd else 1
        on = (STEP - sign * (along[r1] + along[r2])) ** 2 + (across[r1] - across[r2]) ** 2 <= RANGE ** 2
        change = np.flatnonzero(on & ~np.roll(on, 1)), np.flatnonzero(on & ~np.roll(on, -1))
        events += [(int(t), a, b) for t in np.unique(np.concatenate(change))]
    return sorted(events, key=lambda e: e[0])


def longest_way(events, instants, robots, hub, moment, backwards):
    """Instants after `moment` until news of the hub robot has reached everybody; backwards: before `moment` when everybody's news had
    to start in order to be there."""
    when = np.full(robots, 10 ** 9)
    when[hub] = 0
    order, period = events[::-1] if backwards else events, 0
    while when.max() == 10 ** 9 or period * instants <= when.max():
        for t, a, b in order:
            now = (moment - t if backwards else t - moment) + period * instants
            if now >= 0:
                got = np.minimum(when[a], when[b]) <= now
                when[a] = np.where(got, np.minimum(when[a], now), when[a])
                when[b] = np.where(got, np.minimum(when[b], now), when[b])
        period += 1
    return when.max()


def compare(rings, moment=0.75):
    """(upper limit for the age of all news, least and largest speed, peak of one common speed), in laps at top speed."""
    plan = clocks(rings)
    instants = round(PERIOD * STEPS)
    t = np.arange(2 * instants + 1) * PERIOD / instants
    clock = np.array([t + np.interp(t, *c) for c in plan])
    speed = np.diff(clock) / np.diff(t)
    laps = clock[:, instants] - clock[:, 0]
    if np.abs(laps - np.round(laps)).max() > 1e-6 or np.abs(clock[:, instants:] - clock[:, :instants + 1] - laps[:, None]).max() > 1e-6:
        raise ValueError("a ring does not repeat its drive")
    events = contacts(rings, clock[:, :instants])
    side = 2 * rings + 1
    hub, at = side * rings + rings, round(moment * STEPS)
    ways = [longest_way(events, instants, side * side, hub, at, backwards) for backwards in (False, True)]
    return sum(ways) * PERIOD / instants + PERIOD, speed.min(), speed.max(), side / 2 - np.arccos((STEP - RANGE) / 2) / np.pi


if __name__ == "__main__":
    for word in sys.argv[1:]:
        if not word.isdecimal() or int(word) < 21 or int(word) % 2 == 0:
            stop("not an odd whole number from 21 on: " + word, __doc__)
    for side in map(int, sys.argv[1:] or (301, 401, 461, 601)):
        print("%d x %d: waves at most %.2f laps for all pairs (speeds %.2f to %.6f of top speed); one common speed %.2f" % (side, side, *compare(side // 2)))
