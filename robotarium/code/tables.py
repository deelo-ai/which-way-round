"""Tables from results.csv:  python code/tables.py > results.txt

Simulated runs in the official Robotarium simulator.  News age is the IROS paper's system information staleness; deviation is
the sum over robots of |lap rate - preferred lap rate| in laps per minute.  Both are averaged over the last 240 s."""
import argparse
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
from express_wave_robotarium import World  # noqa: E402

NAMES = {
    "waves": "waves",
    "waves_calm": "waves, calm setting",
    "max": "max-consensus as published",
    "avg": "average-consensus as published",
    "max_ideal": "max-consensus, best phases",
    "slowed_waves_by_mean": "slowed to waves, mean",
    "slowed_waves_by_peak": "slowed to waves, peak",
    "slowed_waves_calm_by_mean": "slowed to calm waves, mean",
    "slowed_waves_calm_by_peak": "slowed to calm waves, peak",
}


def load(path=os.path.join(HERE, "..", "results.csv")):
    rows = {}
    for r in csv.DictReader(open(path)):
        d = {k: float(v) for k, v in r.items() if k not in ("scenario", "label", "connected", "positions") and v != ""}
        d.update(connected=r["connected"] == "True", positions=r["positions"], deviation=60 * d["dev_mean"])
        rows.setdefault((r["scenario"], r["label"], int(r["disturb"])), {})[int(r["seed"])] = d
    return rows


def spread(x):
    return "%.1f +- %.1f" % (np.mean(x), np.std(x, ddof=1)) if len(x) > 1 else "-"


def ratio(x):
    return "%.2f (%.2f to %.2f)" % (np.mean(x), min(x), max(x)) if len(x) else "-"


def main():
    rows = load()
    for scenario, title in (("chain8", "Chain of eight loops"), ("fig9", "Four loops as in Fig. 9")):
        world = World(scenario)
        gentlest = {}                                    # everybody at the median preferred rate, whatever the staleness
        for seed in range(12):
            w = 60 * world.draw(seed)[0]
            gentlest[seed] = np.abs(w - np.median(w)).sum()
        print("\n%s, 12 random draws, 780 s each.  Least deviation any common rate can have: %s" % (title, spread(list(gentlest.values()))))
        for disturb in (0, 1):
            print("\n  %s" % ("pose noise, wheel speed error and delay" if disturb else "undisturbed"))
            print("  %-31s %-8s %-14s %-14s %-12s %-14s %s" % ("method", "in touch", "news age, s", "peak age, s", "deviation", "first heard s", "meetings"))
            for label, name in NAMES.items():
                g = rows[scenario, label, disturb].values()
                ok = [r for r in g if r["connected"]]
                first = [r["first_full"] for r in g if np.isfinite(r["first_full"])]
                print("  %-31s %2d/%-5d %-14s %-14s %-12s %-14s %.0f" % (
                    name, len(ok), len(g), spread([r["stale_mean"] for r in ok]), spread([r["stale_peak"] for r in ok]),
                    spread([r["deviation"] for r in g]), spread(first), np.mean([r["meetings"] for r in g])))
            for wave in ("waves", "waves_calm"):
                a = rows[scenario, wave, disturb]
                for other in ("max", "max_ideal", "slowed_%s_by_mean" % wave, "slowed_%s_by_peak" % wave):
                    b = rows[scenario, other, disturb]
                    ok = [k for k in a if b[k]["connected"]]
                    print("    %-19s against %-27s news age x %s, peak x %s, deviation x %s; gentler in %d, fresher in %d of 12" % (
                        NAMES[wave], NAMES[other], ratio([a[k]["stale_mean"] / b[k]["stale_mean"] for k in ok]),
                        ratio([a[k]["stale_peak"] / b[k]["stale_peak"] for k in ok]), ratio([a[k]["deviation"] / b[k]["deviation"] for k in a]),
                        sum(a[k]["deviation"] < .99 * b[k]["deviation"] for k in a),
                        sum(a[k]["stale_mean"] < .99 * b[k]["stale_mean"] or not b[k]["connected"] for k in a)))
                print("    %-19s deviate at least 1 %% less than any common rate could: %d of 12 draws" % (
                    NAMES[wave], sum(a[k]["deviation"] < .99 * gentlest[k] for k in a)))
    print("\nSafety and execution")
    for disturb in (0, 1):
        g = {(s, r["positions"]): r for (s, _, d), t in rows.items() if d == disturb for r in t.values()}
        w = [r for (s, label, d), t in rows.items() if d == disturb and label.startswith("waves") for r in t.values()]
        g = list(g.values())
        total = lambda k: sum(int(r[k]) for r in g)
        print("  %s: %d runs; simulator errors: too close %d, outside %d, wheels too fast %d; steps with barrier certificate %d" % (
            "disturbed" if disturb else "undisturbed", len(g), total("sim_too_close"), total("sim_outside"), total("sim_actuator"), total("guard_steps")))
        print("    smallest distance of robot centres %.3f m, of the points the simulator tests %.3f m (limit 0.135 m)" % (
            min(r["separation"] for r in g), min(r["separation_sim"] for r in g)))
        print("    beside the loop, after 5 s: largest %.1f mm, rms of the worst run %.1f mm; early or late along the loop: %.1f mm, rms %.1f mm" % tuple(
            1000 * max(r[k] for r in g) for k in ("side_max", "side_rms", "late_max", "late_rms")))
        print("    planned meetings of the waves kept: %d of %d" % (sum(r["kept"] for r in w), sum(r["promised"] for r in w)))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    main()
