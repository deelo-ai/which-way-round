# Planning Chain Express Waves with a Graph of Convex Sets (GCS)

In J. Cha and D. A. Shell (IROS 2026), each courier is planned individually as a shortest path through a **Graph of Convex Sets (GCS)** progressing forward in time. This companion study applies the same GCS framework to plan express waves for an entire **chain** of robots simultaneously — except the shortest path runs **spatially along the chain** rather than through time: every vertex represents a pair of adjacent robots, and every edge represents one robot.

**Scope note:** This is an exploratory study rather than a replacement for our main planner. The main package ([`../expresswaves`](../expresswaves)) produced lower-deviation timetables on all 11 benchmark teams below as well as on the 4-robot example (0.47–0.48 in 10 s of search vs. 0.557 here), and supports arbitrary topologies beyond chains.

## Quick Start

From the repository root:

```bash
python gcs/example.py
```

This plans a 4-robot chain with peak staleness $\le 3.6$ laps (~30 s; speeds normalized to top speed), ending with:

```text
graph of convex sets: deviation 0.5571, limit for plans of this kind 0.5571, 20 s
the plan repeats after 2.115; robot by robot:
    prefers 0.87, drives 2 lap(s) per period, speeds 1.00 0.90
    prefers 0.69, drives 2 lap(s) per period, speeds 1.00 1.00 0.90
    prefers 0.45, drives 1 lap(s) per period, speeds 0.50 0.45 0.45
    prefers 0.27, drives 1 lap(s) per period, speeds 0.27 0.48
played from positions: peak staleness 3.6000, mean 2.9366, team deviation 0.5571: all rules kept
```

By comparison, a single slowed common speed at the same 3.6-lap peak staleness incurs a deviation of 0.84.

**Using your own loops:** Call `Row.of_loops(paths, radius, w, low, high)`, where each path maps phase to 2D position. Chains require at least 3 robots with $0 < \text{low} \le w \le \text{high}$, where only adjacent robots come into range and each pair has a single convex rendezvous region (disconnected multi-region pairs raise an error). Because plans exploit the full radius supplied, pass a slightly conservative value (examples use 98%); these plans include no timing margin for late robots.

**Dependencies:** Python 3.9+, NumPy 1.22+, and SciPy 1.9+ (which bundles the HiGHS solver). The sibling `expresswaves` package is imported directly without installation. `sizes.py` also requires a C++ compiler to benchmark `expresswaves` alongside GCS. `in_drake.py` requires Drake (`pip install drake`); without Drake, `sizes.py` falls back to our own rounding routine and one test is skipped.

## What Is Fixed vs. What GCS Optimizes

Our graph formulation fixes the qualitative communication pattern: every adjacent pair has **exactly two meetings per period** — one carrying the rightward wave and one carrying the leftward wave. Thus, GCS does not discover the wave structure from scratch; instead, it jointly optimizes the period, each robot's integer lap count, piecewise speeds, meeting times and phases, where the two waves cross, and (optionally) travel directions.

Two additional structural restrictions apply: (1) a robot relaying a wave proceeds directly to its next neighbour without holding the update for an extra lap, and (2) the two waves cross at a pairwise rendezvous rather than mid-drive. A more general mixed-integer program in `loops.py` removes the meeting-order restriction; it matched the GCS deviation on all three 3-robot chains tested, but timed out at 4 robots.

## Comparison with Cha and Shell (IROS 2026)

| Cha and Shell (IROS 2026) | This GCS Formulation |
|---|---|
| **§III:** Phases, loops, communication range $C$, frequency bounds | Identical; robot speeds are piecewise constant between meetings. |
| **§III:** Pairwise rendezvous region $\Gamma_{ij}$ in phase–phase space | Inner convex polygon inside $\Gamma_{ij}$. In §IV-B, the nominal neighbour's phase is fixed in time, reducing $\Gamma_{ij}$ to time–phase rectangles; here both neighbours' phases and time remain free optimization variables. |
| **§IV-A:** Decentralized nominal vs. courier roles discovered online | No roles — all robots are planned jointly offline with global knowledge of loops and preferred speeds. |
| **§IV-C:** Vertex = one courier rendezvous event | Vertex = an adjacent robot pair together with both its rightward and leftward meetings (period, four phases, inter-meeting gap, and cumulative wave travel times). |
| **§IV-C:** Edge = forward transition in time respecting speed bounds | Edge = one robot executing all its meetings across one full period within speed bounds and returning to its starting phase. |
| **§IV-C:** Fixed horizon $T = \mathrm{lcm}$ of neighbour lap times | Period is a continuous decision variable; preferred speeds need not lie on a discrete grid. |
| **§IV-C:** Destination nodes $(s + m, t + T)$ | Parallel edges represent distinct integer lap counts distributed across the period. |
| **§IV-C:** Costs for meeting count, balance, and spacing | Objective is §V-B's total frequency deviation, $\sum |\Delta s - w\Delta t| / T$, subject to §V-B's staleness bound as a hard constraint. |

**Why route the path along the robots?** Each meeting time couples two neighbours, so a single-robot time-trajectory cannot see team-wide staleness. Along a chain, every meeting belongs to exactly two edges, allowing a single spatial path to couple the entire team. This construction does not generalize directly to branching trees or cyclic contact graphs.

Because dividing total deviation by the variable period $T$ makes the objective fractional, we solve a short sequence of convex GCS subproblems via Dinkelbach's method (`least_rate` in `common.py`) across period intervals roughly one lap wide.

## Benchmarks and Relaxation Tightness

Random chains of unit circles turning the same way, with allowed peak staleness set to $1.6\times$ the minimum common-speed peak. Values show team deviation (normalized to top speed $= 1$), with single-core CPU times on a shared machine:

| Robots | Seed | Max edges | One common speed | GCS relaxation lower bound | Drake rounding | Branch & bound | Main planner (`expresswaves`) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 200 | 158 | 0.846 | 0.000 | 0.305 (1 s) | 0.305 (9 s) | 0.262 (5 s) |
| 4 | 201 | 60 | 0.428 | 0.260 | 0.428 (1 s) | 0.428 (3 s) | 0.128 (5 s) |
| 4 | 202 | 104 | 0.547 | 0.071 | 0.377 (1 s) | 0.377 (7 s) | 0.173 (5 s) |
| 6 | 200 | 340 | 0.863 | 0.229 | 0.386 (2 s) | 0.386 (79 s) | 0.346 (4 s) |
| 6 | 201 | 178 | 0.554 | 0.267 | 0.554 (1 s) | 0.554 (34 s) | 0.254 (4 s) |
| 6 | 202 | 272 | 0.659 | 0.176 | 0.488 (2 s) | 0.488 (75 s) | 0.277 (6 s) |
| 8 | 200 | 670 | 1.017 | 0.205 | 0.833 (6 s) | 0.466* (288 s) | 0.416 (5 s) |
| 8 | 201 | 386 | 0.854 | 0.200 | 0.854 (2 s) | 0.854* (186 s) | 0.559 (5 s) |
| 8 | 202 | 484 | 1.053 | 0.161 | 0.710 (4 s) | 0.580* (337 s) | 0.410 (6 s) |
| 11 | 200 | 1,890 | 1.508 | 0.255 | 0.789 (28 s) | 0.789* (568 s) | 0.560 (6 s) |
| 11 | 201 | 970 | 1.465 | 0.000 | 1.465 (8 s) | 1.465* (217 s) | 0.696 (8 s) |

*\*Hit the 2-minute per-graph time limit (1 minute for the final team), so better two-meeting plans may exist. With Drake installed, `python gcs/sizes.py 4 200 3` reproduces the first three rows (our built-in rounding gives 0.308 and 0.398 on seeds 200 and 202). Because `expresswaves` uses a wall-clock search budget, its values vary slightly across runs (0.32–0.39 on 8/200; 0.67–0.76 on 11/201).*

Key findings from this table:

- **Loose convex relaxation:** Allowing fractional edge flows mixes incompatible integer lap counts, pushing the GCS lower bound far below true optima (e.g., on `example.py` for periods 1.5–2.5, the relaxation gives $-1.15$ vs. $-0.60$ for the optimal path; `in_drake.py` prints both).
- **Rounding reliability drops at 8+ robots:** Drake's rounding found the exact two-meeting optimum on all six 4- and 6-robot teams, but missed 4 of the 5 larger teams compared to a standard MIP for the same restricted model (which achieved 0.466, 0.854, 0.490, 0.624, and 0.754; script omitted). Period-interval boundaries also affect rounding (splitting at integer laps instead of half-laps caused rounding to miss the optimum on `example.py`).
- **Branch and bound (`row.best`)** certifies the exact two-meeting optimum for 4 and 6 robots (up to the thin gap between inner polygons and exact rendezvous regions), but times out at 8 and 11 robots.
- **Two meetings per pair is itself restrictive:** Allowing multiple meetings per period enables strictly lower deviation, which `expresswaves` exploits. (On the final row, 11/201, its worst runs land slightly above the 0.754 two-meeting MIP optimum.) For strategy-independent lower bounds, see [`STATEMENTS.md`](../docs/STATEMENTS.md).

## Cyclic Contact Graphs: Standard MIP (`loops.py`)

`loops.py` is **not** a GCS formulation: on cyclic graphs (like a $2 \times 2$ grid), updates can take multiple routes, so no single path along the robots captures all dependencies. Instead, `loops.py` solves a standard big-$M$ mixed-integer program that jointly selects travel directions, meeting orders, and information-relay paths. Free-period whole-lap MIPs of this form are well known from two-way traffic-signal "green wave" optimization (see [`PRIOR_ART.md`](../docs/PRIOR_ART.md)).

- On a $2 \times 2$ grid of unit circles at 1 lap/time unit (98% range), `loops.py` finds the optimal directions in seconds: peak staleness drops from 1.211 laps (same direction) to 0.848 laps (alternating directions; 0.846 at full range, see S13 in [`STATEMENTS.md`](../docs/STATEMENTS.md)).
- Because cyclic graphs can benefit from periods exceeding the peak staleness cap, `loops.py` searches periods up to $1.25\times$ the cap (lowering deviation from 0.256 to 0.242 in the `test_gcs.py` example).
- Scaling is limited: practical up to 4 robots; on a $3 \times 3$ grid with free directions, no feasible plan was found within 270 s.

## Files and Tests

| File | Description |
|---|---|
| `gcs.py` | GCS shortest-path solver (relaxation, rounding, branch and bound), implementing the framework of Marcucci, Umenberger, Parrilo, and Tedrake (2024) |
| `row.py` | Spatial-chain GCS formulation for express waves |
| `in_drake.py` | Same chain formulation built with Drake's `GraphOfConvexSets` |
| `loops.py` | General-topology big-$M$ mixed-integer program |
| `common.py` | Polygonal contact extraction, period partitioning, and Dinkelbach iteration |
| `replay.py` | Independent position-only verification via `expresswaves`'s checker |
| `example.py`, `sizes.py` | Worked 4-robot example and benchmark table runner |
| `test_gcs.py` | 15 tests (~45 CPU s): run `python -m pytest gcs/test_gcs.py` from the repository root |

Every timetable produced in `test_gcs.py` is replayed independently from raw positions, confirming speed feasibility, exact deviation, and staleness satisfaction at both 100% and 98% communication range.

Verified on Linux with Python 3.13, NumPy 2.5.3, and SciPy 1.18.1 (with and without Drake 1.60.0), as well as without Drake on Python 3.9/3.10, NumPy 1.22.4, and SciPy 1.9.0 (which logs a benign warning about `mip_rel_gap`).
