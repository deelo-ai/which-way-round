"""One clock, meetings left out."""
import numpy as np
import pytest
from expresswaves import Robot, Team, circle, plan
from expresswaves import _native, clockwork
from expresswaves.directions import opposite
from expresswaves.polish import handed_over_twice, polish, polish_large

pytestmark = pytest.mark.skipif(not _native.available(), reason="no C++ core")


def grid(k, columns=None, seed=0, late=0.0, step=2.02):
    columns = columns or k
    w = np.random.default_rng(seed).uniform(0.35, 1.5, k * columns)
    team = Team.from_robots([Robot(circle(step * (i % columns), step * (i // columns), 1), v, min(0.4, v), 1.5) for i, v in enumerate(w / w.max() * 1.5)], 0.25,
                            late=late, directions="free")
    return team.in_units_of(1 / 1.5)


@pytest.fixture(scope="module")
def chessboard():
    team = grid(5, late=0.01)
    return team.turned(opposite(team))


def test_clocks():
    row = clockwork.read_clock(grid(1, 9))
    assert (row.ticks, row.peak, len(row.tick)) == (2, 9, 8)
    team = grid(4)
    c = clockwork.read_clock(team.turned(opposite(team)))
    assert (c.ticks, c.peak, len(c.tick)) == (4, 8, 24)
    r = np.random.default_rng(0)
    crooked = Team.from_robots([Robot(circle(1.8 * (i % 3) + r.uniform(-.3, .3), 1.8 * (i // 3) + r.uniform(-.3, .3), 0.9), 1.0) for i in range(9)], 0.6)
    assert clockwork.read_clock(crooked) is None and clockwork.plans(crooked, 5.0) == []


def test_kept_meetings_are_fresh_enough(chessboard):
    """The core counts in ticks; the exact staleness of the same meetings, all in the middle of their contacts, is the same number."""
    c = clockwork.read_clock(chessboard)
    for age, laps in ((c.peak, 2), (c.peak + 4, 2), (c.peak + 12, 3)):
        dev, kept = c.keep(laps, age, 0.95, 0.2, tries=3)
        m = c.meetings(kept, 0.95)
        assert np.isfinite(dev) and (kept.all() if age == c.peak else not kept.all())
        assert m.staleness()["peak"] * 0.95 <= age / c.ticks + 1e-6
        assert m.deviation() == pytest.approx(dev, rel=0.35)     # the search counts on a little help from the linear program


def test_two_waves_through_a_hub(chessboard):
    c = clockwork.read_clock(chessboard)
    kept, way = c.through_hub(4, 12)
    m = c.meetings(kept, 1.0)
    assert way == 2 * 5 and m.staleness()["peak"] <= way / 4 + 4 + 1e-6      # out and in again, plus one period


def test_the_program_for_large_teams(chessboard):
    S = 1.6 * 2.37
    m = clockwork.plans(chessboard, S, seconds=1.0)[0][1]
    twice = handed_over_twice(m)
    assert len(twice) > len(m) and twice.staleness()["peak"] <= m.staleness()["peak"] + 1e-9
    a, b = polish_large(twice, S), polish(twice, S, fine=False)
    assert a[1] <= 1.03 * b[1] and a[0].staleness()["peak"] <= S * (1 + 1e-8) and a[0].deviation() == pytest.approx(a[1])


def test_grid_beats_one_common_speed():
    """7 x 7, neighbours turning opposite ways on both sides, 1.9 times the staleness: robots leave out whole laps."""
    team = grid(7, seed=5, late=0.01)
    p = plan(team, times_consensus=1.9, effort=2)
    assert p.recommendation == "waves" and p.report.ok and p.report.peak <= p.target["staleness"] * (1 + 1e-6)
    assert p.deviation < 0.8 * p.slowed.deviation
    assert abs(p.slowed.timetable.team.turn.reshape(7, 7)[::2, ::2].sum()) == 16


def test_large_grid():
    """121 robots, more than the local search takes."""
    team = grid(11, seed=1)
    p = plan(team, times_consensus=1.75, effort=2, check=False)
    assert p.recommendation == "waves" and p.deviation < 0.85 * p.slowed.deviation
    assert p.waves.kind == "one clock, meetings left out"
