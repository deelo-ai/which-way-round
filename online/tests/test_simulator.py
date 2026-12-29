"""The event-driven simulator against something independent of it, one check per claim in docs/SIMULATOR.md."""

import numpy as np
import pytest

from expresswaves_online import instances, protocol
from expresswaves_online.simulator import Plan, Repaired, RoleBased, Team, circle, contact_region, measure_positions, position, positions
from expresswaves_online.timetables import best_chain_waves, common_speed, deviation

GRID = instances.GRID
FAIR = dict(phase_memory=True, noise_dt=1.0, noise_time=5.0, saturate=True)


def point_chain(n, speed, phase=None):
    """Unit circles that touch exactly; contacts are practically points."""
    return Team([circle(2.0 * i, 0) for i in range(n)], 1e-4, speed, np.zeros(n), pairs=[(i, i + 1) for i in range(n - 1)])


def test_contact_instants_agree_with_root_finding():
    optimize = pytest.importorskip("scipy.optimize")
    rng, worst, found = np.random.default_rng(1), 0, 0
    for _ in range(40):
        phase, w, radius = rng.random(2), rng.uniform(0.5, 1.5, 2), rng.uniform(0.05, 0.8)
        P = [circle(0, 0), circle(2.0 + rng.uniform(-0.3, 0.02), 0, rng.uniform(0.6, 1.0), rng.choice([-1, 1]))]
        f = lambda t: np.hypot(*(position(P[0], phase[0] + w[0] * np.asarray(t)) - position(P[1], phase[1] + w[1] * np.asarray(t))).T) - radius
        t = np.arange(0, 30, 2e-4)
        sign = np.sign(f(t))
        roots = np.array([optimize.brentq(lambda x: f([x])[0], t[k], t[k + 1], xtol=1e-13) for k in np.flatnonzero(sign[1:] != sign[:-1])])
        log = Team(P, radius, w, phase).run(30, "constant", contacts=True).contact_log[:, 2:]
        inside = lambda x: x[(x > 0) & (x < 30)]
        every, clear = inside(log.ravel()), inside(log[log[:, 1] - log[:, 0] > 5e-4].ravel())  # the scan may miss contacts shorter than its step
        if len(clear):
            worst = max(worst, np.abs(clear[:, None] - roots[None]).min(1).max())
        if len(roots):
            worst = max(worst, np.abs(roots[:, None] - every[None]).min(1).max())
        found += len(clear)
    assert found > 500 and worst < 1e-7


@pytest.mark.parametrize("slack", [1e-3, 1e-5, 1e-7])
def test_grazing_contacts_are_found_and_not_invented(slack):
    P = [circle(0, 0), circle(2.5, 0)]  # equal speeds, half a lap apart: closest approach exactly .5, once per lap
    meetings = lambda radius: Team(P, radius, [1.0, 1.0], [0.0, 0.5], pairs=[(0, 1)]).run(20, "constant").n_contacts
    assert 20 <= meetings(0.5 * (1 + slack)) <= 22 and meetings(0.5 * (1 - slack)) == 0


@pytest.mark.parametrize(
    "instance",
    [
        instances.paper11(3),
        instances.tree(14, 1),
        instances.tree(12, 2, own_limits=True),
        instances.grid(4, 3, 1),
        instances.grid(4, 3, 2, shape="lissajous", radius=0.35),
        instances.random_graph(14, 3),
        instances.chain(8, 4, shape="mixed", radius=0.4),
    ],
    ids=["paper11", "tree", "tree with own limits", "grid", "Lissajous grid", "random Lissajous", "mixed directions"],
)
@pytest.mark.parametrize("rule", ["max", "average", RoleBased(GRID, seed=1, spread=0.3)], ids=["max", "average", "role-based"])
def test_metrics_agree_with_measurement_from_positions_only(instance, rule):
    r = instances.team(instance).run(600, rule, measure_from=300, speeds=True)
    _, xy = positions(instance["paths"], r.speed_log, 600, 0.01)
    q = measure_positions(xy, 0.01, instance["radius"], instance["paths"], instance["preferred"], instance["pairs"], measure_from=300)
    for key in ("staleness", "staleness_peak", "heard", "heard_peak"):
        assert abs(r[key] - q[key]) < 0.05, key
    assert abs(r.deviation - q.deviation) < 2e-3 * max(r.deviation, 1e-9)


def test_result_does_not_depend_on_the_root_tolerance():
    team = instances.team(instances.paper11(5))
    assert abs(team.run(3000, "max").staleness - team.run(3000, "max", tolerance=1e-7).staleness) < 1e-3


@pytest.mark.parametrize("n", [4, 7, 11, 40])
@pytest.mark.parametrize("K", [1, 2, 3, 5])
def test_wave_timetable_has_the_staleness_and_deviation_of_the_formula(n, K):
    preferred, top = GRID * np.random.default_rng(n).integers(4, 16, n), 0.09
    plan = best_chain_waves(preferred, top, K)
    r = point_chain(n, preferred).run(max(1500, 8 * n / top), plan)
    d = deviation(preferred, plan)
    better = n / 2 + K - 1 - r.staleness_peak * top  # laps below the bound: least possible peak n / 2, plus K - 1
    assert abs(better - round(better)) < 0.03 and 0 <= round(better) <= K - 1  # nearly always 0; some teams happen to save a lap
    assert abs(r.deviation - d) < 0.02 * d and r.deviation <= 3 * n * top / K + 1e-9


def test_common_speed_in_ideal_phases_has_peak_staleness_of_half_the_team():
    for n in (5, 11, 30):
        for v in (0.09, 0.07):
            assert abs(point_chain(n, np.full(n, 0.05)).run(6 * n / v, common_speed(n, v)).staleness_peak - n / 2 / v) < 0.3


def test_lost_robot_and_lost_meetings():
    team = instances.team(instances.paper11(0))
    assert team.run(2000, "max", switch_off=[(5, 1000)], measure_from=1500).staleness_peak > 950
    assert team.run(4000, "max", switch_off=[(5, 1000)], switch_on=[(5, 1100)], measure_from=3000).staleness > 0
    assert team.run(3000, "max", lost_meetings=1.0).pairs_unheard == 110


@pytest.mark.parametrize("share", [0.2, 0.5])
def test_a_lost_meeting_stays_lost_until_the_robots_have_parted(share):
    """Waves change speed exactly at meetings and every robot re-aims once a minute; neither may give a failed meeting a second chance."""
    passes = heard = 0
    for s in range(8):
        i = instances.paper11(s)
        team, plan = instances.team(i), best_chain_waves(i["preferred"], 15 * GRID, 4, i["lo"])
        whole = team.run(6000, plan, measure_from=3000, contacts=True, **FAIR)
        r = team.run(6000, plan, measure_from=3000, contacts=True, lost_meetings=share, seed=s, **FAIR)
        assert r.n_contacts == whole.n_contacts  # the timetable does not react to news, so the robots pass each other equally often
        assert r.n_contacts - r.n_failed == len(r.contact_log) and r.staleness > whole.staleness
        passes, heard = passes + whole.n_contacts, heard + len(r.contact_log)
    assert abs(heard / passes - (1 - share)) < 4 * np.sqrt(share * (1 - share) / passes)


@pytest.mark.parametrize(
    "rule", ["max", Repaired(seed=1), RoleBased(GRID, seed=1, spread=0.3, balance=0.3, replan_off=0.05)], ids=["max", "repaired", "role-based"]
)
def test_passes_are_counted_once_when_meetings_fail(rule):
    i = instances.paper11(3)
    r = instances.team(i).run(3000, rule, lost_meetings=0.3, seed=5, speeds=True, **FAIR)
    xy = positions(i["paths"], r.speed_log, 3000, 0.02)[1]
    passes = 0
    for a, b in i["pairs"]:
        near = np.hypot(*(xy[:, a] - xy[:, b]).T) <= i["radius"]
        passes += near[0] + (near[1:] & ~near[:-1]).sum()
    assert 0 <= r.n_contacts - passes <= 0.01 * passes  # the scan may miss contacts shorter than its step
    assert abs(r.n_failed / r.n_contacts - 0.3) < 0.08


def test_python_rule_reproduces_the_built_in_one():
    class Maximum:
        def start(self, team):
            self.speed = team.preferred.copy()

        def contact(self, team, i, j):
            v = max(self.speed[i], self.speed[j])
            for k in (i, j):
                if self.speed[k] != v:
                    self.speed[k] = v
                    team.set_speed(k, v)

    team = instances.team(instances.paper11(0))
    a, b = team.run(3000, Maximum()), team.run(3000, "max")
    assert abs(a.staleness - b.staleness) < 1e-9 and a.n_contacts == b.n_contacts


def test_errors_are_reported():
    team = instances.team(instances.paper11(0))

    class Broken:
        def contact(self, team, i, j):
            raise ZeroDivisionError

    with pytest.raises(ZeroDivisionError):
        team.run(1000, Broken())
    with pytest.raises(TypeError):
        team.run(1000, "max", nois=0.1)
    with pytest.raises(ValueError):
        team.run(1000, "maximum")
    with pytest.raises(TypeError):
        protocol.simulate([0.05, 0.06], [0, 0.3], protocol.chain(2), resrve=0.1)


def test_fairness_index_of_a_hand_made_case():
    plan = Plan([[(0, 0), (10, 12.0)], [(0, 0.5), (10, 12.5)], [(0, 0), (10, 10.0)]])
    r = Team([circle(0, 0), circle(2, 0), circle(4, 0)], 0.2, [1.0, 1.0, 1.0], [0, 0.5, 0]).run(10, plan, measure_from=0)
    assert abs(r.jain - 2 / 3) < 1e-9 and abs(r.deviation - 0.4) < 1e-9


def test_inscribed_rectangles_guarantee_contact():
    number = 0
    for i in (instances.paper11(0), instances.tree(12, 3), instances.random_graph(12, 2)):
        for a, b in i["pairs"][:14]:
            for region in contact_region(i["paths"][a], i["paths"][b], i["radius"]):
                if region["rect"] is not None:
                    s0, s1, p0, p1 = region["rect"]
                    X, Y = position(i["paths"][a], np.linspace(s0, s1, 30)), position(i["paths"][b], np.linspace(p0, p1, 30))
                    assert np.hypot(X[:, None, 0] - Y[None, :, 0], X[:, None, 1] - Y[None, :, 1]).max() <= i["radius"] + 1e-9
                    number += 1
    assert number > 20


def test_halt_cuts_max_consensus_only_without_phase_memory():
    tried = 0
    for s in range(12):
        team, robot = instances.team(instances.chain(11, s, grid=None)), 1 + s % 9
        if team.run(4000, "max", measure_from=2000).staleness_peak < 600:
            tried += 1
            halt = dict(slow=[(robot, 4000, 4005, 0.0)], measure_from=8000)
            assert team.run(10000, "max", **halt).staleness_peak > 600
            assert team.run(10000, "max", phase_memory=True, noise_dt=1.0, **halt).staleness_peak < 100
    assert tried > 8


def test_noise_model_and_saturation():
    i = instances.paper11(3)
    team = instances.team(i)
    log = team.run(3000, "max", noise=0.05, speeds=True, seed=2, **FAIR).speed_log
    assert (log[:, 3] <= team.hi[log[:, 1].astype(int)] + 1e-12).all() and (log[:, 3] >= 0).all()
    log = team.run(20000, "constant", noise=0.05, noise_dt=1.0, noise_time=5.0, servo_gain=0.0, speeds=True, seed=2).speed_log
    e = log[(log[:, 1] == 4) & (log[:, 0] > 5), 3] / i["preferred"][4] - 1
    assert abs(e.std() - 0.05) < 0.004 and abs(np.corrcoef(e[:-1], e[1:])[0, 1] - np.exp(-0.2)) < 0.02


def test_robot_that_returns_blank_is_counted_as_uninformed():
    r = instances.team(instances.chain(11, 1, grid=None)).run(
        6000, Repaired(), measure_from=5000, phase_memory=True, noise_dt=1.0, sample_dt=1.0, switch_off=[(5, 3000)], switch_on=[(5, 3300, 0.3, 1)]
    )
    assert r.staleness_t[3301] > 3300 and r.staleness_t[-500:].max() < 200


def test_repaired_consensus_agrees_with_the_protocol_simulator():
    """The two simulators share no code."""
    d = []
    for s in range(12):
        w, phase = protocol.random_chain(s, 11)
        team = Team([circle(2.02 * i, 0) for i in range(11)], 0.25, w, phase, 0.5 * w, w.max(), [(i, i + 1) for i in range(10)])
        a = team.run(4000, Repaired(spread=0), measure_from=2500, phase_memory=True, noise_dt=1.0)
        b = protocol.simulate(w, phase, protocol.chain(11), seed=s, method="repaired", T=4000, measure_from=2500)
        d.append([a.staleness - b.staleness, a.staleness_peak - b.staleness_peak, (a.deviation / 60 - b.deviation) * 1e5])
    assert (np.median(np.abs(d), 0) < [0.5, 1.5, 5]).all()
