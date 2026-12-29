"""S15d: every way to join a few equal circles on a square grid, point contacts.  The least possible peak and how to reach it.
  1. From above: one constant common speed with every choice of directions, places such that all neighbours meet once a lap, played
     from the positions.
  2. From below, for all strategies: a robot leaves a contact point at time e and is back there a lap later at the earliest.  So for
     each choice of directions shortest paths tell how old news of it must become somewhere before anything newer can arrive.
The two agree on every layout, so the least peak is known exactly.  Prints the lookup table and the plans that neither simple rule
gives.  A few seconds; up to 8 circles about two minutes.

    python s15_small_layouts.py [most circles, 2 to 8]"""
import heapq
import itertools
import numpy as np
from circle_grids import STEP, neighbours, peak, two_colours, with_all_meetings
from options import counts, stop

MOVE = [(1, 0), (0, 1), (-1, 0), (0, -1)]                          # east, north, west, south: contact points, a quarter lap apart
HOW_MANY = {2: 1, 3: 2, 4: 5, 5: 12, 6: 35, 7: 108, 8: 369}          # layouts of n circles, a known sequence of numbers
KNOWN = {6: (36, 14, 5), 7: (96, 44, 23), 8: (280, 151, 101)}       # layouts of 2 to 6, 7, 8 circles: opposite best, only same best, neither


def shapes(n):
    """All ways to join n cells of the square grid, up to turning and mirroring."""
    found = {((0, 0),)}
    for _ in range(n - 1):
        found = {upright(cells + ((x + dx, y + dy),)) for cells in found for x, y in cells for dx, dy in MOVE if (x + dx, y + dy) not in cells}
    return sorted(found)


def upright(cells):
    """One and the same choice among the eight ways to lay a shape down: wide rather than high, then the first in order."""
    ways = []
    for mirror in (1, -1):
        turned = [(mirror * x, y) for x, y in cells]
        for _ in range(4):
            turned = [(-y, x) for x, y in turned]
            left, low = min(x for x, _ in turned), min(y for _, y in turned)
            ways.append(tuple(sorted((x - left, y - low) for x, y in turned)))
    return min(ways, key=lambda way: (max(y for _, y in way), way))


def reached(cells, turn):
    """Peak in laps at one common speed with these directions; None if the places do not fit together or a pair would never meet."""
    team = with_all_meetings(STEP * np.array(cells, float), np.array(turn))
    return None if team is None else peak(team, 4)


def limit(cells, turn):
    """No strategy with these directions has a lower peak (laps).  After robot s has left its contact point p, its news can next go
    out at a contact q, after the part of a lap from p to q or a whole lap if q is p, and then needs at least the shortest relay."""
    index = {cell: i for i, cell in enumerate(cells)}
    friends = [{side: index[x + dx, y + dy] for side, (dx, dy) in enumerate(MOVE) if (x + dx, y + dy) in index} for x, y in cells]

    def leg(robot, enter, leave):
        return (leave - enter) * turn[robot] % 4

    def relay(robot, enter):
        """quarter laps until each robot can have news that `robot` gets at its contact `enter`"""
        first, done, todo = {}, set(), [(0, robot, enter)]
        while todo:
            time, r, at = heapq.heappop(todo)
            if (r, at) not in done:
                done.add((r, at))
                first.setdefault(r, time)
                for side, other in friends[r].items():
                    if side != at:
                        heapq.heappush(todo, (time + leg(r, at, side), other, (side + 2) % 4))
        return first

    worst = 0
    for s in range(len(cells)):
        onward = {q: relay(other, (q + 2) % 4) for q, other in friends[s].items()}
        for p, r in itertools.product(friends[s], range(len(cells))):
            if r != s:
                worst = max(worst, min((leg(s, p, q) or 4) + onward[q].get(r, np.inf) for q in friends[s]))
    return worst / 4


def code(cells):
    """The shape as text, rows from top to bottom."""
    wide, high = (max(c[axis] for c in cells) for axis in (0, 1))
    return "/".join("".join("o" if (x, y) in cells else "." for x in range(wide + 1)) for y in range(high, -1, -1))


def drawing(cells, turn):
    """+ anticlockwise, - clockwise, and the contact point at which the robot starts."""
    start = with_all_meetings(STEP * np.array(cells, float), np.array(turn))[2]
    wide, high = (max(c[axis] for c in cells) for axis in (0, 1))
    lines = []
    for y in range(high, -1, -1):
        row = below = ""
        for x in range(wide + 1):
            here = (x, y) in cells
            i = cells.index((x, y)) if here else None
            row += "(%s%s)" % ("+-"[turn[i] < 0], "ENWS"[round(4 * start[i]) % 4]) if here else "    "
            row += "--" if here and (x + 1, y) in cells else "  "
            below += "  |   " if here and (x, y - 1) in cells else "      "
        lines += [row.rstrip(), below.rstrip()]
    return "\n".join("      " + text for text in lines[:-1])


def study(cells):
    """(least peak, opposite turns, same turn, limit for all strategies, best directions with the fewest clockwise robots)"""
    n = len(cells)
    turns = list(itertools.product((1, -1), repeat=n))
    found = [(value, t.count(-1), t) for t in turns for value in [reached(cells, t)] if value is not None]
    best = min(found)
    centres = STEP * np.array(cells, float)
    return best[0], reached(cells, two_colours(centres)), reached(cells, np.ones(n, int)), min(limit(cells, t) for t in turns), best[2]


if __name__ == "__main__":
    most, = counts(__doc__, 6)
    if not 2 <= most <= 8:
        stop("from two to eight circles", __doc__)
    ok, total, special, table = True, np.zeros(3, int), [], {}
    for n in range(2, most + 1):
        layouts = shapes(n)
        ok &= len(layouts) == HOW_MANY[n]
        for cells in layouts:
            assert len(neighbours(STEP * np.array(cells, float))) >= n - 1
            best, opposite, same, low, turn = study(cells)
            ok &= best == low
            kind = 0 if opposite == best else 1 if same == best else 2
            total[kind] += 1
            table.setdefault((n, best, "either" if opposite == same == best else ("opposite", "same", "special")[kind]), []).append(code(cells))
            if kind == 2:
                special.append((cells, best, opposite, same, turn))
        print("%d circles: %d layouts; so far opposite turns best in %d, only the same turn in %d, neither in %d; limit reached in all: %s"
              % (n, len(layouts), *total, ok), flush=True)
        if n in KNOWN:
            ok &= tuple(total) == KNOWN[n]
    if most <= 6:
        print("\nleast peak in laps, rule that reaches it, layouts (rows from top to bottom)")
        for (n, best, rule), names in sorted(table.items()):
            print("  %d  %.2f  %-8s  %s" % (n, best, rule, "  ".join(names)))
    print("\nneither rule is best (+ anticlockwise, - clockwise, start at the East, North, West or South point)")
    for cells, best, opposite, same, turn in special[:5]:
        print("\n  %s   %.2f laps; opposite %.2f, same %.2f\n%s" % (code(cells), best, opposite, same, drawing(cells, turn)))
    raise SystemExit(not ok)
