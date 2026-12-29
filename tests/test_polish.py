"""The linear program for the time mean on chains."""
import numpy as np
import pytest
from expresswaves import Robot, Team, circle, plan
from expresswaves import _native
from expresswaves.polish import _both_ends, polish
from expresswaves.waves import common_speed

pytestmark = pytest.mark.skipif(not _native.available(), reason="no C++ core")


def row(n, seed=0):
    w = np.random.default_rng(seed).uniform(0.3, 1.0, n)
    return Team.from_robots([Robot(circle(2.02 * i, 0, 1), v, min(0.25, v), 1.0) for i, v in enumerate(w)], 0.25)


@pytest.mark.parametrize("seed", range(8))
def test_oldest_news_comes_from_an_end(seed):
    """Period x mean = period x t_0 + period^2 / 2 - sum of date x time until the next event, for plans of all kinds."""
    from expresswaves.search import anneal
    team = row(5 + seed)
    C = common_speed(team, [team])
    m = anneal(C.meetings(1.0).repeat(1 + seed % 3), 1.2 * C.mean_laps, None, "mean", 5000, seed, 0.3)
    ends, H = _both_ends(m), m.H
    when = m.t[ends[:, 0]]
    gap = np.r_[when[1:], when[0] + H] - when
    dates = np.minimum(*(m.t[ends[:, c] % len(m)] + ends[:, c] // len(m) * H for c in (1, 2)))
    assert when[0] + H / 2 - dates @ gap / H == pytest.approx(m.staleness(mean=True)["mean"], abs=1e-9)


def test_missing_news():
    team = row(4)
    C = common_speed(team, [team])
    m = C.meetings(1.0)
    keep = m.e != 1
    m.e, m.t, m.x, m.y, m.q = m.e[keep], m.t[keep], m.x[keep], m.y[keep], m.q[keep]
    assert _both_ends(m) is None


def test_polish_by_mean_keeps_the_target():
    team = row(9, seed=4)
    C = common_speed(team, [team])
    S = 1.1 * C.mean_laps
    m, dev = polish(C.meetings(C.mean_laps / S).repeat(2), S, judge="mean")
    assert m.staleness(mean=True)["mean"] <= S * (1 + 1e-9) and dev <= C.deviation(C.mean_laps / S) + 1e-9
    p = plan(team, staleness=1.25 * C.mean_laps, judge="mean", effort=1.5)
    assert p.recommendation == "waves" and p.report.mean <= p.target["staleness"] * (1 + 1e-6) and p.deviation < 0.99 * p.slowed.deviation
