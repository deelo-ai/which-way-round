"""S12: square grids on which neighbours turn opposite ways, point contacts.
  1. The peak is max(k, m) / 2 laps, played from the positions for all grids up to 12 x 12; the published rule (everybody turns the
     same way, neighbours half a lap apart) needs (k + m) / 2 - 3/4 (no more than that: Acevedo et al. 2013, eq. 6), between opposite corners.
  2. The two steps of the proof that no strategy does better, each recomputed as a shortest path: whatever the directions, some robot
     of the outer column gets no help from its column, and crossing the other columns takes (k - 2) / 2 laps.
  3. A search through all strategies on small grids, which knows nothing of the proof.  Time is cut into quarter laps.  Rounding the
     meeting times of any real strategy down to ticks keeps every drive legal, the order of meetings, and "news is at most N ticks
     old".  So if no plan in ticks keeps the news within N ticks, no strategy keeps it within N / 4 laps.
  4. The limit is about circling robots, not about calls: two schedules of calls in four repeating rounds that robots on circles
     cannot drive, and that need fewer rounds than 2 max(k, m).  Also the rounds the pattern needs from its best and worst start.
Needs scipy (its integer programs).  About 20 seconds; with "more", part 1 goes up to 20 x 20 and part 3 takes three more grids (minutes).

    python s12_opposite_turns.py [more]"""
import itertools
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix
from circle_grids import opposite_turns, peak, same_turn
from options import flag

EAST, NORTH, WEST, SOUTH = range(4)                                # contact points, a quarter lap apart anticlockwise
MOVE = [(1, 0), (0, 1), (-1, 0), (0, -1)]
SMALL = [(2, 2), (3, 1), (3, 2), (3, 3), (4, 1), (4, 3), (4, 4)]    # grids of part 3
SLOWER = [(4, 2), (5, 1), (5, 2)]
# part 4: for every pair of neighbours the rounds, 0 to 3, in which it calls; cells column by column, each with its eastern and then
# its northern neighbour.  In the first every pair calls once in four rounds, in the second some call twice.  Found by a solver.
FREE_CALLS = {(2, 5): "0 1 0 3 0 2 1 0 1 1 2 3 0", (4, 4): "13 02 3 1 3 02 13 0 2 1 0 1 2 0 13 2 3 0 3 2 13 02 1 02"}


# ---- 2. the two steps of the proof ----------------------------------------------------------------------------------------------
def leg(turn, enter, leave):
    """Quarter laps from one contact point to another."""
    return (leave - enter) * turn % 4


def help_from_column(turns, s):
    """Quarter laps after robot s of a column has left its east point until another robot of the column can be at its own east point
    with news of s from after that moment.  News climbs up or down; turning back never helps, it would pass the same robots again."""
    best = np.inf
    for step, leave, enter in ((1, NORTH, SOUTH), (-1, SOUTH, NORTH)):
        time, r = leg(turns[s], EAST, leave), s + step
        while 0 <= r < len(turns):
            best = min(best, time + leg(turns[r], enter, EAST))
            time += leg(turns[r], enter, leave)
            r += step
    return best


def always_one_without_help(m):
    """For all directions of a column of m robots: is there a robot whose own next passage, a lap later, is at least as early as any help?"""
    return all(any(help_from_column(turns, s) >= 4 for s in range(m)) for turns in itertools.product((1, -1), repeat=m))


def shortest(k, m, starts, arrived, turns=(1, -1)):
    """Quarter laps until news reaches a robot (x, y) with arrived(x, y), if every robot on the way may turn in any way in `turns`.
    starts: {(x, y, contact point at which robot (x, y) gets the news): quarter laps}."""
    todo, done = dict(starts), set()
    while todo:
        (x, y, enter), time = min(todo.items(), key=lambda item: item[1])
        del todo[x, y, enter]
        if arrived(x, y):
            return time
        done.add((x, y, enter))
        for leave, (dx, dy) in enumerate(MOVE):
            there = (x + dx, y + dy, (leave + 2) % 4)
            if leave != enter and 0 <= there[0] < k and 0 <= there[1] < m and there not in done:
                todo[there] = min(todo.get(there, np.inf), time + min(leg(turn, enter, leave) for turn in turns))


def crossing(k, m):
    """From the west point of any robot of column 1 to the point where column k - 1 is met, all directions free."""
    return shortest(k, m, {(1, y, WEST): 0 for y in range(m)}, lambda x, y: x == k - 1)


def corner_to_corner(k, m):
    """Everybody anticlockwise: news of the lower left robot from just after its north contact, until it is in the upper right corner."""
    return shortest(k, m, {(1, 0, WEST): 3, (0, 1, SOUTH): 4}, lambda x, y: (x, y) == (k - 1, m - 1), turns=(1,))


# ---- 3. all strategies on small grids -------------------------------------------------------------------------------------------
class Rules:
    """Yes-or-no unknowns and rules of the form "at least one of these holds"."""

    def __init__(self):
        self.count, self.row, self.column, self.sign, self.least = 0, [], [], [], []

    def unknown(self):
        self.count += 1
        return self.count - 1

    def one_of(self, holds, fails=()):
        self.row += [len(self.least)] * (len(holds) + len(fails))
        self.column += [*holds, *fails]
        self.sign += [1] * len(holds) + [-1] * len(fails)
        self.least.append(1 - len(fails))

    def solvable(self):
        matrix = csr_matrix((self.sign, (self.row, self.column)), (len(self.least), self.count))
        r = milp(np.zeros(self.count), constraints=LinearConstraint(matrix, self.least, np.inf), integrality=np.ones(self.count), bounds=Bounds(0, 1))
        if r.status not in (0, 2):
            raise RuntimeError("the solver stopped without an answer: " + r.message)
        return r.status == 0


def plan_exists(k, m, oldest, horizon):
    """Can some strategy keep all news at most `oldest` ticks (quarter laps) old during `horizon` ticks?  Everybody knows everything at
    tick 0, any directions, any starting places.  In a tick a robot moves on to its next contact point or stays; it may meet at both ends."""
    rules, cells = Rules(), list(itertools.product(range(k), range(m)))
    clockwise = {c: rules.unknown() for c in cells}
    at = {(c, t, p): rules.unknown() for c in cells for t in range(horizon + 1) for p in range(4)}
    for c, t in itertools.product(cells, range(horizon + 1)):
        rules.one_of([at[c, t, p] for p in range(4)])
        for p, q in itertools.combinations(range(4), 2):
            rules.one_of([], [at[c, t, p], at[c, t, q]])
        for p in range(4) if t else ():                            # where the robot was a tick ago
            rules.one_of([at[c, t - 1, p], at[c, t - 1, (p - 1) % 4], clockwise[c]], [at[c, t, p]])
            rules.one_of([at[c, t - 1, p], at[c, t - 1, (p + 1) % 4]], [at[c, t, p], clockwise[c]])
    met, friends = {}, {c: [] for c in cells}
    for (x, y), side in itertools.product(cells, (EAST, NORTH)):
        c, d = (x, y), (x + MOVE[side][0], y + MOVE[side][1])
        if d in friends:
            friends[c].append(d)
            friends[d].append(c)
            for t in range(horizon + 1):
                met[c, d, t] = met[d, c, t] = rules.unknown()
                rules.one_of([at[c, t, side]], [met[c, d, t]])
                rules.one_of([at[d, t, side + 2]], [met[c, d, t]])
    known = {}

    def knows(r, s, t, date):
        """After the meetings of tick t robot r has news of s from tick `date` or later: True, False or an unknown."""
        if date <= 0 or date > t or r == s:
            return date <= t
        if (r, s, t, date) not in known:
            known[r, s, t, date] = rules.unknown()
        return known[r, s, t, date]

    for r, s in itertools.permutations(cells, 2):
        for t in range(1, horizon + 1):
            for date in range(max(1, t - oldest), t + 1):
                before, ways = knows(r, s, t - 1, date), []
                if before is not False:
                    ways.append(before)
                for giver in friends[r]:
                    has = knows(giver, s, t if giver == s else t - 1, date)
                    if has is True:
                        ways.append(met[r, giver, t])
                    elif has is not False:
                        way = rules.unknown()
                        rules.one_of([met[r, giver, t]], [way])
                        rules.one_of([has], [way])
                        ways.append(way)
                rules.one_of(ways, [knows(r, s, t, date)])
            if t > oldest:                                         # just before the meetings of tick t
                rules.one_of([knows(r, s, t - 1, t - oldest)])
    return rules.solvable()


def excluded(k, m, oldest):
    """No strategy keeps all news within `oldest` quarter laps.  A longer horizon only makes it harder for a plan to exist."""
    return not plan_exists(k, m, oldest, oldest + 5) or not plan_exists(k, m, oldest, oldest + 8)


# ---- 4. schedules of calls ------------------------------------------------------------------------------------------------------
def pairs_of_grid(k, m):
    for x, y in itertools.product(range(k), range(m)):
        for side in (EAST, NORTH):
            other = x + MOVE[side][0], y + MOVE[side][1]
            if other[0] < k and other[1] < m:
                yield (x, y), other, side


def rounds_needed(k, m, calls):
    """calls[r]: the pairs that call in round r of four.  From each starting round: how many rounds until everybody knows everything."""
    for pairs in calls:
        busy = [cell for pair in pairs for cell in pair]
        assert len(busy) == len(set(busy))                         # nobody is in two calls at once
    needed = []
    for first in range(4):
        knows, count = {c: {c} for c in itertools.product(range(k), range(m))}, 0
        while any(len(known) < k * m for known in knows.values()):
            for a, b in calls[(first + count) % 4]:
                knows[a] = knows[b] = knows[a] | knows[b]
            count += 1
        needed.append(count)
    return needed


def calls_of_pattern(k, m):
    """Columns 0-1, 2-3, ... in round 0, rows in the same way in round 1, columns 1-2, 3-4, ... in round 2, rows in round 3."""
    calls = [[] for _ in range(4)]
    for a, b, side in pairs_of_grid(k, m):
        calls[side + 2 * (a[side] % 2)].append((a, b))
    return calls


def free_calls(k, m):
    calls, pairs, given = [[] for _ in range(4)], list(pairs_of_grid(k, m)), FREE_CALLS[k, m].split()
    assert len(pairs) == len(given)
    for (a, b, _), rounds in zip(pairs, given):
        for r in rounds:
            calls[int(r)].append((a, b))
    return calls


if __name__ == "__main__":
    more = flag("more", __doc__)
    side = 20 if more else 12
    ok = True

    grids = [(k, m) for k in range(2, side + 1) for m in range(1, k + 1)]
    for k, m in grids:
        ok &= peak(opposite_turns(k, m), 4) == max(k, m) / 2 == peak(opposite_turns(m, k), 4)
        ok &= peak(same_turn(k, m), 4) == ((k + m) / 2 - 0.75 if m > 1 else k / 2)
    print("1. %d grids up to %d x %d: opposite turns max(k, m) / 2, same turn (k + m) / 2 - 3/4 (rows: k / 2): %s" % (len(grids), side, side, "all equal" if ok else "NOT TRUE"))
    corner = all(corner_to_corner(k, m) == 2 * (k + m) - 3 for k, m in grids if m > 1)
    print("   same turn: news from corner to corner takes this long, as a shortest path: %s" % corner)
    ok &= corner
    print("   squares, opposite / same:", "  ".join("%d: %.2f" % (k, peak(opposite_turns(k, k), 4) / peak(same_turn(k, k), 4)) for k in (2, 3, 4, 7, 11, 15)))

    helped = [m for m in range(1, 11) if not always_one_without_help(m)]
    slow = [(k, m) for k in range(3, 13) for m in range(1, 7) if crossing(k, m) != 2 * (k - 2)]
    print("2. outer columns of 1 to 10 robots, all %d choices of directions: some robot is never helped: %s" % (2 ** 11 - 2, not helped))
    print("   crossing the other columns takes exactly (k - 2) / 2 laps, k up to 12, m up to 6: %s" % (not slow))
    ok &= not helped and not slow

    parked = not excluded(2, 1, 1)
    print("3. 2 x 1: a plan with news at most 1/4 lap old exists: %s.  Two robots park face to face; the statement excepts them" % parked)
    ok &= parked
    for k, m in SMALL + SLOWER * more:
        none = excluded(k, m, 2 * k - 1)
        print("3. %d x %d: no strategy keeps all news within %.2f laps: %s; opposite turns reach %.2f" % (k, m, k / 2 - 1 / 4, none, k / 2), flush=True)
        ok &= none

    for k, m in FREE_CALLS:
        pattern, free = max(rounds_needed(k, m, calls_of_pattern(k, m))), max(rounds_needed(k, m, free_calls(k, m)))
        print("4. %d x %d, calls in four repeating rounds: %d rounds with a free schedule, robots need %d" % (k, m, free, 2 * max(k, m)))
        ok &= free < pattern == 2 * max(k, m)
    needed = {k: rounds_needed(k, k, calls_of_pattern(k, k)) for k in range(2, 9)}
    print("   the pattern on squares, rounds from the best / worst start:", "  ".join("%d: %d/%d" % (k, min(n), max(n)) for k, n in needed.items()))
    ok &= all(max(n) == 2 * k and min(n) == 2 * k - 2 * (k % 2 == 0) for k, n in needed.items())
    raise SystemExit(not ok)
