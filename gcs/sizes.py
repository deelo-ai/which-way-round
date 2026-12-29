"""How far does the graph of row.py go?  The table of the README: the best plan by rounding the relaxation (in Drake if it is installed), by
branch and bound, and by the planner of the package.

Random teams on circles, preferred lap rates uniform in [.35, 1.5] over 1.5, lowest .267 or the preferred rate, highest 1, all turning the same way.
Allowed peak: 1.6 times the least peak of one common speed.  Times are processor seconds.  Less than a minute for a team of four, about ten
minutes for eight or eleven.
"""
import argparse
import time
from types import SimpleNamespace
import numpy as np
from common import INF, least_rate
from replay import circles, common_speed, replay
from row import Row, best, build, ranges, read
from expresswaves import plan
try:
    import in_drake
except ImportError:
    in_drake = None


def team_of(n, seed, share=1.6):
    """(preferred, lowest, highest lap rates, team of the package, allowed peak, deviation of the best common speed that keeps it)"""
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n) / 1.5
    low, high = np.minimum(w, 0.4 / 1.5), np.ones(n)
    team = circles(w, low, high)
    common = common_speed(team)
    S = share * common.laps / w.max()
    return w, low, high, team, S, common.deviation(common.best(S))


def by_rounding(row, S, rate, drake=False, tries=100):
    """The best plan from rounding alone.  Returns (deviation, limit from the relaxation, plan)."""
    limit = [rate]

    def solve(limits, rate):
        r = SimpleNamespace(value=INF, bound=INF, seconds=0)
        g, s, t = build(row, S, limits, rate)
        if g.edges and drake:
            r.bound, r.value, path = in_drake.solve(g, s, t, rate * limits[1], tries)
        elif g.edges:
            flow = g.solve(s, t, whole=False)
            r.bound, (r.value, path, _) = flow.value, g.rounded(s, t, flow.flow, tries) if flow.flow is not None else (INF, None, None)
        limit[0] = min(limit[0], rate + min(r.bound, 0) / limits[0])
        if r.value < -1e-6:
            points = g.along(path)[1]
            r.plan, r.period = read(row, path, points), points[0][0]
        return r
    rate, _, found = least_rate(solve, ranges(row, S), rate)
    return rate, max(limit[0], 0.0), found


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("robots", nargs="?", type=int, default=4, help="robots in the row")
    p.add_argument("seed", nargs="?", type=int, default=200, help="of the first team")
    p.add_argument("teams", nargs="?", type=int, default=3, help="number of teams")
    p.add_argument("seconds", nargs="?", type=int, default=120, help="for every graph")
    a = p.parse_args()
    n, seconds = a.robots, a.seconds
    for k in range(a.seed, a.seed + a.teams):
        w, low, high, team, S, common = team_of(n, k)
        row = Row.circles(w, low, high)
        rate, line, clock = common * (1 + 1e-6), [], time.process_time()

        def note(name, deviation, found):
            nonlocal clock
            if found is not None and found.times is not None:
                rep = replay(team, found)
                assert rep.ok and rep.peak <= S * (1 + 1e-6) and abs(rep.deviation - deviation) < 1e-5, rep
            line.append("%s %.4f (%.0f s)" % (name, deviation, time.process_time() - clock))
            clock = time.process_time()
        rounded, limit, found = by_rounding(row, S, rate, drake=in_drake is not None)
        note("rounded in Drake" if in_drake else "rounded", rounded, found)
        r = best(row, S, rate=min(rate, rounded * (1 + 1e-6)), seconds=seconds)
        note("branch and bound", r.deviation, r)
        line[-1] += ", limit %.4f" % r.bound
        p = plan(team, staleness=S, effort=10)
        note("our planner", p.deviation, None)
        edges = max(len(build(row, S, limits)[0].edges) for limits in ranges(row, S))
        print("%d robots, seed %d, peak %.2f, at most %d edges: common speed %.4f, limit of the relaxation %.4f," % (n, k, S, edges, common, limit),
              ", ".join(line), flush=True)


if __name__ == "__main__":
    main()
