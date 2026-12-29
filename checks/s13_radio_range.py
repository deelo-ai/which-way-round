"""S13: square grids with a radio range.
  1. Peak of the pattern of S12, max(k, m) / 2 - 2h, and of the published same-turn rule, played from the positions by grids_player.py.
  2. A lower limit for every strategy, as a shortest path over all directions, and how far the pattern is above it.
  3. Attack on "whoever meets every neighbour in every lap gains at most .0095 laps": random changes of all speeds inside the lap.
  4. On very large grids waves are fresher than the pattern (large_grid_waves.py).
About 30 seconds.

    python s13_radio_range.py [changes tried per grid in part 3] [seed]"""
import heapq
import numpy as np
from circle_grids import opposite_turns, same_turn
from grids_player import Drive, staleness
import large_grid_waves
from options import counts

MOVE = [(1, 0), (0, 1), (-1, 0), (0, -1)]                          # east, north, west, south: a quarter lap apart anticlockwise


def sizes(D, R):
    """Laps, for circles whose centres are D apart:
    h: half of a contact in the pattern;  a, b: most that one hand-over can save between robots that turn the same way / opposite ways;
    A: farthest from the nearest point that a robot can be in contact at all."""
    a = np.arccos((D - R) / 2) / np.pi
    b = np.arccos((D * D + 4 - R * R) / (4 * D)) / np.pi if R * R <= D * D - 4 else np.arcsin(R / D) / np.pi
    return a / 2, a, b, np.arccos((D * D + 1 - (1 + R) ** 2) / (2 * D)) / (2 * np.pi)


def half_lap_contact(D, R):
    """How long two robots stay in contact that turn the same way half a lap apart.  This is b, unless R^2 > D^2 - 4."""
    return np.arccos((D * D + 4 - R * R) / (4 * D)) / np.pi


def sizes_seen(D, R, points=1201):
    """The same four numbers measured on a fine grid of pairs of positions.  u, v: laps past the nearest point, giver and receiver."""
    u, v = np.meshgrid(*[2 * np.pi * np.linspace(-0.2, 0.2, points)] * 2, indexing="ij")
    out = []
    for sense in (1, -1):                                          # 1: both turn the same way, so they pass each other in opposite directions
        near = np.hypot(D - np.cos(u) - np.cos(v), np.sin(u) + sense * np.sin(v)) <= R
        out.append((near, (v - u)[near].max() / (2 * np.pi)))
    mirror = np.linspace(0, 0.25, 100001)
    return mirror[D - 2 * np.cos(2 * np.pi * mirror) <= R].max(), out[0][1], out[1][1], np.abs(u[out[0][0] | out[1][0]]).max() / (2 * np.pi)


def relay(k, m, starts, arrived, D, R):
    """Least time of a relay: quarter laps between nearest points minus the most every hand-over can save, all directions free.
    starts: (time, x, y, turn, contact at which the robot stands).  At the last hand-over only the giver can be early, by A."""
    _, a, b, A = sizes(D, R)
    heap, done, best = list(starts), set(), np.inf
    heapq.heapify(heap)
    while heap and heap[0][0] - A < best:
        time, x, y, turn, enter = heapq.heappop(heap)
        if (x, y, turn, enter) in done:
            continue
        done.add((x, y, turn, enter))
        for leave, (dx, dy) in enumerate(MOVE):
            there = x + dx, y + dy
            if leave == enter or not (0 <= there[0] < k and 0 <= there[1] < m):
                continue
            then = time + (leave - enter) * turn % 4 / 4
            if arrived(*there):
                best = min(best, then - A)
            else:
                for next_turn in (1, -1):
                    heapq.heappush(heap, (then - (a if next_turn == turn else b), *there, next_turn, (leave + 2) % 4))
    return best


def limit(k, m, D, R):
    """No strategy has a smaller peak.  Needs A < 1/8, so that a robot's contacts do not overlap."""
    _, a, b, A = sizes(D, R)
    k, m = max(k, m), min(k, m)
    corner = -np.inf
    if m > 1:                                                      # a corner robot has just left the second of its two contacts
        corner = relay(k, m, [(-A, 0, 0, 1, 1), (-A, 0, 0, -1, 0)], lambda x, y: (x, y) == (k - 1, m - 1), D, R)
    alone = 1 - A - b * min(m - 1, 2)                              # a robot of the outer column without help (S12)
    if k == 2:
        return max(corner, alone - A)
    column = relay(k, m, [(alone - max(a, b), 1, y, turn, 2) for y in range(m) for turn in (1, -1)], lambda x, y: x == k - 1, D, R)
    return max(corner, column)


def played(team, D, R):
    """Peak of everybody at one lap per time unit, from the positions."""
    centres, turn, start = team
    return staleness([Drive([0.0, 1.0], [s, s + d], 1.0) for s, d in zip(start, turn)], centres * D / 2.02, R)[0]


def attack(k, m, tries, r, knots=8):
    """Smallest peak found minus the peak of the pattern, when speeds change inside the lap.  At `knots` instants of the lap every robot is a
    little before or behind its place in the pattern; the fastest stretch of all is driven at top speed, which sets the time for a lap."""
    centres, turn, start = opposite_turns(k, m)
    n, t = k * m, np.arange(knots + 1) / knots

    def peak(shift):
        laps = t + np.c_[shift, shift[:, 0]]
        step = np.diff(laps, axis=1)
        if step.min() <= 0:
            return np.inf
        period = step.max() * knots
        return staleness([Drive(t * period, s + d * x, period) for s, d, x in zip(start, turn, laps)], centres, 0.25)[0]
    shift = np.zeros((n, knots))
    pattern = now = best = peak(shift)
    for i in range(tries):
        trial = shift + np.where(r.random(shift.shape) < 2 / n, r.normal(0, 0.02 * 0.1 ** (i / tries), shift.shape), 0)
        value = peak(trial)
        if value <= now + 0.003 * (1 - i / tries):
            shift, now, best = trial, value, min(best, value)
    return best - pattern


if __name__ == "__main__":
    tries, seed = counts(__doc__, 300, 0)
    ok, worst = True, 0.0
    settings = [(2.02, 0.25), (2.02, 0.10), (2.02, 0.05), (2.10, 0.30), (2.00, 0.40)]
    for D, R in settings:
        h, a, b, A = sizes(D, R)
        ok &= np.abs(np.array(sizes(D, R)) - sizes_seen(D, R)).max() < 1e-3
        for k, m in ((2, 1), (6, 1), (2, 2), (3, 2), (5, 3), (3, 5), (4, 4), (7, 7)):
            same = (k + m) / 2 - (0.75 if min(k, m) > 1 else 0.5) - half_lap_contact(D, R)
            worst = max(worst, abs(played(opposite_turns(k, m), D, R) - (max(k, m) / 2 - 2 * h)), abs(played(same_turn(k, m), D, R) - same))
    print("1. 8 grids, 5 distances and ranges: peak max(k, m)/2 - 2h, same turn (k + m)/2 - 3/4 - b' (rows: k/2 - b'), with b' the\n   contact time of two robots half a lap apart; largest difference %.1e laps" % worst)
    ok &= worst < 1e-6

    print("2. squares, circles .02 apart: peak of the pattern / lower limit for every strategy / same turn, half a lap apart")
    for k in (2, 3, 4, 7, 11, 15, 31):
        text = []
        for R in (0.05, 0.10, 0.25):
            h, a, b, A = sizes(2.02, R)
            low, closed = limit(k, k, 2.02, R), k / 2 - 2 * A - (2 * k - 3) * b
            ok &= abs(low - closed) < 1e-9
            text.append("range %.2f: %6.3f / %6.3f / %6.3f" % (R, k / 2 - 2 * h, low, k - 0.75 - b))
        print("   %2d x %-2d  %s" % (k, k, "   ".join(text)))
    print("   the limit is k/2 - 2A - (2k - 3) b in all these cases.  Row of 11: pattern %.3f, limit %.3f" % (5.5 - 2 * sizes(2.02, 0.25)[0], limit(11, 1, 2.02, 0.25)))

    r = np.random.default_rng(seed)
    h, _, _, A = sizes(2.02, 0.25)
    gains = [attack(k, m, tries, r) for k, m in ((3, 1), (2, 2), (3, 2), (3, 3))]
    print("3. speeds changed at random, %d tries on each of 4 grids: best peak minus that of the pattern %+.4f laps; the limit is %+.4f" % (tries, min(gains), -2 * (A - h)))
    ok &= min(gains) > -2 * (A - h)

    waves, slowest, fastest, one_speed = large_grid_waves.compare(230)
    print("4. 461 x 461: waves at most %.2f laps for all pairs, one common speed with opposite turns %.2f" % (waves, one_speed))
    ok &= waves < one_speed - 0.9 and fastest < 1 + 1e-6 and slowest > 0
    raise SystemExit(not ok)
