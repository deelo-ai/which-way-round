"""S15: where turning opposite ways does not help.  Point contacts, one common speed, everything played from the positions.
  1. Honeycomb patches: opposite turns are staler than the same turn half a lap apart.
  2. Trees: whatever the directions, the peak is at least half the number of robots on the longest route.  Rows reach this either
     way; on staircases opposite turns need 3/4 (n - 2) + 1 laps.  Random trees of circles, with the best of all directions.
  3. Square grids with one robot missing: opposite turns stay ahead, the hole costs at most 3/4 lap.
In a tree all pairs have to meet, and with frozen places the directions decide where everybody is; so trying all directions gives the best
common speed.  About 30 seconds.

    python s15_other_layouts.py [random trees] [seed]"""
import itertools
import numpy as np
from circle_grids import STEP, neighbours, opposite_turns, peak, two_colours, with_all_meetings
from options import counts


def honeycomb(rings):
    """Circles at the corners of a hexagonal patch of hexagons, so that every circle has up to three neighbours."""
    corners = set()
    for q, r in itertools.product(range(1 - rings, rings), repeat=2):
        if abs(q + r) < rings:
            corners |= {(2 * q + r + x, 3 * r + y) for x, y in ((0, 2), (1, 1), (1, -1), (0, -2), (-1, -1), (-1, 1))}
    return STEP * np.array(sorted(corners)) * (np.sqrt(3) / 2, 1 / 2)


def both_rules(centres, ticks):
    """Peaks in laps: (neighbours turn opposite ways, all the same way)."""
    colour = two_colours(centres)
    return tuple(peak(with_all_meetings(centres, turn), ticks) for turn in (colour, np.ones(len(centres), int)))


def staircase(n):
    """One step to the right, one step up, and so on."""
    return STEP * np.c_[(np.arange(n) + 1) // 2, np.arange(n) // 2].astype(float)


def random_tree(n, r):
    """n cells of the square grid that hang together without a loop; no two circles are next to each other unless joined."""
    cells = {(0, 0)}
    while len(cells) < n:
        x, y = sorted(cells)[r.integers(len(cells))]
        dx, dy = [(1, 0), (0, 1), (-1, 0), (0, -1)][r.integers(4)]
        new = x + dx, y + dy
        if new not in cells and sum((new[0] + a, new[1] + b) in cells for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))) == 1:
            cells.add(new)
    return STEP * np.array(sorted(cells), float)


def longest_route(centres):
    """Robots on the longest route of a tree, both ends included."""
    n = len(centres)
    far = np.full((n, n), 10 ** 6)
    np.fill_diagonal(far, 0)
    for i, j in neighbours(centres):
        far[i, j] = far[j, i] = 1
    for k in range(n):
        far = np.minimum(far, far[:, k:k + 1] + far[k:k + 1])
    return far.max() + 1


if __name__ == "__main__":
    trees, seed = counts(__doc__, 300, 0)
    ok = True

    print("1. honeycombs: circles, opposite turns, same turn (laps)")
    for rings in range(1, 7):
        centres = honeycomb(rings)
        opposite, same = both_rules(centres, 12)
        print("   %4d  %6.3f  %6.3f   %+.0f%%" % (len(centres), opposite, same, 100 * (opposite / same - 1)))
        ok &= rings == 1 or (abs(opposite - (8 * rings - 3) / 3) < 1e-9 and abs(same - (2 * rings - 1 / 3)) < 1e-9)

    lengths = range(3, 21)
    ok &= all(both_rules(STEP * np.c_[np.arange(n), 0 * np.arange(n)], 4) == (n / 2, n / 2) for n in lengths)
    ok &= all(both_rules(staircase(n), 4) == (0.75 * (n - 2) + 1, n / 2 + 0.25 * (n % 2)) for n in lengths)
    print("2. rows of 3 to 20: n/2 both ways; staircases: opposite 3/4 (n - 2) + 1, same turn n/2 (odd n: + 1/4): %s" % ok)
    r = np.random.default_rng(seed)
    found = []
    for _ in range(trees):
        centres = random_tree(int(r.integers(5, 10)), r)
        n = len(centres)
        best = min(peak(with_all_meetings(centres, np.r_[1, turns]), 4) for turns in itertools.product((1, -1), repeat=n - 1))
        found.append((longest_route(centres) / 2, best, *both_rules(centres, 4)))
    low, best, opposite, same = np.array(found).T
    ok &= (best >= low - 1e-9).all()
    print("   %d random trees of 5 to 9 robots: best directions / limit %.2f to %.2f; opposite turns fresher than the same turn in %d, staler in %d, equal in %d"
          % (trees, (best / low).min(), (best / low).max(), (opposite < same).sum(), (opposite > same).sum(), (opposite == same).sum()))

    print("3. k x k grids with one robot missing, every place tried: most extra laps, worst opposite turns, best same turn")
    for k in (5, 7, 9):
        full = opposite_turns(k, k)[0]
        peaks = np.array([both_rules(np.delete(full, i, 0), 4) for i in range(k * k)])
        print("   %d x %d  %.2f  %.2f  %.2f" % (k, k, peaks[:, 0].max() - k / 2, peaks[:, 0].max(), peaks[:, 1].min()))
        ok &= peaks[:, 0].max() == k / 2 + 0.75 and peaks[:, 0].max() < peaks[:, 1].min()
    raise SystemExit(not ok)
