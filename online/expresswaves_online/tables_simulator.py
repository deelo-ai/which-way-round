"""The tables made with the event-driven simulator: the IROS paper's rules on the family calibrated to its Fig. 7 and 8, and beyond."""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import instances
from .instances import GRID, paper11, team
from .methods import run_on_grid
from .protocol import random_chain
from .runner import CUT, Job, Table, markdown, mhz
from .simulator import Repaired, RoleBased
from .timetables import best_chain_waves, common_speed, gentlest_common_speed

TOP = 15 * GRID  # laps/min, the fastest preferred speed and the common limit
RULES = ("max-consensus", "average-consensus", "role-based")
SHORT = {"max-consensus": "max", "average-consensus": "average", "role-based": "role"}
# every robot of every method holds its own phase schedule and never exceeds its limit: without this, comparisons under faults are unfair
FAIR = dict(phase_memory=True, noise_dt=1.0, noise_time=5.0, saturate=True)


def rule(method, seed, instance=None, K=4, **role):
    """**role: settings used only by role-based accommodation"""
    if method == "role-based":
        return RoleBased(GRID, seed=seed, **{**dict(spread=0.3, balance=0.3), **role})
    if method.startswith("max repaired"):
        return Repaired(seed=seed, slow=0.7 if method.endswith("slowed to 0.7") else 1.0)
    if method.startswith("waves"):
        return best_chain_waves(instance["preferred"], TOP * (0.95 if "5% reserve" in method else 1.0), K, instance["lo"])
    return {"max-consensus": "max", "average-consensus": "average"}[method]


def connected(r, cut=CUT):
    """informed alone is not enough: a later lock-out shows as staleness that keeps growing"""
    return r.informed and r.staleness_peak < cut


# ---------------------------------------------------------------------------------------------------------------- the IROS paper's Fig. 8
SAMPLES, STEADY = 1800, 1300  # the published curves have one point every 5 minutes; steady state from 6500 min on


@lru_cache
def published(quantity, method):
    """Curves read from the vector art of the IROS paper's Fig. 8.  quantity: stale, dev, jain."""
    name = f"fig8_{quantity}_{dict(SHORT, **{'average-consensus': 'avg'})[method]}.csv"
    return np.genfromtxt(Path(__file__).parent / "data" / name, delimiter=",", skip_header=1)[:, 1]


def effective(curve):
    """Time after which the curve stays within 10 % of its steady band."""
    lo, hi = curve[STEADY:].min() * 0.9, curve[STEADY:].max() * 1.1
    k = np.flatnonzero((curve > hi) | (curve < lo))
    return (k[-1] + 1) * 5.0 if len(k) else 0.0


def fig8_team(seed, method):
    return team(paper11(seed)).run(9000, rule(method, seed), measure_from=6500, sample_dt=5.0)


def fig8_batch(batch, method):
    """The IROS paper averages 10 runs and leaves out those whose plotted staleness diverges; we do the same with batches of 10."""
    runs = [fig8_team(s, method) for s in range(10 * batch, 10 * batch + 10)]
    kept = [r for r in runs if r.heard_peak < CUT]
    curve = np.mean([r.heard_t[:SAMPLES] for r in kept], 0)
    good = [r.staleness for r in runs if connected(r)]
    return [
        len(kept),
        len(good),
        curve[STEADY:].mean(),
        np.mean([r.deviation_t[STEADY:SAMPLES] / 60 for r in kept]),
        np.mean([r.jain_t[STEADY:SAMPLES] for r in kept]),
        effective(curve),
        curve.max(),
        np.mean(good) if good else np.nan,
    ]


def show_fig8(rows):
    names = dict(
        kept="runs kept of 10 (plotted metric)",
        informed="runs of 10 in which every pair keeps communicating",
        heard="staleness as plotted (min)",
        deviation="deviation (mHz)",
        jain="Jain's fairness",
        effective_at="effective state reached (min)",
        highest="highest point of the staleness curve",
        staleness="staleness counting all pairs, connected runs only",
    )
    out = []
    for m, d in rows.items():
        stale, dev, jain = (published(q, m) for q in ("stale", "dev", "jain"))
        paper = dict(
            kept=dict(zip(RULES, (10, 9, 9)))[m],
            heard=stale[STEADY:].mean(),
            deviation=dev[STEADY:].mean(),
            jain=jain[STEADY:].mean(),
            effective_at=effective(stale),
            highest=stale.max(),
        )
        for c, name in names.items():
            unit = 1e3 if c == "deviation" else 1  # saved in Hz, printed in mHz
            x = unit * d[c][~np.isnan(d[c])]
            if len(x):
                theirs = "%.4g" % (unit * paper[c]) if c in paper else "not stated"
                out.append([m, name, theirs, "%.4g [%.4g, %.4g]" % (x.mean(), *np.percentile(x, [5, 95]))])
    markdown(["rule", "quantity", "IROS paper", "ours: mean of the 10-run batches [5%, 95%]"], out)


# ---------------------------------------------------------------------------------------------------------------- steady state
STEADY_COLUMNS = ("connected", "staleness", "staleness_peak", "heard", "deviation", "jain")
KS = (1, 2, 3, 4, 5, 6, 8)


def steady_run(seed, method, T, measure_from, K=None, share=None):
    i = paper11(seed)
    r = team(i).run(
        T,
        common_speed(11, share * TOP) if share else rule(method, seed, i, K),
        measure_from=measure_from,
        **(dict(phase_memory=True, noise_dt=1.0) if method == "max repaired" else {}),
    )
    return [connected(r), r.staleness, r.staleness_peak, r.heard if r.heard_peak < CUT else np.nan, r.deviation / 60, r.jain]


def steady_jobs(quick):
    teams, short = range(20 if quick else 200), dict(T=4000, measure_from=2000)
    return (
        [Job((m,), teams, dict(method=m, T=9000, measure_from=6500)) for m in (*RULES, "max repaired")]
        + [
            Job(("common speed %.2f mHz, ideal phases" % (1e3 * f * TOP / 60),), teams, dict(method="common", share=f, **short))
            for f in (1.0, 0.9, 0.8, 0.7, 0.6)
        ]
        + [Job((f"waves K={K}",), teams, dict(method="waves", K=K, **short)) for K in KS]
    )


def show_steady(rows):
    out = []
    for m, d in rows.items():
        c = d["connected"] > 0
        out.append(
            [
                m,
                "%.2f" % c.mean(),
                "%.1f" % d["staleness"][c].mean(),
                "%.1f" % d["staleness_peak"][c].mean(),
                "%.1f" % np.nanmean(d["heard"]),
                mhz(d["deviation"].mean()),
                "%.2f" % d["jain"].mean(),
            ]
        )
    markdown(["method", "teams connected", "mean staleness", "peak", "staleness as plotted", "deviation (mHz)", "Jain"], out)

    print(
        "\nWaves against one common speed that is exactly as stale (its staleness goes as 1 / speed): deviation of waves / deviation of the common speed\n"
    )
    fastest, out = next(d for m, d in rows.items() if m.startswith("common speed")), []
    preferred = [paper11(int(s))["preferred"] for s in fastest["seed"]]
    for K in KS:
        d, line = rows[f"waves K={K}"], []
        for c in ("staleness", "staleness_peak"):
            q = np.array(
                [d["deviation"][k] / gentlest_common_speed(w, min(TOP, TOP * fastest[c][k] / d[c][k])) * 60 for k, w in enumerate(preferred)]
            )
            line.append("%.2f; %.0f%%" % (q.mean(), 100 * (q < 0.999).mean()))
        out.append([K, *line])
    markdown(["K", "same mean staleness: ratio; waves gentler in", "same peak staleness: ratio; waves gentler in"], out)

    print(
        "\nShare of teams in which waves are fresher (mean) AND deviate less.  (a) all pairs count, teams in which the rival connects everybody;"
        "  (b) staleness as the IROS paper plots it, all runs the IROS paper would have kept\n"
    )
    out = []
    for m in ("role-based", "average-consensus", "max-consensus", "max repaired"):
        r, line = rows[m], []
        for K in KS:
            d = rows[f"waves K={K}"]
            gentler = d["deviation"] < r["deviation"]
            line.append(
                "%.0f / %.0f"
                % (
                    100 * (gentler & (d["staleness"] < r["staleness"]))[r["connected"] > 0].mean(),
                    100 * (gentler & (d["heard"] < r["heard"]))[~np.isnan(r["heard"])].mean(),
                )
            )
        out.append(["%s (%d / %d teams)" % (m, (r["connected"] > 0).sum(), (~np.isnan(r["heard"])).sum()), *line])
    markdown(["rival", *(f"K={K}: (a) / (b), %" for K in KS)], out)


# ---------------------------------------------------------------------------------------------------------------- faults
SIM_FAULTS = (
    ("halt, radio on", 5.0),
    ("halt, radio on", 20.0),
    ("halt, radio off", 5.0),
    ("halt, radio off", 20.0),
    ("halt, radio on, no phase memory", 5.0),
    ("speed noise", 0.02),
    ("speed noise", 0.05),
    ("speed noise", 0.1),
    ("lost meetings", 0.05),
    ("lost meetings", 0.2),
)


def sim_fault_run(seed, method, fault, size):
    i, r = paper11(seed), np.random.default_rng(seed)
    t, slow = team(i), method == "average-consensus"  # average-consensus needs longer to settle
    c = lambda: rule(method, seed, i, replan_off=0.05)
    before = t.run(9000 if slow else 5000, c(), measure_from=6500 if slow else 2500, **FAIR)
    if not connected(before):
        return [False] + [np.nan] * 5
    options, robot, start = dict(FAIR), int(r.integers(11)), 7000.0 if slow else 4000.0
    if fault == "halt, radio off":
        options.update(switch_off=[(robot, start)], switch_on=[(robot, start + size)])
    elif fault.startswith("halt"):
        options.update(slow=[(robot, start, start + size, 0.0)])
        if "no phase memory" in fault:
            options.update(phase_memory=False, noise_dt=0.0)
    else:
        options.update({"noise" if fault == "speed noise" else "lost_meetings": size, "seed": seed + 1})
    q = t.run(start + 6000, c(), measure_from=start + 3000, **options)
    return [True, before.staleness, q.staleness, q.staleness_peak, q.staleness_peak < CUT, q.deviation / 60]


def sim_fault_jobs(quick):
    return [
        Job((f, x, m), range(3 if quick else 60), dict(method=m, fault=f, size=x))
        for f, x in SIM_FAULTS
        for m in (
            "max-consensus",
            "max repaired",
            "max repaired, slowed to 0.7",
            "average-consensus",
            "role-based",
            "waves, no reserve",
            "waves, 5% reserve",
        )
    ]


def show_sim_faults(rows):
    out = []
    for (fault, size, m), d in rows.items():
        ok = d["connected_before"] > 0
        still = ok & (d["connected_after"] > 0)
        if ok.any():
            out.append(
                [
                    fault,
                    size,
                    m,
                    "%d of %d" % (ok.sum(), len(ok)),
                    "%.2f" % (still.sum() / ok.sum()),
                    "%.0f" % d["staleness_before"][ok].mean(),
                    "%.0f" % d["staleness"][still].mean() if still.any() else "-",
                    mhz(d["deviation"][ok].mean()),
                ]
            )
    markdown(
        [
            "fault",
            "size (min or share)",
            "method",
            "connected before",
            "still connected",
            "mean staleness before",
            "after, survivors",
            "deviation (mHz)",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- other graphs
GRAPHS = {
    "chain 11": lambda s: paper11(s),
    "chain 30": lambda s: instances.chain(30, s),
    "tree 11 (radii .5-1, mixed directions)": lambda s: instances.tree(11, s),
    "tree 30": lambda s: instances.tree(30, s),
    "grid 3x4 circles": lambda s: instances.grid(4, 3, s),
    "grid 5x6 Lissajous, range .35": lambda s: instances.grid(6, 5, s, radius=0.35, shape="lissajous"),
    "random 12 Lissajous": lambda s: instances.random_graph(12, s),
    "random 30 Lissajous": lambda s: instances.random_graph(30, s),
    "tree 11, own speed limits": lambda s: instances.tree(11, s, own_limits=True),
}


def graph_run(seed, graph, method):
    t = team(GRAPHS[graph](seed))
    r = t.run(9000, rule(method, seed), measure_from=6500)
    return [connected(r, 900), r.staleness, r.staleness_peak, r.deviation / 60 / t.n, r.jain, r.informed_at, r.limit_slack < -1e-9]


def show_graphs(rows):
    out = []
    for (g, m), d in rows.items():
        ok = d["connected"] > 0
        mean = lambda c: "%.0f" % d[c][ok].mean() if ok.any() else "-"
        out.append(
            [
                g,
                m,
                "%.2f" % ok.mean(),
                mean("staleness"),
                mean("staleness_peak"),
                mhz(d["deviation_per_robot"].mean(), "%.3f"),
                mean("informed_at"),
                "%.2f" % d["limit_broken"].mean(),
            ]
        )
    markdown(
        [
            "instance",
            "rule",
            "connected",
            "mean staleness",
            "peak",
            "deviation per robot (mHz)",
            "everybody informed after (min)",
            "runs that ask for an impossible speed",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- ties, late teams, long chains
def tie_run(seed, frequencies):
    i = paper11(seed) if frequencies == "grid" else instances.chain(11, seed, grid=None)
    r = team(i).run(6000, "max", measure_from=4000)
    k = np.rint(i["preferred"] / GRID)
    return [frequencies == "grid" and (k == k.max()).sum() > 1, connected(r), r.heard_peak < CUT, r.staleness, r.heard]


def show_ties(rows):
    d = rows["grid"]
    tie, ok, normal = (d[c] > 0 for c in ("tie", "connected", "looks_normal"))
    markdown(
        ["max-consensus, chain of 11", "teams", "connected"],
        [
            ["frequencies on the 1e-4 Hz grid", len(ok), "%.2f" % ok.mean()],
            ["... no tie for the fastest", (~tie).sum(), "%.2f" % ok[~tie].mean()],
            ["... two or more equally fast", tie.sum(), "%.2f" % ok[tie].mean()],
            ["continuous frequencies, never equal", len(rows["continuous"]["seed"]), "%.3f" % (rows["continuous"]["connected"] > 0).mean()],
        ],
    )
    print(
        "\nNot connected, yet the plotted staleness looks normal: %.2f of all runs (plotted staleness %.1f min, connected runs %.1f)."
        % ((~ok & normal).mean(), d["heard"][~ok & normal].mean(), d["heard"][ok].mean())
    )
    print("Ten connected runs out of ten have probability %.3f in this model; ten normal-looking ones %.2f." % (ok.mean() ** 10, normal.mean() ** 10))


# Late or cut?  The longer run tells the two apart.  Rows in this event-driven simulator, grids in the world of fixed time steps: there, two robots
# that turn opposite ways and stay on the rim of their range make this simulator very slow.
LATE_ROWS = {
    "row of 11, frequencies on the 1e-4 Hz grid": lambda seed: team(paper11(seed)),
    "row of 11, continuous frequencies": lambda seed: team(instances.chain(11, seed, grid=None)),
}
LATE_GRIDS = {
    "7 x 7 grid, all turn alike, continuous": {},
    "7 x 7 grid, neighbours turn opposite ways, continuous": dict(directions="told"),
}
EARLY, LATE = 4000, 40000  # minutes


def late_run(seed, teams):
    """tie; connected after 4000 and after 40000 minutes; and, if not even then, the speeds of the parts as shares of the fastest."""
    if teams in LATE_GRIDS:
        lap = 1 / random_chain(seed, 49)[0].max()
        r = run_on_grid(7, 7, seed, "max-consensus", LATE / lap, (LATE - 1500) / lap, **LATE_GRIDS[teams])
        early = 0 <= r.informed_at < EARLY and r.staleness_t[EARLY - 1500 : EARLY].max() < CUT
        late = r.informed_at >= 0 and r.staleness_peak < CUT
        return [False, early, late, r.informed_at, "none" if late else "not recorded"]
    t = LATE_ROWS[teams](seed)
    early, late = (t.run(T, "max", measure_from=T - 1500) for T in (EARLY, LATE))
    shares = np.unique(np.round(late.speed_end / late.speed_end.max(), 9))[:-1]
    ratios = "+".join(str(Fraction(float(v)).limit_denominator(20)) for v in shares) or "equal"
    tie = (np.abs(t.preferred / t.preferred.max() - 1) < 1e-9).sum() > 1
    return [tie, connected(early), connected(late), late.informed_at, "none" if connected(late) else ratios]


def show_late(rows):
    out = []
    for name, d in rows.items():
        tie = d["tie"] > 0
        for text, some in (("", ~tie), (", two or more equally fast fastest robots", tie)):
            if some.any():
                count = lambda column: "%d of %d" % ((d[column][some] > 0).sum(), some.sum())
                left = Counter(d["speeds"][some & (d["connected_late"] == 0)].tolist())
                out.append(
                    [name + text, count("connected_early"), count("connected_late"), ", ".join(f"{k}: {v}" for k, v in left.most_common()) or "-"]
                )
    markdown(
        ["teams, published max-consensus without any errors", "connected after 4000 min", "after 40000 min", "speeds of the parts still separate"],
        out,
    )


def long_run(seed, n, frequencies):
    T = 60.0 * n + 9000
    r = team(instances.chain(n, seed, grid=GRID if frequencies == "grid" else None)).run(T, "max", measure_from=0.8 * T)
    return [connected(r, T / 3), r.staleness, r.informed_at]


def show_long(rows):
    out = []
    for (n, f), d in rows.items():
        ok = d["connected"] > 0
        out.append(
            [
                n,
                f,
                "%d of %d" % (ok.sum(), len(ok)),
                "%.0f (n/2 laps: %.0f)" % (d["staleness"][ok].mean(), int(n) / 2 / TOP) if ok.any() else "-",
                "%.0f" % d["informed_at"][ok].mean() if ok.any() else "-",
            ]
        )
    markdown(["n", "frequencies", "max-consensus connected", "mean staleness", "everybody informed after (min)"], out)


# ---------------------------------------------------------------------------------------------------------------- settings of the role-based re-implementation
WEIGHTS = ((0.3, 0.3, 0), (0.3, 0.3, 40), (0.03, 0, 0), (3, 0.3, 0), (0.3, 1, 0))


def role_run(seed, **weights):
    r = team(paper11(seed)).run(9000, rule("role-based", seed, **weights), measure_from=6500, sample_dt=5.0)
    return [r.heard_peak < CUT, connected(r), r.heard, r.deviation / 60, r.jain, r.staleness]


def role_jobs(quick):
    jobs = [
        Job((keep, s, b, e, "mean"), range(10 if quick else 200), dict(keep=keep, spread=s, balance=b, longest=e))
        for keep in (1.0, 0.8, 0.7, 0.5)
        for s, b, e in WEIGHTS
    ] + [Job((1.0, 0.3, 0.3, 0, v), range(10 if quick else 200), dict(virtual=v)) for v in ("min", "max", "random")]
    return jobs[::5] if quick else jobs


def show_role(rows):
    steady = lambda q: published(q, "role-based")[STEADY:].mean()
    paper = np.array([steady("stale"), steady("dev"), steady("jain")])
    out = []
    for key, d in rows.items():
        ok = d["kept"] > 0
        x = np.array([d[c][ok] for c in ("heard", "deviation", "jain")])
        z = (paper - x.mean(1)) / (x.std(1) / 3)
        out.append([*key, "%.1f" % x[0].mean(), mhz(x[1].mean()), "%.3f" % x[2].mean(), "%.1f" % (z**2).sum(), "%.2f" % (d["connected"] > 0).mean()])
    print(
        "published: staleness as plotted %.1f, deviation %.2f mHz, Jain %.3f; chi^2 = squared distance in standard errors of a 9-run mean\n"
        % (paper[0], 1e3 * paper[1], paper[2])
    )
    markdown(
        [
            "share of possible meetings kept",
            "weight of squared advances",
            "neighbour penalty",
            "edge limit (min; 0 = none)",
            "virtual nominal's speed",
            "staleness as plotted",
            "deviation (mHz)",
            "Jain",
            "chi^2 (3 numbers)",
            "connected",
        ],
        out,
    )


TABLES = [
    Table(
        "fig8",
        "The IROS paper's Fig. 8: published curves against our re-implementation",
        ("method",),
        ("kept", "informed", "heard", "deviation", "jain", "effective_at", "highest", "staleness"),
        fig8_batch,
        lambda quick: [Job((m,), range(3 if quick else 60), dict(method=m)) for m in RULES],
        show_fig8,
        "1",
    ),
    Table("steady", "Steady state on the calibrated family", ("method",), STEADY_COLUMNS, steady_run, steady_jobs, show_steady, "1"),
    Table(
        "faults",
        "Faults in the event-driven simulator, waves timed centrally (K=4)",
        ("fault", "size", "method"),
        ("connected_before", "staleness_before", "staleness", "staleness_peak", "connected_after", "deviation"),
        sim_fault_run,
        sim_fault_jobs,
        show_sim_faults,
        "7",
    ),
    Table(
        "graphs",
        "The IROS paper's rules on other graphs and loops",
        ("graph", "method"),
        ("connected", "staleness", "staleness_peak", "deviation_per_robot", "jain", "informed_at", "limit_broken"),
        graph_run,
        lambda quick: [Job((g, m), range(2 if quick else 40), dict(graph=g, method=m)) for g in GRAPHS for m in RULES],
        show_graphs,
        "2",
    ),
    Table(
        "ties",
        "Why max-consensus loses teams: ties for the fastest speed",
        ("frequencies",),
        ("tie", "connected", "looks_normal", "staleness", "heard"),
        tie_run,
        lambda quick: [Job((f,), range(40 if quick else 400), dict(frequencies=f)) for f in ("grid", "continuous")],
        show_ties,
        "1",
    ),
    Table(
        "late-or-cut",
        "Published max-consensus: which teams are late and which stay separated",
        ("teams",),
        ("tie", "connected_early", "connected_late", "informed_at", "speeds"),
        late_run,
        lambda quick: (
            [Job((name,), range(6 if quick else 300), dict(teams=name)) for name in LATE_ROWS]
            + [Job((name,), range(1 if quick else 40), dict(teams=name)) for name in LATE_GRIDS]
        ),
        show_late,
        "1",
    ),
    Table(
        "long-chains",
        "Max-consensus on long chains",
        ("n", "frequencies"),
        ("connected", "staleness", "informed_at"),
        long_run,
        lambda quick: [
            Job((n, f), range(2 if quick else 10), dict(n=n, frequencies=f))
            for n in ((30,) if quick else (30, 100, 300))
            for f in ("grid", "continuous")
        ],
        show_long,
        "1",
    ),
    Table(
        "role-settings",
        "How much the role-based re-implementation depends on its free settings",
        ("keep", "spread", "balance", "longest", "virtual"),
        ("kept", "connected", "heard", "deviation", "jain", "staleness"),
        role_run,
        role_jobs,
        show_role,
        "1",
    ),
]


# ---------------------------------------------------------------------------------------------------------------- the figure
def _sums(work):
    method, seeds = work
    runs = [r for r in (fig8_team(s, method) for s in seeds) if r.heard_peak < CUT]
    x = np.array([[r.heard_t[:SAMPLES], r.deviation_t[:SAMPLES] / 60, r.jain_t[:SAMPLES]] for r in runs])
    return len(x), x.sum(0), (x**2).sum(0)


def fig8_curves(runs=600, processes=2):
    """{method: (mean curves, standard deviations over runs)}, each 3 x 1800: staleness as plotted, deviation, Jain."""
    from multiprocessing import get_context

    out = {}
    with get_context().Pool(processes) as pool:
        for m in RULES:
            parts = pool.map(_sums, [(m, range(a, min(a + 20, runs))) for a in range(0, runs, 20)])
            count, total, squares = (sum(p[k] for p in parts) for k in range(3))
            mean = total / count
            out[m] = mean, np.sqrt(np.maximum(squares / count - mean**2, 0))
    return out


def draw_fig8(curves, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    grey, theirs, ours = "#5c5c5c", "#191919", "#2370cd"
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 9,
            "axes.edgecolor": "#cfcfcf",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelcolor": grey,
            "xtick.color": grey,
            "ytick.color": grey,
        }
    )
    fig, axes = plt.subplots(3, 3, figsize=(11, 7.2), sharex="col")
    t = np.arange(SAMPLES) * 5
    for column, m in enumerate(RULES):
        mean, sd = curves[m]
        keep = t <= (9000 if m == "average-consensus" else 2000)
        for row, (q, label, unit) in enumerate(
            (("stale", "staleness as plotted (min)", 1), ("dev", "total deviation (mHz)", 1e3), ("jain", "Jain's fairness", 1))
        ):
            ax, x, band = axes[row, column], mean[row][keep] * unit, 2 * sd[row][keep] * unit / 10**0.5
            ax.fill_between(t[keep], x - band, x + band, color=ours, alpha=0.2, lw=0)
            ax.plot(t[keep], x, color=ours, lw=2)
            ax.plot(t[keep], published(q, m)[:SAMPLES][keep] * unit, color=theirs, lw=1)
            ax.grid(axis="y", color="#ececec", lw=0.7)
            ax.set_axisbelow(True)
            ax.set_ylim(0, 1.02 if q == "jain" else None)
            if row == 0:
                ax.set_title(m, loc="left", fontsize=10.5, fontweight="bold")
            if column == 0:
                ax.set_ylabel(label)
            if row == 2:
                ax.set_xlabel("time (min)")
    handles = [
        plt.Line2D([], [], color=theirs, lw=1),
        plt.Line2D([], [], color=ours, lw=2),
        plt.Rectangle((0, 0), 1, 1, color=ours, alpha=0.2, lw=0),
    ]
    fig.legend(
        handles,
        [
            "Cha and Shell, Fig. 8 (read from the vector art, mean of 9-10 runs)",
            "our re-implementation, mean over seeds",
            "$\\pm$2 standard errors of a 10-run mean",
        ],
        loc="upper center",
        ncol=3,
        frameon=False,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=130)
