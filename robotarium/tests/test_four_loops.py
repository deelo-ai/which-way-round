"""python -m pytest robotarium/tests       needs numpy; the last two tests also the official simulator, and are skipped without it"""
import json
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import four_loops as fl

QUIET = dict(show=False, realtime=False, skip_init=True, log='')


class Plane:
    """Stands in for the arena: robots that do exactly what they are told, without start-up, collisions or errors."""

    TIME_STEP = 0.033

    def __init__(self, poses, options):
        self.x = poses.copy()

    def get_poses(self):
        return self.x.copy()

    def set_velocities(self, ids, u):
        self.u = u

    def step(self):
        v, w = self.u
        turn = self.x[2] + w * self.TIME_STEP / 2
        self.x = self.x + self.TIME_STEP * np.array([v * np.cos(turn), v * np.sin(turn), w])

    def debug(self):
        pass


@pytest.mark.parametrize('turn', [1, -1])
@pytest.mark.parametrize('steady', ['wheel', 'ground'])
def test_loop(turn, steady):
    circle = fl.Loop(0.2, -0.1, 0.3, 0.3, turn, steady)
    assert np.allclose(np.hypot(*(circle.xy - [0.2, -0.1]).T), 0.3, atol=1e-5)
    assert circle.rolled == pytest.approx(2 * np.pi * (0.3 + fl.AXLE / 2), rel=1e-5)
    ellipse = fl.Loop(0, 0, 0.32, 0.43, turn, steady)
    ahead = np.roll(ellipse.xy, -1, 0) - ellipse.xy
    away = (np.arctan2(ahead[:, 1], ahead[:, 0]) - ellipse.head + np.pi) % (2 * np.pi) - np.pi
    assert np.abs(away).max() < 0.01  # the heading points along the robot's own direction
    assert np.all(np.sign(ellipse.curve) == turn)
    assert ellipse.project(ellipse.xy[1234]) * ellipse.m == pytest.approx(1234)
    step = np.hypot(*ahead.T) * (1 + fl.AXLE / 2 * np.abs(ellipse.curve) if steady == 'wheel' else 1)
    assert step.max() / step.min() < 1.01


def test_news_age_by_hand():
    """Three robots in a row; 1 and 2 are together at steps 1 and 5, 2 and 3 at step 3."""
    xy = np.zeros((3, 2, 8))
    xy[:, 0] = np.array([0, 1, 2])[:, None]
    xy[0, 0, [1, 5]], xy[2, 0, 3] = 0.9, 1.1
    age, near, pairs = fl.news_age(xy, 1.0)
    assert pairs == [(0, 1), (0, 2), (1, 2)]
    # after step 3 robot 3 has news of robot 1 from step 1; robot 1 hears of robot 3 at step 5: news from step 3
    assert age.tolist() == [0, 1, 2, 3, 4, 4, 5, 6]


def test_maps_leave_room():
    for name, layout in fl.MAPS.items():
        gaps = fl.gaps(layout['loops'], layout['pairs'])
        assert min(gaps) > 0.2 and max(gaps) < 0.27, name
        assert all(layout['turn'][i] == -layout['turn'][j] for i, j in layout['pairs'])
    new = fl.redrawn(fl.MAPS['fig9']['loops'], fl.MAPS['fig9']['pairs'], 5)
    assert new != fl.MAPS['fig9']['loops'] and min(fl.gaps(new, fl.MAPS['fig9']['pairs'])) >= 0.185


def test_missing_places_are_named():
    with pytest.raises(SystemExit, match='no agreed places for the map "block" and the controller "point"'):
        fl.World(dict(fl.CONFIG, map='block', controller='point'))


def test_same_start_for_both_directions():
    same, turned = (fl.World(dict(fl.CONFIG, directions=d)) for d in ('same', 'turned'))
    (a, p), (b, q) = same.draw(4), turned.draw(4)
    assert np.array_equal(a, b) and np.allclose(same.poses(p)[:2], turned.poses(q)[:2], atol=1e-3)


def test_agreed_places_are_as_good_as_we_say():
    layout = fl.MAPS['fig9']
    for directions, turn, mean, peak in (('same', [1] * 4, 1.03, 1.18), ('turned', layout['turn'], 0.55, 0.85)):
        search = fl.PlaceSearch(layout['loops'], layout['pairs'], turn, fl.RANGE)
        places = np.round(np.array(layout['places']['path'][directions]) * search.ticks).astype(int)
        assert search.ages(places[None])[0] == pytest.approx([mean, peak], abs=0.02)


def test_rule_reaches_the_fastest_rate_and_the_places():
    world = fl.World(dict(fl.CONFIG))
    pref, phase = world.draw(1)
    for method in ('kept', 'given', 'published'):
        rule = fl.Rule(world, method, pref, phase, world.place)
        for k in range(20000):
            if method != 'given':
                rule.meet(np.arange(4) == k // 50 % 4)
            rule.step(0.033)
        assert np.allclose(rule.rate, pref.max())
        if method != 'published':
            off = rule.ref - rule.ref[0] - world.place + world.place[0]
            assert np.abs(off - np.round(off)).max() < 1e-6 and np.abs(rule.shift).max() < 1e-9


@pytest.mark.parametrize('controller', ['path', 'point'])
def test_turning_two_robots_round_without_the_simulator(controller):
    got = {
        d: fl.run(Plane, **QUIET, controller=controller, directions=d, seed=2, disturb=1, barrier='none', duration=150.0) for d in ('same', 'turned')
    }
    assert got['turned']['mean'] < 0.6 * got['same']['mean'] and got['turned']['peak'] < 0.8 * got['same']['peak']
    assert got['turned']['deviation'] == pytest.approx(got['same']['deviation'], rel=0.02)
    for a in got.values():
        assert not a['cut'] and a['nearest_centres'] > 0.19 and a['beside_loop'] < 0.05 and a['fastest_wheel'] < 0.2


def test_table_belongs_to_this_study():
    import csv

    if not os.path.exists(fl.TABLE):
        pytest.skip('no four_loops.csv')
    with open(fl.TABLE, newline='') as f:
        rows = {(r['part'], int(r['run'])): r for r in csv.DictReader(f)}
    jobs = {(part, k): o for part, options in fl.jobs().items() for k, o in enumerate(options)}
    assert rows.keys() == jobs.keys()
    for key, options in jobs.items():
        for name, value in dict(dict(fl.CONFIG, skip_init=True), **options).items():
            if name in rows[key]:
                kind = type(value)
                assert rows[key][name] == str(value) if kind in (bool, str) else kind(float(rows[key][name])) == value


def test_official_simulator_repeats_the_table():
    pytest.importorskip('rps')
    import csv

    with open(fl.TABLE, newline='') as f:
        row = next(r for r in csv.DictReader(f) if r['part'] == 'main' and r['seed'] == '0' and r['disturb'] == '1' and r['directions'] == 'turned')
    a = fl.run(**QUIET, seed=0, disturb=1)
    assert [a['mean'], a['peak'], a['deviation']] == pytest.approx([float(row[k]) for k in ('mean', 'peak', 'deviation')], abs=0.01)
    assert a['too_close'] == a['outside'] == a['wheels_too_fast'] == a['barrier_steps'] == 0


def test_log(tmp_path):
    pytest.importorskip('rps')
    path = str(tmp_path / 'log')
    a = fl.run(**dict(QUIET, log=path), duration=20.0)
    saved = np.load(path + '.npz')
    assert saved['poses'].shape == (3, 4, 606) and saved['turn'].tolist() == [1, -1, 1, -1]
    with open(path + '.json') as f:
        assert json.load(f) == a
