"""All simulated runs of the study.

    python code/study.py                     every run (about 80 minutes on one core; results.csv, positions in runs/)
    python code/study.py --part 0 --parts 2  half of them, for a second process
    python code/study.py --quick             one draw on each layout, the one of the film among them, undisturbed, in runs_quick/:
                                             compared with results.csv and scored again by recheck.py; 3 to 4 minutes

Runs that already have a positions file in runs/ are scored again but not simulated again.

Methods, same start and same preferred rates for all in one draw:
  waves, waves_calm    express waves asked to be about as fresh as a simple team at the mean preferred rate, or up to
                       1.3 times as old
  max, avg             max- and average-consensus as published
  max_ideal            the rate max-consensus ends with, with the best phases we found, from the start
  slowed_*             slowed max-consensus at the staleness of the waves: the common rate, from the slowest that is as
                       fresh as the waves were in the same draw up to the fastest preferred rate, that deviates least.
                       _by_mean compares the time mean of the staleness, _by_peak its largest value
"""
import argparse
import contextlib
import csv
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import express_wave_robotarium as E  # noqa: E402
import recheck  # noqa: E402

WAVES = {"waves": "avg", "waves_calm": "avg*1.3"}
SLOWED = {"slowed_%s_by_%s" % (w, m): (w, m) for w in WAVES for m in ("mean", "peak")}
METHODS = list(WAVES) + ["max", "avg", "max_ideal"] + list(SLOWED)
FIELDS = ("scenario label seed disturb rate connected first_full stale_mean stale_peak stale_mean_all dev_mean dev_peak dev_mean_all "
          "dev_longrun meetings promised kept separation separation_sim side_max side_rms late_max late_rms guard_steps sim_too_close "
          "sim_outside sim_actuator plan_period plan_mean plan_peak plan_dev plan_bad positions").split()


def remember_plans():
    """the undisturbed and the disturbed run of a draw share one timetable, so it is computed once"""
    real, seen = E.make_timetable, {}

    def cached(world, method, pref, start, end, target="avg", iters=2500, quiet=True, rate=0.0):
        key = (world.name, method, tuple(pref), target, end, rate)
        if key not in seen:
            seen[key] = real(world, method, pref, start, end, target, iters, True, rate)
        return seen[key]

    E.make_timetable = cached


def slowed_rate(world, pref, staleness, measure):
    """laps per minute of the gentlest common rate that is at least as fresh as `staleness` seconds"""
    _, mean, peak = E.COMMON_PHASES[world.name]
    needed = 60 * (mean if measure == "mean" else peak) / staleness
    pref = 60 * pref
    allowed = np.append(pref, needed)                         # the deviation is smallest at `needed` or at a preferred rate
    allowed = allowed[(allowed >= needed) & (allowed <= pref.max())]
    if not len(allowed):                                      # the waves are fresher than any slowed common rate can be
        return float(pref.max())
    return float(min(allowed, key=lambda f: np.abs(f - pref).sum()))


def one(scenario, label, seed, disturb, rate, folder):
    method = "waves" if label in WAVES else "slowed" if label in SLOWED else label
    path = os.path.join(folder, "%s_%s_%d_%d" % (scenario, label, seed, disturb))
    config = dict(E.CONFIG, scenario=scenario, method=method, seed=seed, target=WAVES.get(label, "avg"), rate=rate, disturb=disturb,
                  show=False, realtime=False, skip_init=True, quiet=True, log=path)
    if os.path.exists(path + ".json"):
        return json.load(open(path + ".json"))
    with contextlib.redirect_stdout(io.StringIO()):
        a = E.run(config)
    a.update(label=label, rate=rate, positions=os.path.basename(path) + ".npz")
    a = json.loads(json.dumps(a, default=float))
    json.dump(a, open(path + ".json", "w"))
    return a


def run_all(jobs, folder, disturbances=(0, 1)):
    os.makedirs(folder, exist_ok=True)
    remember_plans()
    rows = []
    for scenario, seed in jobs:
        world = E.World(scenario)
        pref = world.draw(seed)[0]
        for disturb in disturbances:
            got = {}
            for label in METHODS:
                rate = 0.0
                if label in SLOWED:                           # set by the undisturbed waves, also in the disturbed run
                    source, measure = SLOWED[label]
                    rate = slowed_rate(world, pref, one(scenario, source, seed, 0, 0.0, folder)["stale_" + measure], measure)
                same = [r for k, r in got.items() if k in SLOWED and r["rate"] == rate]
                if same:                                      # the same slowed rate twice: the same run
                    a = dict(same[0], label=label)
                    json.dump(a, open(os.path.join(folder, "%s_%s_%d_%d.json" % (scenario, label, seed, disturb)), "w"))
                else:
                    a = one(scenario, label, seed, disturb, rate, folder)
                got[label] = a
                rows.append(a)
                print("%-6s draw %2d %-9s %-26s news age %6.1f s (peak %6.1f)  deviation %5.2f laps/min  simulator errors %d" % (
                    scenario, seed, "disturbed" if disturb else "", label, a["stale_mean"], a["stale_peak"], 60 * a["dev_mean"],
                    a["sim_too_close"] + a["sim_outside"] + a["sim_actuator"]), flush=True)
    return rows


def compare(rows, table):
    """fresh rows against the saved ones"""
    key = lambda r: (r["scenario"], r["label"], int(r["seed"]), int(r["disturb"]))
    saved = {key(r): r for r in csv.DictReader(open(table))}
    worst = 0.0
    for r in rows:
        for k in ("stale_mean", "stale_peak", "dev_mean"):
            worst = max(worst, abs(r[k] / float(saved[key(r)][k]) - 1))
    errors = sum(r["sim_too_close"] + r["sim_outside"] + r["sim_actuator"] for r in rows)
    print("\n%d fresh runs; largest relative difference to results.csv %.1e; simulator errors %d" % (len(rows), worst, errors))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--part", type=int, default=0, help="which part, counted from 0")
    p.add_argument("--parts", type=int, default=1, help="into how many parts the runs are divided")
    p.add_argument("--quick", action="store_true", help="only one draw on each layout")
    p.add_argument("--runs", default=os.path.join(HERE, "..", "runs"), help="folder of the positions files")
    a = p.parse_args()
    table = os.path.join(HERE, "..", "results.csv")
    if a.quick:
        folder = os.path.normpath(a.runs) + "_quick"
        compare(run_all([("chain8", 4), ("fig9", 6)], folder, (0,)), table)
        print("\nSecond opinion, from the positions of these runs:")
        recheck.main(folder, table)
        return
    jobs = [(s, d) for d in range(12) for s in ("chain8", "fig9")]
    run_all(jobs[a.part::a.parts], a.runs)
    done = [json.load(open(os.path.join(a.runs, f))) for f in sorted(os.listdir(a.runs)) if f.endswith(".json")]
    if len(done) == len(jobs) * len(METHODS) * 2:
        done.sort(key=lambda r: (r["scenario"], r["disturb"], METHODS.index(r["label"]), r["seed"]))
        with open(table, "w", newline="") as h:
            c = csv.DictWriter(h, FIELDS, extrasaction="ignore")
            c.writeheader()
            c.writerows(done)
        print("wrote results.csv,", len(done), "runs")


if __name__ == "__main__":
    main()
