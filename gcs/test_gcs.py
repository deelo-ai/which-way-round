"""python -m pytest gcs/test_gcs.py      (about a minute; the test with Drake is skipped if Drake is not installed)

Every plan is played from positions by the checker of the package, which does not see the planned meetings."""
import os
import sys
import numpy as np
import pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import loops
import row
from gcs import Graph
from replay import circles, common_speed, replay

FOUR = np.array([0.87, 0.69, 0.45, 0.27])


def limits(w):
    return np.minimum(w, 0.27), np.ones(len(w))


def plays(team, plan, S):
    """With the whole range and with the 98% that was planned for: legal, deviation as said, and no staler than allowed."""
    for share in (1.0, 0.98):
        rep = replay(team, plan, share)
        assert rep.ok, rep
        assert rep.peak <= S * (1 + 1e-6)
        assert rep.deviation == pytest.approx(plan.deviation, abs=1e-6)


# ---- the solver ---------------------------------------------------------------------------------------------------------
def test_shortest_path_through_boxes():
    """Two ways round: the straight one is shorter, but its set is a triangle that forces a detour."""
    g = Graph()
    s, t = g.vertex([0, 0], [0, 0]), g.vertex([4, 0], [4, 0])
    direct = g.vertex([1, 0], [3, 5], [([-1, -1], -4)])            # x + y >= 4: at (3, 1) or higher
    around = g.vertex([1, -2], [3, -0.25])
    for u, v in ((s, direct), (direct, t), (s, around), (around, t)):
        x, y = g.ends(u, v)
        g.edge(u, v, absolute=[x[0] - y[0], x[1] - y[1]])
    r = g.solve(s, t)
    assert r.value == pytest.approx(4.5) and r.bound == pytest.approx(4.5, abs=1e-3)
    assert [e.v for e in r.path] == [around, t] and r.points[1][1] == pytest.approx(-0.25)
    relaxed = g.solve(s, t, whole=False)
    assert relaxed.value <= 4.5 + 1e-9
    assert g.rounded(s, t, relaxed.flow)[0] == pytest.approx(4.5)


def test_no_path():
    g = Graph()
    s, t = g.vertex([0], [0]), g.vertex([1], [1])
    x, y = g.ends(s, t)
    g.edge(s, t, below=[y[0] - x[0]])
    for whole in (True, False):
        r = g.solve(s, t, whole)
        assert r.value == np.inf and r.bound == np.inf and r.path is None


# ---- contact regions ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("corners", [6, 8, 12])
def test_polygon_is_in_range(corners):
    a, b = common.circle(0, 0), common.circle(2.02, 0)
    centre, polygon = common.contact(a, b, 0.245, corners)
    assert centre == pytest.approx([0, 0.5], abs=1e-6) or centre == pytest.approx([1, 0.5], abs=1e-6)
    r = np.random.default_rng(0)
    mix = r.dirichlet(np.ones(len(polygon)) * 0.3, 5000) @ polygon
    assert np.linalg.norm(a(centre[0] + mix[:, 0]) - b(centre[1] + mix[:, 1]), axis=1).max() <= 0.245
    for turn in ((1, 1), (1, -1), (-1, -1)):
        for normal, most in common.sides(polygon, *turn):
            assert ((mix * turn) @ normal <= most + 1e-12).all()


def test_two_contact_regions_are_refused():
    """Overlapping circles meet at two places."""
    with pytest.raises(ValueError):
        common.contact(common.circle(0, 0), common.circle(1.4, 0), 0.2)
    assert common.contact(common.circle(0, 0), common.circle(3, 0), 0.2) is None


# ---- rows -----------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def four():
    low, high = limits(FOUR)
    c = common_speed(circles(FOUR, low, high))
    rival = c.deviation(c.best(3.6))
    return rival, row.best(row.Row.circles(FOUR, low, high), 3.6, rate=rival * (1 + 1e-6))


def test_waves_on_a_row(four):
    rival, r = four
    assert rival == pytest.approx(0.84)
    assert r.deviation == pytest.approx(0.5571, abs=1e-3) and r.bound == pytest.approx(r.deviation, abs=2e-3)
    assert [round(s[-1] - s[0]) for s in r.laps] == [2, 2, 1, 1]   # the graph chose the whole laps ...
    assert r.period == pytest.approx(2.115, abs=0.01)              # ... and the period
    plays(circles(FOUR, *limits(FOUR)), r, 3.6)


def test_relaxation_and_rounding(four):
    """The relaxation is a lower limit, and on this row a loose one."""
    team, plan = row.Row.circles(FOUR, *limits(FOUR)), four[1]
    g, s, t = row.build(team, 3.6, (1.5, 2.5), 0.84)
    relaxed = g.solve(s, t, whole=False)
    assert relaxed.value < (plan.deviation - 0.84) * plan.period - 0.3
    value, path, points = g.rounded(s, t, relaxed.flow, tries=50)
    assert value >= relaxed.value - 1e-6 and path
    r = row.read(team, path, points)
    r.deviation = 0.84 + value / r.period
    plays(circles(FOUR, *limits(FOUR)), r, 3.6)


def test_nothing_better_than_a_common_speed():
    """For this team one common speed is the best plan of this kind, and the search says so."""
    w = np.random.default_rng(1).uniform(0.35, 1.5, 3) / 1.5
    low, high = limits(w)
    c = common_speed(circles(w, low, high))
    rival = c.deviation(c.best(2.43))
    r = row.best(row.Row.circles(w, low, high), 2.43, rate=rival)
    assert r.times is None and r.deviation == rival and r.bound == pytest.approx(rival, abs=1e-3)


def test_free_directions():
    """With both directions allowed the news can be fresher than any common speed of robots that all turn the same way."""
    w = np.array([1.0, 0.7, 0.9])
    low, high = limits(w)
    team = circles(w, low, high)
    S = 0.97 * common_speed(team).laps
    assert row.best(row.Row.circles(w, low, high), S).times is None
    r = row.best(row.Row.circles(w, low, high), S, free=True)
    assert len(set(r.turn)) == 2
    plays(team, r, S)


def test_other_loops():
    """Three ellipses with own speed limits, one of them run through the other way."""
    from expresswaves import Robot, Team, lissajous
    w, low, high = np.array([0.5, 0.9, 0.35]), np.array([0.2, 0.4, 0.2]), np.array([0.9, 1.1, 1.0])
    paths = [lissajous(0, 0, 1, 0.6), lissajous(2.1, 0.1, 1, 0.7).backwards(), lissajous(4.2, 0, 1, 0.5)]
    team = Team.from_robots([Robot(p, *v) for p, v in zip(paths, zip(w, low, high))], 0.3)
    c = common_speed(team)
    r = row.best(row.Row.of_loops([p.at for p in paths], 0.98 * 0.3, w, low, high), 2.6)
    plays(team, r, 2.6)
    assert r.deviation < c.deviation(c.best(2.6)) - 0.03


# ---- the ordinary mixed-integer program -----------------------------------------------------------------------------------
def test_free_order_finds_nothing_better():
    """On a row, loops.py lets every robot choose the order of its meetings and lets news take any meeting.  It ends at the same deviation."""
    w = np.random.default_rng(2).uniform(0.35, 1.5, 3) / 1.5
    low, high = np.minimum(w, 0.4 / 1.5), np.ones(3)
    one = row.best(row.Row.circles(w, low, high), 2.73)
    two = loops.best(loops.circles(3, 1, w, low, high), 2.73, rate=one.deviation * 1.02, meetings=2, turn=[1, 1, 1], longest=1.0, width=1.0)
    assert two.deviation == pytest.approx(one.deviation, abs=2e-3) and two.bound == pytest.approx(one.bound, abs=2e-3)
    plays(circles(w, low, high), one, 2.73)
    plays(circles(w, low, high), two, 2.73)


def test_block_turns_opposite_ways():
    one = np.ones(4)
    block, team = loops.circles(2, 2, one, one, one), circles(one, one, one, 2)
    same = loops.freshest(block, turn=[1, 1, 1, 1], longest_peak=2.0)
    free = loops.freshest(block, longest_peak=2.0)
    assert same.peak == pytest.approx(1.2113, abs=1e-3) and free.peak == pytest.approx(0.8476, abs=1e-3)
    assert free.turn == [1, -1, -1, 1]
    for r in (same, free):
        r.plan.deviation = 0.0
        plays(team, r.plan, r.peak)


def test_block_with_a_period_longer_than_the_peak():
    w = np.array([0.5471, 0.4106, 0.8461, 0.4999])
    low, high = np.full(4, 0.4 / 1.5), np.ones(4)
    team, block = circles(w, low, high, 2), loops.circles(2, 2, w, low, high)
    found = loops.solve(block, (2.15, 2.25), 2.147, rate=0.2560)   # .2560: the best with periods up to 2.147
    assert found.period > 2.147 and found.value < 0
    found.plan.deviation = 0.2560 + found.value / found.period
    assert found.plan.deviation == pytest.approx(0.242, abs=2e-3)
    plays(team, found.plan, 2.147)


# ---- Drake ----------------------------------------------------------------------------------------------------------------
def test_drake_agrees():
    pytest.importorskip("pydrake", reason="Drake is optional")
    import in_drake
    team = row.Row.circles(FOUR, *limits(FOUR))
    g, s, t = row.build(team, 3.6, (1.5, 2.5), 0.84)
    relaxed, rounded, path = in_drake.solve(g, s, t, 0.84 * 2.5)
    assert relaxed == pytest.approx(g.solve(s, t, whole=False).value, abs=1e-4)
    value, points = g.along(path)
    assert rounded == pytest.approx(value, abs=1e-4)
    r = row.read(team, path, points)
    r.deviation = 0.84 + value / r.period
    plays(circles(FOUR, *limits(FOUR)), r, 3.6)
