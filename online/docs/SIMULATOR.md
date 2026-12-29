# Event-Driven Simulator and Calibration to IROS 2026

This simulator lets you evaluate Cha and Shell's consensus rules and role-based accommodation (*Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets*, IROS 2026) — or any custom rule or timetable — on arbitrary closed loops with a true geometric communication range, and inspect how closely our model reproduces the IROS paper's figures. See [Section 8](#8-using-the-simulator) for usage. The decentralized express-wave protocol runs in a separate fixed-step simulator documented in [`PROTOCOL.md`](PROTOCOL.md).

Because we worked solely from the published paper without access to the authors' code or data, every implementation of max-consensus, average-consensus, and role-based accommodation here is **our own re-implementation**.

**Conventions.** *Staleness* is the age of the oldest update any robot holds about any other; *deviation* is $\sum_i |\text{speed}_i - \text{preferred speed}_i|$. Simulations use minutes and laps/min, while frequencies and deviations are displayed in mHz ($1\text{ mHz} = 0.06\text{ laps/min}$). Tags: **[measured]** = observed in simulation, **[proved]** = established analytically, **[inferred]** = deduced from the published paper. Tables below are excerpts; full tables live in [`ALL_TABLES.md`](ALL_TABLES.md).

## 1. What Is Simulated

Each robot patrols a closed curve (circle, ellipse, figure-eight, or arbitrary Lissajous curve) and exchanges all known information instantaneously with another robot whenever their Euclidean distance is at most the radio range. Meetings and updates are computed purely from geometric positions, never assumed from a planner's intentions.

- **Exact contact detection.** Phases evolve piecewise linearly in time. Writing $D$ for the inter-robot displacement, $g = \|D\|$, and $\|D''\| \le a$, we have $g + g'h - \frac{1}{2}ah^2 \le \|D(t+h)\| \le g + g'h + \frac{1}{2}(a + \|D'\|^2/g)h^2$ **[proved]**. Stepping to the roots of these bounds guarantees no entry into or exit from radio range is ever skipped, regardless of contact-region geometry (tolerance $10^{-9}$ of the range).
- **Exact staleness.** Staleness follows an exact unit-slope sawtooth; pairs that have never communicated count from $t = 0$. Robots linked simultaneously via active contacts share updates transitively and instantaneously.
- **Deviation.** Following the IROS paper, deviation is measured from each robot's speed at $t = 0$ (which equals its preferred speed).

Verification in `tests/test_simulator.py`: over 500 contact instants checked against root-finding; grazing contacts resolved down to $10^{-7}$; 21 runs across 7 graph topologies cross-checked against `measure_positions` (independent sampled-position code); wave staleness and deviation verified against closed-form formulas; and cross-agreement confirmed against the separate protocol simulator (which shares no code).

## 2. Facts Inferred from the Published Figures

| Observation | Evidence |
|---|---|
| Fig. 8's horizontal axis (labelled "(s)") is actually in minutes | Staleness curves rise with unit slope against minutes, and Fig. 7's lap times match only minutes **[measured]** |
| Preferred frequencies lie on a 0.0001 Hz grid | Ten times the max-consensus deviation curve is always an integer multiple of 0.0001 Hz **[measured from vector art]** |
| Role-based schedules repeat every 10,000 s (or a divisor) | Staleness, deviation, and fairness repeat identically every 500 min to the last printed digit **[measured]** |
| **Pairs that have never communicated are excluded from plotted staleness** | The 10-run mean at $t = 5$ min is 2.2–2.7 min; counting uncommunicated pairs from $t = 0$ would force it to be exactly 5 **[measured; cause inferred]** |
| Fig. 7's loops are tangent unit circles (initial phases within ~0.005) | Measured from raster art (travel directions are not depicted) |

**Fitted parameters** (chosen to match Fig. 8): preferred frequencies uniform on $\{0.0004, \dots, 0.0015\}\text{ Hz}$, radio range $0.25$ loop radii, and for role-based couriers: squared-advance weight 0.3, neighbour penalty 0.3, no sub-sampling, and virtual nominal robot speed. **Assumed:** independent frequencies and initial phases, all robots travelling in the same direction, and uniform speed limits $[0.0004, 0.0015]\text{ Hz}$ (ranges from 0.15 to 0.40 fit comparably well). This is a statistical calibration rather than the authors' exact dataset. Digitized curves from Fig. 8's vector art are stored in `../expresswaves_online/data/fig8_*.csv`.

## 3. Calibration Fit to Figure 8

Staleness, deviation, and Jain's fairness index were calibration targets; time to reach the effective state was not. Results reflect 10-run batches applying the IROS paper's convention of excluding runs whose plotted staleness diverges.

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

All published metrics fall within our 10-run batch intervals except max-consensus fairness, which sits just above. Our batches keep slightly fewer runs out of 10 for the consensus rules, and our deviations for average-consensus and role-based accommodation run slightly higher. Run `ew-online figure fig8.png` to plot full trajectories:

![Fig. 8 of the IROS paper, read from its vector art, and our re-implementation: staleness, deviation and fairness over time](fig8.png)

**Known discrepancy.** The IROS paper notes that its role-based experiments used an edge-length limit and per-neighbour sub-sampling, whereas our calibrated match uses neither. Adding a 40-minute edge-length limit changes little, but sub-sampling away half of the candidate meetings raises plotted staleness from 127 to 174 min (vs. 130 published; [table](ALL_TABLES.md#role-settings)). Thus either the authors' sub-sampling prunes very few meetings, or another detail of our courier implementation differs. In place of GCS, our courier solver uses a dynamic program over candidate meetings with convex refinement; on 20 test instances (2–170 candidate meetings), its cost came within 0.06% of a certified lower bound (solver omitted).

## 4. Teams That Never Connect, and Why

**Under the published consensus rules, many teams in our model never fully connect** — and the plotted metric hides these splits, even making split teams look fresher. We cannot tell whether the authors' ten runs experienced this.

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

When two robots tie for the fastest preferred speed, they can stay permanently out of phase and never meet. Small-integer frequency ratios on the discrete grid can likewise miss the contact window forever. Drawing continuous frequencies removes both obstructions even on long chains, though convergence can take longer. The small fraction of continuous-frequency teams marked disconnected at 6,000 min are merely slow to converge rather than permanently split: without noise, ties, or excluded ratios, published max-consensus is guaranteed to connect every team eventually ([`PROTOCOL.md`](PROTOCOL.md#when-published-max-consensus-is-safe), §5).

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

**Our repair** adds four local mechanisms (`../expresswaves_online/cpp/rules.hpp`, standalone Python in [`../examples/repaired_consensus.py`](../examples/repaired_consensus.py)): (1) a random 0–6% initial lowering of entry speed, (2) a pairwise phase trim (the leading robot slows by half its lead per lap after a meeting), (3) a shared speed cap, and (4) phase-schedule memory modulo whole laps. It is the strongest simple baseline we built and serves as the primary benchmark against express waves.

## 5. Steady State on the Calibrated Family (200 Teams)

Express waves and common-speed rows below are centrally timed (ideal initial phases at $t = 0$, shared clock, full team knowledge). The remaining rows are decentralized rules initialized from random phases. For an apples-to-apples decentralized comparison, see [`PROTOCOL.md`](PROTOCOL.md).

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

- **$K = 1$ is not a wave gain.** It simply assigns every robot one common speed (ideal max-consensus, or slowed max-consensus once a speed reserve is added).
- **At 11 robots:** For small deviation reductions, slowing everyone down is best ($K = 2$ loses to slowing down, $K = 3$ roughly ties). From $K = 4$ onward, waves beat an equally stale common speed on most teams (86% by mean staleness, 78% by peak), trading ~35% higher mean and ~55% higher peak staleness at $K = 4$ relative to the freshest schedule.
- Waves with $K \ge 2$ almost never beat max-consensus on both metrics simultaneously (max-consensus stays fresher). Against role-based accommodation (among teams where it connects), waves dominate on *both* metrics in 36% of teams at $K = 4$ and 94% at $K = 8$ ([table](ALL_TABLES.md#steady)).

## 6. Faults and Disturbances

In every method below, each robot tracks its phase schedule modulo whole laps (up to 30% corrective speed adjustment) within its speed limits; couriers re-aim every minute and may drop a lap. Without phase memory, frequency-based consensus rules fail after any halt simply from losing phase alignment (see the `"no phase memory"` rows). Results cover 60 teams (counting only those connected prior to the fault), comparing centrally timed $K = 4$ waves (0% and 5% reserve) against consensus baselines.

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

Five-minute halts and halts with radio disabled behave identically to the 20-minute halt above.

- **With phase memory and our repairs, max-consensus stays fresher than waves across every fault tested here.** Post-halt failures of published max-consensus stem from missing phase memory rather than frequency synchronization itself. (Note: 0 failures out of 60 still permits a true failure rate up to ~5%; out of 25, up to ~11%.)
- **Express waves require a speed reserve under speed noise.** With no reserve, 2% speed noise inflates wave deviation from 2.80 to 3.38 mHz (matching slowed max-consensus at 3.30 mHz), because a delayed robot already at top speed must drop a full lap instead of catching up. With a 5% reserve, deviation stays at 2.54–2.70 mHz up to 10% noise (costing 82 vs. 78 min noiseless staleness), though at 10% noise waves become staler than the slowed baseline (105 vs. 90 min).
- **Lost meetings penalize waves more heavily** with or without a reserve: at 5% loss, staleness rises by 33% for waves (5% reserve) vs. 14% (repaired) and 13% (slowed); at 20% loss, by 118% vs. 61% and 60%. Here schedules never drop a neighbour or schedule retry encounters — both mechanisms are added in [`PROTOCOL.md`](PROTOCOL.md), §§3 and 7.
- Note that the fixed 0.7 slowdown factor leaves slowed max-consensus slightly staler than waves in the noiseless baseline (89 vs. 82 min); exact team-by-team equal-staleness comparisons appear in [`PROTOCOL.md`](PROTOCOL.md), §6.

## 7. Other Topologies and Heterogeneous Speed Limits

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

When robots have individual speed caps, unconstrained consensus rules request infeasible speeds for at least one robot (100% of runs for max-consensus, 97% for average-consensus). Here *connected* also requires convergence by 6,500 min, which average-consensus rarely completes on 30 robots.

## 8. Using the Simulator

```python
from expresswaves_online import instances
from expresswaves_online.simulator import Team, Plan, Repaired, RoleBased, contact_region

I = instances.paper11(seed=0)     # or chain, tree, grid, random_graph
team = instances.team(I)          # Team(paths, radius, preferred, phase, lo, hi, pairs)
r = team.run(9000, "max", measure_from=6500)
# r.staleness, r.staleness_peak, r.deviation, r.informed, ...
r = team.run(9000, Repaired(slow=.9), measure_from=6500, phase_memory=True, noise_dt=1.)
r = team.run(9000, Plan(knots, period), measure_from=3000, sample_dt=5.)
# knots[i]: rows of (time, unwrapped phase)
regions = contact_region(I["paths"][0], I["paths"][1], I["radius"])
# rendezvous region geometry needed by a planner
```

- **Connectivity check:** `r.informed` only verifies that every pair communicated *at least once*; a later disconnect appears as a growing peak, so inspect `r.staleness_peak` as well.
- **Published-style metric:** `r.heard` and `r.heard_peak` compute staleness excluding pairs that have never communicated (matching Fig. 8's apparent convention).
- **Executing plans:** Robots steer toward their next knot from their actual phase, dropping or adding a whole lap when speed limits prevent hitting it directly (initial knots set $t = 0$ phases).
- **Custom rules:** Supply any object implementing a subset of `start(team)`, `contact(team, i, j)`, `parting(team, i, j)`, and `timer(team, i, tag)` (see `../examples/repaired_consensus_in_simulator.py`). By convention, inspect and modify only the robots passed to each callback.
- **Fault injection:** Supported keyword arguments include `noise`, `noise_dt`, `noise_time`, `saturate`, `lost_meetings`, `switch_off`, `switch_on`, and `slow`. A dropped meeting stays dropped until the pair separates (`r.n_failed` out of `r.n_contacts`). Pass `phase_memory=True, noise_dt=1., saturate=True` consistently across all methods when benchmarking faults.
- **Physical units:** Any consistent length and time units work; `path_info(path)["max_speed_per_lap"]` converts linear speed (m/s) into lap rate (laps/s).
- **Independent scoring:** `positions` and `measure_positions` verify trajectories from any external planner or simulator using positions alone.

## 9. Limitations

This is our own re-implementation without the authors' code, random seeds, or raw parameters. It omits packet size, transmission delay, collisions, and vehicle dynamics (propagating the full age matrix requires $\sim 8n^2$ bytes for $n$ robots). Our max-consensus repair targets loops with a single contact arc per neighbour pair; stronger local rules may exist. Following the IROS paper, deviation is measured in lap rate rather than linear speed (m/s).
