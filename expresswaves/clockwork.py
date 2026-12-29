"""Plans made from the clockwork of one common speed by leaving out meetings.

If all robots drive at one speed and use every contact near its centre, all meetings of a row of equal loops, or of a square grid whose
neighbours turn opposite ways, fall on the ticks of one clock: half laps in the row, quarter laps on the grid.  Written over K laps,
such a timetable has room: news does not need all of these meetings.  A robot that drops some of them may leave out whole laps in
between, and slow robots do.  Which meetings to keep is a search over sets of meetings with news played bit by bit (ew_clockwork in the
C++ core); it is fast enough for hundreds of robots, where the general local search is not.  The linear program (polish.py) then moves
the meetings inside their contact regions.  On maps without such a clock this module returns nothing.
"""
from dataclasses import dataclass
import numpy as np
from . import _native, clock, phases
from .timetable import Meetings

TICKS = (2, 3, 4, 6, 8)                  # clocks tried, ticks per lap
NEAR = 0.12                              # of a tick: how far a meeting may be off the clock
MOST_ROBOTS = 1000
SLOWEST = 0.75                           # of the top speed: slower clocks are not tried
EASE = 0.95                              # share of what the contact regions gain at one common speed that a sparser timetable gains as well


@dataclass
class Clock:
    """ticks per lap; for every meeting of one lap its contact, patch, tick, instant (laps) and the phases of its two robots;
    peak: staleness, in ticks, if all meetings are kept and take place exactly on the ticks."""
    team: object
    ticks: int
    contact: np.ndarray
    patch: np.ndarray
    tick: np.ndarray
    instant: np.ndarray
    x: np.ndarray
    y: np.ndarray
    peak: int = 0

    def keep(self, laps, age, speed, seconds, seed=0, start=None, tries=0, mending=0.1, heat=(0.1, 0.01), late=(1.0, 3.0)):
        """Which meetings to keep over a period of `laps` laps so that news is at most `age` ticks old, everybody driving `speed` on the
        clock.  Returns (deviation, kept[meeting of the lap, lap]), infinite if none was found."""
        T, m = self.team, len(self.tick)
        kept = np.zeros((m, laps), np.int32) if start is None else np.array(start, np.int32)
        ends = T.ends[self.contact]
        dev = _native.lib().ew_clockwork(
            T.n,
            m,
            np.ascontiguousarray(ends[:, 0]),
            np.ascontiguousarray(ends[:, 1]),
            np.array(self.tick, np.int32),
            self.ticks,
            laps,
            age,
            float(speed),
            T.pref,
            T.wmin,
            T.wmax,
            float(seconds),
            int(seed),
            tries,
            mending,
            *heat,
            *late,
            kept,
        )
        return (dev if dev < 1e14 else np.inf), kept.astype(bool)

    def through_hub(self, laps, hub, start=0):
        """Two waves per period, into and out of one robot, each along its fastest routes: (kept meetings, ticks from the farthest robot in
        and out again).  News is then at most that many ticks plus one period old."""
        T, n = self.team, self.ticks
        ends = T.ends[self.contact]
        at = [np.flatnonzero(self.tick == t) for t in range(n)]
        kept, way = np.zeros((len(self.tick), laps), np.int32), 0
        for step in (1, -1):
            reached = np.zeros(T.n, bool)
            reached[hub], t = True, start
            while not reached.all():
                for s in at[t % n]:
                    i, j = ends[s]
                    if reached[i] != reached[j]:
                        reached[i] = reached[j] = True
                        kept[s, t // n % laps] = 1
                        last = abs(t - start)
                t += step
            way += last
        return kept, way

    def meetings(self, kept, speed):
        """The kept meetings as a plan."""
        s, k = np.nonzero(kept)
        return Meetings(
            self.team, self.contact[s], (self.instant[s] + k) / speed, self.x[s], self.y[s], kept.shape[1] / speed, self.patch[s]
        )


def read_clock(team):
    """The clock of a team at one common speed with every contact near its centre, or None if its meetings do not fall on one."""
    if "clock" not in team.cache:
        team.cache["clock"] = _read_clock(team) if _native.available() and 3 <= team.n <= MOST_ROBOTS else None
    return team.cache["clock"]


def _read_clock(team):
    phi = phases.centred(team)
    cuts = phases._cuts(team, phi)
    if len({c[0] for c in cuts}) < len(team.live):
        return None                                                # some contacts cannot be used at one speed near their centres
    e, q, start, length, x, d = (np.array(v) for v in zip(*cuts))
    when = start + 0.5 * length
    for n in TICKS:
        turn = np.exp(2j * np.pi * n * when)
        shift = np.angle(turn.mean()) / (2 * np.pi)
        off = n * when - shift
        if np.abs(off - np.rint(off)).max() < NEAR:
            break
    else:
        return None
    tick = np.rint(off).astype(int)
    lap = np.floor_divide(tick, n)
    c = Clock(team, n, e.astype(int), q.astype(int), tick - n * lap, when - lap, x + 0.5 * length, x + 0.5 * length - d)
    low, high = 1, 4 * team.n + 4 * n                              # the least age at which nothing is missing if every meeting is kept
    if not np.isfinite(_full(c, high)):
        return None
    while high - low > 1:
        mid = (low + high) // 2
        low, high = (low, mid) if np.isfinite(_full(c, mid)) else (mid, high)
    c.peak = high
    return c


def _full(c, age):
    everything = np.ones((len(c.tick), 1), np.int32)
    return 0.0 if np.isfinite(c.keep(1, age, 1.0, 0.0, start=everything)[0]) else np.inf


# ---- choosing the period and the age -----------------------------------------------------------------------------------
@dataclass
class _Option:
    """Period of `laps` laps, news at most `age` ticks old, everybody driving `speed` on the clock."""
    laps: int
    age: int
    speed: float
    start: object
    hub: bool = False
    deviation: float = np.inf
    kept: object = None

    def run(self, clock_, seconds, seed):
        if self.kept is not None:                                  # go on from the last result, not too hot
            settings = dict(start=self.kept, heat=(0.05, 0.01), late=(1.0, 3.0), mending=0.01 if self.hub else 0.1)
        elif self.hub:
            settings = dict(start=self.start, heat=(0.3, 0.01), late=(0.1, 1.0), mending=0.01)
        else:
            settings = dict(tries=10, heat=(0.1, 0.01), late=(1.0, 3.0), mending=0.1)
        dev, kept = clock_.keep(self.laps, self.age, self.speed, seconds, seed, **settings)
        if np.isfinite(dev):
            self.deviation, self.kept = dev, kept


def _options(c, S, judge, gain):
    """The periods and ages worth a try for the staleness S: the oldest news that a clock at top speed allows, and a little less."""
    T, n = c.team, c.ticks
    top, step = T.wmax.max(), max(1, n // 2)
    hub = max(range(T.n), key=lambda r: (len(T.nb[r]), -abs(r - T.n / 2)))
    if T.chain_order():
        hub = T.chain_order()[T.n // 2]
    _, way = c.through_hub(1, hub)
    ages = {}
    for age in range(c.peak, c.peak + 40 * n, step):
        for laps in range(2, max(2, (age - way) // n + 1) + 1):
            fresher = 0.0 if judge == "peak" else 0.3 + 0.12 * laps       # first guess: the mean is this much below the peak
            speed = (age / n - gain - fresher) / S
            if SLOWEST * top <= speed <= top * (1 + 1e-9):
                ages.setdefault(laps, []).append((age, speed))
    out = []
    for laps, some in ages.items():
        for age, speed in some[-3:]:
            out.append(_Option(laps, age, speed, c.through_hub(laps, hub)[0], age >= way + n * laps))
            if out[-1].hub and laps <= 3:                          # both kinds of start
                out.append(_Option(laps, age, speed, None))
    return out


def varied(team, S, judge, rng):
    """For small teams, where one search takes milliseconds: endlessly many plans like those of plans(), with random periods, ages and
    speeds of the clock.  The best plan after the linear program is seldom the best one before it, so variety pays."""
    c = read_clock(team)
    if c is None:
        return
    n, top, run = c.ticks, team.wmax.max(), 4e-3 * (team.n / 11) ** 2
    gained = max(0.0, c.peak / n - phases.measure(team, phases.centred(team), mean=True)["peak"])
    pairs = [(age, laps) for age in range(c.peak, c.peak + 40 * n) for laps in range(2, (age - c.peak) // n + 4)]
    speed = lambda age, laps, share: (age / n - share * gained - (0.0 if judge == "peak" else 0.3 + 0.12 * laps)) / S
    pairs = [p for p in pairs if SLOWEST * top <= speed(*p, EASE) and speed(*p, 1.5) <= top]
    while pairs:
        age, laps = pairs[int(rng.integers(len(pairs)))]
        v = min(speed(age, laps, rng.uniform(0.3, 1.5)), top)
        dev, kept = c.keep(
            laps, age, v, run * laps, int(rng.integers(1 << 30)), tries=1, heat=(float(rng.choice([0.1, 0.3])), 0.01), late=(1.0, 3.0)
        )
        yield c.meetings(kept, v) if np.isfinite(dev) else None


def plans(team, S, judge="peak", seconds=1.0, seed=0, most=6):
    """Plans for the staleness S made from the clockwork: [(rough deviation, plan)], best first; meetings lie in the middle of their contacts, so
    the staleness is still up to a few per cent too large and has to be repaired by the linear program."""
    c = read_clock(team)
    if c is None:
        return []
    now = phases.measure(team, phases.centred(team), mean=True)
    gain = EASE * max(0.0, c.peak / c.ticks - now["peak"])
    runs, stop = _options(c, S, judge, gain), clock.now() + seconds
    for round_ in range(3):
        if not runs:
            break
        share = (stop - clock.now()) / (3 - round_) / len(runs)
        for k, o in enumerate(runs):
            o.run(c, max(share, 1e-3), seed + 100 * round_ + k)
            if judge == "mean" and o.kept is not None:             # now the mean is known
                o.speed = min((c.meetings(o.kept, 1.0).staleness(mean=True)["mean"] - gain) / S, team.wmax.max())
        runs = sorted((o for o in runs if o.kept is not None), key=lambda o: o.deviation)
        runs = runs[:max(most, len(runs) // 3)] if round_ == 0 else runs[:max(2, most // 2)] if round_ == 1 else runs
    return [(o.deviation, c.meetings(o.kept, o.speed)) for o in runs]
