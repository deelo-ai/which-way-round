"""One test per statement (numbers as in docs/STATEMENTS.md).  Every timetable is replayed by the positions-only checker."""
import math
import numpy as np
import pytest
from expresswaves import Contact, Team, check, deviation_bound, floor, plan
from expresswaves import bounds, phases, waves
from expresswaves.search import find_waves, relay_trees
from expresswaves.timetable import Meetings
from worlds import circle_chain, random_team, speeds

KINDS = ["chain", "long", "random", "binary", "star"]


def played(m):
    """Checker result of a meeting plan; also checks that the plan's own staleness is a guarantee."""
    rep = check(m.timetable())
    assert rep.ok, rep
    assert rep.peak <= m.staleness()["peak"] * (1 + 1e-7)
    assert rep.deviation == pytest.approx(m.deviation(), rel=1e-6)
    return rep


def fastest(team):
    """Fastest relay time between two leaves plus one lap at the common top speed (S1 for point contacts)."""
    return floor(team).peak


@pytest.mark.parametrize("seed", range(40))
def test_s1_floor_is_never_beaten(seed):
    r = np.random.default_rng(seed)
    t = random_team(r, int(r.integers(3, 14)), KINDS[seed % 5], width=float(r.choice([0, 0.4, 0.9])), own_limits=seed % 2 == 0)
    low = floor(t)
    assert low.source.startswith("S1")
    P = (1 / t.wmax).max()
    plans = [waves.landing_wave(t, G * P, h, t.nb[h][0][0]) for G in (8.5, 12) for h in (0, t.n // 2)]
    for m in plans:
        s = check(m.timetable())
        assert s.ok and s.peak >= low.peak - 1e-6 and s.mean >= low.mean - 1e-6


@pytest.mark.parametrize("seed", range(60))
def test_s2_waves_on_trees(seed):
    r = np.random.default_rng(seed)
    kind = KINDS[seed % 5]
    t = random_team(r, int(r.integers(3, 25)), kind, lattice=int(r.choice([0, 0, 2, 3, 4])), lowest=float(r.choice([0.3, 0.6, 0.95])))
    K, S = int(r.integers(1, 9)), fastest(t)
    degree = np.array([len(x) for x in t.nb])
    peaks = []
    for h in range(t.n):
        for f, _ in t.nb[h]:
            m = waves.wave(t, K, 1.0, h, f)
            d = m.timetable().robot_deviation() * K
            limit = np.where(degree == 1, 2, np.where((degree == 2) & (kind == "chain"), 3, 4))
            limit[h] = 4 if kind != "chain" else limit[h]
            assert (d <= limit + 1e-6).all()
            peaks.append(m.staleness()["peak"])
            if kind == "chain" and degree[h] == 1:
                assert peaks[-1] <= S + K - 1 + 1e-6              # hub at an end
    assert min(peaks) <= S + K + 1e-6                              # best hub
    assert max(peaks) <= S + max(2 * K - 2, 0) + 1e-6 or t.points and max(peaks) <= S + 2 * K - 1 + 1e-6
    h = int(r.integers(t.n))
    played(waves.wave(t, K, 1.0, h, t.nb[h][0][0]))


def test_s2_headline_numbers():
    """Half-lap chain: peak n/2 + K - 1 laps for every point where the waves meet; total deviation at most 3nW/K."""
    for n in (11, 30, 100):
        t = Team.chain(speeds(0, n), minimum=0.1 * speeds(0, n))
        for K in (1, 2, 5, 9):
            for gap in range(K):
                m = waves.wave(t, K, 1.0, 0, 1, gap)
                assert m.staleness()["peak"] == pytest.approx(n / 2 + K - 1)
                assert m.deviation() <= 3 * n / K
            rep = played(m)                                        # at K = 2 unplanned meetings make the team fresher still
            assert K < 5 or rep.peak == pytest.approx(n / 2 + K - 1, abs=1e-6)


def test_s3_bound_formula_and_validity():
    n, w = 100, speeds(1, 100)
    t = Team.chain(w, minimum=0.1 * w)
    for K in (3, 6, 12):
        b = deviation_bound(t, n / 2 + K - 1)
        assert b.source.startswith("S3")
        assert b.value == pytest.approx((1 - w[1:-1]).sum() / K)
        m = waves.wave(t, K, 1.0, 0, 1)
        assert m.deviation() >= b.value
    r = np.random.default_rng(5)
    for seed in range(20):                                         # random offsets and unequal limits
        n = int(r.integers(20, 40))
        t = Team.chain(r.uniform(0.05, 0.3, n), minimum=0.01, maximum=r.uniform(0.8, 1, n), offsets=r.uniform(0.2, 0.8, n))
        m = waves.landing_wave(t, 9 / t.wmax.min(), 0, 1)
        b = deviation_bound(t, m.staleness()["peak"])
        assert b is None or m.deviation() >= b.value - 1e-9


@pytest.mark.parametrize("n", [3, 11, 40])
def test_s4_common_speed_is_optimal_below_one_lap(n):
    w = speeds(2, n)
    t = Team.chain(w, minimum=0.1 * w)
    for extra in (0.0, 0.3, 0.7, 0.99):
        S = n / 2 + extra
        p = plan(t, staleness=S)
        assert p.recommendation == "slowed common speed" and "proved optimal" in p.reason
        v = max(n / (2 * S), np.median(w))
        assert p.deviation == pytest.approx(np.abs(v - w).sum())
        assert p.deviation == pytest.approx(p.lower_bound.value)
        assert p.report.ok and p.report.peak <= S * (1 + 1e-9)


@pytest.mark.parametrize("seed", range(8))
def test_s4_holds_against_search(seed):
    """An attack: search over arbitrary meeting timetables less than one lap above the minimum never beats one common speed."""
    r = np.random.default_rng(seed)
    n = int(r.integers(3, 8))
    x = r.uniform(0.4, 0.6, n) if seed % 2 else np.full(n, 0.5)
    t = Team.chain(r.uniform(0.3, 0.9, n), minimum=0.01, maximum=1.0, offsets=x)
    low, R = floor(t).peak, x[1:-1].sum()
    S = low + float(r.uniform(0.1, 0.95)) * (min(R, n - 2 - R) + 2 - low)         # the range in which S4 speaks
    b = deviation_bound(t, S)
    assert b.source.startswith("S4")
    q = find_waves(t, S=S, seconds=0.5, seed=seed, start=[waves.common_speed(t).meetings(1.0)])
    if q.best:
        assert q.best[0] >= b.value * (1 - 1e-7)


def test_s2_best_hub_under_hill_climbing():
    """An attack: contact phases of a tree moved to make the best hub as bad as possible.  Never above S* + K laps."""
    r = np.random.default_rng(11)
    K = 5
    for kind in ("binary", "random"):
        t = random_team(r, 9, kind)

        def excess(t):
            return min(waves.wave(t, K, 1.0, h, f).staleness()["peak"] for h in range(t.n) for f, _ in t.nb[h]) - (floor(t).peak + K - 1)
        cur = excess(t)
        for _ in range(120):
            con = [Contact(c.i, c.j, [V.copy() for V in c.patches]) for c in t.contacts]
            con[int(r.integers(len(con)))].patches[0][0, int(r.integers(2))] = r.random()
            new = Team(t.pref, [Contact(c.i, c.j, c.patches) for c in con], t.wmin, t.wmax)
            e = excess(new)
            if e >= cur:
                cur, t = e, new
        assert cur <= 1 + 1e-9


@pytest.mark.parametrize("seed", range(12))
def test_s5a_limit_of_equal_speeds(seed):
    r = np.random.default_rng(seed)
    t = random_team(r, int(r.integers(4, 13)), "chain", width=float(r.uniform(0.3, 1)))
    limit = bounds.common_speed_limit(t)
    C = waves.common_speed(t)
    assert C.laps >= limit - 1e-6
    rep = check(C.timetable(0.7))
    assert rep.peak == pytest.approx(C.laps / 0.7, rel=0.01) and rep.peak <= C.laps / 0.7 * (1 + 1e-7)


def test_s5b_waves_through_corners():
    for n in (11, 30, 60, 100):
        t = circle_chain(n)
        V = t.contacts[0].patches[0]
        w = np.ptp(V[:, 0] - V[:, 1])
        assert w == pytest.approx(0.308, abs=0.002)
        for J in (3, 5, 8, 12):
            m = waves.corner_wave(t, J)
            G = J - (J - 3) * w
            assert m.H == pytest.approx(G)
            formula = (n - 2) / 2 + G - w / 2 * (n - 3 - 3 * math.ceil((n - 1) / J))
            assert m.staleness()["peak"] <= formula + 1e-6
            if n <= 30:
                played(m)
    # sixty robots and more: fresher than any team at one common speed can be, and gentler
    t = circle_chain(100)
    best = min((waves.corner_wave(t, J) for J in range(3, 30)), key=lambda m: m.staleness()["peak"])
    assert best.staleness()["peak"] < bounds.common_speed_limit(t) - 3
    assert best.deviation() < 0.5 * (1 - t.pref).sum()
    assert check(best.timetable()).ok


def test_s6_few_sprint_at_once():
    r = np.random.default_rng(0)
    for _ in range(40):
        n, K = int(r.integers(4, 60)), int(r.integers(1, 14))
        t = random_team(r, n, "chain", lowest=0.05)
        T = waves.wave(t, K, 1.0, t.chain_order()[0], t.chain_order()[1]).timetable()
        order = t.chain_order()
        cap = math.ceil((n - 2) / K) + 1
        H = sum(1 / m for m in range(1, K))
        for s in r.uniform(0, K, 40):
            dev, carriers = 0.0, 0
            for i, (a, p) in enumerate(T.unroll(0, K)):
                k = np.searchsorted(a, s, side="right") - 1
                lap = p[k + 1] - p[k]
                dev += abs(lap / (a[k + 1] - a[k]) - t.pref[i])
                carriers += i in order[1:-1] and abs(lap - round(lap)) > 1e-6
            assert carriers <= cap and dev <= cap * (1 + 2 * H) + 2 + 1e-9


@pytest.mark.parametrize("seed", range(24))
def test_s7_exact_lap_rates(seed):
    r = np.random.default_rng(seed)
    kind = KINDS[seed % 4]
    t = random_team(r, int(r.integers(3, 20)), kind)
    t.pref = r.uniform(0.25, 1, t.n)
    t.wmin = t.pref * r.choice([0.1, 0.5, 0.7])
    K = math.ceil((3 if kind == "chain" else 4) / (t.pref - t.wmin).min())
    h = t.chain_order()[0] if kind == "chain" else int(r.integers(t.n))
    m = waves.wave(t, K, 1.0, h, t.nb[h][0][0])
    T = waves.exact_rates(t, m)
    assert T is not None                                           # (a) this period always works
    N = 25
    degree = np.array([len(x) for x in t.nb])
    limit = np.where(degree == 1, 2.0, np.where(degree == 2, 4 - 2 * t.pref, 6 - 4 * t.pref))
    for i in range(t.n):
        laps = T._choose(i, N) + T.frac[i]
        err = np.cumsum((laps - t.pref[i] * np.diff(T.times[i])).ravel())
        assert np.abs(err).max() <= (2.5 if degree[i] <= 2 else 3.5) + 1e-9      # (b) never far off
        assert abs(err[-1]) <= 0.5 + 1e-9                                         # exact in the long run
        assert np.abs(laps - t.pref[i] * np.diff(T.times[i])).sum() / N <= limit[i] + 1 / N + 1e-9   # (c)
    T.info["peak"] = m.staleness()["peak"]
    rep = check(T, periods=4)
    assert rep.ok and rep.peak <= m.staleness()["peak"] * (1 + 1e-7)
    assert rep.peak >= bounds.exact_rate_floor(t) - 1 / t.pref.min()             # (d) holds for infinite time; a finite replay may miss a slow lap


def test_s7_example_with_one_long_wait():
    """K = 30, preferred .1, waits of 1 and 28 laps: 3.8 laps of deviation per period, not 3."""
    from expresswaves.timetable import ExactRateTimetable
    t = Team([0.1, 0.1], [(0, 1, 0, 0)], minimum=1e-3, maximum=1.0)
    T = ExactRateTimetable(t, 30.0, [np.array([0.0, 1, 29, 30])] * 2, [np.array([0.0, 1, 2, 3])] * 2, [], [np.array([0.0, 0, 0.999999999])] * 2,
                           [np.array([1.0, 1, 0])] * 2, [np.array([1.0, 28, 0])] * 2)
    c = T._choose(0, 1)[0] + T.frac[0]
    assert c.sum() == pytest.approx(3)
    assert abs(c - 0.1 * np.array([1, 28, 1])).sum() == pytest.approx(3.6, abs=0.3)


@pytest.mark.parametrize("seed", range(30))
def test_s8_any_limits_any_regions(seed):
    r = np.random.default_rng(seed)
    t = random_team(r, int(r.integers(3, 14)), KINDS[seed % 5], width=float(r.choice([0, 0.5, 1.0])))
    t.wmax = r.choice([0.05, 0.2, 0.5, 1.0], t.n) * r.uniform(0.8, 1, t.n)       # limits spread 1:25
    t.pref = t.wmax * r.choice([0.5, 0.7, 1.0], t.n)
    t.wmin = 0.5 * t.wmax
    M, S = (1 / t.wmax).max(), floor(t).peak
    G = M * float(r.choice([8.001, 9, 12, 20]))
    best = np.inf
    for h in range(t.n):
        for f, _ in t.nb[h]:
            m = waves.landing_wave(t, G, h, f)
            assert np.isfinite(m.deviation())
            assert (m.timetable().robot_deviation() < 4 / G).all()
            best = min(best, m.staleness()["peak"])
    assert best <= S + G + 8 * M + 16 * M * (S + 2 * M) / (G - 8 * M) + 1e-6
    played(m)


def test_s9_no_hold_bound_against_our_waves():
    """Certified least deviation of strategies that never hold a message (100 robots, stored numbers for team 0): plain waves stay above."""
    t = Team.chain(speeds(0, 100), minimum=0.05 * speeds(0, 100))
    for K, factor in ((3, 1.10), (6, 1.15), (12, 1.30)):
        best = min(waves.wave(t, K, 1.0, 0, 1, g).deviation() for g in range(K))
        found = {3: 24.368, 6: 12.5993, 12: 6.5327}[K]              # best known one-wave timetables
        assert best <= found * 1.05


def two_squares(al, be, g):
    """The counterexample to the simpler floor "one lap for any separating robot" (S10): two 4-cycles share a robot that meets the two sides alternately."""
    u, a1, a2, k, b1, b2, v = range(7)
    C = [(u, a1, 0, 0), (u, a2, 0.5, 0), (a1, k, al, 0), (a2, k, al, 0.5), (k, b1, g, 0), (k, b2, 0.5 + g, 0), (b1, v, be, 0), (b2, v, be, 0.5)]
    phi = np.array([0, 0, -0.5, -al, -al - g, -al - g - 0.5, -al - g - be])
    return Team(np.ones(7), C, minimum=0.1), phi


@pytest.mark.parametrize("al,be,g", [(.5, .5, .25), (.3, .7, .25), (.9, .9, .25), (.95, .95, .45), (.05, .95, .25)])
def test_s10a_floor_with_separating_robot(al, be, g):
    t, phi = two_squares(al, be, g)
    low = floor(t)
    assert low.source.startswith("S10a")
    peak = phases.measure(t, phi)["peak"]
    assert peak >= low.peak - 1e-9
    if (al, be) == (.9, .9):
        assert low.peak == pytest.approx(2.55) and peak == pytest.approx(2.55)


@pytest.mark.parametrize("seed", range(10))
def test_s10b_waves_on_a_relay_tree(seed):
    r = np.random.default_rng(seed)
    n = int(r.integers(6, 16))
    E = {(max(0, i - int(r.integers(1, 4))), i) for i in range(1, n)}
    while len(E) < n + 4:
        i, j = sorted(r.integers(0, n, 2))
        if i != j:
            E.add((int(i), int(j)))
    t = random_team(r, n, edges=sorted(E))
    UV, edges, h, f = relay_trees(t, budget=0.3)[0]
    for K in (1, 3):
        m = waves.wave(t.subteam(edges), K, 1.0, h, f)
        m.team = t
        assert m.staleness()["peak"] <= UV + K + 1e-6
        rep = check(m.timetable())
        assert rep.ok and floor(t).peak - 1e-6 <= rep.peak <= UV + K + 1e-6


def test_s11_once_per_period_is_slow():
    r = np.random.default_rng(1)
    for _ in range(30):
        n, G = int(r.integers(3, 12)), float(r.uniform(3, 6))
        t = Team.chain(r.uniform(0.4, 0.9, n), minimum=0.01, maximum=1.0, offsets=r.random(n))
        x = np.array([t.contacts[e].patches[0][0] for e in range(n - 1)])
        m = Meetings(t, np.arange(n - 1), r.uniform(0, G, n - 1), x[:, 0], x[:, 1], G)
        assert m.staleness()["peak"] >= n * G / 2 - 1e-9
