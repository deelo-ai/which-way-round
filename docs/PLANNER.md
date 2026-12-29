# expresswaves: the planner

Robots circulate for ever on closed loops and exchange news only when two of them are in radio range. Give this planner the loops, the speeds each robot prefers and allows, and how old the news may be. It returns a timetable, *when each robot is where*, that keeps the news that fresh while the robots stay as close as it can find to their preferred speeds. If you allow it, it also chooses which way round each robot drives.

Two kinds of plan compete, and the planner tells you which is better for your team:

* **one common speed**, as with max-consensus, slowed until its news is as old as you allow;
* **express waves**: waves of news sweep through the team at chosen times. A robot hurries only while it carries the wave and otherwise runs near its own speed.

It is a companion to J. Cha and D. A. Shell, "Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets" (IROS 2026). The theory is in [STATEMENTS.md](STATEMENTS.md).

*Peak staleness* is the largest age of the news that any robot has about any other. *Team deviation* is the time mean of the sum over robots of |speed − preferred speed|, in laps per time unit. *Ideal max-consensus* is everybody at the fastest preferred speed with the best starting places found.

[Install](#install) · [Command line](#command-line) · [Python](#python) · [Margins](#margins-for-real-robots) · [How it works](#how-it-works) · [Guarantees](#what-is-guaranteed) · [Measurements](#measured) · [Limits](#limits-of-this-code)

## Install

From the top folder of the repository:

```
pip install .          # numpy, scipy; compiles cpp/core.cpp with your C++ compiler
```

It also runs from the source tree without installing, from the top folder or with `PYTHONPATH` set to it. The core is then compiled on first use with `g++` (or `$CXX`), or by `python -m expresswaves build`. Without a compiler everything works except the search and the one-wave program: you get closed-form waves improved by linear programming, and the summary says that the search was not run.

`EXPRESSWAVES_THREADS` sets the number of search threads (default: up to 4). Time budgets are wall time, so on a busy machine less search fits in and plans get worse; `EXPRESSWAVES_CLOCK=processor` counts processor time instead. The budget is for the search for waves alone. The search for the common speed and, above 20 robots, the improvement of that plan come on top: with `"normal"` (4 s) a plan for 121 or 225 robots took 12 to 43 processor seconds in all.

## Command line

```
expresswaves plan team.json --times-consensus 1.4 --out plan.json
expresswaves freshest team.json --directions free
expresswaves frontier team.json --points 10 --csv frontier.csv
expresswaves regions team.json --out regions.json
expresswaves check team.json plan.json
```

`plan` makes a timetable, here with news at most 1.4 times as old as with ideal max-consensus. `freshest` finds the best directions and starting places for one common speed. `frontier` prints the whole trade-off. `regions` lists where neighbours can meet. `check` replays a saved timetable from positions only.

### The team file

```json
{"time_unit": "s", "speed_unit": "distance", "radius": 14,
 "robots": [
  {"name": "market", "path": {"kind": "polyline", "points": [[80,45],[100,35],[150,45],[150,80],[80,80]]}, "preferred": 0.7, "minimum": 0.2, "maximum": 1.6},
  {"name": "east",   "path": {"kind": "circle", "x": 185, "y": 62, "radius": 25}, "preferred": 1.2, "minimum": 0.2, "maximum": 1.6}]}
```

`radius` is the radio range. There are three kinds of path; `direction`, `start`, `a`, `b` and `phase` may be left out:

```json
{"kind": "circle", "x": 185, "y": 62, "radius": 25, "direction": 1, "start": 0}
{"kind": "lissajous", "x": 0, "y": 0, "width": 28, "height": 20, "a": 1, "b": 2, "phase": 0.25, "start": 0}
{"kind": "polyline", "points": [[80,45], [100,35], [150,45], [150,80], [80,80]]}
```

* **Circle:** counter-clockwise with `direction` 1 (default), clockwise with -1; `start` is the angle at phase 0, in laps.
* **Lissajous curve:** at phase s the robot is at (`x` + `width` sin(2π(`a` u + `phase`)), `y` + `height` sin(2π `b` u)) with u = s + `start`. `width` and `height` are **half extents**: this curve is 56 wide and 40 high. `a` and `b` are whole numbers (default 1), `phase` is in laps (default .25; with `a` = `b` = 1 that is an ellipse). Give both `a` and `b` a minus sign to drive the curve the other way.
* **Polyline:** the last point is joined to the first; the robot drives in the order given.

**Speeds.** `"speed_unit"` is `"laps"` (default, laps per time unit) or `"distance"`, for the whole file or for one robot. With `"distance"`, `preferred` and `minimum` are means over a lap, and `maximum` holds at every point of the path. So on a path that is not driven evenly, such as a Lissajous curve, the highest lap rate is set by the fastest point. The summary prints the lap rates used. Omitted limits default to half the preferred speed and to the fastest preferred lap rate of the team. Lowest speeds must be positive, as in the IROS paper.

**Options in the file.** `"late": 0.01` and `"directions": "free"` anywhere on top, `"direction": "given"` or `"free"` for a single robot, `"range_margin": 0.02` next to the radius, `"patch_margin"` next to contacts. `--late` and `--directions` on the command line overrule the file. A saved timetable carries the list `"directions"`; `check` reads it, and refuses a timetable that turns a robot whose direction is not free. Unknown words in a team file are refused, so that a misspelled one does not pass unnoticed.

**Contacts instead of paths.** A file may list where neighbours meet, in phases, in place of paths and a radius: `"contacts": [{"robots": [0, 1], "at": [0.5, 0.0]}, {"robots": [1, 2], "patches": [[[0.4, 0.9], [0.6, 0.9], [0.5, 1.1]]]}]`. Robots are given by number or by name. Patches must be convex; others are refused. A contact may also carry `"outer"`, polygons that contain the whole region: `expresswaves regions --out` writes them, and the lower bounds need them. The patches in that file are those of the full range.

## Python

```python
from expresswaves import Robot, Team, circle, lissajous, polyline, plan

robots = [Robot(circle(2.02 * i, 0, 1), preferred=w, minimum=0.4, maximum=1.5)     # speeds in laps per time unit
          for i, w in enumerate([0.7, 1.3, 0.5, 0.9, 1.5, 0.6, 1.1])]
team = Team.from_robots(robots, radius=0.25, time_unit="ks",
                        directions="free",   # the planner may choose which way every robot drives its loop
                        late=0.01)           # every robot may be up to 1% of a lap ahead of or behind its timetable (default 0)

p = plan(team, times_consensus=1.5)          # at most 1.5 times the staleness of ideal max-consensus
print(p)                                     # numbers, bounds, recommendation and the reason for it
p.timetable.times[3], p.timetable.laps[3]    # breakpoints of robot 3: time and unwrapped phase, constant speed in between
p.timetable.unroll(0, 100)                   # the same over any stretch of time
p.timetable.save("plan.json")                # or .csv, with the rows robot,direction,time,laps
```

| ask for | call |
|---|---|
| largest staleness | `plan(team, staleness=8.0)`, `times_floor=1.3`, `times_consensus=1.4` |
| largest team deviation | `plan(team, deviation=1.2)` |
| staleness judged by its time mean | `judge="mean"` |
| exact preferred long-run lap rates | `plan(team, exact_rates=True)`, target optional |
| the whole trade-off | `frontier(team, points=10)` |
| the freshest timetable for one common speed | `freshest(team)`, see below |
| more or less search | `effort="fast"` (no search), `"normal"` (4 s), `"thorough"` (60 s) or seconds |

`times_consensus` refers to the best phases found for one common speed. On graphs with cycles more effort finds better ones, so the same factor then means a slightly tighter target; give `staleness` to compare efforts.

**Paths** are `circle`, `lissajous`, `polyline`, or `Path(f, max_speed=...)` for any function from phase in [0, 1) to a position. `Robot(..., unit="distance")` takes speeds in distance per time. **Contacts without paths:** `Team(preferred, [(i, j, phase_i, phase_j), ...], minimum, maximum)`, `Contact(i, j, [convex polygons in phase-phase space])`, or `Team.chain(preferred, ...)`.

**A plan carries** `timetable`, `recommendation` and `reason`; `peak` (guaranteed while the timetable is kept), `mean` (played) and `deviation`; `floor` (least staleness of any strategy); `lower_bound` (least deviation of any strategy, or `None` where nothing is proved); `slowed`, `waves` and `consensus` with the same numbers for each option; `report` from the checker; `range_needed`, the least share of the radio range with which a replay still keeps the target (also on `slowed` and `waves`, up to 80 robots); and `notes`: search not run, regions badly covered, or loops that overlap so much that no timetable is needed.

### Which way round

`directions="free"` lets the planner choose the way round for every robot, `"given"` keeps the paths as you wrote them, `"reversed"` turns them round. A list gives one word per robot, and `Robot(..., direction="given")` overrules the team's word for one robot. The default is `"given"` because many real loops are one-way. If yours are not, set it free: on square grids this is worth more than anything else here.

The directions found are in `p.team.turn` (1 as given, -1 the other way). **Phases in a timetable count along the drive:** a robot with turn -1 is at place -s of its path when the timetable says s. So in a saved `.csv` file the place on the path as given is `laps` where the direction is 1, and minus `laps` where it is -1. `p.team.robots[i].path` is the path already turned. The slowed common speed and the waves may choose different directions; those of each option are in `option.timetable.team.turn`.

When directions are free, the slowed common speed and ideal max-consensus use the best directions found too, and the lower bounds count the faster way round every loop. A robot keeps its direction for ever. The bounds hold for all such plans, not for robots that reverse on the way: a robot that shuttles between two close contacts can be fresher.

### One common speed, as fresh as possible

If all robots shall drive at one speed, only two things are left to choose: which way each robot turns and where it starts. They matter a lot, and no robot has to change its speed for them:

```python
from expresswaves import freshest

team = Team.from_robots(robots, radius=0.25, directions="free")
best = freshest(team)                        # judge="mean" for the time mean, speed=1.2 for a given lap rate
best.direction, best.start                   # per robot: 1 as given or -1, and the place on its path (as given) at time 0, in laps
best.peak_laps, best.as_given                # peak staleness in laps, and what it would be with all directions as given
```

Peak staleness of one common speed in laps, unit circles .02 apart, radio range .25, no margins:

| map | all turn the same way, best starts found | best directions and starts found | |
|---|---|---|---|
| square grid, 16 robots | 2.84 | 1.846 | neighbours turn opposite ways, like the colours of a chessboard |
| 49 | 4.96 | 3.346 | |
| 121 | 7.59 | 5.346 | |
| 225 | 10.59 | 7.346 | |
| row of 11 | 5.460 | 5.346 | only the two end robots turn round |

On a k × k grid the pattern gives k/2 laps less the .154 laps a contact lasts, and for point contacts nothing beats it (S12 and S13). **It is not a rule for every map.** On honeycombs opposite turns are 18 to 29% *staler* than everybody turning the same way, and on irregular maps neither rule is reliable (S15). So the planner searches: from the directions as given, from opposite turns wherever possible, and with moves that turn one robot or a group. In a row it only tries the end robots, because turning an inner one never helped there. The result is the best found, not proved best.

## Margins for real robots

**Time: set `late`.** With `late=0.01` every robot may be off its timetable by up to 1% of a lap, each by its own amount, ahead or behind. All planned meetings still take place, and the promised staleness holds. The default is 0, because only you know how well your robots keep a timetable. Without a margin a robot that is .2% of a lap late can already miss meetings. The largest possible value depends on how long neighbours stay in range; `team.largest_late()` returns it, and the error message names it if you ask for more. It is .0193 laps for unit circles .02 apart with a range of .25, .0197 without the margin in range. Point contacts allow none. The summary always names the margin a plan holds or, if it holds none, the largest one possible.

**The promise ends where the margin ends.** With errors only 2% larger than stated, .0102 instead of .01 laps, a meeting can be missed altogether, and the news gets much older at once ([Late robots](#late-robots)). Choose the margin for the worst error you expect, not for the typical one.

**Range.** Plans use 98% of the radio range, so they keep their target if the range is 2% shorter than you said, also together with `late`. By itself this margin does not cover late robots. `Team.from_robots(..., range_margin=0.05)` leaves more, `range_margin=0` nothing. For contacts given directly, `Team(..., patch_margin=0.02)` shrinks every patch towards its centre (default 0). Point contacts have no size and no margin.

**What is compared with what.** The slowed common speed is planned with the same margins as the waves; the summary also says how little it would deviate without any. The lower bounds, ideal max-consensus (and so `times_consensus`) and the checker's report always refer to the full range and to robots exactly on time, so results with different margins can be compared.

## How it works

1. **Rendezvous regions.** For each pair of paths the set of phase pairs within range is found on a grid, split into components and covered by convex patches (at most 16 per component). Every patch is *inside* the true region: the radius is first shrunk by a bound on the error of replacing the path by chords. That bound is zero for polylines, comes from the second derivative for circles and Lissajous curves, and from `max_speed` for your own function; without `max_speed` the error is only estimated and the region is marked `certified = False`. Outer hulls contain the whole region and serve the lower bounds. With `late=d` every edge of a patch moves inwards by d (|a| + |b|), (a, b) its unit normal: exactly the pairs remain that stay inside when both phases are off by up to d.
2. **One common speed.** Its staleness depends only on the phases, and on the directions if they are free. They are searched by annealing (`phases.py`, `directions.py`), for teams of up to 3000 robots, from several kinds of starts: contacts used near their centres, relay trees, random trees, and phases that repeat under the symmetries of the contact graph. The result is the alternative that every wave plan has to beat, the reference of `times_consensus` (searched again at the full range), and a start for the later steps.
3. **Closed-form waves** for every period and relay tree that can meet the target.
4. **One-wave program.** On a tree, a dynamic program over the time between the outward and the inward wave chooses how fast each robot sprints, which places of the regions are used and where waves meet, under each robot's own limits.
5. **Linear program.** Once the order of meetings, the whole laps between them and the patches are fixed, the best times, places and period are a linear program. In the words of the IROS paper: order and lap counts are the path through the graph, the rest is the convex set. It also repairs plans that miss the target or a speed limit by a few per cent.
6. **One clock, meetings left out** (`clockwork.py`; rows, square grids and other maps whose meetings at one common speed fall on the ticks of a clock, up to 1000 robots). The timetable of one common speed is repeated for K laps, and as many meetings are left out as the staleness allows. A robot that skips a meeting may skip a whole lap and so drive closer to its preferred speed. Which meetings stay is found by annealing; step 5 then moves them inside their contacts. On large grids this gives nearly all of the gain.
7. **Parts at different speeds** (`gears.py`; rows and trees up to 20 robots). Neighbouring robots that like it slow make K − 1 laps while the others make K. The search is over the borders between the parts; step 5 does the rest.
8. **Local search** over arbitrary meeting lists (uneven waves, held messages, extra meetings), up to 80 robots, started from all steps above and from its own best plans. Robots with free directions may turn round on the way. Step 5 repairs and improves each result.
9. **The checker** (`checker.py`) replays the winner. It imports nothing from the planner and is given only the motions and the paths: at a dense set of instants all pairs in range exchange everything they know. All examples and tests use it.

On a general contact graph steps 3 and 4 run on good relay trees, including separate trees for gathering and for spreading news; steps 6 and 8 may use every contact. A period of one lap *is* slowed max-consensus and is never counted as a gain of the waves.

## What is guaranteed

A short list of what the code uses. [STATEMENTS.md](STATEMENTS.md) has the full statements with their arguments, and it is the file that counts. All of this is about the steady state of a centrally planned timetable.

P is the shortest lap time, S* the floor of S1, K the wave period in laps at top speed W, n the number of robots.

| | statement | used for | status |
|---|---|---|---|
| S1 | trees, one convex region per contact, separate arcs: no strategy is fresher than S* = max over pairs of (fastest relay + longest fastest lap on the way); n P / 2 on a chain with half-lap contacts | `floor` | proved |
| S2 | all robots with the same top speed W, waves of period K laps: peak at most S* + (K − 1)P on a chain, S* + K P on a tree from its best hub; a robot deviates by at most 3W/K (two contacts), 4W/K (more), 2W/K (one) | step 3 | proved |
| S3 | chain or one route in a tree, point contacts, **two contacts of every inner robot at different phases**: every strategy deviates by at least a sum of two closed forms, one per direction; about 1/K of what ideal max-consensus costs. With enough slack the bound is 0 and nothing is printed. STATEMENTS.md has the general form, also for a robot whose two contacts coincide | `lower_bound` | proved; no bound with contact regions |
| S4 | less than one lap above the minimum, one common speed is the best strategy of all | `recommendation` | proved for chains, and for one route in a tree, with point contacts, **the two contacts of every inner robot at different phases**, and peak staleness; did not hold in tests on large grids with a radio range |
| S5 | with regions that extend **less than one lap across the diagonal**, equal speeds on a chain cannot be fresher than (n − b_1 − b_{n−1}) / 2w, while waves through the region corners can (circle world, all robots turning the same way: from 56 robots; from 57 if the end robots of the equal-speed team may turn round). Needs lowest speeds of at most half the top speed | `waves.corner_wave` | proved; crossover measured |
| S7 | every robot can keep exactly its preferred long-run lap rate; enough: K ≥ 3/(r − q) on a chain, 4/(r − q) on a tree, r and q the preferred and lowest speed over W | `exact_rates=True` | proved |
| S8 | waves with every robot at its own limits, any tree, convex regions: peak at most S* + G + O(M) laps for any period G > 8M, M the slowest fastest lap. Needs lowest speeds of at most half the top speed | `waves.landing_wave` | proved |
| S10 | floor for general graphs with point contacts; waves on one relay tree | `floor`, step 3 | proved |

S6 (few robots carry a wave at once), S9 (computed limits) and S11 (meeting only once per period is slow) are tested in `tests/test_statements.py` too, but the planner does not use them.

For general graphs with regions the package prints "fastest relay plus the longest stretch out of range". This is the end-robot argument of S1 applied to any graph; it is not one of the statements in STATEMENTS.md. With contact regions only a very weak lower bound on deviation is known (end of S9), and none is printed.

## Measured

Measured on four shared cores; one search thread in the first two studies, two in the others. Times are processor seconds unless they are called wall time. Every plan in the tables was replayed by the checker, except the one for 100,000 robots; 33 plans were also replayed by a simulator written separately, without a disagreement. A search with a time limit gives slightly different results from run to run: single cases move by up to about 10%, on graphs more.

### Eleven circles in a row

The team size of the IROS paper; `python checks/paper_setting_planner.py table` prints it from the saved runs. Gap .02, radio range .25 loop radii, preferred speeds uniform in [.35, 1.5], lowest speed .4 (or the preferred speed, if that is lower), top speed 1.5. This is our calibration, not the authors' data. 80 random teams. Both sides choose the directions freely; for one common speed the two end robots turn round. Both sides keep 1% of a lap and 2% of the range as margins. The limit is a multiple of what one common speed at the fastest preferred speed guarantees with these margins and directions: 5.368 laps by peak and 5.118 by mean. 8 processor seconds per case by peak and 4 by mean, every case planned alone. Medians of the team deviation as a share of ideal max-consensus:

| allowed staleness | x1.05 | x1.1 | x1.2 | x1.25 | x1.3 | x1.4 | x1.5 | x2 |
|---|---|---|---|---|---|---|---|---|
| by peak: slowed common speed | .89 | .81 | .69 | .65 | .62 | .58 | .57 | .54 |
| recommended plan | .87 | .79 | .64 | .58 | .52 | .41 | .33 | .15 |
| **teams (of 80) in which waves deviate at least 1% less** | **4** | **15** | **68** | **78** | **79** | **79** | **80** | **80** |
| the same against a common speed without any margin | 3 | 11 | 66 | 73 | 79 | 79 | 80 | 80 |
| the same against rivals that may also vary their speed inside the lap | 0 | 9 | 62 | 69 | 78 | 79 | 80 | 80 |
| by mean: slowed common speed | .89 | .81 | .69 | .65 | .62 | .58 | .57 | .54 |
| recommended plan | .82 | .72 | .46 | .37 | .31 | .24 | .20 | .10 |
| **teams (of 80) in which waves deviate at least 1% less** | **56** | **70** | **78** | **80** | **80** | **80** | **80** | **80** |
| the same against a common speed without any margin | 53 | 70 | 78 | 80 | 80 | 80 | 80 | 80 |
| the same against rivals that may also vary their speed inside the lap | 54 | 68 | 78 | 80 | 80 | 80 | 80 | 80 |

* At 5 and 10% more peak staleness slowing everybody down is nearly as good as anything we found.
* "Without any margin" compares unequal promises: the waves keep their margins, the common speed must be exactly on time with the full range.
* 1274 plans, one for each of the 1280 cases but 6, were played from positions by a program that shares no code with the package: on time with the full range, and six times with every robot off by its own error of up to 1% of a lap and 98% of the range. All kept their limit. In the other 6 cases the planner recommends the slowed common speed, and they count as no win. (On a second try three of them became wins; the table keeps the first.)
* The counts change from run to run. A second study with longer searches, which also took over plans from other teams and limits, won 5, 24, 68, 77, 79, 80, 80 and 80 of the same teams by peak, and 51, 46, 76, 78, 80, 80, 80 and 80 by mean. A plain repetition of the study won 4, 11, 70, 75, 79, 80, 80 and 80 by peak (0, 6, 64, 73, 78, 80, 80 and 80 against rivals that may also vary their speed), and 62, 68, 79 and then always 80 by mean. Our paper quotes the lowest of the three counts, 75, at x1.25.
* The teams are not all new to the search: results of 39 of them, at limits up to x1.3, were looked at while it was still being changed. The other 41 alone give 36, 40 and 41 at x1.2, x1.25 and x1.3 by peak.

### Patrol grids

`python checks/grids_planner.py --table` prints it from the saved runs. k × k circles in a square lattice, gap, radio range and speeds as above, 5 random teams per size, `effort="normal"`, judged by peak staleness. **Both sides choose the directions**, and both keep 1% of a lap and 2% of the range as margins. The common speed uses the freshest pattern known, neighbours turning opposite ways; "allowed" is a multiple of its staleness with the full range and robots on time, 1.846, 3.346, 5.346 and 7.346 laps. Medians; deviations are shares of that of ideal max-consensus:

| robots / contacts | allowed peak staleness | x1.1 | x1.2 | x1.3 | x1.4 | x1.5 | x1.75 | x2 | x2.5 |
|---|---|---|---|---|---|---|---|---|---|
| 16 / 24 | slowed common speed | .84 | .70 | .59 | .52 | .48 | .45 | .45 | .45 |
| | recommended plan | .82 | .69 | .59 | .52 | .48 | .45 | .38 | .33 |
| | recommended / slowed, median (worst team) | .98 (.99) | .98 (.99) | .99 (1.00) | .99 (1.00) | .99 (1.00) | .99 (1.00) | .83 (1.00) | .66 (.74) |
| | teams (of 5) in which waves deviate at least 1% less | 0 | 0 | 0 | 0 | 0 | 2 | 3 | **5** |
| 49 / 84 | slowed common speed | .81 | .67 | .60 | .56 | .56 | .54 | .54 | .54 |
| | recommended plan | .80 | .67 | .60 | .56 | .55 | .42 | .33 | .26 |
| | recommended / slowed, median (worst team) | .99 (1.00) | .99 (1.00) | 1.00 (1.00) | 1.00 (1.00) | 1.00 (1.00) | .78 (.83) | .60 (.64) | .47 (.55) |
| | teams (of 5) in which waves deviate at least 1% less | 0 | 0 | 0 | 0 | 0 | **5** | **5** | **5** |
| 121 / 220 | slowed common speed | .80 | .65 | .56 | .52 | .50 | .50 | .50 | .50 |
| | recommended plan | .78 | .64 | .55 | .50 | .43 | .32 | .20 | .16 |
| | recommended / slowed, median (worst team) | .98 (.99) | .98 (.99) | 1.00 (1.00) | .95 (1.00) | .84 (.96) | .65 (.69) | .42 (.45) | .34 (.35) |
| | teams (of 5) in which waves deviate at least 1% less | **5** | 4 | 0 | 3 | **5** | **5** | **5** | **5** |
| 225 / 420 | slowed common speed | .80 | .66 | .59 | .54 | .51 | .51 | .51 | .51 |
| | recommended plan | .72 | .61 | .52 | .45 | .34 | .22 | .16 | .13 |
| | recommended / slowed, median (worst team) | .91 (.93) | .92 (.93) | .90 (.93) | .83 (.85) | .65 (.69) | .43 (.47) | .33 (.34) | .26 (.30) |
| | teams (of 5) in which waves deviate at least 1% less | **5** | **5** | **5** | **5** | **5** | **5** | **5** | **5** |

* **The larger the grid, the earlier waves pay.** At x2 they save 40, 58 and 67% in the median with 49, 121 and 225 robots. At 225 robots they win at every target; at 121 in 17 of the 25 cases up to x1.5; at 49 and 16 in none up to there.
* A plain repetition of the study gave the same picture. The medians of recommended / slowed changed by at most .05, those of single teams a little more; at x1.3 one team of 121 and at x1.5 one of 49 became a win.
* Against a common speed without any margin all counts are the same, except 3 and 3 instead of 5 and 4 at 121 robots, x1.1 and x1.2.
* **Five teams are few, and no win found is not a proof that there is none.** Ten more teams of 49 and of 16 were planned at x1.5 (not in the table, not saved): at 49 waves won 3 of 10, with 1, 13 and 15% less deviation, at 16 none. `python checks/grids_planner.py --sides 4 7 --factors 1.5 --teams 15 --file more.csv` plans them again.
* A slowed common speed gets stuck at about half: everybody then drives at the median preferred speed, and more staleness does not help.
* If robots cannot be turned round, the best phases found for one common speed (first column of the table under "One common speed") are 12, 20, 26 and 25% below the obvious arrangement with neighbours half a lap apart, and still 42 to 54% staler than opposite turns.
* All 160 plans and their slowed common speeds were played from positions by a second player that shares no code with the package, on time and with errors of up to 1% of a lap at 98% of the range, and kept their targets.
* The large grids get their plans from step 6 alone. Between x1.5 and x2 results depend on the team; the planner tries each target alone and can do worse at a larger one.

### Late robots

Waves use whatever the margins leave them, often for an instant at the very edge of the range. So a plan holds against the errors it was made for, and against hardly any more.

* *Without a timing margin* (twelve wave plans for 11 robots, 98% of the range, each robot off by its own fixed amount): with up to 1% of a lap, meetings were lost in nearly every draw, and news was 1.8 times as old as the target allows in the median. Up to .2% of a lap was already too much in more than half of the draws (`checks/late_robots.py`). One common speed with its meetings in the middle of the regions kept its staleness.
* *With `late=0.01`* every plan of the two studies above kept its target in every draw with errors of up to 1% of a lap and 98% of the range at the same time.
* *Beyond the margin* the promise breaks at once, not little by little. In runs with errors of up to 1% of a lap, one pair of robots that was 2% further off than stated (.0002 laps more) at a single planned meeting made the oldest news 23% older than allowed in the median and 45% at worst. If all errors may be 2% larger than stated, the peak that can still be guaranteed rises by about 60 to 130%, or no guarantee is left. Such errors have to hit the right meeting: with everybody off by twice the stated error at once the median rise was only .5 to .8%. One common speed loses next to nothing in all these cases. These figures were measured with an earlier version of the planner; their program is not included.

If errors have no firm limit, give more margin than you expect to need, or use the online protocol, in which robots correct their phase at every meeting ([PROTOCOL.md](../online/docs/PROTOCOL.md)). The price of both margins together, for one common speed in a row of 11, is .02 laps of staleness, .4%.

### Point contacts

Rows with half-lap contacts, preferred speeds uniform in [.35, 1.5] divided by the fastest, all robots turning the same way. K − 1 is the allowed peak staleness above the floor of n/2, in laps. One team per size, team deviation in laps per fastest lap time. "Fast" is the closed form and the one-wave program, without search. Measured with an earlier version of the planner; in a check of the first four rows the present one came within 3%:

| robots | K | slowed common speed | fast | wall time | after 30 s (wall) of search |
|---|---|---|---|---|---|
| 30 | 3 | 7.88 | 7.75 | .1 s | 7.75 |
| 30 | 11 | 6.01 | 1.78 | .2 s | 1.74 |
| 60 | 3 | 19.2 | 15.7 | .2 s | 15.7 |
| 60 | 11 | 12.8 | 4.21 | .4 s | 4.18 |
| 1000 | 11 | 351 | 77.2 | 1.6 s with checker | - |
| 100000 | 1001 | 36456 | 88.4 | 29 s, not replayed | - |

`python examples/chain1000.py` prints the last two rows. With point contacts and 30 robots or more the fast plan is nearly all there is to gain from this search. With contact regions the search still helps there.

### Regions

231 random pairs of circles, Lissajous curves, eights and polygons, some very thin or very wide, against dense sampling: no sampled phase pair wrongly inside a patch, none in range outside the outer hulls. Patches cover 97% of the region in the median. 3 pairs were below 80%, the worst at 43%; such plans are legal, better ones may exist, and the summary carries a note.

## Limits of this code

* **Everybody must keep to the timetable.** There is no reaction to delays here; for execution see [PROTOCOL.md](../online/docs/PROTOCOL.md).
* **The margins** cover a radio range that is a little too short and robots off schedule by a bounded amount, nothing else: no lost messages, no robot that stops. Plans often use all that the margin leaves them, so with less range than `range_needed` a plan misses its target, often by far.
* **The search is a heuristic:** "best found", never "optimal", except where the summary says "proved optimal" (S4). Results of a time-limited search vary from run to run and with the speed of the machine.
* **The slowed common speed is a found value too**, on graphs with cycles. On square grids with free directions the search starts from the pattern of opposite turns, and nothing fresher is known there. If all robots must turn the same way, it came in its normal time within .5% of the best phases known on grids of up to 121 circles and within 5% on 225. On seven other maps with 9 to 40 loops, 2.5 s of search on two threads ended within 1% of the best known on average, except on the largest, 40 circles at random places: 2.5% for the peak and 9% for the time mean, 10% in the worst run. On chains of equal circles it comes within .1% of the limit of S5a.
* **Free directions:** the waves start from those that are best for one common speed. Up to 80 robots their search may turn more robots round, larger teams keep them.
* **Size:** above 80 robots there is no local search, above 3000 only chains with point contacts and a common sprint speed (closed form).
* **Meetings** take no time, always succeed, and all news fits into them, as in the staleness model of the IROS paper. There is no planning mode for a radio that loses messages.
* The lap counts of `exact_rates=True` change from period to period: use `timetable.unroll`; a saved file holds the first 50 periods.

## Credits

The schedule combines known ingredients. The value n/2 and the schedule for K = 1: Kingston, Beard and Holt; Pasqualetti, Franchi and Bullo. Lower bounds by fastest relay paths and the inward wave on a tree of loops: Scherer and Rinner. Two opposite waves per period, for sleeping sensors: Lu, Sadagopan, Krishnamachari and Goel, and Keshavarzian, Lee and Venkatraman. Also for sleeping sensors, delay = path + constant × period (Lu et al.) and a lower bound of the same form (Guha, Chau and Basu) were known; least energy for a given delay: Cohen and Kapchits. Neighbours that make different whole numbers of laps between meetings: Yu, Hsieh, Wei and Tanner. The problem, the staleness and deviation measures and the phase-phase regions: Cha and Shell.

To our knowledge the quantified trade-off between staleness and deviation from preferred speed, for robots that never stop, is new; that cost falls as one over the slack was known for sleeping sensors. Details are in [PRIOR_ART.md](PRIOR_ART.md). Corrections are welcome.

## Tests

`python -m pytest` from the top folder (7 to 13 minutes; needs `pip install pytest`). There is one test per statement; tests for phases, directions, margins, steps 6 and 7 and region extraction; random teams under their own limits; every failure found so far (`tests/test_regressions.py`); and planted errors that the checker has to find. `test_frontier_in_any_unit` and `test_large_graph_in_reasonable_time` judge searches limited by wall time and can fail on a busy machine.
