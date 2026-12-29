"""Patrol grids: how much do the planner's timetables save over one common speed with the same peak staleness?  (measured)

World: k x k unit circles in a square lattice, gap .02, radio range .25; preferred speeds uniform in [.35, 1.5], lowest speed .4 (or the
preferred one if that is lower), top speed 1.5: the calibration of the chain tables.  Both sides choose which way every robot turns, and
both keep 2% of the range and 1% of a lap as margins.
Targets: 1.1 to 2.5 times the peak staleness of the freshest common speed known: everybody at the fastest preferred speed, neighbours turning
opposite ways like the colours of a chessboard, full radio range, robots exactly on time.  It is k/2 - .154 laps (S13).

The rival is one common speed slowed to the target.  With opposite turns its phases need no search, they are written down in chessboard(), and
the planner has to find a pattern that is equally fresh.  `slowed` is the rival with the same margins as the plans, `slowed_full` the
rival without any, which may drive a little slower.
A win of the waves: robots make different numbers of laps per period, counted here from the motions, and deviate at least 1% less.
Every plan is played from positions by grids_player.py, which shares no code with the package: on time with the full range, and with errors of up
to 1% of a lap and 98% of the range.

If all robots must turn the same way, the best phases found are 42 to 54% staler.  They are in grids_phases.csv, for opposite_turns.py and for
whoever cannot turn robots round.  They are the best found, not proved best.  Three searches looked for them: grids_phases.cpp, a separately
written one that is not included, and long runs of the package's own.

    python grids_planner.py                 the study: 4 sizes, 5 teams, 8 targets; adds every plan to grids_planner.csv and skips those
                                            that are there; about an hour and a half on one core
    python grids_planner.py --quick         16 and 49 robots, 1 team, 2 targets; writes nothing; about a minute
    python grids_planner.py --table         prints the table from grids_planner.csv
    python grids_planner.py --phases 600    looks for better phases if all turn the same way, 600 s per size (--sides, --seed, --resume, --margin)"""
import argparse
import csv
import ctypes
import os
import subprocess
import sys
import tempfile
import time
os.environ.setdefault("EXPRESSWAVES_THREADS", "1")
os.environ.setdefault("EXPRESSWAVES_CLOCK", "processor")                 # so that the results do not depend on what else the machine does
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from expresswaves import Robot, Team, _native, circle, plan
from expresswaves.phases import measure
import grids_player

STEP, RANGE, MARGIN, LATE, LOW, TOP = 2.02, 0.25, 0.02, 0.01, 0.4, 1.5
SIZES, FACTORS, TEAMS, FIRST_SEED = (4, 7, 11, 15), (1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0, 2.5), 5, 77000
PHASES, RESULTS = (os.path.join(HERE, f) for f in ("grids_phases.csv", "grids_planner.csv"))


def centres(k):
    return np.array([[STEP * (r % k), STEP * (r // k)] for r in range(k * k)])


def team_of(k, seed, margin=MARGIN, **options):
    w = np.random.default_rng((FIRST_SEED + seed, k)).uniform(0.35, TOP, k * k)
    return Team.from_robots([Robot(circle(x, y, 1), v, min(LOW, v), TOP) for (x, y), v in zip(centres(k), w)], RANGE,
                            range_margin=margin, **options)


def board(k):
    """Neighbours half a lap apart: every contact is used once per lap."""
    return np.array([0.5 * ((r % k + r // k) % 2) for r in range(k * k)])


# ---- phases for one common speed, all robots turning the same way -------------------------------------------------------------------------------------
def load_phases():
    """{(side, range margin): phases}"""
    out = {}
    if os.path.exists(PHASES):
        for row in csv.DictReader(open(PHASES)):
            out.setdefault((int(row["side"]), float(row["range_margin"])), []).append(float(row["phase"]))
    return {k: np.array(p) for k, p in out.items()}


def save_phases(phases):
    with open(PHASES, "w") as f:
        f.write("side,range_margin,robot,phase\n")
        for k, m in sorted(phases):
            f.writelines("%d,%g,%d,%.12f\n" % (k, m, r, x) for r, x in enumerate(np.mod(phases[k, m], 1)))


class PhaseSearch:
    """Annealing of all phases of a k x k grid, partly under symmetry (half or quarter turns, up to a shift in time), always finished without."""

    def __init__(self, margin):
        self.margin = margin
        lib = os.path.join(tempfile.mkdtemp(), "phases.so")
        subprocess.run([os.environ.get("CXX", "g++"), "-O3", "-march=native", "-ffast-math", "-std=c++17", "-shared", "-fPIC", os.path.join(HERE, "grids_phases.cpp"),
                        "-o", lib], check=True)
        d = np.ctypeslib.ndpointer(np.float64, flags="C")
        c = ctypes
        self.run = c.CDLL(lib).grid_phases
        self.run.restype = c.c_double
        self.run.argtypes = [c.c_int, c.c_int, d, d, c.c_double, c.c_int, c.c_int, c.c_double, c.c_double, c.c_double, c.c_uint, d]
        self.lo, self.hi, self.widest = self.chords(4001, margin)

    @staticmethod
    def chords(points, margin):
        """The planner's own contact patch of two neighbours: where a pair with a given difference of phases is in range."""
        V = team_of(2, 0, margin).contacts[0].patches[0].copy()
        V -= np.rint(V.mean(0) - [0, 0.5])
        d = V[:, 0] - V[:, 1] + 0.5
        w = min(d.max(), -d.min()) * (1 - 1e-9)
        lo, hi = np.full(points, np.inf), np.full(points, -np.inf)
        q = np.linspace(-w, w, points)
        for a in range(len(V)):
            b = (a + 1) % len(V)
            if abs(d[a] - d[b]) > 1e-14:
                u = (q - d[a]) / (d[b] - d[a])
                x = np.where((u >= 0) & (u <= 1), V[a, 0] + u * (V[b, 0] - V[a, 0]), np.nan)
                lo, hi = np.fmin(lo, x), np.fmax(hi, x)
        return lo, hi, w

    def anneal(self, k, phi, turns, shift, seconds, heat, soft, seed):
        phi = np.array(phi, float)
        self.run(k, len(self.lo), self.lo, self.hi, self.widest, turns, shift, seconds, heat, soft, seed, phi)
        return phi

    def improve(self, k, seconds, seed, known=None):
        """Independent of all earlier results unless `known` phases are given: starts from the board.  Yields (seconds gone, best laps, phases) after every run."""
        rng, team, t0 = np.random.default_rng((seed, k)), team_of(k, 0, self.margin), time.time()
        one = {4: 5, 7: 20, 11: 60, 15: 120}[k]
        pool = [(measure(team, known)["peak"], known)] if known is not None else []
        while time.time() - t0 < seconds:
            turns, shift = [(1, 0), (2, 0), (2, 1), (4, 0), (4, 1), (4, 2), (4, 3)][rng.choice(7, p=np.array([1, 1, 1, 2, 3, 3, 3]) / 14)]
            heat, soft, start = rng.choice([0.05, 0.15, 0.3, 0.6]), rng.choice([0.3, 3, 10]), board(k)
            if pool and rng.random() < (0.35 if known is None else 0.75):
                start, heat = pool[min(int(rng.exponential(1.5)), len(pool) - 1)][1], 0.3 * heat
            elif rng.random() < 0.6:
                start = start + rng.normal(size=k * k) * rng.choice([0.05, 0.2])
            phi = self.anneal(k, start, turns, shift, 0.7 * one, heat, soft, int(rng.integers(1 << 30)))
            phi = self.anneal(k, phi, 1, 0, 0.3 * one, 0.01, soft, int(rng.integers(1 << 30)))
            pool = sorted(pool + [(measure(team, phi)["peak"], phi)], key=lambda p: p[0])[:8]
            yield time.time() - t0, *pool[0]


def search_phases(sizes, seconds, seed, resume=False, margin=0.0):
    tool = PhaseSearch(margin)
    for k in sizes:
        known = np.inf
        for gone, laps, phi in tool.improve(k, seconds, seed, load_phases()[k, margin] if resume else None):
            if laps < known - 1e-6:
                known = laps
                print("%4d robots, seed %d: %.4f laps after %.0f s" % (k * k, seed, laps, gone), flush=True)
                phases = load_phases()
                if (k, margin) not in phases or laps < measure(team_of(k, 0, margin), phases[k, margin])["peak"] - 1e-9:
                    save_phases({**phases, (k, margin): phi})


# ---- the study ---------------------------------------------------------------------------------------------------------
FIELDS = ("robots team times_consensus target consensus_laps common_laps consensus_deviation slowed slowed_full found recommendation kind fewest_laps most_laps "
          "turned played_peak played_with_errors played_deviation slowed_peak slowed_with_errors kept seconds").split()
TEXT, WHOLE = ("recommendation", "kind"), ("robots", "team", "fewest_laps", "most_laps", "turned", "kept")


def chessboard(k):
    """Places on the circles over one lap at speed 1.  Neighbours in a row have angles that add up to 1/2 (they face each other), neighbours in a
    column angles that add up to 0, at the same moment for all pairs of a kind."""
    column = lambda c: 0.1 if c % 2 == 0 else 0.4
    out = []
    for r in range(k * k):
        row, col = divmod(r, k)
        out.append(((-1) ** row * column(col), (-1) ** (row + col)))
    return [grids_player.Drive([0.0, 1.0], [a, a + d], 1.0) for a, d in out]


def played(k, times, laps, turn, period, errors=0, seed=0):
    """Largest peak staleness from positions: on time with the full range, or over several draws of errors, with 98% of the range."""
    r, worst = np.random.default_rng(seed), 0.0
    for draw in range(max(errors, 1)):
        late = np.zeros(k * k) if not errors else LATE * (r.choice([-1.0, 1.0], k * k) if draw % 2 else r.uniform(-1, 1, k * k))
        drives = [grids_player.Drive(t, d * (np.asarray(s) + x), period) for t, s, d, x in zip(times, laps, turn, late)]
        worst = max(worst, grids_player.staleness(drives, centres(k), RANGE * (1 - MARGIN if errors else 1))[0])
    return worst


def rules(team, T):
    """(team deviation, True if every robot keeps its speed limits and returns to its start after whole laps)"""
    deviation, fine = 0.0, True
    for i, (t, s) in enumerate(zip(T.times, T.laps)):
        dt, ds = np.diff(t), np.diff(s)
        deviation += np.abs(ds - team.pref[i] * dt).sum() / T.period
        fine &= abs(t[-1] - t[0] - T.period) < 1e-7 * T.period and abs(s[-1] - s[0] - round(s[-1] - s[0])) < 1e-7 and s[-1] - s[0] > 0.5
        fine &= bool((dt > 0).all() and (ds <= team.wmax[i] * dt + 1e-6).all() and (ds >= team.wmin[i] * dt - 1e-6).all())
    return deviation, fine


def one_case(team, k, factor, reference, budget):
    top, start = team.pref.max(), time.process_time()
    S = factor * reference / top
    p = plan(team, staleness=S, effort=budget)
    seconds = time.process_time() - start
    assert p.consensus.peak * top <= reference + 1e-3, "the planner missed the chessboard"
    slower = lambda laps: np.abs(max(laps / S, team.wmin.max(), np.median(team.pref)) - team.pref).sum()
    T, R = p.timetable, p.slowed.timetable
    turn, rival_turn = T.team.turn, R.team.turn                   # the search may turn robots round, so the two need not agree
    common = p.slowed.peak * np.ptp(R.laps[0]) / R.period
    deviation, legal = rules(team, T)
    peak, late = played(k, T.times, T.laps, turn, T.period), played(k, T.times, T.laps, turn, T.period, 2)
    rival, rival_late = played(k, R.times, R.laps, rival_turn, R.period), played(k, R.times, R.laps, rival_turn, R.period, 2)
    laps = [round(float(s[-1] - s[0])) for s in T.laps]
    kept = legal and max(peak, late, rival, rival_late) <= S * (1 + 1e-6) and abs(deviation - p.deviation) < 1e-6 * (1 + deviation)
    return dict(target=S, consensus_laps=reference, common_laps=common, consensus_deviation=(top - team.pref).sum(), slowed=p.slowed.deviation,
                slowed_full=slower(reference), found=deviation, recommendation=p.recommendation, kind=p.waves.kind if p.waves else "none", fewest_laps=min(laps),
                most_laps=max(laps), turned=int((turn < 0).sum()), played_peak=peak, played_with_errors=late, played_deviation=deviation, slowed_peak=rival,
                slowed_with_errors=rival_late, kept=int(kept), seconds=seconds)


def study(sizes, factors, teams, budget="normal", file=None):
    rows = read(file) if file and os.path.exists(file) else []
    done = {(r["robots"], r["team"], r["times_consensus"]) for r in rows}
    _native.lib()                                                # compile before any clock runs
    for seed in range(teams):
        for k in sizes:
            reference = grids_player.staleness(chessboard(k), centres(k), RANGE)[0]
            assert abs(reference - (k / 2 - 0.1542)) < 1e-3
            team = team_of(k, seed, late=LATE, directions="free")
            for x in factors:
                if (k * k, seed, x) in done:
                    continue
                row = dict(robots=k * k, team=seed, times_consensus=x, **one_case(team, k, x, reference, budget))
                rows.append(row)
                print("%4d robots, team %d, x%-4g: common speed %7.3f  recommended %7.3f  %-20s %5.1f s  %s" % (
                    k * k, seed, x, row["slowed"], row["found"], row["recommendation"][:20], row["seconds"], "played" if row["kept"] else "BROKEN PROMISE"), flush=True)
                if file:
                    new = not os.path.exists(file)
                    with open(file, "a", newline="") as f:
                        out = csv.DictWriter(f, FIELDS)
                        if new:
                            out.writeheader()
                        out.writerow({q: "%.6g" % v if isinstance(v, float) else v for q, v in row.items()})
    return rows


def read(file):
    return [{q: v if q in TEXT else int(v) if q in WHOLE else float(v) for q, v in r.items()} for r in csv.DictReader(open(file))]


def table(rows):
    """Medians and worst cases over the teams."""
    waves = lambda r: r["fewest_laps"] < r["most_laps"]
    show = lambda v: "%.2f (%.2f)" % (np.median(v), v.max())
    print("Team deviation as a share of ideal max-consensus: median (worst team)")
    print("robots  target  one common speed  recommended   recommended /      waves 1% gentler   the same, rival      processor s")
    print("                                                common speed       (teams)            without margins      median (longest)")
    for n, x in sorted({(r["robots"], r["times_consensus"]) for r in rows}):
        R = [r for r in rows if (r["robots"], r["times_consensus"]) == (n, x)]
        col = lambda f: np.array([f(r) for r in R])
        wins = [sum(waves(r) and r["found"] <= 0.99 * r[c] for r in R) for c in ("slowed", "slowed_full")]
        print("%6d  x%-5g  %-16s  %-12s  %-17s  %-17s  %-19s  %.1f (%.1f)" % (
            n, x, show(col(lambda r: r["slowed"] / r["consensus_deviation"])), show(col(lambda r: r["found"] / r["consensus_deviation"])),
            show(col(lambda r: r["found"] / r["slowed"])), "%d of %d" % (wins[0], len(R)), "%d of %d" % (wins[1], len(R)), np.median(col(lambda r: r["seconds"])), col(lambda r: r["seconds"]).max()))
    ok = sum(r["kept"] for r in rows)
    print("\nplayed from positions, on time and with errors: %d of %d plans keep the target, each with its slowed common speed" % (ok, len(rows)))
    return ok == len(rows)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--quick", action="store_true", help="two small cases, nothing is written")
    a.add_argument("--table", action="store_true", help="print the table from the file, plan nothing")
    a.add_argument("--phases", type=float, metavar="SECONDS", help="only search for phases if all turn the same way, this long per size")
    a.add_argument("--seed", type=int, default=0, help="of the search for phases")
    a.add_argument("--margin", type=float, default=0.0, help="of the range, for the search for phases: 0 or 0.02")
    a.add_argument("--resume", action="store_true", help="start the search for phases from the saved ones")
    a.add_argument("--sides", type=int, nargs="+", default=SIZES, help="loops per side")
    a.add_argument("--factors", type=float, nargs="+", default=FACTORS, help="targets, as multiples of the freshest peak")
    a.add_argument("--teams", type=int, default=TEAMS, help="teams per size")
    a.add_argument("--file", default=RESULTS, help="results are added to this file, and cases that are there are skipped; default: grids_planner.csv")
    a.add_argument("--effort", default="normal", help="fast, normal, thorough or processor seconds of search")
    a = a.parse_args()
    if a.phases:
        search_phases(a.sides, a.phases, a.seed, a.resume, a.margin)
        sys.exit()
    effort = a.effort if a.effort.isalpha() else float(a.effort)
    rows = read(a.file) if a.table else study((4, 7), (1.2, 2.0), 1, 1.0) if a.quick else study(a.sides, a.factors, a.teams, effort, a.file)
    sys.exit(not table(rows))
