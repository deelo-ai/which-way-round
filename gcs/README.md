# Waves on a row, planned with a graph of convex sets

J. Cha and D. A. Shell plan one courier at a time by a shortest path through a graph of convex sets (GCS). This folder does the same for express waves, but for a whole **row** of robots at once. The path does not run through time. It runs **along the robots**: every vertex is a pair of neighbours, every edge is one robot.

It is a small study and not a better planner. The planner of the package ([`../expresswaves`](../expresswaves)) found better plans for all eleven teams in the run shown in the table below, and for the example (.47 to .48 in 10 seconds of search, against .557 here), and it is not limited to rows.

## Run it

```
python gcs/example.py
```

from the top folder: four robots, news at most 3.6 laps old, about half a minute. It ends with

```
graph of convex sets: deviation 0.5571, limit for plans of this kind 0.5571, 20 s
the plan repeats after 2.115; robot by robot:
    prefers 0.87, drives 2 lap(s) per period, speeds 1.00 0.90
    prefers 0.69, drives 2 lap(s) per period, speeds 1.00 1.00 0.90
    prefers 0.45, drives 1 lap(s) per period, speeds 0.50 0.45 0.45
    prefers 0.27, drives 1 lap(s) per period, speeds 0.27 0.48
played from positions: peak staleness 3.6000, mean 2.9366, team deviation 0.5571: all rules kept
```

One common speed that keeps the same staleness deviates by .84 here. The unit of speed is the top speed.

**Your own loops:** `Row.of_loops(paths, radius, w, low, high)`. Each path is a function from phases to positions. A row needs at least three robots, and 0 < lowest ≤ preferred ≤ highest lap rate for each. Only neighbours in the list may meet, and each pair in one convex contact region; two regions raise an error. The plans use the radius that you give, so give a little less than the real range (the examples use 98%). They have no margin for robots that are late.

**Needs:** Python 3.9 or newer, NumPy 1.22 or newer, SciPy 1.9 or newer (it brings the solver HiGHS). The package is used from the folder next door and need not be installed. `sizes.py` also needs a C++ compiler, because it runs the planner of the package next to the graph. `in_drake.py` needs Drake (`pip install drake`). Without Drake `sizes.py` uses our own rounding, and one test is skipped.

## What the graph decides, and what we decide

We give each pair of neighbours **one meeting per period for each direction of news**: one for news that travels to the right, one for news that travels to the left. So the graph does not discover waves by itself. It chooses the period, the whole laps of every robot, the speeds, the times and places of the meetings, at which pairs the two waves cross and, if asked, the turning directions.

Two more things are fixed. A robot that carries news drives straight on to its other neighbour; it never keeps the news for an extra lap. And the two waves cross where two robots meet, one directly after the other, not inside one robot's drive. `loops.py` lets every robot choose the order of its meetings. It ended at the same deviation on the three rows of three robots where we ran both; with four robots it ran out of time.

## How it relates to the paper of Cha and Shell

| IROS paper | Here |
|---|---|
| Section III: phases, loops, range *C*, limits on the frequency | The same. Speeds are constant between two meetings. |
| Section III: rendezvous region Γ*ij* in the two phases | A convex polygon inside Γ*ij*. In Section IV-B the neighbour is nominal, so its phase is known at every time and the region becomes a set in phase and time, of which each part is replaced by a rectangle inside it. Here neither robot is fixed: both phases stay variables, and time is a variable of its own. |
| Section IV-A: nominal robots and couriers, found by meeting | No roles. All robots are planned together, by one computer that knows all loops and preferred speeds. The IROS paper plans online and from local knowledge; this program does not. |
| Section IV-C: a vertex is one rendezvous event of a courier | A vertex is a pair of neighbours with both its meetings: period, four phases, the time between the meetings, and how long each wave has been under way. |
| Section IV-C: an edge leads forward in time, within the limits on the frequency | An edge is one robot. It drives through all its meetings of one period, within its limits, and back to its starting phase. |
| Section IV-C: horizon *T* = least common multiple of the neighbours' lap times | The period is a variable. Preferred speeds need no grid. |
| Section IV-C: destination candidates (*s* + *m*, *t* + *T*) | Whole laps are parallel edges, one for every way to spread them over the period. |
| Section IV-C: costs for number, balance and spread of the rendezvous | The cost is the total frequency deviation of Section V-B, sum of abs(Δ*s* − *w* Δ*t*) over all drives, divided by the period. The staleness of Section V-B is a constraint. |

Why along the robots? A meeting time belongs to two robots, and a path through one robot's time cannot see the staleness of the team. On a row every meeting lies on exactly two edges, so one path covers everything. We do not claim that this is the only way. It does not carry over to trees with branches or to loops in the contact graph.

The division by the period makes the cost nonlinear. We therefore solve a few graphs one after another (Dinkelbach's method, `least_rate` in `common.py`), for ranges of the period about one lap wide.

## Sizes, times, and where the relaxation is loose

Random teams on circles that all turn the same way; the allowed peak is 1.6 times the least peak of one common speed. The numbers are team deviations: sums of lap rates, where top speed is 1. Times are processor seconds on one core of a shared machine.

| Robots | Seed | Edges, at most | One common speed | Limit of the relaxation | Rounding in Drake | Branch and bound | Planner of the package |
|---|---|---|---|---|---|---|---|
| 4 | 200 | 158 | 0.846 | 0.000 | 0.305 (1 s) | 0.305 (9 s) | 0.262 (5 s) |
| 4 | 201 | 60 | 0.428 | 0.260 | 0.428 (1 s) | 0.428 (3 s) | 0.128 (5 s) |
| 4 | 202 | 104 | 0.547 | 0.071 | 0.377 (1 s) | 0.377 (7 s) | 0.173 (5 s) |
| 6 | 200 | 340 | 0.863 | 0.229 | 0.386 (2 s) | 0.386 (79 s) | 0.346 (4 s) |
| 6 | 201 | 178 | 0.554 | 0.267 | 0.554 (1 s) | 0.554 (34 s) | 0.254 (4 s) |
| 6 | 202 | 272 | 0.659 | 0.176 | 0.488 (2 s) | 0.488 (75 s) | 0.277 (6 s) |
| 8 | 200 | 670 | 1.017 | 0.205 | 0.833 (6 s) | 0.466 * (288 s) | 0.416 (5 s) |
| 8 | 201 | 386 | 0.854 | 0.200 | 0.854 (2 s) | 0.854 * (186 s) | 0.559 (5 s) |
| 8 | 202 | 484 | 1.053 | 0.161 | 0.710 (4 s) | 0.580 * (337 s) | 0.410 (6 s) |
| 11 | 200 | 1890 | 1.508 | 0.255 | 0.789 (28 s) | 0.789 * (568 s) | 0.560 (6 s) |
| 11 | 201 | 970 | 1.465 | 0.000 | 1.465 (8 s) | 1.465 * (217 s) | 0.696 (8 s) |

\* Stopped by the time limit of two minutes per graph (one minute for the last team), so a better plan of this kind may exist. With Drake installed, `python gcs/sizes.py 4 200 3` makes the first three rows again; our own rounding gives slightly other values (.308 and .398 in the first and third row). The planner of the package stops by the clock, so its column changes from run to run: for 8 robots, seed 200, further runs gave .32 to .39; for 11 robots, seed 201, .67 to .76.

* **The relaxation is loose for the team.** If edges may also be used in part, the GCS program gives a lower limit. For the team it is far below the best plan found, because a mixture of edges with different whole laps costs less than any real plan. For the four robots of `example.py` and periods 1.5 to 2.5 the relaxation is −1.15 and the best path −.60 (`in_drake.py` prints both).
* **Rounding** in Drake found the best plan of this kind in all six teams of four and six robots. From eight robots on do not trust it. For the last five rows an ordinary mixed-integer program for the same two meetings per pair (program not included) found .466, .854, .490, .624 and .754; rounding missed four of these five. The cuts between the ranges of the period matter too: when we cut at whole laps and not halfway between, rounding missed the best plan in `example.py` as well.
* **Branch and bound** (`row.best`) finds and proves the best plan of this kind for four and six robots, up to the thin rim between the polygons and the true regions. At eight and eleven robots it ran out of time, and at eleven it did not improve on the rounded plans.
* **The limits hold for plans of this kind only.** With several meetings per neighbour and period, news can be as fresh at much less deviation. The planner of the package may use such plans. In the last row its lead is not certain: its worst runs end slightly above the .754 that two meetings per pair can reach. For limits that hold for every strategy see [STATEMENTS.md](../docs/STATEMENTS.md).

## Loops in the contact graph: an ordinary mixed-integer program

`loops.py` is **not** a graph of convex sets. On a 2 × 2 block news has a choice of ways, and no single path along the robots covers that. The file holds an ordinary mixed-integer program with large constants. It chooses the turning directions, the order in which each robot passes its meetings, and the relays of the news. Programs with a free period and whole laps are not new; two-way green waves on a street are planned in this way (see [PRIOR_ART.md](../docs/PRIOR_ART.md)).

* 2 × 2 circles, one lap per time unit, 98% of the range: least peak 1.211 laps if all turn the same way and .848 if neighbours turn opposite ways (.846 with the full range, see S13 in [STATEMENTS.md](../docs/STATEMENTS.md)). It finds the directions in a few seconds.
* On loops the period may be longer than the allowed peak, so the program tries periods up to 1.25 times the peak. In the example in `test_gcs.py` this lowers the deviation from .256 to .242.
* It is slow. We used it for up to four robots. On 3 × 3 circles with free directions we found no plan within 270 seconds.

## Files and tests

| File | What it is |
|---|---|
| `gcs.py` | shortest paths in a graph of convex sets: branch and bound, relaxation, rounding. The method is that of Marcucci, Umenberger, Parrilo and Tedrake (2024); the code is ours |
| `row.py` | the graph for waves on a row |
| `in_drake.py` | the same graph as a Drake `GraphOfConvexSets`, solved with Drake's relaxation and rounding |
| `loops.py` | the ordinary mixed-integer program for any contact graph |
| `common.py` | contact regions as polygons, ranges of the period, least deviation per time |
| `replay.py` | plays a plan with the checker of the package, which sees positions only |
| `example.py`, `sizes.py` | the example and the table above |
| `test_gcs.py` | 15 tests, about 45 seconds of processor time: `python -m pytest gcs/test_gcs.py` from the top folder |

Every plan that the programs return in the tests is played from positions by the checker of the package. It must be legal, deviate as much as the program said, and be no staler than allowed, both with the full range and with 98% of it.

Tested on Linux with Python 3.13, NumPy 2.5.3, SciPy 1.18.1, with and without Drake 1.60.0; and without Drake on Python 3.9 and 3.10, NumPy 1.22.4, SciPy 1.9.0 (which prints a harmless warning about the option `mip_rel_gap`).
