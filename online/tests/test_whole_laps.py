"""Timetables of whole laps for a poor radio (cpp/whole_laps.hpp) and the self-test for slow robots (cpp/self_test.hpp)."""

import numpy as np
import pytest

from expresswaves_online import protocol as net
from expresswaves_online.methods import METHODS, NO_TRIM, REPAIRED, TRIM_ENDS, WHOLE_LAPS, run
from expresswaves_online.protocol import HALT, LOST, RETURN
from expresswaves_online.runner import above_and_cut, old_share
from expresswaves_online.whole_laps import timetable

FAST = dict(search_steps=3e4)  # good enough for tests


def staleness_with_losses(table, links, loss, periods, seed=0, warm=20):
    """Mean age of the oldest news in a row, recomputed from the meeting times alone: every robot keeps one time stamp per robot."""
    n, r = links + 1, np.random.default_rng(seed)
    order = sorted((t, e) for e in range(links) for t in table.meetings[e])
    newest, area, last, oldest, start = np.full((n, n), -np.inf), 0.0, 0.0, 0.0, warm * table.period
    for p in range(periods + warm):
        for t, e in order:
            t += p * table.period
            if p >= warm:
                last = max(last, start)
                area += (t - last) * ((t + last) / 2 - oldest)
                last = t
            if r.random() < loss:
                continue
            newest[e, e] = newest[e + 1, e + 1] = t
            newest[e] = newest[e + 1] = np.maximum(newest[e], newest[e + 1])
            np.fill_diagonal(newest, t)
            oldest = newest.min()
    return area / (last - start)


def check_legs(t, w):
    """Whole laps, no speed limit broken, and the deviation as promised."""
    for i, own in enumerate(t.legs):
        laps, minutes = np.array(own).T
        assert minutes.sum() == pytest.approx(t.period)
        assert laps.sum() == pytest.approx(t.laps[i]) and t.laps[i] >= 1
        assert (laps <= 0.98 * w.max() * minutes + 1e-6).all() and (laps >= 0.5 * w[i] * minutes - 1e-6).all()
    away = sum(abs(laps - w[i] * minutes) for i, own in enumerate(t.legs) for laps, minutes in own) / t.period / 60
    assert away == pytest.approx(t.deviation, rel=1e-6)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_timetable_keeps_its_promises(seed):
    w, _ = net.random_chain(seed, 7)
    t = timetable(w, **FAST)
    check_legs(t, w)
    assert staleness_with_losses(t, 6, 0.2, 3000) == pytest.approx(t.staleness, rel=0.04)
    fastest = timetable(w, common_speed=True, reserve=0, planned_staleness=1.0)
    assert fastest.period == pytest.approx(1 / w.max())
    assert t.staleness < 1.02 * 1.45 * fastest.staleness  # a little more is possible: the search has a price for it, not a wall


def test_less_deviation_than_the_common_speed_that_is_as_stale():
    ratio = []
    for seed in range(6):
        w, _ = net.random_chain(seed, 11)
        ours, common = timetable(w, search_steps=1e5), timetable(w, common_speed=True)
        assert common.staleness > 0.9 * ours.staleness
        ratio.append(ours.deviation / common.deviation)
    assert np.mean(ratio) < 0.9


@pytest.mark.parametrize("n, seed", [(35, 4), (40, 4), (40, 5)])
def test_long_rows(n, seed):
    """In long rows the staleness must be measured only after the news has crossed the row; measured too early, timetables came out that no robot could drive."""
    w, _ = net.random_chain(seed, n)
    t, common = timetable(w, search_steps=1.5e4), timetable(w, common_speed=True)
    check_legs(t, w)
    assert staleness_with_losses(t, n - 1, 0.2, 1500, warm=60) == pytest.approx(t.staleness, rel=0.05)
    assert t.deviation < common.deviation and t.staleness < 1.05 * common.staleness


def test_no_timetable_is_better_than_an_impossible_one():
    w = np.full(4, 0.05)
    slow = np.array([0.05, 0.05, 0.02, 0.05])  # its neighbours may not drive slower than .04
    with pytest.raises(ValueError):
        timetable(w, lo=np.minimum(0.04, 0.9 * slow), hi=slow, **FAST)
    links, phase = net.chain(4), np.array([0.0, 0.3, 0.6, 0.9])
    r = net.simulate(w, phase, links, lo=np.minimum(0.04, 0.9 * slow), hi=slow, T=1000, measure_from=500, **{**WHOLE_LAPS, **FAST})
    assert r.table_staleness > 0  # the robots took waves instead of nothing


def test_meaningless_values_are_refused():
    w, phase = net.random_chain(1, 5)
    for bad in (dict(planned_loss=1), dict(planned_loss=-0.1), dict(planned_loss=np.nan), dict(planned_staleness=0.5), dict(search_steps=0)):
        with pytest.raises(ValueError):
            timetable(w, **bad)
        with pytest.raises(ValueError):
            net.simulate(w, phase, net.chain(5), **{**WHOLE_LAPS, **bad})
    for speeds in (w * np.nan, w * 0, np.full(41, 0.05)):
        with pytest.raises(ValueError):
            timetable(speeds)
    with pytest.raises(ValueError):
        net.simulate(w * np.nan, phase, net.chain(5))
    t = timetable(w, planned_loss=0.6, **FAST)
    assert staleness_with_losses(t, 4, 0.6, 3000, warm=60) == pytest.approx(t.staleness, rel=0.05)


def test_other_contact_places_and_one_speed_for_all():
    w, r = np.full(5, 0.05), np.random.default_rng(1)
    left, right = r.random(5), r.random(5)
    t = timetable(w, left=left, right=right, planned_staleness=2.0, **FAST)
    assert all(laps == pytest.approx(round(laps)) for laps in (sum(x for x, _ in own) for own in t.legs))
    with pytest.raises(TypeError):
        timetable(w, planned_speed=1)
    with pytest.raises(ValueError):
        timetable(w[:1])


def poor_radio(seed, method=WHOLE_LAPS, events=(), **options):
    return run("random", 11, seed, {**method, **FAST}, events, **{**dict(T=9000, measure_from=4000, noise=0.02), **options})


def test_robots_end_with_the_timetable_that_follows_from_their_speeds_alone():
    """Nobody plans for them: what they agree on is what anybody computes who knows the preferred speeds."""
    for seed in (5, 6):
        r = poor_radio(seed, lost_meetings=0.2)
        w, _ = net.random_chain(seed, 11)
        t = timetable(w, **FAST)
        assert r.agreed and r.smallest_table == 11 and r.issued > 1
        assert r.table_deviation == pytest.approx(t.deviation, rel=1e-9) and r.table_staleness == pytest.approx(t.staleness, rel=1e-9)
        assert r.deviation == pytest.approx(t.deviation, rel=0.05)
        assert 0.85 < r.staleness / t.staleness < 1.15


def test_gentler_than_the_repaired_rule_and_not_staler_with_a_poor_radio():
    ours, rule = [], []
    for seed in range(10):
        options = dict(lost_meetings=0.4)
        a = poor_radio(seed, **options)
        b = run("random", 11, seed, dict(REPAIRED, slow=0.7, trim_used_up=0.5), T=9000, measure_from=4000, noise=0.02, **options)
        ours.append((a.staleness, a.deviation, old_share(a, 4000)))
        rule.append((b.staleness, b.deviation, old_share(b, 4000)))
    ours, rule = np.array(ours), np.array(rule)
    assert (ours[:, 2] < 0.5).all()
    assert np.median(ours[:, 0]) < 1.05 * np.median(rule[:, 0]) and ours[:, 1].mean() < 0.9 * rule[:, 1].mean()


def test_other_graphs_fall_back_to_waves():
    options = dict(T=4000, measure_from=3000, noise=0.01)
    r, waves = (run(("tree", {}), 11, 3, dict(WHOLE_LAPS, whole_laps=k), **options) for k in (1, 0))  # clusters that are still a row differ
    assert r.agreed and waves.agreed and r.staleness_peak < 200
    assert (r.table_staleness, r.table_deviation) == (waves.table_staleness, waves.table_deviation) and r.table_staleness > 0


def test_with_lost_meetings_and_mixed_directions_waves_keep_contact_and_the_rule_needs_to_go_without_trim():
    cut = {}
    for name, method in (("waves", dict(reserve=0.05)), ("plain", REPAIRED), ("ends", TRIM_ENDS), ("bare", NO_TRIM)):
        runs = [run(("loops", {}), 11, s, method, T=8000, measure_from=4000, noise=0.02, lost_meetings=0.4) for s in range(12)]
        cut[name] = sum(old_share(r, 4000) >= 0.5 for r in runs)
    assert cut["waves"] == 0 and cut["plain"] > 6 and cut["ends"] > 2 and cut["bare"] < 2


# ---------------------------------------------------------------------------------------------------------------- the self-test
def test_noise_alone_costs_next_to_nothing():
    """No false alarm at 5% speed noise, few at 10%."""
    for noise in (0.05, 0.1):
        change = []
        for seed in range(16):
            off, on = (
                run("random", 11, seed, dict(METHODS["waves, 5% reserve"], self_test=k), T=6000, measure_from=3000, noise=noise) for k in (0, 1)
            )
            change.append(on.deviation / off.deviation - 1)
        assert np.mean(change) < 0.02
        assert np.mean(np.array(change) == 0) > (0.7 if noise > 0.05 else 0.99)


@pytest.mark.parametrize("share", [0.5, 0.7])
def test_a_slow_robot_says_so_and_the_team_goes_on(share):
    peaks = []
    for seed in range(6):
        with_test, without = (poor_radio(seed, dict(WHOLE_LAPS, self_test=k), [(4000, HALT, 5, 1e6, share)], measure_from=6500) for k in (1, 0))
        assert with_test.staleness_peak < 600 and with_test.table_deviation != without.table_deviation
        peaks.append((with_test.staleness_peak, without.staleness_peak))
    with_test, without = np.array(peaks).T
    assert np.median(with_test) < np.median(without)


def test_a_small_loss_of_speed_is_kept_quiet():
    """A new timetable costs hours of old news when 40% of the meetings are lost, and a robot at .9 of its speed does no harm."""
    events = [(4000, HALT, 5, 1e6, 0.9)]
    same = []
    for seed in range(6):
        off, on = (poor_radio(seed, dict(WHOLE_LAPS, self_test=k), events, lost_meetings=0.4) for k in (0, 1))
        same.append((on.staleness_t == off.staleness_t).all())
    assert sum(same) >= 5


def test_a_robot_that_is_well_again_says_so_too():
    for seed in range(3):
        r = poor_radio(seed, events=[(3000, HALT, 4, 600, 0.5)], T=8000, measure_from=6500)
        w, _ = net.random_chain(seed, 11)
        assert r.table_deviation == pytest.approx(timetable(w, **FAST).deviation, rel=0.05)


def test_a_robot_that_was_switched_off_does_not_take_the_pause_for_illness():
    for seed in range(3):
        events = [(3000, LOST, 5, 0, 0), (3300, RETURN, 5, 0.3, 1)]
        off, on = (
            run("random", 11, seed, dict(METHODS["waves, 5% reserve"], self_test=k), events, T=5000, measure_from=4000, noise=0.02) for k in (0, 1)
        )
        assert (on.staleness_t == off.staleness_t).all()


def test_both_halves_of_a_row_go_on_when_a_robot_dies():
    for seed in range(4):
        r = poor_radio(seed, events=[(4000, LOST, 5, 0, 0)], measure_from=4000)
        assert r.staleness_peak < 600 and r.released_at > 4000


# ---------------------------------------------------------------------------------------------------------------- two counts, never mixed up
def test_above_600_minutes_at_some_time_is_not_the_same_as_cut():
    class Run(dict):
        __getattr__ = dict.__getitem__

    late = Run(staleness_t=np.r_[np.full(4000, 1e4), np.full(900, 100.0), np.full(100, 700.0)])
    cut = Run(staleness_t=np.r_[np.full(4400, 100.0), np.full(600, 700.0)])
    shares = np.array([old_share(r, 4000) for r in (late, cut)])
    assert shares.tolist() == [0.1, 0.6]
    assert above_and_cut(dict(old_share=shares)) == "2; 1"
