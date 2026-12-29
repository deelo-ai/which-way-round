# The event-driven simulator and the family calibrated to the IROS paper

What this is for: to run the consensus rules and role-based accommodation of J. Cha and D. A. Shell (*Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets*, IROS 2026), or your own rule or timetable, on any closed curves with a real radio range, and to see how close our model comes to the IROS paper's figures. How to call it is in [section 8](#8-using-it). The leaderless protocol runs in a second simulator and has its own document, [PROTOCOL.md](PROTOCOL.md).

We had the IROS paper, not its code or data. Everything called max-consensus, average-consensus or role-based here is **our re-implementation**.

*Staleness* = age of the oldest news any robot has of any other. *Deviation* = sum over the robots of |speed - preferred speed|. Units: minutes and laps/min; frequencies and deviations are printed in mHz (1 mHz = .06 laps/min). **[measured]** = counted in runs, **[proved]** = argued in the text, **[inferred]** = our reading of the IROS paper. Most tables are excerpts; all rows are in [ALL_TABLES.md](ALL_TABLES.md).

## 1. What is simulated

Each robot drives on its own closed loop (circle, ellipse, figure eight, any Lissajous curve). It exchanges news with another robot exactly while their distance is at most the radio range. Contacts and news come from the positions, never from what a planner intended.

* **Contacts.** Phases are piecewise linear in time. With D the difference of two positions, g = |D| and |D''| <= a, g + g'h - a h^2/2 <= |D(t+h)| <= g + g'h + (a + |D'|^2/g) h^2/2 **[proved]**. Stepping to the root of these bounds cannot jump over a contact or a separation, whatever the shape of the contact region (tolerance 1e-9 of the range).
* **Staleness** is an exact sawtooth of slope 1. Pairs that have never communicated count from t = 0. Robots linked by live contacts share at once.
* **Deviation.** The IROS paper measures from the speed at t = 0, which for its robots is the preferred one.

Checks in `tests/test_simulator.py`: more than 500 contact instants against root finding; grazing contacts down to 1e-7; 21 runs on 7 kinds of graph against `measure_positions`, separate code that sees sampled positions only; the staleness and deviation of wave timetables against their formulas; agreement with the protocol simulator, which shares no code.

## 2. What can be read off the published figures

| fact | evidence |
|---|---|
| the time axis of Fig. 8 labelled "(s)" is in minutes | the staleness curves rise with slope 1 against an axis in minutes; the lap times of Fig. 7 fit only this [measured] |
| preferred frequencies lie on a 0.0001 Hz grid | ten times the max-consensus deviation curve is always a whole number of 0.0001 Hz [measured from the vector art] |
| role-based plans repeat every 10,000 s or a divisor of it | staleness, deviation and fairness repeat every 500 min to the last printed digit [measured] |
| **pairs that have never communicated are left out of the plotted staleness** | the 10-run mean is 2.2 to 2.7 min at t = 5 min; counting such pairs from t = 0 would give exactly 5 [measured; the cause is inferred] |
| the loops of Fig. 7 are equal circles that touch; initial phases to about .005 | the raster image; the direction of travel is not visible |

**Fitted, i.e. chosen because they match:** frequencies uniform on {.0004, ..., .0015} Hz, range .25 loop radii, for role-based the weight of squared advances (.3), the neighbour penalty (.3), no sub-sampling, and the speed of the virtual nominal robot. **Assumed:** independent frequencies and phases, all robots turning the same way, limits [.0004, .0015] Hz for everybody. A range between .15 and .4 fits about equally well. This is a statistical match, not their data. `../expresswaves_online/data/fig8_*.csv` holds the published curves as read from the vector art.

## 3. How well the family matches Fig. 8

Staleness, deviation and Jain's index were targets of the fit; the time to the effective state was not. Batches of ten runs, with the IROS paper's rule of leaving out runs whose plotted staleness diverges.

<!-- table fig8
rows: (runs of 10|staleness as plotted|deviation|Jain|effective)
-->

| rule | quantity | IROS paper | ours: mean of the 10-run batches [5%, 95%] |
|---|---|---|---|
| max-consensus | runs of 10 in which every pair keeps communicating | not stated | 6.8 [4, 9] |
| max-consensus | staleness as plotted (min) | 57.7 | 55.77 [50.77, 61.52] |
| max-consensus | deviation (mHz) | 5.3 | 5.34 [4.741, 5.863] |
| max-consensus | Jain's fairness | 0.7281 | 0.6826 [0.6368, 0.7276] |
| max-consensus | effective state reached (min) | 475 | 367.2 [219.5, 505.5] |
| average-consensus | runs of 10 in which every pair keeps communicating | not stated | 8.033 [5.95, 10] |
| average-consensus | staleness as plotted (min) | 96.27 | 93.44 [87.23, 100.4] |
| average-consensus | deviation (mHz) | 2.78 | 3.072 [2.657, 3.358] |
| average-consensus | Jain's fairness | 0.744 | 0.7411 [0.7022, 0.7921] |
| average-consensus | effective state reached (min) | 5095 | 5085 [3005, 6410] |
| role-based | runs of 10 in which every pair keeps communicating | not stated | 4.267 [2, 6.05] |
| role-based | staleness as plotted (min) | 130 | 130.4 [106.5, 156.9] |
| role-based | deviation (mHz) | 2.015 | 2.301 [1.961, 2.588] |
| role-based | Jain's fairness | 0.3946 | 0.3912 [0.3562, 0.4212] |
| role-based | effective state reached (min) | 180 | 161.1 [135, 195] |

15 of 24 rows; [all of `fig8`](ALL_TABLES.md#fig8)

<!-- end -->

All published values lie inside the band of our 10-run batches except the fairness of max-consensus, just above it. The runs we keep of ten are somewhat few for the two consensus rules, and our deviations for average and role-based are on the high side. `ew-online figure fig8.png` draws whole curves:

![Fig. 8 of the IROS paper, read from its vector art, and our re-implementation: staleness, deviation and fairness over time](fig8.png)

**Known mismatch.** The IROS paper says that its reported role-based runs used an edge-length limit and per-neighbour sub-sampling. Our match uses neither. An edge-length limit of 40 minutes changes little. With half of the possible meetings left out our staleness as plotted rises from 127 to 174 minutes, against 130 published ([table](ALL_TABLES.md#role-settings)). So either the authors' reduction discards very little, or something else in our courier differs from theirs. In place of the graph of convex sets we use a dynamic programme over the possible meetings with convex refinement. On 20 instances (2 to 170 possible meetings) its cost was at most .06% above a certified lower bound; that solver is not included.

## 4. Teams that never connect, and why

**With the published rules many teams of our model never connect everybody**, and the plotted metric does not show it: such runs even look fresher. We cannot know what the authors' ten runs did.

<!-- table ties -->

| max-consensus, chain of 11 | teams | connected |
|---|---|---|
| frequencies on the 1e-4 Hz grid | 400 | 0.66 |
| ... no tie for the fastest | 238 | 0.92 |
| ... two or more equally fast | 162 | 0.27 |
| continuous frequencies, never equal | 400 | 0.990 |

Not connected, yet the plotted staleness looks normal: 0.28 of all runs (plotted staleness 41.5 min, connected runs 61.3).
Ten connected runs out of ten have probability 0.015 in this model; ten normal-looking ones 0.50.

<!-- end -->

Two robots that tie for the fastest speed end up equally fast and out of phase for ever. Small-integer ratios of frequencies on the grid can also miss the contact region for ever. Taking the frequencies off the grid removes this, also on long chains, at the price of a long wait. The few teams with continuous frequencies that the table counts as not connected after 6000 minutes are late, not separated: without errors and without such ties and ratios the published rule connects every team in the end ([PROTOCOL.md](PROTOCOL.md#when-the-published-rule-is-safe), section 5).

<!-- table long-chains -->

| n | frequencies | max-consensus connected | mean staleness | everybody informed after (min) |
|---|---|---|---|---|
| 30 | grid | 0 of 10 | - | - |
| 30 | continuous | 10 of 10 | 166 (n/2 laps: 167) | 899 |
| 100 | grid | 0 of 10 | - | - |
| 100 | continuous | 10 of 10 | 567 (n/2 laps: 556) | 3587 |
| 300 | grid | 0 of 10 | - | - |
| 300 | continuous | 10 of 10 | 1677 (n/2 laps: 1667) | 7311 |

<!-- end -->

**Our repair** needs four local additions (`../expresswaves_online/cpp/rules.hpp`, standalone in [`../examples/repaired_consensus.py`](../examples/repaired_consensus.py)): a random lowering of the entry speed by 0 to 6%, a phase trim (whoever was ahead at the last meeting drives slower by half its lead per lap), a common cap, and a phase schedule held modulo whole laps. It is the strongest simple rule we could build, and the one the waves are compared with.

## 5. Steady state on the calibrated family, 200 teams

Waves and common speeds are timed centrally here: perfect phases at t = 0, shared clock, known team. The other rows are decentralised rules started from random phases. For a fair online comparison see [PROTOCOL.md](PROTOCOL.md).

<!-- table steady
rows: ^\s*\| .*(consensus|role-based|repaired|K=[2-6]|(1\.50|1\.20|0\.90) mHz).* \| [01]\.\d\d \| 
columns: 1 2 3 4 5 6
-->

| method | teams connected | mean staleness | peak | staleness as plotted | deviation (mHz) |
|---|---|---|---|---|---|
| max-consensus | 0.65 | 61.0 | 65.5 | 54.7 | 5.37 |
| average-consensus | 0.85 | 93.6 | 100.6 | 93.6 | 3.13 |
| role-based | 0.40 | 156.5 | 197.9 | 126.9 | 2.28 |
| max repaired | 0.99 | 61.8 | 64.7 | 61.6 | 5.16 |
| common speed 1.50 mHz, ideal phases | 1.00 | 57.9 | 60.7 | 57.9 | 6.04 |
| common speed 1.20 mHz, ideal phases | 1.00 | 72.4 | 75.8 | 72.4 | 3.86 |
| common speed 0.90 mHz, ideal phases | 1.00 | 96.5 | 101.1 | 96.5 | 3.36 |
| waves K=2 | 1.00 | 64.0 | 70.5 | 64.0 | 5.51 |
| waves K=3 | 1.00 | 73.0 | 82.8 | 73.0 | 3.57 |
| waves K=4 | 1.00 | 78.2 | 93.9 | 78.2 | 2.73 |
| waves K=5 | 1.00 | 86.7 | 105.0 | 86.7 | 2.32 |
| waves K=6 | 1.00 | 95.8 | 116.1 | 95.8 | 1.88 |

12 of 27 rows; [all of `steady`](ALL_TABLES.md#steady)

<!-- end -->

<!-- table steady
rows: ^Waves against one common speed
-->

Waves against one common speed that is exactly as stale (its staleness goes as 1 / speed): deviation of waves / deviation of the common speed

| K | same mean staleness: ratio; waves gentler in | same peak staleness: ratio; waves gentler in |
|---|---|---|
| 1 | 1.00; 0% | 1.00; 0% |
| 2 | 1.15; 1% | 1.27; 0% |
| 3 | 0.96; 59% | 1.06; 42% |
| 4 | 0.80; 86% | 0.88; 78% |
| 5 | 0.73; 95% | 0.77; 91% |
| 6 | 0.62; 98% | 0.64; 96% |
| 8 | 0.48; 100% | 0.48; 100% |

7 of 27 rows; [all of `steady`](ALL_TABLES.md#steady)

<!-- end -->

* **K = 1 is no wave gain.** It is one common speed for everybody, i.e. max-consensus with ideal phases, and max-consensus slowed down once a reserve is kept.
* **At 11 robots: for a little less deviation slow everybody down; K = 2 is worse than that, K = 3 about a tie, from K = 4 on waves are the better trade in most teams** (at the same mean staleness in 86%, at the same peak in 78%). They cost about 35% more mean and 55% more peak staleness at K = 4 than the freshest timetable.
* Waves with K >= 2 practically never beat max-consensus on both metrics: max-consensus is fresher. Role-based accommodation they beat on both in 36% of the teams with K = 4 and in 94% with K = 8, counting the teams in which it connects everybody ([table](ALL_TABLES.md#steady)).

## 6. Faults

Every robot of every method holds its own phase schedule modulo whole laps (correction at most 30% of the speed) and never exceeds its limit; couriers re-aim every minute and may drop a lap. Without this the frequency rules would lose for a reason that has nothing to do with the comparison: see the rows "no phase memory". 60 teams, only those connected before the fault are counted. Waves: K = 4, timed centrally, without a speed reserve and with 5%.

<!-- table faults
rows: (halt, radio on \| 20\.0|no phase memory \| 5\.0|speed noise \| 0\.(02|1)|lost meetings \| 0\.2) \| (max-consensus|max repaired|max repaired, slowed to 0\.7|waves, 5% reserve) \||speed noise \| 0\.02 \| waves, no reserve
columns: 1 2 3 4 5 6 7 8
-->

| fault | size (min or share) | method | connected before | still connected | mean staleness before | after, survivors | deviation (mHz) |
|---|---|---|---|---|---|---|---|
| halt, radio on | 20.0 | max-consensus | 41 of 60 | 1.00 | 61 | 61 | 5.70 |
| halt, radio on | 20.0 | max repaired | 58 of 60 | 0.98 | 62 | 62 | 5.30 |
| halt, radio on | 20.0 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| halt, radio on | 20.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| halt, radio on, no phase memory | 5.0 | max-consensus | 41 of 60 | 0.00 | 61 | - | 5.70 |
| halt, radio on, no phase memory | 5.0 | max repaired | 58 of 60 | 0.03 | 62 | 58 | 5.30 |
| halt, radio on, no phase memory | 5.0 | max repaired, slowed to 0.7 | 58 of 60 | 0.09 | 89 | 86 | 3.30 |
| halt, radio on, no phase memory | 5.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| speed noise | 0.02 | max-consensus | 41 of 60 | 0.93 | 61 | 68 | 5.71 |
| speed noise | 0.02 | max repaired | 58 of 60 | 1.00 | 62 | 62 | 5.27 |
| speed noise | 0.02 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| speed noise | 0.02 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 3.38 |
| speed noise | 0.02 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.55 |
| speed noise | 0.1 | max-consensus | 41 of 60 | 0.37 | 61 | 112 | 5.73 |
| speed noise | 0.1 | max repaired | 58 of 60 | 1.00 | 62 | 63 | 5.21 |
| speed noise | 0.1 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 90 | 3.34 |
| speed noise | 0.1 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 105 | 2.70 |
| lost meetings | 0.2 | max-consensus | 41 of 60 | 0.93 | 61 | 97 | 5.70 |
| lost meetings | 0.2 | max repaired | 58 of 60 | 1.00 | 62 | 100 | 5.30 |
| lost meetings | 0.2 | max repaired, slowed to 0.7 | 58 of 60 | 0.98 | 89 | 142 | 3.30 |
| lost meetings | 0.2 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 179 | 2.54 |

21 of 70 rows; [all of `faults`](ALL_TABLES.md#faults)

<!-- end -->

Halts of 5 minutes and halts with the radio off give the same picture as the halt of 20 minutes above.

* **With all repairs max-consensus is fresher than waves under every fault tested here.** What loses a team after a halt is the missing phase memory of the published rule, not synchronisation as such. Zero failures of 60 teams still allow a true rate of 5%, of 25 teams 11%.
* **Waves keep their lower deviation under speed noise only with a speed reserve.** Without one, 2% noise raises it from 2.80 to 3.38 mHz, as much as max-consensus slowed to 0.7 of its speed (3.30). A robot that is late cannot catch up, because its timetable already uses the top speed; it gives up a whole lap instead. With 5% reserve the deviation stays at 2.54 to 2.70 mHz up to 10% noise, for 82 instead of 78 minutes of staleness without noise. At 10% noise these waves are staler than the slowed rule (105 against 90 minutes).
* **Lost meetings hurt waves more**, with or without a reserve. With 5% lost, waves with 5% reserve become 33% staler, the repaired rule 14% and the slowed one 13%; with 20% lost, 118%, 61% and 60%. Here the couriers never drop a neighbour and never come by a second time; the protocol does both ([PROTOCOL.md](PROTOCOL.md), sections 3 and 7).
* The factor 0.7 is one setting for all teams, and those teams are a little staler than the waves (89 against 82 minutes without noise). Comparisons at equal staleness, team by team, are in [PROTOCOL.md](PROTOCOL.md), section 6.

## 7. Other graphs, own speed limits

<!-- table graphs
rows: \| (tree 11 |tree 11,|grid 3x4|random 30)
columns: 1 2 3 4 5 6 7
-->

| instance | rule | connected | mean staleness | peak | deviation per robot (mHz) | everybody informed after (min) |
|---|---|---|---|---|---|---|
| tree 11 (radii .5-1, mixed directions) | max-consensus | 0.45 | 47 | 52 | 0.473 | 250 |
| tree 11 (radii .5-1, mixed directions) | average-consensus | 0.72 | 71 | 79 | 0.279 | 861 |
| tree 11 (radii .5-1, mixed directions) | role-based | 0.25 | 140 | 187 | 0.185 | 238 |
| grid 3x4 circles | max-consensus | 0.68 | 37 | 42 | 0.517 | 104 |
| grid 3x4 circles | average-consensus | 0.88 | 58 | 66 | 0.287 | 289 |
| grid 3x4 circles | role-based | 0.97 | 88 | 120 | 0.230 | 141 |
| random 30 Lissajous | max-consensus | 0.85 | 41 | 46 | 0.546 | 61 |
| random 30 Lissajous | average-consensus | 0.97 | 60 | 68 | 0.286 | 131 |
| random 30 Lissajous | role-based | 0.97 | 84 | 115 | 0.283 | 111 |
| tree 11, own speed limits | max-consensus | 0.47 | 49 | 55 | 0.467 | 285 |
| tree 11, own speed limits | average-consensus | 0.68 | 72 | 81 | 0.279 | 711 |
| tree 11, own speed limits | role-based | 0.20 | 200 | 256 | 0.091 | 284 |

12 of 27 rows; [all of `graphs`](ALL_TABLES.md#graphs)

<!-- end -->

With own speed limits the consensus rules ask for speeds that some robot cannot drive, max-consensus in all runs, average-consensus in 97%. "Connected" also demands having settled by 6500 min, which average-consensus on 30 robots usually has not.

## 8. Using it

```python
from expresswaves_online import instances
from expresswaves_online.simulator import Team, Plan, Repaired, RoleBased, contact_region

I = instances.paper11(seed=0)     # or chain, tree, grid, random_graph
team = instances.team(I)          # Team(paths, radius, preferred, phase, lo, hi, pairs)
r = team.run(9000, "max", measure_from=6500)
# r.staleness, r.staleness_peak, r.deviation, r.informed, ...
r = team.run(9000, Repaired(slow=.9), measure_from=6500, phase_memory=True, noise_dt=1.)
r = team.run(9000, Plan(knots, period), measure_from=3000, sample_dt=5.)
# knots[i]: rows (time, unwrapped phase)
regions = contact_region(I["paths"][0], I["paths"][1], I["radius"])
# what a planner needs to know
```

* `r.informed` only says that every pair has communicated once. A later lock-out shows as a peak that grows with the horizon: test `r.staleness_peak` too.
* `r.heard`, `r.heard_peak`: staleness as the IROS paper seems to plot it.
* **Plans.** Robots aim at the next knot from where they really are. If a speed limit forbids it they drop or add a whole lap, else they drive at the limit. The first knots fix the phases at t = 0.
* **Own rules.** Any object with some of `start(team)`, `contact(team, i, j)`, `parting(team, i, j)`, `timer(team, i, tag)`; see `../examples/repaired_consensus_in_simulator.py`. Touch only the robots named in the call: nothing enforces it.
* **Faults.** `noise, noise_dt, noise_time, saturate, lost_meetings, switch_off, switch_on, slow`. A lost meeting stays lost until the two robots have parted; `r.n_failed` of `r.n_contacts` meetings were lost. Use `phase_memory=True, noise_dt=1., saturate=True` for all methods whenever you compare under faults.
* **Metres.** Any unit of length and time will do. `path_info(path)["max_speed_per_lap"]` turns a limit in metres per second into laps per second.
* **Positions only.** `positions` and `measure_positions` check any other planner or simulator.

## 9. Limits

Not the authors' code, seeds or parameters. No message size or delay, no collisions, no dynamics. The news alone takes about 8 n^2 bytes for n robots. The repair of max-consensus is ours and is meant for loops with one contact arc per pair; a better simple rule may exist. Deviation is measured in lap rate, as in the IROS paper, not in metres per second.
