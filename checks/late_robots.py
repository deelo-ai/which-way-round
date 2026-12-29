"""What if robots are off schedule?  (measured)

The planner keeps 2% of the radio range in reserve.  That covers a shorter range, not robots that are late or early.  Here teams of
paper_setting_planner.py are planned with this reserve, and every plan is played with each robot off schedule by its own fixed
amount, drawn evenly from -e to +e laps, twelve draws per plan.  The slowed common speed is played with the same errors; its
meetings lie in the middle of the contact regions.  Staleness is measured from the positions with the full range.

    python late_robots.py [teams] [seconds per plan] [share of the range planned with]        default 4 teams, 4 s, .98; about a minute"""
import sys
import numpy as np
from options import stop, words
from paper_setting_planner import N, RANGE, equal_speed_team, plan, play, same_laps, setting

TARGETS, ERRORS, DRAWS = (1.2, 1.3, 1.5), (0.0, 0.002, 0.01, 0.02), 12


def peaks(motions, period, allowed, error, seed):
    """Peak staleness as a multiple of the allowed one, for every draw; infinite if the team falls apart."""
    r = np.random.default_rng(seed)
    late = error * r.uniform(-1, 1, (DRAWS if error else 1, len(motions)))
    return np.array([play([(t, s + x) for (t, s), x in zip(motions, row)], period)[0] / allowed for row in late])


if __name__ == "__main__":
    given = words(__doc__)
    try:
        teams, seconds, share = map(float, given + ["4", "4", ".98"][len(given):])
    except ValueError:
        stop("cannot use: " + " ".join(given), __doc__)
    found = {e: [] for e in ERRORS}
    common = {e: peaks(equal_speed_team(N), 1.0, play(equal_speed_team(N), 1.0)[0], e, 1) for e in ERRORS}
    for seed in range(int(teams)):
        w, low, ideal, reference, team = setting(seed, share * RANGE)
        for target in TARGETS:
            p = plan(team, staleness=reference[0] * target, effort=seconds)
            T = p.timetable
            motions = [(np.array(t), np.array(s)) for t, s in zip(T.times, T.laps)]
            if same_laps(motions):
                continue
            for e in ERRORS:
                found[e].append(peaks(motions, T.period, reference[0] * target, e, seed))
    print("%d wave plans, %.0f%% of the range.  Peak staleness / allowed: median over all draws, 95%% below, teams cut" % (len(found[0.0]), 100 * share))
    for e in ERRORS:
        for name, x in (("waves", np.concatenate(found[e])), ("one common speed", common[e])):
            q = np.percentile(x, (50, 95), method="lower")
            print("  off by up to %.1f%% of a lap, %-17s %.2f  %.2f  %d of %d;  more than 1%% above the target: %d" % (
                100 * e, name, *q, np.isinf(x).sum(), len(x), (x > 1.01).sum()))
    sys.exit(not (np.concatenate(found[0.0]) < 1 + 1e-6).all())
