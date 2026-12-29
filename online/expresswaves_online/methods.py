"""The methods that the online tables compare, the families of teams, disturbances and bad starts, and one function that runs any combination."""

import numpy as np

from . import protocol as net
from .protocol import FIRST_LAUNCH, HALT, LOST, NEW_PREFERENCE, RETURN, simulate
from .simulator import Result, RoleBased, Team, circle

# The strongest simple rival we could build from local rules: max-consensus, and
#   phase memory   hold the own phase schedule modulo whole laps (every method here has this)
#   trim           whoever was ahead at the last meeting drives slower by half its lead per lap
#   spread         enter the agreement with the preferred speed lowered by a random 0-6 %: no two fastest robots are equally fast
#   common cap     agree on the smallest top speed heard of, too
REPAIRED = dict(method="repaired", common_cap=1, spread=0.06)
# If all robots turn the same way, the stronger form after halts, with a slow robot and with many lost meetings: the correction ends once half of the
# lead has been given back.
TRIM_ENDS = dict(REPAIRED, trim_used_up=0.5)
# If some neighbours turn opposite ways, both trims drive teams apart (table `poor-radio-graphs`) and the rule does best without: every robot only holds
# its own phase schedule.
NO_TRIM = dict(REPAIRED, trim_gain=0)
LAUNCH_BIT = dict(pattern_laps=4.1)

# Nobody waits at a missed meeting or drives faster now and then to look for neighbours that nobody has met.  Both cost deviation and gain little: a few
# more teams keep contact with many lost meetings when neighbours turn opposite ways.
QUIET = dict(wait_laps=0, probe=0, probe_least=0, probe_end=0)
# For a poor radio, on rows: every robot drives whole laps between meetings, several meetings per period and link (cpp/whole_laps.hpp).
# The better exchange for a poor radio is GENTLE_LAPS.  WHOLE_LAPS has news about a fifth fresher and deviates about 1.4 times as much.
WHOLE_LAPS = dict(QUIET, whole_laps=1, reserve=0.02, self_test=1)
GENTLE_LAPS = dict(WHOLE_LAPS, planned_staleness=1.8)

METHODS = {
    # the IROS paper's rules (with phase memory, see above)
    "average-consensus": dict(method="average"),
    "max-consensus": dict(method="max"),
    "role-based": dict(method="role-based"),
    # repaired max-consensus
    "max repaired": REPAIRED,
    "max repaired, launch bit": dict(REPAIRED, start_pattern=1),
    "max repaired, 10% reserve": dict(REPAIRED, slow=0.9),
    "max repaired, trim used up": TRIM_ENDS,
    "max repaired, no trim": NO_TRIM,
    "max repaired, trim used up, 20% reserve": dict(REPAIRED, slow=0.8, trim_used_up=0.5),
    # waves
    "waves": {},
    "waves, launch bit": LAUNCH_BIT,
    "waves, 5% reserve": dict(reserve=0.05),
    "waves, 15% reserve": dict(reserve=0.15),
    "waves K=4.25, regions, 3% reserve": dict(K=4.25, region_share=0.6, reserve=0.03),
    "waves K=6, regions, 3% reserve": dict(K=6, region_share=0.6, reserve=0.03),
    "waves, re-timed when speeds change": dict(retime_bin=0.2),
    "waves, 5% reserve, self-test": dict(reserve=0.05, self_test=1),
    "waves, 5% reserve, no waiting and no search": dict(QUIET, reserve=0.05),
    # whole laps, for a poor radio
    "whole laps, gentle": GENTLE_LAPS,
    "whole laps": WHOLE_LAPS,
    # not a wave result: K = 1 means one common speed for everybody, i.e. max-consensus slowed by the reserve
    "K=1 (one common speed), 5% reserve": dict(K=1, reserve=0.05, **LAUNCH_BIT),
    # taken literally, the published rule has no phase memory
    "max-consensus, no phase memory": dict(method="max", phase_memory=0),
    "max with trim only, no phase memory": dict(method="repaired", phase_memory=0),
}

# On square grids.  directions="told": every robot knows before the start which way round it goes, neighbours opposite ways (chessboard).
# good trim = whoever was ahead at the last meeting gives its lead back, about two thirds of what is left in every lap, and slows down less and
# less as the lead shrinks (the plain trim keeps slowing by half the lead until the next meeting); the best setting that we know on grids.
GOOD_TRIM = dict(REPAIRED, trim_gain=1, trim_used_up=1)
GRID_METHODS = {
    "mirror rule": dict(method="mirror", reserve=0.05),
    "mirror rule, directions told": dict(method="mirror", reserve=0.05, directions="told"),
    "same start-up, all turn alike": dict(method="mirror", reserve=0.05, turn_alike=1),
    "max-consensus": METHODS["max-consensus"],
    "max-consensus, no phase memory": METHODS["max-consensus, no phase memory"],
    "max repaired": REPAIRED,
    "max repaired, good trim": GOOD_TRIM,
    "max repaired, good trim, directions told": dict(GOOD_TRIM, directions="told"),
}


# ---------------------------------------------------------------------------------------------------------------- teams
def make_team(family, n, seed):
    """preferred, phase, lo, hi, links.  family: "random" (speeds .00035-.0015 Hz, everybody's limit = the fastest preferred speed), "calibrated"
    (fitted to the IROS paper's Fig. 8), or (kind, options) of protocol.random_graph."""
    if family == "random":
        preferred, phase = net.random_chain(seed, n)
        return preferred, phase, 0.5 * preferred, np.full(n, preferred.max()), net.chain(n)
    if family == "calibrated":
        return *net.calibrated_chain(seed, n), net.chain(n)
    kind, options = family
    preferred, phase, hi, links = net.random_graph(n, seed, kind, **options)
    return preferred, phase, 0.5 * preferred, hi, links


# ---------------------------------------------------------------------------------------------------------------- one run
def run(family, n, seed, method, events=(), **options):
    """method: a name from METHODS or a dict of options.  Returns the Result of protocol.simulate plus `lap`, the lap time of the slowest limit."""
    own = {**(METHODS[method] if isinstance(method, str) else method), **options}
    preferred, phase, lo, hi, links = make_team(family, n, seed)
    if own.get("method") == "role-based":
        own.pop("method")
        r = run_role_based(preferred, phase, lo, hi, seed, events, **own)
    else:
        r = simulate(preferred, phase, links, lo=lo, hi=hi, seed=seed, events=events, **own)
    r["lap"] = 1 / hi.min()
    return r


def run_on_grid(rows, columns, seed, method, laps, judge_from, events=(), holes=0.0, **options):
    """A team on a square grid of loops (rows = 1: a row).  Times of the run, of the events and of bursts of lost
    meetings in laps of the fastest robot, `lap` minutes each.
    Preferred speeds .00035-.0015 Hz, start phases at random, everybody's limit = the fastest preferred speed."""
    own = {**(GRID_METHODS[method] if isinstance(method, str) else method), **options}
    links, colour = net.grid(rows, columns, holes, seed)
    preferred, phase = net.random_chain(seed, len(colour))
    lap = 1 / preferred.max()
    told = own.pop("directions", None) == "told"
    if told and own["method"] == "mirror":
        own["told_directions"] = 1
    elif told:
        links, phase = net.turned(links, phase, colour)
    events = [(t * lap, kind, i, a * lap if kind == HALT else a, b) for t, kind, i, a, b in events]
    own["burst"] = own.get("burst", 0) * lap
    r = simulate(preferred, phase, links, seed=seed, events=events, launch_bit=colour, T=laps * lap, measure_from=judge_from * lap, **own)
    r["lap"] = lap
    r["least_deviation_at_top_speed"] = (preferred.max() - preferred).sum() / 60
    return r


def run_role_based(preferred, phase, lo, hi, seed, events=(), T=4000, measure_from=2500, noise=0, lost_meetings=0):
    """The IROS paper's role-based accommodation (our re-implementation, chains only) in the event-driven simulator: same geometry, noise, limits and
    faults.  In its favour: couriers re-aim every minute, may drop a lap, and replan when a nominal robot is .05 lap off its prediction."""
    n = len(preferred)
    team = Team([circle(2.02 * i, 0) for i in range(n)], 0.25, preferred, phase, lo, hi, [(i, i + 1) for i in range(n - 1)])
    faults = dict(switch_off=[], switch_on=[], slow=[])
    for t, kind, i, a, b in events:
        if kind == HALT:
            faults["slow"].append((i, t, t + a, b))
        elif kind == LOST:
            faults["switch_off"].append((i, t))
        elif kind == RETURN:
            faults["switch_on"].append((i, t, a, b == 0))
        elif kind == FIRST_LAUNCH:
            faults["switch_off"].append((i, 0))
            faults["switch_on"].append((i, t, a, True))
        else:
            raise ValueError("not implemented for role-based accommodation")
    rule = RoleBased(0.006, seed=seed, spread=0.3, balance=0.3, replan_off=0.05)
    q = team.run(
        T,
        rule,
        measure_from=measure_from,
        sample_dt=1.0,
        noise=noise,
        noise_dt=1.0,
        noise_time=5.0,
        saturate=True,
        phase_memory=True,
        lost_meetings=lost_meetings,
        seed=seed + 1,
        **faults,
    )
    r = Result({k: -1.0 for k in net.SUMMARY})
    r.update(
        informed_at=q.informed_at if q.informed else -1,
        staleness=q.staleness,
        staleness_peak=q.staleness_peak,
        heard=q.heard,
        heard_peak=q.heard_peak,
        deviation=q.deviation / 60,
        staleness_t=q.staleness_t[: int(T)],
        deviation_t=q.deviation_t[: int(T)] / 60,
        deviation_of_rates=np.abs((q.phase_end - phase) / T - preferred).sum() / 60,
        extra_laps=q.deviation_t[: int(q.informed_at)].sum() / 60 if q.informed else 0,
    )
    return r


# ---------------------------------------------------------------------------------------------------------------- disturbances
FAULTS = {  # robot k, phase a at which it comes back
    "halt 5 min": lambda k, a: [(3000, HALT, k, 5, 0)],
    "halt 20 min": lambda k, a: [(3000, HALT, k, 20, 0)],
    "half speed 60 min": lambda k, a: [(3000, HALT, k, 60, 0.5)],
    "lost for good": lambda k, a: [(3000, LOST, k, 0, 0)],
    "lost 300 min, returns with memory": lambda k, a: [(3000, LOST, k, 0, 0), (3300, RETURN, k, a, 1)],
    "lost 300 min, returns blank": lambda k, a: [(3000, LOST, k, 0, 0), (3300, RETURN, k, a, 0)],
    "joins late": lambda k, a: [(3000, FIRST_LAUNCH, k, a, 0)],
}


def fault(name, seed):
    r = np.random.default_rng(1000 + seed)
    return FAULTS[name](int(r.integers(1, 10)), float(r.random()))


def changing_preferences(family, n, seed):
    """Every 100 minutes or so some robot gets a new preferred speed."""
    fastest = make_team(family, n, seed)[0].max() / 60
    r = np.random.default_rng(seed + 99)
    return [
        (500 + 100 * i + float(r.uniform(0, 50)), NEW_PREFERENCE, int(r.integers(n)), 60 * float(r.uniform(0.00035, fastest)), 0) for i in range(55)
    ]


BAD_STARTS = [
    "nearly equal speeds",
    "equal speeds, half a lap off",
    "nearly equal, bad phases",
    "two speed classes 1:2",
    "limits differ x1.3",
    "limits differ x2",
    "launch spread 1 min",
    "launch spread 5 min",
    "launch spread 60 min",
    "launch spread 300 min",
]


def bad_start(kind, seed, n=11):
    """Starts chosen to hurt: preferred, phase, hi, launch events, largest launch spread."""
    r = np.random.default_rng(5 * 10**5 + seed)
    preferred, phase = 60 * r.uniform(0.00035, 0.0015, n), r.random(n)
    hi, events, spread = None, [], 0
    if kind == "nearly equal speeds":
        preferred = 60 * 0.0009 * (1 + 1e-4 * r.standard_normal(n))
    elif kind == "equal speeds, half a lap off":
        preferred, phase = np.full(n, 60 * 0.0009), np.where(np.arange(n) % 2, 0.0, 0.5)
    elif kind == "nearly equal, bad phases":
        preferred = 60 * 0.0009 * (1 + 1e-4 * r.standard_normal(n))
        phase = (np.arange(n) * 0.5 + np.cumsum(r.choice([0.25, 0.5, 0.75], n))) % 1
    elif kind == "two speed classes 1:2":
        preferred = 60 * np.where(r.random(n) < 0.5, 0.0007, 0.0014)
    elif kind == "limits differ x1.3":
        hi = preferred.max() * r.uniform(1, 1.3, n)
    elif kind == "limits differ x2":
        hi = np.maximum(preferred, preferred.max() * r.uniform(0.5, 1, n))
    else:
        spread = float(kind.split()[2])
        launches = np.sort(r.uniform(0, spread, n))[r.permutation(n)]
        events = [(float(t), FIRST_LAUNCH, i, float(r.random()), 0) for i, t in enumerate(launches)]
    return preferred, phase, np.full(n, preferred.max()) if hi is None else hi, events, spread


START_VARIANTS = {
    "waves, no bit": lambda spread, common: {},
    "waves, bit held 4.1 laps": lambda spread, common: LAUNCH_BIT,
    "waves, bit held longer, common speed": lambda spread, common: dict(LAUNCH_BIT, launch_spread=spread, pattern_speed=common),
    "max repaired": lambda spread, common: REPAIRED,
}


def run_bad_start(kind, seed, variant, T=6000, measure_from=5000):
    preferred, phase, hi, events, spread = bad_start(kind, seed)
    options = START_VARIANTS[variant](spread, hi.min())
    r = simulate(preferred, phase, net.chain(len(preferred)), hi=hi, seed=seed, events=events, T=T, measure_from=measure_from, **options)
    r["last_launch"] = max([e[0] for e in events], default=0)
    r["lap"] = 1 / hi.min()
    r["slow_speed_allowed"] = bool((0.5 * preferred <= 0.75 * hi.min() + 1e-12).all())
    return r


# ---------------------------------------------------------------------------------------------------------------- trying to break the protocol
def breaker_case(seed, lossy=False):
    """Random graph, limits, settings, noise, drift, halts, losses, returns, late joins and new preferences; then 3000 minutes to heal and 1000 to
    measure.  lossy: also lost and one-sided meetings, and robots that know their own phase only roughly."""
    r = np.random.default_rng(seed + 777)
    pick = lambda *x: float(r.choice(x))
    n, kind, ratio, mixed = int(r.integers(3, 17)), str(r.choice(["chain", "tree", "loops", "ring"])), pick(1, 1.3, 1.8), bool(r.random() < 0.5)
    if kind == "chain":
        preferred, phase = net.random_chain(seed, n)
        hi, links, ratio, mixed = np.full(n, preferred.max()), net.chain(n), 1.0, False
    else:
        preferred, phase, hi, links = net.random_graph(n, seed, kind, mixed=mixed, limit_ratio=ratio)
    options = dict(
        noise=pick(0, 0.01, 0.03),
        clock_drift=pick(0, 1e-4, 1e-3),
        bias=pick(0, 0, 0.01),
        region_share=pick(0, 0.6),
        K=pick(1, 2, 3, 4, 6),
        reserve=pick(0, 0.05),
        pattern_laps=pick(0, 4.1),
        retime_bin=pick(0, 0.2),
        exact_rate=int(r.random() < 0.3),
    )
    events, absent, t = [], {}, float(r.uniform(0, 300))
    for _ in range(int(r.integers(1, 9))):
        i, kind_ = int(r.integers(n)), int(r.choice([HALT, HALT, LOST, NEW_PREFERENCE]))
        if i not in absent:
            if kind_ == HALT:
                events.append((t, HALT, i, float(r.uniform(2, 60)), pick(0, 0.5)))
            elif kind_ == NEW_PREFERENCE:
                events.append((t, NEW_PREFERENCE, i, 60 * float(r.uniform(0.00035, hi[i] / 60)), 0))
            else:
                events.append((t, LOST, i, 0, 0))
                absent[i] = "may return"
                back = t + float(r.uniform(30, 900))
        if kind_ == LOST and i in absent and r.random() < 0.8 and absent[i] == "may return":
            events.append((back, RETURN, i, float(r.random()), int(r.random() < 0.5)))
            absent[i] = "has returned"
        t += float(r.uniform(20, 500))
    if r.random() < 0.3 and 0 not in absent:
        events.append((float(r.uniform(100, 2000)), FIRST_LAUNCH, 0, float(r.random()), 0))
    r = np.random.default_rng(seed + 31337)
    if lossy:
        options.update(lost_meetings=pick(0, 0.05, 0.2), one_sided=pick(0, 0.1), phase_error=pick(0, 0.005, 0.02))
    else:
        options.update(lost_meetings=0.0, one_sided=0.0, phase_error=0.0)
    last = max(e[0] for e in events)
    options.update(T=last + 4000, measure_from=last + 3000)
    return dict(preferred=preferred, phase=phase, links=links, hi=hi, seed=seed, events=events, **options), dict(
        kind=kind, limit_ratio=ratio, mixed=mixed
    )
