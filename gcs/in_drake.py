"""The graph of row.py as a GraphOfConvexSets in Drake, with Drake's own relaxation and rounding.  Optional: nothing else here needs Drake.

    pip install drake                  tested with Drake 1.60.0 on Linux, Python 3.13
    python in_drake.py                 one team of four robots, three ranges of the period: Drake next to gcs.py

Drake wants costs that are not negative.  Ours are "deviation in one period - rate * period", so rate * (longest period) is added on the last
edge of every path and taken off again at the end."""
import logging
import time
import numpy as np
from pydrake.geometry.optimization import GraphOfConvexSets, GraphOfConvexSetsOptions, HPolyhedron
from pydrake.solvers import Binding, ClarabelSolver, Constraint, Cost, L1NormCost, LinearConstraint, LinearCost
from common import INF
from row import Row, build, ranges, read

logging.getLogger("drake").setLevel(logging.WARNING)                # else it reports every solve


def translate(g, shift):
    """gcs.Graph -> (Drake graph, its vertices).  Two vertices may have several edges in between: one for every way to spread whole laps."""
    drake, V = GraphOfConvexSets(), []
    for k, s in enumerate(g.sets):
        one = np.eye(s.n)
        V.append(drake.AddVertex(HPolyhedron(np.vstack([one, -one] + [a for a, _ in s.rows]), np.r_[s.high, -s.low, [b for _, b in s.rows]]), str(k)))
    for e in g.edges:
        d = drake.AddEdge(V[e.u], V[e.v], str(e.k))
        x = np.r_[d.xu(), d.xv()]
        rows = lambda forms: (np.array([np.r_[f.u, f.v] for f in forms]), np.array([f.c for f in forms]))
        d.AddCost(Binding[Cost](L1NormCost(*rows(e.absolute)), x))
        slope, c = rows([*e.zero, *e.below])                       # slope . x + c = 0 for the first ones, <= 0 for the others
        least = np.r_[-c[:len(e.zero)], np.full(len(e.below), -INF)]
        d.AddConstraint(Binding[Constraint](LinearConstraint(slope, least, -c), x))
        if e.linear is not None:
            d.AddCost(Binding[Cost](LinearCost(np.r_[e.linear.u, e.linear.v], e.linear.c + shift), x))
    return drake, V


def solve(g, source, target, shift, paths=50, seed=0):
    """(relaxation, cost of the best rounded path, its edges); both costs without the shift."""
    drake, V = translate(g, shift)
    options = GraphOfConvexSetsOptions()
    options.convex_relaxation, options.preprocessing, options.solver = True, False, ClarabelSolver()
    options.max_rounded_paths = 0
    relaxed = drake.SolveShortestPath(V[source], V[target], options).get_optimal_cost() - shift
    options.max_rounded_paths, options.max_rounding_trials, options.rounding_seed = paths, 20 * paths, seed
    r = drake.SolveShortestPath(V[source], V[target], options)
    if not r.is_success():
        return relaxed, INF, None
    return relaxed, r.get_optimal_cost() - shift, [g.edges[int(e.name())] for e in drake.GetSolutionPath(V[source], V[target], r)]


def main():
    w = np.array([0.87, 0.69, 0.45, 0.27])
    team, S, rate = Row.circles(w, np.minimum(w, 0.27), np.ones(4), corners=6), 3.6, 0.84                # .84: the best common speed
    print("cost of a path = deviation in one period - %.2f * period; below 0 it beats the best common speed" % rate)
    print("%-18s %6s | %11s %10s | %11s %10s %6s" % ("period", "edges", "relaxation", "best path", "in Drake", "rounded", "time"))
    for limits in ranges(team, S):
        g, s, t = build(team, S, limits, rate)
        if not g.edges:
            print("%.2f to %.2f       no path" % limits)
            continue
        ours, exact = g.solve(s, t, whole=False), g.solve(s, t)
        begin = time.perf_counter()
        relaxed, rounded, path = solve(g, s, t, rate * limits[1])
        costs = ours.value, exact.value, relaxed, rounded
        print("%.2f to %.2f %11d | %11.4f %10.4f | %11.4f %10.4f %5.1fs" % (*limits, len(g.edges), *costs, time.perf_counter() - begin))
        if path and rounded < -1e-6:
            points = g.along(path)[1]
            plan = read(team, path, points)
            laps = [round(s[-1] - s[0]) for s in plan.laps]
            print("    Drake's plan: period %.3f, laps %s, deviation %.4f" % (plan.period, laps, rate + rounded / plan.period))


if __name__ == "__main__":
    main()
