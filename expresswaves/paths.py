"""Closed paths in the plane (or space).  Phase is counted in laps, so a path is a function on [0, 1).

Region extraction replaces a path by straight chords between sample phases and needs to know how far the
true path can be from its chords.  Every path answers that through `chord_error(h)`:
  polyline            0 (exact, because its corners are always sample phases)
  circle, lissajous   bound from the second derivative (exact mathematics)
  callable            from `max_speed` if you give one (rigorous), otherwise estimated from dense samples
                      with a safety factor of 2 (`certified` is then False).
"""
import inspect
import numpy as np

TAU = 2 * np.pi


class Path:
    """A closed path.  f: array of phases (laps) -> array (..., dimension) of positions."""

    def __init__(self, f, knots=(), curvature=None, max_speed=None, spec=None, label="path"):
        self._f, self.curvature, self.spec, self.label = f, curvature, spec, label
        self.knots = np.unique(np.mod(np.asarray(knots, float), 1.0))
        first, last = self.at(np.array([0.0])), self.at(np.array([1.0 - 1e-9]))
        dense = self.at(np.linspace(0, 1, 4097)[:-1])
        if not np.isfinite(dense).all():
            raise ValueError(f"{label}: the path returns values that are not finite")
        step = np.linalg.norm(np.diff(dense, axis=0, append=dense[:1]), axis=1)
        self.length = float(step.sum())
        self.certified = curvature is not None or max_speed is not None
        self.fastest = fastest = float(step.max() * 4096)       # at its fastest point, measured on 4096 chords, in distance per lap
        if max_speed is not None and fastest > max_speed * (1 + 1e-6):
            raise ValueError(f"{label}: max_speed={max_speed} is wrong, the path moves at {fastest:.4g} per lap")
        self.max_speed = (
            float(max_speed) if max_speed is not None else fastest + curvature / 4096 if curvature is not None else 1.02 * fastest
        )
        if np.linalg.norm(first - last) > 1e-3 * max(self.length, 1e-12):
            raise ValueError(f"{label}: the path is not closed (phase 0 and phase 1 differ)")
        self.centre = 0.5 * (dense.min(0) + dense.max(0))
        self.radius = float(np.linalg.norm(dense - self.centre, axis=1).max() + step.max())

    def at(self, phase):
        """Positions at the given phases; whole laps are ignored."""
        s = np.asarray(phase, float)
        out = np.asarray(self._f(np.mod(s, 1.0)), float)
        if out.shape[:-1] != s.shape:
            raise ValueError(f"{self.label}: a path must map an array of phases (k,) to positions (k, dimension)")
        return out

    def backwards(self):
        """The same loop driven the other way: phase s of the new path is phase -s of this one."""
        if self.spec:
            d = dict(self.spec)
            if d["kind"] == "circle":
                d["direction"] = -d["direction"]
            elif d["kind"] == "lissajous":
                d.update(a=-d["a"], b=-d["b"], start=-d["start"])
            else:
                d["points"] = d["points"][:1] + d["points"][:0:-1]
            return from_spec(d)
        return Path(
            lambda s: self._f(np.mod(-s, 1.0)),
            knots=-self.knots,
            curvature=self.curvature,
            max_speed=self.max_speed if self.certified else None,
            label=self.label,
        )

    def chord_error(self, phases):
        """Largest distance between the path and its chords over consecutive `phases`."""
        s = np.asarray(phases, float)
        h = float(np.diff(s).max())
        if self.curvature is not None:
            return self.curvature * h * h / 8
        if self.certified:
            return self.max_speed * h / 2
        u = np.linspace(0, 1, 9)[1:-1]                          # measured at seven interior points per chord, doubled
        a, b = self.at(s[:-1]), self.at(s[1:])
        worst = 0.0
        for v in u:
            p = self.at(s[:-1] + v * np.diff(s))
            worst = max(worst, float(np.linalg.norm(p - (a + v * (b - a)), axis=1).max()))
        return 2 * worst

    def laps_per_time(self, speed, top=False):
        """Lap rate for a speed in distance per time: speed / length, so that `speed` is the mean over a lap.
        top=True: the highest constant lap rate at which the robot nowhere exceeds `speed`.  The two differ only on paths, such as
        Lissajous curves, on which equal steps of phase are not equal distances."""
        return speed / (self.fastest if top else self.length)


def circle(x, y, radius, direction=1, start=0.0):
    """Circle run counter-clockwise (direction=+1) or clockwise (-1), phase 0 at angle `start` laps."""
    c = np.array([x, y], float)

    def f(s):
        a = TAU * (start + direction * s)
        return c + radius * np.stack([np.cos(a), np.sin(a)], -1)

    out = Path(
        f,
        curvature=TAU**2 * radius,
        max_speed=TAU * radius,
        spec=dict(kind="circle", x=x, y=y, radius=radius, direction=direction, start=start),
        label="circle",
    )
    out.length = out.fastest = TAU * radius
    return out


def lissajous(x, y, width, height, a=1, b=1, phase=0.25, start=0.0):
    """x + width sin(2 pi (a s + phase)), y + height sin(2 pi b s); a and b whole numbers.
    `width` and `height` are half extents; phase = 0.25 laps with a = b = 1 is an ellipse."""
    if int(a) != a or int(b) != b:
        raise ValueError("lissajous: a and b must be whole numbers, otherwise the path does not close")

    def f(s):
        u = s + start
        return np.stack([x + width * np.sin(TAU * (a * u + phase)), y + height * np.sin(TAU * b * u)], -1)
    return Path(f, curvature=TAU ** 2 * float(np.hypot(width * a * a, height * b * b)),
                spec=dict(kind="lissajous", x=x, y=y, width=width, height=height, a=a, b=b, phase=phase, start=start), label="lissajous")


def polyline(points):
    """Closed polyline through the points (the last one is joined to the first), phase proportional to distance."""
    P = np.asarray(points, float)
    if len(P) > 1 and np.allclose(P[0], P[-1]):
        P = P[:-1]
    keep = np.linalg.norm(P - np.roll(P, 1, axis=0), axis=1) > 0
    P = P[keep]
    if len(P) < 2:
        raise ValueError("polyline: need at least two different points")
    Q = np.vstack([P, P[:1]])
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s = d / d[-1]

    def f(u):
        return np.stack([np.interp(u, s, Q[:, k]) for k in range(Q.shape[1])], -1)
    out = Path(f, knots=s[:-1], curvature=0.0, spec=dict(kind="polyline", points=P.tolist()), label="polyline")
    out.length = out.max_speed = out.fastest = float(d[-1])
    return out


def from_spec(d):
    """Path from a JSON dictionary: {"kind": "circle" | "lissajous" | "polyline", ...}."""
    d = dict(d)
    kind = d.pop("kind")
    makers = dict(circle=circle, lissajous=lissajous, polyline=polyline)
    if kind not in makers:
        raise ValueError(f"unknown path kind {kind!r}; use one of {sorted(makers)}")
    fields = inspect.signature(makers[kind]).parameters
    wrong = [k for k in d if k not in fields] + [k for k, v in fields.items() if v.default is v.empty and k not in d]
    if wrong:
        raise ValueError(f"path of kind {kind!r}: unknown or missing {', '.join(map(repr, wrong))}; its fields are {', '.join(fields)}")
    return makers[kind](**d)
