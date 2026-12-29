"""python -m pytest robotarium/tests       needs numpy; the last test also the official simulator, and is skipped without it"""
import csv
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import two_loops as tl
from test_four_loops import Plane


@pytest.mark.parametrize('turn', [1, -1])
def test_loop(turn):
    square = tl.Loop(tl.SIDE * tl.SQUARE, turn)
    assert square.span == pytest.approx(4 * (tl.SIDE - 2 * tl.ROUND) + 2 * np.pi * (tl.ROUND + tl.AXLE / 2), rel=1e-3)
    assert np.abs(square.xy - tl.SIDE * np.array([tl.LEFT, 0])).max() == pytest.approx(tl.SIDE / 2, abs=1e-9)
    ahead = np.roll(square.xy, -1, 0) - square.xy
    away = (np.arctan2(ahead[:, 1], ahead[:, 0]) - square.head + np.pi) % (2 * np.pi) - np.pi
    assert np.abs(away).max() < 0.01  # the heading points along the robot's own direction
    assert set(np.sign(square.curve)) == {0, turn}
    assert square.project(square.xy[1234]) * square.m == pytest.approx(1234)


def test_places():
    (_, *same), (_, *turned) = (tl.agreed_places(tl.loops(d)) for d in ('same', 'turned'))
    assert same == pytest.approx([0.91, 0.41, 0.171], abs=0.006) and turned == pytest.approx([0.64, 0.23, 0.175], abs=0.006)


def test_news_age_by_hand():
    poses = np.zeros((3, 2, 6))
    poses[0, 1] = [1, 0.3, 1, 1, 0.3, 1]
    assert tl.news_age(poses, 2.0).tolist() == [0, 0, 2, 4, 0, 2]


def test_turning_one_robot_round_without_the_simulator():
    same, turned = (
        tl.run(Plane, lambda: lambda u, x: u, **tl.QUIET, directions=d, seed=2, disturb=1, duration=200.0) for d in ('same', 'turned')
    )
    assert [same['peak'], same['mean']] == pytest.approx([0.905, 0.41], abs=0.015)
    assert [turned['peak'], turned['mean']] == pytest.approx([0.64, 0.225], abs=0.015)
    assert turned['deviation'] == pytest.approx(same['deviation'], rel=0.02)
    assert min(same['nearest_centres'], turned['nearest_centres']) > 0.155 and max(same['fastest_wheel'], turned['fastest_wheel']) < 0.2


def test_official_simulator_repeats_the_table():
    pytest.importorskip('rps')
    with open(tl.TABLE, newline='') as f:
        row = next(r for r in csv.DictReader(f) if (r['start'], r['seed'], r['directions']) == ('places', '0', 'turned'))
    a = tl.quiet_run(seed=0, disturb=1)
    assert [a['mean'], a['peak'], a['deviation']] == pytest.approx([float(row[k]) for k in ('mean', 'peak', 'deviation')], abs=0.01)
    assert a['too_close'] == a['outside'] == a['wheels_too_fast'] == a['certificate_steps'] == 0
