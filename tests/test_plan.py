"""The one call: targets met, limits kept, honest recommendation; optimiser; files; command line."""
import json
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
import pytest
from expresswaves import Robot, Team, Timetable, check, floor, frontier, plan
from expresswaves import _native, waves
from expresswaves.polish import polish, value
from expresswaves.search import anneal, find_waves, two_tree_plans
from worlds import circle_chain, random_path, random_team, speeds

ROOT = Path(__file__).resolve().parent.parent
native = pytest.mark.skipif(not _native.available(), reason="no C++ core")


def holds(p, staleness=None, deviation=None, judge="peak"):
    """Everything a plan promises, verified by the checker, for both options it contains."""
    assert p.report.ok, p.report
    for o in (p.waves, p.slowed):
        if o is None:
            continue
        rep = check(o.timetable)
        assert rep.ok, rep
        assert rep.peak <= o.peak * (1 + 1e-6)
        assert rep.deviation == pytest.approx(o.deviation, rel=1e-5, abs=1e-9)
        assert rep.peak >= p.floor.peak * (1 - 1e-6)
        if staleness:
            assert getattr(rep, judge) <= staleness * (1 + 1e-6)
        if deviation:
            assert rep.deviation <= deviation * (1 + 1e-6)
    options = [o for o in (p.waves, p.slowed) if o]
    if staleness:
        assert p.deviation <= min(o.deviation for o in options) * (1 + 2e-3)
    if p.lower_bound and staleness and judge == "peak":
        assert p.deviation >= p.lower_bound.value * (1 - 1e-9)


@pytest.mark.parametrize("seed", range(16))
def test_random_trees_and_graphs(seed):
    r = np.random.default_rng(seed)
    n = int(r.integers(3, 11))
    kind = ["chain", "random", "star", "graph"][seed % 4]
    edges = None
    if kind == "graph":
        edges = sorted({(int(r.integers(0, i)), i) for i in range(1, n)} | {tuple(sorted(map(int, r.choice(n, 2, replace=False)))) for _ in range(3)})
    t = random_team(r, n, kind, width=float(r.choice([0, 0.7])), own_limits=bool(seed % 3 == 0), edges=edges)
    for factor in (1.7, 2.5):
        S = floor(t).peak * factor
        try:
            p = plan(t, staleness=S, effort=0.4, seed=seed)
        except ValueError:
            assert factor < 2 or t.wmax.max() > 1.2 * t.wmax.min()
            continue
        holds(p, S)
    D = 0.4 * np.abs(t.pref.max() - t.pref).sum()
    if D > 0:
        holds(plan(t, deviation=D, effort=0.4, seed=seed), deviation=D)


@pytest.mark.parametrize("seed", range(6))
def test_random_worlds_in_the_plane(seed):
    """Random circles, Lissajous curves and polylines near each other, speeds in distance per time, own limits."""
    r = np.random.default_rng(100 + seed)
    while True:
        n = int(r.integers(3, 7))
        robots = []
        for i in range(n):
            f = random_path(r, 0.4)
            top = r.uniform(0.6, 1)
            f = {**f.spec}
            if f["kind"] == "polyline":
                f["points"] = (np.array(f["points"]) + [1.6 * i, 0]).tolist()
            else:
                f["x"] += 1.6 * i
            from expresswaves.paths import from_spec
            robots.append(Robot(from_spec(f), top * r.uniform(0.3, 1), 0.1, top, unit="distance"))
        try:
            t = Team.from_robots(robots, 0.3)
            break
        except ValueError:                                         # not connected, or too fast on a curve: draw again
            pass
    S = floor(t).peak * 6                                          # own limits: transit alone can be far above the floor
    p = plan(t, staleness=S, effort=0.4)
    holds(p, S)
    speed = [np.diff(a) / np.diff(b) for a, b in zip(p.timetable.laps, p.timetable.times)]
    for i, rob in enumerate(robots):                               # metres per second along the true path
        assert speed[i].max() * rob.path.fastest <= rob.maximum * (1 + 1e-6)
        assert t.pref[i] * rob.path.length == pytest.approx(rob.preferred)          # the mean over a lap


def test_equal_lap_counts_are_never_called_waves():
    t = circle_chain(8)
    seen = set()
    for factor in (1.05, 1.1, 1.5, 2.0):
        p = plan(t, times_consensus=factor, effort=0.7)
        rates = p.timetable.lap_rates()
        assert (p.recommendation == "waves") == (np.ptp(rates) > 1e-9)
        seen.add(p.recommendation)
    assert "waves" in seen


def test_two_routes_beat_one_tree():
    """Two chains side by side, one quick from left to right, the other from right to left: news should go out on one
    and come back on the other.  With 3 inner robots each a single relay tree needs 4.5 laps plus the period."""
    n, edges = 8, []
    for inner, x in ((range(1, 4), 0.1), (range(4, 7), 0.9)):
        row = [0, *inner, n - 1]
        for a, b in zip(row, row[1:]):
            edges.append((a, b, (0.02 if x > 0.5 else 0.0) if a == 0 else x, (0.02 if x > 0.5 else 0.0) if b == n - 1 else 0.0))
    w = np.linspace(0.4, 1, n)
    t = Team(w, edges, 0.1 * w, 1.0)
    p = plan(t, staleness=4.5, effort=1.5)
    assert p.waves is not None and p.report.ok and p.report.peak <= 4.5 * (1 + 1e-6)


def test_mean_target():
    t = circle_chain(9)
    p = plan(t, times_floor=1.9, judge="mean", effort=1)
    holds(p, p.target["staleness"], judge="mean")


def test_exact_rates_mode():
    w = speeds(4, 12)
    t = Team.chain(w, minimum=0.3 * w)
    p = plan(t, exact_rates=True)
    assert p.recommendation == "exact lap rates" and p.report.ok and p.report.peak <= p.peak * (1 + 1e-9)
    laps = p.timetable.unroll(0, 400 * p.timetable.period)
    for i, (a, q) in enumerate(laps):
        assert (q[-1] - q[0]) / (a[-1] - a[0]) == pytest.approx(w[i], rel=0.01)
    q = plan(t, exact_rates=True, staleness=2 * p.peak)
    assert q.deviation <= p.deviation and q.peak <= 2 * p.peak * (1 + 1e-9)


def test_impossible_and_wrong_requests():
    t = Team.chain(speeds(0, 6), minimum=0.1)
    for bad in (dict(staleness=2.9), dict(), dict(staleness=5, deviation=1), dict(staleness=5, judge="median")):
        with pytest.raises(ValueError):
            plan(t, **bad)
    with pytest.raises(ValueError):
        Team.chain([1, 1, 1], minimum=0)                           # robots never stop
    with pytest.raises(ValueError):
        Team([1, 1, 1], [(0, 1, 0, 0)])                            # not connected
    with pytest.raises(ValueError):
        Team([1, 1], [(0, 1, 0, 0), (1, 0, 0.5, 0.5)])             # one pair twice


@native
def test_better_than_plain_waves_and_reference_values():
    """Eleven robots, 3 s: at least as good as the plain waves, within 10% of the best values known from long searches."""
    known = {(0, 4): 1.3394, (0, 6): 0.8749, (1, 4): 1.5842}
    for (seed, K), ref in known.items():
        t = Team.chain(speeds(seed, 11), minimum=1e-6 * speeds(seed, 11))
        plain = min(waves.wave(t, K, 1.0, 0, 1, g).deviation() for g in range(K))
        q = find_waves(t, S=4.5 + K, seconds=3)
        assert q.best[0] <= plain * (1 + 1e-9) and q.best[0] <= 1.1 * ref
        rep = check(q.best[3].timetable())
        assert rep.ok and rep.peak <= (4.5 + K) * (1 + 1e-6)


@native
def test_core_program_matches_plain_evaluation():
    """The tree program, the annealer and the linear program only return plans whose numbers the evaluator confirms."""
    from expresswaves.search import TreeProgram
    r = np.random.default_rng(3)
    for seed in range(12):
        t = random_team(r, int(r.integers(4, 12)), ["chain", "random", "star"][seed % 3], width=0.6 * (seed % 2), own_limits=seed % 4 == 0)
        h = t.leaves()[0]
        m = TreeProgram(t, h).solve(float(r.uniform(8, 14)), 0.3)
        assert m is not None and np.isfinite(m.deviation()) and check(m.timetable()).ok
        S = m.staleness()["peak"] * 1.05
        better = polish(m, S=S)
        assert better[1] <= m.deviation() + 1e-9 and value(better[0], S)[0] == pytest.approx(better[1])
        a = anneal(better[0], S=S, iters=3000, seed=seed)
        fixed = polish(a, S=S)
        assert fixed is None or check(fixed[0].timetable()).ok


def test_two_trees_are_legal_plans_after_polish():
    r = np.random.default_rng(0)
    done = 0
    t = random_team(r, 7, edges=[(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (0, 6), (1, 5)])
    for s, m in two_tree_plans(t, np.arange(3.0, 9.0)):
        out = polish(m, S=1.3 * s)
        if out:
            done += 1
            assert check(out[0].timetable()).ok
    assert done


def test_frontier_never_goes_up():
    t = circle_chain(7)
    rows = frontier(t, points=5, effort=0.3)
    best = [min(q.slowed, q.waves) for q in rows]
    assert len(rows) >= 4 and all(b <= a * (1 + 1e-6) for a, b in zip(best, best[1:]))


def test_large_chains():
    w = speeds(0, 1000)
    t = Team.chain(w, minimum=0.1 * w)
    p = plan(t, times_floor=1.02, effort="fast")
    assert p.recommendation == "waves" and p.report.ok and p.report.peak <= 510 * (1 + 1e-9)
    w = speeds(0, 20000)
    t = Team.chain(w, minimum=0.1 * w)
    p = plan(t, times_floor=1.01)
    assert p.recommendation == "waves" and p.peak <= 10100 * (1 + 1e-9)
    assert p.deviation >= p.lower_bound.value
    # the closed form for huge chains agrees with the evaluator on a size where both run
    from expresswaves.plan import _long_chain
    t = Team.chain(speeds(1, 200), minimum=0.1 * speeds(1, 200), offsets=np.random.default_rng(1).uniform(0.2, 0.8, 200))
    o = _long_chain(t, 1.1 * floor(t).peak, None, "peak")
    assert check(o.timetable).peak <= o.peak * (1 + 1e-9)


def test_files(tmp_path):
    t = circle_chain(5)
    p = plan(t, times_floor=2.2, effort=0.3)
    p.timetable.save(tmp_path / "a.json")
    back = Timetable.from_dict(t, json.loads((tmp_path / "a.json").read_text()))
    assert check(back).peak == pytest.approx(p.report.peak)
    p.timetable.save(tmp_path / "a.csv")
    assert (tmp_path / "a.csv").read_text().startswith("robot,direction,time,laps\n0,1,")


TEAM = dict(time_unit="s", speed_unit="distance", radius=0.3, robots=[
    dict(name="a", path=dict(kind="circle", x=0, y=0, radius=1), preferred=0.5, minimum=0.1, maximum=1.0),
    dict(name="b", path=dict(kind="polyline", points=[[1.1, -1], [3, -1], [3, 1], [1.1, 1]]), preferred=0.8, minimum=0.1, maximum=1.0),
    dict(name="c", path=dict(kind="lissajous", x=4.2, y=0, width=1, height=1, a=1, b=1), preferred=0.9, minimum=0.1, maximum=1.0)])


def test_command_line(tmp_path):
    (tmp_path / "team.json").write_text(json.dumps(TEAM))
    run = lambda *a: subprocess.run([sys.executable, "-m", "expresswaves", *a], capture_output=True, text=True, cwd=tmp_path, env={**os.environ, "PYTHONPATH": str(ROOT)})
    q = run("plan", "team.json", "--times-floor", "2", "--effort", "0.5", "--out", "plan.json")
    assert q.returncode == 0 and "RECOMMENDED" in q.stdout, q.stderr
    q = run("check", "team.json", "plan.json")
    assert q.returncode == 0 and "all rules kept" in q.stdout
    q = run("regions", "team.json", "--out", "regions.json")
    assert q.returncode == 0 and "a - b" in q.stdout
    q = run("frontier", "team.json", "--points", "3", "--effort", "fast", "--csv", "f.csv")
    assert q.returncode == 0 and (tmp_path / "f.csv").exists()
    q = run("plan", "team.json", "--staleness", "0.01")
    assert q.returncode == 2 and "impossible" in q.stderr


def test_works_without_compiler(tmp_path):
    code = ("import numpy as np; from expresswaves import Team, plan, _native; assert not _native.available(); w = np.array([.4, .9, .5, 1, .7, .6]);"
            "p = plan(Team.chain(w, minimum=.05), times_floor=2.2); assert p.report.ok and p.recommendation == 'waves'; print(p.deviation)")
    q = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT), "EXPRESSWAVES_NO_NATIVE": "1"})
    assert q.returncode == 0, q.stderr


def test_examples_build_valid_teams():
    sys.path.insert(0, str(ROOT / "examples"))
    import chain11
    import patrol_map
    import tree
    for t, S in ((chain11.team(), 2.2), (tree.team(), 1.8), (patrol_map.team(), 5.5)):
        p = plan(t, times_floor=S, effort=0.5)
        holds(p, p.target["staleness"])
