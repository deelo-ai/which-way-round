"""One call: plan(team, staleness=...) -> timetable, guarantees, bounds, the honest alternative and a recommendation.
And freshest(team): directions and start offsets for one common speed.

Order of work: check the request; measure time in fastest laps (so that results do not depend on the user's time unit);
directions of the robots that may choose, by the staleness of one common speed; slowed common speed; everything else
(search.py); compare; convert back; replay the winner with the checker."""
from dataclasses import dataclass, field, replace
import time
import numpy as np
from . import _native, bounds, checker, directions, waves
from .regions import area
from .search import SEARCH_ROBOTS, find_waves, relay_trees

EFFORT = dict(fast=0.0, normal=4.0, thorough=60.0)          # seconds of search
CLOSED_FORM_ONLY = 3000                                     # above so many robots: closed form, chains with point contacts, no replay
WORTH_IT = 1e-3                                             # a smaller relative gain does not justify the more complicated plan
SAME_LAPS = "common lap rate, speed varied within the lap"


@dataclass
class Option:
    """A timetable with its numbers.  peak: guaranteed while everybody keeps to the timetable; mean: time mean as played."""
    timetable: object
    peak: float
    mean: float
    deviation: float
    kind: str
    meetings: object = None                 # the plan as the search sees it (time in fastest laps); can be given to plan(start=...)
    range_needed: float = None              # least share of the radio range that keeps the target, found by replay; None: not measured


@dataclass
class Plan:
    """Result of plan().

    timetable        the recommended one; `recommendation` is 'waves', 'slowed common speed', 'exact lap rates' or
                     'common lap rate, speed varied within the lap' (everybody makes the same laps: not a gain of the waves)
    peak, mean       its guaranteed peak and played mean staleness; `deviation`: team deviation
    floor            least staleness of any strategy (bounds.Floor)
    lower_bound      least deviation of any strategy at this peak staleness (bounds.DeviationBound) or None if none is proved
    slowed, waves    the slowed common speed and the best other plan found, each may be None
    team             the team in the directions of the recommended timetable: team.turn[i] is 1 if robot i drives its path as given, -1 if
                     the other way.  The other plans may turn other robots (slowed.timetable.team.turn).  Phases count along the drive
    consensus        the reference: ideal max-consensus (everybody at the fastest preferred speed), or the fastest common speed
                     everybody can drive if that is lower; with the best directions found if they are free, always at the full radio
                     range and with robots on time
    unguarded        least deviation of one common speed at the target if it had no margin either (full range, robots on time)
    range_needed     least share of the radio range with which a replay of the recommended timetable still keeps the target
                     (without a target for the staleness: its own staleness); None for point contacts or if not measured
    report           what the independent checker measured on the recommended timetable
    notes            things to know about this result (search not run, regions badly covered, ...)
    """
    team: object
    timetable: object
    recommendation: str
    reason: str
    peak: float
    mean: float
    deviation: float
    floor: object
    lower_bound: object
    slowed: Option
    waves: Option
    consensus: Option
    report: object = None
    range_needed: float = None
    unguarded: float = None
    judge: str = "peak"
    target: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    seconds: float = 0.0

    def summary(self):
        u, per = self.team.time_unit, self.team.per
        numbers = lambda o: f"peak {o.peak:.4g}, mean {o.mean:.4g} {u}, deviation {o.deviation:.4g} laps per {per}" if o else "none"
        c = self.consensus
        lines = [
            f"{self.team}",
            f"target                 {', '.join(f'{k} {v:.4g}' for k, v in self.target.items()) or 'none'} ({self.judge} staleness)"
            + self._against_reference(),
            f"RECOMMENDED            {self.recommendation}: {self.reason}",
            f"  peak staleness       {self.peak:.4g} {u} (guaranteed while the timetable is kept)",
            f"  mean staleness       {self.mean:.4g} {u}",
            f"  team deviation       {self.deviation:.4g} laps per {per}"
            + (f" = {100 * self.deviation / c.deviation:.0f}% of {c.kind}" if c and c.deviation > 0 else ""),
            f"  period               {self.timetable.period:.4g} {u}, {len(self.timetable.meetings)} meetings",
            f"floor, any strategy    peak {self.floor.peak:.4g}, mean {self.floor.mean:.4g} {u}   [{self.floor.source}"
            + ("; no robot reverses on the way]" if self.team.free.any() else "]"),
            f"best other plan        {numbers(self.waves)}" + (f"   [{self.waves.kind}]" if self.waves else ""),
            f"slowed common speed    {numbers(self.slowed)}"
            + (f"   [speed {self.slowed.timetable.info['speed']:.4g}{self._without_margins()}]" if self.slowed else ""),
            f"{c.kind if c else 'ideal max-consensus':<22} {numbers(c)}" + self._what_reference(),
            "least deviation        "
            + (
                f"{self.lower_bound.value:.4g} for any strategy   [{self.lower_bound.source}]"
                if self.lower_bound
                else "no proved lower bound here"
            ),
            f"checker                {self.report or 'not run'}",
        ]
        lines[1:1] = self._margins()
        if self.team.free.any() or (self.team.turn < 0).any():
            lines.insert(1, f"directions             {self._turned()}")
        rates = self.team.lap_rates()
        lines[1:1] = [f"{'lap rates used' if k == 0 else '':<22} {text}" for k, text in enumerate(rates)]
        if self.range_needed:
            others = [
                f"{word} {100 * o.range_needed:.1f}%"
                for word, o in (("best other plan", self.waves), ("slowed common speed", self.slowed))
                if o and o.range_needed and o.timetable is not self.timetable
            ]
            lines.append(
                f"range needed           {100 * self.range_needed:.1f}% of it still keeps the target in a replay"
                + (f"   [{', '.join(others)}]" if others else "")
            )
        return "\n".join(lines + [f"note                   {n}" for n in self.notes] + [f"planning time          {self.seconds:.2f} s"])

    def _against_reference(self):
        c = self.consensus
        if not c or "staleness" not in self.target:
            return ""
        return f" = {self.target['staleness'] / getattr(c, self.judge):.4g} times that of {c.kind}"

    def _without_margins(self):
        """The rival may do without the margins that waves need: say so where it matters."""
        return (
            f"; without any margin it would deviate by {self.unguarded:.4g}"
            if self.unguarded and self.unguarded < 0.999 * self.slowed.deviation
            else ""
        )

    def _what_reference(self):
        """How the reference was computed, where this is not obvious."""
        T, words = self.team, []
        if not self.consensus or not (T.free.any() or T.margin or T.late):
            return ""
        if T.margin:
            words.append("full radio range" if T.robots else "full regions")
        if T.late:
            words.append("robots on time")
        if T.free.any():
            words.append("best directions found")
        return f"   [the reference: {', '.join(words)}]"

    def _margins(self):
        T, lines = self.team, []
        if T.margin:
            what = "radio range" if T.robots else "size of the given regions"
            lines.append(
                f"safety margin          plans use {100 * (1 - T.margin):.4g}% of the {what}; floor, ideal max-consensus and checker refer to the full one"
            )
        if T.late:
            lines.append(
                f"timing margin          every robot may be up to {100 * T.late:.4g}% of a lap ahead of or behind its timetable: all planned meetings still take "
                "place and the peak below still holds"
            )
        elif T.points:
            lines.append("timing margin          none: meetings at single points need robots that are exactly on time")
        elif T.largest_late() < 1e-4:
            lines.append("timing margin          none: some robots can meet at a single point only, so they must be exactly on time")
        else:
            most = T.largest_late()
            lines.append(
                f"timing margin          none: a robot off schedule can miss meetings; late=0.01 (or --late 0.01) lets everybody be 1% of a lap off; on this map "
                f"less than {np.floor(9999 * most) / 100:.4g}% is possible"
            )
        return lines

    def _turned(self):
        T = self.team
        back = [T.names[i] for i in np.flatnonzero(T.turn < 0)]
        names = ", ".join(back[:12]) + (f" and {len(back) - 12} more" if len(back) > 12 else "")
        chosen = f"chosen for {'everybody' if T.free.all() else f'{T.free.sum()} of {T.n} robots'}" if T.free.any() else "as asked for"
        return f"{len(back)} of {T.n} robots drive the other way than their paths are given{': ' + names if back else ''} ({chosen})"

    def __repr__(self):
        return self.summary()


# ---- options --------------------------------------------------------------------------------------------------------
def _option(m, kind, peak=None):
    T = m.timetable(kind=kind)
    s = m.staleness(mean=True) if peak is None else dict(peak=peak, mean=np.nan)
    T.info.update(peak=float(s["peak"]), mean=float(s["mean"]))
    return Option(T, float(s["peak"]), float(s["mean"]), T.deviation(), kind, m)


def _common_option(C, v, kind="slowed common speed"):
    T = C.timetable(v)
    T.info.update(peak=C.laps / v, mean=C.mean_laps / v)
    return Option(T, C.laps / v, C.mean_laps / v, C.deviation(v), kind)


def _is_common(T):
    v = np.concatenate([np.diff(p) / np.diff(t) for t, p in zip(T.times, T.laps)])
    return np.ptp(v) < 1e-6 * v.max()


def _same_laps(T):
    """Does everybody make the same whole number of laps per period?  Counted, not compared as rates: solvers leave rounding errors."""
    return len({round(float(s[-1] - s[0])) for s in T.laps}) == 1


def _prepare(team, seconds, judge):
    """Relay trees, the common speed whose phases are best for the judged staleness, and the same at the full radio range (the
    reference; it only differs with a safety margin).  Every plan for this team needs them, so they are kept; more effort than last
    time computes them again."""
    def cached(name, make):
        if name not in team.cache or team.cache[name][0] < seconds:
            team.cache[name] = seconds, make()
        return team.cache[name][1]
    trees = cached("trees", lambda: relay_trees(team, budget=1.0 + 0.2 * seconds))
    subs = lambda T: [T] if T.is_tree else [T.subteam(t[1]) for t in trees]
    climb = 0.2 if team.chain_order() else 0.5 + (0.5 if team.n <= SEARCH_ROBOTS else 1.0) * seconds      # large teams have no local search
    C = cached(f"common speed {judge}", lambda: waves.common_speed(team, subs(team), judge, climb=climb))
    whole = team.at_full_range()
    if whole is team:
        return trees, C, C
    laps = lambda c: np.inf if c is None else c.laps if judge == "peak" else c.mean_laps

    def reference():
        best = waves.common_speed(whole, subs(whole), judge, climb=0.4 * climb, start=[C.offsets] if C else [])
        if team.free.any():                                      # the full range may favour other directions than the planned one
            back, phi = directions.choose(whole, judge, 0.2 * climb, seed=1)
            if back.any():
                other = waves.common_speed(
                    whole.turned(back), subs(whole.turned(back)), judge, climb=0.2 * climb, start=[] if phi is None else [phi]
                )
                best = other if laps(other) < laps(best) * (1 - 1e-6) else best
        return best
    return trees, C, cached(f"common speed {judge}, full range", reference)


def _direct(team, seconds, judge):
    """The team with its free robots turned the best way found for one common speed; kept like the results of _prepare."""
    if not team.free.any():
        return team
    name = f"directions {judge}"
    if name not in team.cache or team.cache[name][0] < seconds:
        start = [team.cache[name][1]] if name in team.cache else []
        team.cache[name] = seconds, directions.choose(team, judge, 0.3 + 0.3 * seconds, start=start)[0]
    return team.turned(team.cache[name][1])


@dataclass
class _Task:
    """One request, with time measured in fastest laps."""
    team: object
    S: float                                # allowed staleness or None
    D: float                                # allowed deviation or None
    judge: str
    seconds: float
    seed: int
    trees: list
    C: object                               # common speed (waves.CommonSpeed) or None
    start: tuple = ()

    def common_laps(self):
        return self.C.laps if self.judge == "peak" else self.C.mean_laps


def _slowed(task):
    v = task.C.best(task.S, task.D, task.judge) if task.C else None
    return _common_option(task.C, v) if v else None


def _best_other(task):
    """Best plan that is not one common speed; or a better common speed if the search returns one."""
    team, C = task.team, task.C
    if team.n > CLOSED_FORM_ONLY:
        return _long_chain(team, task.S, task.D, task.judge)
    start = [m for m in task.start if (m.team.turn == team.turn)[~team.free].all()]
    if C and team.n <= 300:                                      # as a start: some robots may do several laps where others do one
        start.append(C.meetings(task.common_laps() / task.S if task.S else team.wmax.min()))
    pool = find_waves(team, task.S, task.D, task.judge, task.seconds, task.seed, task.trees, start)
    return _option(pool.best[3], pool.best[2]) if pool.best else None


def _recommend(slowed, other, proved, judge, by_staleness):
    """(option, name, reason)."""
    if proved:
        return slowed, "proved optimal among all strategies (less than one lap above the minimum staleness, S4)"
    if other is None:
        return slowed, "the search found nothing gentler than one common speed"
    if slowed is None:
        return other, "no single legal common speed meets this target"
    if by_staleness:
        gain = 1 - other.deviation / max(slowed.deviation, 1e-300)
        if gain > WORTH_IT:
            return other, f"{100 * gain:.1f}% less deviation than one slower common speed at the same {judge} staleness"
        return slowed, "one slower common speed deviates no more than the best other plan found; prefer the simpler plan"
    gain = 1 - getattr(other, judge) / getattr(slowed, judge)
    if gain > WORTH_IT:
        return other, f"{100 * gain:.1f}% fresher than one common speed at the same deviation"
    return slowed, "one common speed is as fresh as the best other plan found; prefer the simpler plan"


def _solve(task, low, consensus):
    """The plan for a request, in fastest laps, not yet replayed."""
    team, by_staleness = task.team, task.S is not None
    slowed, other = _slowed(task), None
    bound = bounds.deviation_bound(team, task.S) if by_staleness and task.judge == "peak" else None
    proved = bool(slowed and bound and bound.optimal_common_speed and slowed.deviation <= bound.value * (1 + 1e-9))
    if not proved:
        other = _best_other(task)
        if other and _is_common(other.timetable):                # the search came back with one common speed
            if slowed is None or other.deviation < slowed.deviation * (1 - 1e-6):
                slowed, slowed.kind = other, "slowed common speed"
                slowed.timetable.info["speed"] = float(slowed.timetable.lap_rates()[0])
            other = None
        if other and _same_laps(other.timetable):                # K = 1 in disguise: never call this a gain of the waves
            other.kind = other.timetable.kind = SAME_LAPS
    if other is None and slowed is None:
        margins = [f"plans leave {100 * team.margin:g}% of the range unused; see range_margin"] * bool(team.margin) + [
            f"robots may be late; see late={team.late:g}"
        ] * bool(team.late)
        raise ValueError(
            "no plan found for this target"
            + ("; allow more staleness or raise the effort" if by_staleness else "; allow more deviation")
            + (f" ({'; '.join(margins)})" if margins and by_staleness else "")
        )
    pick, why = _recommend(slowed, other, proved, task.judge, by_staleness)
    name = "slowed common speed" if pick is slowed else SAME_LAPS if other.kind == SAME_LAPS else "waves"
    if not by_staleness and task.judge == "peak":
        bound = bounds.deviation_bound(team, pick.peak)
    return Plan(
        team, pick.timetable, name, why, pick.peak, pick.mean, pick.deviation, low, bound, slowed, other, consensus, judge=task.judge
    )


# ---- the call ---------------------------------------------------------------------------------------------------------
def _normal(team):
    """(the team with its fastest lap as time unit, that unit)."""
    key = team.pref.tobytes() + team.wmin.tobytes() + team.wmax.tobytes()
    unit = 1 / float(team.wmax.max())
    if team.cache.get("normal", (None,))[0] != key:
        team.cache["normal"] = key, team.in_units_of(unit)
    return team.cache["normal"][1], unit


def _number(name, v):
    if v is not None and not (np.isscalar(v) and np.isfinite(v) and v >= 0):
        raise ValueError(f"{name} must be a finite number, zero or more, not {v}")
    return None if v is None else float(v)


def _seconds(effort):
    if isinstance(effort, str) and effort not in EFFORT:
        raise ValueError(f"effort must be one of {', '.join(EFFORT)} or a number of seconds, not {effort!r}")
    return _number("effort", EFFORT[effort] if isinstance(effort, str) else effort)


def plan(team, staleness=None, deviation=None, times_floor=None, times_consensus=None, judge="peak", effort="normal", exact_rates=False,
         check=True, seed=0, start=()):
    """Timetable for a target.  Give exactly one of
      staleness         largest allowed staleness (time units), judged by its 'peak' or time 'mean' (judge=...)
      times_floor       the same as a multiple of the least peak (or mean) staleness of any strategy
      times_consensus   the same as a multiple of the staleness of ideal max-consensus (of the fastest legal common speed
                        if somebody cannot drive the fastest preferred speed)
      deviation         largest allowed team deviation; the freshest plan is returned
    effort: 'fast', 'normal' (4 s), 'thorough' (60 s) or a number of seconds of search.
    exact_rates=True: every robot keeps exactly its preferred long-run lap rate; the target may then be omitted.
    start: `meetings` of options found earlier for the same team, tried as well.
    """
    t0, seconds = time.time(), _seconds(effort)
    if judge not in ("peak", "mean"):
        raise ValueError("judge must be 'peak' or 'mean'")
    staleness, deviation = _number("staleness", staleness), _number("deviation", deviation)
    times_floor, times_consensus = _number("times_floor", times_floor), _number("times_consensus", times_consensus)
    given = sum(v is not None for v in (staleness, deviation, times_floor, times_consensus))
    if given != 1 and not (exact_rates and given == 0):
        raise ValueError("give exactly one target: staleness, deviation, times_floor or times_consensus")
    fast, unit = _normal(team)                                   # from here to _restore, time is measured in fastest laps
    fast = _direct(fast, seconds, judge)
    trees, C, ideal = _prepare(fast, seconds, judge)
    low = bounds.floor(fast)
    least = getattr(low, judge)
    top = min(fast.pref.max(), ideal.limits()[1]) if ideal else fast.pref.max()       # max-consensus, capped by the slowest top speed
    S, D = None if staleness is None else staleness / unit, None if deviation is None else deviation * unit
    task = _Task(fast, S, D, judge, seconds, seed, trees, C, start)
    if times_floor is not None:
        task.S = times_floor * least
    if times_consensus is not None:
        if ideal is None:
            raise ValueError("no common speed keeps this team connected, so ideal max-consensus is not defined here")
        task.S = times_consensus * (ideal.laps if judge == "peak" else ideal.mean_laps) / top
    if task.S is not None and (task.S <= 0 or task.S < least * (1 - 1e-9)):
        raise ValueError(f"{judge} staleness {task.S * unit:.4g} is impossible: no strategy is below {least * unit:.4g} ({low.source})")
    consensus = (
        _common_option(ideal, top, "ideal max-consensus" if top == fast.pref.max() else "fastest common speed")
        if ideal and ideal.feasible(top)
        else None
    )
    out = _exact(task, low, consensus) if exact_rates else _solve(task, low, consensus)
    if ideal and task.S and (fast.margin or fast.late):
        v = ideal.best(task.S, None, judge)
        out.unguarded = v and ideal.deviation(v) / unit
    out.target = {k: v for k, v in (("staleness", task.S and task.S * unit), ("deviation", deviation)) if v is not None}
    _restore(out, team, unit)
    if check and team.n <= (400 if exact_rates else CLOSED_FORM_ONLY):
        out.report = checker.check(out.timetable)
        _measure_range(out)
        out.mean = out.report.mean
        for o in (out.slowed, out.waves):
            if o and o.timetable is out.timetable:
                o.mean = out.mean
    _add_notes(out)
    out.seconds = time.time() - t0
    return out


@dataclass
class OneSpeed:
    """Result of freshest(): one common speed for everybody.

    direction[i]  1: robot i drives its path as given, -1: the other way
    start[i]      where on its path, as given, robot i is at time 0 (phase in laps)
    peak, mean    staleness at `speed`; peak_laps, mean_laps: the same in laps, which holds for any common speed
    as_given      peak_laps (or mean_laps, as judged) with everybody in the direction given; the same number if no direction was free
    timetable     the drive, its phases counted along the directions of `team`"""
    team: object
    speed: float
    direction: np.ndarray
    start: np.ndarray
    peak: float
    mean: float
    peak_laps: float
    mean_laps: float
    as_given: float
    timetable: object
    judge: str = "peak"

    def __repr__(self):
        T, u, per = self.team, self.team.time_unit, self.team.per
        judged = self.peak_laps if self.judge == "peak" else self.mean_laps
        gain = f"; with the directions as given {self.as_given:.4g} laps" if T.free.any() else ""
        lines = [f"{T}",
                 f"one common speed       {self.speed:.4g} laps per {per}",
                 f"  {self.judge} staleness       {judged:.4g} laps{gain}",
                 f"  peak, mean           {self.peak:.4g}, {self.mean:.4g} {u} (as long as everybody keeps to it)",
                 f"  margins              {T.margins or 'none: full range, robots exactly on time'}",
                 "robot: direction (1 as given, -1 the other way), place on its path at time 0 in laps"]
        return "\n".join(lines + [f"  {n}: {d:+d}, {s:.4f}" for n, d, s in zip(T.names, self.direction, self.start)])


def freshest(team, judge="peak", effort="normal", speed=None, seed=0):
    """Directions and start offsets with which one common speed is freshest: no waves, nobody varies its speed.  Works on any map.
    Only robots with a free direction are turned round (Team.from_robots(..., directions="free")).  speed: lap rate; default: the
    fastest preferred one, or the fastest that everybody can drive if that is lower.  The result is the best found, not proved best."""
    seconds = _seconds(effort)
    if judge not in ("peak", "mean"):
        raise ValueError("judge must be 'peak' or 'mean'")
    fast, unit = _normal(team)
    laps = lambda c: np.inf if c is None else c.laps if judge == "peak" else c.mean_laps
    trees = relay_trees(fast, budget=0.5 + 0.1 * seconds)
    subs = lambda T: [T] if T.is_tree else [T.subteam(t[1]) for t in trees]
    given = waves.common_speed(fast, subs(fast), judge, climb=(0.3 if team.free.any() else 1.0) * (0.5 + seconds), seed=seed)
    C = given
    if team.free.any():
        back, phi = directions.choose(fast, judge, 0.3 + 0.4 * seconds, seed)
        T = fast.turned(back)
        C = waves.common_speed(T, subs(T), judge, climb=0.2 + 0.3 * seconds, seed=seed, start=[] if phi is None else [phi])
        C = given if laps(given) <= laps(C) else C
    if C is None:
        raise ValueError("no common speed keeps this team connected, whatever the start offsets")
    lo, hi = C.limits()
    v = min(float(fast.pref.max()), hi) if speed is None else speed * unit
    if lo > hi * (1 + 1e-12) or not C.feasible(v):
        raise ValueError(f"not everybody can drive at one common speed of {v / unit:.4g}: allowed are {lo / unit:.4g} to {hi / unit:.4g}")
    turned = team.with_turn(C.team.turn)
    direction = turned.turn * team.turn
    T = C.timetable(v).in_units_of(unit, turned)
    T.info.update(peak=C.laps / v * unit, mean=C.mean_laps / v * unit)
    return OneSpeed(
        turned,
        v / unit,
        direction,
        np.mod(direction * C.offsets, 1.0),
        C.laps / v * unit,
        C.mean_laps / v * unit,
        C.laps,
        C.mean_laps,
        laps(given),
        T,
        judge,
    )


def _measure_range(p):
    """How much of the radio range the plans really need.  In large teams only the recommended one is replayed."""
    team = p.team
    if team.n > 400 or not any(len(V) > 1 for c in team.contacts for V in c.patches):
        return
    for o in (p.slowed, p.waves):
        if o and (o.timetable is p.timetable or team.n <= SEARCH_ROBOTS):
            o.range_needed = checker.range_needed(o.timetable, p.target.get("staleness", getattr(o, p.judge)), p.judge)
            if o.timetable is p.timetable:
                p.range_needed = o.range_needed


def _restore(p, team, unit):
    """Convert a plan from fastest laps to the time unit of the team."""
    same = {}
    for o in {id(o): o for o in (p.slowed, p.waves, p.consensus) if o}.values():
        old, o.timetable = o.timetable, o.timetable.in_units_of(unit, team.with_turn(o.timetable.team.turn))
        same[id(old)] = o.timetable
        o.peak, o.mean, o.deviation = o.peak * unit, o.mean * unit, o.deviation / unit
    p.timetable = same[id(p.timetable)]
    p.team = p.timetable.team
    p.peak, p.mean, p.deviation = p.peak * unit, p.mean * unit, p.deviation / unit
    p.floor = replace(p.floor, peak=p.floor.peak * unit, mean=p.floor.mean * unit)
    if p.lower_bound:
        v = p.lower_bound.optimal_common_speed
        p.lower_bound = replace(p.lower_bound, value=p.lower_bound.value / unit, optimal_common_speed=v and v / unit)


def _add_notes(p):
    team = p.team
    if team.n <= SEARCH_ROBOTS and not _native.available() and p.recommendation != "exact lap rates":
        p.notes.append(f"no C++ core, so the search was not run and better plans may exist ({_native.why_not()}); see `expresswaves build`")
    lost = [c for c in team.contacts if c.full and not c.patches]
    if lost:
        p.notes.append(
            f"{len(lost)} contact(s), such as {team.names[lost[0].i]} / {team.names[lost[0].j]}, are too narrow for the margins asked for and are not planned with"
        )
    poor = [c for c in team.contacts if c.patches and c.coverage < 0.8]
    if poor:
        c = min(poor, key=lambda c: c.coverage)
        p.notes.append(
            f"{len(poor)} rendezvous region(s) are covered by less than 80%, worst {team.names[c.i]} / {team.names[c.j]} {100 * c.coverage:.0f}%: "
            "the plan is legal, better ones may exist"
        )
    free = _free_running(team)
    if free:
        peak, mean, laps = free
        fits = "staleness" in p.target and (peak if p.judge == "peak" else mean) <= p.target["staleness"]
        p.notes.append(
            f"no timetable at all, everybody at its preferred speed: peak {peak:.4g}, mean {mean:.4g} {team.time_unit} in a replay of {laps} laps, deviation 0"
            + (" - within the target, though nothing guarantees it" if fits else "")
        )


def _free_running(team, laps=200, share=0.05):
    """Loops that overlap a lot need no plan.  (peak, mean, laps) measured with everybody at its preferred speed, or None
    where chance meetings are too rare to be worth a replay: contacts open for a `share` of all phase pairs must join the team."""
    if "free running" not in team.cache:
        often = [e for e in team.live if sum(area(V) for V in team.contacts[e].patches) >= share]
        joined = team.n <= 40 and len(team.subteam(often)._reach(0)) == team.n
        team.cache["free running"] = None
        if joined:
            end = laps / team.pref.max()
            peak, mean, _ = checker.replay([(np.array([0.0, end]), np.array([0.0, w * end])) for w in team.pref], checker.world_of(team))
            team.cache["free running"] = float(peak), float(mean), laps
    return team.cache["free running"]


def _long_chain(team, S, D, judge):
    """Closed form for very long chains with point contacts: O(robots) per period tried."""
    order = team.chain_order()
    x = waves.chain_offsets(team, order)
    tr, W = max(x.sum(), (1 - x).sum()), team.wmax.min()
    if not team.points or W < team.wmin.max():
        raise ValueError(f"teams above {CLOSED_FORM_ONLY} robots are supported as chains with point contacts and a common sprint speed")
    if judge == "mean":
        raise ValueError(f"teams above {CLOSED_FORM_ONLY} robots are planned by peak staleness")
    best = None
    top = int(S * W - tr + 1e-9) if S else 4 * team.n
    for K in np.unique(np.geomspace(2, max(top, 2), 24).astype(int)):
        v = (tr + K) / S if S else W
        if v > W * (1 + 1e-12) or K > max(top, 1):
            continue
        for sprint in {v, W} if (S and (tr + K) / W <= S) else {v}:
            m = waves.wave(team, K, sprint, order[0], order[1])
            peak, dev = (tr + K) / sprint, m.deviation()
            if not np.isfinite(dev) or (D and dev > D):
                continue
            if best is None or (dev if S else peak) < best[0]:
                best = (dev if S else peak, m, peak)
    return _option(best[1], "express waves", peak=best[2]) if best else None


def _exact(task, low, consensus):
    """S7: waves at one common sprint speed, lap counts re-chosen every period.  Without a target: the freshest one."""
    team, S, D, judge = task.team, task.S, task.D, task.judge
    W = team.wmax.min()
    if W < team.pref.max() * (1 - 1e-12):
        raise ValueError("exact lap rates need a common sprint speed at least as high as every preferred speed")
    q = team.wmin / team.pref
    if (q > 1 - 1e-9).any():
        raise ValueError(f"{team.names[int(q.argmax())]} prefers its lowest speed; it can never make up for a sprint")
    sure = int(np.ceil((3 if team.chain_order() else 4) * W / (team.pref - team.wmin).min()))      # this period always works
    best = None
    for _, edges, h0, f0 in task.trees[:2]:
        sub = team if team.is_tree else team.subteam(edges)
        chain = sub.chain_order()
        x = waves.chain_offsets(sub, chain) if chain else None
        for h, f in [(h0, f0)] if h0 is not None else waves.hubs(sub, 6):
            for K in range(1, sure + 1):
                works = False
                for gap in range(min(K, 24)) if chain else [0]:
                    m = waves.wave(sub, K, W, h, f, gap)
                    m.team = team
                    T = waves.exact_rates(team, m)
                    if T is None:
                        continue
                    works = True
                    s = (
                        m.staleness(mean=True)
                        if team.n <= CLOSED_FORM_ONLY
                        else dict(peak=(max(x.sum(), (1 - x).sum()) + K) / W, mean=np.nan)
                    )
                    T.info.update(s)
                    dev = T.deviation(40)
                    if (S is not None and s[judge] > S * (1 + 1e-9)) or (D is not None and dev > D):
                        continue
                    key = dev if S is not None else s[judge]
                    if best is None or key < best[0] - 1e-12:
                        best = key, T, s, dev
                if S is None and D is None and works:
                    break                                          # the first period that works is the freshest
                if S is not None and works and best is None and K / W > S:
                    break
    if best is None:
        raise ValueError("no timetable with exact preferred lap rates meets this target")
    _, T, s, dev = best
    option = Option(T, float(s["peak"]), float(s["mean"]), dev, "exact preferred lap rates")
    v = task.C.best(s[judge], None, judge) if task.C else None
    least = bounds.exact_rate_floor(team)
    note = (
        f"no strategy with exact lap rates is below {least / option.peak:.2f} times its peak staleness (S7d)"
        if least
        else "no proved floor for exact lap rates here"
    )
    return Plan(
        team,
        T,
        "exact lap rates",
        f"every robot keeps its preferred long-run lap rate; {note}",
        option.peak,
        option.mean,
        dev,
        low,
        None,
        _common_option(task.C, v) if v else None,
        option,
        consensus,
        judge=judge,
    )


@dataclass
class FrontierPoint:
    staleness: float                      # allowed
    times_floor: float
    slowed: float                         # deviation of the slowed common speed, inf if impossible
    waves: float                          # deviation of the best other plan found, inf if none; see plan.recommendation
    bound: float                          # proved least deviation of any strategy, nan if none
    plan: Plan


def frontier(team, points=10, judge="peak", effort="normal", highest=None, seed=0, check=False):
    """Deviation against staleness, from the freshest plan up to `highest` times the floor.  `effort` applies per point.
    Every plan found is tried again at the next, larger staleness, so the curve never goes up."""
    seconds = _seconds(effort)
    if points < 1:
        raise ValueError("a frontier needs at least one point")
    fast, unit = _normal(team)
    fast = _direct(fast, seconds, judge)
    trees, C, _ = _prepare(fast, seconds, judge)
    low = getattr(bounds.floor(fast), judge) * unit
    lap = 1 / team.wmax.min()
    first = min((C.laps if judge == "peak" else C.mean_laps) * lap if C else np.inf, low + 3 * lap)
    last = highest * low if highest else max(2.0 * low, low + 6 * lap)
    out, carry = [], []
    for S in np.geomspace(max(first, low * (1 + 1e-9)), max(last, first * 1.2), points):
        try:
            p = plan(team, staleness=float(S), judge=judge, effort=seconds, seed=seed, check=check, start=carry)
        except ValueError:
            continue
        if p.waves and p.waves.meetings is not None:
            carry = (carry + [p.waves.meetings])[-4:]
        out.append(
            FrontierPoint(
                float(S),
                float(S / low),
                p.slowed.deviation if p.slowed else np.inf,
                p.waves.deviation if p.waves else np.inf,
                p.lower_bound.value if p.lower_bound else np.nan,
                p,
            )
        )
    return out


def frontier_table(rows):
    head = f"{'staleness':>10} {'x floor':>8} {'slowed':>9} {'other':>9} {'proved least':>13}  recommended"
    f = lambda v: "-" if not np.isfinite(v) else f"{v:.4g}"
    return "\n".join(
        [head]
        + [
            f"{r.staleness:10.4g} {r.times_floor:8.3f} {f(r.slowed):>9} {f(r.waves):>9} {f(r.bound):>13}  {r.plan.recommendation}"
            for r in rows
        ]
    )
