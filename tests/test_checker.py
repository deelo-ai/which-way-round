"""The checker must find planted errors, and the three staleness computations must agree."""
import numpy as np
import pytest
from expresswaves import Team, check, checker
from expresswaves import _native, waves
from worlds import circle_chain, random_team, speeds


@pytest.fixture
def good():
    w = speeds(0, 9)
    return waves.wave(Team.chain(w, minimum=0.3 * w), 4, 1.0, 0, 1, 2).timetable()


def test_good_plan_passes(good):
    assert check(good).ok


def test_too_fast_and_too_slow(good):
    good.team.wmax = good.team.wmax * 0.99
    assert "too fast" in str(check(good))
    good.team.wmax = good.team.wmax * 2
    good.team.wmin = good.team.pref * 0.999
    assert "too slow" in str(check(good))


def test_missed_meeting(good):
    before = check(good).peak
    good.times[4] = good.times[4] + 0.05                               # robot 4 runs late: it never meets anybody
    rep = check(good)
    assert not rep.ok and rep.peak > before


def test_not_periodic(good):
    good.laps[3] = good.laps[3].copy()
    good.laps[3][-1] += 0.2
    assert not check(good).ok


def test_going_backwards(good):
    good.times[2] = good.times[2][::-1]
    assert not check(good).ok


def test_known_staleness():
    """Two robots at one speed: news is refreshed once per lap.  Three: half a lap of travel more."""
    for n, peak in ((2, 1.0), (3, 1.5), (4, 2.0)):
        t = Team.chain(np.ones(n), minimum=0.5)
        rep = check(waves.common_speed(t).timetable(1.0))
        assert rep.peak == pytest.approx(peak) and rep.mean == pytest.approx(peak - 0.5 if n < 4 else 1.75, abs=0.3)


def test_two_worlds_agree():
    """Positions in the plane and phase-phase polygons give the same answer up to the slightly smaller polygons."""
    t = circle_chain(8)
    T = waves.corner_wave(t, 4).timetable()
    a = check(T)
    b = check(T, world=checker.PhaseWorld([(c.i, c.j, c.patches) for c in t.contacts]))
    assert a.peak == pytest.approx(b.peak, abs=0.03) and a.peak <= b.peak + 1e-9


@pytest.mark.parametrize("seed", range(15))
def test_core_numpy_and_checker_agree(seed):
    r = np.random.default_rng(seed)
    t = random_team(r, int(r.integers(3, 12)), ["chain", "random", "star"][seed % 3], lattice=int(r.choice([0, 3])))
    h = int(r.integers(t.n))
    m = waves.wave(t, int(r.integers(1, 6)), 1.0, h, t.nb[h][0][0])
    col, dst = np.arange(t.n, dtype=np.int32), np.ones(t.n, np.uint8)
    a = m.staleness(mean=True)
    b = _native._stale_numpy(t.n, m.t, m.a, m.b, m.H, col, dst, t.n, False)
    c = check(m.timetable())
    assert a["peak"] == pytest.approx(b["peak"]) and a["mean"] == pytest.approx(b["mean"])
    assert c.peak <= a["peak"] + 1e-7
    assert c.peak == pytest.approx(a["peak"], abs=1e-6) or m.H * t.wmax[0] > 1    # unplanned meetings can only help
