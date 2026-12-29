"""Event-driven simulator of robots on closed loops that exchange news only while they are in radio range.

    team = Team(paths, radius, preferred, phase, lo, hi)
    r = team.run(9000, "max", measure_from=6500)        # r.staleness, r.deviation, r.informed, ...

Rules: "max", "average", "constant" (everybody at its preferred speed), Repaired(...), RoleBased(...), Plan(knots, period), or any Python
object with some of the methods start(team), contact(team, i, j), parting(team, i, j), timer(team, i, tag).  Units are up to you as long as
speeds are laps per unit of time; the instances in instances.py use minutes and laps/min.  See docs/SIMULATOR.md.
"""

import ctypes as ct
from dataclasses import dataclass

import numpy as np

from ._native import load

_int, _dbl, _ptr, _str = ct.c_int, ct.c_double, ct.c_void_p, ct.c_char_p
_D = np.ctypeslib.ndpointer(np.float64, flags="C")
_I = np.ctypeslib.ndpointer(np.int32, flags="C")
_F = np.ctypeslib.ndpointer(np.float32, flags="C")
_CALLBACK = ct.CFUNCTYPE(None, _int, _int, _int)
_lib = load("simulator")
for _name, _result, _args in [
    ("sim_new", _ptr, [_int, _D, _dbl, _D, _D]),
    ("sim_free", None, [_ptr]),
    ("sim_option", _int, [_ptr, _str, _dbl]),
    ("sim_limits", None, [_ptr, _D, _D]),
    ("sim_add_pair", None, [_ptr, _int, _int]),
    ("sim_find_pairs", _int, [_ptr]),
    ("sim_pairs", None, [_ptr, _I]),
    ("sim_switch_off", None, [_ptr, _int, _dbl]),
    ("sim_switch_on", None, [_ptr, _int, _dbl, _dbl, _int]),
    ("sim_slow", None, [_ptr, _int, _dbl, _dbl]),
    ("run_constant", None, [_ptr, _dbl]),
    ("run_consensus", None, [_ptr, _dbl, _int]),
    ("run_repaired", None, [_ptr, _dbl, _dbl, _int, _dbl, _dbl]),
    ("run_plan", None, [_ptr, _dbl, _I, _D, _D, _D, _I]),
    ("run_role_based", _int, [_ptr, _dbl, _dbl, _dbl, _dbl, _dbl, _dbl, _int, _dbl, _dbl, _I]),
    ("run_foreign", None, [_ptr, _dbl, _CALLBACK]),
    ("sim_now", _dbl, [_ptr]),
    ("sim_phase", _dbl, [_ptr, _int]),
    ("sim_speed", _dbl, [_ptr, _int]),
    ("sim_distance", _dbl, [_ptr, _int, _int]),
    ("sim_knows", _dbl, [_ptr, _int, _int]),
    ("sim_set_speed", None, [_ptr, _int, _dbl]),
    ("sim_set_timer", None, [_ptr, _int, _dbl, _int]),
    ("sim_summary", None, [_ptr, _D]),
    ("sim_settled", _dbl, [_ptr, _dbl]),
    ("sim_samples", _int, [_ptr]),
    ("sim_series", None, [_ptr, _D, _D, _D, _D]),
    ("sim_state", None, [_ptr, _F, _F]),
    ("sim_n_contacts", _int, [_ptr]),
    ("sim_contacts", None, [_ptr, _D]),
    ("sim_n_speeds", _int, [_ptr]),
    ("sim_speeds", None, [_ptr, _D]),
    ("sim_final", None, [_ptr, _D, _D]),
    ("path_info", None, [_D, _D]),
    ("path_positions", None, [_D, _int, _D, _D]),
    ("rectangles", _int, [_D, _D, _dbl, _int, _D]),
    ("measure", _int, [_int, _int, _dbl, _D, _dbl, _D, _D, _dbl, _int, _I, _dbl, _D, _D, _D, _int]),
]:
    _f = getattr(_lib, _name)
    _f.restype, _f.argtypes = _result, _args

SUMMARY = (
    "staleness",  # time average over [measure_from, T]; pairs that have never communicated count from t = 0
    "staleness_peak",
    "heard",  # the same, but pairs that have never communicated are left out, as the IROS paper's Fig. 8(a) seems to do
    "heard_peak",
    "deviation",  # sum over robots of |speed - preferred speed|
    "deviation_peak",
    "jain",
    "informed_at",  # first time at which every pair has communicated (inf: never)
    "pairs_unheard",
    "n_contacts",  # meetings, including those that failed
    "n_events",
    "n_steps",
    "limit_slack",  # negative: a rule asked for a speed outside [lo, hi]
    "n_failed",  # meetings lost because of the option lost_meetings
)


def _f64(x):
    return np.ascontiguousarray(x, np.float64)


def _paths(paths):
    return _f64(paths).reshape(-1, 9)


# ---------------------------------------------------------------------------------------------------------------- loops
def circle(x, y, r=1.0, sense=1):
    """Phase 0 at angle 0; sense = +1 counter-clockwise, -1 clockwise."""
    return [x, y, r, r, sense, sense, np.pi / 2, 0.0, 0.0]


def lissajous(x, y, A, B, a=1, b=1, da=np.pi / 2, db=0.0, rot=0.0):
    """(A sin(2 pi a phase + da), B sin(2 pi b phase + db)), rotated by rot, moved to (x, y)."""
    return [x, y, A, B, a, b, da, db, rot]


def position(path, phase):
    phase = _f64(np.atleast_1d(phase)).ravel()
    xy = np.empty((len(phase), 2))
    _lib.path_positions(_f64(path), len(phase), phase, xy)
    return xy


def path_info(path):
    """A robot limited to v metres per second may drive at most v / max_speed_per_lap laps per second."""
    out = np.empty(2)
    _lib.path_info(_f64(path), out)
    return dict(length=out[0], max_speed_per_lap=out[1])


# ---------------------------------------------------------------------------------------------------------------- rules
class Plan:
    """Play knots[i] = rows of (time, unwrapped phase), constant speed in between.  period > 0 (one number or one per robot): the knots from
    index repeat_from[i] on repeat for ever."""

    def __init__(self, knots, period=0.0, repeat_from=None):
        knots = [np.asarray(k, float) for k in knots]
        if any((np.diff(k[:, 0]) <= 0).any() for k in knots):
            raise ValueError("knot times must increase")
        n = len(knots)
        self.knots = knots
        self.period = _f64(np.broadcast_to(np.asarray(period, float), (n,)))
        self.repeat_from = np.ascontiguousarray(np.zeros(n) if repeat_from is None else repeat_from, np.int32)


@dataclass
class Repaired:
    """Max-consensus with our repairs (cpp/rules.hpp).  Run it with phase_memory=True, noise_dt=1."""

    slow: float = 1.0  # everybody drives at this share of the agreed speed
    trim: bool = True
    spread: float = 0.06
    seed: int = 0


@dataclass
class RoleBased:
    """The IROS paper's role-based accommodation, re-implemented (cpp/role_based.hpp says what is taken from the text and what is a free choice)."""

    grid: float  # all preferred speeds are multiples of this
    spread: float = 1.0
    balance: float = 0.0
    longest: float = 0.0  # longest edge of a plan (0: no limit)
    keep: float = 1.0  # share of the possible meetings the planner looks at
    virtual: str = "mean"  # speed of the virtual nominal robot: mean, min, max, random
    replan_off: float = 0.0  # > 0: a nominal robot this many laps off its prediction makes the courier replan (our addition)
    seed: int = 0


class Result(dict):
    __getattr__ = dict.__getitem__


class Team:
    def __init__(self, paths, radius, preferred, phase, lo=None, hi=None, pairs=None):
        """pairs: the pairs of robots that can meet; None = found from the geometry."""
        self.paths = _paths(paths)
        self.n = n = len(self.paths)
        self.radius = float(radius)
        self.preferred, self.phase = _f64(preferred), _f64(phase)
        self.lo = _f64(np.broadcast_to(0.0 if lo is None else lo, n))
        self.hi = _f64(np.broadcast_to(np.inf if hi is None else hi, n))
        self._sim = None
        if pairs is None:
            h = _lib.sim_new(n, self.paths, self.radius, self.preferred, self.phase)
            pairs = np.empty((_lib.sim_find_pairs(h), 2), np.int32)
            if len(pairs):
                _lib.sim_pairs(h, pairs)
            _lib.sim_free(h)
        self.pairs = np.asarray(pairs, np.int32).reshape(-1, 2)

    def run(
        self,
        T,
        rule,
        measure_from=None,
        sample_dt=0.0,
        sample_state=False,
        contacts=False,
        speeds=False,
        switch_off=(),
        switch_on=(),
        slow=(),
        settle_within=0.05,
        seed=1,
        **options,
    ):
        """Simulate [0, T].  Averages and peaks are taken over [measure_from, T] (default: the second half).

        sample_dt      > 0: time series `t`, `staleness_t`, `heard_t`, `deviation_t`, `jain_t` (and with sample_state `phase_t`, `speed_t`)
        contacts       also return `contact_log`, rows of i, j, begin, end;   speeds: `speed_log`, rows of t, i, phase, speed
        switch_off     (robot, time): radio and wheels stop;   switch_on: (robot, time[, phase it reappears at[, memory lost]])
        slow           (robot, from, until, share of its speed); 0 = halted with the radio on
        options        noise, noise_dt, noise_time, servo_gain, lost_meetings, saturate, phase_memory, tolerance  (cpp/simulator.hpp)
        """
        h = self._sim = _lib.sim_new(self.n, self.paths, self.radius, self.preferred, self.phase)
        try:
            _lib.sim_limits(h, self.lo, self.hi)
            for i, j in self.pairs:
                _lib.sim_add_pair(h, i, j)
            options.update(
                measure_from=T / 2 if measure_from is None else measure_from,
                sample_dt=sample_dt,
                sample_state=sample_state,
                log_contacts=contacts,
                log_speeds=speeds,
                seed=seed,
            )
            for name, value in options.items():
                if _lib.sim_option(h, name.encode(), float(value)):
                    raise TypeError(f"unknown option {name}")
            for i, t in switch_off:
                _lib.sim_switch_off(h, i, t)
            for i, t, *more in switch_on:
                phase, blank = (*more, -1.0, 0)[:2] if len(more) != 1 else (more[0], 0)
                _lib.sim_switch_on(h, i, t, phase, int(blank))
            for i, a, b, share in slow:
                _lib.sim_slow(h, i, a, share)
                _lib.sim_slow(h, i, b, 1.0)
            r = Result()
            self._run(h, float(T), rule, r)
            self._collect(h, r, sample_dt, sample_state, contacts, speeds, settle_within)
            return r
        finally:
            self._sim = None
            _lib.sim_free(h)

    def _run(self, h, T, rule, r):
        if rule in ("max", "average"):
            _lib.run_consensus(h, T, rule == "average")
        elif isinstance(rule, str) and rule == "constant":
            _lib.run_constant(h, T)
        elif isinstance(rule, Repaired):
            _lib.run_repaired(h, T, rule.slow, rule.trim, rule.spread, rule.seed)
        elif isinstance(rule, Plan):
            if len(rule.knots) != self.n:
                raise ValueError("one list of knots per robot")
            all_knots = np.concatenate(rule.knots)
            count = np.array([len(k) for k in rule.knots], np.int32)
            _lib.run_plan(h, T, count, _f64(all_knots[:, 0]), _f64(all_knots[:, 1]), rule.period, rule.repeat_from)
        elif isinstance(rule, RoleBased):
            r["courier"] = np.empty(self.n, np.int32)
            virtual = ("mean", "min", "max", "random").index(rule.virtual)
            r["plans"] = _lib.run_role_based(
                h, T, rule.grid, rule.spread, rule.balance, rule.longest, rule.keep, virtual, rule.replan_off, rule.seed, r["courier"]
            )
        elif isinstance(rule, str):
            raise ValueError(f"unknown rule {rule}")
        else:
            self._run_python(h, T, rule)

    def _run_python(self, h, T, rule):
        methods = [getattr(rule, name, None) for name in ("start", "contact", "parting", "timer")]
        errors = []

        def call(kind, i, j):
            if methods[kind] and not errors:  # an exception cannot pass through C++: keep it, raise it after the run
                try:
                    methods[kind](self, *(() if kind == 0 else (i, j)))
                except BaseException as e:
                    errors.append(e)

        _lib.run_foreign(h, T, _CALLBACK(call))
        if errors:
            raise errors[0]

    def _collect(self, h, r, sample_dt, sample_state, contacts, speeds, settle_within):
        out = np.empty(len(SUMMARY))
        _lib.sim_summary(h, out)
        r.update(zip(SUMMARY, out.tolist()))
        r["informed"] = r.pairs_unheard == 0
        r["settled_at"] = _lib.sim_settled(h, (1 + settle_within) * r.staleness_peak)
        m = _lib.sim_samples(h)
        if m:
            series = [np.empty(m) for _ in range(4)]
            _lib.sim_series(h, *series)
            r.update(zip(("staleness_t", "heard_t", "deviation_t", "jain_t"), series), t=np.arange(m) * sample_dt)
        if sample_state:
            r["phase_t"], r["speed_t"] = np.empty((2, m, self.n), np.float32)
            _lib.sim_state(h, r["phase_t"], r["speed_t"])
        if contacts:
            r["contact_log"] = np.empty((_lib.sim_n_contacts(h), 4))
            _lib.sim_contacts(h, r["contact_log"])
        if speeds:
            r["speed_log"] = np.empty((_lib.sim_n_speeds(h), 4))
            _lib.sim_speeds(h, r["speed_log"])
        r["phase_end"], r["speed_end"] = np.empty((2, self.n))
        _lib.sim_final(h, r["phase_end"], r["speed_end"])

    # ---- for rules written in Python, only while run() is under way.  Touch only the robots named in the call: nothing enforces it.
    def now(self):
        return _lib.sim_now(self._sim)

    def get_phase(self, i):
        return _lib.sim_phase(self._sim, i)

    def get_speed(self, i):
        return _lib.sim_speed(self._sim, i)

    def set_speed(self, i, laps_per_time):
        _lib.sim_set_speed(self._sim, i, laps_per_time)

    def set_timer(self, i, when, tag=0):
        _lib.sim_set_timer(self._sim, i, when, tag)

    def knows(self, i, j):
        """Newest time stamp robot i holds about robot j (-inf: never heard of it)."""
        return _lib.sim_knows(self._sim, i, j)

    def distance(self, i, j):
        return _lib.sim_distance(self._sim, i, j)


# ---------------------------------------------------------------------------------------------------------------- positions only
def measure_positions(xy, dt, radius, paths, preferred, pairs=None, measure_from=0.0, window=None):
    """Staleness and deviation from sampled positions xy[k, i] = (x, y) alone; separate code, meant as an independent check of any planner or simulator.

    Straight motion between samples.  Deviation = |laps driven in a window / window - preferred speed|, averaged over windows (default: dt)."""
    xy, paths, preferred = _f64(xy), _paths(paths), _f64(preferred)
    m, n, _ = xy.shape
    if pairs is None:
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    pairs = np.ascontiguousarray(pairs, np.int32).reshape(-1, 2)
    out, laps, log = np.empty(9), np.empty(n), np.empty((200000, 4))
    k = _lib.measure(n, m, dt, xy, radius, paths, preferred, measure_from, len(pairs), pairs, window or dt, out, laps, log, len(log))
    names = ("staleness", "staleness_peak", "heard", "heard_peak", "deviation", "informed_at", "closest", "off_path", "n_contacts")
    return Result(zip(names, out.tolist()), laps=laps, contact_log=log[:k].copy())


def positions(paths, speed_log, T, dt):
    """Times and positions every dt from the speed_log of a run."""
    paths = _paths(paths)
    t = np.arange(int(np.floor(T / dt + 1e-9)) + 1) * dt
    xy = np.empty((len(t), len(paths), 2))
    for i, path in enumerate(paths):
        _, _, phase, speed = own = speed_log[speed_log[:, 1] == i].T
        k = np.searchsorted(own[0], t + 1e-12, "right") - 1
        xy[:, i] = position(path, phase[k] + speed[k] * (t - own[0][k]))
    return t, xy


# ---------------------------------------------------------------------------------------------------------------- contact regions
def contact_region(path_i, path_j, radius, N=400):
    """Where on the torus of phase pairs two robots are in range.  One dict per connected component:

    center    phases (i, j) of the closest approach;   distance  that distance
    rect      largest inscribed rectangle (i from, i to, j from, j to): being in it at the same time guarantees contact
    points    raster points in range, unwrapped around the center
    """
    room = np.empty((1000, 4))
    rects = room[: _lib.rectangles(_f64(path_i), _f64(path_j), radius, len(room), room)].copy()
    grid = np.arange(N) / N
    a, b = position(path_i, grid), position(path_j, grid)
    d2 = (a[:, None, 0] - b[None, :, 0]) ** 2 + (a[:, None, 1] - b[None, :, 1]) ** 2
    near = d2 <= radius * radius
    seen = np.zeros_like(near)
    out = []
    for first in map(tuple, np.argwhere(near)):
        if seen[first]:
            continue
        seen[first] = True
        stack, pts = [first], []
        while stack:
            i, j = stack.pop()
            pts.append((i, j))
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    q = (i + di) % N, (j + dj) % N
                    if near[q] and not seen[q]:
                        seen[q] = True
                        stack.append((i + di, j + dj))
        pts = np.array(pts)
        center = pts[np.argmin(d2[pts[:, 0] % N, pts[:, 1] % N])] / N
        h = 1 / N
        for _ in range(25):
            u, v = (c + h * np.linspace(-1, 1, 9) for c in center)
            A, B = position(path_i, u), position(path_j, v)
            e = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
            x, y = np.unravel_index(e.argmin(), e.shape)
            center = np.array([u[x], v[y]])
            h *= 0.5
        laps = np.floor(center)
        center = center - laps
        rect, own = None, {(int(i) % N, int(j) % N) for i, j in pts}
        for q in rects:
            x, y = (q[0] + q[1]) / 2, (q[2] + q[3]) / 2
            if (int(round(x * N)) % N, int(round(y * N)) % N) in own:
                dx, dy = np.round(center[0] - x), np.round(center[1] - y)
                rect = q + np.array([dx, dx, dy, dy])
        out.append(dict(center=center, distance=float(e.min()), rect=rect, points=pts / N - laps))
    return out
