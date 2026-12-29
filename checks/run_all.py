"""Run every check with its default size, one after the other; the two studies of the planner in their quick mode.  Needs numpy,
scipy and, for S9, S18 and the planner, a C++ compiler.  Stops at nothing: a summary at the end says which checks passed.
Each program can also be run alone, with a count and a seed for larger runs; --help says how.

    s1_ to s18_             the statements S1 to S18 of docs/STATEMENTS.md
    waves_or_one_speed, circle_world, relay_trees, opposite_turns
                            the measured tables there
    paper_setting_planner, grids_planner, late_robots
                            studies of the planner, measured from outside
    not run by themselves:  player, circle_grids (staleness from positions, or by counting), half_speed_timetable, large_grid_waves,
                            options, and grids_player, which has a small test of its own

    python run_all.py [names of checks or their first letters, such as s12; without names: all of them]"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = ["s1_floor", "s2_s6_timetable", "s3_s4_deviation", "s5_regions", "s7_exact_rates", "s8_any_limits", "s9_certificate", "s9_limits",
          "s10_s11_graphs", "waves_or_one_speed", "circle_world", "relay_trees", "grids_player", "paper_setting_planner", "grids_planner",
          "opposite_turns", "late_robots",
          "s12_opposite_turns", "s13_radio_range", "s14_end_robots", "s15_other_layouts", "s15_small_layouts", "s16_max_consensus", "s17_large_grids", "s18_four_loops"]
OPTIONS = {"grids_planner": ["--quick"], "late_robots": ["2"]}     # without options the first would run its whole study

given = sys.argv[1:]
if given in (["--help"], ["-h"]):
    print(__doc__ + "\n\nchecks: " + " ".join(CHECKS))
    sys.exit()
chosen = [name for name in CHECKS if not given or name in given or any(name.startswith(word + "_") for word in given)]
for word in given:
    if not any(name == word or name.startswith(word + "_") for name in CHECKS):
        sys.exit("no check is called %s; there are: %s" % (word, " ".join(CHECKS)))

results = []
for name in chosen:
    print("=" * 30, name, flush=True)
    start = time.time()
    code = subprocess.run([sys.executable, os.path.join(HERE, name + ".py"), *OPTIONS.get(name, [])]).returncode
    results.append((name, code, time.time() - start))
print("=" * 30, "summary")
for name, code, seconds in results:
    print("%-22s %-6s %5.0f s" % (name, "passed" if code == 0 else "FAILED", seconds))
sys.exit(any(code for _, code, _ in results))
