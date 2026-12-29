"""Runs that include the arena's own start-up drive, as a submission to the Robotarium would (simulation only).

    python code/official_start.py > official_start.txt        after code/study.py, which sets the slowed rates; 7 minutes"""
import argparse
import contextlib
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import express_wave_robotarium as E  # noqa: E402

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
print("Runs of 780 s in the official simulator, each after the arena's own start-up drive; two layouts, four draws, three methods.  Simulation only.\n")
rates = {(r["scenario"], int(r["seed"])): float(r["rate"]) for r in csv.DictReader(open(os.path.join(HERE, "..", "results.csv")))
         if r["label"] == "slowed_waves_calm_by_mean" and r["disturb"] == "0"}
for scenario in ("chain8", "fig9"):
    for draw in range(4):
        for method, target, rate in (("waves", "avg*1.3", 0.0), ("max", "avg", 0.0), ("slowed", "avg", rates[scenario, draw])):
            with contextlib.redirect_stdout(io.StringIO()):
                a = E.run(dict(E.CONFIG, scenario=scenario, method=method, seed=draw, target=target, rate=rate, show=False,
                               realtime=False, quiet=True, log=""))
            print("%-6s draw %d %-7s start-up %2.0f s, total %.0f s | news age %5.1f s, deviation %5.2f laps/min | planned meetings kept %d of %d"
                  " | simulator errors %d %d %d, barrier steps %d, smallest distance %.3f m" % (
                      scenario, draw, method, a["setup_seconds"], a["setup_seconds"] + E.CONFIG["duration"], a["stale_mean"],
                      60 * a["dev_mean"], a["kept"], a["promised"], a["sim_too_close"], a["sim_outside"], a["sim_actuator"],
                      a["guard_steps"], a["separation"]), flush=True)
