# `expresswaves`: The Centralized Planner

Robots patrol closed loops continuously and exchange information only when two robots come within radio range. Given each robot's loop geometry, preferred speed, speed limits, and a target staleness bound, `expresswaves` computes a periodic timetable — specifying where each robot is at every instant — that keeps staleness within the target while staying as close as possible to every robot's preferred speed. If permitted, it also optimizes each robot's travel direction (clockwise or counter-clockwise).

The planner evaluates two families of schedules and recommends whichever achieves lower deviation for your team:

- **Slowed common speed:** Every robot operates at one shared lap rate (as in max-consensus), slowed down until its staleness matches the allowed budget.
- **Express waves:** Waves of updates sweep across the team at coordinated intervals; each robot accelerates only while relaying a wave and cruises near its preferred speed in between.

This package accompanies J. Cha and D. A. Shell, *"Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets"* (IROS 2026). Full mathematical statements and proofs appear in [`STATEMENTS.md`](STATEMENTS.md).

**Terminology.** *Peak staleness* is the maximum age of the oldest update any robot holds about any other. *Team deviation* is the time-averaged sum across all robots of $|\text{actual speed} - \text{preferred speed}|$, in laps per unit time. *Ideal max-consensus* places every robot at the team's fastest preferred lap rate using the best starting phases found.

[Install](#install) · [Command line](#command-line) · [Python API](#python-api) · [Margins](#margins-for-real-robots) · [How it works](#how-it-works) · [Guarantees](#what-is-guaranteed) · [Benchmarks](#benchmarks) · [Limits](#limits-of-this-code)

## Install

From the repository root:

```bash
pip install .          # installs numpy, scipy, and compiles cpp/core.cpp with your C++ compiler
```

You can also run directly from the source tree without installing (from the repository root or with `PYTHONPATH` set). In that case, the C++ core is compiled on first use via `g++` (or `$CXX`), or explicitly via `python -m expresswaves build`. Without a C++ compiler, everything still runs except local search and the one-wave dynamic program: the planner falls back to closed-form waves refined by linear programming, and notes in its summary that search was skipped.

Set `EXPRESSWAVES_THREADS` to control the search thread count (default: up to 4). Because search budgets use wall-clock time, a busy CPU fits fewer iterations and may produce slightly weaker plans; set `EXPRESSWAVES_CLOCK=processor` to budget by CPU time instead. Note that the time budget covers only the wave search — the common-speed search and (for > 20 robots) post-refinement run in addition (under `"normal"` = 4 s, planning 121 or 225 robots took 12–43 CPU seconds total).

## Command Line

```bash
expresswaves plan team.json --times-consensus 1.4 --out plan.json
expresswaves freshest team.json --directions free
expresswaves frontier team.json --points 10 --csv frontier.csv
expresswaves regions team.json --out regions.json
expresswaves check team.json plan.json
```

- `plan`: Generates a timetable — above, keeping peak staleness within $1.4\times$ ideal max-consensus.
- `freshest`: Optimizes travel directions and starting phases for a single common speed.
- `frontier`: Traces the full staleness-vs.-deviation trade-off curve.
- `regions`: Extracts the pairwise rendezvous regions where neighbours can communicate.
- `check`: Independently replays a saved timetable from robot positions alone.

### The Team File

```json
{"time_unit": "s", "speed_unit": "distance", "radius": 14,
 "robots": [
  {"name": "market", "path": {"kind": "polyline", "points": [[80,45],[100,35],[150,45],[150,80],[80,80]]}, "preferred": 0.7, "minimum": 0.2, "maximum": 1.6},
  {"name": "east",   "path": {"kind": "circle", "x": 185, "y": 62, "radius": 25}, "preferred": 1.2, "minimum": 0.2, "maximum": 1.6}]}
```

`radius` specifies the communication range. Three built-in path shapes are supported (`direction`, `start`, `a`, `b`, and `phase` are optional):

```json
{"kind": "circle", "x": 185, "y": 62, "radius": 25, "direction": 1, "start": 0}
{"kind": "lissajous", "x": 0, "y": 0, "width": 28, "height": 20, "a": 1, "b": 2, "phase": 0.25, "start": 0}
{"kind": "polyline", "points": [[80,45], [100,35], [150,45], [150,80], [80,80]]}
```

- **Circle:** Counter-clockwise for `direction: 1` (default) and clockwise for `-1`; `start` sets the angle at phase 0, measured in laps.
- **Lissajous curve:** At phase $s$, the position is $(x + \text{width}\cdot\sin(2\pi(a u + \text{phase})),\; y + \text{height}\cdot\sin(2\pi b u))$ where $u = s + \text{start}$. Note that `width` and `height` are **half-extents** (so the example above spans 56 × 40). Integers `a` and `b` default to 1, and `phase` defaults to 0.25 laps (giving an ellipse when `a = b = 1`). Negate both `a` and `b` to reverse traversal.
- **Polyline:** Closed automatically from the last vertex back to the first; traversed in the listed order.

**Speed units.** Set `"speed_unit"` to `"laps"` (default, laps per time unit) or `"distance"`, either globally or per robot. Under `"distance"`, `preferred` and `minimum` represent lap-averaged ground speeds, whereas `maximum` is enforced at *every* point along the curve (so on a non-uniformly parameterized curve such as a Lissajous figure, the peak-speed point limits the maximum lap rate). The printed summary always reports the effective lap rates used. If omitted, `minimum` defaults to half the preferred speed and `maximum` defaults to the team's fastest preferred lap rate. As in Cha and Shell, minimum speeds must be strictly positive.

**Additional file-level options.** You may include `"late": 0.01` and `"directions": "free"` at the top level, `"direction": "given"` or `"free"` on individual robots, `"range_margin": 0.02` alongside `radius`, or `"patch_margin"` alongside explicit contacts. Command-line flags `--late` and `--directions` override file settings. Saved timetables record `"directions"`, and `check` rejects any timetable that reverses a robot marked `"given"`. Unknown keys in a team file raise an error so typos are caught immediately.

**Specifying contacts directly.** Instead of geometric paths and a radius, a file may specify pairwise phase contacts directly: `"contacts": [{"robots": [0, 1], "at": [0.5, 0.0]}, {"robots": [1, 2], "patches": [[[0.4, 0.9], [0.6, 0.9], [0.5, 1.1]]]}]`. Robots can be referenced by index or name, and every patch must be convex (non-convex polygons are rejected). Contacts may also include `"outer"` polygons enclosing the full rendezvous region (exported by `expresswaves regions --out` and used by lower-bound calculations; those patches reflect the full range).

## Python API

```python
from expresswaves import Robot, Team, circle, lissajous, polyline, plan

robots = [Robot(circle(2.02 * i, 0, 1), preferred=w, minimum=0.4, maximum=1.5)     # speeds in laps per time unit
          for i, w in enumerate([0.7, 1.3, 0.5, 0.9, 1.5, 0.6, 1.1])]
team = Team.from_robots(robots, radius=0.25, time_unit="ks",
                        directions="free",   # allow the planner to choose each robot's travel direction
                        late=0.01)           # tolerate up to 1% of a lap of timing error per robot (default 0)

p = plan(team, times_consensus=1.5)          # allow peak staleness up to 1.5x ideal max-consensus
print(p)                                     # summary: metrics, bounds, recommendation, and rationale
p.timetable.times[3], p.timetable.laps[3]    # piecewise-linear breakpoints (time, unwrapped phase) for robot 3
p.timetable.unroll(0, 100)                   # evaluate schedule over any time interval
p.timetable.save("plan.json")                # or .csv with columns: robot,direction,time,laps
```

| Goal | Call |
|---|---|
| Cap peak staleness | `plan(team, staleness=8.0)`, `times_floor=1.3`, or `times_consensus=1.4` |
| Cap team deviation | `plan(team, deviation=1.2)` |
| Optimize time-averaged staleness | `judge="mean"` |
| Match exact preferred long-run lap rates | `plan(team, exact_rates=True)` (target optional) |
| Compute the full trade-off frontier | `frontier(team, points=10)` |
| Find the freshest single-speed schedule | `freshest(team)` (see below) |
| Adjust search budget | `effort="fast"` (no search), `"normal"` (4 s), `"thorough"` (60 s), or a float in seconds |

Note that `times_consensus` scales relative to the best single-speed phases found. On graphs with cycles, higher search effort can discover slightly fresher single-speed phases, tightening the effective target; pass an explicit `staleness` value when comparing across effort levels.

**Custom paths and contacts.** Paths can be created with `circle`, `lissajous`, `polyline`, or `Path(f, max_speed=...)` for an arbitrary callable mapping phase in $[0, 1)$ to 2D coordinates (`Robot(..., unit="distance")` accepts ground speeds). To specify contacts directly without geometry, use `Team(preferred, [(i, j, phase_i, phase_j), ...], minimum, maximum)`, `Contact(i, j, [convex_polygons])`, or `Team.chain(preferred, ...)`.

**Fields on a `Plan` object.** `timetable`, `recommendation`, and `reason`; `peak` (guaranteed while the timetable is followed), `mean` (replayed), and `deviation`; `floor` (universal staleness lower bound); `lower_bound` (universal deviation lower bound, or `None` when no proof applies); `slowed`, `waves`, and `consensus` sub-objects with identical metrics; `report` from the independent checker; `range_needed` (minimum fraction of radio range that still satisfies the target on replay, also on `slowed` and `waves` up to 80 robots); and `notes` (warnings if search was skipped, regions were coarsely covered, or loops overlap heavily enough that no coordination is needed).

### Choosing Travel Directions

Set `directions="free"` to optimize travel direction per robot, `"given"` to preserve input paths, or `"reversed"` to flip all paths. You can also pass a per-robot list or override individual robots via `Robot(..., direction="given")`. The default is `"given"` because physical routes are often one-way; if your loops can be traversed either way, setting `"free"` is often the single highest-leverage option (especially on square grids).

Selected directions are stored in `p.team.turn` (`1` as given, `-1` reversed). **Timetable phases always advance in the robot's chosen travel direction:** for a robot with turn `-1`, timetable phase `s` corresponds to phase `-s` along the original input path (likewise in saved `.csv` files, where original-path phase is `laps` when `direction == 1` and `-laps` when `direction == -1`). `p.team.robots[i].path` already reflects the chosen direction. Because the slowed common speed and express waves may select different directions, inspect `option.timetable.team.turn` for each candidate.

When directions are free, the common-speed baseline and ideal max-consensus optimize their directions too, and lower bounds account for whichever direction traverses each loop faster. Every robot keeps a fixed direction for all time; lower bounds do not cover robots that reverse mid-lap (shuttling back and forth between adjacent contacts can be fresher).

### Optimizing One Common Speed

When all robots share a single lap rate, only two choices remain — travel directions and initial phases — yet they substantially reduce staleness at zero deviation cost:

```python
from expresswaves import freshest

team = Team.from_robots(robots, radius=0.25, directions="free")
best = freshest(team)                        # judge="mean" for time average; speed=1.2 for a fixed lap rate
best.direction, best.start                   # per robot: 1 or -1, and phase at t = 0 along the original path (in laps)
best.peak_laps, best.as_given                # peak staleness in laps, vs. keeping original directions
```

Peak staleness (in laps) for one common speed on unit circles separated by 0.02 radii with communication range 0.25 (no margins):

| Topology | All same direction (best starts found) | Optimized directions & starts | Pattern |
|---|---:|---:|---|
| $4 \times 4$ grid (16 robots) | 2.84 | 1.846 | Chessboard alternating directions |
| $7 \times 7$ grid (49 robots) | 4.96 | 3.346 | Chessboard alternating directions |
| $11 \times 11$ grid (121 robots) | 7.59 | 5.346 | Chessboard alternating directions |
| $15 \times 15$ grid (225 robots) | 10.59 | 7.346 | Chessboard alternating directions |
| Chain of 11 robots | 5.460 | 5.346 | Only the two end robots reversed |

On a $k \times k$ square grid, alternating directions yields $k/2$ laps minus the 0.154-lap contact duration — and with point contacts, no strategy can beat it (S12, S13). **However, alternating turns is not universally optimal:** on honeycomb grids it is **18–29% staler** than same-direction motion, and on irregular topologies neither heuristic is reliably best (S15). Accordingly, the planner searches from input directions, alternating directions (where bipartite), and single-/group-flip moves (on chains, only end robots are flipped, since flipping interior robots never helped). Results are best found, not guaranteed globally optimal.

## Margins for Real Robots

**Timing margin (`late`).** Passing `late=0.01` guarantees that every planned meeting still occurs — and the promised staleness still holds — even if each robot independently drifts up to 1% of a lap ahead of or behind schedule. The default is `0` because safe tolerances depend on your hardware; without a timing margin, errors as small as 0.2% of a lap can already break meetings. The maximum feasible margin depends on contact duration (`team.largest_late()` computes it, and exceeding it raises an informative error): for unit circles 0.02 apart with range 0.25, the maximum is 0.0193 laps (0.0197 without the range margin); point contacts allow none. The printed summary always states either the guaranteed margin or the largest feasible one.

**Margins are hard cutoffs.** Even a 2% overrun past the stated margin (0.0102 instead of 0.01 laps) can miss a meeting cleanly and cause staleness to jump abruptly (see [Late robots](#late-robots)). Always size `late` for worst-case tracking error, not typical error.

**Range margin (`range_margin`).** By default, plans use 98% of the nominal radio range (`range_margin=0.02`), guaranteeing the target even if effective range drops by 2% simultaneously with `late`. Note that a range margin alone does not protect against timing errors. Customize via `Team.from_robots(..., range_margin=0.05)` (or `0` for none). For directly specified contacts, `Team(..., patch_margin=0.02)` shrinks each convex patch toward its centroid (default `0`). Point contacts have zero extent and admit no margin.

**Fair comparisons.** The slowed common-speed baseline is planned with the exact same margins as express waves (the summary also notes its zero-margin deviation). Universal lower bounds, ideal max-consensus (`times_consensus`), and the checker's nominal replay always refer to full range and on-time robots so plans with different margins share a consistent reference scale.

## How It Works

1. **Rendezvous-region extraction.** For each adjacent pair of paths, phase pairs within range are sampled on a grid, split into connected components, and covered by up to 16 inner convex polygons per component. Every polygon lies *strictly inside* the true rendezvous region by subtracting a chord-approximation error bound from the radius (zero for polylines, analytic second-derivative bounds for circles/Lissajous curves, and a bound from `max_speed` for custom functions; omitting `max_speed` yields an uncertified estimate flagged `certified = False`). Outer hulls enclose the full region for lower bounds. With `late=d`, each polygon edge with unit normal $(a, b)$ shifts inward by $d(|a| + |b|)$, leaving exactly the nominal phase pairs that stay inside under independent $\pm d$ perturbations.
2. **Common-speed optimization.** Simulated annealing (`phases.py`, `directions.py`) optimizes initial phases (and directions if free) for up to 3,000 robots, seeded from patch centroids, relay trees, random trees, and graph-symmetry patterns. This establishes the baseline to beat, the `times_consensus` reference (re-evaluated at full range), and warm starts for later stages.
3. **Closed-form express waves** across candidate periods and relay trees satisfying the target staleness.
4. **One-wave dynamic program.** On trees, a dynamic program over the interval between outward and inward waves optimizes sprint speeds, contact positions, and crossing locations subject to individual speed limits.
5. **Linear-programming refinement.** Once meeting order, inter-meeting integer lap counts, and contact patches are fixed, optimizing meeting times, contact phases, and the shared period is a linear program. (In Cha and Shell's GCS terminology, meeting order and lap counts correspond to the discrete path, while the remaining continuous variables form the convex set.) This step also repairs minor target or speed-limit violations.
6. **Clockwork meeting thinning (`clockwork.py`).** On chains, square grids, and other topologies where single-speed meetings fall on a regular clock (up to 1,000 robots), the planner tiles the common-speed timetable over $K$ laps and drops as many meetings as the staleness budget permits. Skipping a meeting lets a robot drop a whole lap and run closer to its preferred speed. Annealing selects which meetings to retain, and Step 5 fine-tunes their phases. On large grids, this produces nearly all of the savings.
7. **Multi-rate zones (`gears.py`).** On chains and trees up to 20 robots, contiguous clusters of slower robots complete $K - 1$ laps while faster clusters complete $K$. The planner searches over cluster boundaries and refines with Step 5.
8. **General local search** (up to 80 robots) explores arbitrary meeting sequences — uneven waves, held updates, extra meetings, and (when free) direction flips — warm-started from Steps 2–7 and refined via Step 5.
9. **Independent verification (`checker.py`).** Replays the winning timetable directly from dense trajectory samples, importing no planner internals, verifying speed limits, staleness, and deviation from raw positions alone.

On graphs with cycles, Steps 3–4 run over strong spanning relay trees (including separate gather/broadcast trees), while Steps 6 and 8 exploit all contacts. A one-lap period reduces to a slowed common speed and is never counted as a wave win.

## What Is Guaranteed

Summary of the theorems actively used by the planner (see [`STATEMENTS.md`](STATEMENTS.md) for exact conditions and proofs). All statements concern steady-state centralized timetables. Here $P = 1/W$ is the minimum lap time at top speed $W$, $S^*$ is the S1 staleness floor, $K$ is the wave period in laps at speed $W$, and $n$ is the team size.

| ID | Summary | Where used | Status |
|---|---|---|---|
| S1 | Trees with one convex region per contact and disjoint contact arcs: no strategy beats $S^* = \max_{\text{pairs}}(\text{fastest relay} + \text{longest fastest lap along route})$; equals $nP/2$ on a half-lap chain. | `floor` | Proved |
| S2 | Common top speed $W$, waves of period $K$ laps: peak staleness $\le S^* + (K - 1)P$ on chains and $\le S^* + KP$ on trees from the optimal hub; per-robot deviation $\le 3W/K$ (degree 2), $4W/K$ (degree $> 2$), or $2W/K$ (degree 1). | Step 3 | Proved |
| S3 | Chains or single routes in trees, point contacts, **distinct contact phases per interior robot**: universal deviation lower bound given by two closed forms (one per direction), scaling as $\approx 1/K$ of max-consensus cost. (Prints nothing when slack makes the bound 0; `STATEMENTS.md` covers coincident contacts too.) | `lower_bound` | Proved (point contacts only) |
| S4 | With less than one extra lap above $S^*$, a single common speed is globally optimal. | `recommendation` | Proved for chains and single tree routes with point contacts and distinct interior phases; fails on large grids with radio range |
| S5 | For contact regions spanning **strictly less than one lap across the diagonal**, equal-speed teams on a chain have peak staleness $\ge (n - b_1 - b_{n-1})/(2w)$, whereas corner-to-corner waves surpass this (unit circles, same turn: from 56 robots; from 57 if end robots may reverse). Requires minimum speed $\le W/2$. | `waves.corner_wave` | Proved; crossover computed |
| S7 | Every robot can match its exact long-run preferred lap rate provided $K \ge 3/(r - q)$ on chains or $4/(r - q)$ on trees, where $r, q$ are preferred and minimum speeds divided by $W$. | `exact_rates=True` | Proved |
| S8 | Heterogeneous speed limits on arbitrary trees with convex regions: peak $\le S^* + G + O(M)$ for any period $G > 8M$ ($M$ = slowest robot's fastest lap), given minimum speeds $\le$ half of maximum speeds. | `waves.landing_wave` | Proved |
| S10 | Point-contact staleness floor for general connected graphs, plus single-relay-tree wave schedules. | `floor`, Step 3 | Proved |

Statements S6 (bounded concurrent sprinters), S9 (certified 11-robot lower bounds), and S11 (single-meeting-per-period slowness) are also verified in `tests/test_statements.py`, though not invoked by the planner.

On cyclic graphs with finite contact regions, `floor` prints *"fastest relay plus the longest stretch out of range"* — applying S1's endpoint argument directly to general graphs (not separately numbered in `STATEMENTS.md`). With finite contact regions, only a very weak deviation lower bound is known (end of S9), so none is printed.

## Benchmarks

Benchmarked on 4 shared CPU cores (1 search thread in the first two studies, 2 in the rest). Times are CPU seconds unless labelled wall time. Every tabulated plan (except the 100,000-robot chain) was verified by `checker.py`, and 33 plans were cross-checked by an independent simulator with zero disagreements. Because local search is time-bounded, individual runs vary by up to ~10% (more on complex graphs).

### Eleven Circles in a Row

Matching the IROS paper's team size (`python checks/paper_setting_planner.py table` prints this from saved runs). Setup: gap 0.02, radio range 0.25 loop radii, preferred speeds uniform in $[0.35, 1.5]$, minimum speed $\min(0.4, w_{\text{pref}})$, top speed 1.5 (our calibration, not the authors' data), across 80 random teams. Both strategies choose travel directions freely (reversing the two end robots for one common speed) and preserve 1% lap timing and 2% range margins. Staleness targets are multiples of the common-speed max-consensus guarantee with those margins and directions (5.368 laps peak, 5.118 mean). Budget: 8 CPU s per peak case, 4 CPU s per mean case. Table reports median team deviation as a fraction of ideal max-consensus:

| Allowed staleness | ×1.05 | ×1.1 | ×1.2 | ×1.25 | ×1.3 | ×1.4 | ×1.5 | ×2.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **By peak:** slowed common speed | 0.89 | 0.81 | 0.69 | 0.65 | 0.62 | 0.58 | 0.57 | 0.54 |
| Recommended plan | 0.87 | 0.79 | 0.64 | 0.58 | 0.52 | 0.41 | 0.33 | 0.15 |
| **Teams (of 80) where waves save ≥ 1%** | **4** | **15** | **68** | **78** | **79** | **79** | **80** | **80** |
| …vs. common speed with *no* margins | 3 | 11 | 66 | 73 | 79 | 79 | 80 | 80 |
| …vs. baselines allowed intra-lap speed variation | 0 | 9 | 62 | 69 | 78 | 79 | 80 | 80 |
| **By mean:** slowed common speed | 0.89 | 0.81 | 0.69 | 0.65 | 0.62 | 0.58 | 0.57 | 0.54 |
| Recommended plan | 0.82 | 0.72 | 0.46 | 0.37 | 0.31 | 0.24 | 0.20 | 0.10 |
| **Teams (of 80) where waves save ≥ 1%** | **56** | **70** | **78** | **80** | **80** | **80** | **80** | **80** |
| …vs. common speed with *no* margins | 53 | 70 | 78 | 80 | 80 | 80 | 80 | 80 |
| …vs. baselines allowed intra-lap speed variation | 54 | 68 | 78 | 80 | 80 | 80 | 80 | 80 |

- At 5% and 10% extra peak staleness, slowing everyone to a common speed is virtually tied with the best schedules found.
- Comparing against a zero-margin common speed handicaps waves (waves keep their margins while the baseline requires exact timing and full range).
- Across 1,280 cases, 1,274 wave plans were independently replayed from positions — both nominally and across six perturbed draws with simultaneous $\pm 1\%$ phase errors and 98% range — and all met their targets. In the remaining 6 cases the planner recommended a slowed common speed (counted as losses; a second run turned 3 of those into wins, though the table keeps the first run).
- Run-to-run variation: an extended search sharing plans across targets won 5, 24, 68, 77, 79, 80, 80, 80 by peak (and 51, 46, 76, 78, 80, 80, 80, 80 by mean); a straight repetition won 4, 11, 70, 75, 79, 80, 80, 80 by peak (0, 6, 64, 73, 78, 80, 80, 80 against intra-lap-varying baselines) and 62, 68, 79, 80, 80, 80, 80, 80 by mean. The paper conservatively reports the lowest ×1.25 count (75).
- Hold-out note: 39 of the 80 teams (up to ×1.3) were examined while refining the search; the 41 strictly held-out teams yield 36, 40, and 41 peak wins at ×1.2, ×1.25, and ×1.3.

### Patrol Grids

Printed from saved runs by `python checks/grids_planner.py --table`. Square $k \times k$ grids of unit circles with the same gap, radio range, speed distribution, and margins as above; 5 random teams per size, `effort="normal"`, judged by peak staleness. Both sides optimize travel directions freely. The common-speed baseline uses alternating directions (nominal full-range peak: 1.846, 3.346, 5.346, and 7.346 laps). Medians below express deviation as a fraction of ideal max-consensus:

| Robots / contacts | Metric | ×1.1 | ×1.2 | ×1.3 | ×1.4 | ×1.5 | ×1.75 | ×2.0 | ×2.5 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **16 / 24** | Slowed common speed | 0.84 | 0.70 | 0.59 | 0.52 | 0.48 | 0.45 | 0.45 | 0.45 |
| | Recommended plan | 0.82 | 0.69 | 0.59 | 0.52 | 0.48 | 0.45 | 0.38 | 0.33 |
| | Recommended / slowed, median (worst) | 0.98 (0.99) | 0.98 (0.99) | 0.99 (1.00) | 0.99 (1.00) | 0.99 (1.00) | 0.99 (1.00) | 0.83 (1.00) | 0.66 (0.74) |
| | Teams (of 5) where waves save ≥ 1% | 0 | 0 | 0 | 0 | 0 | 2 | 3 | **5** |
| **49 / 84** | Slowed common speed | 0.81 | 0.67 | 0.60 | 0.56 | 0.56 | 0.54 | 0.54 | 0.54 |
| | Recommended plan | 0.80 | 0.67 | 0.60 | 0.56 | 0.55 | 0.42 | 0.33 | 0.26 |
| | Recommended / slowed, median (worst) | 0.99 (1.00) | 0.99 (1.00) | 1.00 (1.00) | 1.00 (1.00) | 1.00 (1.00) | 0.78 (0.83) | 0.60 (0.64) | 0.47 (0.55) |
| | Teams (of 5) where waves save ≥ 1% | 0 | 0 | 0 | 0 | 0 | **5** | **5** | **5** |
| **121 / 220** | Slowed common speed | 0.80 | 0.65 | 0.56 | 0.52 | 0.50 | 0.50 | 0.50 | 0.50 |
| | Recommended plan | 0.78 | 0.64 | 0.55 | 0.50 | 0.43 | 0.32 | 0.20 | 0.16 |
| | Recommended / slowed, median (worst) | 0.98 (0.99) | 0.98 (0.99) | 1.00 (1.00) | 0.95 (1.00) | 0.84 (0.96) | 0.65 (0.69) | 0.42 (0.45) | 0.34 (0.35) |
| | Teams (of 5) where waves save ≥ 1% | **5** | 4 | 0 | 3 | **5** | **5** | **5** | **5** |
| **225 / 420** | Slowed common speed | 0.80 | 0.66 | 0.59 | 0.54 | 0.51 | 0.51 | 0.51 | 0.51 |
| | Recommended plan | 0.72 | 0.61 | 0.52 | 0.45 | 0.34 | 0.22 | 0.16 | 0.13 |
| | Recommended / slowed, median (worst) | 0.91 (0.93) | 0.92 (0.93) | 0.90 (0.93) | 0.83 (0.85) | 0.65 (0.69) | 0.43 (0.47) | 0.33 (0.34) | 0.26 (0.30) |
| | Teams (of 5) where waves save ≥ 1% | **5** | **5** | **5** | **5** | **5** | **5** | **5** | **5** |

- **Larger grids favour waves earlier:** At ×2 staleness, waves cut deviation by 40%, 58%, and 67% (median) on 49, 121, and 225 robots. At 225 robots, waves win at every target; at 121, in 17 of 25 cases up to ×1.5; at 49 and 16, in none up to ×1.5.
- A straight repetition agreed closely (median ratios moved by $\le 0.05$; one 121-robot team at ×1.3 and one 49-robot team at ×1.5 flipped to wins).
- Comparing against a zero-margin common speed leaves all counts unchanged except at 121 robots (×1.1 and ×1.2 drop from 5 and 4 to 3 and 3).
- **Small sample caveat:** Five teams is a small sample, and failing to find a wave win does not prove none exists. Testing 10 additional teams at ×1.5 (not saved; regenerate via `python checks/grids_planner.py --sides 4 7 --factors 1.5 --teams 15 --file more.csv`) gave 3/10 wins at 49 robots (saving 1%, 13%, and 15%) and 0/10 at 16 robots.
- Slowing a common speed floors out near 0.5× deviation once everyone drops to the median preferred speed; relaxing staleness further yields no extra saving.
- If travel directions cannot be changed, optimized same-direction phases improve by 12%, 20%, 26%, and 25% over naive half-lap spacing, yet remain 42–54% staler than alternating turns.
- All 160 plans and baselines passed independent position-only replay both nominally and under simultaneous 1% phase errors and 98% range.
- Large grids rely exclusively on Step 6 (`clockwork.py`). Because each target is solved independently, heuristic variation can occasionally produce a slightly higher deviation at a looser target between ×1.5 and ×2.

### Late Robots

Express-wave plans naturally push contact timings right up against the edges of their allowed margins, so robustness holds cleanly *inside* the margin and drops off sharply *outside* it:

- **No timing margin** (12 wave plans for 11 robots, 98% range, fixed per-robot phase offsets): errors up to 1% of a lap missed meetings in nearly every draw (median staleness $1.8\times$ target), and even 0.2% of a lap broke over half of the draws (`checks/late_robots.py`). A common-speed plan centered inside contact regions stayed unaffected.
- **With `late=0.01`:** Every plan in both studies above satisfied its staleness target across all test draws with simultaneous $\pm 1\%$ lap errors and 98% radio range.
- **Just beyond the margin:** Degradation is abrupt rather than gradual. With errors up to 1% of a lap, pushing just one pair 2% past the margin (0.0002 extra laps) at a single meeting raised peak staleness by 23% median (45% worst case). Allowing all errors to exceed the margin by 2% inflated the worst-case guarantee by 60–130% or broke it completely — though uniform 2× errors across the whole team raised the median by only 0.5–0.8% unless they struck a critical meeting. A common speed loses almost nothing in these scenarios. *(Measured on an earlier planner build; script omitted.)*

When timing disturbances cannot be strictly bounded, either leave generous margins or switch to the closed-loop decentralized protocol, which corrects phase errors at every rendezvous ([`PROTOCOL.md`](../online/docs/PROTOCOL.md)). On an 11-robot chain, the staleness overhead of both margins combined for a common speed is just 0.02 laps (0.4%).

### Point Contacts

Chains with half-lap point contacts, preferred speeds uniform in $[0.35, 1.5]$ normalized by the fastest, all robots turning the same way. Here $K - 1$ is the permitted peak staleness above the $n/2$-lap floor (one team per size, deviation in laps per fastest lap time). "Fast" uses only closed-form waves + the one-wave DP (no local search). *(Originally measured on an earlier build; the current version reproduces the first four rows within 3%.)*

| Robots | $K$ | Slowed common speed | Fast | Wall time | After 30 s (wall) search |
|---:|---:|---:|---:|---:|---:|
| 30 | 3 | 7.88 | 7.75 | 0.1 s | 7.75 |
| 30 | 11 | 6.01 | 1.78 | 0.2 s | 1.74 |
| 60 | 3 | 19.2 | 15.7 | 0.2 s | 15.7 |
| 60 | 11 | 12.8 | 4.21 | 0.4 s | 4.18 |
| 1,000 | 11 | 351 | 77.2 | 1.6 s (with checker) | — |
| 100,000 | 1,001 | 36,456 | 88.4 | 29 s (not replayed) | — |

Run `python examples/chain1000.py` to reproduce the last two rows. For point contacts with $\ge 30$ robots, the fast analytical/DP plan already captures nearly all available gain; with finite contact regions, local search remains worthwhile.

### Rendezvous-Region Extraction

Tested across 231 random pairs of circles, Lissajous curves, figure-eights, and polygons (including very thin and very wide contacts) against dense ground-truth sampling: zero false positives inside inner patches, zero false negatives outside outer hulls, and 97% median area coverage. Three pairs fell below 80% coverage (worst: 43%); resulting plans remain strictly valid, though better schedules may exist (flagged in `plan.notes`).

## Limits of This Code

- **Open-loop timetables.** Execution assumes robots track the timetable; for closed-loop online execution, see [`PROTOCOL.md`](../online/docs/PROTOCOL.md).
- **Scoped margins.** Margins guard only against bounded range shrinkage and bounded phase offsets — not dropped packets or halted robots. Because plans exploit the full available margin, dropping below `range_needed` typically misses the staleness target sharply.
- **Heuristic optimization.** Results are "best found," never "globally optimal" except where S4 certifies optimality. Time-bounded search outcomes vary slightly across runs and hardware speeds.
- **Approximate common-speed baselines on cyclic graphs.** On square grids with free directions, search starts from alternating turns (the best known). With fixed same-direction turns, default search comes within 0.5% of the best known phases up to 121 circles and within 5% at 225. Across seven other maps (9–40 loops), 2.5 s on two threads averaged within 1% of best known except on 40 randomly placed circles (2.5% peak, 9% mean, 10% worst run). On equal-circle chains, it comes within 0.1% of the S5a bound.
- **Direction search at scale.** Express waves initialize from the best common-speed directions; local search may flip additional robots up to 80 robots, while larger teams keep those directions fixed.
- **Scale limits.** Local search caps at 80 robots; above 3,000 robots, only chains with point contacts and a shared sprint speed (closed form) are supported.
- **Idealized communication.** Following Cha and Shell's staleness model, meetings are instantaneous, lossless, and unlimited in bandwidth (there is no centralized planning mode for lossy radios).
- **Variable periods under `exact_rates=True`.** Integer lap counts vary from period to period; call `timetable.unroll(...)` for arbitrary horizons (saved files store the first 50 periods).

## Credits

The planner combines established ideas with new analysis: $n/2$ latency and $K = 1$ schedules (Kingston, Beard, and Holt; Pasqualetti, Franchi, and Bullo); fastest-relay lower bounds and inward tree waves (Scherer and Rinner); paired counter-propagating waves and additive $\text{path} + c\cdot\text{period}$ delay bounds for duty-cycled sensors (Lu, Sadagopan, Krishnamachari, and Goel; Keshavarzian, Lee, and Venkatraman), matching lower bounds (Guha, Chau, and Basu), and energy-vs.-delay minimization (Cohen and Kapchits); unequal integer lap ratios between neighbours (Yu, Hsieh, Wei, and Tanner); and the cyclic rendezvous problem, staleness/deviation metrics, and phase–phase regions (Cha and Shell).

To our knowledge, the quantified staleness-vs.-deviation law for continuously circulating robots is new (though $1/\text{slack}$ scaling was known for sleeping sensors). See [`PRIOR_ART.md`](PRIOR_ART.md) for detailed citations; corrections are welcome.

## Tests

Run `python -m pytest` from the repository root (7–13 minutes; requires `pytest`). The suite covers every statement in `STATEMENTS.md`, phase/direction optimization, margins, Steps 6–7, region extraction, heterogeneous random teams, every previously encountered bug (`tests/test_regressions.py`), and adversarial error injection to verify `checker.py`. Note that `test_frontier_in_any_unit` and `test_large_graph_in_reasonable_time` depend on wall-clock search budgets and may occasionally fail on heavily loaded machines.
