"""What the documentation says about the protocol and its rivals, including every statement that does not flatter the waves.
They must stay true as long as the text says so.  About 2 minutes with 2 processes."""

from functools import partial
from multiprocessing import get_context

import numpy as np
import pytest

from expresswaves_online import protocol as net
from expresswaves_online.methods import BAD_STARTS, LAUNCH_BIT, METHODS, REPAIRED, fault, run, run_bad_start
from expresswaves_online.tables_protocol import SHORT_RULE
from expresswaves_online.tables_protocol import ENDS, NOTICED, RULE, TROUBLE_COLUMNS, basic, fault_run, trouble_run


@pytest.fixture(scope="module")
def pool():
    with get_context().Pool(2) as p:
        yield lambda f, items: np.array(p.map(f, items, chunksize=3), float)


def outcome(seed, method, team="random", columns=("informed_at", "staleness", "staleness_peak", "deviation"), **options):
    r = run(team, 11, seed, method, **options)
    return [r.get(c, np.nan) for c in columns]


def many(pool, teams, method, **options):
    options = {**dict(T=7000, measure_from=4000), **options}
    return pool(partial(outcome, method=method, **options), range(teams)).T


def test_5_percent_noise_repaired_max_consensus_is_fresher_waves_are_gentler(pool):
    _, a, peak, da = many(pool, 60, "max repaired", noise=0.05)
    _, b, _, db = many(pool, 60, "waves, 5% reserve", noise=0.05)
    assert np.median(a) < np.median(b) - 20 and (peak > 300).sum() <= 3
    assert db.mean() < 0.5 * da.mean()


def test_20_percent_noise_waves_lose_fewer_teams_but_are_not_fresher(pool):
    _, _, simple, _ = many(pool, 40, "max repaired", noise=0.2)
    _, a, peak_a, _ = many(pool, 100, "max repaired, trim used up, 20% reserve", noise=0.2)
    _, b, peak_b, _ = many(pool, 100, "waves, 15% reserve", noise=0.2)
    assert (simple > 600).mean() > 0.9
    assert np.median(a) < np.median(b) and (peak_a > 600).sum() > (peak_b > 600).sum()


@pytest.mark.parametrize("method", ["max repaired", "waves, 5% reserve"])
def test_both_come_back_after_a_short_halt(pool, method):
    recovery = pool(partial(fault_run, team="random", method=method, name="halt 5 min"), range(60))[:, 1]
    assert (recovery >= 0).sum() >= 57


def rates(seed):
    w, phase = net.random_chain(seed, 11)
    p = net.simulate(w, phase, net.chain(11), seed=seed, K=1, reserve=0.05, T=5000, measure_from=3000, record_every=20, **LAUNCH_BIT).phase_t
    v = (p[4900] - p[3000]) / 1900
    return v.max() / v.min() - 1, v.max() / w.max()


def test_K_1_is_one_common_speed_and_not_a_wave_result(pool):
    spread, fastest = pool(rates, range(20)).T
    assert spread.max() < 0.001 and fastest.max() < 0.96


def all_met(seed, kind, variant):
    r = run_bad_start(kind, seed, variant)
    return (r.all_met_at - r.last_launch) / r.lap if r.all_met_at >= 0 else np.inf, r.slow_speed_allowed


@pytest.mark.parametrize("kind", ["launch spread 5 min", "launch spread 60 min", "limits differ x1.3", "limits differ x2"])
def test_neighbours_meet_within_4_laps_only_with_the_longer_common_pattern(pool, kind):
    short = pool(partial(all_met, kind=kind, variant="waves, bit held 4.1 laps"), range(150))
    longer = pool(partial(all_met, kind=kind, variant="waves, bit held longer, common speed"), range(150))
    assert longer[longer[:, 1] > 0, 0].max() <= 4
    assert short[:, 0].max() > 4 or kind == "launch spread 5 min"


def information_and_launch(seed):
    r = run_bad_start("launch spread 60 min", seed, "waves, bit held 4.1 laps", T=2500, measure_from=2000)
    return r.informed_at, r.last_launch


def test_full_information_is_not_declared_before_the_last_launch(pool):
    informed, launched = pool(information_and_launch, range(40)).T
    assert (informed >= launched).all()


def fastest(seed, options):
    w, phase = net.random_chain(seed, 11)
    p = net.simulate(w, phase, net.chain(11), seed=seed, T=1500, measure_from=1000, record_every=1, noise=0.1, **options).phase_t
    return (np.diff(p, axis=0) / 0.05 / w.max()).max()


@pytest.mark.parametrize("options", [{}, dict(K=1, reserve=0.05), REPAIRED], ids=["waves", "K=1", "max repaired"])
def test_no_robot_exceeds_its_limit_under_noise(pool, options):
    assert pool(partial(fastest, options=options), range(6)).max() <= 1 + 1e-6


def start(seed, kind, variant):
    r = run_bad_start(kind, seed, variant)
    return r.informed_at, r.staleness_peak, r.table_staleness


@pytest.mark.parametrize("variant", ["waves, no bit", "waves, bit held longer, common speed"])
def test_no_bad_start_cuts_a_team_of_waves(pool, variant):
    for kind in BAD_STARTS:
        informed, peak, promised = pool(partial(start, kind=kind, variant=variant), range(1000, 1015)).T
        assert (informed >= 0).all() and (peak < 1.5 * promised).all(), kind


def test_waves_do_not_beat_role_based_in_every_team(pool):
    columns = ("informed_at", "staleness", "staleness_peak", "deviation", "heard", "heard_peak")
    r = many(pool, 100, "role-based", team="calibrated", columns=columns, T=9000, measure_from=6500)
    w = many(pool, 100, "waves, launch bit", team="calibrated", T=4000, measure_from=2500, K=6, region_share=0.6, reserve=0.03)
    gentler = w[3] < r[3]
    connected, shown = (r[0] > 0) & (r[2] < 600), r[5] < 600
    assert 0.7 < (gentler & (w[1] < r[1]))[connected].mean() < 0.97
    assert 0.45 < (gentler & (w[1] < r[4]))[shown].mean() < 0.75


def test_against_max_consensus_slowed_to_the_same_peak_staleness(pool):
    """K = 2 is worse than slowing down, K = 4 is better."""
    shares = (1.0, 0.9, 0.8, 0.7, 0.6)
    rival = [many(pool, 40, dict(REPAIRED, slow=x), team="calibrated", measure_from=5000) for x in shares]
    ratio = {}
    for K in (2, 4):
        w = many(pool, 40, "waves, launch bit", team="calibrated", T=3500, measure_from=2000, K=K)
        least = []
        for k in range(40):
            lo = max(0.6, min(1.0, rival[0][2, k] / w[2, k]))  # staleness goes as 1 / speed
            least.append(np.interp(np.linspace(lo, 1, 60), shares[::-1], [r[3, k] for r in rival[::-1]]).min())
        ratio[K] = w[3].mean() / np.mean(least)
    assert ratio[2] > 1.05 and ratio[4] < 0.9


def test_lost_meetings_hurt_waves_more(pool):
    s = {(m, x): np.median(many(pool, 40, m, noise=0.02, lost_meetings=x)[1]) for m in ("max repaired", "waves, 5% reserve") for x in (0, 0.05)}
    assert s["max repaired", 0.05] < s["waves, 5% reserve", 0.05]
    assert s["max repaired", 0.05] / s["max repaired", 0] < s["waves, 5% reserve", 0.05] / s["waves, 5% reserve", 0]


THREE_PERIODS = dict(missed_periods=3, chance_after=0)


def test_patience_and_the_second_chance_keep_teams_together_when_40_percent_of_the_meetings_are_lost(pool):
    above = lambda **o: (many(pool, 60, "waves, 5% reserve", noise=0.02, lost_meetings=0.4, **o)[2] > 600).sum()  # at some time
    old, patient, both = above(**THREE_PERIODS), above(chance_after=0), above()
    assert old > 35 and both < patient < old and both <= 14


def test_but_the_repaired_rule_is_still_fresher_and_the_gain_in_deviation_shrinks(pool):
    options = dict(noise=0.02, lost_meetings=0.4)
    (_, a, _, _), (_, _, _, slow) = many(pool, 60, "max repaired", **options), many(pool, 60, dict(REPAIRED, slow=0.6), **options)
    _, b, _, db = many(pool, 60, "waves, 5% reserve", **options)
    calm = many(pool, 60, "waves, 5% reserve", noise=0.02)[3]
    assert np.median(a) < 0.7 * np.median(b) and calm.mean() < 0.9 * db.mean() < 0.9 * slow.mean()


def letting_go(seed, **options):
    """Minutes until both neighbours have given up a robot that died, minutes allowed, neighbours given up although they were there."""
    events = fault("lost for good", seed)
    r = run("random", 11, seed, "waves, 5% reserve", events, T=4500, measure_from=4000, noise=0.02, **options)
    period = 4 * r.lap / 0.95
    return r.released_at - 3000, 9 * 1.04 * period + r.lap, r.wrongly_dropped, r.staleness_peak


@pytest.mark.parametrize("lost", [0, 0.2])
def test_a_dead_robot_is_let_go_within_nine_periods(pool, lost):
    released, allowed, wrong, peak = pool(partial(letting_go, lost_meetings=lost), range(40)).T
    assert (released > 0).all() and (released <= allowed).all()
    assert wrong.max() == 0 if lost == 0 else wrong.mean() < 0.5
    assert (peak < 600).all()  # each half goes on


def test_with_40_percent_lost_waves_pass_600_minutes_for_a_while_but_do_not_stay_there(pool):
    columns = ("old_share",)
    waves, rule = (
        pool(partial(basic, team="random", method=m, columns=columns, T=7000, measure_from=4000, noise=0.02, lost_meetings=0.4), teams)[:, 0]
        for m, teams in (("waves, 5% reserve", range(20000, 20100)), ("max repaired", range(20000, 20100)))
    )
    assert 0 < (waves > 0).sum() and (waves >= 0.5).sum() == 0 < (rule >= 0.5).sum()


def in_trouble(seed, event, rule):
    r = dict(zip(TROUBLE_COLUMNS, trouble_run(seed, event, rule)))
    return r["released_after"] / r["period"], r["staleness_peak"], r["old_share"]


def test_on_loops_a_dead_robot_can_be_kept_much_longer_than_on_trees(pool):
    kept = {g: pool(partial(in_trouble, event=f"one robot dies, {g}", rule=RULE), range(60)).T[0] for g in ("tree", "ring", "loops")}
    assert kept["tree"].max() < 9.4 and kept["ring"].max() > 12 and kept["loops"].max() > 12
    assert all(np.isfinite(k).all() for k in kept.values())


def test_a_robot_at_half_speed_hurts_waves_that_do_not_know_it_and_a_rival_whose_trim_never_ends(pool):
    event = "one robot at half speed for good, chain"
    rules = (SHORT_RULE, RULE, NOTICED, "max repaired", ENDS)
    old, new, noticed, plain, ends = (pool(partial(in_trouble, event=event, rule=r), range(80)).T for r in rules)
    above = lambda x: (x[1] > 600).sum()
    assert above(ends) == 0 <= above(noticed) < above(old) < above(new) < above(plain)
    assert (new[2] >= 0.5).sum() < above(new) / 5  # for a while only, in most of them


def test_a_robot_that_returns_after_300_minutes_finds_its_place_kept(pool):
    name = "lost 300 min, returns with memory"
    now = pool(partial(fault_run, team="random", method="waves, 5% reserve", name=name), range(40))[:, 1]
    before = pool(partial(fault_run, team="random", method=dict(METHODS["waves, 5% reserve"], **THREE_PERIODS), name=name), range(40))[:, 1]
    assert (now >= 0).all() and np.median(now) < 150 < np.median(before)


def test_speed_ratios_at_which_two_robots_can_miss_each_other_for_ever():
    """Section 5: at p : q the phases x, y of the two robots keep p x - q y (modulo 1).  They surely meet if this takes a range of 1 or more in the
    contact region: here unit circles .02 apart, range .25, x and y in laps from the contact."""
    offsets = np.linspace(-0.12, 0.12, 1201)
    x, y = (2 * np.pi * z for z in np.meshgrid(offsets, offsets))
    near = (2.02 - np.cos(x) - np.cos(y)) ** 2 + (np.sin(x) + np.sin(y)) ** 2 <= 0.25**2
    x, y = x[near] / (2 * np.pi), y[near] / (2 * np.pi)
    ratios = [(p, total - p) for total in range(3, 41) for p in range(1, (total + 1) // 2) if np.gcd(p, total) == 1]
    same_turn = {(p, q) for p, q in ratios if np.ptp(p * x - q * y) < 1}
    opposite = {(p, q) for p, q in ratios if np.ptp(p * x + q * y) < 1}
    assert same_turn == {(1, 2), (1, 3), (1, 4), (1, 5), (2, 3)}
    assert len(opposite) == 28 and max(opposite, key=sum) == (11, 12) and max(q - p for p, q in opposite) == 5


def test_a_robot_knows_only_what_it_has_heard():
    """Two halves that can never meet (robots 4 and 5 switched off at once): no timetable may name a robot of the other half."""
    w, phase = net.random_chain(3, 10)
    r = net.simulate(w, phase, net.chain(10), seed=3, T=3000, events=[(0, net.LOST, 4, 0, 0), (0, net.LOST, 5, 0, 0)])
    assert r.informed_at >= 0 and r.smallest_table == 0 and r.staleness_peak < 200  # parts are judged separately


def test_methods_and_faults_are_complete():
    assert {"max-consensus", "average-consensus", "role-based", "max repaired", "waves"} <= set(METHODS)
    assert [e[0] for e in fault("lost 300 min, returns blank", 0)] == [3000, 3300]
