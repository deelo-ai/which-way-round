"""Frozen phases at one common speed (phases.py), the safety margin in radio range and the range a plan needs."""
import json
import os
import subprocess
import sys
import numpy as np
import pytest
from expresswaves import Contact, Robot, Team, _native, check, circle, floor, phases, plan, waves
from expresswaves.checker import range_needed, world_of
from expresswaves.regions import area, hull
from worlds import circle_chain

native = pytest.mark.skipif(not _native.available(), reason="no C++ compiler")


def grid(k, seed=0, **kw):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, k * k)
    return Team.from_robots([Robot(circle(2.02 * (i % k), 2.02 * (i // k), 1), v, min(0.4, v), 1.5) for i, v in enumerate(w)], 0.25, **kw)


def board(k):
    return np.array([0.5 * ((i % k + i // k) % 2) for i in range(k * k)])


def irregular(seed):
    """Random contact graph with cycles and regions so wide that several contact windows are often open at once, some pairs with two."""
    r = np.random.default_rng(seed)
    n = int(r.integers(4, 9))
    pairs = [(int(r.integers(0, i)), i) for i in range(1, n)]
    pairs += [p for p in {tuple(sorted(map(int, r.choice(n, 2, replace=False)))) for _ in range(n // 2)} if p not in pairs]
    patch = lambda: hull(r.random(2) + r.uniform(-1, 1, (6, 2)) * r.uniform(0.02, 0.24, 2))
    return Team(np.full(n, 0.5), [Contact(i, j, [patch() for _ in range(int(r.integers(1, 3)))]) for i, j in pairs], 0.05, 1.0)


# ---- how stale frozen phases are ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(12))
def test_staleness_of_frozen_phases_is_that_of_the_motion(seed):
    """measure() and the search in the core against the checker, also where contact windows overlap: news then passes through a
    whole group at once, while one of its members meets somebody else."""
    r = np.random.default_rng(seed)
    t = irregular(seed) if seed < 8 else grid(3, seed)
    seen = 0
    for _ in range(12):
        phi = phases.random_phases(t, r) if seed < 8 else board(3) + 0.05 * r.normal(size=t.n)
        a = phases.measure(t, phi, mean=True)
        if _native.available():
            for j in ("peak", "mean"):
                assert phases.laps(t, phi, j) == pytest.approx(a[j], rel=1e-5)
        if not np.isfinite(a["peak"]):
            continue
        C = waves.CommonSpeed(t, phi, phases.windows(t, phi), a["peak"], a["mean"])
        world = world_of(Team(t.pref, [Contact(c.i, c.j, c.patches) for c in t.contacts]))      # exactly the patches used here
        rep = check(C.timetable(1.0), world)
        assert rep.peak == pytest.approx(a["peak"], rel=1e-6)
        assert rep.mean <= a["mean"] * (1 + 1e-6)                  # inside a group the news gets fresher between two instants as well
        seen += 1
    assert seen


# ---- the search ---------------------------------------------------------------------------------------------------------
@native
@pytest.mark.parametrize("k,known", [(4, 2.8385), (7, 4.9616)])
def test_grid_phases_come_close_to_the_best_known(k, known):
    C = waves.common_speed(grid(k), climb=4.0)
    assert known - 1e-3 <= C.laps <= known * 1.02
    assert check(C.timetable(1.0)).peak <= C.laps * (1 + 1e-6)


@native
@pytest.mark.parametrize("k", [3, 6, 10])
@pytest.mark.parametrize("judge", ["peak", "mean"])
def test_never_staler_than_neighbours_half_a_lap_apart(k, judge):
    t = grid(k)
    C = waves.common_speed(t, judge=judge, climb=0.05)
    assert getattr(C, "laps" if judge == "peak" else "mean_laps") <= phases.measure(t, board(k), judge == "mean")[judge] * (1 + 1e-6)


@native
@pytest.mark.parametrize("judge", ["peak", "mean"])
def test_search_never_loses_its_starts(judge):
    for seed in range(8):
        t = irregular(100 + seed)
        r = np.random.default_rng(seed)
        starts = [(phases.laps(t, p, judge), p) for p in r.random((5, t.n))] + [(np.inf, np.zeros(t.n))]
        v, phi = phases.search(t, starts, judge, 0.2, seed, 2)
        known = min(s[0] for s in starts)
        assert v <= known
        if np.isfinite(v):
            assert phases.laps(t, phi, judge) == pytest.approx(v, rel=1e-6)


@native
def test_chain_phases_stay_as_good_as_they_were():
    """Equal circles in a row: S5a gives the limit, half the number of robots less the width of a contact and so on."""
    for n in (5, 11, 30, 100):
        C = waves.common_speed(circle_chain(n), climb=0.2)
        assert C.laps == pytest.approx(n / 2 - 0.03946, abs=2e-4)


def test_symmetries_of_a_grid():
    t = grid(4)
    turns = phases.symmetries(t)
    assert {s[0] for s in turns} == {2, 4}
    for s in turns:
        rep, off = phases.folded(s, 1)
        assert len(set(rep.tolist())) == 16 // s[0] and np.isfinite(off).all()


def test_without_compiler_the_phases_are_no_worse_than_the_start(monkeypatch):
    monkeypatch.setattr(_native, "_lib", None)
    monkeypatch.setattr(_native, "_why", "no compiler here")
    t = grid(3)
    C = waves.common_speed(t, climb=0.3)
    assert C.laps <= phases.measure(t, board(3))["peak"] + 1e-9


# ---- the safety margin ---------------------------------------------------------------------------------------------------
def test_margin_only_shrinks_what_plans_use():
    a, b = circle_chain(6, range_margin=0.02), circle_chain(6)
    assert a.margin == 0.02 and b.margin == 0 and b.at_full_range() is b and a.radius == b.radius
    for c, d in zip(a.contacts, b.contacts):
        assert sum(map(area, c.patches)) < sum(map(area, d.patches))
        assert all(np.allclose(p, q) for p, q in zip(c.full, d.patches)) and all(np.allclose(p, q) for p, q in zip(c.outer, d.outer))
    assert floor(a).peak == pytest.approx(floor(b).peak, rel=1e-12)
    assert Team.from_robots(b.robots, 0.25).margin == 0.02           # the default


@native
@pytest.mark.parametrize("kw", [dict(times_consensus=1.4), dict(times_floor=1.5, judge="mean"), dict(deviation=0.8)])
def test_plans_survive_two_per_cent_less_range(kw):
    a, b = circle_chain(9, range_margin=0.02), circle_chain(9)
    p, q = plan(a, effort=1.0, **kw), plan(b, effort=1.0, **kw)
    judge = kw.get("judge", "peak")
    limit = p.target.get("staleness", getattr(p, judge)) * (1 + 1e-6)
    assert p.report.ok and (p.waves or judge == "mean")
    for share in (1.0, 0.98):
        for o in filter(None, (p, p.slowed, p.waves)):
            rep = check(o.timetable, world_of(a, share))
            assert rep.ok and getattr(rep, judge) <= limit
    assert p.floor.peak == pytest.approx(q.floor.peak)               # floors and reference: always the full range
    assert getattr(p.consensus, judge) == pytest.approx(getattr(q.consensus, judge), rel=1e-4)
    if "times_consensus" in kw:
        assert p.target["staleness"] == pytest.approx(q.target["staleness"], rel=1e-4)
    assert "plans use 98% of the radio range" in str(p) and "safety margin" not in str(q)


@native
def test_range_needed_is_what_the_replay_says():
    for margin in (0.0, 0.02, 0.05):
        t = circle_chain(8, range_margin=margin)
        p = plan(t, times_consensus=1.5, effort=0.7)
        assert p.range_needed <= 1 - margin + 1e-9 and f"{100 * p.range_needed:.1f}% of it still keeps the target" in str(p)
        fine = lambda share: (lambda r: r.ok and r.peak <= p.target["staleness"] * (1 + 1e-6))(check(p.timetable, world_of(t, share)))
        assert fine(p.range_needed) and not fine(p.range_needed - 2e-3)
    assert range_needed(p.timetable, 0.5 * p.peak) is None           # misses this target with any range


def test_margin_for_given_patches(tmp_path):
    box = np.array([[-0.1, 0.4], [0.1, 0.4], [0.1, 0.6], [-0.1, 0.6]])
    con = [Contact(0, 1, [box]), Contact(1, 2, [box + [0.5, 0]])]
    t = Team([0.5, 0.8, 1.0], con, 0.2, 1.0, patch_margin=0.1)
    assert np.ptp(t.contacts[0].patches[0]) == pytest.approx(0.68) and np.ptp(t.contacts[0].full[0]) == pytest.approx(0.7)
    assert floor(t).peak == pytest.approx(floor(Team([0.5, 0.8, 1.0], con, 0.2, 1.0)).peak)
    p = plan(t, times_floor=2.0, effort=0.3)
    assert p.report.ok and p.range_needed <= 0.9 + 1e-9 and "90% of the size of the given regions" in str(p)
    d = dict(patch_margin=0.1, robots=[dict(preferred=v, minimum=0.2, maximum=1.0) for v in (0.5, 0.8, 1.0)],
             contacts=[dict(robots=[c.i, c.j], patches=[V.tolist() for V in c.patches]) for c in con])
    (tmp_path / "team.json").write_text(json.dumps(d))
    u = Team.load(tmp_path / "team.json")
    assert u.margin == 0.1 and all(np.allclose(a.patches[0], b.patches[0]) for a, b in zip(t.contacts, u.contacts))
    assert Team.chain([0.5, 0.8, 1.0], patch_margin=0.1).margin == 0                 # a point has no size
    with pytest.raises(ValueError, match="patch_margin"):
        Team([0.5, 0.8, 1.0], con, 0.2, 1.0, patch_margin=1.0)


def test_margin_that_cuts_the_team_is_named():
    robots = [Robot(circle(2.24 * i, 0, 1), 0.5, 0.1, 1.0) for i in range(3)]
    Team.from_robots(robots, 0.25, range_margin=0)                   # .24 between the circles
    with pytest.raises(ValueError, match="range_margin"):
        Team.from_robots(robots, 0.25, range_margin=0.05)
    for wrong in (-0.1, 1.0):
        with pytest.raises(ValueError, match="range_margin"):
            Team.from_robots(robots, 0.25, range_margin=wrong)


def test_margin_in_a_team_file(tmp_path):
    d = dict(radius=0.25, robots=[dict(path=dict(kind="circle", x=2.02 * i, y=0, radius=1), preferred=0.5) for i in range(3)])
    for given, used in ((None, 0.02), (0, 0), (0.05, 0.05)):
        (tmp_path / "team.json").write_text(json.dumps(d if given is None else dict(d, range_margin=given)))
        assert Team.load(tmp_path / "team.json").margin == used


@native
def test_budgets_in_processor_time():
    """The clock for measurements on a busy machine: a plan then takes at least its budget of processor time."""
    code = ("import time; from expresswaves import Team, plan; from worlds import circle_chain; t = circle_chain(9); plan(t, times_consensus=1.3, effort=0.1);"
            "c = time.process_time(); p = plan(t, times_consensus=1.3, effort=1.5); c = time.process_time() - c; print(p.report.ok, c)")
    env = dict(os.environ, EXPRESSWAVES_CLOCK="processor", EXPRESSWAVES_THREADS="1", PYTHONPATH=os.pathsep.join(sys.path))
    ok, used = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True).stdout.split()
    assert ok == "True" and 1.4 < float(used) < 8
