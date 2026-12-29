"""The mirror rule on square grids: what docs/PROTOCOL.md, section 9, says for it and against it.  The teams are not those of the tables."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from expresswaves_online import protocol as net
from expresswaves_online.methods import GRID_METHODS, run_on_grid
from expresswaves_online.tables_mirror import ALIKE, MIRROR, TOLD, TRIMMED, TRIMMED_TOLD, event_run
from expresswaves_online.tables_protocol import replay

HERE = Path(__file__).resolve().parent.parent
IN_CONTACT = 0.154  # laps that a pair turning opposite ways stays in range per lap (gap .02, range .25)


def pattern_peak(side, reserve=0.05):
    """Peak staleness (laps) of the finished alternating pattern on side x side loops."""
    return (side / 2 - IN_CONTACT) / (1 - reserve)


def ages(side, seeds, method, laps=300, judge_from=200, rows=None, **options):
    """Peak and mean staleness in laps, one line per team."""
    runs = [run_on_grid(rows or side, side, s, method, laps, judge_from, **{"noise": 0.02, **options}) for s in seeds]
    return np.array([(r.staleness_peak / r.lap, r.staleness / r.lap) for r in runs]).T


# ---- the grid, and robots that drive the other way round
def test_grid_numbers_its_cells_and_colours_neighbours_differently():
    links, colour = net.grid(3, 4)
    assert len(colour) == 12 and len(links) == 3 * 3 + 2 * 4
    assert all(colour[a] != colour[b] for a, b, *_ in links)


def test_a_grid_with_holes_is_connected_and_smaller():
    links, colour = net.grid(7, 7, holes=0.2, seed=3)
    reached = {0}
    for _ in colour:
        reached |= {b for a, b, *_ in links if a in reached} | {a for a, b, *_ in links if b in reached}
    assert len(reached) == len(colour) < 49


@pytest.mark.parametrize("rows, columns, holes", [(7, 7, 1), (7, 7, -0.1), (0, 3, 0), (3, 0, 0), (1, 1, 0.2)])
def test_an_impossible_grid_is_refused(rows, columns, holes):
    with pytest.raises(ValueError, match="grid"):
        net.grid(rows, columns, holes)


def test_the_share_of_empty_cells_in_the_table_is_the_documented_one():
    empty = [1 - len(net.grid(7, 7, 0.2, s)[1]) / 49 for s in range(51000, 51060)]
    assert np.mean(empty) == pytest.approx(0.18, abs=0.005) and (min(empty), max(empty)) == pytest.approx((0.10, 0.29), abs=0.005)


@pytest.mark.parametrize(
    "options, message",
    [
        (dict(reserve=1), "reserve"),
        (dict(reserve=-0.1), "reserve"),
        (dict(lost_meetings=1.1), "shares"),
        (dict(one_sided=-0.1), "shares"),
        (dict(lost_meetings=0.6, one_sided=0.6), "shares"),
        (dict(burst=-1), "burst"),
        (dict(burst=5, lost_meetings=0.2, one_sided=0.1), "cannot be combined"),
    ],
)
def test_meaningless_options_are_refused(options, message):
    links, _ = net.grid(2, 2)
    with pytest.raises(ValueError, match=message):
        net.simulate(np.full(4, 0.09), np.zeros(4), links, method="mirror", T=10, **options)


def test_turned_loops_meet_at_the_same_places():
    """Two robots at given places on their loops are in range or not, whichever way they are about to drive."""
    links, colour = net.grid(2, 2)
    place = np.random.default_rng(0).random((400, 4))
    rest = np.ones(4), np.ones(4), np.ones(4)  # speeds and limits play no part here
    ways = [net.turned(links, p, colour) for p in place]
    straight = replay(place, 1, links, *rest)[0]
    other_way = replay(np.array([phase for _, phase in ways]), 1, ways[0][0], *rest)[0]
    assert np.allclose(straight, other_way) and straight.min() < 60
    back_links, back_phase = net.turned(*ways[0], colour)
    assert back_links == links and np.allclose(back_phase, place[0])


def test_mirror_robots_need_links_for_robots_that_all_turn_counter_clockwise():
    links, colour = net.grid(2, 2)
    turned_links, phase = net.turned(links, np.zeros(4), colour)
    with pytest.raises(ValueError, match="counter-clockwise"):
        net.simulate(np.full(4, 0.09), phase, turned_links, method="mirror")


# ---- what the rule does
@pytest.mark.parametrize("side, teams", [(4, 40), (7, 15), (11, 3)])
def test_every_team_finds_the_alternating_pattern(side, teams):
    peak, _ = ages(side, range(700, 700 + teams), MIRROR, laps=200, judge_from=120)
    assert np.abs(peak - pattern_peak(side)).max() < 0.1


def test_neighbours_end_as_mirror_images_turning_opposite_ways():
    r = run_on_grid(5, 5, 1, MIRROR, 150, 100, record_every=1)
    links, colour = net.grid(5, 5)
    place, velocity = r.phase_t[-1], r.phase_t[-1] - r.phase_t[-2]
    way = np.sign(velocity)
    assert r.agreed and (way * way[0] == np.where(colour == colour[0], 1, -1)).all()
    off = [wrap(place[a] + place[b] - phase_a - phase_b) for a, b, phase_a, phase_b, _ in links]
    assert np.abs(off).max() < 0.01


def wrap(x):
    return x - np.round(x)


def test_a_second_program_finds_the_same_ages_in_the_recorded_positions():
    r = run_on_grid(4, 4, 2, MIRROR, 150, 100, record_every=1, noise=0.02)
    links, _ = net.grid(4, 4)
    preferred, _ = net.random_chain(2, 16)
    age, _, fastest, _ = replay(r.phase_t, 0.05, links, preferred, 0.5 * preferred, np.full(16, preferred.max()))
    judged = int(100 * r.lap / 0.05)
    assert abs(age[judged:].max() / r.lap - r.staleness_peak / r.lap) < 0.12 and abs(age[judged:].mean() - r.staleness) / r.lap < 0.02
    assert fastest <= 1 + 1e-6 and np.diff(r.phase_t, axis=0).min() / 0.05 >= -preferred.max() * (1 + 1e-6)


def test_told_directions_need_no_u_turn_and_untold_ones_do():
    told, untold = (run_on_grid(7, 7, 5, m, 200, 120, noise=0.02) for m in (TOLD, MIRROR))
    assert told.u_turns == 0 < untold.u_turns
    assert told.staleness_peak == pytest.approx(untold.staleness_peak, rel=0.03)


def test_parts_of_a_team_that_never_meet_do_not_agree():
    dead = [(0, net.LOST, k, 0, 0) for k in (4, 5)]
    r = run_on_grid(1, 10, 3, MIRROR, 100, 60, dead)
    assert not r.agreed and r.staleness_peak / r.lap < 10  # each part is judged by itself and has long been informed


def test_a_robot_that_returns_with_its_memory_finds_its_place():
    r = run_on_grid(4, 4, 4, MIRROR, 200, 150, [(100, net.LOST, 5, 0, 0), (110, net.RETURN, 5, 0.3, 1)], noise=0.02)
    assert r.agreed and r.staleness_peak / r.lap < pattern_peak(4) + 0.1


def test_a_new_fastest_wish_takes_the_team_along():
    links, _ = net.grid(4, 4)
    preferred, phase = net.random_chain(6, 16)
    faster = 1.2 * preferred.max()
    event = [(1500, net.NEW_PREFERENCE, 3, faster, 0)]
    r = net.simulate(preferred, phase, links, hi=np.full(16, faster), events=event, method="mirror", reserve=0.05, T=3000, measure_from=2200)
    assert r.agreed and r.staleness_peak * faster < pattern_peak(4) + 0.1


# ---- where it is weak
def test_the_reserve_must_be_about_twice_the_noise():
    teams = range(720, 728)
    little, enough = (np.median(ages(7, teams, MIRROR, noise=0.1, reserve=r)[0]) for r in (0.05, 0.2))
    assert little > 20 and enough < 9


def test_forty_percent_lost_meetings_take_the_lead_away():
    teams = range(740, 752)
    lead = lambda **o: np.median(ages(7, teams, ALIKE, **o)[0]) / np.median(ages(7, teams, MIRROR, **o)[0])
    assert lead() > 1.7 and lead(lost_meetings=0.4) < 1.15 and lead(lost_meetings=0.4, burst=3) < 1.05


def test_nothing_is_gained_on_a_row():
    teams = range(760, 770)
    assert np.median(ages(11, teams, MIRROR, rows=1)[0]) > 0.95 * np.median(ages(11, teams, TRIMMED, rows=1)[0])


def test_max_consensus_that_is_told_the_directions_ends_as_fresh_but_loses_teams():
    teams = range(780, 804)
    rival = ages(7, teams, TRIMMED_TOLD)[0]
    connected = rival < 20
    assert np.median(rival[connected]) < pattern_peak(7) + 0.1 and (~connected).sum() >= 2


def test_a_robot_at_half_speed_for_good_is_worked_around():
    before, _, _, end, _ = np.array([event_run(s, "half speed for good", MIRROR) for s in range(810, 818)]).T
    assert np.median(before) < 4 and 4 < np.median(end) < 7


def test_a_dead_robot_disturbs_the_mirror_rule_for_long_and_max_consensus_not_at_all():
    highest = lambda method: np.median([event_run(s, "dead for good", method)[2] for s in range(820, 830)])
    assert highest(MIRROR) > highest(TRIMMED)


@pytest.mark.parametrize("dead, peak", [(0, 3.5), (2, 3.8), (24, 4.3)])
def test_a_grid_without_one_robot_has_the_peak_that_a_team_reaches_after_its_loss(dead, peak):
    """A corner, a place on the rim, and the middle of 7 x 7: the robot is missing from the start, so nobody looks for it."""
    links, _ = net.grid(7, 7)
    number = lambda i: i - (i > dead)
    rest = [(number(a), number(b), *places) for a, b, *places in links if dead not in (a, b)]
    preferred, phase = net.random_chain(9, 48)
    lap = 1 / preferred.max()
    r = net.simulate(preferred, phase, rest, method="mirror", reserve=0.05, T=200 * lap, measure_from=150 * lap)
    assert r.staleness_peak / lap == pytest.approx(peak, abs=0.05)


def test_bursts_lose_the_share_they_should():
    """Two robots at equal speed meet every lap; count the meetings that take place."""
    meetings = lambda **o: net.simulate([0.09] * 2, [0, 0.5], net.chain(2), method="max", T=60000, measure_from=1, **o).meetings
    assert meetings(lost_meetings=0.4, burst=33) / meetings() == pytest.approx(0.6, abs=0.04)


# ---- the example
def test_the_plain_python_version_reaches_the_same_pattern():
    sys.path.insert(0, str(HERE / "examples"))
    import mirror_rule

    for seed in (20, 21):
        news, robots = mirror_rule.simulate(4, seed, laps=100)
        assert max(news[-400:]) == pytest.approx(pattern_peak(4), abs=0.05)
        turns = [r.turn for r in robots]
        assert all(turns[k] != turns[k + 1] for k in range(15) if k % 4 < 3)


def test_the_example_refuses_a_single_loop_with_a_clear_message():
    r = subprocess.run([sys.executable, str(HERE / "examples" / "mirror_rule.py"), "--side", "1"], capture_output=True, text=True)
    assert r.returncode == 2 and "at least 2 loops" in r.stderr


def test_the_rivals_are_the_ones_of_the_documentation():
    assert {MIRROR, TOLD, ALIKE, TRIMMED, TRIMMED_TOLD, "max-consensus", "max repaired"} <= set(GRID_METHODS)
