"""The tables about timetables of whole laps for a poor radio, and about the self-test with which a robot finds out that it has become slow.
11 touching loops in a row and speed noise 2 % unless a table varies them, preferred speeds .00035-.0015 Hz.  The settings were chosen on seeds from
600000 on, what the graphs are compared with on seeds from 700000 on."""

import numpy as np

from .methods import GENTLE_LAPS, NO_TRIM, QUIET, REPAIRED, TRIM_ENDS, WHOLE_LAPS, make_team, run
from .protocol import HALT, LOST
from .runner import CUT, Job, Table, above_and_cut, markdown, old_share, unique

SEEDS = 800000
MILLI = "%.2f"  # deviations in this file are printed in mHz
NOISE = 0.02
BURST_LAPS = 3  # mean length of a spell in which a link is dead, in laps of the fastest robot

CASES = {  # share of the meetings lost, in bursts?, number of teams
    "20% lost": (0.2, False, 200),
    "40% lost": (0.4, False, 200),
    "20% lost, in bursts": (0.2, True, 200),
    "40% lost, in bursts": (0.4, True, 200),
    "none lost": (0.0, False, 100),
    "5% lost": (0.05, False, 100),
    "10% lost": (0.1, False, 100),
}
OURS, GENTLE, WAVES = "whole laps", "whole laps, gentle", "waves, K = 4, 5% reserve"
RULE, RULE_ENDS, COMMON = "max repaired", "max repaired, trim used up", "one common speed, timed by the protocol"
SPEEDS = (1, 0.9, 0.8, 0.7, 0.6)
ALLOWED = (1.2, 1.45, 1.7)
RIVALS = {  # three families of common speeds; the best of all is the rival
    **{(RULE, x): dict(REPAIRED, slow=x) for x in SPEEDS},
    **{(RULE_ENDS, x): dict(TRIM_ENDS, slow=x) for x in SPEEDS},
    **{(COMMON, x): dict(WHOLE_LAPS, whole_laps=2, planned_staleness=x) for x in ALLOWED},
}
QUIET_WAVES = WAVES + ", no waiting and no search"
METHODS = {
    (GENTLE, "-"): GENTLE_LAPS,
    (OURS, "-"): WHOLE_LAPS,
    (WAVES, "-"): dict(reserve=0.05),
    (QUIET_WAVES, "-"): dict(QUIET, reserve=0.05),
    **RIVALS,
}


def radio(seed, lost, bursts):
    """The same options for every method.  Bursts are given in laps here and in minutes there."""
    lap = 1 / make_team("random", 11, seed)[0].max()
    return dict(lost_meetings=lost, burst=BURST_LAPS * lap if bursts else 0)


# ---------------------------------------------------------------------------------------------------------------- less deviation at equal staleness
COLUMNS = (
    "informed_at",
    "staleness",
    "staleness_peak",
    "old_share",
    "deviation",
    "table_staleness",
    "table_deviation",
    "issued",
    "wrongly_dropped",
    "agreed",
)
FROM = 4000


def radio_run(seed, case, method, x):
    r = run("random", 11, seed, METHODS[method, x], T=13000, measure_from=FROM, noise=NOISE, **radio(seed, *CASES[case][:2]))
    r["old_share"] = old_share(r, FROM)
    return [r[c] for c in COLUMNS]


def radio_jobs(quick):
    return [
        Job((case, m, x), range(SEEDS, SEEDS + (2 if quick else teams)), dict(case=case, method=m, x=x))
        for case, (_, _, teams) in CASES.items()
        for m, x in METHODS
        if not quick or (case == "20% lost" and x in ("-", 0.7, 1.45))
    ]


def least_deviation(points, staleness):
    """Least deviation on the line through (staleness, deviation) points at a staleness of at most `staleness`; inf if every point is staler."""
    points, best = sorted(points), np.inf
    for k, (s, d) in enumerate(points):
        if s <= staleness:
            best = min(best, d)
            if k + 1 < len(points) and points[k + 1][0] > staleness:
                s1, d1 = points[k + 1]
                best = min(best, d + (d1 - d) * (staleness - s) / (s1 - s))
    return best


def ratios(rows, case, ours, families=(RULE, RULE_ENDS, COMMON)):
    """Deviation of `ours` over that of the best common speed that is at most as stale, team by team; nan: no tested common speed is as fresh.
    A common speed counts only in the teams that it does not cut."""
    d, out = rows[case, ours, "-"], []
    for k in range(len(d["seed"])):
        lines = [
            [(r["staleness"][k], r["deviation"][k]) for (c, m, _), r in rows.items() if c == case and m == family and r["old_share"][k] < 0.5]
            for family in families
        ]
        rival = min(least_deviation(line, d["staleness"][k]) for line in lines)
        out.append(d["deviation"][k] / rival if np.isfinite(rival) else np.nan)
    return np.array(out)


def show_radio(rows):
    out, versus = [], []
    for (case, m, x), d in rows.items():
        name = m if x == "-" else f"{m}, slowed to {x}" if m != COMMON else f"{m}, {x} times as stale as the fastest"
        out.append(
            [
                case,
                name,
                "%.0f" % np.median(d["informed_at"]),
                "%.0f" % np.median(d["staleness"]),
                MILLI % (1e3 * d["deviation"].mean()),
                *above_and_cut(d).split("; "),
                "-" if m.startswith("max") else "%.1f" % d["wrongly_dropped"].mean(),
            ]
        )
        if x == "-":
            q = ratios(rows, case, m)
            known = q[~np.isnan(q)]
            if not len(known):
                continue
            rng = np.random.default_rng(0)
            medians = [np.median(rng.choice(known, len(known))) for _ in range(2000)]
            alone = [r[~np.isnan(r)] for r in (ratios(rows, case, m, (f,)) for f in (RULE, RULE_ENDS, COMMON))]
            versus.append(
                [
                    case,
                    m,
                    "%.3f [%.3f, %.3f]" % (np.median(known), *np.percentile(medians, [2.5, 97.5])),
                    *("%.2f" % np.median(r) if len(r) else "-" for r in alone),
                    "%d of %d" % ((known < 1).sum(), len(known)),
                    "%.2f" % known.max(),
                    np.isnan(q).sum(),
                ]
            )
    print("deviation divided by that of the best common speed that is at most as stale in the mean, team by team\n")
    markdown(
        [
            "meetings",
            "method",
            "median ratio [95% interval]",
            "against max repaired alone",
            "with trim used up alone",
            "common speed of the protocol alone",
            "better in",
            "worst team",
            "left out: no common speed as fresh",
        ],
        versus,
    )
    print("\nthe runs behind it, minutes 4000 to 13000\n")
    markdown(
        [
            "meetings",
            "method",
            "everybody informed after (min), median",
            "mean staleness, median",
            "deviation (mHz)",
            "teams above 600 min at some time",
            "for at least half of the time",
            "live neighbours given up, per run",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- one robot in trouble
EVENT = 4000
EVENTS = {  # what happens: minutes, share of the commanded speed; shares of meetings lost
    "half speed for good": ((HALT, 1e6, 0.5), (0, 0.2, 0.4)),
    "0.7 of its speed for good": ((HALT, 1e6, 0.7), (0, 0.2)),
    "0.9 of its speed for good": ((HALT, 1e6, 0.9), (0, 0.4)),
    "0.95 of its speed for good": ((HALT, 1e6, 0.95), (0, 0.4)),
    "half speed for 600 min": ((HALT, 600, 0.5), (0, 0.2)),
    "dies": ((LOST, 0, 0), (0, 0.2)),
}
SMALL = ("0.9 of its speed for good", "0.95 of its speed for good")  # is a loss that the self-test hardly sees harmful?  Whole laps only
TROUBLED = {
    GENTLE: GENTLE_LAPS,
    OURS: WHOLE_LAPS,
    "whole laps, no self-test": dict(WHOLE_LAPS, self_test=0),
    "waves, K = 4, 5% reserve, self-test": dict(reserve=0.05, self_test=1),
    WAVES: dict(reserve=0.05),
    RULE: REPAIRED,
    RULE + ", slowed to 0.7": dict(REPAIRED, slow=0.7),
    RULE_ENDS: TRIM_ENDS,
    RULE_ENDS + ", slowed to 0.7": dict(TRIM_ENDS, slow=0.7),
}
TROUBLE_COLUMNS = ("peak_before", "highest", "minutes_above", "staleness", "staleness_peak", "old_share", "deviation", "issued", "wrongly_dropped")


def trouble_run(seed, event, lost, method):
    """highest, minutes_above: from the event to the end, 6000 minutes later; staleness, old_share, deviation: the last 3000 minutes."""
    kind, a, b = EVENTS[event][0]
    robot = int(np.random.default_rng(1000 + seed).integers(1, 10))  # not at an end of the row
    r = run("random", 11, seed, TROUBLED[method], [(EVENT, kind, robot, a, b)], T=10000, measure_from=7000, noise=NOISE, lost_meetings=lost)
    s = r.staleness_t
    r.update(peak_before=s[EVENT - 1000 : EVENT].max(), highest=s[EVENT:].max(), minutes_above=(s[EVENT:] > CUT).sum(), old_share=old_share(r, 7000))
    return [r[c] for c in TROUBLE_COLUMNS]


def trouble_jobs(quick):
    return [
        Job((e, lost, m), range(SEEDS + 1000, SEEDS + 1000 + (1 if quick else 50 if e in SMALL else 100)), dict(event=e, lost=lost, method=m))
        for e in EVENTS
        for lost in EVENTS[e][1]
        for m in TROUBLED
        if not (e == "dies" and "self-test" in m)
        if not (e in SMALL and "whole" not in m)
        if not quick or (lost == 0 and "whole" in m)
    ]


def show_trouble(rows):
    out = []
    for (event, lost, m), d in rows.items():
        well = d["peak_before"] < CUT
        d = {c: x[well] for c, x in d.items()}
        above = d["minutes_above"] > 0
        out.append(
            [
                event,
                "%g%%" % (100 * float(lost)),
                m,
                "%d of %d" % (above.sum(), well.sum()),
                "%.0f" % np.median(d["minutes_above"][above]) if above.any() else "-",
                "%.0f" % d["highest"].max(),
                "%.0f" % np.median(d["staleness"]),
                MILLI % (1e3 * d["deviation"].mean()),
                *above_and_cut(d).split("; "),
            ]
        )
    markdown(
        [
            "one inner robot, from minute 4000 on",
            "meetings lost",
            "method",
            "above 600 min at some time after the event",
            "for how many minutes (median)",
            "highest staleness of all teams",
            "last 3000 min: mean staleness",
            "deviation (mHz)",
            "above 600 min at some time",
            "for at least half of the time",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- false alarms of the self-test
def alarm_run(seed, noise, method, test):
    options = dict(TROUBLED[method], self_test=int(test == "on"))
    r = run("random", 11, seed, options, T=13000, measure_from=FROM, noise=noise)
    return [r.staleness, r.deviation, r.issued, old_share(r, FROM)]


def alarm_jobs(quick):
    return [
        Job((z, m, test), range(SEEDS, SEEDS + (1 if quick else 200 if z == 0.05 else 100)), dict(noise=z, method=m, test=test))
        for z in (0.02, 0.05, 0.1, 0.2)
        for m in (GENTLE, OURS, WAVES)
        for test in ("off", "on")
        if m != GENTLE or z == 0.05
        if not quick or z == 0.05
    ]


def show_alarms(rows):
    out = []
    for z, m in unique(k[:2] for k in rows):
        off, on = rows[z, m, "off"], rows[z, m, "on"]
        out.append(
            [
                "%g%%" % (100 * float(z)),
                m,
                len(on["seed"]),
                *("%.0f" % np.median(d["staleness"]) for d in (off, on)),
                *("%.3f" % (1e3 * d["deviation"].mean()) for d in (off, on)),
                "%+.1f%%" % (100 * (on["deviation"].mean() / off["deviation"].mean() - 1)),
                *("%.1f" % d["issued"].mean() for d in (off, on)),
                *(above_and_cut(d) for d in (off, on)),
            ]
        )
    markdown(
        [
            "speed noise, nobody slow",
            "method",
            "teams",
            "mean staleness without the self-test",
            "with it",
            "deviation (mHz) without",
            "with it",
            "difference",
            "timetables issued, per run, without",
            "with it",
            "teams above 600 min at some time; for at least half of it, without",
            "with it",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- rows of other lengths
LENGTHS = {5: 100, 20: 40, 40: 10}  # robots: teams


def length_run(seed, n, method, x):
    """old_share: here the share of minutes with news older than 600 min * n / 11 (at least 600), because news needs longer in a longer row."""
    r = run("random", n, seed, METHODS[method, x], T=16000, measure_from=8000, noise=NOISE, lost_meetings=0.2)
    r["old_share"] = (r.staleness_t[8000:] > CUT * max(1, n / 11)).mean()
    return [r[c] for c in COLUMNS]


def length_jobs(quick):
    return [
        Job((n, m, x), range(SEEDS + 3000, SEEDS + 3000 + (1 if quick else teams)), dict(n=n, method=m, x=x))
        for n, teams in LENGTHS.items()
        for m, x in METHODS
        if not quick or (n == 20 and x == "-" and m != OURS) or (n == 40 and m == RULE_ENDS)
    ]


def show_lengths(rows):
    out = []
    for (n, m, x), d in rows.items():
        if x != "-":
            continue
        q = ratios(rows, n, m)
        out.append(
            [
                n,
                m,
                len(q),
                "%.2f" % np.nanmedian(q) if np.isfinite(q).any() else "-",
                "%d of %d" % ((q < 1).sum(), np.isfinite(q).sum()),
                "%.2f" % np.nanmax(q) if np.isfinite(q).any() else "-",
                "%.0f" % np.median(d["informed_at"]),
                "%.0f" % np.median(d["staleness"]),
                MILLI % (1e3 * d["deviation"].mean()),
                (d["old_share"] > 0).sum(),
                (d["old_share"] >= 0.5).sum(),
            ]
        )
    markdown(
        [
            "robots in the row",
            "method",
            "teams",
            "deviation divided by that of the best common speed as stale, median",
            "better in",
            "worst team",
            "everybody informed after (min), median",
            "mean staleness, median",
            "deviation (mHz)",
            "teams above 600 min x robots / 11 at some time (5 robots: 600)",
            "for at least half of the time",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- trees, rings, graphs with loops
RULE_BARE = "max repaired, no trim"
ON_GRAPHS = {
    "waves, K = 3": dict(reserve=0.05, K=3),
    "waves, K = 4": dict(reserve=0.05),
    "waves, K = 4, no waiting and no search": dict(QUIET, reserve=0.05),
    "waves, K = 6": dict(reserve=0.05, K=6),
    RULE: REPAIRED,
    RULE_ENDS: TRIM_ENDS,
    RULE_BARE: NO_TRIM,
    RULE_BARE + ", slowed to 0.7": dict(NO_TRIM, slow=0.7),
    "whole laps, gentle (ring cut open)": GENTLE_LAPS,
}
GRAPH_COLUMNS = ("informed_at", "staleness", "staleness_peak", "old_share", "deviation", "wrongly_dropped")


def graph_run(seed, graph, mixed, lost, method):
    r = run((graph, dict(mixed=mixed)), 11, seed, ON_GRAPHS[method], T=10000, measure_from=FROM, noise=NOISE, lost_meetings=lost)
    r["old_share"] = old_share(r, FROM)
    return [r[c] for c in GRAPH_COLUMNS]


def graph_jobs(quick):
    return [
        Job(
            (graph, "mixed" if mixed else "all the same way", lost, m),
            range(SEEDS + 2000, SEEDS + 2000 + (1 if quick else 100)),
            dict(graph=graph, mixed=mixed, lost=lost, method=m),
        )
        for mixed in (False, True)
        for graph in ("tree", "ring", "loops")
        for lost in (0, 0.2, 0.4)
        for m in ON_GRAPHS
        if graph == "ring" or "cut open" not in m
        if not quick or lost == 0.4
    ]


def show_graphs(rows):
    print("median mean staleness [teams above 600 minutes at some time; for at least half of the time], 100 teams per cell, minutes 4000 to 10000\n")
    out = []
    for graph, turning, lost in unique(k[:3] for k in rows):
        cells = [rows.get((graph, turning, lost, m)) for m in ON_GRAPHS]
        out.append(
            [turning, graph, "%g%%" % (100 * float(lost))]
            + ["-" if d is None else "%.0f [%s]" % (np.median(d["staleness"]), above_and_cut(d)) for d in cells]
        )
    markdown(["robots turn", "graph", "meetings lost", *ON_GRAPHS], out)
    print("\ndeviation (mHz), mean over the three kinds of graphs\n")
    groups = unique((k[1], k[2]) for k in rows)
    out = []
    for m in ON_GRAPHS:
        d = [np.concatenate([x["deviation"] for k, x in rows.items() if k[1:] == (*g, m)] or [np.array([np.nan])]).mean() for g in groups]
        out.append([m, *(MILLI % (1e3 * x) for x in d)])
    markdown(["method", *("%s, %g%% lost" % (turning, 100 * float(lost)) for turning, lost in groups)], out)


TABLES = [
    Table(
        "poor-radio",
        "Timetables of whole laps against the best common speed, with lost meetings",
        ("meetings", "method", "setting"),
        COLUMNS,
        radio_run,
        radio_jobs,
        show_radio,
        "40",
    ),
    Table(
        "poor-radio-trouble",
        "Timetables of whole laps: one robot becomes slow or dies",
        ("event", "lost", "method"),
        TROUBLE_COLUMNS,
        trouble_run,
        trouble_jobs,
        show_trouble,
        "13",
    ),
    Table(
        "self-test",
        "Does the self-test raise false alarms?",
        ("noise", "method", "self_test"),
        ("staleness", "deviation", "issued", "old_share"),
        alarm_run,
        alarm_jobs,
        show_alarms,
        "9",
    ),
    Table(
        "poor-radio-rows",
        "Timetables of whole laps in rows of 5, 20 and 40 robots, 20% of the meetings lost",
        ("robots", "method", "setting"),
        COLUMNS,
        length_run,
        length_jobs,
        show_lengths,
        "40",
    ),
    Table(
        "poor-radio-graphs",
        "Waves and the repaired rule with lost meetings on trees, rings and graphs with loops",
        ("graph", "robots_turn", "lost", "method"),
        GRAPH_COLUMNS,
        graph_run,
        graph_jobs,
        show_graphs,
        "20",
    ),
]
