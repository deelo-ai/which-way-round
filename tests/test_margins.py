"""Robots off schedule: late=d."""
import numpy as np
import pytest
from expresswaves import Contact, Robot, Team, circle, plan, polyline
from expresswaves import _native
from expresswaves.checker import with_errors
from expresswaves.regions import _inside, hull, largest_error, trimmed

native = pytest.mark.skipif(not _native.available(), reason="no C++ core")
CORNERS = np.array([[1, 1], [1, -1], [-1, 1], [-1, -1]])


def row(n, late, directions="free", seed=0):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
    return Team.from_robots([Robot(circle(2.02 * i, 0, 1), v, min(0.4, v), 1.5) for i, v in enumerate(w)], 0.25, late=late, directions=directions)


@pytest.mark.parametrize("seed", range(10))
def test_trimmed_keeps_exactly_the_squares_inside(seed):
    r = np.random.default_rng(seed)
    V, late = hull(r.uniform(0, 1, (12, 2)) @ np.array([[1, 0.3], [0.2, 0.5]])), 0.05
    W, P = trimmed(V, late), r.uniform(-0.1, 1.4, (4000, 2))
    fits = np.all([_inside(V, P + late * c) for c in CORNERS], axis=0)
    assert (_inside(W, P) == fits).mean() > 0.999 and all(_inside(V, W + late * c, 1e-9).all() for c in CORNERS)
    most = largest_error(V)
    assert trimmed(V, 0.99 * most) is not None and trimmed(V, 1.01 * most) is None


def test_largest_value():
    """Two unit circles .02 apart, range .25 less 2%: the contact is .0774 laps thick."""
    assert row(4, 0.0).largest_late() == pytest.approx(0.0194, abs=1e-4)
    assert row(4, 0.019).late == 0.019
    with pytest.raises(ValueError, match="at most late=0.0193"):
        row(4, 0.02)
    with pytest.raises(ValueError, match="point contacts have no size"):
        Team.chain([1.0, 0.5, 0.7], late=0.001)
    for wrong in (-0.1, 0.5, float("nan"), "0.01", True, [0.01, 0.01]):
        with pytest.raises(ValueError, match="share of a lap"):
            row(4, wrong)
    most = row(4, 0.0).largest_late()
    for hair in (1e-3, 1e-5, 1e-6, 1e-9):                          # either a team whose contacts still join everybody, or the message
        try:
            assert len(row(4, most * (1 - hair)).live) == 3
        except ValueError as err:
            assert hair < 1e-3 and "at most late=0.0193" in str(err)


def test_narrow_contacts_are_dropped_if_others_join_the_team():
    wide = lambda x, y, h: np.array([[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h]])
    team = Team([1.0, 0.6, 0.8], [Contact(0, 1, [wide(0.1, 0.5, 0.05)]), Contact(1, 2, [wide(0.1, 0.5, 0.06)]), Contact(2, 0, [wide(0.1, 0.5, 0.01)])], late=0.02)
    assert len(team.live) == 2 and len(team.at_full_range().live) == 3
    p = plan(team, times_consensus=5, effort=0.2)
    assert any("too narrow for the margins" in n for n in p.notes)


@native
@pytest.mark.parametrize("judge", ["peak", "mean"])
def test_the_promise_holds_with_errors(judge):
    team = row(6, 0.01)
    p = plan(team, times_consensus=1.4, judge=judge, effort=1.5)
    for option in {id(o): o for o in (p.slowed, p.waves) if o}.values():
        for peak, mean in with_errors(option.timetable, 0.01, 0.98, draws=6):
            assert (peak if judge == "peak" else mean) <= p.target["staleness"] * (1 + 1e-6)
    text = p.summary()
    assert "every robot may be up to 1% of a lap" in text and "98% of the radio range" in text and "robots on time" in text
    assert p.unguarded <= p.slowed.deviation + 1e-9


@native
def test_the_promise_ends_with_the_margin():
    """Without a margin small errors cost a lot: this is why the summary says so."""
    p = plan(row(6, 0.0), times_consensus=1.3, effort=1.0)
    assert "timing margin          none" in p.summary() and "late=" in p.summary()
    assert max(peak for peak, _ in with_errors(p.timetable, 0.03, 1.0)) > 1.02 * p.peak


@native
def test_other_loops():
    block = lambda x, y: polyline([[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]])
    team = Team.from_robots([Robot(block(1.1 * (i % 2), 1.1 * (i // 2)), w) for i, w in enumerate((0.5, 1.0, 0.7, 0.6))], 0.3, late=0.01, directions="free")
    p = plan(team, times_consensus=1.3, effort=0.5)
    fine = 3e-4                                                    # with steps of .01 laps the replay itself is up to .006 laps too pessimistic here
    assert max(peak for peak, _ in with_errors(p.timetable, 0.01, 0.98, step=fine)) <= p.target["staleness"] * (1 + 1e-6)
