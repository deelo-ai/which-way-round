"""Regression tests: each of these cases once went wrong, in an independent test of the package or in the checking of the proofs."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
import pytest
from expresswaves import Contact, Robot, Team, Timetable, check, circle, deviation_bound, floor, frontier, plan
from expresswaves import _native, bounds, waves
from expresswaves.cli import main
from expresswaves.paths import Path as Loop, from_spec, lissajous, polyline
from expresswaves.plan import _normal, _prepare
from expresswaves.search import find_waves
from worlds import circle_chain

native = pytest.mark.skipif(not _native.available(), reason="no C++ core")


# ---- lower bounds on deviation ----------------------------------------------------------------------------------------
def chain_with_coincident_contacts(r):
    n = int(r.integers(3, 7))
    x = np.where(r.random(n) < 0.4, 0.0, r.uniform(0.05, 0.95, n))
    x[int(r.integers(1, n - 1))] = 0.0                             # at least one inner robot meets both neighbours at one phase
    w = np.r_[1.0, r.uniform(0.3, 0.9, n - 1)]
    return Team.chain(w, minimum=0.05, maximum=1.0, offsets=x)


def test_no_optimality_claim_when_two_contacts_coincide():
    """S4 needs the two contacts of every inner robot at different phases: news passes a robot with coincident contacts at once.
    S3 then has to count such a robot as distance 0 in both directions."""
    t = Team.chain([1, 0.35, 0.5, 0.4, 0.45], minimum=0.05, maximum=1, offsets=[0, 0, 0.9, 0.6, 0])
    for S in (2.775, 3.0, 3.225, 3.45):
        p = plan(t, staleness=S, effort=1)
        assert "proved" not in p.reason
        assert p.lower_bound is None or (p.lower_bound.source.startswith("S3") and p.lower_bound.value <= p.deviation * (1 + 1e-9))
    if _native.available():
        assert plan(t, staleness=3.0, effort=2).deviation < 1.6    # the 'proved optimum' used to be 1.8
    t = Team.chain([1, 0.4, 0.7], minimum=0.05, offsets=0.0)
    assert deviation_bound(t, 1.2) is None


@native
@pytest.mark.parametrize("seed", range(16))
def test_search_never_beats_a_printed_bound(seed):
    """The search against the bound on chains with some coincident contacts (even seeds) and with distinct ones (odd seeds)."""
    r = np.random.default_rng(seed)
    if seed % 2 == 0:
        t = chain_with_coincident_contacts(r)
    else:
        n = int(r.integers(3, 7))
        t = Team.chain(np.r_[1.0, r.uniform(0.3, 0.9, n - 1)], minimum=0.05, maximum=1.0, offsets=r.uniform(0.05, 0.95, n))
    low = floor(t).peak
    for extra in (0.3, 0.9, 2.0):
        b = deviation_bound(t, low + extra)
        assert seed % 2 or b is None or b.source.startswith("S3")
        q = find_waves(t, S=low + extra, seconds=0.4, seed=seed, start=[waves.common_speed(t).meetings(1.0)])
        if b is not None and q.best:
            assert q.best[0] >= b.value * (1 - 1e-7)


def test_coincident_contacts_in_a_tree():
    """A star whose centre meets two arms at one phase."""
    w = [0.6, 1.0, 0.5, 0.4]
    t = Team(w, [(0, 1, 0.0, 0), (0, 2, 0.0, 0), (0, 3, 0.5, 0)], minimum=0.05, maximum=1.0)
    b = deviation_bound(t, 2.1)
    assert b is None or b.value <= np.abs(1.0 - np.array(w)).sum()
    for f in (1.1, 1.5):
        p = plan(t, times_floor=f, effort=0.5)
        assert p.lower_bound is None or p.deviation >= p.lower_bound.value * (1 - 1e-9)


def test_closed_form_of_s3_equals_the_scan():
    """Slack divided optimally among the robots: the closed form against 4000 values of the gap between two journeys."""
    r = np.random.default_rng(0)
    for _ in range(50):
        n = int(r.integers(1, 30))
        d, P = r.uniform(0.05, 1, n), r.uniform(1, 2, n)
        w = r.uniform(0.1, 1, n) / P
        D = float(r.uniform(0.2, 8))

        def least_excess(slack):
            total = 0.0
            for i in np.argsort(-w):
                e = d[i] * (1 - w[i] * P[i])
                use = min(slack, e / w[i])
                total, slack = total + e - w[i] * use, slack - use
            return total
        g = np.linspace(D / 4000, D, 4000)
        scan = min(least_excess(D - q) / q for q in g)
        value = bounds._least_rate(d, w, P, D)
        assert value <= scan + 1e-12 and value == pytest.approx(scan, rel=0.02, abs=1e-6)


def test_s3_is_attained_by_some_teams():
    """27 robots, K = 5, inner preferences 1/4, 1, 1/2, 1, 1/4 repeated: plain waves cost exactly the proved minimum, so the bound is sharp."""
    n = 27
    w = np.r_[0.2, np.tile([0.25, 1, 0.5, 1, 0.25], 5), 0.2]
    t = Team.chain(w, minimum=0.01, maximum=1.0)
    m = waves.wave(t, 5, 1.0, 0, 1)
    assert m.staleness()["peak"] == pytest.approx(n / 2 + 4)
    assert m.deviation() == pytest.approx(deviation_bound(t, n / 2 + 4).value)
    assert check(m.timetable()).ok


def test_equal_speed_limit_needs_narrow_regions():
    """S5a is false for regions that reach one lap or more across the diagonal: here two robots meet twice per lap."""
    V = np.array([[0.045, 0.945], [0.945, 0.045], [0.955, 0.055], [0.055, 0.955]])
    t = Team([1.0, 1.0], [Contact(0, 1, [V])], minimum=0.5)
    assert bounds.common_speed_limit(t) is None
    exactly_one = Contact(0, 1, [[[0.5, 0], [0.6, 0.1], [0.1, 0.6], [0, 0.5]]])
    assert bounds.common_speed_limit(Team([1.0, 1.0], [exactly_one], minimum=0.5)) is None
    assert waves.common_speed(t).laps < 0.6                        # the printed limit would have been .99
    assert bounds.common_speed_limit(circle_chain(6)) is not None


# ---- the slowed common speed has to be as good as it can be --------------------------------------------------------------
def grid(columns, rows, step=2.05, radius=1.0, reach=0.25, seed=0):
    r = np.random.default_rng(seed)
    return Team.from_robots([Robot(circle(step * (i % columns), step * (i // columns), radius), v, 0.1, 1.5)
                             for i, v in enumerate(r.uniform(0.4, 1.5, columns * rows))], reach)


def irregular_grid():
    r = np.random.default_rng(3)
    at = [(1.7 * (i % 3) + r.uniform(-.1, .1), 1.7 * (i // 3) + r.uniform(-.1, .1)) for i in range(8)]
    return Team.from_robots([Robot(circle(x, y, 0.9), v, 0.1, 1.5) for (x, y), v in zip(at, r.uniform(0.4, 1.5, 8))], 0.3)


@native
def test_common_speed_is_optimised_for_the_judged_staleness():
    t = irregular_grid()
    peak, mean = (_prepare(_normal(t)[0], 2.0, j)[1] for j in ("peak", "mean"))
    assert peak.laps <= 1.86 and mean.mean_laps <= 1.50            # best phases known: a mean of 1.493 laps; before the repair the package stopped at 1.596
    p = plan(t, times_consensus=1.1, judge="mean", effort=2)
    v = max(1.493 * t.pref.max() / (1.1 * 1.493), np.median(t.pref))
    assert p.slowed.deviation <= np.abs(v - t.pref).sum() * 1.005
    rep = check(p.slowed.timetable)
    assert rep.ok and rep.mean <= p.slowed.mean * (1 + 1e-6)


@native
def test_common_speed_is_optimised_on_large_graphs():
    """81 circles: the search for one common speed once stopped at 8.352 laps; an independent climb of 25 s reached 8.098."""
    t = grid(9, 9, seed=9)
    C = _prepare(_normal(t)[0], 4.0, "peak")[1]
    assert C.laps <= 8.098 * 1.01
    assert check(C.timetable(1.0)).peak <= C.laps * (1 + 1e-6)


def test_common_speed_prefers_the_fresher_of_two_equal_costs():
    """With an even number of robots all speeds between the two middle preferences cost the same."""
    t = Team.chain([0.4, 0.6, 0.8, 1.0], minimum=0.05)
    p = plan(t, staleness=20.0, effort="fast")
    assert p.slowed.timetable.info["speed"] == pytest.approx(0.8)
    assert p.slowed.deviation == pytest.approx(np.abs(0.7 - t.pref).sum())


# ---- very small and uneven teams -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("directions", ["given", "free"])
@pytest.mark.parametrize("team", [
    lambda **k: Team.chain([1.0, 0.5], **k),
    lambda **k: Team.from_robots([Robot(circle(2.02 * i, 0, 1), w, 0.2, 1.2) for i, w in enumerate((1.0, 0.6))], 0.25, late=0.01, **k)], ids=["points", "circles"])
def test_team_of_two(team, directions):
    t = team(directions=directions)
    for target in (dict(times_consensus=1.3), dict(times_consensus=2.2), dict(times_consensus=1.3, judge="mean"), dict(times_consensus=2.2, judge="mean"),
                   dict(deviation=0.2), dict(deviation=0.2, judge="mean")):
        p = plan(t, effort=0.3, **target)
        assert p.report.ok
        if "staleness" in p.target:
            assert getattr(p.report, p.judge) <= p.target["staleness"] * (1 + 1e-6)
        else:
            assert p.deviation <= 0.2 * (1 + 1e-6)


@native
@pytest.mark.parametrize("top, factor, most", [((3.0, 3.0, 3.0, 1.0), 1.3, 0.9), ((4.0, 4.0, 1.0, 4.0, 4.0), 1.3, None), ((2.0, 1.0, 2.0, 2.0), 1.1, None)])
def test_one_slow_robot(top, factor, most):
    """The whole row can go no faster together than its slowest robot, so waves are needed for targets far below any common speed."""
    t = Team.from_robots([Robot(circle(2.02 * i, 0, 1), 0.6 * v, 0.2, v) for i, v in enumerate(top)], 0.25)
    try:
        p = plan(t, times_floor=factor, effort=1)
    except ValueError as err:                                      # no plan is an honest answer where none is known
        assert most is None and "no plan found" in str(err)
    else:
        assert p.recommendation == "waves" and p.slowed is None and p.report.ok and p.report.peak <= p.target["staleness"] * (1 + 1e-6)
        assert most is None or p.deviation < most


# ---- time units ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("unit", [1e-3, 1e3, 1e7])
def test_results_do_not_depend_on_the_time_unit(unit, tmp_path):
    w = np.array([.7, 1.3, .5, .9, 1.5, .6, 1.1, .8, 1.4, .4, 1.])
    a, b = (Team.from_robots([Robot(circle(2.0 * i, 0, 1), v * k, .4 * k, 1.5 * k) for i, v in enumerate(w)], 0.25) for k in (1.0, unit))
    for kw in (dict(times_consensus=1.3), dict(times_floor=2.0, judge="mean"), dict(times_consensus=1.6)):
        p, q = plan(a, effort="fast", **kw), plan(b, effort="fast", **kw)
        assert p.recommendation == q.recommendation and q.report.ok
        assert q.deviation / unit == pytest.approx(p.deviation, rel=1e-3)
        assert q.peak * unit == pytest.approx(p.peak, rel=1e-3)
        assert q.floor.peak * unit == pytest.approx(p.floor.peak, rel=1e-6)
        q.timetable.save(tmp_path / "plan.json")                   # times used to be rounded to nine decimals of the user's unit
        back = check(Timetable.from_dict(b, json.loads((tmp_path / "plan.json").read_text())))
        assert back.ok and back.peak == pytest.approx(q.report.peak, rel=1e-6)


# ---- contacts without a usable patch, and wrong input ----------------------------------------------------------------------
@pytest.mark.parametrize("n,beyond", [(5, 1e-3), (6, 1e-3), (5, 2e-3)])
def test_loops_just_out_of_range(n, beyond):
    """A ring of circles with one gap a hair beyond the radio range: that contact keeps an outer hull but has no patch."""
    a = 2.1 / (2 * np.sin(np.pi / n)) * np.exp(2j * np.pi * np.arange(n) / n)
    a[-1] += (a[-1] - a[0]) / abs(a[-1] - a[0]) * (0.15 + beyond)
    t = Team.from_robots([Robot(circle(z.real, z.imag, 1), v, 0.05, 1.0) for z, v in zip(a, np.linspace(0.5, 1, n))], 0.25)
    assert any(not c.patches and c.outer for c in t.contacts)
    for f in (3, 4):
        p = plan(t, times_floor=f, effort=0.4)
        assert p.report.ok and p.report.peak <= p.peak * (1 + 1e-6)
    p = plan(t, deviation=0.5, effort=0.3)
    assert p.report.ok


@pytest.mark.parametrize("where", [0, 1, 2])
def test_empty_contact_anywhere_in_the_list(where):
    box = np.array([[-0.1, 0.2], [0.1, 0.2], [0.1, 0.4], [-0.1, 0.4]])
    con = [Contact(0, 1, [box]), Contact(1, 2, [box + [0.5, 0]])]
    con.insert(where, Contact(0, 2, [], outer=[box + 0.4]))
    t = Team([1.0, 0.6, 0.8], con, minimum=0.1)
    assert plan(t, times_floor=3, effort=0.4).report.ok
    con[where] = Contact(0, 2, [])                                 # neither patch nor hull: not a contact at all
    assert len(Team([1.0, 0.6, 0.8], con, minimum=0.1).contacts) == 2


def test_polygons_that_are_not_convex_are_refused():
    """They used to be replaced by their hull when they came from a file: meetings where nobody is in range."""
    bent = [[0, 0], [.4, 0], [.05, .05], [0, .4]]
    d = dict(robots=[dict(preferred=1.0), dict(preferred=0.7)], contacts=[dict(robots=[0, 1], patches=[bent])])
    with pytest.raises(ValueError, match="convex"):
        Team.from_dict(d)
    with pytest.raises(ValueError, match="convex"):
        Contact(0, 1, [bent])


def test_wrong_input_is_named():
    t = Team.chain([1.0, 0.5, 0.7])
    for bad in (dict(staleness=np.inf), dict(staleness=np.nan), dict(staleness=-1), dict(deviation=np.inf), dict(times_floor=np.nan), dict(staleness=9, effort="hard"),
                dict(staleness=9, effort=-1), dict(staleness=0)):
        with pytest.raises(ValueError):
            plan(t, **bad)
    with pytest.raises(ValueError, match="two robots"):
        Team([], [])
    with pytest.raises(ValueError, match="names"):
        Team.chain([1, 1, 1], names=["a", "b"])
    with pytest.raises(ValueError, match="finite"):
        Team.chain([1, np.nan, 1])
    with pytest.raises(ValueError, match="finite"):
        Team.chain([1, 1, 1], maximum=np.inf)
    with pytest.raises(ValueError, match="unit"):
        Robot(circle(0, 0, 1), 1.0, unit="meters")


def test_command_line_explains_bad_files(tmp_path, capsys):
    circle_at = lambda x, **kw: dict(kind="circle", x=x, y=0, radius=1, **kw)
    good = dict(radius=0.25, robots=[dict(path=circle_at(0), preferred=1.0), dict(path=circle_at(2), preferred=0.7)])
    files = dict(empty="", list=[], text=dict(good, robots=[dict(path=circle_at(0), preferred="fast"), good["robots"][1]]), radius=dict(robots=good["robots"]),
                 key=dict(good, robots=[dict(path=circle_at(0, r=1), preferred=1.0)] * 2), robot=dict(robots=[dict(preferred=1.0)] * 2, contacts=[dict(robots=["x", "y"], at=[0, 0])]))
    for name, content in files.items():
        (tmp_path / "bad.json").write_text(content if isinstance(content, str) else json.dumps(content))
        assert main(["regions", str(tmp_path / "bad.json")]) == 2, name
        assert capsys.readouterr().err.startswith("expresswaves: ")
    (tmp_path / "bad.json").write_text(json.dumps(dict(good, robots=[dict(path=dict(kind="lissajous", x=0, y=0, A=1, B=1), preferred=1.0)] * 2)))
    assert main(["regions", str(tmp_path / "bad.json")]) == 2
    message = capsys.readouterr().err
    assert all(word in message for word in ("'A'", "'width'", "phase"))                       # what is wrong and what may be given
    for bad, word in ((dict(good, Late=0.01), "'Late'"), (dict(good, robots=[dict(r, maximun=2) for r in good["robots"]]), "'maximun'"),
                      (dict(robots=[dict(preferred=1.0)] * 2, contacts=[dict(robots=[0, 1], att=[0, 0.5])]), "'att'")):          # misspelled, once ignored
        with pytest.raises(ValueError, match=f"unknown {word}"):
            Team.from_dict(bad)
    (tmp_path / "good.json").write_text(json.dumps(good))
    (tmp_path / "plan.csv").write_text("robot,direction,time,laps\n")
    assert main(["check", str(tmp_path / "good.json"), str(tmp_path / "plan.csv")]) == 2
    assert "plan.csv is not a JSON file" in capsys.readouterr().err
    assert main(["plan", str(tmp_path / "good.json"), "--staleness", "inf"]) == 2
    assert "finite" in capsys.readouterr().err
    named = dict(robots=[dict(name="a", preferred=1.0), dict(name="b", preferred=0.5)], contacts=[dict(robots=["b", "a"], at=[0, 0.5])])
    assert Team.from_dict(named).contacts[0].i == 1


def test_path_kinds_of_the_manual():
    """The JSON lines for paths in docs/PLANNER.md work and mean what the manual says."""
    text = (Path(__file__).parents[1] / "docs" / "PLANNER.md").read_text(encoding="utf-8")
    spec = {d["kind"]: d for d in (json.loads(line) for line in text.splitlines() if line.startswith('{"kind"'))}
    assert sorted(spec) == ["circle", "lissajous", "polyline"]
    s = np.linspace(0, 1, 1001)
    for d in spec.values():
        assert np.isfinite(from_spec(d).at(s)).all()
    d = spec["lissajous"]
    P = from_spec(d).at(s)
    assert np.allclose(P, np.stack([28 * np.sin(2 * np.pi * (s + 0.25)), 20 * np.sin(4 * np.pi * s)], -1))
    assert np.allclose(np.ptp(P, axis=0), [56, 40], atol=1e-2)
    assert np.allclose(from_spec(dict(d, a=-1, b=-2)).at(s), P[::-1])


# ---- speeds in distance per time ------------------------------------------------------------------------------------------
def test_distance_speeds_on_a_curve_that_is_not_driven_evenly():
    """A figure eight, 428.7 long, 628.3 per lap at its fastest point: the preferred speed is the mean over a lap, the
    highest speed is kept everywhere."""
    eight = lissajous(0, 0, 60, 40, 1, 2)
    s = np.linspace(0, 1, 200001)
    step = np.linalg.norm(np.diff(eight.at(s), axis=0), axis=1)
    assert eight.length == pytest.approx(step.sum(), rel=1e-6) and eight.length == pytest.approx(428.7, abs=0.1)
    assert eight.fastest == pytest.approx(step.max() * 200000, rel=1e-5) and eight.fastest == pytest.approx(628.3, abs=0.1)
    pref, low, top = Robot(eight, 90, 30, 200, unit="distance").rates()
    assert (pref, low, top) == pytest.approx((90 / step.sum(), 30 / step.sum(), 200 / 628.3185), rel=1e-5)
    with pytest.raises(ValueError, match="the eight: its speed varies along the lap.*at most 68.2"):      # .21 laps would need 132 at the fastest point
        Robot(eight, 90, 30, 100, name="the eight", unit="distance").rates()


def test_distance_speeds_on_evenly_driven_paths():
    """Circles, city blocks and an ellipse that is a circle: preferred = highest speed is allowed, and all three speeds scale alike."""
    f = lambda s: np.stack([3 * np.cos(2 * np.pi * s), 3 * np.sin(2 * np.pi * s)], -1)
    for path, length in ((circle(0, 0, 3), 6 * np.pi), (polyline([[0, 0], [4, 0], [4, 3], [0, 3]]), 14), (lissajous(0, 0, 3, 3), 6 * np.pi),
                         (Loop(f), 6 * np.pi), (Loop(f, max_speed=30.0), 6 * np.pi)):
        for low in (0.5, 2.0):
            pref, least, top = Robot(path, 2.0, low, 2.0, unit="distance").rates()
            assert least <= pref <= top and (pref, least, top) == pytest.approx((2 / length, low / length, 2 / length), rel=1e-6)


def test_lap_rates_are_printed_and_deviation_refers_to_them(tmp_path, capsys):
    """The summary names the lap rates it used, and the deviation is measured from preferred speed / length."""
    team = dict(time_unit="min", speed_unit="distance", radius=14, robots=[
        dict(name="eight", path=dict(kind="lissajous", x=0, y=0, width=60, height=40, a=1, b=2), preferred=60, minimum=10, maximum=150),
        dict(name="round", path=dict(kind="circle", x=105, y=0, radius=40), preferred=50, minimum=10, maximum=120),
        dict(name="far", path=dict(kind="circle", x=190, y=0, radius=40), preferred=40, minimum=10, maximum=120)])
    t = Team.from_dict(team)
    assert t.pref == pytest.approx([60 / 428.7, 50 / (80 * np.pi), 40 / (80 * np.pi)], rel=1e-3)
    p = plan(t, times_floor=2.0, effort="fast")
    away = sum(np.abs(np.diff(a) - w * np.diff(b)).sum() for a, b, w in zip(p.timetable.laps, p.timetable.times, t.pref)) / p.timetable.period
    assert p.report.ok and p.deviation == pytest.approx(away)
    assert "lap rates used         preferred (lowest to highest), laps per min" in str(p) and "eight: 0.14 (0.02333 to 0.2387)" in str(p)
    file = tmp_path / "team.json"
    file.write_text(json.dumps(team))
    assert main(["regions", str(file)]) == 0 and "  eight: 0.14 (0.02333 to 0.2387)" in capsys.readouterr().out
    assert "lap rates" not in str(plan(circle_chain(5), times_floor=2.0, effort="fast"))


# ---- installation, overlapping loops ------------------------------------------------------------------------------------
def test_missing_core_is_reported(monkeypatch):
    monkeypatch.setattr(_native, "_lib", None)
    monkeypatch.setattr(_native, "_why", "no compiler here")
    p = plan(Team.chain([.4, .9, .5, 1, .7, .6], minimum=.05), times_floor=2.2, effort=1)
    assert p.report.ok and any("search was not run" in n and "no compiler here" in n for n in p.notes) and "search was not run" in str(p)


def test_an_install_carries_the_source_of_the_core(tmp_path):
    """So that a machine that gets its compiler later can still build it."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    code = f"import sys, os; os.chdir({str(tmp_path)!r}); sys.argv = ['setup.py', '-q', 'build_py', '--build-lib', {str(tmp_path / 'lib')!r}]; "
    run = subprocess.run([sys.executable, "-c", "import setuptools; assert int(setuptools.__version__.split('.')[0]) >= 77"], capture_output=True)
    if run.returncode:
        pytest.skip("needs setuptools 77 or newer, as pyproject.toml says")
    import shutil
    for part in ("setup.py", "pyproject.toml", "cpp", "expresswaves", "docs"):
        (shutil.copytree if (root / part).is_dir() else shutil.copy)(root / part, tmp_path / part)
    run = subprocess.run([sys.executable, "-c", code + "exec(open('setup.py').read())"], capture_output=True, text=True, cwd=tmp_path)
    assert run.returncode == 0, run.stderr
    assert (tmp_path / "lib" / "expresswaves" / "core.cpp").read_bytes() == (root / "cpp" / "core.cpp").read_bytes()


def test_loops_that_overlap_need_no_plan():
    """Five loops on top of each other: everybody at its preferred speed is nearly always in touch, and the summary says so."""
    t = Team.from_robots([Robot(circle(0.5 * i, 0, 1), v, 0.1, 1.0) for i, v in enumerate([0.9, 0.6, 1.0, 0.7, 0.8])], 1.6)
    p = plan(t, staleness=2.5, effort="fast")
    assert any("within the target, though nothing guarantees it" in n for n in p.notes)
    assert not plan(circle_chain(5), times_floor=2.0, effort="fast").notes


def test_frontier_in_any_unit():
    t = circle_chain(5)
    slow = Team.from_robots([Robot(r.path, r.preferred * 1e-3, r.minimum * 1e-3, r.maximum * 1e-3) for r in t.robots], 0.25, range_margin=0)
    a, b = frontier(t, points=3, effort="fast"), frontier(slow, points=3, effort="fast")
    assert [q.slowed for q in a] == pytest.approx([q.slowed * 1e3 for q in b], rel=1e-6)
    assert [q.staleness for q in a] == pytest.approx([q.staleness * 1e-3 for q in b], rel=1e-6)


# ---- search -----------------------------------------------------------------------------------------------------------
def paper_like(n, seed):
    """Circles in a row, gap .02, radio range .25 loop radii; preferred speeds uniform in [.35, 1.5]."""
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n) / 1.5
    return Team.from_robots([Robot(circle(2.02 * i, 0, 1), v, min(v, 0.4 / 1.5), 1.0) for i, v in enumerate(w)], 0.25)


@native
def test_tight_targets_get_waves():
    """30 robots, 10% above ideal max-consensus: most candidates miss the target by too much to be repaired and must not crowd
    out the others.  Long searches find 35 to 50% less deviation than the slowed common speed."""
    p = plan(paper_like(30, 1), times_consensus=1.1, effort=4)
    assert p.report.ok and p.recommendation == "waves" and p.deviation < 0.75 * p.slowed.deviation


@native
def test_moderate_slack_at_eleven_robots():
    """Eleven robots, 40% above ideal max-consensus: the search has to beat the slowed common speed clearly."""
    p = plan(paper_like(11, 3), times_consensus=1.4, effort=3)
    assert p.report.ok and p.recommendation == "waves" and p.deviation < 0.8 * p.slowed.deviation
    assert p.report.peak <= p.target["staleness"] * (1 + 1e-6)


@native
def test_large_graph_in_reasonable_time():
    """225 robots, 420 contacts: used to take two minutes with effort='fast', nearly all of it in two linear programs."""
    p = plan(grid(15, 15), times_consensus=2, effort="fast")
    assert p.report.ok and p.deviation < 0.75 * p.slowed.deviation
    assert p.seconds < 60                                          # about 7 s on the machine where this was written


@native
def test_more_effort_is_not_worse_at_the_same_target():
    t = grid(5, 5, seed=1)
    p = plan(t, times_consensus=1.4, effort="fast")
    t.cache.clear()
    q = plan(t, staleness=p.target["staleness"], effort=4)
    assert q.deviation <= p.deviation * 1.01


def test_same_laps_are_not_called_waves():
    """Linear programs leave rounding errors of a few 1e-9 laps.  A plan in which everybody makes one lap was then called 'waves'."""
    from expresswaves.plan import _same_laps
    team = Team.chain([0.5, 0.7, 0.9])
    make = lambda *laps: Timetable(team, 1.0, [np.array([0.0, 1.0])] * 3, [np.array([0.0, x]) for x in laps], [])
    assert _same_laps(make(1, 1 + 3e-9, 1 - 2e-9)) and not _same_laps(make(1, 2, 1))
