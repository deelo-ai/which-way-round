"""The tables about the leaderless protocol and its rivals.  Chains of 11 touching loops unless stated otherwise."""

from functools import partial

import numpy as np

from . import protocol as net
from .protocol import HALT, LOST, simulate
from .methods import (
    BAD_STARTS,
    FAULTS,
    LAUNCH_BIT,
    METHODS,
    REPAIRED,
    START_VARIANTS,
    TRIM_ENDS,
    breaker_case,
    changing_preferences,
    fault,
    make_team,
    run,
    run_bad_start,
)
from .runner import CUT, Job, Table, above_and_cut, markdown, mhz, number, old_share, times, unique

K6 = dict(K=6, region_share=0.6, reserve=0.03)
BASIC = (
    "informed_at",
    "extra_laps",
    "all_met_at",
    "staleness",
    "staleness_peak",
    "deviation",
    "deviation_of_rates",
    "table_staleness",
    "table_deviation",
    "version",
    "agreed",
    "smallest_table",
    "lap",
    "settled_at",
)
LOSSY = (*BASIC, "old_share")  # for the tables in which news can be old for a while


def basic(seed, team, n=11, columns=BASIC, **options):
    """settled_at: from then on staleness stays below 1.1 times its peak over the last quarter of the run."""
    r = run(team, n, seed, **options)
    s = r.staleness_t
    above = np.nonzero(s > 1.1 * s[-(len(s) // 4) - (len(s) % 4 > 0) :].max())[0]
    r["settled_at"] = -1 if r.informed_at < 0 else float(above[-1] + 1) if len(above) else 0.0
    r["old_share"] = old_share(r, options["measure_from"])
    return [r[c] for c in columns]


lossy = partial(basic, columns=LOSSY)


def survivors(d):
    """Teams whose news is never older than CUT within the measured window."""
    return d["staleness_peak"] < CUT


COUNTS = "[teams above 600 minutes at some time; for at least half of the time]"
CELL = f"median mean staleness / 95th percentile of peak staleness, over teams that never pass 600 minutes {COUNTS}"


def staleness_cell(d, needed=20):
    """median mean staleness / 95th percentile of the peak over the survivors [the two counts of runner.above_and_cut]"""
    ok = survivors(d)
    text = "%.0f / %.0f" % (np.median(d["staleness"][ok]), np.percentile(d["staleness_peak"][ok], 95)) if ok.sum() >= needed else "-"
    return text + (above_and_cut(d, " [%d; %d]") if (~ok).any() else "")


# ---------------------------------------------------------------------------------------------------------------- start-up on growing teams
def startup_jobs(quick):
    size = {5: (300, 4000), 11: (1000, 4000), 20: (200, 5000), 40: (60, 7000), 80: (16, 9000)}
    return [
        Job((n, m), range(min(teams, 4) if quick else teams), dict(team="random", n=n, method=m, T=T, measure_from=T - 1500))
        for n, (teams, T) in size.items()
        if not (quick and n > 20)
        for m in ("average-consensus", "max-consensus", "max repaired", "waves", "waves, launch bit")
        if n <= 40 or m != "average-consensus"
    ]


def show_startup(rows):
    out = []
    for (n, m), d in rows.items():
        ok, median, p95, worst = times(d["informed_at"])
        average = m.startswith("average")
        cut = (d["staleness_peak"] > (2 * int(n) + 12) * d["lap"]).sum()
        out.append(
            [
                f"{n} ({len(ok)})",
                m,
                median,
                p95,
                worst,
                (~ok).sum(),
                "not settled" if average else cut,
                "%.0f" % (60 * d["extra_laps"][ok].mean()) if ok.any() else "-",
                "-" if average or not ok.any() else number(np.median(d["settled_at"][ok])),
            ]
        )
    markdown(
        [
            "n (teams)",
            "method",
            "full information: median",
            "p95",
            "worst",
            "never",
            "out of contact at the end",
            "extra laps by then, whole team",
            "settled",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- all methods on the calibrated family
def connected_jobs(quick):
    long, short = dict(T=9000, measure_from=6500), dict(T=4000, measure_from=2500)
    methods = [
        ("average-consensus", "-", long),  # needs longer to settle
        ("max-consensus", "-", short),
        ("max repaired", "-", short),
        ("max repaired, launch bit", "-", short),
        ("role-based", "-", long),
        ("waves", 4, short),
        ("waves, launch bit", 4, short),
        ("waves, launch bit", 3, dict(short, K=3)),
        ("waves, launch bit, regions, 3% reserve", 6, dict(short, **K6)),
        ("waves, launch bit, regions, 3% reserve", 8.25, dict(short, **{**K6, "K": 8.25})),
        ("K=1 (one common speed), 5% reserve", 1, short),
    ]
    plain = lambda m: m.replace(", regions, 3% reserve", "")
    return [Job((m, K), range(10 if quick else 300), dict(team="calibrated", method=plain(m), **o)) for m, K, o in methods]


def show_connected(rows):
    out = []
    for (m, K), d in rows.items():
        ok, median, p95, _ = times(d["informed_at"])
        good = ok & survivors(d)
        _, a, b, _ = times(d["informed_at"][good])
        out.append(
            [
                m,
                K,
                f"{good.sum()} of {len(ok)}",
                median,
                p95,
                a,
                b,
                "%.0f" % np.median(d["staleness"][good]),
                "%.0f" % np.median(d["staleness_peak"][good]),
                mhz(d["deviation"][good].mean()),
            ]
        )
    markdown(
        [
            "method",
            "K",
            "connected",
            "full information (min), all teams: median",
            "p95",
            "connected teams: median",
            "p95",
            "mean staleness",
            "median peak",
            "deviation (mHz)",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- against role-based accommodation
ROLE_COLUMNS = ("informed", "staleness", "staleness_peak", "deviation", "heard", "heard_peak")


def role_run(seed, **options):
    r = run("calibrated", 11, seed, **options)
    return [r.informed_at >= 0, r.staleness, r.staleness_peak, r.deviation, r.get("heard", r.staleness), r.get("heard_peak", r.staleness_peak)]


def role_jobs(quick):
    waves = lambda **o: dict(method="waves, launch bit", T=4000, measure_from=2500, **o)
    return [
        Job((m, K), range(12 if quick else 300), o)
        for m, K, o in (
            ("role-based", "-", dict(method="role-based", T=9000, measure_from=6500)),
            ("waves", 4, waves(K=4)),
            ("waves", 5, waves(**{**K6, "K": 5})),
            ("waves", 6, waves(**K6)),
            ("waves", 8.25, waves(**{**K6, "K": 8.25})),
        )
    ]


def show_role(rows):
    r = rows["role-based", "-"]
    informed, shown, out = (r["informed"] > 0) & survivors(r), r["heard_peak"] < CUT, []
    for (m, K), d in rows.items():
        if m == "waves":
            gentler = d["deviation"] < r["deviation"]
            a, b = (gentler & (d["staleness"] < r["staleness"]))[informed], (gentler & (d["heard"] < r["heard"]))[shown]
            out.append(
                [
                    f"K={K}" + ("" if K == "4" else ", regions, 3% reserve"),
                    "%.0f%% of %d" % (100 * a.mean(), len(a)),
                    "%.0f%% of %d" % (100 * b.mean(), len(b)),
                    "%.0f" % d["staleness"].mean(),
                    mhz(d["deviation"].mean()),
                ]
            )
    markdown(
        [
            "online waves",
            "fresher (mean) and less deviation than role-based: teams in which role-based connects",
            "all runs the IROS paper would keep, staleness as plotted",
            "mean staleness",
            "deviation (mHz)",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- against slowing max-consensus down
SLOWER = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5)
FRONTIER_WAVES = {
    "K=1 reserve=0.05": dict(K=1, reserve=0.05),
    "K=1": dict(K=1),
    "K=2": dict(K=2),
    "K=3": dict(K=3),
    "K=4": dict(K=4),
    "K=4.25 region share=0.6": dict(K=4.25, region_share=0.6),
    "K=6": dict(K=6),
    "K=6.25 region share=0.6": dict(K=6.25, region_share=0.6),
    "K=8.25 region share=0.6": dict(K=8.25, region_share=0.6),
}


def frontier_jobs(quick):
    teams = range(12 if quick else 150)
    return [
        Job((f, "waves", x), teams, dict(team=f, method={**LAUNCH_BIT, **o}, T=3500, measure_from=2000))
        for f in ("random", "calibrated")
        for x, o in FRONTIER_WAVES.items()
    ] + [
        Job((f, "max repaired, slowed", x), teams, dict(team=f, method=dict(REPAIRED, slow=x), T=7000, measure_from=5000))
        for f in ("random", "calibrated")
        for x in SLOWER
    ]


def show_frontier(rows):
    for family in unique(k[0] for k in rows):
        rival = {float(k[2]): d for k, d in rows.items() if k[0] == family and k[1] != "waves"}
        connected = lambda x: survivors(rival[x]) & (rival[x]["informed_at"] >= 0)
        speeds = [x for x in sorted(rival) if connected(x).mean() > 0.9]
        ok = np.all([connected(x) for x in speeds], 0)
        print(f"\nfamily {family} ({ok.sum()} of {len(ok)} teams: those in which the slowed rival connects at every speed)\n")
        slowest_dev = np.array([rival[x]["deviation"][ok] for x in speeds])

        def rival_deviation(column, target):
            """Least deviation of the rival at a staleness of at most `target`; staleness goes as 1 / speed, deviation is interpolated."""
            fresh, out = rival[1.0][column][ok], []
            for k in range(ok.sum()):
                shares = np.linspace(max(min(1.0, fresh[k] / target[k]), speeds[0]), 1, 60)
                out.append(np.interp(shares, speeds, slowest_dev[:, k]).min())
            return np.array(out)

        out = [
            [
                "max repaired, slowed to %g" % x,
                "%.0f" % np.median(rival[x]["staleness"][ok]),
                "%.0f" % np.median(rival[x]["staleness_peak"][ok]),
                mhz(rival[x]["deviation"][ok].mean()),
                "",
                "",
                "",
                "",
            ]
            for x in reversed(speeds)
        ]
        for (f, kind, x), d in rows.items():
            if f == family and kind == "waves":
                dev, line = d["deviation"][ok], []
                for column in ("staleness", "staleness_peak"):
                    r = rival_deviation(column, d[column][ok])
                    line += [mhz(r.mean()), "%.2f; %.0f%%" % (dev.mean() / r.mean(), 100 * (dev < r).mean())]
                out.append(
                    ["waves " + x, "%.0f" % np.median(d["staleness"][ok]), "%.0f" % np.median(d["staleness_peak"][ok]), mhz(dev.mean()), *line]
                )
        markdown(
            [
                "method",
                "mean staleness",
                "peak",
                "deviation (mHz)",
                "rival slowed to the same mean staleness: deviation",
                "ratio; waves gentler in",
                "rival slowed to the same peak: deviation",
                "ratio; waves gentler in",
            ],
            out,
        )


# ---------------------------------------------------------------------------------------------------------------- noise
NOISE = (0, 0.02, 0.05, 0.1, 0.2)


def noise_jobs(quick):
    elsewhere = (
        "max repaired, launch bit",
        "waves, launch bit",
        "waves K=4.25, regions, 3% reserve",
        "waves, re-timed when speeds change",
        "waves, 5% reserve, self-test",  # table `self-test`
        "max repaired, no trim",  # this one and the next: tables_poor_radio.py
        "waves, 5% reserve, no waiting and no search",
        "whole laps",
        "whole laps, gentle",
    )
    methods = [m for m in METHODS if m not in elsewhere]
    return [
        Job((f, z, m), range(20 if quick else 100), dict(team=f, method=m, T=7000, measure_from=4000, noise=z))
        for f in ("random", "calibrated")
        for z in NOISE
        for m in methods
        if (f == "calibrated" or m != "role-based") and (f == "random" or "no phase memory" not in m)
        if not quick
        or (
            f == "random"
            and z in (0.05, 0.2)
            and m in ("max repaired", "max repaired, trim used up, 20% reserve", "waves, 5% reserve", "waves, 15% reserve")
        )
    ]


def show_noise(rows):
    for family in unique(k[0] for k in rows):
        levels = unique(k[1] for k in rows if k[0] == family)
        print(f"\nfamily {family}: {CELL}\n")
        out = []
        for m in unique(k[2] for k in rows if k[0] == family):
            at5 = rows[family, "0.05", m]
            ok = survivors(at5)
            out.append([m, *(staleness_cell(rows[family, z, m]) for z in levels), mhz(at5["deviation"][ok].mean()) if ok.sum() >= 20 else "-"])
        markdown(["method", *("%g%%" % (100 * float(z)) for z in levels), "deviation (mHz) at 5%"], out)
    rng = np.random.default_rng(0)
    band = lambda x, f: np.percentile([f(x[rng.integers(0, len(x), len(x))]) for _ in range(4000)], [2.5, 97.5])
    print("\nwaves (5% reserve) minus repaired max-consensus on the same teams, with bootstrapped 95% intervals\n")
    out = []
    for family, z in unique(k[:2] for k in rows):
        a, b = rows[family, z, "waves, 5% reserve"], rows[family, z, "max repaired"]
        ok, name = survivors(a) & survivors(b), "%s, %g%%" % (family, 100 * float(z))
        if ok.sum() < 20:
            out.append([name, "rival above 600 min at some time in %d of %d" % ((~survivors(b)).sum(), len(ok)), ""])
            continue
        s, d = (a["staleness"] - b["staleness"])[ok], 1e3 * (a["deviation"] - b["deviation"])[ok]
        out.append(
            [
                "%s (%d teams)" % (name, ok.sum()),
                "%+.1f [%.1f, %.1f]" % (np.median(s), *band(s, np.median)),
                "%+.2f [%.2f, %.2f]" % (d.mean(), *band(d, np.mean)),
            ]
        )
    markdown(["family, noise", "median of the difference in mean staleness (min)", "mean difference in deviation (mHz)"], out)


# ---------------------------------------------------------------------------------------------------------------- halts, losses, returns
FAULT_COLUMNS = ("peak_before", "recovery_min", "worst_after", "staleness_end", "staleness_peak_end", "deviation_before", "deviation_end")


def fault_run(seed, team, method, name):
    events = fault(name, seed)
    r = run(team, 11, seed, method, events, T=7000, measure_from=6000, noise=0.02)
    s, d = r.staleness_t, r.deviation_t
    # normal = the last 1000 minutes before the fault; for a robot that joins late, the end of the run
    normal = s[2000:3000].max() if name != "joins late" else s[6000:].max()
    above = np.nonzero(s[int(events[-1][0]) :] > 1.15 * normal)[0]
    recovery = above[-1] + 1 if len(above) else 0
    return [
        normal,
        recovery if recovery < 3000 and r.informed_at >= 0 else -1,
        s[3000:].max(),
        s[6000:].mean(),
        s[6000:].max(),
        d[2000:3000].mean(),
        d[6000:].mean(),
    ]


def fault_jobs(quick):
    methods = (
        "max-consensus",
        "max repaired",
        "max repaired, trim used up",
        "max repaired, 10% reserve",
        "role-based",
        "waves",
        "waves, 5% reserve",
        "waves K=6, regions, 3% reserve",
        "K=1 (one common speed), 5% reserve",
    )
    return [
        Job((f, e, m), range(3 if quick else 100), dict(team=f, method=m, name=e))
        for f in ("random", "calibrated")
        for e in FAULTS
        for m in methods
        if m != "role-based" or (f == "calibrated" and e != "lost for good")
        if not quick or (f == "calibrated" and m in ("max repaired", "waves, 5% reserve"))
    ]


def show_faults(rows):
    for family in unique(k[0] for k in rows):
        methods = unique(k[2] for k in rows if k[0] == family)
        print(f"\nfamily {family}: teams back / teams in working order before; median / 95th percentile of the minutes needed\n")
        out = []
        for e in unique(k[1] for k in rows):
            line = [e]
            for m in methods:
                d = rows.get((family, e, m))
                if d is None:
                    line.append("not run")
                    continue
                t = d["recovery_min"][d["peak_before"] < CUT]
                back = t[t >= 0]
                line.append("%d/%d; %s" % (len(back), len(t), "%.0f / %.0f" % (np.median(back), np.percentile(back, 95)) if len(back) else "-"))
            out.append(line)
        markdown(["event", *methods], out)


# ---------------------------------------------------------------------------------------------------------------- bad starts
START_COLUMNS = ("info_after_last_launch", "all_met_laps", "staleness_peak", "table_staleness", "informed_at", "last_launch", "slow_speed_allowed")


def start_run(seed, kind, variant):
    r = run_bad_start(kind, seed, variant)
    after = lambda t: t - r.last_launch
    return [
        after(r.informed_at) if r.informed_at >= 0 else -1,
        after(r.all_met_at) / r.lap if r.all_met_at >= 0 else 1e9,
        r.staleness_peak,
        r.table_staleness,
        r.informed_at,
        r.last_launch,
        r.slow_speed_allowed,
    ]


def start_jobs(quick):
    return [Job((k, v), range(3 if quick else 500), dict(kind=k, variant=v)) for k in BAD_STARTS for v in START_VARIANTS]


def show_starts(rows):
    def info(d):
        _, median, _, worst = times(d["info_after_last_launch"])
        return f"{median} / {worst}"

    def met(x):
        return ("never" if x.max() > 1e8 else "%.1f" % x.max()) + " [%d]" % (x > 4).sum()

    out = []
    for kind in unique(k[0] for k in rows):
        none, bit, longer, rival = (rows[kind, v] for v in START_VARIANTS)
        allowed = longer["slow_speed_allowed"] > 0
        note = (
            ""
            if allowed.all()
            else "; worst %.2f in the %d teams that may drive at 3/4 of the common speed"
            % (longer["all_met_laps"][allowed].max(initial=0), allowed.sum())
        )
        out.append(
            [
                kind,
                info(none),
                info(bit),
                met(bit["all_met_laps"]),
                info(longer),
                met(longer["all_met_laps"]) + note,
                "%d / %d of %d" % ((rival["info_after_last_launch"] < 0).sum(), (rival["staleness_peak"] > CUT).sum(), len(rival["seed"])),
                info(rival),
            ]
        )
    print("full information: median / worst, minutes after the last launch; neighbours met: worst, laps at the common speed [teams above 4]\n")
    markdown(
        [
            "start",
            "waves, no bit: information",
            "bit held 4.1 laps: information",
            "neighbours met",
            "bit held longer: information",
            "neighbours met",
            "repaired max-consensus: never informed / above 600 min",
            "information",
        ],
        out,
    )
    waves = [d for (_, v), d in rows.items() if v != "max repaired"]
    count = lambda f: sum(int(f(d).sum()) for d in waves)
    print(
        "\nAll %d wave runs: never informed %d, above 600 min %d, peak above 1.25 x own timetable %d."
        % (
            sum(len(d["seed"]) for d in waves),
            count(lambda d: d["info_after_last_launch"] < 0),
            count(lambda d: d["staleness_peak"] > CUT),
            count(lambda d: d["staleness_peak"] > 1.25 * d["table_staleness"]),
        )
    )


# ---------------------------------------------------------------------------------------------------------------- lost meetings, clocks, changing speeds
LOSSES = {"lost_meetings": (0, 0.05, 0.1, 0.2, 0.4), "one_sided": (0.1, 0.2, 0.4), "phase_error": (0.005, 0.01, 0.02, 0.04)}


def lossy_jobs(quick):
    return [
        Job((k, x, m), range(20 if quick else 100), dict(team="random", method=m, T=7000, measure_from=4000, noise=0.02, **{k: x}))
        for k, sizes in LOSSES.items()
        for x in sizes
        for m in ("max repaired", "waves, 5% reserve", "waves K=6, regions, 3% reserve")
        if not quick or (k == "lost_meetings" and x <= 0.05)
    ]


def show_lossy(rows):
    names = dict(lost_meetings="whole meetings lost", one_sided="meetings in which only one side hears", phase_error="error of own phase, sd in laps")
    methods = unique(k[2] for k in rows)
    print(f"{CELL}\n")
    markdown(["fault", "size", *methods], [[names[f], x, *(staleness_cell(rows[f, x, m]) for m in methods)] for f, x in unique(k[:2] for k in rows)])


# When to give up a neighbour, and whether to give it a second chance.  The settings were chosen on seeds 10000-10349; these teams are others.
SHORT_RULE, RULE = "3 periods, no second chance", "8 periods, second chance after two misses in a row (the rule)"
PATIENCE = {
    SHORT_RULE: dict(missed_periods=3, chance_after=0),
    "6 periods, no second chance": dict(missed_periods=6, chance_after=0),
    "8 periods, no second chance": dict(missed_periods=8, chance_after=0),
    "16 periods, no second chance": dict(missed_periods=16, chance_after=0),
    "8 periods, second chance after every miss": dict(missed_periods=8, chance_after=1),
    RULE: dict(missed_periods=8, chance_after=2),
    "the rule, K = 3": dict(K=3),
    "the rule, K = 6": dict(K=6),
    "the rule, K = 6, regions, 3% reserve": K6,
    "max repaired": REPAIRED,
    "max repaired, slowed to 0.7": dict(REPAIRED, slow=0.7),
    "max repaired, slowed to 0.6": dict(REPAIRED, slow=0.6),
}
PATIENCE_CASES = {  # share of the meetings lost, does a robot die, family, number of teams
    "20% lost": (0.2, False, "random", 200),
    "40% lost": (0.4, False, "random", 600),
    "40% lost, calibrated": (0.4, False, "calibrated", 200),
    "a robot dies": (0, True, "random", 200),
    "a robot dies, 20% lost": (0.2, True, "random", 200),
}
PATIENCE_COLUMNS = (
    "staleness",
    "staleness_peak",
    "deviation",
    "wrongly_dropped",
    "released_after",
    "period",
    "deviation_before",
    "deviation_after",
    "old_share",
)


def period(options, r):
    """Minutes from one wave to the next, as the timetable has it (without the slow sweep); max-consensus has none."""
    return np.nan if "method" in options else options.get("K", 4) * r.lap / (1 - options.get("reserve", 0))


def patience_run(seed, rule, case):
    """released_after: minutes from the death of a robot until its last neighbour has given it up.  deviation_after: over the 600 minutes after it."""
    lost, dies, team, _ = PATIENCE_CASES[case]
    options = {**({} if "max" in rule else METHODS["waves, 5% reserve"]), **PATIENCE[rule]}
    events = fault("lost for good", seed) if dies else ()
    r = run(team, 11, seed, options, events, T=7000, measure_from=4000, noise=0.02, lost_meetings=lost)
    d = r.deviation_t
    return [
        r.staleness,
        r.staleness_peak,
        r.deviation,
        r.wrongly_dropped,
        r.released_at - 3000 if dies and r.released_at >= 0 else np.nan,
        period(options, r),
        d[2000:3000].mean(),
        d[3000:3600].mean(),
        old_share(r, 4000),
    ]


def patience_jobs(quick):
    return [
        Job((rule, case), range(20000, 20000 + (4 if quick else teams)), dict(rule=rule, case=case))
        for rule in PATIENCE
        for case, (_, dies, _, teams) in PATIENCE_CASES.items()
        if not (dies and "max" in rule)
    ]


def show_patience(rows):
    print(f"mean staleness; deviation (mHz) over teams that never pass 600 minutes {COUNTS}; live neighbours given up, per run\n")
    lossy = [c for c, (_, dies, _, _) in PATIENCE_CASES.items() if not dies]
    out = []
    for rule in unique(k[0] for k in rows):
        line = [rule]
        for case in lossy:
            d = rows[rule, case]
            ok = survivors(d)
            mean = "%.0f; %s" % (np.median(d["staleness"][ok]), mhz(d["deviation"][ok].mean())) if ok.sum() >= 3 else "-"
            line += [mean + above_and_cut(d, " [%d; %d]")]
            line += ["-" if "max" in rule else "%.2f" % d["wrongly_dropped"].mean()]
        out.append(line)
    markdown(["rule", *(x for c in lossy for x in ("%s (%d teams)" % (c, len(rows[RULE, c]["seed"])), "given up"))], out)
    print("\none robot dies: until its last neighbour has given it up\n")
    out = []
    for (rule, case), d in rows.items():
        if PATIENCE_CASES[case][1]:
            t, periods = d["released_after"], d["released_after"] / d["period"]
            gone = ~np.isnan(t)
            out.append(
                [
                    rule,
                    "%g%%" % (100 * PATIENCE_CASES[case][0]),
                    "%.0f / %.0f" % (np.median(t[gone]), t[gone].max()),
                    "%.1f / %.1f" % (np.median(periods[gone]), periods[gone].max()),
                    (~gone).sum(),
                    "%s / %s" % (mhz(d["deviation_before"].mean()), mhz(d["deviation_after"].mean())),
                ]
            )
    markdown(
        [
            "rule",
            "meetings lost",
            "minutes: median / worst",
            "periods of the timetable: median / worst",
            "never",
            "deviation (mHz) in the 1000 min before / the 600 min after",
        ],
        out,
    )


# What this patience costs.  A robot dies, on graphs where the others stay connected or not, or drives too slowly from now on.
TROUBLE = {  # family, event at t = 4000
    "one robot at half speed for good, chain": ("random", (HALT, 1e6, 0.5)),
    "one robot at 0.7 of its speed for good, chain": ("random", (HALT, 1e6, 0.7)),
    "one robot dies, tree": (("tree", dict(mixed=False)), (LOST, 0, 0)),
    "one robot dies, ring": (("ring", dict(mixed=False)), (LOST, 0, 0)),
    "one robot dies, loops": (("loops", dict(mixed=False)), (LOST, 0, 0)),
}
NOTICED, ENDS = RULE + ", self-test", "max repaired, trim used up"
TOLD = ENDS + ", all know of the slow robot from the start"
TROUBLE_RULES = {  # with a slow robot the last two are the strongest form of the rival that we know; after a death on rings and loops the plain one is
    **{rule: PATIENCE[rule] for rule in (SHORT_RULE, "8 periods, no second chance", RULE)},
    NOTICED: dict(self_test=1),
    **{rule: PATIENCE[rule] for rule in ("max repaired", "max repaired, slowed to 0.7")},
    ENDS: TRIM_ENDS,
    ENDS + ", slowed to 0.7": dict(TRIM_ENDS, slow=0.7),
    TOLD: TRIM_ENDS,
}
TROUBLE_COLUMNS = ("peak_before", "peak_after", "staleness", "staleness_peak", "deviation", "released_after", "period", "old_share")


def trouble_run(seed, event, rule):
    """peak_before: last 1000 minutes before the event; peak_after: from the event to the end; staleness, deviation: last 2000 minutes."""
    team, (kind, a, b) = TROUBLE[event]
    options = {**({} if "max" in rule else METHODS["waves, 5% reserve"]), **TROUBLE_RULES[rule]}
    robot = int(np.random.default_rng(1000 + seed).integers(*((1, 10) if team == "random" else (0, 11))))  # on the chain an inner one
    window = dict(T=10000, measure_from=8000, noise=0.02)
    if rule == TOLD:  # the slow robot asks its wheels for more, up to its new limit; in favour of the rule everybody may drive half as slowly
        preferred, phase, lo, hi, links = make_team(team, 11, seed)
        hi[robot] *= b
        r = simulate(preferred, phase, links, lo=0.5 * lo, hi=hi, seed=seed, **options, **window)
    else:
        r = run(team, 11, seed, options, [(4000, kind, robot, a, b)], **window)
    return [
        r.staleness_t[3000:4000].max(),
        r.staleness_t[4000:].max(),
        r.staleness,
        r.staleness_peak,
        r.deviation,
        r.released_at - 4000 if r.released_at >= 0 else np.nan,
        period(options, r),
        old_share(r, 8000),
    ]


def trouble_jobs(quick):
    teams = lambda e: 3 if quick else 600 if TROUBLE[e][0] == "random" else 200
    return [
        Job((e, m), range(30000, 30000 + teams(e)), dict(event=e, rule=m))
        for e in TROUBLE
        for m in TROUBLE_RULES
        if m not in (NOTICED, TOLD) or TROUBLE[e][1][0] == HALT
    ]


def show_trouble(rows):
    print("a robot that is too slow from t = 4000 on; the last 2000 of 10000 min, teams in working order before the event\n")
    out, dead = [], []
    for (event, rule), d in rows.items():
        well = d["peak_before"] < CUT
        d = {c: x[well] for c, x in d.items()}
        ok = survivors(d)
        if TROUBLE[event][1][0] == HALT:
            left = {c: d[c][ok] if ok.any() else np.array([np.nan]) for c in ("staleness", "deviation")}
            out.append(
                [
                    event,
                    rule,
                    "%d of %d" % ((~ok).sum(), len(ok)),
                    (d["old_share"] >= 0.5).sum(),
                    "%.0f" % np.median(left["staleness"]),
                    mhz(left["deviation"].mean()),
                ]
            )
            continue
        t, p, peak = d["released_after"], d["released_after"] / d["period"], d["peak_after"]
        wave = "max" not in rule
        dead.append(
            [
                event,
                rule,
                "%.0f / %.0f" % (np.nanmedian(t), np.nanmax(t)) if wave else "-",
                "%.1f / %.1f; %d" % (np.nanmedian(p), np.nanmax(p), (p > 9.4).sum()) if wave else "-",
                "%.0f / %.0f / %.0f" % (np.median(peak), np.percentile(peak, 95), peak.max()),
                "%d of %d" % ((peak > CUT).sum(), len(peak)),
                "%d" % (~ok).sum(),
                "%d" % (d["old_share"] >= 0.5).sum(),
            ]
        )
    markdown(
        [
            "event",
            "rule",
            "teams above 600 min at some time",
            "for at least half of the time",
            "mean staleness, teams that never pass 600 min",
            "deviation (mHz), same teams, all robots",
        ],
        out,
    )
    print("\na robot that dies at t = 4000: until its last neighbour has given it up, and the peak staleness of the others from then to t = 10000\n")
    markdown(
        [
            "event",
            "rule",
            "let go after (min): median / worst",
            "in periods: median / worst; teams above 9.4",
            "peak staleness (min): median / p95 / worst",
            "teams above 600 min at some time",
            "in the last 2000 min",
            "for at least half of these",
        ],
        dead,
    )


def clock_jobs(quick):
    return [
        Job((x,), range(4 if quick else 100), dict(team="random", method="waves", T=7000, measure_from=4000, clock_drift=x))
        for x in (0, 1e-5, 1e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2)
    ]


def show_clocks(rows):
    markdown(
        ["clock rate error up to", "mean staleness", "median peak", "worst peak", "deviation (mHz)"],
        [
            [
                x,
                "%.0f" % np.median(d["staleness"]),
                "%.0f" % np.median(d["staleness_peak"]),
                "%.0f" % d["staleness_peak"].max(),
                mhz(d["deviation"].mean()),
            ]
            for x, d in rows.items()
        ],
    )


def changing_run(seed, method):
    return basic(seed, "random", method=method, events=changing_preferences("random", 11, seed), T=6000, measure_from=1500)


def changing_jobs(quick):
    return [
        Job((m,), range(5 if quick else 100), dict(method=m))
        for m in ("average-consensus", "max-consensus", "max repaired", "waves", "waves, re-timed when speeds change")
    ]


def show_changing(rows):
    markdown(
        ["method", "mean staleness", "peak: median / p95", "deviation (mHz)", "timetables issued one after the other"],
        [
            [
                m,
                "%.0f" % np.median(d["staleness"]),
                "%.0f / %.0f" % (np.median(d["staleness_peak"]), np.percentile(d["staleness_peak"], 95)),
                mhz(d["deviation"].mean()),
                "%.1f" % d["version"].mean(),
            ]
            for m, d in rows.items()
        ],
    )


# ---------------------------------------------------------------------------------------------------------------- trees and loops
def graph_jobs(quick):
    jobs = []
    for kind, n, mixed, ratio, teams in (
        ("tree", 11, False, 1, 100),
        ("tree", 11, True, 1, 100),
        ("tree", 11, False, 1.6, 100),
        ("tree", 11, True, 1.6, 100),
        ("ring", 11, False, 1, 100),
        ("loops", 11, True, 1, 100),
        ("tree", 25, True, 1.3, 40),
        ("loops", 25, True, 1.3, 40),
    ):
        for m in (
            "max-consensus",
            "max repaired",
            "max repaired, trim used up, 20% reserve",
            "max repaired, no trim",
            "waves, 5% reserve",
            "waves K=4.25, regions, 3% reserve",
        ):
            if not quick or (n == 11 and m in ("max repaired", "waves, 5% reserve")):
                jobs.append(
                    Job(
                        (kind, n, "mixed" if mixed else "same", ratio, m),
                        range(4 if quick else teams),
                        dict(team=(kind, dict(mixed=mixed, limit_ratio=ratio)), n=n, method=m, T=7000, measure_from=4500, noise=0.02),
                    )
                )
    return jobs


def show_graphs(rows):
    out = []
    for (kind, n, turning, ratio, m), d in rows.items():
        ok, median, p95, _ = times(d["informed_at"])
        out.append(
            [
                f"{kind} {n}, {turning} directions, x{ratio}" if turning == "mixed" else f"{kind} {n}, one direction, x{ratio}",
                m,
                "%d / %s of %d" % ((~ok).sum(), above_and_cut(d, "%d / %d"), len(ok)),
                f"{median} / {p95}",
                "%.0f" % np.median(d["staleness"]),
                "%.0f / %.0f" % (np.median(d["staleness_peak"]), np.percentile(d["staleness_peak"], 95)),
                mhz(d["deviation"].mean()),
            ]
        )
    markdown(
        [
            "graph, n, limits",
            "method",
            "never informed / above 600 min at some time / for at least half of it",
            "full information: median / p95",
            "mean staleness",
            "peak: median / p95",
            "deviation (mHz)",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- the breaker
CASE = (
    "noise",
    "clock_drift",
    "bias",
    "region_share",
    "K",
    "reserve",
    "pattern_laps",
    "retime_bin",
    "exact_rate",
    "lost_meetings",
    "one_sided",
    "phase_error",
)
BREAKER_COLUMNS = (
    "n",
    "graph",
    "limit_ratio",
    "mixed",
    "events",
    *CASE,
    "lap",
    "staleness",
    "staleness_peak",
    "table_staleness",
    "deviation",
    "table_deviation",
    "version",
    "agreed",
    "longest_silence",
    "table_infeasible",
)


def breaker_run(seed, lossy):
    case, about = breaker_case(seed, lossy)
    r = net.simulate(**case)
    return [
        len(case["preferred"]),
        about["kind"],
        about["limit_ratio"],
        about["mixed"],
        len(case["events"]),
        *(case[k] for k in CASE),
        1 / case["hi"].min(),
        r.staleness,
        r.staleness_peak,
        r.table_staleness,
        r.deviation,
        r.table_deviation,
        r.version,
        r.agreed,
        r.longest_silence,
        r.table_infeasible,
    ]


def breaker_jobs(quick):
    return [
        Job(("reliable meetings",), range(60000, 60040 if quick else 64000), dict(lossy=False)),
        Job(("lossy meetings",), range(70000, 70040 if quick else 73000), dict(lossy=True)),
    ]


def show_breaker(rows):
    many = lambda d: d["K"] >= 3
    lost = lambda d: d["lost_meetings"] + d["one_sided"]
    noisy = lambda d: d["noise"] + d["bias"] > 0
    groups = {
        "reliable meetings": {
            "K >= 3, all": many,
            "K >= 3, reserve or no noise": lambda d: many(d) & ((d["reserve"] > 0) | ~noisy(d)),
            "K >= 3, noise without reserve": lambda d: many(d) & (d["reserve"] == 0) & noisy(d),
            "K <= 2, all": lambda d: ~many(d),
        },
        "lossy meetings": {
            "K >= 3, no meeting lost, own phase wrong by 0-.005 laps": lambda d: many(d) & (lost(d) == 0) & (d["phase_error"] < 0.01),
            "K >= 3, no meeting lost, own phase wrong by .02 laps": lambda d: many(d) & (lost(d) == 0) & (d["phase_error"] > 0.01),
            "K >= 3, 5% of the meetings lost and / or 10% one-sided": lambda d: many(d) & (d["lost_meetings"] < 0.1) & (lost(d) > 0),
            "K >= 3, 20% lost, 0 or 10% one-sided": lambda d: many(d) & (d["lost_meetings"] > 0.1),
            "K <= 2, all": lambda d: ~many(d),
        },
    }
    for name, d in rows.items():
        print(f"\n{name}, {len(d['seed'])} cases\n")
        ratio = d["staleness_peak"] / np.maximum(d["table_staleness"], 1e-9)
        sick, out = d["staleness_peak"] > (d["n"] + 2 * d["K"] + 4) * d["lap"], []
        for text, select in groups[name].items():
            g = select(d)
            seeds = ["%d" % s for s in d["seed"][g & sick]]
            out.append(
                [
                    text,
                    g.sum(),
                    str(len(seeds)) + (" (seeds %s)" % ", ".join(seeds) if 0 < len(seeds) < 12 else ""),
                    *("%.1f%%" % (100 * (ratio[g] > z).mean()) if g.any() else "-" for z in (1.25, 1.5, 2)),
                ]
            )
        markdown(["cases", "number", "never healed (peak > n+2K+4 laps of the slowest robot)", "peak > 1.25 x timetable", "> 1.5 x", "> 2 x"], out)


# ---------------------------------------------------------------------------------------------------------------- one timetable in the end?
SLOW_COLUMNS = ("informed_at", "staleness", "staleness_peak", "table_staleness", "agreed")


def slow_run(seed, K):
    r = run(("tree", {}), 10, seed, dict(K=K, reserve=0.05), T=5000, measure_from=4000, noise=0.01)
    return [r[c] for c in SLOW_COLUMNS]


def slow_jobs(quick):
    return [Job((K,), range(5 if quick else 1000), dict(K=K)) for K in (4, 3, 2, 1)]


def show_slow(rows):
    out = []
    for K, d in rows.items():
        ok = d["informed_at"] >= 0
        t = np.where(ok, d["informed_at"], 1e6)
        q = lambda p: number(np.percentile(t, p)) if np.percentile(t, p) < 5000 else "never"
        out.append([K, len(ok), q(50), q(95), q(99), q(100), (~ok).sum(), (d["agreed"] == 0).sum(), (d["staleness_peak"] > 250).sum()])
    markdown(
        [
            "K",
            "teams",
            "full information: median",
            "p95",
            "p99",
            "worst",
            "never fully informed",
            "not all on one timetable after 5000 min",
            "peak above 250 min in the last 1000 min",
        ],
        out,
    )


# ---------------------------------------------------------------------------------------------------------------- hand-over to the final timetable
def handover_run(seed):
    r = run("random", 11, seed, "waves, launch bit", T=2500, measure_from=1500)
    return [r.staleness_t[int(r.informed_at) + 100 : 1200].max() / r.staleness_peak]


def show_handover(rows):
    for _, d in rows.items():
        x = d["overshoot"]
        markdown(
            ["teams", "largest staleness while settling / final peak: median", "p90", "p95", "worst", "teams within 5% of the final peak"],
            [[len(x), *("%.2f" % v for v in np.percentile(x, [50, 90, 95, 100])), (x < 1.05).sum()]],
        )


# ---------------------------------------------------------------------------------------------------------------- independent replay
REPLAY = {
    "chain": ("random", "waves", {}),
    "chain, launch bit": ("random", "waves, launch bit", {}),
    "chain, regions": ("random", "waves K=4.25, regions, 3% reserve", {}),
    "chain, 10% noise": ("random", "waves, 5% reserve", dict(noise=0.1)),
    "calibrated chain": ("calibrated", "waves", {}),
    "max repaired": ("random", "max repaired", {}),
    "max repaired, 5% noise": ("random", "max repaired", dict(noise=0.05)),
    "tree": (("tree", dict(limit_ratio=1.4)), "waves", {}),
    "loops": (("loops", dict(limit_ratio=1.2)), "waves", dict(region_share=0.6)),
}
REPLAY_COLUMNS = ("peak", "peak_replayed", "staleness", "staleness_replayed", "deviation", "deviation_replayed", "fastest", "slowest")


def replay(phase, dt, links, preferred, lo, hi, radius=0.25, gap=0.02):
    """Takes only recorded phases: places both circles of every contact in the plane, finds who is in range, propagates time stamps, checks speeds."""
    m, n = phase.shape
    speed = np.diff(phase, axis=0) / dt
    near = []
    for a, b, phase_a, phase_b, same_way in links:  # frame: a's circle around the origin, b's circle to its right
        ta, tb = 2 * np.pi * (phase[:, a] - phase_a), 2 * np.pi * (phase[:, b] - phase_b) * (-1 if same_way else 1)
        A = np.stack([np.cos(ta), np.sin(ta)], 1)
        B = np.stack([2 + gap + np.cos(np.pi + tb), np.sin(np.pi + tb)], 1)
        near.append(np.linalg.norm(A - B, axis=1) <= radius)
    near, newest, staleness = np.array(near), np.full((n, n), -np.inf), np.empty(m)
    for k in range(m):
        np.fill_diagonal(newest, k * dt)
        for e in np.nonzero(near[:, k])[0]:
            a, b = links[e][:2]
            newest[a] = newest[b] = np.maximum(newest[a], newest[b])
        staleness[k] = k * dt - max(newest.min(), 0)
    return staleness, np.abs(speed - preferred).sum(1) / 60, (speed / hi).max(), (speed / lo).min()


def replay_run(seed, name):
    family, method, options = REPLAY[name]
    preferred, _, lo, hi, links = make_team(family, 11, seed)
    r = run(family, 11, seed, method, T=3000, measure_from=2000, record_every=1, **options)
    s, d, fastest, slowest = replay(r.phase_t, 0.05, links, preferred, lo, hi)
    return [r.staleness_peak, s[40000:].max(), r.staleness, s[40000:].mean(), r.deviation, d[40000:].mean(), fastest, slowest]


def show_replay(rows):
    markdown(
        ["runs", "seed", "peak staleness: simulator / replay", "mean staleness", "deviation (mHz)", "fastest / upper limit", "slowest / lower limit"],
        [
            [
                name,
                "%d" % d["seed"][k],
                "%.2f / %.2f" % (d["peak"][k], d["peak_replayed"][k]),
                "%.2f / %.2f" % (d["staleness"][k], d["staleness_replayed"][k]),
                "%.3f / %.3f" % (1e3 * d["deviation"][k], 1e3 * d["deviation_replayed"][k]),
                "%.6f" % d["fastest"][k],
                "%.3f%s" % (d["slowest"][k], " (speed errors may do this)" if "noise" in name else ""),
            ]
            for name, d in rows.items()
            for k in range(len(d["seed"]))
        ],
    )


# ---------------------------------------------------------------------------------------------------------------- the launch bit, from geometry
def first_meeting(q, same_way, grid, radius=0.25, gap=0.02, dt=1 / 2000):
    """Two unit circles, one robot at full speed, the other at q / (q + 1) of it; grid^2 starting phases.  Laps of the fast robot until they meet."""
    r = np.random.default_rng(0)
    a = (np.arange(grid) + 0.5) / grid
    A, B = (z.ravel() for z in np.meshgrid(a, a))
    A, B = A + r.random(A.size) / grid, B + r.random(B.size) / grid
    met, live, k = np.full(A.size, np.inf), np.arange(A.size), 2 * np.pi
    for step in range(int((q + 1.02) / dt)):
        t = step * dt
        x, y = k * (A[live] + t), k * (B[live] + q / (q + 1) * t)  # contact at angle 0 of robot A, at angle pi of robot B
        near = (np.cos(x) - (2 + gap - np.cos(y))) ** 2 + (np.sin(x) + (-1 if same_way else 1) * np.sin(y)) ** 2 <= radius**2
        met[live[near]] = t
        live = live[~near]
    return met


def random_speeds_meeting(pairs=40000, dt=1 / 400, laps=45):
    """Without the bit: both drive at a random speed U[.45, 1], redrawn after about 3.5 laps."""
    r = np.random.default_rng(1)
    phase, speed, until = r.random((2, pairs)), r.uniform(0.45, 1, (2, pairs)), 3.5 * r.uniform(0.75, 1.25, (2, pairs))
    met, k = np.full(pairs, np.inf), 2 * np.pi
    for step in range(int(laps / dt)):
        t = step * dt
        d2 = (np.cos(k * phase[0]) - (2.02 - np.cos(k * phase[1]))) ** 2 + (np.sin(k * phase[0]) + np.sin(k * phase[1])) ** 2
        met[(d2 <= 0.0625) & np.isinf(met)] = t
        redraw = t >= until
        speed = np.where(redraw, r.uniform(0.45, 1, speed.shape), speed)
        until = np.where(redraw, t + 3.5 * r.uniform(0.75, 1.25, speed.shape), until)
        phase += speed * dt
    return met


BIT = {
    "bit, slow robot at 3/4": (3, False, 300, 0.0770791),
    "bit, slow robot at 2/3": (2, False, 300, 0.0770791),
    "same direction at the contact, 9/10": (9, True, 120, 0.0393708 / 2),
    "same direction at the contact, 12/13": (12, True, 120, 0.0393708 / 2),
}


def bit_run(seed, name):
    if name == "no bit":
        met = random_speeds_meeting()
        return [
            len(met),
            np.nan,
            np.nan,
            met[np.isfinite(met)].max(),
            met[np.isfinite(met)].mean(),
            np.isinf(met).mean(),
            *((met > z).mean() for z in (5, 10, 15, 20)),
        ]
    q, same_way, grid, half_width = BIT[name]
    met = first_meeting(q, same_way, grid)
    return [len(met), q + 1, 2 * (2 * q + 1) * half_width, met.max(), met[np.isfinite(met)].mean(), np.isinf(met).mean(), *[np.nan] * 4]


def show_bit(rows):
    out = []
    for name, d in rows.items():
        d = {k: v[0] for k, v in d.items()}
        later = (
            "; still unmet after 5/10/15/20 laps: " + "/".join("%.1f%%" % (100 * d["after_%d" % z]) for z in (5, 10, 15, 20))
            if name == "no bit"
            else ""
        )
        out.append(
            [
                name,
                "%d" % d["pairs"],
                number(d["condition"], "%.3f", "-"),
                number(d["bound"], "%.0f", "-"),
                number(d["worst"], "%.3f"),
                "%.2f" % d["mean"],
                "%.4f%s" % (d["unmet"], later),
            ]
        )
    markdown(
        [
            "launch",
            "starting pairs",
            "condition 2(2q+1) x half width (guaranteed if >= 1)",
            "bound (laps)",
            "worst (laps)",
            "mean",
            "share that had not met",
        ],
        out,
    )


TABLES = [
    Table(
        "connected", "All methods on the family calibrated to the IROS paper's Fig. 8", ("method", "K"), BASIC, basic, connected_jobs, show_connected, "2"
    ),
    Table("startup", "Start-up of teams of 5 to 80 robots", ("n", "method"), BASIC, basic, startup_jobs, show_startup, "3"),
    Table(
        "frontier",
        "Waves against max-consensus slowed to the same staleness",
        ("family", "method", "x"),
        BASIC,
        basic,
        frontier_jobs,
        show_frontier,
        "2",
    ),
    Table(
        "versus-role",
        "Waves against role-based accommodation on both metrics at once",
        ("method", "K"),
        ROLE_COLUMNS,
        role_run,
        role_jobs,
        show_role,
        "1",
    ),
    Table("noise", "Speed noise", ("family", "noise", "method"), LOSSY, lossy, noise_jobs, show_noise, "8"),
    Table("recovery", "Halts, losses, returns, late joins", ("family", "event", "method"), FAULT_COLUMNS, fault_run, fault_jobs, show_faults, "7"),
    Table("bad-starts", "Starts chosen to hurt", ("start", "variant"), START_COLUMNS, start_run, start_jobs, show_starts, "8"),
    Table("lossy", "Lost and one-sided meetings, unknown own phase", ("fault", "size", "method"), LOSSY, lossy, lossy_jobs, show_lossy, "3"),
    Table(
        "patience",
        "When to give up a neighbour that does not come",
        ("rule", "case"),
        PATIENCE_COLUMNS,
        patience_run,
        patience_jobs,
        show_patience,
        "12",
    ),
    Table(
        "trouble",
        "What patience costs: a robot that dies or stays slow",
        ("event", "rule"),
        TROUBLE_COLUMNS,
        trouble_run,
        trouble_jobs,
        show_trouble,
        "20",
    ),
    Table("clocks", "Clocks that run at different rates", ("clock_drift",), BASIC, basic, clock_jobs, show_clocks, "1"),
    Table("changing-speeds", "Preferred speeds that change under way", ("method",), BASIC, changing_run, changing_jobs, show_changing, "1"),
    Table(
        "trees-and-loops",
        "Trees, rings and trees with extra links, 2% noise",
        ("graph", "n", "directions", "limit_ratio", "method"),
        LOSSY,
        lossy,
        graph_jobs,
        show_graphs,
        "4",
    ),
    Table("breaker", "Everything at once, at random", ("meetings",), BREAKER_COLUMNS, breaker_run, breaker_jobs, show_breaker, "6"),
    Table("one-timetable", "Does the team end with one timetable?", ("K",), SLOW_COLUMNS, slow_run, slow_jobs, show_slow, "3"),
    Table(
        "hand-over",
        "Staleness while the clusters turn into the final timetable",
        ("teams",),
        ("overshoot",),
        handover_run,
        lambda quick: [Job(("chain of 11",), range(20 if quick else 200), {})],
        show_handover,
        "1",
    ),
    Table(
        "launch-bit",
        "How soon two neighbours meet, from geometry alone",
        ("launch",),
        ("pairs", "bound", "condition", "worst", "mean", "unmet", "after_5", "after_10", "after_15", "after_20"),
        bit_run,
        lambda quick: [Job((name,), [0], dict(name=name)) for name in ([*BIT][:1] if quick else [*BIT, "no bit"])],
        show_bit,
        "1",
    ),
    Table(
        "replay",
        "Second opinion: recorded positions replayed by separate code",
        ("runs",),
        REPLAY_COLUMNS,
        replay_run,
        lambda quick: [Job((name,), range(1 if quick else 3), dict(name=name)) for name in REPLAY],
        show_replay,
        "1",
    ),
]
