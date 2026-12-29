"""Starting plans in which parts of the team run at different speeds, like wheels of a gear.

Within one period the robots of a fast part make K laps and those of a slow part K - 1 or K - 2.  Inside a part everybody keeps one common speed and
meets its neighbours once per lap.  Where two parts touch, the pair meets once per lap of the slower robot, and the faster one makes a
lap without a meeting now and then.  Many of the best plans found for rows look like this.  Slower parts pay where slow robots stand
next to each other; how many parts there should be depends on the price of the news that waits between them.

What is chosen here: the laps of every robot (by a dynamic program over the tree for random prices per border and random periods, or one
random connected part against the rest), and the time at which every part starts, by trial.  The staleness in periods does not depend on the
period, so the longest period that meets the target follows, and with it the deviation to expect: that is the rank of a pattern.  Meetings
lie in the middle of their contacts, so speeds and staleness are only roughly right, but in rows a linear program (polish.py) nearly always
makes a good plan of a good pattern at once."""
from dataclasses import dataclass, field
import numpy as np
from .polish import handed_over_twice
from .timetable import Meetings


def _laps(team, order, parent, rates, laps, border):
    """Laps per period for every robot that cost least: |preferred speed - rate|, plus `border` wherever neighbours differ."""
    cost = np.abs(team.pref[:, None] - rates) + 10 * (np.maximum(team.wmin[:, None] - rates, 0) + np.maximum(rates - team.wmax[:, None], 0))
    pick = {}
    for r in order[:0:-1]:
        moved = cost[r][None, :] + border * np.abs(laps[:, None] - laps[None, :])         # [laps of the parent, laps of r]
        pick[r] = moved.argmin(1)
        cost[parent[r]] += moved.min(1)
    choice = np.zeros(team.n, int)
    choice[order[0]] = cost[order[0]].argmin()
    for r in order[1:]:
        choice[r] = pick[r][choice[parent[r]]]
    return laps[choice]


@dataclass
class Pattern:
    laps: np.ndarray                      # of every robot per period
    part: np.ndarray                      # number of the part of every robot
    starts: list = field(default_factory=list)          # [(staleness in periods, start of every part as a share of its lap)], best first
    expected: float = np.inf              # team deviation
    period: float = np.nan
    used: int = 0                         # starts already handed out
    result: float = np.inf                # least deviation after the linear program


REPAIRED = 0.96                           # a linear program usually finds the last 4% of staleness
UNSURE = 1.5                              # price of a pattern that cannot do without this help, as a factor of its deviation
TRIES, KEPT = 12, 6                       # random starts per visit of a pattern; best ones remembered
AGAIN = 0.02                              # a pattern falls back by this share with every polished plan, so that others get their turn


class Gears:
    """Random plans of this kind for a tree and one target.  `common`: the meetings of one common speed, which give the order of the
    meetings around every loop."""

    def __init__(self, team, S, judge, common, rng):
        self.team, self.S, self.judge, self.rng = team, S, judge, rng
        self.top, self.patterns = team.wmax.min(), {}
        first = {e: k for k, e in reversed(list(enumerate(common.e)))}
        self.contacts = np.array(sorted(first))
        at = [first[e] for e in self.contacts]
        self.when = common.t[at] / common.H                       # as a share of the lap
        self.x, self.y, self.q = common.x[at], common.y[at], common.q[at]
        self.needs = common.staleness(mean=True)[judge] / common.H                       # laps of one common speed
        self.ends = team.ends[self.contacts]
        self.order, self.parent = [0], {0: None}
        for r in self.order:
            for s, *_ in team.nb[r]:
                if s not in self.parent:
                    self.parent[s] = r
                    self.order.append(s)

    def _part_of(self, laps):
        part, count = np.zeros(self.team.n, int), 1
        for r in self.order[1:]:
            p = self.parent[r]
            if laps[r] == laps[p]:
                part[r] = part[p]
            else:
                part[r], count = count, count + 1
        return part, count

    def _meetings(self, laps, part, start, H):
        """The timetable, given the laps of every robot and the start of every part as a share of its lap."""
        (i, j), (a, b) = self.ends.T, laps[self.ends].T
        slow, fast = np.where(a <= b, i, j), np.where(a <= b, j, i)
        few, many = laps[slow], laps[fast]
        e = np.repeat(np.arange(len(i)), few)
        k = np.arange(len(e)) - np.repeat(np.cumsum(few) - few, few)
        t = (self.when[e] + k + start[part[slow]][e]) / few[e]                             # in periods
        begin = (self.when[e] + start[part[fast]][e]) / many[e]
        other = begin + np.rint((t - begin) * many[e]) / many[e]                           # the nearest lap of the faster robot
        t = np.mod(np.where(few[e] == many[e], t, 0.5 * (t + other)), 1.0) * H
        return Meetings(self.team, self.contacts[e], t, self.x[e], self.y[e], H, self.q[e])

    def draw(self):
        """One random pattern or a neighbour of a good one; if it is known, more trials of start times for it."""
        r = self.rng
        good = sorted((p for p in self.patterns.values() if np.isfinite(p.result)), key=lambda p: p.result)[:4]
        if good and r.random() < 0.6:
            return self._try(self._changed(good[int(r.integers(len(good)))].laps))
        K = int(r.integers(2, 7))
        if r.random() < 0.4:                                       # one part inside another speed: fresh, whatever the robots prefer
            return self._try(np.where(self._group(), K, K - 1) if r.random() < 0.7 else np.where(self._group(), K - 1, K))
        laps = np.arange(max(1, K - (1 if r.random() < 0.8 else 2)), K + 1)
        slowest = max(0.75 * self.needs / self.S, 0.6 * self.top)  # beyond the top speed if one common speed is far from the target
        H = K / r.uniform(min(slowest, 0.98 * self.top), self.top)
        mine = _laps(self.team, self.order, self.parent, laps / H, laps, np.exp(r.uniform(np.log(0.01), np.log(0.5))) * self.top)
        self._try(mine)

    def _group(self):
        """Marks a random connected group: a robot and those nearest to it by contacts, in a row a stretch around it."""
        r, team = self.rng, self.team
        size, group = int(r.integers(min(2, team.n - 1), team.n)), [int(r.integers(team.n))]
        while len(group) < size:
            rim = [s for k in group for s, _ in team.nb[k] if s not in group]
            group.append(rim[int(r.integers(len(rim)))])
        return np.isin(np.arange(team.n), group)

    def _changed(self, laps):
        """Move a border between two parts by one robot, or let one robot make a lap more or less."""
        r, new = self.rng, laps.copy()
        for _ in range(1 + int(r.random() < 0.3)):
            border = [(i, j) for i, j in self.ends if new[i] != new[j]]
            if border and r.random() < 0.7:
                i, j = border[int(r.integers(len(border)))]
                i, j = (i, j) if r.random() < 0.5 else (j, i)
                new[i] = new[j]
            else:
                new[r.integers(len(new))] += r.choice([-1, 1])
        return new

    def _try(self, mine):
        r = self.rng
        if np.gcd.reduce(mine) > 1 or np.ptp(mine) == 0 or mine.min() < 1:
            return
        p = self.patterns.setdefault(mine.tobytes(), Pattern(mine, *self._part_of(mine)[:1]))
        count = p.part.max() + 1
        for k in range(TRIES):
            start = r.uniform(size=count)
            if k > TRIES // 2 and p.starts:
                start = p.starts[0][1] + r.normal(size=count) * 0.1
            m = handed_over_twice(self._meetings(mine, p.part, start, 1.0))
            stale = m.staleness(mean=self.judge == "mean")[self.judge]
            if np.isfinite(stale):
                p.starts.append((float(stale), start))
        p.starts = sorted(p.starts, key=lambda x: x[0])[:KEPT]
        if p.starts:
            longest = self.S / p.starts[0][0]
            sure, hoped = self._deviation(mine, longest), self._deviation(mine, longest / REPAIRED)
            p.expected = 0.5 * (hoped[0] + min(sure[0], UNSURE * hoped[0]))
            p.period = hoped[1]

    def _deviation(self, laps, longest):
        """Least deviation with a period of at most `longest`, and that period."""
        T, shortest = self.team, (laps / self.team.wmax).max()
        if longest < shortest:
            return np.inf, np.nan
        H = np.r_[np.linspace(shortest, longest, 5), laps / T.pref]
        H = H[(H >= shortest) & (H <= longest)]
        rate = laps[:, None] / H
        cost = (np.abs(rate - T.pref[:, None]) + 10 * np.maximum(T.wmin[:, None] - rate, 0)).sum(0)
        return cost.min(), H[cost.argmin()]

    def best(self, level):
        """(pattern, plan) for the most promising pattern, each time with other start times; None if none promises less than level."""
        open_ = [p for p in self.patterns.values() if p.starts and p.expected < level]
        if not open_:
            return None
        known = lambda p: p.expected if not p.used else 0.5 * (p.expected + min(p.result, 1.5 * p.expected))
        p = min(open_, key=lambda p: known(p) * (1 + AGAIN * p.used))
        stale, start = p.starts[p.used % len(p.starts)]
        if p.used >= len(p.starts):
            start = start + self.rng.normal(size=len(start)) * 0.1
        p.used += 1
        return p, handed_over_twice(self._meetings(p.laps, p.part, start, p.period))
