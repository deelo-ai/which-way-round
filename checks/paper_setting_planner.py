"""Eleven robots, the size of the IROS paper, planned by the package's plan() and measured from outside: 80 random teams, eight limits, two judges.

World: a row of 11 unit circles, gap .02, radio range .25; preferred speeds uniform in [.35, 1.5], lowest speed .4 (or the preferred one if
lower), top speed 1.5; the unit of speed here is the top speed.  Teams 0 to 39 are a first set, 7000 to 7039 a second one.
Both sides are free to choose which way every robot turns; in a row it pays to turn the two end robots round.
Both sides keep the same margins: 2% of the radio range, and every robot may be up to 1% of a lap ahead of or behind its timetable.
Limits: 1.05 to 2 times the ideal guaranteed peak, the staleness that one common speed at the fastest preferred speed can guarantee with
these margins and the best directions known (5.368 laps; by time mean 5.118 laps).

Every case is planned on its own with a budget of processor time and seed 0; nothing is carried over between cases or teams.  The package
returns motions only.  Staleness, deviation, speed limits and lap counts are measured here from the motions with circle_world.play, which
shares no code with it: once on time with the full range, and in several draws with every robot off by its own error of up to 1% of a lap and
98% of the range.  A plan counts only if it keeps the limit in all of them.
A win: a plan in which robots make different numbers of laps, with a deviation at least 1% below one common speed slowed to the limit.
Plans in which everybody makes the same number of laps and only varies its speed are no waves; `equal` is the best of them that the search kept.
`slowed_full` is the rival without any margin: exactly on time and with the full range it may drive a little slower.

    python paper_setting_planner.py                     1 team, 2 s per case, a minute; nothing is saved
    python paper_setting_planner.py full                the study, 8 s per case by peak and 4 s by mean, about 2.5 processor hours; continues
                                                        paper_setting_planner.csv
    python paper_setting_planner.py table               prints the tables from the file

Columns: deviations are shares of the deviation of ideal max-consensus (`ideal`), stalenesses shares of the allowed one; inf: none found.
`worst` is the largest staleness of the best plan over the draws with errors, `seconds` the processor time of the plan."""
import csv
import importlib
import os
import sys
import time
os.environ["EXPRESSWAVES_THREADS"] = "1"
os.environ["EXPRESSWAVES_CLOCK"] = "processor"                    # so that the budget does not depend on what else the machine is doing
for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import circle_world
from circle_world import GAP, PLANNED, RANGE, equal_speed_team, play
from player import deviation
from expresswaves import Robot, Team, circle, plan

N, LATE, DRAWS, BUDGET = 11, 0.01, 6, dict(peak=8.0, mean=4.0)
LIMITS, JUDGES = (1.05, 1.1, 1.2, 1.25, 1.3, 1.4, 1.5, 2.0), ("peak", "mean")
OLD, NEW = range(40), range(7000, 7040)
FILE = os.path.join(HERE, "paper_setting_planner.csv")
FIELDS = ["team", "judge", "limit", "allowed", "ideal", "slowed", "slowed_full", "found", "found_staleness", "found_same_laps", "wave", "equal", "worst", "seconds"]
WHOLE = ("team", "found_same_laps")


# ---- the setting -------------------------------------------------------------------------------------------------------
def speeds(seed):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, N) / 1.5
    return w, np.minimum(w, 0.4 / 1.5)


def row_of(w, low, reach, **options):
    return Team.from_robots([Robot(circle((2 + GAP) * i, 0, 1), preferred=w[i], minimum=low[i], maximum=1.0) for i in range(N)], radius=reach, **options)


def setting(seed, reach):
    """The setting without a choice of directions and without margins, for other checks: preferred and lowest speeds, deviation and staleness
    (peak, mean) of ideal max-consensus, and the team for the package.  `reach` is the radio range to plan with."""
    w, low = speeds(seed)
    fastest = w.max()
    return w, low, (fastest - w).sum(), np.array(play(equal_speed_team(N), 1.0)) / fastest, row_of(w, low, reach, range_margin=0)


# ---- measuring from outside --------------------------------------------------------------------------------------------
def same_laps(motions):
    return len({int(np.rint(s[-1] - s[0])) for _, s in motions}) == 1


def ends_turned():
    """One common speed of 1 with the two end robots turned round, as places on the circles over time: an end robot mirrors its neighbour."""
    start, turn = [0.5 * (i % 2) for i in range(N)], [1] * N
    turn[0] = turn[-1] = -1
    start[0], start[-1] = 0.5 - start[1], 0.5 - start[-2]
    return [(np.array([0.0, 1.0]), np.array([a, a + d])) for a, d in zip(start, turn)]


def with_errors(motions, G, draws=DRAWS, seed=0):
    """(peak, mean), the largest over the draws: every robot off by its own fixed error of at most LATE laps, half of the draws with the full
    error for everybody, and 98% of the radio range."""
    r, worst = np.random.default_rng(seed), np.zeros(2)
    circle_world.RANGE = PLANNED * (1 + 1e-9)
    try:
        for k in range(draws):
            late = LATE * (r.choice([-1.0, 1.0], N) if k % 2 else r.uniform(-1, 1, N))
            worst = np.maximum(worst, play([(t, s + x) for (t, s), x in zip(motions, late)], G))
    finally:
        circle_world.RANGE = RANGE
    return worst


def guaranteed():
    """(peak, mean) in laps of the common speed with turned ends: on time with the full range, and what it guarantees with the margins.
    The errors that hurt most are found by trial, so the guarantee is computed by the package and only checked here."""
    full = np.array(play(ends_turned(), 1.0))
    best = importlib.import_module("expresswaves").freshest(row_of(np.ones(N), np.full(N, 0.1), RANGE, late=LATE, directions="free"), effort=0.5)
    promised = np.array([best.peak_laps, best.mean_laps])
    assert (with_errors(ends_turned(), 1.0, 200) <= promised + 1e-6).all() and (full < promised).all(), "the reference is wrong"
    return full, promised


def measured(timetable, turn, w, low, judge, draws=DRAWS):
    """(team deviation, staleness on time, largest staleness with errors, same laps) from the motions alone; infinite if a rule is broken."""
    G, j = timetable.period, JUDGES.index(judge)
    motions = [(np.array(t), np.array(s)) for t, s in zip(timetable.times, timetable.laps)]
    for (t, s), a in zip(motions, low):
        v = np.diff(s) / np.diff(t)
        whole = s[-1] - s[0]
        if abs(t[-1] - t[0] - G) > 1e-7 or abs(whole - np.rint(whole)) > 1e-7 or v.min() < a - 1e-5 or v.max() > 1 + 1e-5:
            print("a plan breaks a rule and is not counted: speeds %.6f to %.6f, allowed %.6f to 1" % (v.min(), v.max(), a), flush=True)
            return np.inf, np.inf, np.inf, False
    places = [(t, d * s) for (t, s), d in zip(motions, turn)]
    return (sum(deviation(m, p, m[0][0], m[0][-1]) for m, p in zip(motions, w)), play(places, G)[j],
            with_errors(places, G, draws)[j] if draws else np.nan, same_laps(motions))


# ---- the study ---------------------------------------------------------------------------------------------------------
class LastSearch:
    """plan() returns its best plan only.  This remembers the pool of its last search, for the best wave and the best plan with equal laps."""

    def __init__(self):
        module = importlib.import_module("expresswaves.plan")
        inner, self.pool = module.find_waves, None

        def find_waves(*a, **k):
            self.pool = inner(*a, **k)
            return self.pool
        module.find_waves = find_waves

    def best(self, name):
        have = getattr(self.pool, name) if self.pool else []
        return have[0][0] if have else np.inf


def one_team(seed, budget, done, reference, search, judges=JUDGES):
    """Yields a row per case that is not in `done`."""
    w, low = speeds(seed)
    team, ideal, fastest = row_of(w, low, RANGE, late=LATE, directions="free"), (w.max() - w).sum(), w.max()
    slower = lambda laps, S: np.abs(max(laps / S, low.max(), np.median(w)) - w).sum() / ideal
    full, promised = reference
    for judge in judges:
        j = JUDGES.index(judge)
        for limit in LIMITS:
            if (seed, judge, limit) in done:
                continue
            start, allowed = time.process_time(), promised[j] / fastest * limit
            search.pool = None
            p = plan(team, staleness=allowed, judge=judge, effort=budget)
            seconds, found = time.process_time() - start, (np.inf, np.inf, np.inf, False)
            if p.waves:
                found = measured(p.waves.timetable, p.waves.timetable.team.turn, w, low, judge)
            wave = found[0] if found[0] < np.inf and not found[3] else np.inf
            if wave == np.inf and search.best("waves") < np.inf:   # a wave that is not the best plan is played as well
                m = search.pool.waves[0][3]
                x = measured(m.timetable(), m.team.turn, w, low, judge)
                wave = x[0] if max(x[1], x[2]) <= allowed * (1 + 1e-6) and not x[3] else np.inf
            slowed = slower(promised[j], allowed)
            assert abs(p.slowed.deviation / ideal - slowed) < 1e-3, "the package means another common speed"
            yield [seed, judge, limit, allowed, ideal, slowed, slower(full[j], allowed), found[0] / ideal, found[1] / allowed, int(found[3]),
                   wave / ideal, search.best("equal") / ideal, found[2] / allowed, seconds]


def text(row):
    return [x if isinstance(x, (str, int)) else "%.7g" % x for x in row]


def load():
    if not os.path.exists(FILE):
        return []
    with open(FILE) as f:
        return [[r[k] if k == "judge" else int(r[k]) if k in WHOLE else float(r[k]) for k in FIELDS] for r in csv.DictReader(f)]


def full_study():
    """Case by case, continued where it stopped; old and new teams take turns, so that a part of it already tells something."""
    if not os.path.exists(FILE):
        with open(FILE, "w", newline="") as f:
            csv.writer(f).writerow(FIELDS)
    done, reference, search = {tuple(r[:3]) for r in load()}, guaranteed(), LastSearch()
    for judge in JUDGES:
        for seed in (t for pair in zip(OLD, NEW) for t in pair):
            for row in one_team(seed, BUDGET[judge], done, reference, search, (judge,)):
                with open(FILE, "a", newline="") as f:
                    csv.writer(f).writerow(text(row))
            print("by %s: team %d done" % (judge, seed), flush=True)
    rows = sorted(load(), key=lambda r: (JUDGES.index(r[1]), r[0], r[2]))
    with open(FILE, "w", newline="") as f:
        csv.writer(f).writerows([FIELDS] + [text(r) for r in rows])


def table(rows):
    """Prints the table; False if a plan broke its promise."""
    fine = True
    line = lambda name, form, x: print("%-66s" % name + " ".join(form % v for v in x))
    for judge in JUDGES:
        teams = sorted({r[0] for r in rows if r[1] == judge})
        teams = [t for t in teams if sum(r[0] == t and r[1] == judge for r in rows) == len(LIMITS)]
        if not teams:
            continue
        order = {(r[0], r[2]): r[3:] for r in rows if r[1] == judge}
        X = dict(zip(FIELDS[3:], np.array([[order[t, x] for x in LIMITS] for t in teams], float).transpose(2, 0, 1)))
        kept = np.maximum(X["found_staleness"], X["worst"]) <= 1 + 1e-6
        found, slowed, true_wave = np.where(kept, X["found"], np.inf), X["slowed"], X["found_same_laps"] == 0
        wave = np.where(kept | ~true_wave, X["wave"], np.inf)
        count = lambda name, x: line("  " + name, "%6d", x.sum(0))
        seconds = X["seconds"]
        print("\n%d teams, judged by %s; %.1f processor seconds per case on average, at most %.1f" % (len(teams), judge, seconds.mean(), seconds.max()))
        line("limit / guaranteed staleness of ideal max-consensus", "%6.2f", LIMITS)
        line("one common speed slowed to the limit, median deviation", "%6.3f", np.median(slowed, 0))
        line("best plan (the common speed if gentler), median deviation", "%6.3f", np.median(np.minimum(found, slowed), 0))
        line("best plan / slowed common speed, mean", "%6.3f", (np.minimum(found, slowed) / slowed).mean(0))
        count("teams in which waves deviate at least 1% less", wave < 0.99 * slowed)
        count("the same against a common speed without margins", wave < 0.99 * X["slowed_full"])
        count("the same against rivals that also vary their speed", wave < 0.99 * np.minimum(slowed, X["equal"]))
        count("the first 40 teams alone", (wave < 0.99 * slowed)[np.array(teams) < 7000])
        some = np.isfinite(X["found"])
        print("  plans played: %d; staler than allowed: %d on time, %d with errors of 1%% of a lap and 98%% of the range" % (
            some.sum(), (some & (X["found_staleness"] > 1 + 1e-6)).sum(), (some & (X["worst"] > 1 + 1e-6)).sum()))
        fine &= kept[some].all()
    return fine


def main(args):
    if args and args[0] not in ("full", "table"):
        sys.exit("usage: python paper_setting_planner.py [full | table]\n  without a word: one team, a minute, nothing is saved; full: the study; table: the saved results")
    if args[:1] == ["table"]:
        return table(load())
    if args[:1] == ["full"]:
        full_study()
        return table(load())
    return table(list(one_team(0, 2.0, set(), guaranteed(), LastSearch())))


if __name__ == "__main__":
    sys.exit(not main(sys.argv[1:]))
