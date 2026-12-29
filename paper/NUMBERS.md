# Provenance of Every Number in `which-way-round.pdf`

This document traces every numerical claim, table, and figure in [`which-way-round.pdf`](../which-way-round.pdf) to its exact code or documentation source. All paths are relative to the repository root.

### Abbreviations

| Code | File |
|---|---|
| **ST** | `docs/STATEMENTS.md` (with statement or section number) |
| **PL** | `docs/PLANNER.md` |
| **ON** | `online/README.md` |
| **PR** | `online/docs/PROTOCOL.md` (table files in `online/results/` are named in brackets; full tables live in `online/docs/ALL_TABLES.md`) |
| **RO** | `robotarium/README.md` |
| **GC** | `gcs/README.md` |
| **PA** | `docs/PRIOR_ART.md` |
| **DATA** | `paper/figures/data/` |

"Cha and Shell" refers to J. Cha and D. A. Shell, *Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets* (IROS 2026). This provenance map was compiled by hand. Numbers that appear both in the page-one summary and later in the paper are documented where their full conditions appear.

## Reproduction Commands

Run all commands from the repository root unless a `cd` is specified. Requires Python 3 with `numpy`, `scipy`, and `matplotlib`; commands marked **C++** also require a C++ compiler. Names in square brackets denote tables in [`online/`](../online): `cd online; python -m expresswaves_online show NAME` displays saved values, and `run NAME` recomputes them.

| Target | Command | Approximate runtime |
|---|---|---|
| All theoretical statements (**C++**) | `python checks/run_all.py` | 6–12 min on two shared cores |
| 20-robot worked example (§3) | `python paper/scripts/worked_example.py` | Seconds |
| Table 1 | `python checks/s9_limits.py` | ~12 s |
| Table 2 (from saved runs) | `python paper/scripts/table_online.py` | Seconds |
| Table 3 & §5 counts (from saved runs) | `python checks/paper_setting_planner.py table` | Seconds |
| Table 4 (from saved runs) | `python checks/grids_planner.py --table` | Seconds |
| Table 5, upper half (**C++**) | `python checks/s18_four_loops.py` | Included in `run_all.py` |
| Table 5, lower half, & Fig. 1 | `cd robotarium; python four_loops.py study` (saved: `robotarium/four_loops.csv`) | 45–90 min (requires Robotarium simulator; see RO) |
| Fig. 4 crossing loops of Cha & Shell | `cd robotarium; python two_loops.py study` (saved: `robotarium/two_loops.csv`) | 10 min (requires Robotarium simulator; see RO) |
| Figures 1–5 | `cd paper/scripts; python fig1_four_loops.py`, `fig2_grids.py`, `fig3_waves.py`, `fig4_price.py`, `fig5_size.py` | Seconds (`fig4_price.py` takes longer; `python fig4_price.py draw` replots from saved CSVs; no values are hardcoded) |
| GCS worked example | `cd gcs; python example.py` | ~30 s |
| Compile PDF | `./reproduce.sh paper`, or `cd paper; latexmk -pdf which_way_round.tex` | Seconds |

## Page One

| Claim / figure | Source |
|---|---|
| *"though this may be chosen to be either clockwise or anticlockwise"* | Cha and Shell, §III (in parentheses) |
| Max-consensus is freshest; couriers deviate least and have highest staleness | Cha and Shell, §V-C and Fig. 8 |
| All four robots in Fig. 9 travel the same way | Photographs in Fig. 9; ST S18 (the text does not state directions) |
| Fig. 9 hardware run used couriers | Cha and Shell, §VII and Fig. 9 caption |
| 0.55 vs. 1.03, 0.85 vs. 1.18; all 24 teams; 0.30 m range | ST S18 (see §2 below); optimized starts for both sides in ST S18 (first table) and top of `robotarium/four_loops.py` |
| $\max(k, m)/2$ on equal circles at top speed; no strategy beats it | ST S12; proved in Appendix A |
| $(k + m)/2 - 3/4$; nearly $2\times$ on large squares | ST S12 (ratio 0.53 at $15 \times 15$, tending to $1/2$) |
| 30–35% reduction on grids with radio range | ST S13 (see §2 below) |
| $6W/\varepsilon$; factor $K$ limit except on short chains / near-top-speed teams; below 1 extra lap | ST §1, S2, S3 (condition $K \le \frac{1}{2}\sum(1 - w_i/W)$), S4; proved in Appendix B |
| 10,000 robots: $17.5W$ vs. $3{,}034W$ | See §4 below |
| 30%: 0.52 vs. 0.62, 79/80; 20%: 68/80; $2\times$: 0.15 vs. 0.54; $\le 10\%$ | ST §2 (see §5 below); a "win" means $\ge 1\%$ lower deviation |
| 225 loops: waves win from 10% upward, 5/5 teams | PL "Patrol grids"; `checks/grids_planner.csv` |
| 0.60× deviation with 40% lost meetings | ON "Which method for which radio"; PR §7 `[poor-radio]`: 0.595–0.599 |
| 299 of 300 teams connected vs. 188 of 300 | PR §5 `[connected]` |

## Figure 1 (Page One)

| Item | Source |
|---|---|
| Plotted team | First controller, seed 0, noisy: runs `main_024` and `main_025` in `robotarium/four_loops.csv`, 4 laps starting at 620 s (its staleness rounds to the 12-team medians) |
| Curves (`DATA/fig1_four_loops.csv`) | Extracted from recorded trajectories (too large for git): `cd robotarium; python four_loops.py study main`, then `cd paper/scripts; python fig1_four_loops.py export` |
| Meeting times: 0, 0.26, 0.48, 0.76 vs. 0, 0, 0.27, 0.28 | `DATA/fig1_four_loops_map.csv` (same runs; in the reversed team, robots 2 and 3 meet 0.004 laps before robots 1 and 4, rounded to 0) |

The animated GIF in the root README (`docs/media/four_loops.gif`) shows the same loops and phases under noiseless ideal motion, generated by `python docs/media/make_four_loops_gif.py` from `robotarium/four_loops.py`.

## Section 1

| Item | Source |
|---|---|
| Loop gap 0.02, radio range 0.25 (in loop radii) | ST S13 and §2 (our calibration) |
| Deviation measured from initial speed | Cha and Shell, §V-B; ST §0 |

## Section 2 and Figure 2

| Item | Source |
|---|---|
| Theorem 1; $1 + (k - 2)/2 = k/2$ | ST S12; Appendix A |
| Fractions in Fig. 2(a): $2$ and $3\frac{1}{4}$ | `DATA/fig2_grids_news.csv`; ST S12 |
| Ratios 0.67, 0.56, 0.53 at $3 \times 3$, $7 \times 7$, $15 \times 15$ | $\max(k, m)/(k + m - 1.5)$, ST S12 |
| Same turn: 2.84, 4.96, 7.59, 10.59; opposite turns: 1.85, 3.35, 5.35, 7.35; lower bound: 1.64, 2.90, 4.59, 6.27 | ST S13 table (exact: 2.836, 4.961, 7.586, 10.586; 1.846, 3.346, 5.346, 7.346; 1.639, 2.902, 4.586, 6.270); `DATA/fig2_grids.csv` |
| Fig. 2(b) data points (2.84–10.59) | `checks/grids_phases.csv`, replayed by `checks/opposite_turns.py` (best phases found by search, not proved optimal) |
| 35%, 33%, 30%, 31% reductions | Ratios of the same-turn vs. opposite-turn peaks above |
| 0.154 laps shorter than point contacts | ST S13a (0.1542) |
| Crossover near $410 \times 410$ robots | ST S13d (computed) |
| Four loops: 1.03 → 0.55 mean, 1.18 → 0.85 peak (12 teams + 12 with second controller) | ST S18; RO "Experimental setup"; medians of `robotarium/four_loops.csv` (noisy `main`: 1.034, 0.551, 1.179, 0.850; second controller: 1.031, 0.546, 1.175, 0.848) |
| Quarter-lap gap between pairs | `DATA/fig1_four_loops_map.csv` (0.27 and 0.28) |
| $4 \times 2$ block: 1.83 → 1.34 mean, 2.17 → 1.84 peak | ST S18; `robotarium/four_loops.csv` (`block` subset) |
| Barrier certificate: default 0.32 m vs. ours 0.155 m (never triggered) | RO "Warning about the barrier certificate"; `barrier_steps` column |
| 47 of 48 noisy random-start teams converged | ST S18; `robotarium/four_loops.csv` (`random` subset) |
| Phase errors: 0.03 lap (0.58, 0.89); 0.05 lap (1/12 fails) | ST S18; `robotarium/four_loops.csv` (`places` subset; max 0.584 and 0.887) |
| Ranges 0.24–0.38 m (~1/3+ gain), 0.39–0.40 m (10–11%); 2 cm above gap | ST S18 range sensitivity table; Table 5 |
| Crossing loops: 0.90 → 0.64 peak, 0.40 → 0.22 mean; 0.02/0.05 lap errors; random starts; deep overlap | ST S18b (simulator: 0.90, 0.64, 0.41, 0.23); worst peaks under 0.02-lap error 0.65 vs. 0.91 and under 0.05-lap error 0.89 vs. 0.95 (`checks/s18_four_loops.py`: 0.645, 0.891, 0.951) |
| 11-robot chain: 2.1% gain from reversing ends | ST S14 (0.115 of 5.46 laps) |
| Honeycombs: 18–29% worse (2–6 rings) | ST S15a |
| $n/2$ on chains and trees | ST S15b |
| 55 small layouts (36, 14, 5 breakdown) | ST S15d |
| Contact widths 0.04 and 0.15 lap | ST S13, S14 (0.0395 and 0.1542) |
| Prior simulated broadcast times | PA §6b; ST S12 "Credit" |

## Section 3 and Figure 3

| Item | Source |
|---|---|
| 1 lap per pair; $3W/K$; $4W/K$; $K - 1$ and $K$ laps | ST S2 |
| 20-robot worked example ($2W$, 12 laps, 10, $5.33W$, $6W$, $W/6$; waves cross at pair 1) | `paper/scripts/worked_example.py` |
| 16 robots, 13 laps, floor 8, 6 laps, $3.12W$, $1.92W$, 361 of 1,001 teams | `paper/scripts/fig3_waves.py` (prints 361 and replays timetable from positions before plotting); `DATA/fig3_waves_deviation.csv`. Preferred speeds $U[0.35, 1.5]$ normalized by fastest; half-lap point contacts |
| Slightly larger gain on the other 640 teams | Wave/slowed medians: 0.62 on the 361 teams (5–95%: 0.50–0.81), 0.57 on the other 640, 0.59 overall (worst 0.98). The 640 teams are omitted from Fig. 3 because their median preferred speed exceeds $(8/13)W$, so their optimal common speed is fresher than 13 laps (no equal-staleness match) |

## Section 4 and Figure 4

| Item | Source |
|---|---|
| Theorem 2 | ST S1–S4; Appendix B |
| $3{,}836W$, $3{,}034W$, $17.5W$, $7.7W$; $7.1W$, $5.7W$, $6.7W$, $3.2W$; crossover near 40 robots; 400 and 40 teams | `DATA/fig4_price.csv`; summary table below |
| Constants 7.8–8.9; empirical ratio 1.9–2.3 for $n \ge 100$; condition (b) at $K = 2$ | ST §1 "How to read it"; fails on 35 of 40 Table 1 teams ($\frac{1}{2}\sum_{\text{inner}}(1 - w_i/W) < 2$ for all seeds 0–39 in `checks/s9_certificate.py` except 5) |
| 0.90 on $41 \times 41$, 0.83 on $61 \times 61$ | ST S17b (0.898, 0.826); `checks/s17_large_grids.py` |
| 57-robot crossover and explanation | ST S5 (text below table), S5a (two directions share 1 lap), S5b (contact corners) |

Medians plotted in Fig. 4 at 10% extra staleness above $S^*$:

| Robots | Ideal max-consensus | Slowed common speed | Express waves | Proved lower bound |
|---:|---:|---:|---:|---:|
| 20 | $7.1W$ | $5.7W$ | $6.7W$ | $3.2W$ |
| 100 | $37.7W$ | $29.9W$ | $13.4W$ | $6.2W$ |
| 1,000 | $383W$ | $303W$ | $16.9W$ | $7.5W$ |
| 10,000 | $3{,}836W$ | $3{,}034W$ | $17.5W$ | $7.7W$ |

The wave curve begins at 20 robots (where 10% extra staleness reaches one full lap). The lower bound drops at 20 robots because S4 applies below one extra lap while only S3 applies above it.

## Section 5, Figure 5, and Table 1

| Item | Source |
|---|---|
| Speeds 0.35–1.5 mHz, limits $\min(0.4, w_{\text{pref}})$ to 1.5 mHz, 1% lap and 2% range margins | PL "Eleven circles in a row"; ST §2; `checks/paper_setting_planner.py` |
| Horizontal axis units in Fig. 5 | (a) Peak guaranteed by ideal max-consensus with margins (5.368 laps); (b) nominal full-range peak of alternating turns without margins |
| Win counts 68, 75, 79 (and 62, 69, 78 vs. varying-speed baseline) | ST §2 (at ×1.25, the three studies gave 78, 77, and 75; paper conservatively quotes the minimum, 75) |
| Medians 0.64/0.69, 0.52/0.62, 0.33/0.57, 0.15/0.54; mean-judged 0.46/0.69; counts 4 & 15 (0 & 9) | `checks/paper_setting_planner.csv`; PL; Table 3 and Fig. 5(a) |
| Common speed floors near half | Everyone at the median preferred speed (0.54× at $2\times$ staleness) |
| Table 1 (rows = 6.5, 7.5, 8.5 laps over 5.5) | ST S9 (11-robot table); `checks/s9_limits.py` |
| 72% median and 45% worst-case share of maximum saving | ST S9 (medians 0.72, 0.72, 0.75; worst 0.45, 0.55, 0.61) |
| 2% past margin: +23% median, up to +45% | ST §2; PL "Late robots" (earlier planner build; script omitted) |
| Grids: 5/5, 9%, 74%; 40%, 58%, 67%; 0 wins up to 1.5× | PL "Patrol grids"; `checks/grids_planner.csv`; Table 4 |
| 3 of 10 additional 49-robot teams at 1.5× | PL "Patrol grids" (unsaved; regenerate via `python checks/grids_planner.py --sides 4 7 --factors 1.5 --teams 15 --file more.csv`) |
| 8-robot Robotarium study: 0.41×, 1.28×, 12 teams, beats every common speed | RO "Eight robots in a row: express waves" and "How the slowed baseline is defined"; `robotarium/results.csv` (standard waves 0.79× and 1.11× in `robotarium/results.txt`) |

## Section 6 and Table 2

| Item | Source |
|---|---|
| Uncommunicated pairs appear omitted from Fig. 8 | `online/docs/SIMULATOR.md`, §§2 & 4 (inferred from digitized curve) |
| 188, 299, 300 of 300; role-based 125 of 300 (9,000 min) | PR §5 `[connected]` (noiseless, 4,000 min = 360 laps at 1.5 mHz) |
| 112 rescued (99 tied), 1 lost | `online/results/connected.csv` seed-by-seed comparison (seed 181 lost; net +111 overall, +98 among 118 tied teams: 19 → 117) |
| *"Persistent phase offset"*; 10 and 9 runs | Cha and Shell, §V-C |
| Disconnected teams look normal when uncommunicated pairs are omitted | `online/docs/SIMULATOR.md`, §§2 & 4 |
| 0–6% random entry offset; four local additions | PR "Method names in tables"; `online/docs/SIMULATOR.md`, §4 |
| Guaranteed eventual connection | ST S16 (proved, with excluded ratios) |
| Grids: 1.9, 3.5, 5.6 vs. 3.3, 6.4, 10.5; 100/100/40 teams; 15, 22, 29 laps; ~2 U-turns (1.6–2.2) | PR §9 `[mirror-grids]` (2% speed noise, 5% reserve) |
| 5% noise with 5% reserve: 11.7 vs. 6.5; $2\times$ reserve rule; 40% loss: 17.4 vs. 13.0, 0 lost | PR §9 `[mirror-trouble]` ($7 \times 7$, 60 teams) |
| Pre-assigned directions settle slower and lose more teams | PR §9 `[mirror-grids]` (32, 52, 87 laps) |
| Waves $K = 4$: 0.78×, 90% of 150 teams; $K = 2, 3$ (1.15×, 0.92×) | PR §6 `[frontier]` (calibrated family, noiseless, simultaneous launch) |
| 600 min = 54 laps | At 1.5 mHz (fastest preferred rate) |
| Table 2 (all rows; 595 and 590 connected pre-fault) | `paper/scripts/table_online.py` from `online/results/patience.csv` and `trouble.csv` |
| Whole-lap timetables: 0.60× across 800 runs (200 teams × 4 loss cases), worst 0.92×, 1 cut | ON; PR §7 `[poor-radio]` |
| Initial 1.45 setting: 10–18% fresher, 0.81–0.82× | ON; PR §7 `[poor-radio]` |
| Teams exceeding 600 min (of 200): 32 (baseline 15), 55, 200 (baselines 162–200) | PR §7 `[poor-radio]` |
| ~1 s local solve time | ON |

## Section 7

| Item | Source |
|---|---|
| Peak 3.6, $0.557W$ vs. $0.84W$ | GC; `gcs/example.py` (speed unit = top speed) |
| Relaxations 0, 0.26, 0.07 vs. optima 0.31, 0.43, 0.38; 8 robots, 11 teams | GC "Benchmarks and relaxation tightness", seeds 200–202 |
| Fractional objective (division by period) | GC "Comparison with Cha and Shell" |

## Section 8

| Item | Source |
|---|---|
| Attribution and seven unread sources | PA §§1, 4, 5, 6, 6b, and 8 |
| Under 14 minutes per Robotarium run | RO (780 s active + start-up = 799–808 s) |

## Appendix

| Item | Source |
|---|---|
| Appendix A | ST S12 |
| Appendix B | ST S1–S4 |
| Table 3 | `checks/paper_setting_planner.csv`; PL "Eleven circles in a row" (peak wins shown in Fig. 5(a)) |
| Table 4 | `checks/grids_planner.csv`; PL "Patrol grids" (equal-lap plans that are $\ge 1\%$ gentler in 5/5 and 3/5 teams of 16 at ×1.1 and ×1.2 are excluded from wave wins) |
| Table 5, upper half | ST S18 range table (additional ranges shown there) |
| Table 5, lower half | `robotarium/four_loops.csv` (`main` and `places` subsets, first controller with noise; medians and maxima across 12 teams) |
