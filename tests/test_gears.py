"""Starting plans in which parts of a row run at different speeds."""
import numpy as np
import pytest
from expresswaves import Robot, Team, circle, plan
from expresswaves import _native
from expresswaves.gears import Gears
from expresswaves.waves import common_speed

native = pytest.mark.skipif(not _native.available(), reason="no C++ core")
PREFERRED = [1.0, 0.95, 0.9, 1.0, 0.92, 0.5, 0.45, 0.5, 0.48, 0.52]      # a fast half and a slow half


@pytest.fixture(scope="module")
def row():
    return Team.from_robots([Robot(circle(2.02 * i, 0, 1), w, 0.2, 1.0) for i, w in enumerate(PREFERRED)], 0.25, directions="free")


def test_two_parts(row):
    C = common_speed(row, [row])
    S = 1.6 * C.laps
    gears = Gears(row, S, "peak", C.meetings(1.0), np.random.default_rng(1))
    for _ in range(60):
        gears.draw()
    assert len(gears.patterns) > 4
    found = [gears.best(np.inf) for _ in range(30)]
    for pattern, m in found:
        L = m.legs()
        laps = np.zeros(row.n)
        np.add.at(laps, L.robot, L.dist)
        laps = np.rint(laps)
        assert (laps == pattern.laps).all() and np.ptp(laps) >= 1
        assert m.staleness()["peak"] <= 1.35 * S and (m.t >= 0).all() and (m.t < m.H).all()
    laps = min(gears.patterns.values(), key=lambda p: p.expected).laps
    assert laps[:5].min() > laps[5:].max()                         # the slow half makes fewer laps


@native
def test_plan_uses_them(row):
    p = plan(row, times_consensus=1.3, effort=2)
    assert p.recommendation == "waves" and p.deviation < 0.75 * p.slowed.deviation and p.report.ok
