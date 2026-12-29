"""examples/who_drives_where.py: the prices are what the robots then really pay, and the result is a legal plan for the same robots."""
from pathlib import Path
import sys
import numpy as np
import pytest
from expresswaves import Timetable, check, plan

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import who_drives_where as who

SPEEDS = np.array([0.9, 0.35, 1.0, 0.5, 0.8, 0.3])


@pytest.fixture(scope="module")
def waves():
    return plan(who.row(SPEEDS), times_consensus=1.8, effort=1)


def test_own_place_costs_what_the_plan_says(waves):
    assert waves.recommendation == "waves"
    cost = who.price(waves.timetable, SPEEDS)
    assert np.diag(cost).sum() == pytest.approx(waves.deviation, rel=1e-3)


def test_prices_are_paid(waves):
    """Two robots swap loops and keep the meetings of the plan; laps are chosen by hand, one stretch at a time."""
    old, cost = waves.timetable, who.price(waves.timetable, SPEEDS)
    can = [(i, j) for i in range(6) for j in range(i) if np.isfinite(cost[i, j] + cost[j, i])]
    assert can
    for i, j in can:
        speeds = SPEEDS.copy()
        speeds[[i, j]] = SPEEDS[[j, i]]
        laps = list(old.laps)
        for loop in (i, j):
            now, w, new = old.laps[loop], speeds[loop], [old.laps[loop][0]]
            for time, driven in zip(np.diff(old.times[loop]), np.diff(now)):
                ways = [d for d in driven + np.arange(-20, 21) if min(w, who.LOWEST) * time - 1e-6 <= d <= who.TOP * time + 1e-6]
                new.append(new[-1] + min(ways, key=lambda d: abs(d - w * time)))
            laps[loop] = np.array(new)
        team = who.row(speeds).with_turn(old.team.turn)
        report = check(Timetable(team, old.period, old.times, laps, old.meetings))
        assert report.ok and report.peak <= waves.peak * (1 + 1e-6)
        rest = [k for k in range(6) if k not in (i, j)]
        assert report.deviation == pytest.approx(cost[i, j] + cost[j, i] + cost[rest, rest].sum(), rel=1e-3)


def test_one_common_speed_does_not_care(waves):
    cost = who.price(waves.slowed.timetable, SPEEDS)
    assert np.allclose(cost, cost[:, :1], atol=1e-6)


def test_hand_out():
    order, best, found = who.hand_out(SPEEDS, rounds=3, effort=0.5, factor=1.8)
    assert sorted(order) == sorted(SPEEDS) and len(found) == 3
    assert best.report.ok and best.deviation == min(found) and np.allclose(best.team.pref, order)
