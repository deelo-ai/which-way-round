"""The problem: robots on closed loops, their speed ranges, and where in phase-phase space pairs can talk.

All speeds are lap rates (laps per time unit).  The time unit is yours: seconds, minutes, laps at top speed.
"""
from dataclasses import dataclass, replace
import json
from numbers import Real
import numpy as np
from . import paths as _paths
from .regions import area, extract, hull, largest_error, scaled, trimmed

DIRECTIONS = ("given", "free", "reversed")
FILE_KEYS = {"team file": ("robots", "radius", "contacts", "time_unit", "speed_unit", "directions", "late", "range_margin", "patch_margin"),
             "robot": ("path", "preferred", "minimum", "maximum", "name", "speed_unit", "direction"),
             "contact": ("robots", "at", "patches", "outer")}


def _known(d, what, name=""):
    """Refuse unknown words in a team file: a misspelled one would otherwise be ignored without a word."""
    for k in d:
        if k not in FILE_KEYS[what]:
            raise ValueError(f"{what}{name}: unknown {k!r}; known are {', '.join(FILE_KEYS[what])}")


def _directions(wanted, n):
    """One word per robot from one word for everybody or a list with one word (or None: 'given') per robot."""
    if wanted is not None and not isinstance(wanted, (str, list, tuple, np.ndarray)):
        raise ValueError(f"directions are one of {', '.join(DIRECTIONS)} or a list with one such word per robot, not {wanted!r}")
    words = [wanted] * n if wanted is None or isinstance(wanted, str) else list(wanted)
    words = ["given" if w is None else w for w in words]
    if len(words) != n:
        raise ValueError(f"{len(words)} directions for {n} robots")
    for w in words:
        if not isinstance(w, str) or w not in DIRECTIONS:
            raise ValueError(f"a direction is one of {', '.join(DIRECTIONS)}, not {w!r}")
    return words


@dataclass
class Robot:
    """One robot on a given path.  Speeds are lap rates, or distances per time with unit='distance'.
    A plan holds the lap rate constant on every stretch.  So with unit='distance' the preferred and the lowest speed are means over a
    lap (speed / length), and the highest speed is a limit that holds everywhere, also where the path is run through fastest."""
    path: object
    preferred: float
    minimum: float = None                 # default: half the preferred speed
    maximum: float = None                 # default: the largest preferred speed in the team
    name: str = None
    unit: str = "laps"
    direction: str = None  # 'given': as the path runs; 'free': the planner may turn the robot round; 'reversed'; None: as the team says

    def __post_init__(self):
        _directions([self.direction], 1)
        if self.unit not in ("laps", "distance"):
            raise ValueError(f"unit must be 'laps' or 'distance', not {self.unit!r}")

    def rates(self, name=None):
        """(preferred, lowest, highest) lap rate; None where nothing was given."""
        if self.unit == "laps":
            return self.preferred, self.minimum, self.maximum
        pref, low = (None if v is None else self.path.laps_per_time(v) for v in (self.preferred, self.minimum))
        if self.maximum is None:
            return pref, low, None
        top = self.path.laps_per_time(self.maximum, top=True)
        if pref > top * (1 + 1e-6) and self.preferred <= self.maximum:
            raise ValueError(
                f"{self.name or name or self.path.label}: its speed varies along the lap, and at its preferred speed of {self.preferred:.4g} on average "
                f"it would drive {pref * self.path.fastest:.4g} at the fastest point, more than its maximum of {self.maximum:.4g}; "
                f"with this maximum it can prefer at most {top * self.path.length:.4g}"
            )
        if self.preferred <= self.maximum:                    # equal up to rounding
            pref = min(pref, top)
        return pref, low if low is None or self.minimum > self.preferred else min(low, pref), top


@dataclass
class Contact:
    """Robots i and j can talk while (phase_i, phase_j) lies in one of the convex `patches` (up to whole laps).
    `outer` hulls contain the true region and are used only for lower bounds.  A patch with one corner is a point contact.
    A contact with an outer hull and no patch (loops barely in range, or perhaps just out of it) is never planned with.
    `full`: the patches without a safety margin, if `patches` were found with one."""
    i: int
    j: int
    patches: list
    outer: list = None
    coverage: float = 1.0
    certified: bool = True
    full: list = None

    def __post_init__(self):
        self.patches = self._convex(self.patches)
        self.full = None if self.full is None else self._convex(self.full)
        self.outer = [np.atleast_2d(np.asarray(p, float)) for p in (self.outer if self.outer is not None else self.full or self.patches)]

    def _convex(self, patches):
        patches = [np.atleast_2d(np.asarray(p, float)) for p in patches]
        if any(V.ndim != 2 or V.shape[1] != 2 or not np.isfinite(V).all() for V in patches):
            raise ValueError(f"contact {self.i}-{self.j}: a patch is a list of [phase of the first robot, phase of the second]")
        for k, V in enumerate(patches):
            if len(V) > 2:                                         # counter-clockwise, and really convex
                H = hull(V)
                if len(H) < 3 or area(H) > area(V) * (1 + 1e-6) + 1e-15:
                    raise ValueError(f"contact {self.i}-{self.j}: every patch must be a convex polygon with its corners in order")
                patches[k] = H
        return patches

    def turned(self, first, second):
        """The same contact if its first and (or) second robot drives its loop the other way: phase s becomes -s."""
        if not (first or second):
            return self
        sign = np.array([-1.0 if first else 1.0, -1.0 if second else 1.0])

        def turn(patches):
            out = [V * sign for V in patches]
            return [V - np.floor(V.mean(0)) for V in out]
        return replace(self, patches=turn(self.patches), outer=turn(self.outer), full=None if self.full is None else turn(self.full))

    @property
    def largest_error(self):
        """How far both robots may be off schedule, in laps, if a meeting is still to be possible at a fixed instant."""
        return max((largest_error(V) for V in self.patches), default=0.0)

    @property
    def point(self):
        """True for a single phase pair."""
        return len(self.patches) == 1 and len(self.outer) == 1 and len(self.outer[0]) == 1


def _late(v):
    if isinstance(v, bool) or not isinstance(v, Real) or not 0 <= v < 0.5:          # false for nan as well
        raise ValueError(f"late is a share of a lap, at least 0 and below 0.5, not {v!r}")
    return float(v)


class Team:
    """n robots with preferred, lowest and highest lap rates and their contacts.

    free[i]: the planner may choose the direction of robot i.  turn[i]: 1 if it drives its path as given, -1 if the other way; all
    phases count along the drive."""

    def __init__(self, preferred, contacts, minimum=None, maximum=None, names=None, robots=None, radius=None, time_unit="time units",
                 patch_margin=0.0, range_margin=0.0, late=0.0, directions=None):
        """patch_margin: patches given directly are planned with at 1 - patch_margin times their size, shrunk towards their centres.
        range_margin is only noted here: from_robots has applied it.
        late: every robot may be off schedule by up to so many laps, and all planned meetings still take place; the patches are trimmed
        accordingly.  directions: 'given' (default), 'free' or 'reversed', for everybody or as a list with one word per robot."""
        self.pref = np.atleast_1d(np.array(preferred, float))
        self.n = n = len(self.pref)
        if n < 2:
            raise ValueError("a team needs at least two robots")
        full = lambda v, default: np.array(np.broadcast_to(default if v is None else v, n), float)
        self.wmin, self.wmax = full(minimum, 0.5 * self.pref), full(maximum, self.pref.max())
        self.contacts = [c if isinstance(c, Contact) else Contact(c[0], c[1], [np.array([[c[2], c[3]]])]) for c in contacts]
        self.contacts = [c for c in self.contacts if c.patches or c.outer]          # no patch and no hull: these two never meet
        for word, v in (("patch_margin", patch_margin), ("range_margin", range_margin)):
            if not 0 <= v < 1:
                raise ValueError(f"{word} must be at least 0 and below 1, not {v}")
        self.patch_margin, self.range_margin = float(patch_margin), float(range_margin)
        if patch_margin:
            self.contacts = [replace(c, patches=[scaled(V, 1 - patch_margin) for V in c.patches], full=c.patches) for c in self.contacts]
        words = _directions(directions, n)
        self.free, self.turn = np.array([w == "free" for w in words]), np.array([-1 if w == "reversed" else 1 for w in words])
        if (self.turn < 0).any():
            self.contacts = [c.turned(self.turn[c.i] < 0, self.turn[c.j] < 0) for c in self.contacts]
            robots = robots and [replace(r, path=r.path.backwards()) if s < 0 else r for r, s in zip(robots, self.turn)]
        self.names = list(names) if names else [f"robot {i}" for i in range(n)]
        if len(self.names) != n:
            raise ValueError(f"{len(self.names)} names for {n} robots")
        self.robots, self.radius, self.time_unit = robots, radius, time_unit
        self.cache = {}                                                            # results that every plan for this team needs
        self._source = None                                                        # the team that this one is turned from
        for word, v in (("preferred", self.pref), ("lowest", self.wmin), ("highest", self.wmax)):
            if not np.isfinite(v).all():
                raise ValueError(f"{self.names[int(np.argmin(np.isfinite(v)))]}: the {word} speed is not a finite number")
        if not (self.wmin > 0).all():
            raise ValueError("lowest speeds must be positive: robots never stop (as in the IROS paper)")
        for i in np.flatnonzero((self.pref > self.wmax * (1 + 1e-12)) | (self.wmin > self.pref * (1 + 1e-12))):
            raise ValueError(
                f"{self.names[i]}: need minimum <= preferred <= maximum, got {self.wmin[i]:.4g}, {self.pref[i]:.4g}, {self.wmax[i]:.4g}"
            )
        seen = set()
        for c in self.contacts:
            key = (min(c.i, c.j), max(c.i, c.j))
            if c.i == c.j or not (0 <= c.i < n and 0 <= c.j < n) or key in seen:
                raise ValueError(f"contact {c.i}-{c.j}: need two different known robots, each pair once")
            seen.add(key)
        self._join()
        if len(self._reach(0)) < n:
            lost = sorted(set(range(n)) - self._reach(0))
            raise ValueError(
                f"the team is not connected: no chain of contacts joins {self.names[0]} and {self.names[lost[0]]}"
                + (f" at {100 * (1 - range_margin):.4g}% of the radio range (range_margin={range_margin:g})" if range_margin else "")
            )
        self.late = 0.0
        if late:
            self._allow_errors(_late(late))

    def _join(self):
        """Lists of the contacts that a plan can use and of every robot's neighbours."""
        self.live = [e for e, c in enumerate(self.contacts) if c.patches]
        self.nb = [[] for _ in range(self.n)]                                      # (neighbour, contact index)
        for e in self.live:
            c = self.contacts[e]
            self.nb[c.i].append((c.j, e))
            self.nb[c.j].append((c.i, e))

    def _allow_errors(self, late):
        """Trim all patches so that planned meetings survive errors of up to `late` laps of every robot."""
        most = self.largest_late()
        what = (
            "point contacts have no size and stand no error"
            if self.points
            else f"on this map at most late={np.floor(9999 * most) / 1e4:.4g} is possible, with longer errors some meetings cannot be guaranteed at any fixed instant"
        )
        too_much = ValueError(f"late={late:g} laps is too much: {what}")
        if late >= most:
            raise too_much
        done = {}                                                                  # equal loops have equal patches

        def trim(V):
            key = V.tobytes()
            if key not in done:
                done[key] = trimmed(V, late)
            return done[key]
        cut = lambda c: [Q for Q in map(trim, c.patches) if Q is not None]
        self.contacts = [replace(c, patches=cut(c), full=c.patches if c.full is None else c.full) for c in self.contacts]
        self.late = late
        self.cache, self._source = {}, None
        self._join()
        if len(self._reach(0)) < self.n:                                           # a hair below `most` nothing of the patches is left
            raise too_much

    # ---- constructors ----------------------------------------------------------------------------------------------
    @classmethod
    def from_robots(cls, robots, radius, time_unit="time units", coarse=160, fine=192, range_margin=0.02, late=0.0,
                    directions=None):
        """Team from paths in the plane and a radio range; all rendezvous regions are extracted here.
        Plans use only 1 - range_margin of the range, so that they survive a slightly shorter one; 0 switches this off.  With late > 0
        they also survive that every robot is up to `late` laps ahead or behind its timetable, both at once.  Bounds and ideal
        max-consensus always refer to the full range and to robots on time.
        directions: 'given', 'free' (the planner chooses) or 'reversed', for everybody or one word per robot; the `direction` of a robot
        goes before."""
        if not 0 <= range_margin < 1:
            raise ValueError(f"range_margin must be at least 0 and below 1, not {range_margin}")
        robots = list(robots)
        rate = [r.rates(f"robot {k}") for k, r in enumerate(robots)]
        pref = np.array([v[0] for v in rate], float)
        lo = np.array([0.5 * p if v[1] is None else v[1] for p, v in zip(pref, rate)])
        hi = np.array([pref.max() if v[2] is None else v[2] for v in rate])
        ctr = np.array([r.path.centre for r in robots])
        rad = np.array([r.path.radius for r in robots])
        contacts, cache = [], {}
        for i in range(len(robots)):
            near = np.linalg.norm(ctr[i + 1:] - ctr[i], axis=1) <= rad[i] + rad[i + 1:] + radius
            for j in i + 1 + np.flatnonzero(near):
                a, b = robots[i].path, robots[j].path
                key = None
                if a.spec and b.spec and {"x", "y"} <= set(a.spec) & set(b.spec):          # same shapes, same relative position
                    key = json.dumps([{k: v for k, v in p.spec.items() if k not in "xy"} for p in (a, b)], sort_keys=True, default=str) \
                        + "%.10g %.10g" % (b.spec["x"] - a.spec["x"], b.spec["y"] - a.spec["y"])
                if key is None or key not in cache:
                    R = (
                        extract(a, b, radius, coarse, fine),
                        extract(a, b, radius * (1 - range_margin), coarse, fine) if range_margin else None,
                    )
                    if key:
                        cache[key] = R
                else:
                    R = cache[key]
                full, safe = R
                if full is None:
                    continue
                use = safe if range_margin and safe else full
                patches = use.patches if safe or not range_margin else []
                contacts.append(
                    Contact(i, int(j), patches, full.outer, use.coverage, full.certified, full.patches if range_margin else None)
                )
        names = [r.name or f"robot {k}" for k, r in enumerate(robots)]
        words = [r.direction or w for r, w in zip(robots, _directions(directions, len(robots)))]
        return cls(pref, contacts, lo, hi, names, robots, radius, time_unit, range_margin=range_margin, late=late, directions=words)

    @classmethod
    def chain(cls, preferred, minimum=None, maximum=None, offsets=0.5, **kw):
        """Robots in a row with point contacts.  offsets[i]: phase of robot i's right contact, its left contact being phase 0."""
        n = len(preferred)
        x = np.array(np.broadcast_to(offsets, n), float)
        return cls(preferred, [(i, i + 1, x[i] % 1.0, 0.0) for i in range(n - 1)], minimum, maximum, **kw)

    @classmethod
    def from_dict(cls, d):
        """Team from the JSON layout documented in docs/PLANNER.md."""
        _known(d, "team file")
        R = d["robots"]
        for k, r in enumerate(R):
            _known(r, "robot", f" {k}")
        for c in d.get("contacts", ()):
            _known(c, "contact", f" {c.get('robots', '')}")
        unit = d.get("time_unit", "time units")
        get = lambda k: [r.get(k) for r in R]
        everybody = d.get("directions", "given")
        if "contacts" not in d:
            return cls.from_robots(
                [
                    Robot(
                        _paths.from_spec(r["path"]),
                        r["preferred"],
                        r.get("minimum"),
                        r.get("maximum"),
                        r.get("name"),
                        r.get("speed_unit", d.get("speed_unit", "laps")),
                        r.get("direction"),
                    )
                    for r in R
                ],
                d["radius"],
                unit,
                range_margin=d.get("range_margin", 0.02),
                late=d.get("late", 0.0),
                directions=everybody,
            )
        pref = np.array(get("preferred"), float)
        lo = np.array([0.5 * p if v is None else v for p, v in zip(pref, get("minimum"))])
        hi = np.array([pref.max() if v is None else v for v in get("maximum")])
        names = [r.get("name") or f"robot {k}" for k, r in enumerate(R)]
        con = []
        for c in d["contacts"]:
            i, j = (names.index(r) if r in names else r for r in c["robots"])      # by name or by number
            if not (isinstance(i, int) and isinstance(j, int)):
                raise ValueError(f"contact {c['robots']}: unknown robot")
            con.append(Contact(i, j, [np.array([c["at"]], float)] if "at" in c else c["patches"], c.get("outer")))
        return cls(pref, con, lo, hi, names, time_unit=unit, patch_margin=d.get("patch_margin", 0.0), late=d.get("late", 0.0),
                   directions=[w or v for w, v in zip(get("direction"), _directions(everybody, len(R)))])

    @classmethod
    def load(cls, file):
        with open(file) as f:
            return cls.from_dict(json.load(f))

    @property
    def ends(self):
        """(contacts, 2) array: robots of every contact."""
        if "ends" not in self.cache:
            self.cache["ends"] = np.array([[c.i, c.j] for c in self.contacts], np.int32).reshape(-1, 2)
        return self.cache["ends"]

    @property
    def per(self):
        """The time unit in the singular, for "laps per ...": time units -> time unit, hours -> hour; s and ks stay."""
        u = self.time_unit
        return u[:-1] if len(u) > 3 and u.endswith("s") and not u.endswith("ss") else u

    def lap_rates(self, most=12):
        """Lines of text with the lap rates that follow from speeds given in distance per time; none if all were given in laps."""
        if not self.robots or all(r.unit == "laps" for r in self.robots):
            return []
        lines = [f"{self.names[i]}: {self.pref[i]:.4g} ({self.wmin[i]:.4g} to {self.wmax[i]:.4g})" for i in range(min(self.n, most))]
        return [f"preferred (lowest to highest), laps per {self.per}"] + lines + ([f"and {self.n - most} more"] if self.n > most else [])

    # ---- structure -------------------------------------------------------------------------------------------------
    def _reach(self, a, without=None):
        seen, todo = {a}, [a]
        while todo:
            for v, _ in self.nb[todo.pop()]:
                if v not in seen and v != without:
                    seen.add(v)
                    todo.append(v)
        return seen

    @property
    def is_tree(self):
        return len(self.live) == self.n - 1

    @property
    def points(self):
        """True if all contacts are single phase pairs."""
        return all(c.point for c in self.contacts)

    def chain_order(self):
        """Robots from one end to the other if the contact graph is a chain, else None."""
        if not self.is_tree or max(len(x) for x in self.nb) > 2:
            return None
        k, prev = min(i for i in range(self.n) if len(self.nb[i]) == 1), -1
        out = [k]
        while len(out) < self.n:
            k, prev = next(v for v, _ in self.nb[k] if v != prev), k
            out.append(k)
        return out

    def leaves(self):
        return [i for i in range(self.n) if len(self.nb[i]) == 1]

    def subteam(self, edges):
        """The same robots with only the listed contacts (used for relay trees)."""
        t = self._copy()
        t.live, use = list(edges), set(edges)
        t.nb = [[(v, e) for v, e in x if e in use] for x in self.nb]
        return t

    @property
    def margin(self):
        """Share of the radio range (or of the size of the given patches) that plans leave unused; 0 if all contacts are points."""
        return 0.0 if self.points else self.range_margin or self.patch_margin

    def largest_late(self):
        """The largest error of all robots, in laps, at which the contacts that can still be planned with join the whole team (below it,
        `late` works).  With late > 0 already planned with: how much more there is."""
        if "largest late" not in self.cache:
            known, size = {}, np.zeros(len(self.contacts))
            for e in self.live:
                key = b"".join(np.round(V - V.mean(0), 9).tobytes() for V in self.contacts[e].patches)
                if key not in known:
                    known[key] = self.contacts[e].largest_error
                size[e] = known[key]
            group, most = list(range(self.n)), np.inf                              # widest contacts first until everybody is joined

            def find(r):
                while group[r] != r:
                    group[r] = r = group[group[r]]
                return r
            for e in sorted(self.live, key=lambda e: -size[e]):
                a, b = find(self.contacts[e].i), find(self.contacts[e].j)
                if a != b:
                    group[a], most = b, size[e]
            self.cache["largest late"] = float(most)
        return self.cache["largest late"]

    def at_full_range(self):
        """The same team without any safety margin: all of the radio range, robots exactly on time."""
        if not self.margin and not self.late:
            return self
        if "full range" not in self.cache:
            t = self._copy()
            t.contacts = [replace(c, patches=c.patches if c.full is None else c.full, full=None) for c in self.contacts]
            t.range_margin = t.patch_margin = t.late = 0.0
            t._join()
            self.cache["full range"] = t
        return self.cache["full range"]

    def turned(self, back):
        """The same team with the robots marked in `back` driving their loops the other way.  Results found for it are kept."""
        back = np.asarray(back, bool)
        if not back.any():
            return self
        if self._source is not None:                               # always made from the same team, so that each is made only once
            return self._source.turned(back != (self.turn != self._source.turn))
        known = self.cache.setdefault("turned", {})
        if back.tobytes() not in known:
            t = self._copy()
            t._source = self
            t.contacts = [c.turned(back[c.i], back[c.j]) for c in self.contacts]
            t.robots = self.robots and [replace(r, path=r.path.backwards()) if b else r for r, b in zip(self.robots, back)]
            t.turn = np.where(back, -self.turn, self.turn)
            known[back.tobytes()] = t
        return known[back.tobytes()]

    def with_turn(self, turn):
        """The same team with everybody driving in the directions `turn` (1: as its path was given, -1: the other way)."""
        return self.turned(np.asarray(turn) != self.turn)

    def in_units_of(self, unit, name=None):
        """The same team with time measured in `unit`s of the present time unit: a speed v becomes v * unit."""
        t = self._copy()
        t.pref, t.wmin, t.wmax = self.pref * unit, self.wmin * unit, self.wmax * unit
        t.time_unit = name or self.time_unit
        return t

    def _copy(self):
        t = Team.__new__(Team)
        t.__dict__.update(self.__dict__, cache={}, _source=None)
        return t

    @property
    def margins(self):
        """What the plans for this team survive, in words."""
        word = "radio range" if self.robots else "contact regions"
        size = f"{100 * self.margin:.4g}% less {word}" if self.robots else f"{word} {100 * self.margin:.4g}% smaller"
        return " and ".join(
            ([size] if self.margin else []) + ([f"every robot up to {100 * self.late:.4g}% of a lap off schedule"] if self.late else [])
        )

    def __repr__(self):
        kind = "chain" if self.chain_order() else "tree" if self.is_tree else "general graph"
        return f"Team({self.n} robots, {len(self.live)} contacts, {kind}, {'points' if self.points else 'regions'})"
