"""The leaderless online protocol and its simple rivals in one fixed-step world (cpp/protocol_world.cpp, controller: cpp/robot.hpp).

    preferred, phase = random_chain(seed, 11)
    r = simulate(preferred, phase, chain(11), T=4000, measure_from=2500, K=4, reserve=.05)
    r.informed_at, r.staleness, r.staleness_peak, r.deviation, r.staleness_t      # minutes, Hz

method="waves" (default), "max", "average", "repaired" or "mirror" (for grids: cpp/mirror.hpp).  Speeds in laps/min, phases in laps; deviations are returned in Hz as in the IROS paper.
All other options: OPTIONS below and docs/PROTOCOL.md.
"""

import ctypes as ct

import numpy as np

from ._native import load
from .simulator import Result

_D = np.ctypeslib.ndpointer(np.float64, flags="C")
_I = np.ctypeslib.ndpointer(np.int32, flags="C")
_library = load("protocol")
_run = _library.protocol_run
_run.restype = ct.c_int
_run.argtypes = [
    ct.c_int,
    _D,
    _D,
    _D,
    _D,
    ct.c_int,
    _I,
    _I,
    _D,
    _D,
    _I,
    _I,
    ct.c_int,
    ct.POINTER(ct.c_char_p),
    _D,
    ct.c_int,
    ct.c_int,
    _D,
    _D,
    _D,
    ct.c_int,
    _D,
    _D,
]

METHODS = {"average": 0, "max": 1, "waves": 2, "repaired": 3, "mirror": 4}
HALT, LOST, RETURN, FIRST_LAUNCH, NEW_PREFERENCE = 1, 2, 3, 4, 5  # events (time, kind, robot, a, b), see cpp/protocol_world.cpp

SUMMARY = (
    "informed_at",  # first time at which everybody has news of everybody (-1: never)
    "extra_laps",  # laps driven too much or too little by then, whole team
    "staleness",  # mean and peak over [measure_from, T]
    "staleness_peak",
    "deviation",  # sum over robots of |speed - preferred speed|, Hz
    "deviation_of_rates",  # the same for mean speeds over the window
    "meetings",
    "version",  # newest timetable, timetables issued, and what the newest one promises
    "issued",
    "table_staleness",
    "table_deviation",
    "table_infeasible",
    "agreed",  # everybody follows the same timetable
    "all_met_at",  # first time at which every pair of neighbours has met
    "smallest_table",  # robots in the timetable, worst robot
    "longest_silence",  # longest time in the window without a meeting on some link
    "released_at",  # last time at which a robot gave up a neighbour that was switched off (-1: never)
    "wrongly_dropped",  # how often a robot gave up a neighbour that was there
    "u_turns",  # mirror rule: U-turns per robot, and of the robot with the most
    "u_turns_most",
)

# Defaults.  World and consensus rules: struct Options in cpp/protocol_world.cpp.  Waves: struct Settings in cpp/messages.hpp.
OPTIONS = dict(
    # world
    T=3000,
    dt=0.05,
    radius=0.25,
    gap=0.02,
    measure_from=2000,
    record_every=0,
    # disturbances
    noise=0,
    noise_time=5,
    bias=0,
    clock_drift=0,
    lost_meetings=0,
    one_sided=0,
    burst=0,
    phase_error=0,
    phase_error_time=5,
    enforce_limits=1,
    # consensus rules
    phase_memory=1,
    spread=0,
    slow=1,
    common_cap=0,
    trim_used_up=0,
    trim_gain=0.5,
    start_pattern=0,
    # waves: timetable
    K=4,
    region_share=0,
    reserve=0,
    staleness_slack=0.5,
    sweep=0.04,
    retime_bin=0,
    exact_rate=0,
    # waves: growing clusters, looking for neighbours
    cluster_laps=2.7,
    cluster_spread=0.25,
    solo_slowest=0.45,
    solo_laps=3.5,
    search_bias=0.5,
    probe=0.15,
    probe_least=0.05,
    probe_end=0.35,
    # waves: patience
    quiet_periods=1.5,
    wait_laps=0.12,
    wait_for_partner=1,
    missed_periods=8,
    chance_after=2,
    chance_laps=1.1,
    # timetables of whole laps for a poor radio, instead of waves
    whole_laps=0,
    planned_loss=0.2,
    planned_staleness=1.45,
    draft_steps=1.5e4,
    search_steps=2e5,
    careful_after=8,
    missed_meetings=36,
    # a robot finds out that it has become slow
    self_test=0,
    # waves: launch bit
    pattern_laps=0,
    pattern_slow=0.75,
    pattern_speed=0,
    launch_spread=0,
    # mirror rule: struct Settings in cpp/mirror.hpp (its reserve is the one above)
    farewell_laps=1,
    miss_laps=2.5,
    search_chance=0.125,
    searches=2,
    lone_laps=12,
    turn_alike=0,
    told_directions=0,
)


def simulate(preferred, phase, links, lo=None, hi=None, seed=0, events=(), launch_bit=None, method="waves", **options):
    """links: rows (a, b, phase of a at the contact, phase of b, 1 if both pass the contact in the same direction).

    lo, hi default to half the own preferred speed and the fastest preferred speed of the team.
    Returns the SUMMARY plus staleness_t and deviation_t (one value per minute) and, with record_every = k, phase_t (every k steps)."""
    n = len(preferred)
    column = lambda x, dtype=np.float64: np.ascontiguousarray(np.broadcast_to(x, n), dtype)
    preferred = column(preferred)
    lo = column(0.5 * preferred if lo is None else lo)
    hi = column(preferred.max() if hi is None else hi)
    check_speeds(preferred, lo, hi)
    bit = column(np.arange(n) % 2 if launch_bit is None else launch_bit, np.int32)
    a, b, phase_a, phase_b, same_way = np.array(links, float).reshape(-1, 5).T
    unknown = set(options) - set(OPTIONS)
    if unknown:
        raise TypeError(f"unknown options {sorted(unknown)}")
    if method == "mirror" and np.any(same_way):
        raise ValueError("mirror robots may turn round: give all contact phases counter-clockwise and same_way = 0, see turned()")
    o = {**OPTIONS, **options}
    _check(o)
    values = np.array([METHODS[method], *o.values()], float)
    names = (ct.c_char_p * len(values))(b"method", *(k.encode() for k in o))
    events = np.array(sorted(events), float).reshape(-1, 5)
    room = int(o["T"]) + 2
    staleness, deviation, out = np.zeros(room), np.zeros(room), np.zeros(len(SUMMARY))
    every = int(o["record_every"])
    steps = int(o["T"] / o["dt"])
    phases = np.zeros(((steps + every - 1) // every if every else 0, n))
    as_int = lambda x: np.ascontiguousarray(x, np.int32)
    m = _run(
        n,
        preferred,
        lo,
        hi,
        column(phase),
        len(a),
        as_int(a),
        as_int(b),
        np.ascontiguousarray(phase_a),
        np.ascontiguousarray(phase_b),
        as_int(same_way),
        bit,
        len(values),
        names,
        values,
        seed,
        len(events),
        np.ascontiguousarray(events),
        staleness,
        deviation,
        room,
        out,
        phases,
    )
    if m < 0:
        raise TypeError(f"unknown option {names[-1 - m].decode()}")
    return Result(zip(SUMMARY, out.tolist()), staleness_t=staleness[:m], deviation_t=deviation[:m], phase_t=phases)


def _check(o):
    """Refuses option values that would give a meaningless run without a word."""
    if not 0 <= o["reserve"] < 1:
        raise ValueError("reserve is a share of the speed: 0 <= reserve < 1")
    if min(o["lost_meetings"], o["one_sided"]) < 0 or o["lost_meetings"] + o["one_sided"] > 1:
        raise ValueError("lost_meetings and one_sided are shares of all meetings: neither below 0, together at most 1")
    if o["burst"] < 0:
        raise ValueError("burst is the mean length of a spell of lost meetings in minutes: at least 0")
    if o["burst"] > 0 and o["one_sided"] > 0:
        raise ValueError("bursts and one-sided meetings cannot be combined")
    check_whole_laps(o)


def check_whole_laps(o):
    if not 0 <= o["planned_loss"] <= 0.6:
        raise ValueError("planned_loss is the share of lost meetings that a timetable of whole laps is made for: 0 to .6")
    if not 1 <= o["planned_staleness"] < np.inf:
        raise ValueError("planned_staleness is a multiple of the least that one common speed can do: at least 1")
    if not 1 <= min(o["draft_steps"], o["search_steps"]) < np.inf:
        raise ValueError("draft_steps and search_steps: at least 1")


def check_speeds(*speeds):
    if not all(np.isfinite(x).all() and (x > 0).all() for x in speeds):
        raise ValueError("preferred speeds and speed limits must be finite and above 0")


# ---------------------------------------------------------------------------------------------------------------- teams
def chain(n):
    """Touching loops in a row, all turning the same way."""
    return [(i, i + 1, 0.0, 0.5, 0) for i in range(n - 1)]


def grid(rows, columns, holes=0.0, seed=0):
    """Links of a square grid of touching loops, all turning counter-clockwise, and one bit per robot: the colour of its cell on a chessboard.
    holes: each cell is left out with this probability, drawn again until at least one is missing and the rest is connected; numbered row by row."""
    if rows < 1 or columns < 1 or not 0 <= holes < 1:
        raise ValueError("a grid needs at least one row and one column, and 0 <= holes < 1")
    cells = [(r, c) for r in range(rows) for c in range(columns)]
    if holes > 0:
        cells = _with_holes(cells, holes, np.random.default_rng(seed + 5000))
    number = {cell: i for i, cell in enumerate(cells)}
    links = [(i, number[r, c + 1], 0.0, 0.5, 0) for (r, c), i in number.items() if (r, c + 1) in number]
    links += [(i, number[r + 1, c], 0.25, 0.75, 0) for (r, c), i in number.items() if (r + 1, c) in number]
    return links, np.array([(r + c) % 2 for r, c in cells])


def _with_holes(cells, holes, random, tries=10000):
    for _ in range(tries):
        kept = [cell for cell, u in zip(cells, random.random(len(cells))) if u >= holes]
        if len(kept) < len(cells) and _connected(kept):
            return kept
    raise ValueError(f"found no connected grid with a share {holes} of {len(cells)} cells left out in {tries} tries")


def _connected(cells):
    left, todo = set(cells[1:]), cells[:1]
    while todo:
        r, c = todo.pop()
        for near in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if near in left:
                left.remove(near)
                todo.append(near)
    return bool(cells) and not left


def turned(links, phase, turn):
    """The same loops and places when the robots with turn = 1 drive the other way round from the start.  Phases then count along the drive."""
    sign = np.where(np.asarray(turn) > 0, -1, 1)
    links = [(a, b, sign[a] * pa, sign[b] * pb, int(same_way != (sign[a] != sign[b]))) for a, b, pa, pb, same_way in links]
    return links, sign * np.asarray(phase)


def random_chain(seed, n, slowest=0.00035, fastest=0.0015):
    """Preferred speeds (uniform, given in Hz, returned in laps/min) and phases."""
    r = np.random.default_rng(seed)
    return 60 * r.uniform(slowest, fastest, n), r.random(n)


def calibrated_chain(seed, n):
    """The family fitted to the IROS paper's Fig. 8: preferred, phase, lo, hi (frequencies on a grid, common limits .0004 and .0015 Hz)."""
    r = np.random.default_rng(seed + 31)
    preferred = 60 * 1e-4 * r.integers(4, 16, n)
    return preferred, r.random(n), np.full(n, 0.024), np.full(n, 0.09)


def random_graph(n, seed, kind="tree", mixed=True, limit_ratio=1.0, max_degree=4):
    """preferred, phase, hi, links of a random "tree", "ring" or tree with "loops".  Contacts sit at random phases, at least .12 lap apart on
    a loop; mixed: random directions of travel; top speeds are drawn from [1 / limit_ratio, 1] times the fastest preferred speed."""
    r = np.random.default_rng(seed + 10**6)
    preferred, phase = 60 * r.uniform(0.00035, 0.0015, n), r.random(n)
    hi = np.maximum(preferred.max() * r.uniform(1 / limit_ratio, 1, n), preferred)
    direction = r.integers(0, 2, n) if mixed else np.zeros(n, int)
    contacts, links = [[] for _ in range(n)], []

    def place(i):
        for _ in range(10000):
            p = r.random()
            if all(abs((p - q + 0.5) % 1 - 0.5) > 0.12 for q in contacts[i]):
                contacts[i].append(p)
                return p
        raise RuntimeError("no room for another contact")

    def link(a, b):
        links.append((a, b, place(a), place(b), int(direction[a] != direction[b])))

    if kind == "ring":
        for i in range(n):
            link(i, (i + 1) % n)
        return preferred, phase, hi, links
    for i in range(1, n):
        link(int(r.choice([j for j in range(max(0, i - 4), i) if len(contacts[j]) < max_degree])), i)
    if kind == "loops":
        for _ in range(200):
            a, b = sorted(int(x) for x in r.choice(n, 2, replace=False))
            if (a, b) not in {e[:2] for e in links} and len(contacts[a]) < max_degree and len(contacts[b]) < max_degree:
                link(a, b)
            if len(links) >= n - 1 + n // 5:
                break
    return preferred, phase, hi, links
