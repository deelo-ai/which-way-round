"""S16: when max-consensus as published surely connects the team.  Rows of 11 circles, radio range .25, no errors; whoever comes into
range takes the larger of the two speeds.  Contacts are found from the positions, the moment of each one by bisection.
  1. Which whole-number ratios of speeds let two neighbours miss each other for ever.
  2. Teams with preferred speeds on a line, U[.4, 1.5] mHz: all are connected in the end.
  3. The same with speeds in steps of .1 mHz, as in the IROS paper: a team ends cut only if the fastest speed occurs twice or two
     neighbours are locked at a ratio from part 1.
"Connected" means: everybody at one speed, and every pair of neighbours in range once per lap.  About 20 seconds.

    python s16_max_consensus.py [teams] [laps of the fastest robot] [seed]"""
from fractions import Fraction
import numpy as np
from options import counts

STEP, RANGE, ROBOTS = 2.02, 0.25, 11
ARC = 0.09                                                         # no contact farther than this many laps from the nearest point


def distance(x, y):
    """Distance of two neighbours that are x and y laps past the nearest point of their circles."""
    x, y = 2 * np.pi * x, 2 * np.pi * y
    return np.hypot(STEP - np.cos(x) - np.cos(y), np.sin(x) + np.sin(y))


def ratios_that_can_miss(largest):
    """Speeds p : q for which some start keeps two neighbours out of range for ever.  While one robot drives p laps and the other q,
    q x - p y stays as it is up to whole numbers.  So they surely meet if this takes a range of at least 1 inside the contact region."""
    x, y = np.meshgrid(*[np.linspace(-ARC, ARC, 1201)] * 2, indexing="ij")
    near = distance(x, y) <= RANGE
    span = lambda p, q: np.ptp((q * x - p * y)[near])
    return {Fraction(p, q) for q in range(1, largest + 1) for p in range(1, q + 1) if span(p, q) < 1}


class Row:
    """Robot i was `place` laps past the point nearest to its right neighbour at the time `since`; it drives `speed` laps per time unit."""

    def __init__(self, speed, place):
        self.speed, self.place, self.since = speed.copy(), place.copy(), np.zeros(len(speed))

    def laps(self, i, t):
        return self.place[i] + self.speed[i] * (t - self.since[i])

    def apart(self, i, t):
        """Distance of robots i and i + 1."""
        return distance(self.laps(i, t), self.laps(i + 1, t) - 0.5)

    def next_contact(self, i, now, end, passages=400):
        """First moment after `now` at which robots i and i + 1 are in range, or None before `end`."""
        if self.apart(i, now) <= RANGE:
            return now
        first = np.floor(self.laps(i, now) - ARC)
        while (first - 1 - self.place[i]) / self.speed[i] + self.since[i] < end:
            x = first + np.arange(passages)[:, None] + np.linspace(-ARC, ARC, 61)
            t = np.maximum((x - self.place[i]) / self.speed[i] + self.since[i], now).ravel()
            near = np.flatnonzero(self.apart(i, t) <= RANGE)
            if len(near):
                before, after = t[near[0] - 1] if near[0] else now, t[near[0]]
                for _ in range(50):
                    middle = (before + after) / 2
                    before, after = (before, middle) if self.apart(i, middle) <= RANGE else (middle, after)
                return after if after < end else None
            first += passages
        return None

    def run(self, end):
        """Play the published rule until `end` or until neighbours cannot change each other any more."""
        now, coming = 0.0, {}
        while True:
            for i in range(ROBOTS - 1):
                if self.speed[i] == self.speed[i + 1]:
                    coming.pop(i, None)
                elif i not in coming:
                    coming[i] = self.next_contact(i, now, end)
            waiting = {i: t for i, t in coming.items() if t is not None}
            if not waiting:
                return
            i = min(waiting, key=waiting.get)
            now = waiting[i]
            slow = i if self.speed[i] < self.speed[i + 1] else i + 1
            self.place[slow], self.since[slow] = self.laps(slow, now), now
            self.speed[slow] = max(self.speed[i], self.speed[i + 1])
            for j in (slow - 1, slow):
                coming.pop(j, None)

    def connected(self):
        if np.ptp(self.speed) > 0:
            return False
        lap = np.linspace(0, 1, 2001) / self.speed[0] + self.since.max()
        for i in range(ROBOTS - 1):
            t = lap[self.apart(i, lap).argmin()] + np.linspace(-1, 1, 4001) * (lap[1] - lap[0])
            if self.apart(i, t).min() > RANGE * (1 + 1e-6):
                return False
        return True


if __name__ == "__main__":
    teams, laps, seed = counts(__doc__, 300, 2000, 0)
    miss = ratios_that_can_miss(12)
    print("1. neighbours can miss each other for ever at the speeds", ", ".join("%d:%d" % f.as_integer_ratio() for f in sorted(miss)))
    ok = {Fraction(1), Fraction(1, 2), Fraction(1, 3), Fraction(2, 3)} <= miss

    r = np.random.default_rng(seed)
    slow = 0
    for _ in range(teams):
        speed = r.uniform(4, 15, ROBOTS) / 15
        row = Row(speed / speed.max(), r.random(ROBOTS))
        row.run(laps)
        slow += not row.connected()
    print("2. speeds on a line: %d of %d teams connected after %d laps of the fastest robot" % (teams - slow, teams, laps))
    ok &= slow <= teams // 50

    tie = locked = other = 0
    for _ in range(teams):
        whole = r.integers(4, 16, ROBOTS)
        row = Row(whole / whole.max(), r.random(ROBOTS))
        row.run(laps)
        if not row.connected():
            left = np.round(row.speed * whole.max()).astype(int).tolist()
            pairs = {Fraction(min(a, b), max(a, b)) for a, b in zip(left, left[1:]) if a != b}
            single = (whole == whole.max()).sum() == 1
            listed = bool(pairs) and pairs <= miss                 # no pairs: all at one speed and still cut, which would refute S16
            tie += not single
            locked += single and listed
            other += single and not listed
    print("3. speeds in steps of .1 mHz: %d of %d teams connected; cut: %d with a tie for the fastest robot, %d with neighbours locked at a ratio from 1, %d others"
          % (teams - tie - locked - other, teams, tie, locked, other))
    ok &= other == 0
    raise SystemExit(not ok)
