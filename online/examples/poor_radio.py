"""A row of 11 robots, two of five meetings lost.  Nobody plans for them: from the preferred speeds that they pass on, every robot computes the same
timetable, in which everybody drives whole laps between meetings.  Then one robot drops to half its speed and finds that out by itself.

    python examples/poor_radio.py [--teams 5] [--lost 0.4]          about half a minute
"""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from expresswaves_online.methods import GENTLE_LAPS, QUIET, TRIM_ENDS, WHOLE_LAPS, make_team, run
from expresswaves_online.protocol import HALT
from expresswaves_online.whole_laps import timetable

METHODS = {
    "whole laps, gentle": GENTLE_LAPS,
    "whole laps, fresher news": WHOLE_LAPS,
    "waves, K = 4, nobody waits": dict(QUIET, reserve=0.05),
    "max-consensus, repaired": TRIM_ENDS,
    "the same, slowed to 0.7": dict(TRIM_ENDS, slow=0.7),
}


def show_timetable(seed):
    preferred = make_team("random", 11, seed)[0]
    t = timetable(preferred, planned_staleness=GENTLE_LAPS["planned_staleness"])
    print(f"Team {seed}: the timetable that follows from the preferred speeds.  It repeats every {t.period:.0f} minutes.\n")
    print("robot   preferred   laps per    drives on average   meets the next robot at minute")
    print("        (mHz)       period      (mHz)")
    for i, (w, laps) in enumerate(zip(preferred, t.laps)):
        times = "  ".join(f"{x:.0f}" for x in t.meetings[i]) if i < 10 else "-"
        print(f"{i:5}   {w / 60 * 1e3:9.2f}   {laps:8}    {laps / t.period / 60 * 1e3:17.2f}   {times}")
    print(f"\nPromised if a fifth of the meetings fail: news {t.staleness:.0f} minutes old in the mean; deviation {1e3 * t.deviation:.2f} mHz.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teams", type=int, default=5, help="number of teams")
    parser.add_argument("--lost", type=float, default=0.4, help="share of all meetings that fail")
    a = parser.parse_args()
    show_timetable(0)

    options = dict(T=10000, measure_from=4000, noise=0.02, lost_meetings=a.lost)
    print(f"\n{a.teams} teams that start knowing nobody, {100 * a.lost:.0f}% of the meetings lost, 2% speed noise, minutes 4000 to 10000:\n")
    print(f"{'':32}  mean staleness (min)   deviation (mHz)   minutes above 600")
    for name, method in METHODS.items():
        runs = [run("random", 11, seed, method, **options) for seed in range(a.teams)]
        above = np.mean([(r.staleness_t[4000:] > 600).sum() for r in runs])
        print(f"{name:32}  {np.median([r.staleness for r in runs]):20.0f}   {1e3 * np.mean([r.deviation for r in runs]):15.2f}   {above:17.0f}")

    print("\nRobot 5 of team 0 drops to half its speed at minute 4000; no meeting is lost now.  Oldest news in the team, minutes:\n")
    print("minute          " + "".join(f"{t:7}" for t in range(3500, 7001, 500)))
    for name, test in (("with self-test", 1), ("without it", 0)):
        r = run("random", 11, 0, dict(GENTLE_LAPS, self_test=test), [(4000, HALT, 5, 1e6, 0.5)], T=7010, measure_from=6000, noise=0.02)
        print(f"{name:16}" + "".join(f"{r.staleness_t[t]:7.0f}" for t in range(3500, 7001, 500)))


if __name__ == "__main__":
    main()
