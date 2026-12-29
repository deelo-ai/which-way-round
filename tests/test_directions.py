"""Robots that may drive their loop either way."""
import csv
import itertools
import json
import numpy as np
import pytest
from expresswaves import Contact, Robot, Team, Timetable, check, circle, floor, freshest, lissajous, plan, polyline
from expresswaves import _native, directions
from expresswaves.paths import Path
from expresswaves.regions import _inside, area
from worlds import random_team

native = pytest.mark.skipif(not _native.available(), reason="no C++ core")
LOOPS = [circle(1, 2, 0.7, start=0.2), lissajous(0, 1, 1, 0.6, 1, 2, start=0.1), polyline([[0, 0], [2, 0], [2, 1], [0.5, 1.5]]),
         Path(lambda s: np.stack([np.cos(2 * np.pi * s), 0.5 * np.sin(2 * np.pi * s)], -1), max_speed=6.3)]


def circles(centres, **kw):
    speeds = np.random.default_rng(3).uniform(0.4, 1.0, len(centres))
    return Team.from_robots([Robot(circle(x, y, 1), w, 0.2, 1.0) for (x, y), w in zip(centres, speeds)], 0.25, range_margin=0, **kw)


def square(k, **kw):
    return circles([(2.02 * (i % k), 2.02 * (i // k)) for i in range(k * k)], **kw)


# ---- turning a robot round -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("loop", LOOPS, ids=lambda p: p.label)
def test_backwards(loop):
    s = np.linspace(0, 1, 101)
    back = loop.backwards()
    assert np.allclose(back.at(s), loop.at(-s), atol=1e-12) and np.allclose(back.backwards().at(s), loop.at(s), atol=1e-12)
    assert back.length == pytest.approx(loop.length) and (back.spec is None) == (loop.spec is None)


def test_turned_contacts_are_those_of_the_reversed_paths():
    a, b = lissajous(0, 0, 1, 0.8, 1, 1, 0.2), circle(1.7, 0.3, 0.8)
    team = Team.from_robots([Robot(a, 1.0), Robot(b, 0.8)], 0.3)
    P = np.random.default_rng(0).uniform(size=(40000, 2))
    covered = lambda t: np.any([_inside(V, P + shift) for V in t.contacts[0].patches for shift in itertools.product((-1, 0, 1), repeat=2)], axis=0)
    for back in itertools.product((False, True), repeat=2):
        new = Team.from_robots([Robot(p.backwards() if q else p, w) for p, q, w in zip((a, b), back, (1.0, 0.8))], 0.3)
        turned = team.turned(back)
        both, one = covered(turned) & covered(new), covered(turned) | covered(new)
        assert one.sum() > 500 and both.sum() > 0.9 * one.sum()   # the cover of a curved region by patches is not unique
        assert (turned.turn == np.where(back, -1, 1)).all()
        for V in turned.contacts[0].patches:                       # inside the true region, seen from the reversed paths
            pa, pb = (r.path.at(V[:, k] * 0.999 + 0.001 * V[:, k].mean()) for k, r in enumerate(turned.robots))
            assert (np.linalg.norm(pa - pb, axis=1) <= 0.3 * 0.98 + 1e-9).all()


def test_words():
    centres = [(2.02 * i, 0) for i in range(3)]
    team = Team.from_robots([Robot(circle(x, y, 1), 1.0, direction=d) for (x, y), d in zip(centres, ("reversed", None, "given"))], 0.25, directions="free")
    assert team.free.tolist() == [False, True, False] and team.turn.tolist() == [-1, 1, 1]
    assert team.robots[0].path.spec["direction"] == -1
    with pytest.raises(ValueError, match="direction is one of"):
        Robot(circle(0, 0, 1), 1.0, direction="left")
    with pytest.raises(ValueError, match="direction is one of"):
        Robot(circle(0, 0, 1), 1.0, direction=["free"])
    with pytest.raises(ValueError, match="2 directions for 3 robots"):
        circles(centres, directions=["free", "given"])
    for wrong in (True, 1, {"free"}):
        with pytest.raises(ValueError, match="a list with one such word per robot"):
            circles(centres, directions=wrong)


def test_team_file(tmp_path):
    d = dict(radius=0.25, directions="free", late=0.01, robots=[
        dict(path=dict(kind="circle", x=2.02 * i, y=0, radius=1), preferred=1.0, **(dict(direction="given") if i == 1 else {})) for i in range(3)])
    (tmp_path / "team.json").write_text(json.dumps(d))
    team = Team.load(tmp_path / "team.json")
    assert team.free.tolist() == [True, False, True] and team.late == 0.01
    abstract = Team.from_dict(dict(directions="reversed", contacts=[dict(robots=[0, 1], at=[0.2, 0.7])], robots=[dict(preferred=1.0), dict(preferred=0.5)]))
    assert np.allclose(np.mod(abstract.contacts[0].patches[0], 1), [[0.8, 0.3]])


# ---- one common speed ------------------------------------------------------------------------------------------------
@native
@pytest.mark.parametrize("k, laps", [(2, 0.846), (4, 1.846), (7, 3.346)])
def test_square_grid(k, laps):
    """The chessboard: k/2 laps less the time in contact."""
    best = freshest(square(k, directions="free"), effort=1)
    assert best.peak_laps == pytest.approx(laps, abs=1e-3) and best.as_given > best.peak_laps + 0.3
    side = np.array([(-1) ** (i % k + i // k) for i in range(k * k)])
    assert abs((best.direction * side).sum()) == k * k
    assert check(best.timetable).peak == pytest.approx(best.peak, abs=0.011)
    # direction and start describe the drive on the paths as given
    for i in (0, 1, k * k - 1):
        given = circle(2.02 * (i % k), 2.02 * (i // k), 1)
        t = np.array([0.0, 0.3])
        assert np.allclose(given.at(best.start[i] + best.direction[i] * best.speed * t), best.team.robots[i].path.at(best.timetable.phase(i, t)), atol=1e-6)


def test_row_turns_its_two_ends():
    row = [(2.02 * i, 0) for i in range(6)]
    best, given = freshest(circles(row, directions="free"), effort=0.5), freshest(circles(row), effort=0.5)
    assert best.direction.tolist() == [-1, 1, 1, 1, 1, -1]
    assert given.peak_laps - best.peak_laps == pytest.approx(0.115, abs=2e-3) and best.as_given == pytest.approx(given.peak_laps, abs=2e-3)


@native
def test_other_maps_are_not_chessboards():
    """Three circles that touch each other cannot all turn against each other; a honeycomb could, and is fresher without."""
    triangle = circles([(0, 0), (2.02, 0), (1.01, 1.7494)], directions="free")
    best = freshest(triangle, effort=1)
    fixed = [freshest(circles([(0, 0), (2.02, 0), (1.01, 1.7494)], directions=["reversed" if b else "given" for b in back]), effort=0.3).peak_laps
             for back in itertools.product((False, True), repeat=3)]
    assert best.peak_laps <= min(fixed) + 0.01


def test_only_free_robots_turn():
    team = square(3, directions=["free" if i % 2 else "given" for i in range(9)])
    best = freshest(team, effort=0.3)
    assert (best.direction[::2] == 1).all()
    assert (directions.opposite(team)[::2] == False).all()                                      # noqa: E712


def test_freshest_refuses_impossible_speeds():
    with pytest.raises(ValueError, match="one common speed"):
        freshest(square(2), speed=5.0, effort=0.1)
    slow = Team.from_robots([Robot(circle(0, 0, 1), 0.2, 0.1, 0.3), Robot(circle(2.02, 0, 1), 1.0, 0.5, 1.0)], 0.25)
    with pytest.raises(ValueError, match="one common speed"):
        freshest(slow, effort=0.1)


# ---- bounds and plans ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(6))
def test_floor_holds_for_every_choice(seed):
    r = np.random.default_rng(seed)
    team = random_team(r, 5, width=0.5 if seed % 2 else 0.0, edges=[(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)] if seed > 3 else None)
    free = Team(team.pref, team.contacts, team.wmin, team.wmax, directions="free")
    low = [floor(team.turned(b)) for b in itertools.product((False, True), repeat=5)]
    assert floor(free).peak <= min(x.peak for x in low) + 1e-9 and floor(free).mean <= min(x.mean for x in low) + 1e-9
    assert floor(free).peak > 0


@native
def test_plan_chooses_directions_for_both_sides():
    """Rival, reference and waves all use the turned end robots."""
    row = [(2.02 * i, 0) for i in range(8)]
    free, given = (plan(circles(row, directions=d), times_consensus=1.3, effort=1) for d in ("free", "given"))
    assert free.slowed.timetable.team.turn.tolist() == [-1] + [1] * 6 + [-1] and (free.team.turn == free.timetable.team.turn).all()
    assert free.consensus.peak < given.consensus.peak - 0.1 and free.slowed.peak <= free.target["staleness"] * (1 + 1e-9)
    assert free.report.ok and free.report.peak <= free.target["staleness"] * (1 + 1e-6)
    text = free.summary()
    assert "of 8 robots drive the other way" in text and "best directions found" in text and "1.3 times that of ideal max-consensus" in text
    assert "directions" not in given.summary()


def test_point_contacts_choose_the_shorter_way():
    """News passes an inner robot in one direction in .3 laps and in the other in .7; turning every second one balances the two."""
    team = Team.chain([1.0] * 6, offsets=0.3, directions="free")
    best = freshest(team, effort=0.2)
    assert best.peak_laps < best.as_given - 0.5
    p = plan(team, times_consensus=1.2, effort=0.3)
    assert p.report.ok and p.floor.peak <= p.peak
    assert p.lower_bound is None                                     # S3 would hold for one choice of directions only
    assert plan(Team.chain([1.0, 0.5, 0.8, 0.6], directions="free"), times_consensus=1.2, effort=0.2).lower_bound is not None


def test_contacts_given_directly():
    V = np.array([[0.4, 0.9], [0.6, 0.9], [0.5, 1.1]])
    team = Team([1.0, 0.5], [Contact(0, 1, [V])], directions=["reversed", "given"])
    W = team.contacts[0].patches[0]
    assert area(W) == pytest.approx(area(V)) and np.allclose(np.sort(np.mod(W[:, 0], 1)), [0.4, 0.5, 0.6])


@native
def test_the_search_turns_robots_round():
    """The local search may turn free robots, alone or in groups; its plans belong to the team in the new directions and mean what they say."""
    from expresswaves.polish import polish
    from expresswaves.search import anneal
    V = np.array([[-0.05, 0.42], [0.06, 0.47], [0.05, 0.58], [-0.06, 0.53]])
    pref = [0.9, 0.5, 0.8, 0.4, 0.7, 1.0]
    team = Team(pref, [Contact(i, i + 1, [V]) for i in range(5)], minimum=[0.2] * 6, maximum=[1.0] * 6, directions=["free"] * 5 + ["given"])
    common = freshest(team, effort=0.1)
    start = common.team.turned(np.zeros(6, bool))
    from expresswaves.waves import common_speed
    C = common_speed(start, [start])
    turned = 0
    for seed in range(12):
        m = anneal(C.meetings(0.8).repeat(3), 1.1 * C.laps / 0.8, iters=20000, seed=seed, heat=0.3)
        assert m.team.turn[5] == start.turn[5]
        turned += (m.team.turn != start.turn).any()
        for k, e in enumerate(m.e):                                # every meeting lies in the contact of the turned team
            assert min(np.abs(m.team.contacts[e].patches[0] - [m.x[k], m.y[k]]).max(1).min(), np.abs(m.team.contacts[e].patches[0].mean(0) - [m.x[k], m.y[k]]).max()) < 1e-9
        m = polish(m, 1.1 * C.laps / 0.8)
        assert m is None or check(m[0].timetable()).peak <= 1.1 * C.laps / 0.8 + 1e-6
    assert turned >= 3


@native
@pytest.mark.parametrize("k, seed", [(5, 0), (5, 1), (7, 0)])
def test_every_option_has_its_own_directions(k, seed):
    """The search may turn other robots than the common speed does, so each plan is checked in the directions of its own timetable."""
    w = np.random.default_rng(seed).uniform(0.35, 1.5, k * k) / 1.5
    team = Team.from_robots([Robot(circle(2.02 * (r % k), 2.02 * (r // k), 1), v, min(v, 0.4 / 1.5), 1.0) for r, v in enumerate(w)], 0.25,
                            late=0.01, directions="free")
    p = plan(team, times_consensus=2.0, effort=1.0)
    for option in (p.slowed, p.waves):
        r = check(option.timetable)
        assert not r.problems and r.peak <= min(option.peak, p.target["staleness"]) * (1 + 1e-6)
    assert (p.team.turn == p.timetable.team.turn).all()


@native
def test_csv_says_how_to_drive_the_paths_as_given(tmp_path):
    """Whoever has only the paths as given and the .csv file gets the same motion, hence the same meetings."""
    team = square(4, directions="free")
    p = plan(team, times_consensus=1.5, effort="fast")
    p.timetable.save(tmp_path / "plan.csv")
    drives = {}
    with open(tmp_path / "plan.csv", newline="") as f:
        for r in csv.DictReader(f):
            drives.setdefault(int(r["robot"]), []).append((int(r["direction"]), float(r["time"]), float(r["laps"])))
    T, turned = p.timetable, 0
    for i, rows in drives.items():
        direction, times, laps = np.array(rows).T
        assert (direction == direction[0]).all()
        t = np.linspace(times[0], times[-1], 200)
        assert np.allclose(team.robots[i].path.at(direction[0] * np.interp(t, times, laps) % 1), T.team.robots[i].path.at(T.phase(i, t) % 1), atol=1e-6)
        turned += direction[0] < 0
    assert len(drives) == 16 and turned == 8


def test_directions_in_a_saved_timetable():
    row = [(2.02 * i, 0) for i in range(3)]
    free, fixed = circles(row, directions="free"), circles(row)
    T = freshest(free, effort=0.1).timetable
    saved = json.loads(json.dumps(T.to_dict()))
    assert saved["directions"] == [-1, 1, -1] and check(Timetable.from_dict(free, saved)).peak == pytest.approx(check(T).peak)
    with pytest.raises(ValueError, match="turns robot 0 round, but its direction is fixed"):
        Timetable.from_dict(fixed, saved)
    for wrong in ([1, 2, 3], [0, 0, 0], ["a", 1, 1], [1, -1], [True, 1, 1], [None, 1, 1], "free", None, 1):
        with pytest.raises(ValueError, match="a list with 1 or -1 for each of the 3 robots"):
            Timetable.from_dict(free, dict(saved, directions=wrong))
    del saved["directions"]                                        # a file without the list: everybody turns as given
    assert (Timetable.from_dict(fixed, saved).team.turn == 1).all()


def test_the_floor_is_for_robots_that_never_reverse():
    """Three contacts .3 laps apart: a middle robot that shuttles between them brings news in .9 laps, below the floor of 1.3.  So the summary and
    the docstring have to say that the bound is for one direction per robot."""
    team = Team.chain([1.0] * 3, offsets=0.3, directions="free")
    assert floor(team).peak == pytest.approx(1.3)
    assert "no robot reverses on the way" in plan(team, times_consensus=1.2, effort="fast").summary()


def test_turned_teams_are_made_once():
    team = Team.chain([1.0, 0.5, 0.8], offsets=0.3, directions="free")
    a = team.turned([True, False, False])
    assert a.turned([True, False, False]) is team and a.turned([False, True, False]) is team.turned([True, True, False])
    assert a.with_turn(team.turn) is team
