# Complete Experimental Tables

This reference holds every unabridged table behind [`PROTOCOL.md`](PROTOCOL.md) and [`SIMULATOR.md`](SIMULATOR.md), together with full experimental conditions and special cases omitted from the main narratives. Terminology and method names are defined at the [top of `PROTOCOL.md`](PROTOCOL.md).

All tables below are auto-generated from the saved CSVs in `../results` via [`fill_tables.py`](fill_tables.py). Run `ew-online show NAME` to print any table, or `ew-online run NAME` to recompute it and diff against the saved run.

| Section | Tables |
|---|---|
| Event-driven simulator | [fig8](#fig8), [role-settings](#role-settings), [ties](#ties), [long-chains](#long-chains), [late-or-cut](#late-or-cut), [steady](#steady), [faults](#faults), [graphs](#graphs) |
| Leaderless protocol | [launch-bit](#launch-bit), [bad-starts](#bad-starts), [connected](#connected), [startup](#startup), [hand-over](#hand-over), [frontier](#frontier), [versus-role](#versus-role), [noise](#noise), [recovery](#recovery), [lossy](#lossy), [patience](#patience), [trouble](#trouble), [clocks](#clocks), [changing-speeds](#changing-speeds), [trees-and-loops](#trees-and-loops), [breaker](#breaker), [one-timetable](#one-timetable), [replay](#replay) |
| Whole-lap timetables (lossy radio) | [poor-radio](#poor-radio), [poor-radio-rows](#poor-radio-rows), [poor-radio-graphs](#poor-radio-graphs), [self-test](#self-test), [poor-radio-trouble](#poor-radio-trouble) |
| Mirror rule on square grids | [mirror-grids](#mirror-grids), [mirror-trouble](#mirror-trouble), [mirror-events](#mirror-events), [mirror-dead](#mirror-dead), [mirror-parts](#mirror-parts) |

*Above 600 minutes:* staleness exceeds 600 min at any point in the evaluation window. *Cut:* exceeds 600 min for at least half of that window. All experiments use 11-robot chains unless noted otherwise.

## Event-Driven Simulator

### fig8

Comparison of Fig. 8 of Cha and Shell against our re-implementation in 10-run batches. Discussed in [`SIMULATOR.md`, §3](SIMULATOR.md#3-calibration-fit-to-figure-8).

<!-- table fig8 -->

| rule | quantity | IROS paper | ours: mean of the 10-run batches [5%, 95%] |
|---|---|---|---|
| max-consensus | runs kept of 10 (plotted metric) | 10 | 9.35 [8, 10] |
| max-consensus | runs of 10 in which every pair keeps communicating | not stated | 6.8 [4, 9] |
| max-consensus | staleness as plotted (min) | 57.7 | 55.77 [50.77, 61.52] |
| max-consensus | deviation (mHz) | 5.3 | 5.34 [4.741, 5.863] |
| max-consensus | Jain's fairness | 0.7281 | 0.6826 [0.6368, 0.7276] |
| max-consensus | effective state reached (min) | 475 | 367.2 [219.5, 505.5] |
| max-consensus | highest point of the staleness curve | 101 | 93.3 [63.69, 119.5] |
| max-consensus | staleness counting all pairs, connected runs only | not stated | 61.53 [59.33, 64.48] |
| average-consensus | runs kept of 10 (plotted metric) | 9 | 8.05 [5.95, 10] |
| average-consensus | runs of 10 in which every pair keeps communicating | not stated | 8.033 [5.95, 10] |
| average-consensus | staleness as plotted (min) | 96.27 | 93.44 [87.23, 100.4] |
| average-consensus | deviation (mHz) | 2.78 | 3.072 [2.657, 3.358] |
| average-consensus | Jain's fairness | 0.744 | 0.7411 [0.7022, 0.7921] |
| average-consensus | effective state reached (min) | 5095 | 5085 [3005, 6410] |
| average-consensus | highest point of the staleness curve | 1201 | 891.2 [544.6, 1305] |
| average-consensus | staleness counting all pairs, connected runs only | not stated | 93.47 [87.21, 100.4] |
| role-based | runs kept of 10 (plotted metric) | 9 | 9.317 [8, 10] |
| role-based | runs of 10 in which every pair keeps communicating | not stated | 4.267 [2, 6.05] |
| role-based | staleness as plotted (min) | 130 | 130.4 [106.5, 156.9] |
| role-based | deviation (mHz) | 2.015 | 2.301 [1.961, 2.588] |
| role-based | Jain's fairness | 0.3946 | 0.3912 [0.3562, 0.4212] |
| role-based | effective state reached (min) | 180 | 161.1 [135, 195] |
| role-based | highest point of the staleness curve | 151.3 | 146.5 [120.9, 172.9] |
| role-based | staleness counting all pairs, connected runs only | not stated | 159.9 [137.8, 187.6] |

<!-- end -->

### role-settings

Sensitivity of our role-based accommodation re-implementation to its free parameters. Discussed in [`SIMULATOR.md`, §3](SIMULATOR.md#3-calibration-fit-to-figure-8).

<!-- table role-settings -->

published: staleness as plotted 130.0, deviation 2.01 mHz, Jain 0.395; chi^2 = squared distance in standard errors of a 9-run mean

| share of possible meetings kept | weight of squared advances | neighbour penalty | edge limit (min; 0 = none) | virtual nominal's speed | staleness as plotted | deviation (mHz) | Jain | chi^2 (3 numbers) | connected |
|---|---|---|---|---|---|---|---|---|---|
| 1.0 | 0.3 | 0.3 | 0 | mean | 126.9 | 2.28 | 0.389 | 2.6 | 0.40 |
| 1.0 | 0.3 | 0.3 | 40 | mean | 126.9 | 2.28 | 0.389 | 2.6 | 0.40 |
| 1.0 | 0.03 | 0 | 0 | mean | 123.9 | 2.31 | 0.387 | 3.2 | 0.41 |
| 1.0 | 3 | 0.3 | 0 | mean | 138.6 | 2.45 | 0.388 | 4.7 | 0.38 |
| 1.0 | 0.3 | 1 | 0 | mean | 128.8 | 2.30 | 0.388 | 2.4 | 0.38 |
| 0.8 | 0.3 | 0.3 | 0 | mean | 147.3 | 2.32 | 0.391 | 4.3 | 0.41 |
| 0.8 | 0.3 | 0.3 | 40 | mean | 146.2 | 2.32 | 0.391 | 4.2 | 0.41 |
| 0.8 | 0.03 | 0 | 0 | mean | 145.1 | 2.34 | 0.392 | 4.3 | 0.40 |
| 0.8 | 3 | 0.3 | 0 | mean | 168.2 | 2.54 | 0.391 | 8.4 | 0.40 |
| 0.8 | 0.3 | 1 | 0 | mean | 150.6 | 2.35 | 0.392 | 4.3 | 0.42 |
| 0.7 | 0.3 | 0.3 | 0 | mean | 156.3 | 2.33 | 0.388 | 5.6 | 0.40 |
| 0.7 | 0.3 | 0.3 | 40 | mean | 158.4 | 2.32 | 0.388 | 5.8 | 0.41 |
| 0.7 | 0.03 | 0 | 0 | mean | 156.5 | 2.33 | 0.388 | 5.7 | 0.39 |
| 0.7 | 3 | 0.3 | 0 | mean | 178.8 | 2.54 | 0.387 | 10.7 | 0.39 |
| 0.7 | 0.3 | 1 | 0 | mean | 157.9 | 2.37 | 0.389 | 5.8 | 0.41 |
| 0.5 | 0.3 | 0.3 | 0 | mean | 173.7 | 2.38 | 0.388 | 9.3 | 0.39 |
| 0.5 | 0.3 | 0.3 | 40 | mean | 176.1 | 2.35 | 0.388 | 9.2 | 0.39 |
| 0.5 | 0.03 | 0 | 0 | mean | 171.8 | 2.34 | 0.390 | 8.1 | 0.41 |
| 0.5 | 3 | 0.3 | 0 | mean | 208.1 | 2.57 | 0.387 | 17.6 | 0.38 |
| 0.5 | 0.3 | 1 | 0 | mean | 183.3 | 2.41 | 0.388 | 11.1 | 0.41 |
| 1.0 | 0.3 | 0.3 | 0 | min | 134.9 | 2.33 | 0.378 | 4.1 | 0.39 |
| 1.0 | 0.3 | 0.3 | 0 | max | 124.5 | 2.21 | 0.373 | 3.1 | 0.35 |
| 1.0 | 0.3 | 0.3 | 0 | random | 124.8 | 2.31 | 0.380 | 3.6 | 0.38 |

<!-- end -->

### ties

Effect of a tie for the fastest preferred speed on published max-consensus. Discussed in [`SIMULATOR.md`, §4](SIMULATOR.md#4-teams-that-never-connect-and-why).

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

### long-chains

Published max-consensus on chains of 30 to 300 robots (10 teams per row). Discussed in [`SIMULATOR.md`, §4](SIMULATOR.md#4-teams-that-never-connect-and-why).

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

### late-or-cut

Noise-free published max-consensus run to 40,000 minutes to separate slow-converging teams from permanently disconnected ones. Discussed in [`PROTOCOL.md`, §5](PROTOCOL.md#when-published-max-consensus-is-safe).

**Why only small integer ratios can phase-lock:** Suppose a fast and a slow neighbour have speed ratio $p : q$ in lowest terms, with phases $x$ and $y$ measured from their contact point. Together they trace a closed line on the torus along which $px - qy$ is constant modulo $1$. Because the contact region contains $(s, -s)$ for $|s| \le 0.077$, the value $px - qy$ spans an interval of length $2(p + q)(0.077)$ across the contact zone. Once $p + q \ge 7$, that interval has length at least $1$, guaranteeing a meeting. If the ratio is irrational, the trajectory is dense on the torus and enters the contact region as well. See statement S16 in [`STATEMENTS.md`](../../docs/STATEMENTS.md) for the full proof.

<!-- table late-or-cut -->

| teams, published max-consensus without any errors | connected after 4000 min | after 40000 min | speeds of the parts still separate |
|---|---|---|---|
| row of 11, frequencies on the 1e-4 Hz grid | 161 of 174 | 161 of 174 | 1/3: 7, 1/2: 4, 2/3: 1, 1/3+2/3: 1 |
| row of 11, frequencies on the 1e-4 Hz grid, two or more equally fast fastest robots | 33 of 126 | 33 of 126 | equal: 86, 2/3: 3, 1/2: 3, 1/3: 1 |
| row of 11, continuous frequencies | 294 of 300 | 300 of 300 | - |
| 7 x 7 grid, all turn alike, continuous | 39 of 40 | 40 of 40 | - |
| 7 x 7 grid, neighbours turn opposite ways, continuous | 36 of 40 | 40 of 40 | - |

<!-- end -->

### steady

Steady-state performance across 200 `calibrated` teams. Wave schedules and common speeds here are centrally coordinated (ideal starting phases at $t = 0$, shared clock, known topology); the remaining rows are decentralized rules started from random phases. Discussed in [`SIMULATOR.md`, §5](SIMULATOR.md#5-steady-state-on-the-calibrated-family-200-teams).

<!-- table steady -->

| method | teams connected | mean staleness | peak | staleness as plotted | deviation (mHz) | Jain |
|---|---|---|---|---|---|---|
| max-consensus | 0.65 | 61.0 | 65.5 | 54.7 | 5.37 | 0.68 |
| average-consensus | 0.85 | 93.6 | 100.6 | 93.6 | 3.13 | 0.75 |
| role-based | 0.40 | 156.5 | 197.9 | 126.9 | 2.28 | 0.39 |
| max repaired | 0.99 | 61.8 | 64.7 | 61.6 | 5.16 | 0.68 |
| common speed 1.50 mHz, ideal phases | 1.00 | 57.9 | 60.7 | 57.9 | 6.04 | 0.72 |
| common speed 1.35 mHz, ideal phases | 1.00 | 64.3 | 67.4 | 64.3 | 4.77 | 0.68 |
| common speed 1.20 mHz, ideal phases | 1.00 | 72.4 | 75.8 | 72.4 | 3.86 | 0.69 |
| common speed 1.05 mHz, ideal phases | 1.00 | 82.7 | 86.7 | 82.7 | 3.43 | 0.75 |
| common speed 0.90 mHz, ideal phases | 1.00 | 96.5 | 101.1 | 96.5 | 3.36 | 0.77 |
| waves K=1 | 1.00 | 57.9 | 60.7 | 57.9 | 6.04 | 0.72 |
| waves K=2 | 1.00 | 64.0 | 70.5 | 64.0 | 5.51 | 0.68 |
| waves K=3 | 1.00 | 73.0 | 82.8 | 73.0 | 3.57 | 0.58 |
| waves K=4 | 1.00 | 78.2 | 93.9 | 78.2 | 2.73 | 0.50 |
| waves K=5 | 1.00 | 86.7 | 105.0 | 86.7 | 2.32 | 0.45 |
| waves K=6 | 1.00 | 95.8 | 116.1 | 95.8 | 1.88 | 0.43 |
| waves K=8 | 1.00 | 110.5 | 138.3 | 110.5 | 1.41 | 0.40 |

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

Share of teams in which waves are fresher (mean) AND deviate less.  (a) all pairs count, teams in which the rival connects everybody;  (b) staleness as the IROS paper plots it, all runs the IROS paper would have kept

| rival | K=1: (a) / (b), % | K=2: (a) / (b), % | K=3: (a) / (b), % | K=4: (a) / (b), % | K=5: (a) / (b), % | K=6: (a) / (b), % | K=8: (a) / (b), % |
|---|---|---|---|---|---|---|---|
| role-based (80 / 186 teams) | 0 / 0 | 0 / 0 | 10 / 7 | 36 / 26 | 57 / 42 | 82 / 55 | 94 / 62 |
| average-consensus (170 / 170 teams) | 0 / 0 | 0 / 0 | 31 / 31 | 69 / 69 | 60 / 60 | 35 / 35 | 13 / 13 |
| max-consensus (129 / 184 teams) | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| max repaired (198 / 200 teams) | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

<!-- end -->

### faults

Single-fault perturbations across 60 teams (counting only teams that were connected before the fault). Wave schedules use $K = 4$ with centralized timing. Discussed in [`SIMULATOR.md`, §6](SIMULATOR.md#6-faults-and-disturbances).

Five-minute halts and radio-off halts behave identically to 20-minute radio-on halts.

<!-- table faults -->

| fault | size (min or share) | method | connected before | still connected | mean staleness before | after, survivors | deviation (mHz) |
|---|---|---|---|---|---|---|---|
| halt, radio on | 5.0 | max-consensus | 41 of 60 | 1.00 | 61 | 61 | 5.70 |
| halt, radio on | 5.0 | max repaired | 58 of 60 | 1.00 | 62 | 62 | 5.30 |
| halt, radio on | 5.0 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| halt, radio on | 5.0 | average-consensus | 51 of 60 | 1.00 | 95 | 95 | 3.12 |
| halt, radio on | 5.0 | role-based | 25 of 60 | 1.00 | 160 | 158 | 2.31 |
| halt, radio on | 5.0 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 2.80 |
| halt, radio on | 5.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| halt, radio on | 20.0 | max-consensus | 41 of 60 | 1.00 | 61 | 61 | 5.70 |
| halt, radio on | 20.0 | max repaired | 58 of 60 | 0.98 | 62 | 62 | 5.30 |
| halt, radio on | 20.0 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| halt, radio on | 20.0 | average-consensus | 51 of 60 | 1.00 | 95 | 95 | 3.12 |
| halt, radio on | 20.0 | role-based | 25 of 60 | 1.00 | 160 | 160 | 2.30 |
| halt, radio on | 20.0 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 2.80 |
| halt, radio on | 20.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| halt, radio off | 5.0 | max-consensus | 41 of 60 | 1.00 | 61 | 61 | 5.70 |
| halt, radio off | 5.0 | max repaired | 58 of 60 | 1.00 | 62 | 62 | 5.30 |
| halt, radio off | 5.0 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| halt, radio off | 5.0 | average-consensus | 51 of 60 | 1.00 | 95 | 95 | 3.12 |
| halt, radio off | 5.0 | role-based | 25 of 60 | 1.00 | 160 | 158 | 2.31 |
| halt, radio off | 5.0 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 2.80 |
| halt, radio off | 5.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| halt, radio off | 20.0 | max-consensus | 41 of 60 | 1.00 | 61 | 61 | 5.70 |
| halt, radio off | 20.0 | max repaired | 58 of 60 | 1.00 | 62 | 62 | 5.30 |
| halt, radio off | 20.0 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| halt, radio off | 20.0 | average-consensus | 51 of 60 | 1.00 | 95 | 95 | 3.12 |
| halt, radio off | 20.0 | role-based | 25 of 60 | 1.00 | 160 | 160 | 2.30 |
| halt, radio off | 20.0 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 2.80 |
| halt, radio off | 20.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| halt, radio on, no phase memory | 5.0 | max-consensus | 41 of 60 | 0.00 | 61 | - | 5.70 |
| halt, radio on, no phase memory | 5.0 | max repaired | 58 of 60 | 0.03 | 62 | 58 | 5.30 |
| halt, radio on, no phase memory | 5.0 | max repaired, slowed to 0.7 | 58 of 60 | 0.09 | 89 | 86 | 3.30 |
| halt, radio on, no phase memory | 5.0 | average-consensus | 51 of 60 | 0.10 | 95 | 99 | 3.12 |
| halt, radio on, no phase memory | 5.0 | role-based | 25 of 60 | 0.84 | 160 | 159 | 2.32 |
| halt, radio on, no phase memory | 5.0 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 2.80 |
| halt, radio on, no phase memory | 5.0 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.54 |
| speed noise | 0.02 | max-consensus | 41 of 60 | 0.93 | 61 | 68 | 5.71 |
| speed noise | 0.02 | max repaired | 58 of 60 | 1.00 | 62 | 62 | 5.27 |
| speed noise | 0.02 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.30 |
| speed noise | 0.02 | average-consensus | 51 of 60 | 0.92 | 95 | 98 | 3.12 |
| speed noise | 0.02 | role-based | 25 of 60 | 0.96 | 160 | 156 | 2.33 |
| speed noise | 0.02 | waves, no reserve | 60 of 60 | 1.00 | 78 | 78 | 3.38 |
| speed noise | 0.02 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.55 |
| speed noise | 0.05 | max-consensus | 41 of 60 | 0.83 | 61 | 70 | 5.72 |
| speed noise | 0.05 | max repaired | 58 of 60 | 0.98 | 62 | 62 | 5.23 |
| speed noise | 0.05 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 89 | 3.31 |
| speed noise | 0.05 | average-consensus | 51 of 60 | 0.88 | 95 | 105 | 3.13 |
| speed noise | 0.05 | role-based | 25 of 60 | 0.96 | 160 | 160 | 2.42 |
| speed noise | 0.05 | waves, no reserve | 60 of 60 | 1.00 | 78 | 81 | 3.33 |
| speed noise | 0.05 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 82 | 2.57 |
| speed noise | 0.1 | max-consensus | 41 of 60 | 0.37 | 61 | 112 | 5.73 |
| speed noise | 0.1 | max repaired | 58 of 60 | 1.00 | 62 | 63 | 5.21 |
| speed noise | 0.1 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 90 | 3.34 |
| speed noise | 0.1 | average-consensus | 51 of 60 | 0.80 | 95 | 134 | 3.17 |
| speed noise | 0.1 | role-based | 25 of 60 | 0.64 | 160 | 177 | 2.65 |
| speed noise | 0.1 | waves, no reserve | 60 of 60 | 1.00 | 78 | 111 | 3.30 |
| speed noise | 0.1 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 105 | 2.70 |
| lost meetings | 0.05 | max-consensus | 41 of 60 | 1.00 | 61 | 69 | 5.70 |
| lost meetings | 0.05 | max repaired | 58 of 60 | 1.00 | 62 | 70 | 5.30 |
| lost meetings | 0.05 | max repaired, slowed to 0.7 | 58 of 60 | 1.00 | 89 | 101 | 3.30 |
| lost meetings | 0.05 | average-consensus | 51 of 60 | 0.80 | 95 | 108 | 3.12 |
| lost meetings | 0.05 | role-based | 25 of 60 | 0.92 | 160 | 173 | 2.31 |
| lost meetings | 0.05 | waves, no reserve | 60 of 60 | 1.00 | 78 | 105 | 2.80 |
| lost meetings | 0.05 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 109 | 2.54 |
| lost meetings | 0.2 | max-consensus | 41 of 60 | 0.93 | 61 | 97 | 5.70 |
| lost meetings | 0.2 | max repaired | 58 of 60 | 1.00 | 62 | 100 | 5.30 |
| lost meetings | 0.2 | max repaired, slowed to 0.7 | 58 of 60 | 0.98 | 89 | 142 | 3.30 |
| lost meetings | 0.2 | average-consensus | 51 of 60 | 0.80 | 95 | 149 | 3.12 |
| lost meetings | 0.2 | role-based | 25 of 60 | 0.60 | 160 | 231 | 2.38 |
| lost meetings | 0.2 | waves, no reserve | 60 of 60 | 1.00 | 78 | 176 | 2.80 |
| lost meetings | 0.2 | waves, 5% reserve | 60 of 60 | 1.00 | 82 | 179 | 2.54 |

<!-- end -->

### graphs

IROS baseline rules across additional graph topologies and loop shapes (40 teams per row). Here, "connected" also requires settling by minute 6,500—which average-consensus typically fails to achieve on 30-robot instances. Discussed in [`SIMULATOR.md`, §7](SIMULATOR.md#7-other-topologies-and-heterogeneous-speed-limits).

<!-- table graphs -->

| instance | rule | connected | mean staleness | peak | deviation per robot (mHz) | everybody informed after (min) | runs that ask for an impossible speed |
|---|---|---|---|---|---|---|---|
| chain 11 | max-consensus | 0.65 | 61 | 65 | 0.489 | 213 | 0.00 |
| chain 11 | average-consensus | 0.85 | 93 | 100 | 0.281 | 549 | 0.00 |
| chain 11 | role-based | 0.38 | 154 | 194 | 0.199 | 201 | 0.00 |
| chain 30 | max-consensus | 0.20 | 166 | 172 | 0.530 | 539 | 0.00 |
| chain 30 | average-consensus | 0.03 | 253 | 262 | 0.296 | 2360 | 0.00 |
| chain 30 | role-based | 0.07 | 465 | 532 | 0.219 | 598 | 0.00 |
| tree 11 (radii .5-1, mixed directions) | max-consensus | 0.45 | 47 | 52 | 0.473 | 250 | 0.00 |
| tree 11 (radii .5-1, mixed directions) | average-consensus | 0.72 | 71 | 79 | 0.279 | 861 | 0.00 |
| tree 11 (radii .5-1, mixed directions) | role-based | 0.25 | 140 | 187 | 0.185 | 238 | 0.00 |
| tree 30 | max-consensus | 0.10 | 103 | 109 | 0.511 | 700 | 0.00 |
| tree 30 | average-consensus | 0.00 | - | - | 0.288 | - | 0.00 |
| tree 30 | role-based | 0.05 | 361 | 415 | 0.198 | 407 | 0.00 |
| grid 3x4 circles | max-consensus | 0.68 | 37 | 42 | 0.517 | 104 | 0.00 |
| grid 3x4 circles | average-consensus | 0.88 | 58 | 66 | 0.287 | 289 | 0.00 |
| grid 3x4 circles | role-based | 0.97 | 88 | 120 | 0.230 | 141 | 0.00 |
| grid 5x6 Lissajous, range .35 | max-consensus | 0.42 | 79 | 84 | 0.529 | 201 | 0.00 |
| grid 5x6 Lissajous, range .35 | average-consensus | 0.72 | 119 | 127 | 0.291 | 674 | 0.00 |
| grid 5x6 Lissajous, range .35 | role-based | 0.55 | 209 | 259 | 0.222 | 285 | 0.00 |
| random 12 Lissajous | max-consensus | 0.90 | 25 | 30 | 0.494 | 44 | 0.00 |
| random 12 Lissajous | average-consensus | 1.00 | 38 | 45 | 0.292 | 68 | 0.00 |
| random 12 Lissajous | role-based | 1.00 | 53 | 83 | 0.270 | 70 | 0.00 |
| random 30 Lissajous | max-consensus | 0.85 | 41 | 46 | 0.546 | 61 | 0.00 |
| random 30 Lissajous | average-consensus | 0.97 | 60 | 68 | 0.286 | 131 | 0.00 |
| random 30 Lissajous | role-based | 0.97 | 84 | 115 | 0.283 | 111 | 0.00 |
| tree 11, own speed limits | max-consensus | 0.47 | 49 | 55 | 0.467 | 285 | 1.00 |
| tree 11, own speed limits | average-consensus | 0.68 | 72 | 81 | 0.279 | 711 | 0.97 |
| tree 11, own speed limits | role-based | 0.20 | 200 | 256 | 0.091 | 284 | 0.00 |

<!-- end -->

## Leaderless Protocol

### launch-bit

Geometric time-to-first-meeting between two neighbours. Full conditions and derivation are in [`PROTOCOL.md`, §4](PROTOCOL.md#4-the-launch-bit-meeting-every-neighbour-within-4-laps).

<!-- table launch-bit -->

| launch | starting pairs | condition 2(2q+1) x half width (guaranteed if >= 1) | bound (laps) | worst (laps) | mean | share that had not met |
|---|---|---|---|---|---|---|
| bit, slow robot at 3/4 | 90000 | 1.079 | 4 | 3.964 | 1.89 | 0.0000 |
| bit, slow robot at 2/3 | 90000 | 0.771 | 3 | never | 1.46 | 0.2268 |
| same direction at the contact, 9/10 | 14400 | 0.748 | 10 | never | 4.86 | 0.1974 |
| same direction at the contact, 12/13 | 14400 | 0.984 | 13 | 12.883 | 6.34 | 0.0000 |
| no bit | 40000 | - | - | 40.047 | 3.96 | 0.0000; still unmet after 5/10/15/20 laps: 28.7%/8.1%/2.3%/0.6% |

<!-- end -->

### bad-starts

Adversarial start-up conditions on 11-robot chains (500 teams per cell; waves use $K = 4$). The 4-lap meeting bound is stated in [`PROTOCOL.md`, §4](PROTOCOL.md#4-the-launch-bit-meeting-every-neighbour-within-4-laps).

Holding the launch bit longer preserves the 4-lap meeting guarantee, at the cost of slower information spread when launch times are widely staggered.

<!-- table bad-starts -->

full information: median / worst, minutes after the last launch; neighbours met: worst, laps at the common speed [teams above 4]

| start | waves, no bit: information | bit held 4.1 laps: information | neighbours met | bit held longer: information | neighbours met | repaired max-consensus: never informed / above 600 min | information |
|---|---|---|---|---|---|---|---|
| nearly equal speeds | 320 / 1712 | 254 / 698 | 4.0 [0] | 254 / 698 | 4.0 [0] | 89 / 101 of 500 | 2092 / never |
| equal speeds, half a lap off | 192 / 540 | 221 / 393 | 0.6 [0] | 221 / 393 | 0.6 [0] | 0 / 0 of 500 | 93 / 96 |
| nearly equal, bad phases | 337 / 1290 | 253 / 455 | 3.3 [0] | 253 / 455 | 3.3 [0] | 74 / 96 of 500 | 2209 / never |
| two speed classes 1:2 | 211 / 673 | 159 / 479 | 4.0 [0] | 159 / 479 | 4.0 [0] | 29 / 38 of 500 | 868 / never |
| limits differ x1.3 | 191 / 683 | 152 / 494 | 35.9 [347] | 142 / 393 | 4.0 [0] | 6 / 6 of 500 | 227 / never |
| limits differ x2 | 265 / 752 | 246 / 629 | 25.0 [395] | 240 / 615 | 14.6 [159]; worst 3.96 in the 62 teams that may drive at 3/4 of the common speed | 2 / 2 of 500 | 265 / never |
| launch spread 1 min | 215 / 658 | 156 / 395 | 4.0 [0] | 156 / 368 | 4.0 [0] | 4 / 4 of 500 | 217 / never |
| launch spread 5 min | 213 / 547 | 155 / 318 | 9.3 [3] | 160 / 408 | 4.0 [0] | 2 / 2 of 500 | 203 / never |
| launch spread 60 min | 204 / 709 | 163 / 419 | 30.3 [356] | 186 / 537 | 4.0 [0] | 3 / 3 of 500 | 197 / never |
| launch spread 300 min | 164 / 1075 | 163 / 684 | 46.6 [375] | 267 / 634 | 4.0 [0] | 1 / 1 of 500 | 163 / never |

All 15000 wave runs: never informed 0, above 600 min 0, peak above 1.25 x own timetable 0.

<!-- end -->

### connected

Main start-up comparison on 300 noise-free 11-robot `calibrated` teams. Conditions and discussion are in [`PROTOCOL.md`, §5](PROTOCOL.md#5-start-up-and-connectivity).

<!-- table connected -->

| method | K | connected | full information (min), all teams: median | p95 | connected teams: median | p95 | mean staleness | median peak | deviation (mHz) |
|---|---|---|---|---|---|---|---|---|---|
| average-consensus | - | 256 of 300 | 485 | 1423 | 481 | 1391 | 91 | 98 | 3.07 |
| max-consensus | - | 188 of 300 | 288 | never | 220 | 390 | 59 | 64 | 5.55 |
| max repaired | - | 299 of 300 | 206 | 717 | 205 | 698 | 61 | 64 | 5.04 |
| max repaired, launch bit | - | 292 of 300 | 377 | 1564 | 372 | 1231 | 61 | 64 | 5.04 |
| role-based | - | 125 of 300 | never | never | 228 | 311 | 154 | 194 | 2.44 |
| waves | 4 | 300 of 300 | 195 | 307 | 195 | 307 | 82 | 103 | 2.57 |
| waves, launch bit | 4 | 300 of 300 | 146 | 177 | 146 | 177 | 83 | 103 | 2.55 |
| waves, launch bit | 3 | 300 of 300 | 146 | 175 | 146 | 175 | 80 | 92 | 3.16 |
| waves, launch bit, regions, 3% reserve | 6 | 300 of 300 | 152 | 196 | 152 | 196 | 89 | 122 | 1.91 |
| waves, launch bit, regions, 3% reserve | 8.25 | 300 of 300 | 151 | 212 | 151 | 212 | 113 | 148 | 1.41 |
| K=1 (one common speed), 5% reserve | 1 | 300 of 300 | 142 | 177 | 142 | 177 | 63 | 66 | 4.92 |

<!-- end -->

### startup

Simultaneous start-up across chain sizes on noise-free `random` teams. *Out of contact:* staleness exceeds 600 min during the final 1,500 min. *Settled:* time after which staleness stays within $1.1\times$ of its final-quarter peak. Discussed in [`PROTOCOL.md`, §5](PROTOCOL.md#5-start-up-and-connectivity).

- The main advantage of waves lies in the tail latency and the fraction of teams that connect. The launch bit lowers the median time to full information, though its benefit diminishes at 40 robots and vanishes at 80 robots, where propagating a single map along the chain (~0.85 laps per hop) dominates. Note that the 80-robot rows average 16 teams.
- The teams that published max-consensus leaves out of contact here are slow to converge rather than permanently disconnected: all 300 comparable teams in [`late-or-cut`](#late-or-cut) connected within 40,000 minutes.

<!-- table startup -->

| n (teams) | method | full information: median | p95 | worst | never | out of contact at the end | extra laps by then, whole team | settled |
|---|---|---|---|---|---|---|---|---|
| 5 (300) | average-consensus | 186 | 527 | never | 1 | not settled | 13 | - |
| 5 (300) | max-consensus | 118 | 865 | never | 3 | 5 | 17 | 127 |
| 5 (300) | max repaired | 115 | 602 | never | 5 | 5 | 11 | 125 |
| 5 (300) | waves | 124 | 298 | 974 | 0 | 0 | 12 | 188 |
| 5 (300) | waves, launch bit | 96 | 144 | 289 | 0 | 0 | 9 | 134 |
| 11 (1000) | average-consensus | 519 | 1487 | never | 12 | not settled | 94 | - |
| 11 (1000) | max-consensus | 253 | 1053 | never | 8 | 13 | 90 | 275 |
| 11 (1000) | max repaired | 219 | 1020 | never | 12 | 19 | 71 | 234 |
| 11 (1000) | waves | 214 | 362 | 783 | 0 | 0 | 52 | 404 |
| 11 (1000) | waves, launch bit | 156 | 209 | 538 | 0 | 0 | 39 | 342 |
| 20 (200) | average-consensus | 1098 | 3053 | never | 3 | not settled | 392 | - |
| 20 (200) | max-consensus | 462 | 2792 | never | 7 | 9 | 339 | 498 |
| 20 (200) | max repaired | 329 | 1412 | 3467 | 0 | 0 | 234 | 355 |
| 20 (200) | waves | 295 | 412 | 561 | 0 | 0 | 137 | 566 |
| 20 (200) | waves, launch bit | 240 | 321 | 514 | 0 | 0 | 120 | 530 |
| 40 (60) | average-consensus | 2741 | 6683 | never | 2 | not settled | 1900 | - |
| 40 (60) | max-consensus | 1036 | 4225 | never | 1 | 1 | 1518 | 1096 |
| 40 (60) | max repaired | 530 | 1054 | 4082 | 0 | 0 | 679 | 536 |
| 40 (60) | waves | 452 | 599 | 619 | 0 | 0 | 442 | 886 |
| 40 (60) | waves, launch bit | 416 | 516 | 526 | 0 | 0 | 420 | 872 |
| 80 (16) | max-consensus | 1962 | never | never | 2 | 2 | 5350 | 1876 |
| 80 (16) | max repaired | 800 | 1705 | 1705 | 0 | 0 | 2124 | 800 |
| 80 (16) | waves | 724 | 869 | 869 | 0 | 0 | 1432 | 1496 |
| 80 (16) | waves, launch bit | 778 | 868 | 868 | 0 | 0 | 1539 | 1456 |

<!-- end -->

### hand-over

Transient staleness overshoot as local clusters merge into the final timetable. Reported values show the maximum staleness between 100 minutes after full information and minute 1,200, divided by the final steady-state peak (excluding the first 100 minutes).

<!-- table hand-over -->

| teams | largest staleness while settling / final peak: median | p90 | p95 | worst | teams within 5% of the final peak |
|---|---|---|---|---|---|
| 200 | 1.21 | 1.48 | 1.80 | 3.62 | 28 |

<!-- end -->

### frontier

Leaderless waves (with launch bit, noise-free) compared team by team against repaired max-consensus slowed to match either mean or peak staleness. Discussed in [`PROTOCOL.md`, §6](PROTOCOL.md#6-staleness-vs-deviation-against-a-slowed-common-speed).

<!-- table frontier -->

family random (147 of 150 teams: those in which the slowed rival connects at every speed)

| method | mean staleness | peak | deviation (mHz) | rival slowed to the same mean staleness: deviation | ratio; waves gentler in | rival slowed to the same peak: deviation | ratio; waves gentler in |
|---|---|---|---|---|---|---|---|
| max repaired, slowed to 1 | 62 | 65 | 5.05 |  |  |  |  |
| max repaired, slowed to 0.9 | 69 | 72 | 4.08 |  |  |  |  |
| max repaired, slowed to 0.8 | 78 | 81 | 3.45 |  |  |  |  |
| max repaired, slowed to 0.7 | 89 | 93 | 3.19 |  |  |  |  |
| max repaired, slowed to 0.6 | 103 | 108 | 3.32 |  |  |  |  |
| waves K=1 reserve=0.05 | 65 | 69 | 4.53 | 4.56 | 0.99; 86% | 4.45 | 1.02; 14% |
| waves K=1 | 62 | 66 | 5.04 | 4.97 | 1.01; 44% | 4.91 | 1.03; 10% |
| waves K=2 | 73 | 81 | 4.28 | 3.97 | 1.08; 22% | 3.61 | 1.19; 14% |
| waves K=3 | 83 | 94 | 2.86 | 3.32 | 0.86; 80% | 3.11 | 0.92; 67% |
| waves K=4 | 88 | 106 | 2.27 | 3.20 | 0.71; 97% | 3.03 | 0.75; 93% |
| waves K=4.25 region share=0.6 | 90 | 108 | 1.97 | 3.12 | 0.63; 100% | 3.01 | 0.65; 99% |
| waves K=6 | 106 | 129 | 1.68 | 3.02 | 0.56; 100% | 3.01 | 0.56; 100% |
| waves K=6.25 region share=0.6 | 92 | 126 | 1.71 | 3.10 | 0.55; 99% | 3.01 | 0.57; 99% |
| waves K=8.25 region share=0.6 | 114 | 149 | 1.32 | 3.01 | 0.44; 100% | 3.01 | 0.44; 100% |

family calibrated (150 of 150 teams: those in which the slowed rival connects at every speed)

| method | mean staleness | peak | deviation (mHz) | rival slowed to the same mean staleness: deviation | ratio; waves gentler in | rival slowed to the same peak: deviation | ratio; waves gentler in |
|---|---|---|---|---|---|---|---|
| max repaired, slowed to 1 | 61 | 63 | 5.09 |  |  |  |  |
| max repaired, slowed to 0.9 | 67 | 70 | 4.10 |  |  |  |  |
| max repaired, slowed to 0.8 | 76 | 79 | 3.47 |  |  |  |  |
| max repaired, slowed to 0.7 | 86 | 91 | 3.22 |  |  |  |  |
| max repaired, slowed to 0.6 | 101 | 106 | 3.38 |  |  |  |  |
| max repaired, slowed to 0.5 | 121 | 127 | 3.88 |  |  |  |  |
| waves K=1 reserve=0.05 | 63 | 66 | 4.92 | 4.74 | 1.04; 65% | 4.67 | 1.05; 13% |
| waves K=1 | 60 | 63 | 5.54 | 5.02 | 1.10; 29% | 4.98 | 1.11; 3% |
| waves K=2 | 72 | 80 | 4.58 | 3.98 | 1.15; 17% | 3.67 | 1.25; 12% |
| waves K=3 | 80 | 92 | 3.18 | 3.45 | 0.92; 70% | 3.21 | 0.99; 50% |
| waves K=4 | 82 | 101 | 2.56 | 3.29 | 0.78; 90% | 3.09 | 0.83; 79% |
| waves K=4.25 region share=0.6 | 86 | 104 | 2.15 | 3.21 | 0.67; 98% | 3.08 | 0.70; 97% |
| waves K=6 | 101 | 125 | 1.90 | 3.07 | 0.62; 98% | 3.04 | 0.62; 98% |
| waves K=6.25 region share=0.6 | 88 | 121 | 1.84 | 3.18 | 0.58; 99% | 3.04 | 0.61; 99% |
| waves K=8.25 region share=0.6 | 109 | 143 | 1.43 | 3.05 | 0.47; 100% | 3.03 | 0.47; 100% |

<!-- end -->

### versus-role

Direct comparison of leaderless waves (with launch bit, noise-free) against role-based accommodation on identical teams, using one fixed setting per row. Discussed in [`PROTOCOL.md`, §6](PROTOCOL.md#6-staleness-vs-deviation-against-a-slowed-common-speed).

<!-- table versus-role -->

| online waves | fresher (mean) and less deviation than role-based: teams in which role-based connects | all runs the IROS paper would keep, staleness as plotted | mean staleness | deviation (mHz) |
|---|---|---|---|---|
| K=4 | 46% of 125 | 28% of 278 | 83 | 2.55 |
| K=5, regions, 3% reserve | 74% of 125 | 49% of 278 | 91 | 2.15 |
| K=6, regions, 3% reserve | 83% of 125 | 60% of 278 | 92 | 1.91 |
| K=8.25, regions, 3% reserve | 97% of 125 | 60% of 278 | 112 | 1.41 |

<!-- end -->

### noise

Speed-noise sweep (standard deviation as a fraction of nominal speed, correlated over 5 minutes; 100 teams per cell, evaluated from minutes 4,000 to 7,000). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#speed-noise).

Without phase memory (an internal phase schedule), robots running max-consensus permanently lose their neighbours under even minimal speed noise.

<!-- table noise -->

family random: median mean staleness / 95th percentile of peak staleness, over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]

| method | 0% | 2% | 5% | 10% | 20% | deviation (mHz) at 5% |
|---|---|---|---|---|---|---|
| average-consensus | 94 / 117 [40; 25] | 96 / 194 [34; 22] | 102 / 354 [44; 33] | 115 / 450 [40; 18] | 162 / 500 [42; 23] | 2.92 |
| max-consensus | 61 / 75 [2; 2] | 62 / 75 [24; 21] | 61 / 73 [39; 32] | - [100; 92] | - [95; 16] | 5.18 |
| max repaired | 62 / 73 [1; 0] | 62 / 74 [1; 1] | 63 / 74 [1; 1] | 63 / 99 [2; 1] | - [99; 55] | 4.99 |
| max repaired, 10% reserve | 69 / 81 [1; 0] | 69 / 82 | 70 / 82 [1; 1] | 70 / 96 | - [99; 28] | 4.05 |
| max repaired, trim used up | 62 / 73 | 62 / 73 | 62 / 74 [1; 1] | 63 / 93 [6; 5] | - [97; 24] | 5.02 |
| max repaired, trim used up, 20% reserve | 78 / 91 | 78 / 92 [1; 0] | 78 / 92 [1; 1] | 78 / 100 [3; 2] | 99 / 254 [10; 2] | 3.46 |
| waves | 89 / 117 | 89 / 117 | 91 / 169 | 114 / 321 | 191 / 485 [4; 0] | 2.69 |
| waves, 5% reserve | 93 / 124 | 93 / 124 | 93 / 136 | 103 / 247 | 168 / 410 | 2.20 |
| waves, 15% reserve | 104 / 138 | 104 / 139 | 104 / 138 | 104 / 163 | 127 / 301 | 2.04 |
| waves K=6, regions, 3% reserve | 93 / 142 | 93 / 141 | 95 / 212 | 117 / 284 | 204 / 488 | 1.96 |
| K=1 (one common speed), 5% reserve | 65 / 78 | 65 / 78 | 66 / 79 | 76 / 291 [1; 0] | 197 / 580 [33; 0] | 4.53 |
| max-consensus, no phase memory | 61 / 75 [2; 2] | - [100; 100] | - [100; 100] | - [100; 100] | - [100; 100] | - |
| max with trim only, no phase memory | 60 / 71 [2; 2] | 61 / 74 [2; 1] | 77 / 451 [7; 0] | - [100; 82] | - [100; 99] | 5.03 |

family calibrated: median mean staleness / 95th percentile of peak staleness, over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]

| method | 0% | 2% | 5% | 10% | 20% | deviation (mHz) at 5% |
|---|---|---|---|---|---|---|
| average-consensus | 91 / 119 [34; 18] | 92 / 196 [35; 20] | 95 / 287 [43; 27] | 108 / 429 [44; 17] | 159 / 512 [59; 28] | 3.01 |
| max-consensus | 59 / 72 [36; 36] | 60 / 162 [39; 38] | 64 / 280 [48; 43] | 126 / 491 [71; 68] | 204 / 578 [77; 15] | 5.56 |
| role-based | 156 / 252 [64; 64] | 160 / 310 [57; 56] | 160 / 372 [55; 54] | 172 / 420 [50; 46] | 228 / 564 [66; 32] | 2.52 |
| max repaired | 61 / 72 | 61 / 73 | 61 / 73 [1; 1] | 62 / 93 | - [99; 41] | 5.03 |
| max repaired, 10% reserve | 67 / 80 | 67 / 81 | 68 / 81 | 68 / 94 [2; 2] | - [100; 25] | 4.06 |
| max repaired, trim used up | 61 / 72 | 61 / 73 | 61 / 73 | 61 / 97 [3; 1] | - [81; 25] | 5.05 |
| max repaired, trim used up, 20% reserve | 76 / 90 | 76 / 91 | 76 / 91 [1; 0] | 76 / 97 | 100 / 365 [25; 4] | 3.45 |
| waves | 82 / 104 | 81 / 104 | 84 / 147 | 107 / 278 | 174 / 455 | 2.96 |
| waves, 5% reserve | 88 / 109 | 90 / 109 | 87 / 109 | 96 / 199 | 149 / 337 | 2.45 |
| waves, 15% reserve | 100 / 122 | 100 / 122 | 100 / 122 | 100 / 168 | 121 / 274 | 2.14 |
| waves K=6, regions, 3% reserve | 88 / 124 | 88 / 124 | 90 / 190 | 111 / 264 | 186 / 416 | 2.07 |
| K=1 (one common speed), 5% reserve | 63 / 67 | 63 / 67 | 63 / 68 | 71 / 269 [1; 0] | 160 / 560 [14; 0] | 4.94 |

waves (5% reserve) minus repaired max-consensus on the same teams, with bootstrapped 95% intervals

| family, noise | median of the difference in mean staleness (min) | mean difference in deviation (mHz) |
|---|---|---|
| random, 0% (99 teams) | +30.7 [27.3, 32.1] | -2.93 [-3.08, -2.78] |
| random, 2% (99 teams) | +30.5 [27.2, 31.5] | -2.88 [-3.03, -2.73] |
| random, 5% (99 teams) | +30.2 [27.4, 31.6] | -2.79 [-2.95, -2.65] |
| random, 10% (98 teams) | +39.6 [37.5, 41.5] | -2.57 [-2.73, -2.42] |
| random, 20% | rival above 600 min at some time in 99 of 100 |  |
| calibrated, 0% (100 teams) | +25.5 [24.5, 28.0] | -2.71 [-2.89, -2.54] |
| calibrated, 2% (100 teams) | +25.5 [24.3, 27.7] | -2.66 [-2.84, -2.49] |
| calibrated, 5% (99 teams) | +25.2 [24.3, 27.2] | -2.58 [-2.75, -2.41] |
| calibrated, 10% (100 teams) | +33.3 [31.8, 35.3] | -2.33 [-2.50, -2.15] |
| calibrated, 20% | rival above 600 min at some time in 99 of 100 |  |

<!-- end -->

### recovery

Recovery after disturbing one interior robot at minute 3,000 (2% speed noise, 100 teams). A team is considered *back* once staleness stays within 15% of its pre-fault peak. Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#halts-absences-and-late-joins).

- Waves exhibit a shorter 95th-percentile recovery tail than plain repaired max-consensus, though in one case (`lost 300 min, returns blank`, `calibrated`) a longer tail than repaired max-consensus with 10% reserve (369 vs. 283 minutes).
- *Lost for good:* In 5 to 14 of 100 wave teams ($K = 4$ and $K = 6$), one severed half experiences a temporary staleness spike while transitioning to its own timetable.

<!-- table recovery -->

family random: teams back / teams in working order before; median / 95th percentile of the minutes needed

| event | max-consensus | max repaired | max repaired, trim used up | max repaired, 10% reserve | waves | waves, 5% reserve | waves K=6, regions, 3% reserve | K=1 (one common speed), 5% reserve |
|---|---|---|---|---|---|---|---|---|
| halt 5 min | 69/74; 73 / 198 | 99/99; 74 / 89 | 99/99; 72 / 86 | 100/100; 82 / 100 | 100/100; 66 / 110 | 100/100; 74 / 122 | 100/100; 0 / 129 | 100/100; 70 / 104 |
| halt 20 min | 69/74; 75 / 198 | 99/99; 78 / 96 | 99/99; 78 / 93 | 100/100; 93 / 287 | 100/100; 100 / 127 | 100/100; 106 / 136 | 100/100; 100 / 148 | 100/100; 82 / 101 |
| half speed 60 min | 65/74; 121 / 204 | 99/99; 138 / 446 | 99/99; 124 / 149 | 99/100; 126 / 485 | 100/100; 138 / 164 | 100/100; 139 / 168 | 100/100; 150 / 188 | 100/100; 116 / 145 |
| lost for good | 72/74; 0 / 0 | 99/99; 0 / 0 | 99/99; 0 / 0 | 100/100; 0 / 0 | 100/100; 0 / 28 | 100/100; 0 / 616 | 100/100; 0 / 886 | 100/100; 0 / 0 |
| lost 300 min, returns with memory | 54/74; 66 / 246 | 99/99; 61 / 1222 | 99/99; 59 / 115 | 100/100; 66 / 707 | 100/100; 78 / 105 | 100/100; 78 / 108 | 100/100; 88 / 118 | 100/100; 190 / 914 |
| lost 300 min, returns blank | 35/74; 60 / 97 | 96/99; 62 / 676 | 96/99; 64 / 172 | 95/100; 72 / 495 | 100/100; 98 / 352 | 100/100; 93 / 201 | 100/100; 110 / 179 | 100/100; 184 / 631 |
| joins late | 81/81; 168 / 2148 | 99/99; 135 / 959 | 99/99; 124 / 648 | 99/99; 135 / 613 | 100/100; 297 / 417 | 100/100; 266 / 475 | 100/100; 356 / 545 | 100/100; 194 / 633 |

family calibrated: teams back / teams in working order before; median / 95th percentile of the minutes needed

| event | max-consensus | max repaired | max repaired, trim used up | max repaired, 10% reserve | role-based | waves | waves, 5% reserve | waves K=6, regions, 3% reserve | K=1 (one common speed), 5% reserve |
|---|---|---|---|---|---|---|---|---|---|
| halt 5 min | 52/60; 73 / 2535 | 99/99; 72 / 189 | 100/100; 71 / 84 | 99/99; 83 / 115 | 41/42; 0 / 0 | 100/100; 63 / 111 | 100/100; 75 / 115 | 100/100; 0 / 122 | 100/100; 64 / 80 |
| halt 20 min | 52/60; 74 / 2535 | 99/99; 76 / 220 | 100/100; 74 / 95 | 99/99; 87 / 293 | 41/42; 0 / 187 | 100/100; 94 / 119 | 100/100; 96 / 122 | 100/100; 108 / 147 | 100/100; 76 / 92 |
| half speed 60 min | 52/60; 114 / 2535 | 98/99; 132 / 425 | 100/100; 116 / 139 | 99/99; 130 / 452 | 39/42; 110 / 261 | 99/100; 135 / 161 | 100/100; 132 / 166 | 100/100; 146 / 172 | 100/100; 110 / 132 |
| lost for good | 58/60; 0 / 0 | 99/99; 0 / 0 | 100/100; 0 / 0 | 99/99; 0 / 0 | not run | 100/100; 0 / 554 | 100/100; 0 / 533 | 100/100; 0 / 846 | 100/100; 0 / 0 |
| lost 300 min, returns with memory | 55/60; 59 / 2157 | 98/99; 59 / 1442 | 99/100; 57 / 152 | 98/99; 64 / 290 | 41/42; 131 / 214 | 99/100; 73 / 100 | 100/100; 71 / 100 | 100/100; 82 / 116 | 100/100; 190 / 530 |
| lost 300 min, returns blank | 47/60; 62 / 2335 | 95/99; 60 / 829 | 97/100; 65 / 200 | 95/99; 69 / 283 | 22/42; 189 / 371 | 100/100; 95 / 369 | 100/100; 91 / 179 | 100/100; 110 / 199 | 100/100; 204 / 747 |
| joins late | 58/58; 156 / 1895 | 100/100; 126 / 604 | 100/100; 136 / 630 | 99/99; 121 / 545 | 45/45; 184 / 1867 | 100/100; 234 / 406 | 100/100; 222 / 443 | 100/100; 358 / 504 | 100/100; 212 / 810 |

<!-- end -->

### lossy

Packet-loss and phase-measurement-error sweep (whole meetings dropped, one-sided reception, and self-phase error, all with 2% speed noise; 100 `random` teams per cell, minutes 4,000 to 7,000). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#lost-meetings).

Note: The 95th-percentile peak staleness for repaired max-consensus at 40% dropped meetings is not yet fully reconciled—three independent implementations produced three different values.

<!-- table lossy -->

median mean staleness / 95th percentile of peak staleness, over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]

| fault | size | max repaired | waves, 5% reserve | waves K=6, regions, 3% reserve |
|---|---|---|---|---|
| whole meetings lost | 0 | 62 / 74 [1; 1] | 93 / 124 | 93 / 141 |
| whole meetings lost | 0.05 | 71 / 134 | 120 / 261 | 133 / 332 |
| whole meetings lost | 0.1 | 80 / 152 | 140 / 320 | 169 / 404 |
| whole meetings lost | 0.2 | 100 / 201 | 180 / 393 | 225 / 504 |
| whole meetings lost | 0.4 | 161 / 342 [7; 5] | 280 / 566 [7; 0] | 335 / 584 [38; 0] |
| meetings in which only one side hears | 0.1 | 71 / 134 | 120 / 279 | 136 / 327 |
| meetings in which only one side hears | 0.2 | 80 / 156 [1; 1] | 144 / 342 | 171 / 400 |
| meetings in which only one side hears | 0.4 | 102 / 208 [2; 1] | 191 / 419 | 232 / 528 |
| error of own phase, sd in laps | 0.005 | 62 / 74 [1; 1] | 93 / 123 | 93 / 142 |
| error of own phase, sd in laps | 0.01 | 62 / 74 | 93 / 124 | 93 / 145 |
| error of own phase, sd in laps | 0.02 | 63 / 75 [1; 0] | 93 / 124 | 107 / 266 |
| error of own phase, sd in laps | 0.04 | 65 / 533 [21; 3] | 94 / 175 | 196 / 436 |

<!-- end -->

### patience

Neighbour-timeout policy study (2% speed noise, $K = 4$ and 5% reserve unless noted, minutes 4,000 to 7,000, evaluated on held-out test teams). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#lost-meetings).

- Allowing a second-chance retry after every single miss leaves fewer teams above 600 minutes than retrying after two consecutive misses (31/600 vs. 50/600 at 40% loss), at the expense of higher speed deviation.
- The 200 `calibrated` teams show the same pattern as the 600 `random` teams.
- At $K = 6$ with regions and 3% reserve, 242 of 600 teams cross 600 minutes at 40% loss, compared with 279 of 600 at 5% reserve.
- False neighbour drops occur most easily on shared meetings that carry both wave directions: 16 consecutive missed appointments correspond to only 8 consecutive lost meetings (probability $0.4^8 \approx 7\times 10^{-4}$ under independent losses without retries).
- **Alternatives tested and omitted** (on 60 training teams at 40% loss): an adaptive timeout based on measured link loss rate, retaining old appointments with an already-dropped neighbour, and pausing the entire wave for one lap after a lost meeting. The first two yielded negligible benefit; the third increased staleness.

<!-- table patience -->

mean staleness; deviation (mHz) over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]; live neighbours given up, per run

| rule | 20% lost (200 teams) | given up | 40% lost (600 teams) | given up | 40% lost, calibrated (200 teams) | given up |
|---|---|---|---|---|---|---|
| 3 periods, no second chance | 199; 2.22 [2; 0] | 3.22 | 309; 2.69 [463; 1] | 34.59 | 304; 3.16 [146; 0] | 38.81 |
| 6 periods, no second chance | 198; 2.16 [0; 0] | 0.21 | 312; 2.28 [210; 0] | 2.08 | 303; 2.57 [38; 0] | 2.06 |
| 8 periods, no second chance | 199; 2.16 [0; 0] | 0.12 | 313; 2.28 [224; 0] | 0.76 | 300; 2.56 [47; 0] | 0.85 |
| 16 periods, no second chance | 198; 2.16 [0; 0] | 0.03 | 311; 2.28 [217; 0] | 0.09 | 302; 2.56 [38; 0] | 0.13 |
| 8 periods, second chance after every miss | 178; 2.43 [0; 0] | 0.09 | 270; 2.79 [31; 0] | 0.73 | 253; 3.36 [4; 0] | 0.69 |
| 8 periods, second chance after two misses in a row (the rule) | 188; 2.28 [0; 0] | 0.16 | 284; 2.56 [50; 0] | 0.96 | 266; 3.03 [6; 0] | 0.70 |
| the rule, K = 3 | 164; 2.71 [0; 0] | 0.41 | 252; 3.03 [40; 1] | 2.44 | 247; 3.59 [5; 0] | 2.79 |
| the rule, K = 6 | 237; 1.71 [5; 0] | 0.01 | 340; 1.93 [279; 0] | 0.11 | 330; 2.19 [63; 0] | 0.12 |
| the rule, K = 6, regions, 3% reserve | 228; 1.94 [5; 0] | 0.03 | 333; 2.19 [242; 0] | 0.16 | 326; 2.41 [63; 0] | 0.14 |
| max repaired | 102; 4.82 [3; 3] | - | 163; 4.84 [34; 17] | - | 158; 5.06 [13; 8] | - |
| max repaired, slowed to 0.7 | 145; 3.11 [5; 5] | - | 232; 3.14 [38; 25] | - | 225; 3.25 [13; 8] | - |
| max repaired, slowed to 0.6 | 170; 3.22 [6; 4] | - | 269; 3.28 [50; 27] | - | 264; 3.35 [16; 6] | - |

one robot dies: until its last neighbour has given it up

| rule | meetings lost | minutes: median / worst | periods of the timetable: median / worst | never | deviation (mHz) in the 1000 min before / the 600 min after |
|---|---|---|---|---|---|
| 3 periods, no second chance | 0% | 144 / 214 | 2.9 / 3.4 | 0 | 2.09 / 2.14 |
| 3 periods, no second chance | 20% | 142 / 209 | 2.8 / 3.4 | 0 | 2.23 / 2.32 |
| 6 periods, no second chance | 0% | 294 / 434 | 5.9 / 6.6 | 0 | 2.09 / 2.19 |
| 6 periods, no second chance | 20% | 291 / 425 | 5.9 / 6.5 | 0 | 2.17 / 2.31 |
| 8 periods, no second chance | 0% | 392 / 583 | 8.0 / 8.6 | 0 | 2.09 / 2.19 |
| 8 periods, no second chance | 20% | 392 / 569 | 7.9 / 8.6 | 0 | 2.17 / 2.27 |
| 16 periods, no second chance | 0% | 793 / 1191 | 16.1 / 16.8 | 0 | 2.09 / 1.94 |
| 16 periods, no second chance | 20% | 791 / 1149 | 16.1 / 16.8 | 0 | 2.17 / 2.00 |
| 8 periods, second chance after every miss | 0% | 392 / 583 | 8.0 / 8.6 | 0 | 2.09 / 2.29 |
| 8 periods, second chance after every miss | 20% | 390 / 605 | 7.9 / 8.5 | 0 | 2.43 / 2.55 |
| 8 periods, second chance after two misses in a row (the rule) | 0% | 392 / 583 | 8.0 / 8.6 | 0 | 2.09 / 2.29 |
| 8 periods, second chance after two misses in a row (the rule) | 20% | 391 / 605 | 7.9 / 8.4 | 0 | 2.28 / 2.44 |
| the rule, K = 3 | 0% | 297 / 448 | 8.0 / 8.8 | 0 | 2.50 / 2.44 |
| the rule, K = 3 | 20% | 295 / 451 | 8.0 / 8.4 | 0 | 2.71 / 2.63 |
| the rule, K = 6 | 0% | 589 / 883 | 7.9 / 8.4 | 0 | 1.57 / 1.65 |
| the rule, K = 6 | 20% | 587 / 902 | 7.9 / 8.3 | 0 | 1.70 / 1.75 |
| the rule, K = 6, regions, 3% reserve | 0% | 573 / 846 | 7.9 / 8.3 | 0 | 1.81 / 1.89 |
| the rule, K = 6, regions, 3% reserve | 20% | 573 / 869 | 7.9 / 8.3 | 0 | 1.93 / 1.98 |

<!-- end -->

### trouble

Trade-off of neighbour patience when one robot permanently slows down or fails at minute 4,000 (2% speed noise, lossless radio). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#permanent-robot-failures-and-speed-degradation).

- A robot slowed to $0.7\times$ nominal speed shows the same pattern as half speed, on a smaller scale.
- The rows labelled "all know of the slow robot from the start" include fewer teams because starting at the slow robot's rate delays convergence (at half speed, 92 of 600 teams had not yet settled by minute 4,000).
- On rings and cyclic graphs after a robot failure, 3-period patience drops the dead robot sooner in the median, though the last neighbour can still take 18–19 periods. Following such a failure, the early-ending trim disconnects more teams than the plain trim (the trim-free rule was not tested here).
- In the first 600 minutes after a failure on chains, 8-period patience increases wave speed deviation by 5–7% relative to 3-period patience (see the second block of [`patience`](#patience)).

<!-- table trouble -->

a robot that is too slow from t = 4000 on; the last 2000 of 10000 min, teams in working order before the event

| event | rule | teams above 600 min at some time | for at least half of the time | mean staleness, teams that never pass 600 min | deviation (mHz), same teams, all robots |
|---|---|---|---|---|---|
| one robot at half speed for good, chain | 3 periods, no second chance | 94 of 600 | 0 | 227 | 3.11 |
| one robot at half speed for good, chain | 8 periods, no second chance | 280 of 600 | 1 | 200 | 2.30 |
| one robot at half speed for good, chain | 8 periods, second chance after two misses in a row (the rule) | 187 of 600 | 0 | 193 | 2.44 |
| one robot at half speed for good, chain | 8 periods, second chance after two misses in a row (the rule), self-test | 0 of 600 | 0 | 143 | 1.57 |
| one robot at half speed for good, chain | max repaired | 527 of 594 | 92 | 226 | 4.53 |
| one robot at half speed for good, chain | max repaired, slowed to 0.7 | 435 of 593 | 111 | 213 | 3.32 |
| one robot at half speed for good, chain | max repaired, trim used up | 0 of 595 | 0 | 125 | 4.83 |
| one robot at half speed for good, chain | max repaired, trim used up, slowed to 0.7 | 0 of 590 | 0 | 180 | 3.32 |
| one robot at half speed for good, chain | max repaired, trim used up, all know of the slow robot from the start | 0 of 508 | 0 | 121 | 3.58 |
| one robot at 0.7 of its speed for good, chain | 3 periods, no second chance | 7 of 600 | 0 | 166 | 2.48 |
| one robot at 0.7 of its speed for good, chain | 8 periods, no second chance | 27 of 600 | 0 | 166 | 2.27 |
| one robot at 0.7 of its speed for good, chain | 8 periods, second chance after two misses in a row (the rule) | 7 of 600 | 0 | 153 | 2.32 |
| one robot at 0.7 of its speed for good, chain | 8 periods, second chance after two misses in a row (the rule), self-test | 0 of 600 | 0 | 116 | 1.86 |
| one robot at 0.7 of its speed for good, chain | max repaired | 1 of 594 | 0 | 92 | 4.63 |
| one robot at 0.7 of its speed for good, chain | max repaired, slowed to 0.7 | 14 of 593 | 0 | 144 | 3.18 |
| one robot at 0.7 of its speed for good, chain | max repaired, trim used up | 0 of 595 | 0 | 78 | 4.78 |
| one robot at 0.7 of its speed for good, chain | max repaired, trim used up, slowed to 0.7 | 0 of 590 | 0 | 110 | 3.17 |
| one robot at 0.7 of its speed for good, chain | max repaired, trim used up, all know of the slow robot from the start | 0 of 577 | 0 | 87 | 3.13 |

a robot that dies at t = 4000: until its last neighbour has given it up, and the peak staleness of the others from then to t = 10000

| event | rule | let go after (min): median / worst | in periods: median / worst; teams above 9.4 | peak staleness (min): median / p95 / worst | teams above 600 min at some time | in the last 2000 min | for at least half of these |
|---|---|---|---|---|---|---|---|
| one robot dies, tree | 3 periods, no second chance | 144 / 192 | 2.9 / 3.4; 0 | 96 / 130 / 157 | 0 of 200 | 0 | 0 |
| one robot dies, tree | 8 periods, no second chance | 394 / 501 | 8.0 / 8.4; 0 | 97 / 129 / 157 | 0 of 200 | 0 | 0 |
| one robot dies, tree | 8 periods, second chance after two misses in a row (the rule) | 394 / 501 | 8.0 / 8.4; 0 | 97 / 130 / 157 | 0 of 200 | 0 | 0 |
| one robot dies, tree | max repaired | - | - | 44 / 61 / 70 | 0 of 197 | 0 | 0 |
| one robot dies, tree | max repaired, slowed to 0.7 | - | - | 63 / 87 / 100 | 0 of 194 | 0 | 0 |
| one robot dies, tree | max repaired, trim used up | - | - | 44 / 61 / 70 | 0 of 196 | 0 | 0 |
| one robot dies, tree | max repaired, trim used up, slowed to 0.7 | - | - | 63 / 87 / 100 | 0 of 195 | 0 | 0 |
| one robot dies, ring | 3 periods, no second chance | 147 / 907 | 3.0 / 18.3; 23 | 199 / 388 / 602 | 1 of 200 | 0 | 0 |
| one robot dies, ring | 8 periods, no second chance | 399 / 1373 | 8.0 / 26.0; 40 | 218 / 552 / 695 | 5 of 200 | 0 | 0 |
| one robot dies, ring | 8 periods, second chance after two misses in a row (the rule) | 399 / 1376 | 8.0 / 28.2; 40 | 229 / 579 / 666 | 7 of 200 | 0 | 0 |
| one robot dies, ring | max repaired | - | - | 70 / 6049 / 6066 | 59 of 200 | 31 | 27 |
| one robot dies, ring | max repaired, slowed to 0.7 | - | - | 100 / 6076 / 6100 | 60 of 199 | 38 | 36 |
| one robot dies, ring | max repaired, trim used up | - | - | 71 / 6053 / 6069 | 79 of 200 | 61 | 58 |
| one robot dies, ring | max repaired, trim used up, slowed to 0.7 | - | - | 102 / 6081 / 6111 | 82 of 199 | 76 | 74 |
| one robot dies, loops | 3 periods, no second chance | 150 / 952 | 3.0 / 19.1; 25 | 104 / 279 / 832 | 1 of 200 | 0 | 0 |
| one robot dies, loops | 8 periods, no second chance | 408 / 1691 | 8.1 / 34.0; 66 | 104 / 465 / 990 | 2 of 200 | 0 | 0 |
| one robot dies, loops | 8 periods, second chance after two misses in a row (the rule) | 408 / 1670 | 8.1 / 33.5; 66 | 102 / 418 / 1042 | 3 of 200 | 0 | 0 |
| one robot dies, loops | max repaired | - | - | 49 / 4117 / 6051 | 27 of 193 | 11 | 8 |
| one robot dies, loops | max repaired, slowed to 0.7 | - | - | 69 / 6039 / 6085 | 37 of 192 | 17 | 16 |
| one robot dies, loops | max repaired, trim used up | - | - | 48 / 6028 / 6055 | 31 of 196 | 14 | 12 |
| one robot dies, loops | max repaired, trim used up, slowed to 0.7 | - | - | 69 / 6045 / 6069 | 38 of 197 | 22 | 20 |

<!-- end -->

### clocks

Effect of mismatched local clock rates on leaderless waves (100 `random` teams, minutes 4,000 to 7,000). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#clock-drift-and-changing-preferred-speeds).

<!-- table clocks -->

| clock rate error up to | mean staleness | median peak | worst peak | deviation (mHz) |
|---|---|---|---|---|
| 0 | 89 | 106 | 128 | 2.29 |
| 1e-05 | 89 | 106 | 128 | 2.29 |
| 0.0001 | 89 | 106 | 128 | 2.32 |
| 0.001 | 89 | 106 | 128 | 2.41 |
| 0.003 | 89 | 107 | 129 | 2.46 |
| 0.01 | 89 | 107 | 129 | 2.49 |
| 0.02 | 89 | 109 | 662 | 2.54 |
| 0.03 | 112 | 221 | 1582 | 2.72 |

<!-- end -->

### changing-speeds

Dynamic preferred speeds: one robot changes its preferred speed every 100 minutes (55 times across 100 teams, measured from minutes 1,500 to 6,000). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#clock-drift-and-changing-preferred-speeds).

Re-planning the wave schedule at every change keeps robots closer to their preferred speeds, at the cost of higher transient peaks.

<!-- table changing-speeds -->

| method | mean staleness | peak: median / p95 | deviation (mHz) | timetables issued one after the other |
|---|---|---|---|---|
| average-consensus | 486 | 1116 / 1465 | 2.68 | 0.0 |
| max-consensus | 62 | 67 / 1573 | 5.96 | 0.0 |
| max repaired | 62 | 65 / 73 | 5.61 | 0.0 |
| waves | 89 | 106 / 117 | 3.08 | 1.8 |
| waves, re-timed when speeds change | 93 | 155 / 185 | 2.87 | 35.9 |

<!-- end -->

### trees-and-loops

Trees, rings, and cyclic graphs with lossless communication (contacts at random phases, speed limits varying up to the factor shown where `x1` means identical limits, 2% noise, minutes 4,500 to 7,000). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#trees-rings-and-cyclic-graphs-lossless-radio).

<!-- table trees-and-loops -->

| graph, n, limits | method | never informed / above 600 min at some time / for at least half of it | full information: median / p95 | mean staleness | peak: median / p95 | deviation (mHz) |
|---|---|---|---|---|---|---|
| tree 11, one direction, x1 | max-consensus | 6 / 20 / 15 of 100 | 215 / never | 48 | 53 / 6999 | 5.34 |
| tree 11, one direction, x1 | max repaired | 1 / 2 / 1 of 100 | 212 / 1662 | 46 | 52 / 75 | 4.99 |
| tree 11, one direction, x1 | max repaired, trim used up, 20% reserve | 1 / 2 / 1 of 100 | 244 / 2711 | 58 | 65 / 93 | 3.45 |
| tree 11, one direction, x1 | max repaired, no trim | 1 / 4 / 2 of 100 | 241 / 2148 | 55 | 95 / 482 | 5.03 |
| tree 11, one direction, x1 | waves, 5% reserve | 0 / 0 / 0 of 100 | 196 / 327 | 75 | 98 / 121 | 2.29 |
| tree 11, one direction, x1 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 199 / 333 | 73 | 96 / 116 | 2.27 |
| tree 11, mixed directions, x1 | max-consensus | 12 / 38 / 33 of 100 | 503 / never | 51 | 57 / 6999 | 5.34 |
| tree 11, mixed directions, x1 | max repaired | 5 / 11 / 8 of 100 | 538 / never | 46 | 53 / 6947 | 4.99 |
| tree 11, mixed directions, x1 | max repaired, trim used up, 20% reserve | 33 / 48 / 44 of 100 | 940 / never | 71 | 78 / 6999 | 3.45 |
| tree 11, mixed directions, x1 | max repaired, no trim | 2 / 11 / 5 of 100 | 504 / 4669 | 81 | 190 / 4606 | 5.02 |
| tree 11, mixed directions, x1 | waves, 5% reserve | 0 / 0 / 0 of 100 | 415 / 815 | 74 | 98 / 117 | 2.29 |
| tree 11, mixed directions, x1 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 384 / 848 | 88 | 110 / 134 | 2.16 |
| tree 11, one direction, x1.6 | max-consensus | 3 / 90 / 60 of 100 | 539 / 6405 | 775 | 1363 / 5504 | 3.17 |
| tree 11, one direction, x1.6 | max repaired | 2 / 3 / 2 of 100 | 223 / 1416 | 66 | 74 / 105 | 3.20 |
| tree 11, one direction, x1.6 | max repaired, trim used up, 20% reserve | 6 / 7 / 7 of 100 | 267 / never | 83 | 93 / 6999 | 3.46 |
| tree 11, one direction, x1.6 | max repaired, no trim | 5 / 15 / 11 of 100 | 269 / never | 74 | 107 / 6898 | 3.20 |
| tree 11, one direction, x1.6 | waves, 5% reserve | 0 / 0 / 0 of 100 | 224 / 401 | 98 | 134 / 165 | 1.85 |
| tree 11, one direction, x1.6 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 221 / 454 | 92 | 130 / 159 | 1.78 |
| tree 11, mixed directions, x1.6 | max-consensus | 4 / 100 / 94 of 100 | 1166 / 5935 | 1246 | 1928 / 6370 | 3.16 |
| tree 11, mixed directions, x1.6 | max repaired | 6 / 10 / 10 of 100 | 693 / never | 65 | 74 / 6999 | 3.20 |
| tree 11, mixed directions, x1.6 | max repaired, trim used up, 20% reserve | 34 / 47 / 45 of 100 | 1106 / never | 107 | 118 / 6999 | 3.46 |
| tree 11, mixed directions, x1.6 | max repaired, no trim | 2 / 16 / 11 of 100 | 590 / 1885 | 98 | 200 / 4696 | 3.20 |
| tree 11, mixed directions, x1.6 | waves, 5% reserve | 0 / 0 / 0 of 100 | 425 / 887 | 99 | 135 / 162 | 1.89 |
| tree 11, mixed directions, x1.6 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 413 / 902 | 117 | 154 / 192 | 1.73 |
| ring 11, one direction, x1 | max-consensus | 1 / 10 / 8 of 100 | 176 / 1223 | 63 | 70 / 6662 | 5.34 |
| ring 11, one direction, x1 | max repaired | 2 / 2 / 2 of 100 | 166 / 980 | 43 | 49 / 88 | 4.92 |
| ring 11, one direction, x1 | max repaired, trim used up, 20% reserve | 2 / 2 / 2 of 100 | 201 / 1208 | 77 | 83 / 109 | 3.45 |
| ring 11, one direction, x1 | max repaired, no trim | 1 / 3 / 2 of 100 | 168 / 1021 | 72 | 104 / 397 | 5.03 |
| ring 11, one direction, x1 | waves, 5% reserve | 0 / 0 / 0 of 100 | 158 / 266 | 82 | 113 / 136 | 2.00 |
| ring 11, one direction, x1 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 161 / 281 | 81 | 114 / 134 | 1.84 |
| loops 11, mixed directions, x1 | max-consensus | 12 / 33 / 27 of 100 | 353 / never | 49 | 55 / 6999 | 5.34 |
| loops 11, mixed directions, x1 | max repaired | 7 / 28 / 22 of 100 | 369 / never | 48 | 63 / 6999 | 4.96 |
| loops 11, mixed directions, x1 | max repaired, trim used up, 20% reserve | 29 / 56 / 50 of 100 | 684 / never | 1645 | 3991 / 6999 | 3.45 |
| loops 11, mixed directions, x1 | max repaired, no trim | 1 / 9 / 3 of 100 | 318 / 2853 | 77 | 178 / 871 | 5.03 |
| loops 11, mixed directions, x1 | waves, 5% reserve | 0 / 0 / 0 of 100 | 285 / 557 | 70 | 95 / 112 | 2.20 |
| loops 11, mixed directions, x1 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 100 | 294 / 773 | 81 | 107 / 139 | 2.10 |
| tree 25, mixed directions, x1.3 | max-consensus | 9 / 40 / 40 of 40 | 3309 / never | 3765 | 5174 / 6999 | 9.36 |
| tree 25, mixed directions, x1.3 | max repaired | 8 / 10 / 9 of 40 | 1346 / never | 110 | 119 / 6999 | 7.92 |
| tree 25, mixed directions, x1.3 | max repaired, trim used up, 20% reserve | 17 / 24 / 23 of 40 | 4246 / never | 3602 | 5703 / 6999 | 7.00 |
| tree 25, mixed directions, x1.3 | max repaired, no trim | 6 / 18 / 8 of 40 | 1314 / never | 234 | 442 / 6999 | 7.96 |
| tree 25, mixed directions, x1.3 | waves, 5% reserve | 0 / 0 / 0 of 40 | 538 / 1274 | 149 | 179 / 211 | 4.62 |
| tree 25, mixed directions, x1.3 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 40 | 596 / 1097 | 159 | 190 / 228 | 4.40 |
| loops 25, mixed directions, x1.3 | max-consensus | 3 / 40 / 40 of 40 | 1600 / never | 1605 | 2293 / 6999 | 9.36 |
| loops 25, mixed directions, x1.3 | max repaired | 4 / 25 / 21 of 40 | 1157 / never | 1552 | 3648 / 6999 | 7.86 |
| loops 25, mixed directions, x1.3 | max repaired, trim used up, 20% reserve | 16 / 24 / 22 of 40 | 4019 / never | 2622 | 5086 / 6999 | 7.00 |
| loops 25, mixed directions, x1.3 | max repaired, no trim | 7 / 14 / 8 of 40 | 775 / never | 212 | 454 / 6999 | 7.95 |
| loops 25, mixed directions, x1.3 | waves, 5% reserve | 0 / 0 / 0 of 40 | 434 / 1152 | 132 | 163 / 183 | 4.37 |
| loops 25, mixed directions, x1.3 | waves K=4.25, regions, 3% reserve | 0 / 0 / 0 of 40 | 434 / 964 | 136 | 170 / 207 | 4.14 |

<!-- end -->

### breaker

Randomized fuzzing with simultaneous graph topologies, settings, faults, and events, followed by 3,000 minutes to recover and 1,000 minutes of measurement. Discussed in [`PROTOCOL.md`, §8](PROTOCOL.md#8-adversarial-stress-testing).

<!-- table breaker -->

reliable meetings, 4000 cases

| cases | number | never healed (peak > n+2K+4 laps of the slowest robot) | peak > 1.25 x timetable | > 1.5 x | > 2 x |
|---|---|---|---|---|---|
| K >= 3, all | 2401 | 2 (seeds 61075, 61387) | 5.7% | 3.5% | 1.5% |
| K >= 3, reserve or no noise | 1494 | 1 (seeds 61387) | 2.6% | 2.0% | 1.3% |
| K >= 3, noise without reserve | 907 | 1 (seeds 61075) | 10.9% | 5.8% | 1.8% |
| K <= 2, all | 1599 | 74 | 22.0% | 16.0% | 11.1% |

lossy meetings, 3000 cases

| cases | number | never healed (peak > n+2K+4 laps of the slowest robot) | peak > 1.25 x timetable | > 1.5 x | > 2 x |
|---|---|---|---|---|---|
| K >= 3, no meeting lost, own phase wrong by 0-.005 laps | 186 | 0 | 5.9% | 2.7% | 0.5% |
| K >= 3, no meeting lost, own phase wrong by .02 laps | 117 | 0 | 43.6% | 23.9% | 3.4% |
| K >= 3, 5% of the meetings lost and / or 10% one-sided | 895 | 17 | 89.2% | 73.3% | 26.8% |
| K >= 3, 20% lost, 0 or 10% one-sided | 618 | 173 | 98.1% | 95.0% | 76.7% |
| K <= 2, all | 1184 | 188 | 84.4% | 75.8% | 48.4% |

<!-- end -->

### one-timetable

Convergence to a single shared timetable on 10-robot trees with mixed travel directions (the slowest discovery regime), no launch bit, 1% noise, and 5% reserve over 5,000 minutes. Note that $K = 1$ and $K = 2$ lie outside the supported wave range.

<!-- table one-timetable -->

| K | teams | full information: median | p95 | p99 | worst | never fully informed | not all on one timetable after 5000 min | peak above 250 min in the last 1000 min |
|---|---|---|---|---|---|---|---|---|
| 4 | 1000 | 369 | 843 | 1233 | 1810 | 0 | 0 | 0 |
| 3 | 1000 | 364 | 892 | 1389 | 3177 | 0 | 0 | 0 |
| 2 | 1000 | 390 | 1307 | 3321 | never | 5 | 7 | 8 |
| 1 | 1000 | 407 | 1390 | 2108 | never | 1 | 1 | 1 |

<!-- end -->

### replay

Independent verification by a separate phase-only replay script across 3 teams for each of 9 test regimes. Discussed in [`PROTOCOL.md`, §8](PROTOCOL.md#8-adversarial-stress-testing).

<!-- table replay -->

| runs | seed | peak staleness: simulator / replay | mean staleness | deviation (mHz) | fastest / upper limit | slowest / lower limit |
|---|---|---|---|---|---|---|
| chain | 0 | 104.65 / 104.85 | 86.19 / 86.14 | 2.360 / 2.359 | 1.000000 | 1.000 |
| chain | 1 | 107.70 / 107.70 | 81.18 / 81.20 | 2.023 / 2.023 | 1.000000 | 1.000 |
| chain | 2 | 120.25 / 120.95 | 100.69 / 100.68 | 2.194 / 2.194 | 1.000000 | 1.000 |
| chain, launch bit | 0 | 104.75 / 104.95 | 84.73 / 84.69 | 2.544 / 2.544 | 1.000000 | 1.000 |
| chain, launch bit | 1 | 107.15 / 107.70 | 81.09 / 81.14 | 1.922 / 1.925 | 1.000000 | 1.000 |
| chain, launch bit | 2 | 120.75 / 120.80 | 100.54 / 100.49 | 2.304 / 2.304 | 1.000000 | 1.000 |
| chain, regions | 0 | 110.70 / 111.30 | 93.82 / 93.84 | 1.962 / 1.964 | 1.000000 | 1.000 |
| chain, regions | 1 | 111.55 / 111.60 | 90.69 / 90.69 | 1.898 / 1.899 | 1.000000 | 1.000 |
| chain, regions | 2 | 124.90 / 125.10 | 107.94 / 107.93 | 1.654 / 1.654 | 1.000000 | 1.000 |
| chain, 10% noise | 0 | 216.55 / 216.75 | 116.83 / 116.81 | 2.453 / 2.452 | 1.000000 | 0.695 (speed errors may do this) |
| chain, 10% noise | 1 | 206.90 / 207.80 | 105.75 / 105.76 | 2.171 / 2.170 | 1.000000 | 0.647 (speed errors may do this) |
| chain, 10% noise | 2 | 183.95 / 184.50 | 117.97 / 117.96 | 2.187 / 2.193 | 1.000000 | 0.718 (speed errors may do this) |
| calibrated chain | 0 | 101.40 / 101.50 | 87.31 / 87.30 | 2.879 / 2.879 | 1.000000 | 1.000 |
| calibrated chain | 1 | 103.55 / 103.55 | 86.02 / 86.05 | 2.601 / 2.603 | 1.000000 | 1.000 |
| calibrated chain | 2 | 103.35 / 103.50 | 86.24 / 86.25 | 2.145 / 2.144 | 1.000000 | 1.000 |
| max repaired | 0 | 65.45 / 65.45 | 62.44 / 62.47 | 4.266 / 4.266 | 0.975688 | 1.816 |
| max repaired | 1 | 65.05 / 65.05 | 62.10 / 62.10 | 4.975 / 4.975 | 0.969525 | 1.772 |
| max repaired | 2 | 72.90 / 72.90 | 69.55 / 69.55 | 4.752 / 4.752 | 0.971011 | 1.787 |
| max repaired, 5% noise | 0 | 66.30 / 66.45 | 62.89 / 62.86 | 4.223 / 4.224 | 1.000000 | 1.694 (speed errors may do this) |
| max repaired, 5% noise | 1 | 66.15 / 66.30 | 62.43 / 62.48 | 4.917 / 4.916 | 1.000000 | 1.628 (speed errors may do this) |
| max repaired, 5% noise | 2 | 73.60 / 74.05 | 69.96 / 69.97 | 4.691 / 4.690 | 1.000000 | 1.669 (speed errors may do this) |
| tree | 0 | 110.70 / 111.35 | 80.14 / 80.12 | 1.570 / 1.568 | 1.000000 | 1.000 |
| tree | 1 | 109.50 / 109.85 | 85.84 / 85.90 | 1.476 / 1.477 | 1.000000 | 1.000 |
| tree | 2 | 143.10 / 143.45 | 108.93 / 108.94 | 1.618 / 1.618 | 1.000000 | 1.000 |
| loops | 0 | 111.70 / 112.05 | 80.47 / 80.50 | 2.117 / 2.118 | 1.000000 | 1.000 |
| loops | 1 | 97.30 / 97.85 | 77.38 / 77.31 | 1.997 / 1.996 | 1.000000 | 1.000 |
| loops | 2 | 129.75 / 130.45 | 94.77 / 94.78 | 2.104 / 2.103 | 1.000000 | 1.000 |

<!-- end -->

## Whole-Lap Timetables for Lossy Radios

### poor-radio

Team-by-team comparison of decentralized whole-lap timetables against the best common speed on 11-robot chains (2% speed noise, minutes 4,000 to 13,000, 200 held-out teams, or 100 teams at $\le 10\%$ loss). Baseline definition and discussion are in [`PROTOCOL.md`, §7](PROTOCOL.md#decentralized-whole-lap-timetables-for-lossy-radios-chains).

- Comparing gentle whole-lap timetables against $K = 4$ waves: at 40% loss, whole laps achieve 282 min staleness and 1.76 mHz deviation vs. 287 min / 2.57 mHz for standard waves (and 288 min / 2.20 mHz for quiet waves without waiting and search). At 10% loss the margin narrows (142 min / 1.76 mHz vs. 145 min / 1.95 mHz). At 0–5% loss, waves are 5–16 minutes fresher while whole laps deviate 7–8% less; at the faster `1.45` setting (matching wave freshness), whole laps deviate more (2.49 mHz at 90 min vs. 1.90 mHz at 94 min).
- Quiet waves without waiting and search (`methods.QUIET`) reduce deviation by 9–14% on chains at equal staleness, at the cost of a few more false neighbour timeouts under heavy packet loss.
- Robots plan for a nominal 20% loss rate and reuse the resulting timetable across all tested loss rates.
- At setting `1.45` under 40% burst loss, 1 of 180 additional teams ended cut (and 2 of 40 over a shorter 6,000-minute window). A single common speed scheduled by the same protocol leaves at most 1 of 200 teams cut.

<!-- table poor-radio -->

deviation divided by that of the best common speed that is at most as stale in the mean, team by team

| meetings | method | median ratio [95% interval] | against max repaired alone | with trim used up alone | common speed of the protocol alone | better in | worst team | left out: no common speed as fresh |
|---|---|---|---|---|---|---|---|---|
| 20% lost | whole laps, gentle | 0.596 [0.582, 0.618] | 0.59 | 0.59 | 0.59 | 200 of 200 | 0.90 | 0 |
| 20% lost | whole laps | 0.817 [0.795, 0.837] | 0.81 | 0.81 | 0.81 | 191 of 200 | 1.05 | 0 |
| 20% lost | waves, K = 4, 5% reserve | 0.786 [0.762, 0.818] | 0.78 | 0.78 | 0.79 | 171 of 200 | 1.67 | 0 |
| 20% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.690 [0.658, 0.713] | 0.69 | 0.69 | 0.69 | 190 of 200 | 1.53 | 0 |
| 40% lost | whole laps, gentle | 0.598 [0.587, 0.622] | 0.60 | 0.59 | 0.60 | 200 of 200 | 0.92 | 0 |
| 40% lost | whole laps | 0.819 [0.801, 0.838] | 0.81 | 0.81 | 0.81 | 189 of 200 | 1.05 | 0 |
| 40% lost | waves, K = 4, 5% reserve | 0.882 [0.844, 0.911] | 0.87 | 0.87 | 0.88 | 147 of 200 | 1.79 | 0 |
| 40% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.748 [0.721, 0.779] | 0.74 | 0.74 | 0.74 | 180 of 200 | 1.57 | 0 |
| 20% lost, in bursts | whole laps, gentle | 0.595 [0.585, 0.615] | 0.59 | 0.59 | 0.59 | 200 of 200 | 0.91 | 0 |
| 20% lost, in bursts | whole laps | 0.817 [0.792, 0.835] | 0.78 | 0.78 | 0.80 | 180 of 200 | 1.22 | 0 |
| 20% lost, in bursts | waves, K = 4, 5% reserve | 0.826 [0.787, 0.851] | 0.81 | 0.81 | 0.81 | 166 of 200 | 1.73 | 0 |
| 20% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 0.716 [0.702, 0.740] | 0.70 | 0.70 | 0.71 | 184 of 200 | 1.37 | 0 |
| 40% lost, in bursts | whole laps, gentle | 0.599 [0.585, 0.621] | 0.57 | 0.60 | 0.59 | 200 of 200 | 0.90 | 0 |
| 40% lost, in bursts | whole laps | 0.806 [0.786, 0.823] | 0.79 | 0.79 | 0.79 | 179 of 197 | 1.34 | 3 |
| 40% lost, in bursts | waves, K = 4, 5% reserve | 0.922 [0.895, 0.961] | 0.85 | 0.92 | 0.91 | 131 of 200 | 1.85 | 0 |
| 40% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 0.799 [0.769, 0.826] | 0.75 | 0.80 | 0.79 | 169 of 200 | 1.66 | 0 |
| none lost | whole laps, gentle | 0.588 [0.580, 0.620] | 0.59 | 0.59 | 0.59 | 100 of 100 | 0.92 | 0 |
| none lost | whole laps | 0.826 [0.798, 0.840] | 0.82 | 0.82 | 0.82 | 98 of 100 | 1.03 | 0 |
| none lost | waves, K = 4, 5% reserve | 0.699 [0.673, 0.726] | 0.69 | 0.70 | 0.70 | 97 of 100 | 1.31 | 0 |
| none lost | waves, K = 4, 5% reserve, no waiting and no search | 0.638 [0.599, 0.655] | 0.64 | 0.64 | 0.63 | 98 of 100 | 1.22 | 0 |
| 5% lost | whole laps, gentle | 0.592 [0.580, 0.625] | 0.59 | 0.59 | 0.59 | 100 of 100 | 0.91 | 0 |
| 5% lost | whole laps | 0.831 [0.806, 0.844] | 0.83 | 0.83 | 0.82 | 93 of 100 | 1.03 | 0 |
| 5% lost | waves, K = 4, 5% reserve | 0.741 [0.697, 0.762] | 0.73 | 0.73 | 0.73 | 92 of 100 | 1.60 | 0 |
| 5% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.664 [0.621, 0.683] | 0.66 | 0.66 | 0.66 | 97 of 100 | 1.45 | 0 |
| 10% lost | whole laps, gentle | 0.592 [0.576, 0.624] | 0.59 | 0.59 | 0.59 | 100 of 100 | 0.91 | 0 |
| 10% lost | whole laps | 0.831 [0.805, 0.846] | 0.83 | 0.82 | 0.82 | 94 of 100 | 1.03 | 0 |
| 10% lost | waves, K = 4, 5% reserve | 0.756 [0.719, 0.774] | 0.75 | 0.75 | 0.76 | 90 of 100 | 1.62 | 0 |
| 10% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.672 [0.637, 0.694] | 0.67 | 0.67 | 0.67 | 97 of 100 | 1.46 | 0 |

the runs behind it, minutes 4000 to 13000

| meetings | method | everybody informed after (min), median | mean staleness, median | deviation (mHz) | teams above 600 min at some time | for at least half of the time | live neighbours given up, per run |
|---|---|---|---|---|---|---|---|
| 20% lost | whole laps, gentle | 329 | 177 | 1.76 | 0 | 0 | 0.1 |
| 20% lost | whole laps | 318 | 146 | 2.48 | 0 | 0 | 0.2 |
| 20% lost | waves, K = 4, 5% reserve | 317 | 185 | 2.29 | 0 | 0 | 0.2 |
| 20% lost | waves, K = 4, 5% reserve, no waiting and no search | 307 | 186 | 2.01 | 1 | 0 | 0.2 |
| 20% lost | max repaired, slowed to 1 | 310 | 102 | 4.92 | 1 | 1 | - |
| 20% lost | max repaired, slowed to 0.9 | 332 | 114 | 3.98 | 1 | 1 | - |
| 20% lost | max repaired, slowed to 0.8 | 364 | 128 | 3.37 | 0 | 0 | - |
| 20% lost | max repaired, slowed to 0.7 | 440 | 147 | 3.10 | 2 | 0 | - |
| 20% lost | max repaired, slowed to 0.6 | 492 | 171 | 3.20 | 2 | 2 | - |
| 20% lost | max repaired, trim used up, slowed to 1 | 306 | 103 | 4.94 | 2 | 2 | - |
| 20% lost | max repaired, trim used up, slowed to 0.9 | 328 | 114 | 3.99 | 4 | 2 | - |
| 20% lost | max repaired, trim used up, slowed to 0.8 | 370 | 128 | 3.37 | 2 | 1 | - |
| 20% lost | max repaired, trim used up, slowed to 0.7 | 410 | 146 | 3.10 | 4 | 2 | - |
| 20% lost | max repaired, trim used up, slowed to 0.6 | 484 | 171 | 3.19 | 5 | 2 | - |
| 20% lost | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 313 | 122 | 3.60 | 0 | 0 | 0.9 |
| 20% lost | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 324 | 143 | 3.04 | 0 | 0 | 1.0 |
| 20% lost | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 319 | 156 | 2.91 | 1 | 0 | 1.0 |
| 40% lost | whole laps, gentle | 498 | 282 | 1.76 | 32 | 0 | 1.0 |
| 40% lost | whole laps | 489 | 232 | 2.49 | 8 | 0 | 1.0 |
| 40% lost | waves, K = 4, 5% reserve | 465 | 287 | 2.57 | 40 | 0 | 0.8 |
| 40% lost | waves, K = 4, 5% reserve, no waiting and no search | 465 | 288 | 2.20 | 43 | 0 | 1.4 |
| 40% lost | max repaired, slowed to 1 | 476 | 166 | 4.91 | 20 | 5 | - |
| 40% lost | max repaired, slowed to 0.9 | 528 | 182 | 3.97 | 15 | 2 | - |
| 40% lost | max repaired, slowed to 0.8 | 616 | 205 | 3.36 | 14 | 4 | - |
| 40% lost | max repaired, slowed to 0.7 | 630 | 235 | 3.10 | 15 | 3 | - |
| 40% lost | max repaired, slowed to 0.6 | 767 | 275 | 3.20 | 28 | 5 | - |
| 40% lost | max repaired, trim used up, slowed to 1 | 448 | 164 | 4.94 | 7 | 6 | - |
| 40% lost | max repaired, trim used up, slowed to 0.9 | 477 | 182 | 3.99 | 9 | 7 | - |
| 40% lost | max repaired, trim used up, slowed to 0.8 | 563 | 204 | 3.37 | 8 | 4 | - |
| 40% lost | max repaired, trim used up, slowed to 0.7 | 625 | 235 | 3.11 | 13 | 7 | - |
| 40% lost | max repaired, trim used up, slowed to 0.6 | 705 | 272 | 3.19 | 23 | 5 | - |
| 40% lost | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 552 | 195 | 3.60 | 1 | 0 | 2.5 |
| 40% lost | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 553 | 229 | 3.04 | 8 | 0 | 2.8 |
| 40% lost | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 578 | 250 | 2.92 | 15 | 1 | 2.8 |
| 20% lost, in bursts | whole laps, gentle | 403 | 244 | 1.76 | 55 | 0 | 0.5 |
| 20% lost, in bursts | whole laps | 404 | 218 | 2.48 | 41 | 0 | 0.4 |
| 20% lost, in bursts | waves, K = 4, 5% reserve | 404 | 244 | 2.41 | 68 | 0 | 0.6 |
| 20% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 401 | 246 | 2.12 | 76 | 0 | 0.8 |
| 20% lost, in bursts | max repaired, slowed to 1 | 450 | 198 | 4.91 | 104 | 4 | - |
| 20% lost, in bursts | max repaired, slowed to 0.9 | 466 | 200 | 3.97 | 86 | 8 | - |
| 20% lost, in bursts | max repaired, slowed to 0.8 | 508 | 207 | 3.36 | 67 | 7 | - |
| 20% lost, in bursts | max repaired, slowed to 0.7 | 558 | 219 | 3.10 | 50 | 2 | - |
| 20% lost, in bursts | max repaired, slowed to 0.6 | 613 | 240 | 3.20 | 56 | 2 | - |
| 20% lost, in bursts | max repaired, trim used up, slowed to 1 | 403 | 180 | 4.94 | 30 | 10 | - |
| 20% lost, in bursts | max repaired, trim used up, slowed to 0.9 | 426 | 190 | 3.99 | 37 | 11 | - |
| 20% lost, in bursts | max repaired, trim used up, slowed to 0.8 | 445 | 203 | 3.37 | 40 | 11 | - |
| 20% lost, in bursts | max repaired, trim used up, slowed to 0.7 | 536 | 217 | 3.10 | 47 | 12 | - |
| 20% lost, in bursts | max repaired, trim used up, slowed to 0.6 | 596 | 240 | 3.19 | 70 | 9 | - |
| 20% lost, in bursts | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 427 | 195 | 3.60 | 24 | 1 | 1.6 |
| 20% lost, in bursts | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 425 | 212 | 3.04 | 37 | 0 | 1.6 |
| 20% lost, in bursts | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 419 | 224 | 2.91 | 38 | 0 | 1.6 |
| 40% lost, in bursts | whole laps, gentle | 667 | 394 | 1.76 | 200 | 1 | 1.2 |
| 40% lost, in bursts | whole laps | 615 | 356 | 2.49 | 191 | 0 | 1.8 |
| 40% lost, in bursts | waves, K = 4, 5% reserve | 598 | 399 | 2.72 | 199 | 0 | 2.7 |
| 40% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 650 | 407 | 2.35 | 200 | 0 | 3.7 |
| 40% lost, in bursts | max repaired, slowed to 1 | 747 | 917 | 4.85 | 200 | 106 | - |
| 40% lost, in bursts | max repaired, slowed to 0.9 | 833 | 860 | 3.94 | 200 | 88 | - |
| 40% lost, in bursts | max repaired, slowed to 0.8 | 822 | 714 | 3.35 | 200 | 61 | - |
| 40% lost, in bursts | max repaired, slowed to 0.7 | 960 | 563 | 3.10 | 200 | 40 | - |
| 40% lost, in bursts | max repaired, slowed to 0.6 | 997 | 473 | 3.20 | 198 | 30 | - |
| 40% lost, in bursts | max repaired, trim used up, slowed to 1 | 613 | 304 | 4.94 | 162 | 18 | - |
| 40% lost, in bursts | max repaired, trim used up, slowed to 0.9 | 658 | 320 | 3.99 | 178 | 13 | - |
| 40% lost, in bursts | max repaired, trim used up, slowed to 0.8 | 682 | 329 | 3.37 | 184 | 15 | - |
| 40% lost, in bursts | max repaired, trim used up, slowed to 0.7 | 766 | 356 | 3.11 | 195 | 12 | - |
| 40% lost, in bursts | max repaired, trim used up, slowed to 0.6 | 897 | 382 | 3.19 | 199 | 10 | - |
| 40% lost, in bursts | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 731 | 323 | 3.60 | 181 | 0 | 6.0 |
| 40% lost, in bursts | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 759 | 346 | 3.05 | 189 | 1 | 5.5 |
| 40% lost, in bursts | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 676 | 365 | 2.92 | 194 | 1 | 5.5 |
| none lost | whole laps, gentle | 239 | 110 | 1.76 | 0 | 0 | 0.0 |
| none lost | whole laps | 240 | 90 | 2.49 | 0 | 0 | 0.0 |
| none lost | waves, K = 4, 5% reserve | 212 | 94 | 2.10 | 0 | 0 | 0.0 |
| none lost | waves, K = 4, 5% reserve, no waiting and no search | 215 | 94 | 1.90 | 0 | 0 | 0.0 |
| none lost | max repaired, slowed to 1 | 227 | 63 | 4.93 | 1 | 0 | - |
| none lost | max repaired, slowed to 0.9 | 243 | 70 | 3.98 | 0 | 0 | - |
| none lost | max repaired, slowed to 0.8 | 275 | 79 | 3.37 | 1 | 1 | - |
| none lost | max repaired, slowed to 0.7 | 312 | 90 | 3.10 | 1 | 1 | - |
| none lost | max repaired, slowed to 0.6 | 376 | 105 | 3.17 | 1 | 1 | - |
| none lost | max repaired, trim used up, slowed to 1 | 226 | 63 | 4.94 | 0 | 0 | - |
| none lost | max repaired, trim used up, slowed to 0.9 | 246 | 70 | 3.99 | 0 | 0 | - |
| none lost | max repaired, trim used up, slowed to 0.8 | 276 | 79 | 3.38 | 0 | 0 | - |
| none lost | max repaired, trim used up, slowed to 0.7 | 312 | 90 | 3.10 | 0 | 0 | - |
| none lost | max repaired, trim used up, slowed to 0.6 | 382 | 105 | 3.18 | 0 | 0 | - |
| none lost | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 226 | 75 | 3.58 | 0 | 0 | 0.1 |
| none lost | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 229 | 89 | 3.04 | 0 | 0 | 0.1 |
| none lost | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 230 | 98 | 2.90 | 0 | 0 | 0.1 |
| 5% lost | whole laps, gentle | 237 | 126 | 1.76 | 0 | 0 | 0.0 |
| 5% lost | whole laps | 247 | 104 | 2.49 | 0 | 0 | 0.1 |
| 5% lost | waves, K = 4, 5% reserve | 241 | 120 | 2.14 | 0 | 0 | 0.0 |
| 5% lost | waves, K = 4, 5% reserve, no waiting and no search | 231 | 121 | 1.92 | 0 | 0 | 0.0 |
| 5% lost | max repaired, slowed to 1 | 252 | 72 | 4.92 | 1 | 1 | - |
| 5% lost | max repaired, slowed to 0.9 | 277 | 80 | 3.98 | 1 | 0 | - |
| 5% lost | max repaired, slowed to 0.8 | 284 | 90 | 3.37 | 0 | 0 | - |
| 5% lost | max repaired, slowed to 0.7 | 346 | 103 | 3.10 | 1 | 0 | - |
| 5% lost | max repaired, slowed to 0.6 | 408 | 119 | 3.18 | 0 | 0 | - |
| 5% lost | max repaired, trim used up, slowed to 1 | 237 | 72 | 4.94 | 0 | 0 | - |
| 5% lost | max repaired, trim used up, slowed to 0.9 | 283 | 80 | 3.99 | 0 | 0 | - |
| 5% lost | max repaired, trim used up, slowed to 0.8 | 308 | 90 | 3.38 | 1 | 1 | - |
| 5% lost | max repaired, trim used up, slowed to 0.7 | 337 | 103 | 3.10 | 1 | 1 | - |
| 5% lost | max repaired, trim used up, slowed to 0.6 | 385 | 120 | 3.18 | 1 | 1 | - |
| 5% lost | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 235 | 85 | 3.59 | 0 | 0 | 0.3 |
| 5% lost | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 248 | 101 | 3.04 | 0 | 0 | 0.2 |
| 5% lost | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 248 | 110 | 2.90 | 0 | 0 | 0.1 |
| 10% lost | whole laps, gentle | 280 | 142 | 1.76 | 0 | 0 | 0.1 |
| 10% lost | whole laps | 257 | 116 | 2.49 | 0 | 0 | 0.1 |
| 10% lost | waves, K = 4, 5% reserve | 250 | 143 | 2.19 | 0 | 0 | 0.0 |
| 10% lost | waves, K = 4, 5% reserve, no waiting and no search | 259 | 145 | 1.95 | 0 | 0 | 0.1 |
| 10% lost | max repaired, slowed to 1 | 267 | 81 | 4.93 | 0 | 0 | - |
| 10% lost | max repaired, slowed to 0.9 | 313 | 90 | 3.98 | 0 | 0 | - |
| 10% lost | max repaired, slowed to 0.8 | 315 | 102 | 3.37 | 1 | 0 | - |
| 10% lost | max repaired, slowed to 0.7 | 357 | 116 | 3.10 | 1 | 0 | - |
| 10% lost | max repaired, slowed to 0.6 | 426 | 135 | 3.18 | 0 | 0 | - |
| 10% lost | max repaired, trim used up, slowed to 1 | 258 | 81 | 4.94 | 1 | 1 | - |
| 10% lost | max repaired, trim used up, slowed to 0.9 | 287 | 90 | 3.99 | 0 | 0 | - |
| 10% lost | max repaired, trim used up, slowed to 0.8 | 326 | 102 | 3.38 | 0 | 0 | - |
| 10% lost | max repaired, trim used up, slowed to 0.7 | 379 | 116 | 3.10 | 0 | 0 | - |
| 10% lost | max repaired, trim used up, slowed to 0.6 | 393 | 136 | 3.18 | 0 | 0 | - |
| 10% lost | one common speed, timed by the protocol, 1.2 times as stale as the fastest | 249 | 97 | 3.60 | 0 | 0 | 0.3 |
| 10% lost | one common speed, timed by the protocol, 1.45 times as stale as the fastest | 250 | 114 | 3.04 | 0 | 0 | 0.4 |
| 10% lost | one common speed, timed by the protocol, 1.7 times as stale as the fastest | 250 | 126 | 2.91 | 0 | 0 | 0.5 |

<!-- end -->

### poor-radio-rows

Whole-lap timetables on chains of 5, 20, and 40 robots (20% independent packet loss, 2% speed noise, minutes 8,000 to 16,000, fresh team draws).

- The `1.45` setting loses most of its advantage by $n = 40$ robots.
- The deviation advantage of the gentle setting over quiet waves grows with chain length: at 40 robots, deviation is 7.0 mHz vs. 9.4 mHz at nearly identical staleness.

<!-- table poor-radio-rows -->

| robots in the row | method | teams | deviation divided by that of the best common speed as stale, median | better in | worst team | everybody informed after (min), median | mean staleness, median | deviation (mHz) | teams above 600 min x robots / 11 at some time (5 robots: 600) | for at least half of the time |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | whole laps, gentle | 100 | 0.60 | 99 of 100 | 1.09 | 189 | 78 | 0.69 | 0 | 0 |
| 5 | whole laps | 100 | 0.83 | 87 of 100 | 1.17 | 180 | 65 | 1.02 | 0 | 0 |
| 5 | waves, K = 4, 5% reserve | 100 | 0.64 | 96 of 100 | 2.07 | 186 | 99 | 0.74 | 0 | 0 |
| 5 | waves, K = 4, 5% reserve, no waiting and no search | 100 | 0.50 | 99 of 100 | 1.03 | 186 | 100 | 0.57 | 0 | 0 |
| 20 | whole laps, gentle | 40 | 0.62 | 40 of 40 | 0.76 | 526 | 319 | 3.39 | 0 | 0 |
| 20 | whole laps | 40 | 0.83 | 39 of 40 | 1.02 | 527 | 263 | 4.75 | 0 | 0 |
| 20 | waves, K = 4, 5% reserve | 40 | 0.82 | 38 of 40 | 1.14 | 479 | 324 | 4.59 | 0 | 0 |
| 20 | waves, K = 4, 5% reserve, no waiting and no search | 40 | 0.76 | 38 of 40 | 1.07 | 489 | 325 | 4.16 | 0 | 0 |
| 40 | whole laps, gentle | 10 | 0.64 | 10 of 10 | 0.70 | 893 | 644 | 6.97 | 0 | 0 |
| 40 | whole laps | 10 | 0.92 | 9 of 10 | 1.00 | 1024 | 525 | 10.24 | 0 | 0 |
| 40 | waves, K = 4, 5% reserve | 10 | 0.92 | 7 of 10 | 1.15 | 746 | 621 | 10.20 | 0 | 0 |
| 40 | waves, K = 4, 5% reserve, no waiting and no search | 10 | 0.85 | 9 of 10 | 1.06 | 965 | 623 | 9.38 | 0 | 0 |

<!-- end -->

### poor-radio-graphs

Lost meetings on trees, rings, and cyclic graphs (11 robots, 2% speed noise, random contact phases). *Mixed:* each robot's travel direction is chosen uniformly at random. Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#lost-meetings-on-trees-rings-and-cyclic-graphs).

- On same-direction cyclic graphs at 40% loss, only 5 teams cross 600 minutes with the early-ending trim vs. 40 with the plain trim. On trees, both leave 3 of 100 teams cut.
- On mixed-direction graphs, the trim-free rule slowed to $0.7\times$ still deviates more than $K = 4$ waves (3.1 mHz vs. 2.3–2.6 mHz) and is no fresher under packet loss in 5 of 6 cases. Across 56 additional mixed-direction teams, the trim-free rule left zero teams cut after a halt, an hour at half speed, or a 5-hour absence.
- Quiet waves (no waiting or search) reduce deviation by 11–15% on these topologies, losing contact more often only on mixed trees and rings at 40% loss (21 and 18 teams crossing 600 min, vs. 8 and 7).

<!-- table poor-radio-graphs -->

median mean staleness [teams above 600 minutes at some time; for at least half of the time], 100 teams per cell, minutes 4000 to 10000

| robots turn | graph | meetings lost | waves, K = 3 | waves, K = 4 | waves, K = 4, no waiting and no search | waves, K = 6 | max repaired | max repaired, trim used up | max repaired, no trim | max repaired, no trim, slowed to 0.7 | whole laps, gentle (ring cut open) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all the same way | tree | 0% | 69 [0; 0] | 74 [0; 0] | 74 [0; 0] | 86 [0; 0] | 47 [1; 0] | 47 [1; 0] | 57 [2; 0] | 80 [10; 0] | - |
| all the same way | tree | 20% | 128 [0; 0] | 140 [0; 0] | 140 [0; 0] | 177 [0; 0] | 77 [3; 3] | 77 [0; 0] | 88 [14; 2] | 120 [4; 1] | - |
| all the same way | tree | 40% | 205 [3; 0] | 212 [3; 0] | 217 [4; 0] | 263 [16; 0] | 125 [8; 3] | 125 [5; 3] | 138 [12; 3] | 193 [11; 3] | - |
| all the same way | ring | 0% | 77 [0; 0] | 81 [0; 0] | 80 [0; 0] | 99 [0; 0] | 40 [0; 0] | 42 [0; 0] | 69 [5; 0] | 96 [2; 0] | 82 [0; 0] |
| all the same way | ring | 20% | 125 [0; 0] | 135 [0; 0] | 137 [0; 0] | 165 [0; 0] | 68 [0; 0] | 91 [0; 0] | 104 [2; 0] | 148 [7; 0] | 124 [0; 0] |
| all the same way | ring | 40% | 187 [2; 0] | 204 [1; 0] | 204 [4; 0] | 241 [8; 0] | 158 [6; 0] | 111 [0; 0] | 168 [5; 0] | 232 [4; 1] | 191 [1; 0] |
| all the same way | loops | 0% | 64 [0; 0] | 70 [0; 0] | 71 [0; 0] | 82 [0; 0] | 43 [3; 1] | 43 [1; 1] | 58 [4; 1] | 71 [5; 0] | - |
| all the same way | loops | 20% | 110 [0; 0] | 120 [0; 0] | 122 [0; 0] | 148 [0; 0] | 70 [4; 1] | 70 [3; 2] | 82 [8; 1] | 109 [6; 2] | - |
| all the same way | loops | 40% | 174 [0; 0] | 181 [0; 0] | 183 [2; 0] | 214 [1; 0] | 138 [40; 2] | 110 [5; 0] | 127 [7; 1] | 174 [6; 1] | - |
| mixed | tree | 0% | 68 [0; 0] | 75 [0; 0] | 74 [0; 0] | 88 [0; 0] | 46 [8; 2] | 985 [53; 37] | 74 [9; 1] | 123 [18; 3] | - |
| mixed | tree | 20% | 132 [1; 0] | 146 [0; 0] | 145 [1; 0] | 191 [0; 0] | 177 [54; 19] | 1939 [54; 46] | 105 [13; 1] | 161 [23; 4] | - |
| mixed | tree | 40% | 212 [21; 4] | 221 [8; 0] | 227 [21; 1] | 281 [23; 0] | 3724 [98; 90] | 2366 [53; 49] | 165 [25; 3] | 218 [35; 7] | - |
| mixed | ring | 0% | 80 [0; 0] | 87 [0; 0] | 88 [0; 0] | 103 [0; 0] | 65 [12; 5] | 72 [43; 31] | 89 [7; 0] | 115 [12; 2] | 91 [0; 0] |
| mixed | ring | 20% | 140 [0; 0] | 153 [0; 0] | 155 [0; 0] | 191 [0; 0] | 118 [47; 17] | 105 [37; 29] | 129 [11; 2] | 176 [14; 1] | 136 [0; 0] |
| mixed | ring | 40% | 222 [18; 0] | 228 [7; 0] | 243 [18; 0] | 282 [19; 0] | 1753 [95; 79] | 171 [40; 33] | 183 [16; 2] | 270 [34; 4] | 215 [14; 0] |
| mixed | loops | 0% | 63 [0; 0] | 70 [0; 0] | 70 [0; 0] | 82 [0; 0] | 50 [36; 22] | 61 [46; 25] | 71 [10; 0] | 105 [12; 0] | - |
| mixed | loops | 20% | 115 [1; 0] | 124 [0; 0] | 125 [0; 0] | 159 [0; 0] | 724 [71; 43] | 652 [53; 36] | 106 [8; 1] | 136 [17; 2] | - |
| mixed | loops | 40% | 181 [14; 0] | 187 [5; 0] | 192 [3; 0] | 236 [8; 0] | 2826 [98; 90] | 1755 [61; 56] | 158 [11; 2] | 208 [34; 4] | - |

deviation (mHz), mean over the three kinds of graphs

| method | all the same way, 0% lost | all the same way, 20% lost | all the same way, 40% lost | mixed, 0% lost | mixed, 20% lost | mixed, 40% lost |
|---|---|---|---|---|---|---|
| waves, K = 3 | 2.54 | 2.76 | 3.01 | 2.54 | 2.76 | 3.05 |
| waves, K = 4 | 2.14 | 2.31 | 2.57 | 2.14 | 2.31 | 2.58 |
| waves, K = 4, no waiting and no search | 1.90 | 2.00 | 2.19 | 1.90 | 2.01 | 2.22 |
| waves, K = 6 | 1.67 | 1.78 | 1.97 | 1.67 | 1.77 | 1.97 |
| max repaired | 4.90 | 4.90 | 4.91 | 4.96 | 4.96 | 4.95 |
| max repaired, trim used up | 4.97 | 4.98 | 4.99 | 4.99 | 5.00 | 5.00 |
| max repaired, no trim | 5.02 | 5.02 | 5.02 | 5.02 | 5.02 | 5.01 |
| max repaired, no trim, slowed to 0.7 | 3.13 | 3.13 | 3.13 | 3.13 | 3.13 | 3.13 |
| whole laps, gentle (ring cut open) | 1.79 | 1.80 | 1.81 | 1.77 | 1.78 | 1.80 |

<!-- end -->

### self-test

False-alarm rate of the degradation self-test on 11-robot chains with healthy robots and lossless communication (minutes 4,000 to 13,000). At 2% and 5% speed noise, zero false alarms occurred across 800 runs. At 10% noise, 1 in 14 runs triggered a false alarm; at 20% noise, most runs triggered 3–5 extra timetable rebuilds.

<!-- table self-test -->

| speed noise, nobody slow | method | teams | mean staleness without the self-test | with it | deviation (mHz) without | with it | difference | timetables issued, per run, without | with it | teams above 600 min at some time; for at least half of it, without | with it |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2% | whole laps | 100 | 90 | 90 | 2.492 | 2.492 | +0.0% | 4.0 | 4.0 | 0; 0 | 0; 0 |
| 2% | waves, K = 4, 5% reserve | 100 | 94 | 94 | 2.102 | 2.102 | +0.0% | 2.4 | 2.4 | 0; 0 | 0; 0 |
| 5% | whole laps, gentle | 200 | 110 | 110 | 1.807 | 1.807 | +0.0% | 3.6 | 3.6 | 0; 0 | 0; 0 |
| 5% | whole laps | 200 | 90 | 90 | 2.521 | 2.521 | +0.0% | 3.7 | 3.7 | 0; 0 | 0; 0 |
| 5% | waves, K = 4, 5% reserve | 200 | 94 | 94 | 2.159 | 2.159 | +0.0% | 2.4 | 2.4 | 0; 0 | 0; 0 |
| 10% | whole laps | 100 | 91 | 91 | 2.635 | 2.635 | +0.0% | 4.2 | 4.3 | 0; 0 | 0; 0 |
| 10% | waves, K = 4, 5% reserve | 100 | 104 | 104 | 2.339 | 2.340 | +0.0% | 2.5 | 2.6 | 0; 0 | 0; 0 |
| 20% | whole laps | 100 | 108 | 107 | 2.918 | 2.942 | +0.8% | 5.2 | 8.5 | 0; 0 | 1; 0 |
| 20% | waves, K = 4, 5% reserve | 100 | 166 | 156 | 2.787 | 2.785 | -0.1% | 3.5 | 8.4 | 0; 0 | 0; 0 |

<!-- end -->

### poor-radio-trouble

Recovery when one interior robot is disturbed at minute 4,000 (11-robot chains, 2% speed noise). Discussed in [`PROTOCOL.md`, §7](PROTOCOL.md#the-self-test-detecting-a-degraded-robot).

- With the self-test active and up to 20% loss, the worst staleness across all teams was 1,158 minutes (1,606 minutes at the gentle setting). Without it, 38 of 97 whole-lap teams end up cut at 40% loss.
- *Repaired max-consensus slowed to $0.7\times$ with the early-ending trim* deviates by 3.3 mHz with staleness of 179 and 275 minutes (at 0% and 20% loss), compared with 2.1 mHz and 109 / 179 minutes for gentle whole laps.
- **Temporary 10-hour slowdown followed by full recovery:** Both whole-lap settings recover cleanly, whereas the rival struggles: at 0% and 20% loss, 11 and 16 of 99 teams stay cut with the early-ending trim (7 and 1 with the plain trim).
- **Why the self-test triggers only above a 15% slowdown:** A 6% threshold also reacted to mild slowdowns ($0.90\times$ and $0.95\times$); at 40% loss, propagating the resulting replan pushed 25–34 of 48 teams above 600 minutes for several hours, whereas without the self-test none crossed 600 minutes at setting `1.45`. The 15% threshold was tuned on 20 separate teams, where unmitigated degradation begins causing harm between $0.85\times$ and $0.80\times$ speed.

<!-- table poor-radio-trouble -->

| one inner robot, from minute 4000 on | meetings lost | method | above 600 min at some time after the event | for how many minutes (median) | highest staleness of all teams | last 3000 min: mean staleness | deviation (mHz) | above 600 min at some time | for at least half of the time |
|---|---|---|---|---|---|---|---|---|---|
| half speed for good | 0% | whole laps, gentle | 1 of 100 | 136 | 720 | 109 | 2.13 | 0 | 0 |
| half speed for good | 0% | whole laps | 1 of 100 | 93 | 652 | 90 | 3.30 | 0 | 0 |
| half speed for good | 0% | whole laps, no self-test | 56 of 100 | 1012 | 1291 | 303 | 2.61 | 53 | 4 |
| half speed for good | 0% | waves, K = 4, 5% reserve, self-test | 5 of 100 | 94 | 882 | 143 | 1.53 | 0 | 0 |
| half speed for good | 0% | waves, K = 4, 5% reserve | 44 of 100 | 226 | 1836 | 226 | 2.50 | 39 | 1 |
| half speed for good | 0% | max repaired | 98 of 99 | 1224 | 3824 | 420 | 4.36 | 93 | 12 |
| half speed for good | 0% | max repaired, slowed to 0.7 | 91 of 98 | 1101 | 3146 | 328 | 3.26 | 79 | 13 |
| half speed for good | 0% | max repaired, trim used up | 0 of 99 | - | 387 | 123 | 4.72 | 0 | 0 |
| half speed for good | 0% | max repaired, trim used up, slowed to 0.7 | 0 of 99 | - | 555 | 179 | 3.26 | 0 | 0 |
| half speed for good | 20% | whole laps, gentle | 17 of 100 | 141 | 1606 | 179 | 2.14 | 1 | 0 |
| half speed for good | 20% | whole laps | 10 of 100 | 302 | 1158 | 146 | 3.36 | 0 | 0 |
| half speed for good | 20% | whole laps, no self-test | 81 of 100 | 1317 | 1788 | 391 | 2.62 | 72 | 9 |
| half speed for good | 20% | waves, K = 4, 5% reserve, self-test | 39 of 100 | 62 | 916 | 295 | 1.65 | 6 | 0 |
| half speed for good | 20% | waves, K = 4, 5% reserve | 66 of 100 | 384 | 1287 | 328 | 2.69 | 60 | 0 |
| half speed for good | 20% | max repaired | 98 of 98 | 1964 | 4363 | 537 | 4.43 | 96 | 30 |
| half speed for good | 20% | max repaired, slowed to 0.7 | 98 of 98 | 2144 | 4336 | 601 | 3.26 | 98 | 37 |
| half speed for good | 20% | max repaired, trim used up | 4 of 99 | 1434 | 3600 | 195 | 4.74 | 2 | 1 |
| half speed for good | 20% | max repaired, trim used up, slowed to 0.7 | 41 of 97 | 64 | 4716 | 275 | 3.27 | 25 | 3 |
| half speed for good | 40% | whole laps, gentle | 70 of 91 | 359 | 2115 | 286 | 2.16 | 9 | 0 |
| half speed for good | 40% | whole laps | 64 of 97 | 290 | 1910 | 233 | 3.37 | 6 | 0 |
| half speed for good | 40% | whole laps, no self-test | 96 of 97 | 1906 | 2431 | 519 | 2.67 | 93 | 38 |
| half speed for good | 40% | waves, K = 4, 5% reserve, self-test | 96 of 97 | 668 | 1584 | 448 | 1.79 | 90 | 0 |
| half speed for good | 40% | waves, K = 4, 5% reserve | 94 of 97 | 1345 | 1624 | 473 | 2.96 | 89 | 17 |
| half speed for good | 40% | max repaired | 96 of 96 | 2994 | 3538 | 739 | 4.55 | 96 | 58 |
| half speed for good | 40% | max repaired, slowed to 0.7 | 96 of 96 | 4060 | 5562 | 999 | 3.26 | 96 | 92 |
| half speed for good | 40% | max repaired, trim used up | 59 of 98 | 123 | 4300 | 305 | 4.75 | 40 | 2 |
| half speed for good | 40% | max repaired, trim used up, slowed to 0.7 | 95 of 96 | 840 | 5643 | 445 | 3.27 | 91 | 11 |
| 0.7 of its speed for good | 0% | whole laps, gentle | 0 of 100 | - | 312 | 110 | 1.91 | 0 | 0 |
| 0.7 of its speed for good | 0% | whole laps | 1 of 100 | 243 | 797 | 90 | 2.73 | 0 | 0 |
| 0.7 of its speed for good | 0% | whole laps, no self-test | 10 of 100 | 259 | 1189 | 140 | 2.48 | 7 | 0 |
| 0.7 of its speed for good | 0% | waves, K = 4, 5% reserve, self-test | 0 of 100 | - | 536 | 117 | 1.85 | 0 | 0 |
| 0.7 of its speed for good | 0% | waves, K = 4, 5% reserve | 0 of 100 | - | 556 | 152 | 2.28 | 0 | 0 |
| 0.7 of its speed for good | 0% | max repaired | 2 of 99 | 44 | 664 | 91 | 4.51 | 1 | 0 |
| 0.7 of its speed for good | 0% | max repaired, slowed to 0.7 | 7 of 98 | 44 | 1006 | 151 | 3.12 | 3 | 0 |
| 0.7 of its speed for good | 0% | max repaired, trim used up | 0 of 99 | - | 414 | 77 | 4.67 | 0 | 0 |
| 0.7 of its speed for good | 0% | max repaired, trim used up, slowed to 0.7 | 0 of 99 | - | 185 | 109 | 3.12 | 0 | 0 |
| 0.7 of its speed for good | 20% | whole laps, gentle | 13 of 100 | 100 | 1267 | 175 | 1.93 | 0 | 0 |
| 0.7 of its speed for good | 20% | whole laps | 18 of 100 | 333 | 1451 | 147 | 2.71 | 0 | 0 |
| 0.7 of its speed for good | 20% | whole laps, no self-test | 17 of 100 | 362 | 1424 | 217 | 2.49 | 16 | 0 |
| 0.7 of its speed for good | 20% | waves, K = 4, 5% reserve, self-test | 8 of 100 | 142 | 837 | 237 | 1.97 | 0 | 0 |
| 0.7 of its speed for good | 20% | waves, K = 4, 5% reserve | 20 of 100 | 127 | 991 | 243 | 2.47 | 16 | 0 |
| 0.7 of its speed for good | 20% | max repaired | 80 of 98 | 468 | 3423 | 243 | 4.54 | 60 | 4 |
| 0.7 of its speed for good | 20% | max repaired, slowed to 0.7 | 86 of 98 | 810 | 2965 | 326 | 3.12 | 74 | 8 |
| 0.7 of its speed for good | 20% | max repaired, trim used up | 6 of 99 | 202 | 937 | 121 | 4.68 | 1 | 0 |
| 0.7 of its speed for good | 20% | max repaired, trim used up, slowed to 0.7 | 6 of 97 | 206 | 1585 | 171 | 3.12 | 2 | 0 |
| 0.9 of its speed for good | 0% | whole laps, gentle | 0 of 50 | - | 369 | 113 | 1.73 | 0 | 0 |
| 0.9 of its speed for good | 0% | whole laps | 0 of 50 | - | 230 | 90 | 2.44 | 0 | 0 |
| 0.9 of its speed for good | 0% | whole laps, no self-test | 0 of 50 | - | 230 | 90 | 2.44 | 0 | 0 |
| 0.9 of its speed for good | 40% | whole laps, gentle | 6 of 47 | 26 | 678 | 282 | 1.73 | 5 | 0 |
| 0.9 of its speed for good | 40% | whole laps | 0 of 48 | - | 512 | 231 | 2.46 | 0 | 0 |
| 0.9 of its speed for good | 40% | whole laps, no self-test | 0 of 48 | - | 512 | 231 | 2.46 | 0 | 0 |
| 0.95 of its speed for good | 0% | whole laps, gentle | 0 of 50 | - | 171 | 109 | 1.72 | 0 | 0 |
| 0.95 of its speed for good | 0% | whole laps | 0 of 50 | - | 126 | 90 | 2.43 | 0 | 0 |
| 0.95 of its speed for good | 0% | whole laps, no self-test | 0 of 50 | - | 126 | 90 | 2.43 | 0 | 0 |
| 0.95 of its speed for good | 40% | whole laps, gentle | 3 of 47 | 10 | 751 | 276 | 1.72 | 2 | 0 |
| 0.95 of its speed for good | 40% | whole laps | 0 of 48 | - | 490 | 228 | 2.46 | 0 | 0 |
| 0.95 of its speed for good | 40% | whole laps, no self-test | 0 of 48 | - | 490 | 228 | 2.46 | 0 | 0 |
| half speed for 600 min | 0% | whole laps, gentle | 1 of 100 | 196 | 780 | 109 | 1.72 | 0 | 0 |
| half speed for 600 min | 0% | whole laps | 1 of 100 | 293 | 893 | 90 | 2.37 | 0 | 0 |
| half speed for 600 min | 0% | whole laps, no self-test | 21 of 100 | 101 | 714 | 90 | 2.38 | 0 | 0 |
| half speed for 600 min | 0% | waves, K = 4, 5% reserve, self-test | 4 of 100 | 181 | 869 | 94 | 2.08 | 0 | 0 |
| half speed for 600 min | 0% | waves, K = 4, 5% reserve | 7 of 100 | 51 | 834 | 94 | 2.09 | 0 | 0 |
| half speed for 600 min | 0% | max repaired | 27 of 99 | 182 | 5627 | 63 | 4.84 | 7 | 7 |
| half speed for 600 min | 0% | max repaired, slowed to 0.7 | 34 of 98 | 216 | 5483 | 90 | 3.06 | 2 | 2 |
| half speed for 600 min | 0% | max repaired, trim used up | 12 of 99 | 4925 | 5601 | 63 | 4.86 | 11 | 11 |
| half speed for 600 min | 0% | max repaired, trim used up, slowed to 0.7 | 19 of 99 | 5009 | 5750 | 91 | 3.06 | 17 | 16 |
| half speed for 600 min | 20% | whole laps, gentle | 28 of 100 | 107 | 1551 | 174 | 1.71 | 0 | 0 |
| half speed for 600 min | 20% | whole laps | 17 of 100 | 401 | 1210 | 146 | 2.39 | 0 | 0 |
| half speed for 600 min | 20% | whole laps, no self-test | 34 of 100 | 140 | 951 | 144 | 2.39 | 0 | 0 |
| half speed for 600 min | 20% | waves, K = 4, 5% reserve, self-test | 31 of 100 | 79 | 896 | 184 | 2.28 | 0 | 0 |
| half speed for 600 min | 20% | waves, K = 4, 5% reserve | 22 of 100 | 94 | 861 | 186 | 2.28 | 0 | 0 |
| half speed for 600 min | 20% | max repaired | 47 of 98 | 156 | 5461 | 103 | 4.84 | 1 | 1 |
| half speed for 600 min | 20% | max repaired, slowed to 0.7 | 73 of 98 | 222 | 5585 | 146 | 3.06 | 2 | 2 |
| half speed for 600 min | 20% | max repaired, trim used up | 21 of 99 | 4893 | 5940 | 102 | 4.86 | 16 | 16 |
| half speed for 600 min | 20% | max repaired, trim used up, slowed to 0.7 | 25 of 97 | 4915 | 5972 | 147 | 3.07 | 18 | 16 |
| dies | 0% | whole laps, gentle | 0 of 100 | - | 166 | 74 | 1.41 | 0 | 0 |
| dies | 0% | whole laps | 0 of 100 | - | 116 | 62 | 1.99 | 0 | 0 |
| dies | 0% | waves, K = 4, 5% reserve | 0 of 100 | - | 167 | 72 | 1.76 | 0 | 0 |
| dies | 0% | max repaired | 0 of 99 | - | 64 | 40 | 4.39 | 0 | 0 |
| dies | 0% | max repaired, slowed to 0.7 | 0 of 98 | - | 92 | 57 | 2.78 | 0 | 0 |
| dies | 0% | max repaired, trim used up | 0 of 99 | - | 64 | 40 | 4.41 | 0 | 0 |
| dies | 0% | max repaired, trim used up, slowed to 0.7 | 0 of 99 | - | 92 | 57 | 2.78 | 0 | 0 |
| dies | 20% | whole laps, gentle | 5 of 100 | 51 | 1403 | 123 | 1.42 | 0 | 0 |
| dies | 20% | whole laps | 5 of 100 | 279 | 930 | 100 | 1.99 | 0 | 0 |
| dies | 20% | waves, K = 4, 5% reserve | 0 of 100 | - | 470 | 131 | 1.92 | 0 | 0 |
| dies | 20% | max repaired | 0 of 98 | - | 203 | 68 | 4.39 | 0 | 0 |
| dies | 20% | max repaired, slowed to 0.7 | 0 of 98 | - | 301 | 98 | 2.78 | 0 | 0 |
| dies | 20% | max repaired, trim used up | 0 of 99 | - | 192 | 66 | 4.41 | 0 | 0 |
| dies | 20% | max repaired, trim used up, slowed to 0.7 | 0 of 97 | - | 290 | 97 | 2.79 | 0 | 0 |

<!-- end -->

## Mirror Rule on Square Grids

### mirror-grids

Comparison of the mirror rule against baselines on square grids (2% speed noise, random initial phases, 600-lap runs measured in laps of the fastest robot). Baseline definitions and discussion are in [`PROTOCOL.md`, §9](PROTOCOL.md#9-square-grids-the-mirror-rule).

- *Good trim vs. plain trim:* The plain trim continuously slows by half the phase lead until the next meeting.
- Most teams that direction-aware max-consensus has not connected by lap 200 do eventually connect: by laps 400–600, only 2/100, 2/100, and 5/40 remain disconnected. Because noise can break a contact again, this count reflects laps 400–600 rather than a permanent state.
- When directions are pre-assigned, the mirror rule itself connects roughly 10 laps later, likely because counter-rotating neighbours cross paths less frequently before synchronizing.
- Literal published max-consensus (without phase memory) disconnected 100% of teams at every grid size.

<!-- table mirror-grids -->

| grid | method | settled after: median / worst | peak staleness: median / worst | mean staleness | deviation, share of ideal max-consensus | deviation (mHz) | not informed, or above 600 min, in laps 120 to 200 | in laps 400 to 600 | neither, but peak above 1.5 x the median | U-turns per robot; most of any robot |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 x 4 | mirror rule | 15 / 33 | 1.9 / 2.0 | 1.6 | 0.88 | 7.0 | 0 | 0 of 100 | 0 | 1.6; 8 |
| 4 x 4 | mirror rule, directions told | 24 / 47 | 1.9 / 2.0 | 1.6 | 0.88 | 7.0 | 0 | 0 of 100 | 0 | 0 |
| 4 x 4 | same start-up, all turn alike | 13 / 27 | 3.4 / 3.4 | 3.3 | 0.88 | 7.0 | 0 | 0 of 100 | 0 | 0 |
| 4 x 4 | max-consensus, no phase memory | - | - | - | - | - | 98 | 100 of 100 | - | 0 |
| 4 x 4 | max-consensus | 14 / 213 | 4.5 / 8.3 | 4.0 | 1.00 | 8.0 | 11 | 9 of 100 | 5 | 0 |
| 4 x 4 | max repaired | 14 / 394 | 3.4 / 29.8 | 3.2 | 0.91 | 7.2 | 5 | 0 of 100 | 14 | 0 |
| 4 x 4 | max repaired, good trim | 14 / 92 | 3.3 / 3.5 | 3.2 | 0.92 | 7.4 | 1 | 1 of 100 | 0 | 0 |
| 4 x 4 | max repaired, good trim, directions told | 32 / 271 | 1.9 / 2.7 | 1.6 | 0.92 | 7.4 | 12 | 2 of 100 | 0 | 0 |
| 7 x 7 | mirror rule | 22 / 42 | 3.5 / 3.5 | 3.4 | 0.88 | 23.8 | 0 | 0 of 100 | 0 | 1.9; 10 |
| 7 x 7 | mirror rule, directions told | 31 / 59 | 3.5 / 3.5 | 3.4 | 0.88 | 23.8 | 0 | 0 of 100 | 0 | 0 |
| 7 x 7 | same start-up, all turn alike | 20 / 30 | 6.5 / 6.5 | 6.4 | 0.88 | 23.8 | 0 | 0 of 100 | 0 | 0 |
| 7 x 7 | max-consensus, no phase memory | - | - | - | - | - | 100 | 100 of 100 | - | 0 |
| 7 x 7 | max-consensus | 27 / 257 | 9.9 / 33.2 | 9.2 | 1.00 | 26.8 | 23 | 28 of 100 | 2 | 0 |
| 7 x 7 | max repaired | 24 / 396 | 6.9 / 11.0 | 6.5 | 0.86 | 23.4 | 7 | 5 of 100 | 2 | 0 |
| 7 x 7 | max repaired, good trim | 24 / 197 | 6.4 / 7.6 | 6.3 | 0.94 | 25.1 | 6 | 2 of 100 | 0 | 0 |
| 7 x 7 | max repaired, good trim, directions told | 52 / 388 | 3.5 / 4.3 | 3.3 | 0.94 | 25.1 | 17 | 2 of 100 | 0 | 0 |
| 11 x 11 | mirror rule | 29 / 41 | 5.6 / 5.6 | 5.5 | 0.88 | 59.9 | 0 | 0 of 40 | 0 | 2.2; 9 |
| 11 x 11 | mirror rule, directions told | 41 / 53 | 5.6 / 5.6 | 5.5 | 0.88 | 59.9 | 0 | 0 of 40 | 0 | 0 |
| 11 x 11 | same start-up, all turn alike | 27 / 42 | 10.8 / 10.8 | 10.6 | 0.88 | 59.9 | 0 | 0 of 40 | 0 | 0 |
| 11 x 11 | max-consensus, no phase memory | - | - | - | - | - | 40 | 40 of 40 | - | 0 |
| 11 x 11 | max-consensus | 73 / 334 | 16.9 / 38.0 | 15.9 | 1.00 | 68.2 | 21 | 16 of 40 | 2 | 0 |
| 11 x 11 | max repaired | 28 / 185 | 11.7 / 50.3 | 11.0 | 0.82 | 56.8 | 6 | 5 of 40 | 2 | 0 |
| 11 x 11 | max repaired, good trim | 33 / 218 | 10.5 / 13.6 | 10.3 | 0.94 | 62.8 | 3 | 0 of 40 | 0 | 0 |
| 11 x 11 | max repaired, good trim, directions told | 87 / 307 | 5.7 / 6.4 | 5.4 | 0.95 | 64.8 | 16 | 5 of 40 | 0 | 0 |

<!-- end -->

### mirror-trouble

Stress cases where the mirror rule degrades (60 held-out teams per case on $7\times 7$ grids at 2% speed noise, unless stated otherwise). Discussed in [`PROTOCOL.md`, §9](PROTOCOL.md#9-square-grids-the-mirror-rule).

- Peak staleness is averaged only over teams that become informed and never exceed 600 minutes—a convention that favours the baselines, which drop more teams.
- *Row of 11:* Robots perform unnecessary reversals on a chain, so same-direction travel starts up faster.
- *20% empty cells:* Each cell was vacated independently with probability $0.2$, resampling disconnected grids; on average 18% of cells were empty (10–29% per grid).
- Setting a speed reserve well above twice the noise level carries a cost: at 35% reserve, the median peak rises to 5.2 laps (with one team reaching 47 laps).
- Direction-aware max-consensus disconnects every team at $\ge 5\%$ noise, likely because counter-rotating neighbours miss each other once their phase error exceeds 0.04 laps (compared with 0.15 laps when rotating the same way).

<!-- table mirror-trouble -->

everybody informed after, peak staleness: median / worst over the teams that are informed and never above 600 minutes;
runs of 400 laps, the last 200 judged

| case | method | informed after | peak staleness | mean | deviation, share | not informed, or above 600 min at some time | for at least half of the time | above 1.5 x the median | U-turns per robot; most |
|---|---|---|---|---|---|---|---|---|---|
| row of 11 | mirror rule | 23 / 52 | 5.6 / 5.6 | 5.4 | 0.89 | 0 of 60 | 0 | 0 | 2.0; 11 |
| row of 11 | same start-up, all turn alike | 17 / 32 | 5.8 / 5.8 | 5.5 | 0.89 | 0 of 60 | 0 | 0 | 0 |
| row of 11 | max repaired, good trim | 18 / 142 | 5.7 / 5.8 | 5.4 | 0.92 | 1 of 60 | 1 | 0 | 0 |
| row of 11 | max repaired, good trim, directions told | 58 / 146 | 5.6 / 6.4 | 5.3 | 0.92 | 2 of 60 | 2 | 0 | 0 |
| 7 x 7, a fifth of the cells empty | mirror rule | 26 / 53 | 5.9 / 10.1 | 5.4 | 0.88 | 0 of 60 | 0 | 5 | 2.2; 17 |
| 7 x 7, a fifth of the cells empty | same start-up, all turn alike | 20 / 35 | 6.9 / 11.3 | 6.5 | 0.88 | 0 of 60 | 0 | 3 | 0 |
| 7 x 7, a fifth of the cells empty | max repaired, good trim | 22 / 102 | 6.9 / 11.3 | 6.4 | 0.94 | 3 of 60 | 2 | 3 | 0 |
| 7 x 7, a fifth of the cells empty | max repaired, good trim, directions told | 69 / 138 | 5.9 / 10.7 | 5.2 | 0.94 | 11 of 60 | 8 | 6 | 0 |
| 5% of the meetings lost | mirror rule | 19 / 49 | 5.6 / 6.4 | 4.1 | 0.88 | 0 of 60 | 0 | 0 | 1.9; 10 |
| 5% of the meetings lost | same start-up, all turn alike | 16 / 23 | 7.6 / 7.9 | 6.5 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| 5% of the meetings lost | max repaired, good trim | 17 / 111 | 7.5 / 8.1 | 6.3 | 0.95 | 2 of 60 | 2 | 0 | 0 |
| 5% of the meetings lost | max repaired, good trim, directions told | 46 / 146 | 5.5 / 6.4 | 4.0 | 0.95 | 8 of 60 | 7 | 0 | 0 |
| 20% lost | mirror rule | 22 / 49 | 8.5 / 16.1 | 5.7 | 0.88 | 0 of 60 | 0 | 2 | 2.1; 13 |
| 20% lost | same start-up, all turn alike | 19 / 29 | 9.1 / 10.7 | 7.0 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| 20% lost | max repaired, good trim | 22 / 115 | 9.1 / 10.7 | 6.8 | 0.95 | 4 of 60 | 3 | 0 | 0 |
| 20% lost | max repaired, good trim, directions told | 58 / 173 | 8.1 / 9.1 | 5.6 | 0.95 | 13 of 60 | 8 | 0 | 0 |
| 40% lost | mirror rule | 37 / 78 | 17.4 / 24.5 | 9.8 | 0.88 | 0 of 60 | 0 | 0 | 2.4; 14 |
| 40% lost | same start-up, all turn alike | 28 / 45 | 15.7 / 22.6 | 10.0 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| 40% lost | max repaired, good trim | 27 / 192 | 13.0 / 16.5 | 9.2 | 0.95 | 12 of 60 | 8 | 0 | 0 |
| 40% lost | max repaired, good trim, directions told | 82 / 176 | 12.9 / 17.0 | 8.6 | 0.95 | 27 of 60 | 19 | 0 | 0 |
| 20% lost, in bursts of about 3 laps | mirror rule | 26 / 47 | 17.2 / 24.8 | 8.0 | 0.88 | 0 of 60 | 0 | 0 | 2.1; 10 |
| 20% lost, in bursts of about 3 laps | same start-up, all turn alike | 20 / 36 | 16.2 / 24.6 | 8.7 | 0.88 | 0 of 60 | 0 | 1 | 0 |
| 20% lost, in bursts of about 3 laps | max repaired, good trim | 24 / 183 | 13.4 / 18.2 | 7.6 | 0.95 | 8 of 60 | 4 | 0 | 0 |
| 20% lost, in bursts of about 3 laps | max repaired, good trim, directions told | 57 / 193 | 12.5 / 38.8 | 6.4 | 0.93 | 31 of 60 | 20 | 2 | 0 |
| 40% lost, in bursts of about 3 laps | mirror rule | 42 / 80 | 33.1 / 51.6 | 19.1 | 0.88 | 0 of 60 | 0 | 1 | 2.6; 31 |
| 40% lost, in bursts of about 3 laps | same start-up, all turn alike | 30 / 58 | 27.9 / 43.9 | 16.9 | 0.88 | 0 of 60 | 0 | 2 | 0 |
| 40% lost, in bursts of about 3 laps | max repaired, good trim | 36 / 187 | 21.0 / 29.6 | 12.3 | 0.96 | 16 of 60 | 8 | 0 | 0 |
| 40% lost, in bursts of about 3 laps | max repaired, good trim, directions told | 92 / 125 | 20.4 / 21.5 | 11.8 | 0.93 | 55 of 60 | 54 | 0 | 0 |
| speed noise 5% | mirror rule | 18 / 33 | 11.7 / 19.4 | 5.4 | 0.88 | 0 of 60 | 0 | 1 | 1.9; 9 |
| speed noise 5% | same start-up, all turn alike | 16 / 28 | 6.6 / 10.8 | 6.4 | 0.88 | 0 of 60 | 0 | 2 | 0 |
| speed noise 5% | max repaired, good trim | 17 / 106 | 6.5 / 6.7 | 6.3 | 0.94 | 2 of 60 | 2 | 0 | 0 |
| speed noise 5% | max repaired, good trim, directions told | - | - | - | - | 60 of 60 | 59 | - | 0 |
| speed noise 5%, 10% reserve | mirror rule | 18 / 38 | 4.6 / 7.8 | 3.6 | 0.78 | 0 of 60 | 0 | 1 | 1.9; 7 |
| speed noise 5%, 10% reserve | same start-up, all turn alike | 16 / 23 | 6.9 / 6.9 | 6.8 | 0.78 | 0 of 60 | 0 | 0 | 0 |
| speed noise 5%, 10% reserve | max repaired, good trim | 19 / 143 | 7.2 / 9.2 | 7.0 | 0.73 | 0 of 60 | 0 | 0 | 0 |
| speed noise 5%, 10% reserve | max repaired, good trim, directions told | - | - | - | - | 60 of 60 | 59 | - | 0 |
| speed noise 10% | mirror rule | 26 / 42 | 34.6 / 48.5 | 22.8 | 0.88 | 0 of 60 | 0 | 0 | 2.3; 13 |
| speed noise 10% | same start-up, all turn alike | 16 / 26 | 14.7 / 19.6 | 8.4 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| speed noise 10% | max repaired, good trim | 24 / 123 | 6.7 / 9.6 | 6.3 | 0.92 | 2 of 60 | 2 | 0 | 0 |
| speed noise 10% | max repaired, good trim, directions told | - | - | - | - | 60 of 60 | 60 | - | 0 |
| speed noise 10%, 20% reserve | mirror rule | 21 / 37 | 6.3 / 8.9 | 4.3 | 0.63 | 0 of 60 | 0 | 0 | 2.0; 7 |
| speed noise 10%, 20% reserve | same start-up, all turn alike | 18 / 26 | 7.8 / 8.1 | 7.6 | 0.63 | 0 of 60 | 0 | 0 | 0 |
| speed noise 10%, 20% reserve | max repaired, good trim | 24 / 185 | 8.2 / 8.6 | 7.9 | 0.60 | 2 of 60 | 1 | 0 | 0 |
| speed noise 10%, 20% reserve | max repaired, good trim, directions told | - | - | - | - | 60 of 60 | 60 | - | 0 |
| 35% reserve | mirror rule | 28 / 50 | 5.2 / 47.4 | 5.0 | 0.51 | 0 of 60 | 0 | 2 | 1.9; 7 |
| 35% reserve | same start-up, all turn alike | 22 / 39 | 9.6 / 12.9 | 9.4 | 0.51 | 0 of 60 | 0 | 0 | 0 |
| 35% reserve | max repaired, good trim | 25 / 155 | 9.8 / 11.2 | 9.6 | 0.51 | 0 of 60 | 0 | 0 | 0 |
| 35% reserve | max repaired, good trim, directions told | 66 / 178 | 5.3 / 5.5 | 5.1 | 0.51 | 11 of 60 | 6 | 0 | 0 |
| clocks wrong by up to 1% | mirror rule | 17 / 38 | 3.6 / 3.7 | 3.4 | 0.88 | 0 of 60 | 0 | 0 | 1.9; 9 |
| clocks wrong by up to 1% | same start-up, all turn alike | 15 / 27 | 6.6 / 6.6 | 6.4 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| clocks wrong by up to 1% | max repaired, good trim | 17 / 99 | 6.4 / 7.5 | 6.2 | 0.95 | 0 of 60 | 0 | 0 | 0 |
| clocks wrong by up to 1% | max repaired, good trim, directions told | 44 / 147 | 3.5 / 4.3 | 3.3 | 0.95 | 7 of 60 | 5 | 0 | 0 |
| own position wrong by .01 lap | mirror rule | 17 / 31 | 4.3 / 4.6 | 3.4 | 0.88 | 0 of 60 | 0 | 0 | 1.9; 9 |
| own position wrong by .01 lap | same start-up, all turn alike | 15 / 25 | 6.6 / 6.6 | 6.4 | 0.88 | 0 of 60 | 0 | 0 | 0 |
| own position wrong by .01 lap | max repaired, good trim | 17 / 156 | 6.4 / 6.8 | 6.3 | 0.94 | 2 of 60 | 2 | 0 | 0 |
| own position wrong by .01 lap | max repaired, good trim, directions told | 44 / 127 | 6.3 / 42.3 | 3.8 | 0.92 | 51 of 60 | 27 | 2 | 0 |

<!-- end -->

### mirror-events

Single-robot faults injected at lap 150 on $7\times 7$ grids (2% speed noise, 60 teams). In the temporary-outage case, the robot returns at lap 177 (after 27 laps). While a late-starting robot has not yet launched, its neighbours still search for it, raising peak staleness from 3.5 to 4.3 laps (worst case 10.9 laps).

<!-- table mirror-events -->

| one robot at lap 150 | method | teams in order before | peak before: median / worst | teams back within 100 laps; laps needed | highest in the 100 laps after | peak in laps 250 to 300 |
|---|---|---|---|---|---|---|
| stands still for .5 lap | mirror rule | 60 | 3.5 / 3.5 | 60; 5 / 8 | 4.6 / 5.6 | 3.5 / 3.5 |
| stands still for .5 lap | max repaired, good trim | 60 | 6.4 / 6.7 | 60; 0 / 8 | 6.6 / 8.4 | 6.4 / 6.7 |
| stands still for 2 laps | mirror rule | 60 | 3.5 / 3.5 | 60; 8 / 12 | 5.6 / 9.0 | 3.5 / 3.5 |
| stands still for 2 laps | max repaired, good trim | 60 | 6.4 / 6.7 | 60; 0 / 8 | 6.6 / 8.4 | 6.4 / 6.7 |
| half speed for 5 laps | mirror rule | 60 | 3.5 / 3.5 | 60; 10 / 11 | 5.6 / 7.1 | 3.5 / 3.5 |
| half speed for 5 laps | max repaired, good trim | 60 | 6.4 / 6.7 | 53; 0 / 20 | 7.1 / 101.1 | 6.4 / 151.1 |
| half speed for good | mirror rule | 60 | 3.5 / 3.5 | 0; - | 5.3 / 7.1 | 4.9 / 6.4 |
| half speed for good | max repaired, good trim | 60 | 6.4 / 6.7 | 52; 44 / 99 | 7.9 / 17.1 | 7.8 / 17.0 |
| dead, back after 27 laps, blank | mirror rule | 60 | 3.5 / 3.5 | 60; 33 / 47 | - | 3.5 / 3.5 |
| dead, back after 27 laps, blank | max repaired, good trim | 60 | 6.4 / 6.7 | 57; 33 / 49 | - | 6.4 / 283.1 |
| dead for good | mirror rule | 60 | 3.5 / 3.5 | 19; 69 / 98 | 10.5 / 16.9 | 4.3 / 10.1 |
| dead for good | max repaired, good trim | 60 | 6.4 / 6.7 | 60; 0 / 0 | 6.4 / 6.9 | 6.4 / 6.9 |
| joins late | mirror rule | 60 | 4.3 / 10.9 | 60; 4 / 15 | - | 3.5 / 3.5 |
| joins late | max repaired, good trim | 60 | 6.4 / 6.9 | 60; 6 / 55 | - | 6.4 / 6.7 |

<!-- end -->

### mirror-dead

Long-term steady state after a permanent single-robot failure on $7\times 7$ grids (60 held-out teams). From 200 laps post-failure onward, no team exceeded 4.3 laps. This reflects the permanent geometry of routing around the missing robot rather than a lingering transient: 3.5 laps when a corner or side midpoint is missing, 3.8 laps at other boundary sites, and 4.3 laps at most interior sites.

<!-- table mirror-dead -->

peak staleness (laps), median / worst over the teams that were in order before the loss

| method | teams | before | laps 0 to 50 after the loss | 50 to 100 | 100 to 150 | 150 to 200 | 200 to 750 |
|---|---|---|---|---|---|---|---|
| mirror rule | 60 of 60 | 3.5 / 3.5 | 10.3 / 19.8 | 7.9 / 13.5 | 4.3 / 11.4 | 4.3 / 5.9 | 4.3 / 4.3 |
| max repaired, good trim | 55 of 60 | 6.4 / 8.5 | 6.4 / 8.5 | 6.4 / 8.5 | 6.4 / 8.5 | 6.4 / 8.5 | 6.4 / 8.5 |

<!-- end -->

### mirror-parts

Ablation study removing one clause at a time from the mirror rule (referring to lines 4, 8, and 7 of the specification in [`PROTOCOL.md`, §9](PROTOCOL.md#9-square-grids-the-mirror-rule)). Lines 6 and 10 matter only under mismatched clocks, colliding plan IDs, or degraded robots.

<!-- table mirror-parts -->

| 7 x 7, 2% noise | settled after: median / worst | peak staleness: median / worst | not informed, or above 600 min | U-turns per robot; most of any robot |
|---|---|---|---|---|
| the rule | 22 / 46 | 3.5 / 3.5 | 0 of 100 | 1.9; 9 |
| no farewell lap | 33 / 76 | 3.5 / 3.5 | 0 of 100 | 2.0; 9 |
| no search for a missing neighbour | 23 / 198 | 3.5 / 3.5 | 5 of 100 | 1.9; 9 |
| no speed reserve | - | - | 100 of 100 | 7.9; 36 |

<!-- end -->
