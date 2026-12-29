"""The tables about the mirror rule on square grids.  All times and ages in laps of the fastest robot of the team."""

import numpy as np

from .methods import run_on_grid
from .protocol import FIRST_LAUNCH, HALT, LOST, RETURN
from .runner import CUT, Job, Table, markdown, mhz, number, old_share

QUIET_LAPS = 50  # a team has settled when its staleness then stays below 1.1 times the final peak for so long
MIRROR, TOLD, ALIKE = "mirror rule", "mirror rule, directions told", "same start-up, all turn alike"
TRIMMED, TRIMMED_TOLD = "max repaired, good trim", "max repaired, good trim, directions told"


def settled_after(staleness, lap, peak):
    """First time (laps) from which staleness, given once a minute, stays below 1.1 * peak for QUIET_LAPS laps; -1: never."""
    above = np.cumsum(np.append(0, staleness > 1.1 * peak))
    length = int(QUIET_LAPS * lap)
    calm = np.nonzero(above[length:] == above[:-length])[0]
    return calm[0] / lap if len(calm) else -1


def in_laps(r):
    """Staleness once a minute, cut into pieces: a function (from lap, to lap) -> values in laps."""
    return lambda a, b: r.staleness_t[int(a * r.lap) : int(b * r.lap)] / r.lap


# ---------------------------------------------------------------------------------------------------------------- the rule and its rivals
GRID_COLUMNS = ("informed", "settled", "peak", "mean", "deviation_share", "deviation", "cut_at_200", "cut", "u_turns", "u_turns_most", "one_plan")
LAPS, JUDGED = 600, 400  # length of the runs of the main table; the last 200 laps are judged


def grid_run(seed, rows, columns, method, laps, judge_from, with_old_share=False, **options):
    """deviation_share: of the deviation when everybody drives at the fastest preferred speed.  cut: somebody never heard of somebody, or the news was
    older than CUT at some time from lap judge_from on; cut_at_200: the same, had the run ended after 200 laps.  old_share: see runner.old_share."""
    r = run_on_grid(rows, columns, seed, method, laps, judge_from, **options)
    after = lambda t: t / r.lap if t >= 0 else -1
    early = r.staleness_t[int(120 * r.lap) : int(200 * r.lap)].max()
    return [
        after(r.informed_at),
        settled_after(r.staleness_t, r.lap, r.staleness_peak),
        r.staleness_peak / r.lap,
        r.staleness / r.lap,
        r.deviation / r.least_deviation_at_top_speed,
        r.deviation,
        early > CUT or not 0 <= r.informed_at < 200 * r.lap,
        r.staleness_peak > CUT or r.informed_at < 0,
        r.u_turns,
        r.u_turns_most,
        r.agreed,
        *([old_share(r, judge_from * r.lap) if r.informed_at >= 0 else 1.0] if with_old_share else []),
    ]


def grid_jobs(quick):
    methods = (
        MIRROR,
        TOLD,
        ALIKE,
        "max-consensus, no phase memory",
        "max-consensus",
        "max repaired",
        TRIMMED,
        TRIMMED_TOLD,
    )
    return [
        Job(
            (f"{side} x {side}", m),
            range(50000, 50000 + (3 if quick else teams)),
            dict(rows=side, columns=side, method=m, laps=LAPS, judge_from=JUDGED, noise=0.02),
        )
        for side, teams in ((4, 100), (7, 100), (11, 40))
        for m in methods
        if not (quick and (side == 11 or "phase memory" in m))
    ]


def middle_and_worst(x, form="%.1f"):
    return f"{form} / {form}" % (np.median(x), x.max()) if len(x) else "-"


def cells(d):
    """What the grid tables say about one method.  Ages and times over the teams that are not cut at the end."""
    ok = d["cut"] == 0
    late = d["settled"][ok]
    late = np.where(late < 0, np.inf, late)
    peak = d["peak"][ok]
    return dict(
        settled="%s / %s" % (number(np.median(late), "%.0f"), number(late.max(), "%.0f")) if ok.any() else "-",
        informed=middle_and_worst(d["informed"][ok], "%.0f"),
        peak=middle_and_worst(peak),
        mean="%.1f" % np.median(d["mean"][ok]) if ok.any() else "-",
        share="%.2f" % np.median(d["deviation_share"][ok]) if ok.any() else "-",
        deviation=mhz(d["deviation"][ok].mean(), "%.1f") if ok.any() else "-",
        cut_at_200="%d" % d["cut_at_200"].sum(),
        cut="%d of %d" % ((~ok).sum(), len(ok)),
        half="%d" % (d["old_share"] >= 0.5).sum() if "old_share" in d else "-",
        stale=(peak > 1.5 * np.median(peak)).sum() if ok.any() else "-",
        turns="%.1f; %d" % (d["u_turns"].mean(), d["u_turns_most"].max()) if d["u_turns_most"].max() else "0",
    )


def show_grids(rows):
    head = {
        "settled": "settled after: median / worst",
        "peak": "peak staleness: median / worst",
        "mean": "mean staleness",
        "share": "deviation, share of ideal max-consensus",
        "deviation": "deviation (mHz)",
        "cut_at_200": "not informed, or above 600 min, in laps 120 to 200",
        "cut": "in laps %d to %d" % (JUDGED, LAPS),
        "stale": "neither, but peak above 1.5 x the median",
        "turns": "U-turns per robot; most of any robot",
    }
    markdown(["grid", "method", *head.values()], [[*key, *(cells(d)[c] for c in head)] for key, d in rows.items()])


# ---------------------------------------------------------------------------------------------------------------- where it is weak
def with_reserve(method, share):
    """The same speed reserve for everybody: the place of the mirror rule, or the agreed speed of max-consensus, is slowed by it."""
    return dict(reserve=share) if "max" not in method else dict(slow=1 - share)


NOISE = 0.02
TROUBLE = {  # grid, options, reserve of the mirror rule and of the rivals
    "row of 11": ((1, 11), {}, None),
    "7 x 7, a fifth of the cells empty": ((7, 7), dict(holes=0.2), None),
    "5% of the meetings lost": ((7, 7), dict(lost_meetings=0.05), None),
    "20% lost": ((7, 7), dict(lost_meetings=0.2), None),
    "40% lost": ((7, 7), dict(lost_meetings=0.4), None),
    "20% lost, in bursts of about 3 laps": ((7, 7), dict(lost_meetings=0.2, burst=3), None),
    "40% lost, in bursts of about 3 laps": ((7, 7), dict(lost_meetings=0.4, burst=3), None),
    "speed noise 5%": ((7, 7), dict(noise=0.05), None),
    "speed noise 5%, 10% reserve": ((7, 7), dict(noise=0.05), 0.1),
    "speed noise 10%": ((7, 7), dict(noise=0.1), None),
    "speed noise 10%, 20% reserve": ((7, 7), dict(noise=0.1), 0.2),
    "35% reserve": ((7, 7), {}, 0.35),
    "clocks wrong by up to 1%": ((7, 7), dict(clock_drift=0.01), None),
    "own position wrong by .01 lap": ((7, 7), dict(phase_error=0.01), None),
}


def trouble_run(seed, case, method):
    (rows, columns), options, reserve = TROUBLE[case]
    options = {"noise": NOISE, **options}
    if reserve is not None:
        options.update(with_reserve(method, reserve))
    return grid_run(seed, rows, columns, method, 400, 200, with_old_share=True, **options)


def trouble_jobs(quick):
    return [
        Job((case, m), range(51000, 51000 + (2 if quick else 60)), dict(case=case, method=m))
        for case in TROUBLE
        for m in (MIRROR, ALIKE, TRIMMED, TRIMMED_TOLD)
        if not quick or m == MIRROR
    ]


def show_trouble(rows):
    print("everybody informed after, peak staleness: median / worst over the teams that are informed and never above 600 minutes;")
    print("runs of 400 laps, the last 200 judged\n")
    head = {
        "informed": "informed after",
        "peak": "peak staleness",
        "mean": "mean",
        "share": "deviation, share",
        "cut": "not informed, or above 600 min at some time",
        "half": "for at least half of the time",
        "stale": "above 1.5 x the median",
        "turns": "U-turns per robot; most",
    }
    markdown(["case", "method", *head.values()], [[*key, *(cells(d)[c] for c in head)] for key, d in rows.items()])


# ---------------------------------------------------------------------------------------------------------------- one robot in trouble
EVENT = 150  # laps
IN_ORDER = 30  # laps: a team with staler news before the event is left out
EVENTS = {  # robot k, position a at which it comes back; times in laps
    "stands still for .5 lap": lambda k, a: [(EVENT, HALT, k, 0.5, 0)],
    "stands still for 2 laps": lambda k, a: [(EVENT, HALT, k, 2, 0)],
    "half speed for 5 laps": lambda k, a: [(EVENT, HALT, k, 5, 0.5)],
    "half speed for good": lambda k, a: [(EVENT, HALT, k, 1e6, 0.5)],
    "dead, back after 27 laps, blank": lambda k, a: [(EVENT, LOST, k, 0, 0), (EVENT + 27, RETURN, k, a, 0)],
    "dead for good": lambda k, a: [(EVENT, LOST, k, 0, 0)],
    "joins late": lambda k, a: [(EVENT, FIRST_LAUNCH, k, a, 0)],
}
EVENT_COLUMNS = ("before", "back_after", "highest", "end", "end_mean")


def event_run(seed, event, method):
    """before: peak in the 30 laps before the event.  back_after: laps from the event until staleness stays within 15 % of `before` (-1: not within
    100 laps).  highest: in the 100 laps after the event.  end, end_mean: over laps 250 to 300."""
    r = np.random.default_rng(1000 + seed)
    events = EVENTS[event](int(r.integers(49)), float(r.random()))
    result = run_on_grid(7, 7, seed, method, 300, 250, events, noise=NOISE)
    ages = in_laps(result)
    before, after, end = ages(EVENT - 30, EVENT).max(), ages(EVENT, EVENT + 100), ages(250, 300)
    above = np.nonzero(after > 1.15 * before)[0]
    back = (above[-1] + 1) / result.lap if len(above) else 0
    return [before, back if back < 99 else -1, after.max(), end.max(), end.mean()]


def event_jobs(quick):
    return [
        Job((e, m), range(52000, 52000 + (3 if quick else 60)), dict(event=e, method=m))
        for e in EVENTS
        for m in (MIRROR, TRIMMED)
        if not quick or m == MIRROR
    ]


def show_events(rows):
    out = []
    for (event, method), d in rows.items():
        fine = d["before"] < IN_ORDER
        d = {c: x[fine] for c, x in d.items()}
        back = d["back_after"]
        out.append(
            [
                event,
                method,
                fine.sum(),
                middle_and_worst(d["before"]),
                "%d; %s" % ((back >= 0).sum(), middle_and_worst(back[back >= 0], "%.0f")),
                "-" if "blank" in event or "late" in event else middle_and_worst(d["highest"]),  # a robot that knows nothing yet has no age
                middle_and_worst(d["end"]),
            ]
        )
    markdown(
        [
            "one robot at lap %d" % EVENT,
            "method",
            "teams in order before",
            "peak before: median / worst",
            "teams back within 100 laps; laps needed",
            "highest in the 100 laps after",
            "peak in laps 250 to 300",
        ],
        out,
    )


DEAD_COLUMNS = ("before", "to_50", "to_100", "to_150", "to_200", "to_750")  # peaks: 30 laps before the loss, laps 0-50, 50-100, ... after it


def dead_run(seed, method):
    """One robot dies at lap EVENT and stays dead; long enough to see where the team ends."""
    dead = int(np.random.default_rng(1000 + seed).integers(49))
    result = run_on_grid(7, 7, seed, method, EVENT + 750, EVENT + 200, [(EVENT, LOST, dead, 0, 0)], noise=NOISE)
    ages = in_laps(result)
    ends = [-30, 0, 50, 100, 150, 200, 750]
    parts = [(-30, 0), *zip(ends[1:], ends[2:])]
    return [ages(EVENT + a, EVENT + b).max() for a, b in parts]


def show_dead(rows):
    head = ["before", "laps 0 to 50 after the loss", "50 to 100", "100 to 150", "150 to 200", "200 to 750"]
    print("peak staleness (laps), median / worst over the teams that were in order before the loss\n")
    out = []
    for method, d in rows.items():
        fine = d["before"] < IN_ORDER
        out.append([method, "%d of %d" % (fine.sum(), len(fine)), *(middle_and_worst(d[c][fine]) for c in DEAD_COLUMNS)])
    markdown(["method", "teams", *head], out)


# ---------------------------------------------------------------------------------------------------------------- which parts of the rule matter
PARTS = {
    "the rule": {},
    "no farewell lap": dict(farewell_laps=0),
    "no search for a missing neighbour": dict(searches=0),
    "no speed reserve": dict(reserve=0),
}


def parts_run(seed, change):
    return grid_run(seed, 7, 7, MIRROR, 400, 200, noise=NOISE, **PARTS[change])


def show_parts(rows):
    head = dict(
        settled="settled after: median / worst",
        peak="peak staleness: median / worst",
        cut="not informed, or above 600 min",
        turns="U-turns per robot; most of any robot",
    )
    markdown(["7 x 7, 2% noise", *head.values()], [[key, *(cells(d)[c] for c in head)] for key, d in rows.items()])


TABLES = [
    Table("mirror-grids", "Mirror rule and rivals on square grids", ("grid", "method"), GRID_COLUMNS, grid_run, grid_jobs, show_grids, "7"),
    Table(
        "mirror-trouble",
        "Where the mirror rule is weak",
        ("case", "method"),
        (*GRID_COLUMNS, "old_share"),
        trouble_run,
        trouble_jobs,
        show_trouble,
        "8",
    ),
    Table("mirror-events", "Mirror rule: one robot in trouble", ("event", "method"), EVENT_COLUMNS, event_run, event_jobs, show_events, "2"),
    Table(
        "mirror-dead",
        "Mirror rule: long after one robot died",
        ("method",),
        DEAD_COLUMNS,
        dead_run,
        lambda quick: [Job((m,), range(54000, 54000 + (3 if quick else 60)), dict(method=m)) for m in (MIRROR, TRIMMED)],
        show_dead,
        "1",
    ),
    Table(
        "mirror-parts",
        "Which parts of the mirror rule matter",
        ("change",),
        GRID_COLUMNS,
        parts_run,
        lambda quick: [Job((p,), range(53000, 53000 + (3 if quick else 100)), dict(change=p)) for p in PARTS],
        show_parts,
        "1",
    ),
]
