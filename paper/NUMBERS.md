# Where every number in which-way-round.pdf comes from

Paths are relative to the top folder of the repository. Short names:

| short | file |
|---|---|
| ST | `docs/STATEMENTS.md`, with the number of the statement or the section |
| PL | `docs/PLANNER.md` |
| ON | `online/README.md` |
| PR | `online/docs/PROTOCOL.md`; the numbers come from the files in `online/results`, named in brackets, and all rows stand in `online/docs/ALL_TABLES.md` |
| RO | `robotarium/README.md` |
| GC | `gcs/README.md` |
| PA | `docs/PRIOR_ART.md` |
| DATA | `paper/figures/data` |

"Cha and Shell" is the IROS 2026 paper itself. This list was made by hand. Numbers that appear twice in the paper are listed where they appear with their conditions; the page-one table points there.

## Commands

All from the top folder unless a `cd` says otherwise. Python 3 with numpy, scipy and matplotlib; those marked C++ also need a compiler. A name in square brackets is a table of [online](../online): `cd online; python -m expresswaves_online show NAME` prints it, `run NAME` computes it again.

| what | command | time |
|---|---|---|
| all statements, C++ | `python checks/run_all.py` | 6 to 12 minutes on two shared cores |
| the twenty robots of Section 3 | `python paper/scripts/worked_example.py` | seconds |
| Table 1 | `python checks/s9_limits.py` | about 12 seconds |
| Table 2, from the saved runs | `python paper/scripts/table_online.py` | seconds |
| Table 3 and the counts of Section 5 | `python checks/paper_setting_planner.py table` | seconds, from the saved runs |
| Table 4 | `python checks/grids_planner.py --table` | seconds, from the saved runs |
| Table 5, upper part, C++ | `python checks/s18_four_loops.py` | part of run_all |
| Table 5, lower part, and Fig. 1 | `cd robotarium; python four_loops.py study` (saved: `robotarium/four_loops.csv`) | 45 to 90 minutes; needs the simulator, see RO |
| the loops of Fig. 4 of Cha and Shell | `cd robotarium; python two_loops.py study` (saved: `robotarium/two_loops.csv`) | 10 minutes; needs the simulator, see RO |
| Figs. 1 to 5 | `cd paper/scripts; python fig1_four_loops.py`, `fig2_grids.py`, `fig3_waves.py`, `fig4_price.py`, `fig5_size.py` | seconds, Fig. 4 longer; `python fig4_price.py draw` redraws it from the saved data. No plotted value is typed in |
| the graph of convex sets | `cd gcs; python example.py` | half a minute |
| the paper | `./reproduce.sh paper`, or `cd paper; latexmk -pdf which_way_round.tex` | seconds |

## Page one

| words | source |
|---|---|
| "though this may be chosen to be either clockwise or anticlockwise" | Cha and Shell, Section III, in brackets |
| max-consensus fresh, couriers deviate least and have the oldest news | Cha and Shell, Section V-C and Fig. 8 |
| all four robots of Fig. 9 point the same way round | the photographs; ST S18. Their text does not say which way the robots turn |
| the run in Fig. 9 used couriers | Cha and Shell, Section VII and caption of Fig. 9 |
| .55 instead of 1.03, .85 instead of 1.18; all 24; .30 m | ST S18, see Section 2 below; both teams from the best places found: ST S18, first table, and the head of `robotarium/four_loops.py` |
| max(k,m)/2, equal circles, all at top speed; no strategy does better | ST S12; proof in Appendix A |
| (k+m)/2 − ¾; nearly twice as many on large squares | ST S12: ratio .53 at 15 × 15, tends to 1/2 |
| 30 to 35% | ST S13, see Section 2 below |
| 6W/ε; factor K at most, except in short rows and where almost everybody prefers top speed; less than one extra lap | ST Section 1, S2, S3 (condition K ≤ half the sum of 1 − w_i/W), S4; proofs in Appendix B |
| 10,000 robots: 17.5W against 3,034W | Section 4 below |
| 30%: .52 against .62, 79 of 80; 20%: 68; twice the age: .15 against .54; 10% or less | ST Section 2; see Section 5 below. A win is at least 1% less deviation |
| 225 loops: waves win from 10% on, five of five teams | PL "Patrol grids"; `checks/grids_planner.csv` |
| .60, 40% of the meetings lost | ON "Which method for which radio"; PR 7, "timetables of whole laps" [poor-radio]: .595 to .599 |
| 299 instead of 188 of 300 | PR 5 [connected] |

## Fig. 1, on page one

| number | source |
|---|---|
| which team is drawn | first controller, seed 0, with noise: runs main_024 and main_025 of `robotarium/four_loops.csv`, 4 laps from 620 s on. Its ages round to the same values as the medians over twelve teams |
| the curves, DATA/fig1_four_loops.csv | cut from the recorded positions, which are too large for this repository: `cd robotarium; python four_loops.py study main` makes them again, then `cd paper/scripts; python fig1_four_loops.py export` cuts out what is drawn |
| the times of the meetings: 0, .26, .48, .76 and 0, 0, .27, .28 | DATA/fig1_four_loops_map.csv, same runs. In the turned team robots 2 and 3 meet .004 laps before robots 1 and 4; this is printed as 0 |

`docs/media/four_loops.gif`, the moving picture in the README, shows the same loops and places in ideal motion without noise; `python docs/media/make_four_loops_gif.py` makes it from `robotarium/four_loops.py`.

## Section 1

| number | source |
|---|---|
| gap .02, range .25, in loop radii | ST S13 and Section 2; our calibration |
| deviation counted from the starting speed | Cha and Shell, Section V-B; ST Section 0 |

## Section 2, Fig. 2

| number | source |
|---|---|
| Theorem 1; 1 + (k−2)/2 = k/2 | ST S12; Appendix A |
| fractions in Fig. 2(a), 2 and 3 1/4 | DATA/fig2_grids_news.csv; ST S12 |
| .67, .56, .53 at 3 × 3, 7 × 7, 15 × 15 | max(k,m)/(k+m−1.5), ST S12 |
| same turn 2.84, 4.96, 7.59, 10.59; opposite turns 1.85, 3.35, 5.35, 7.35; limit 1.64, 2.90, 4.59, 6.27 | ST S13, table: 2.836, 4.961, 7.586, 10.586; 1.846, 3.346, 5.346, 7.346; 1.639, 2.902, 4.586, 6.270; DATA/fig2_grids.csv |
| the dots of Fig. 2(b), 2.84 to 10.59 | `checks/grids_phases.csv`, played by `checks/opposite_turns.py`: the best that a search found, not proved best |
| 35, 33, 30, 31% | quotients of these |
| .154 laps lower | ST S13a: .1542 |
| about 410 robots a side | ST S13d, computed |
| four loops 1.03 to .55, 1.18 to .85, twelve teams, a second controller with twelve; the teams differ in preferred speeds, starts and noise | ST S18; RO "Set-up"; medians of `robotarium/four_loops.csv`, part main with noise: 1.034, .551, 1.179, .850; second controller 1.031, .546, 1.175, .848 |
| a quarter of a lap later | DATA/fig1_four_loops_map.csv: .27 and .28 |
| block of 4 × 2: 1.83 to 1.34, 2.17 to 1.84 | ST S18; the same file, part block |
| barrier certificate: default .32 m, ours .155 m and never needed | RO, "Warning about the barrier certificate"; column `barrier_steps` |
| 47 of 48 teams | ST S18; the same file, part random |
| .03 lap: .58, .89; .05 lap: one of twelve | ST S18; the same file, part places: largest values .584 and .887 |
| .24 to .38 m about a third or more, .39 and .40 m 10 to 11%; 2 cm more than the gap | ST S18, table by range; Table 5 |
| crossing loops .90 to .64, .40 to .22; .02 and .05 lap; random starts; deep overlap | ST S18b (simulator .90, .64, .41, .23); worst peak with errors of .02 lap .65 (same turn .91), of .05 lap .89 against .95: printed by `checks/s18_four_loops.py`: .645, .891, .951 |
| row of 11: 2.1% | ST S14: .115 of 5.46 laps |
| honeycombs 18 to 29%, two to six rings | ST S15a |
| n/2 on rows and trees | ST S15b |
| 55 layouts; 36, 14, five | ST S15d |
| .04 and .15 lap | ST S13, S14: .0395 and .1542 |
| mean broadcast times in earlier work | PA Section 6b; ST S12, Credit |

## Section 3, Fig. 3

| number | source |
|---|---|
| 1 lap from pair to pair; 3W/K; 4W/K; K-1 and K laps | ST S2 |
| twenty robots: 2W, 12 laps, 10, 5.33W, 6W, W/6; the waves cross at the first pair | `paper/scripts/worked_example.py` |
| 16 robots, 13 laps, least 8, six laps, 3.12W, 1.92W, 361 of 1,001 teams | `paper/scripts/fig3_waves.py`, which prints the 361 and plays the timetable from positions before it draws; DATA/fig3_waves_deviation.csv. Preferred speeds uniform in .35 to 1.5, divided by the fastest; contacts half a lap apart |
| slightly more gain in the other 640 teams | waves / slowed: median .62 in the 361 (5 to 95%: .50 to .81), .57 in the others, .59 in all; the worst of all is .98. The others are not drawn because their median preferred speed is above 8/13 W: their best common speed is often fresher than 13 laps, so the two sides would not have the same age |

## Section 4, Fig. 4

| number | source |
|---|---|
| Theorem 2 | ST S1 to S4; Appendix B |
| 3,836W, 3,034W, 17.5W, 7.7W; 7.1W, 5.7W, 6.7W, 3.2W; better from 40 robots on; 400 and 40 teams | DATA/fig4_price.csv; the table below |
| 7.8 to 8.9; 1.9 to 2.3 from 100 robots on; condition of (b) at K = 2 | ST Section 1, "How to read it"; it fails in 35 of the 40 teams of Table 1: half the sum of 1 − w_i/W over the inner robots is below 2 for all of seeds 0 to 39 (`team` in `checks/s9_certificate.py`) but five |
| .90 on 41 × 41, .83 on 61 × 61 | ST S17b: .898 and .826; `checks/s17_large_grids.py` |
| 57 robots, and why | ST S5, the text below the table; S5a (the two directions share one lap) and S5b (the corners of the range) |

Medians drawn in Fig. 4, news 10% older than the least possible:

| robots | ideal max-consensus | slowed | waves | proved least |
|---|---|---|---|---|
| 20 | 7.1W | 5.7W | 6.7W | 3.2W |
| 100 | 37.7W | 29.9W | 13.4W | 6.2W |
| 1,000 | 383W | 303W | 16.9W | 7.5W |
| 10,000 | 3,836W | 3,034W | 17.5W | 7.7W |

The curve of the waves starts at 20 robots, because there 10% are a whole lap. The limit drops at 20 robots, because below one extra lap S4 holds and above it only S3.

## Section 5, Fig. 5, Table 1

| number | source |
|---|---|
| .35 to 1.5 mHz, .4 or the preferred speed to 1.5 mHz, 1% of a lap, 2% of the range | PL "Eleven circles in a row"; ST Section 2; `checks/paper_setting_planner.py` |
| the unit of the horizontal axis of Fig. 5 | in (a) the peak that ideal max-consensus guarantees with the margins, 5.368 laps; in (b) that of opposite turns without margins, robots on time and with the full range |
| 68, 75, 79; 62, 69, 78 | ST Section 2. At 1.25 the saved runs count 78, a second study 77 and a repetition 75; the text takes the lowest count |
| medians .64/.69, .52/.62, .33/.57, .15/.54; by mean .46/.69; 4 and 15, 0 and 9 | `checks/paper_setting_planner.csv`; PL; Table 3 and Fig. 5(a) |
| stuck at about half | everybody at the median preferred speed; slowed common speed .54 at twice the age |
| Table 1; rows are 6.5, 7.5 and 8.5 laps over 5.5 | ST S9, table for 11 robots; `checks/s9_limits.py` |
| 72% and 45% | ST S9: .72, .72, .75 in the median, worst team .45, .55, .61 |
| 2% further off: 23%, up to 45% | ST Section 2; PL "Late robots". Measured with an earlier version of the planner; its program is not included |
| grids: five of five, 9%, 74%; 40, 58, 67%; no win up to 1.5 | PL "Patrol grids"; `checks/grids_planner.csv`; Table 4 |
| three of ten more teams of 49 at 1.5 | PL "Patrol grids"; not saved. `python checks/grids_planner.py --sides 4 7 --factors 1.5 --teams 15 --file more.csv` plans them again |
| eight robots: .41, 1.28, twelve teams, less than any common speed | RO, "Eight robots in a row: express waves", the indented quotation, and "What 'slowed' means"; `robotarium/results.csv`. Second setting .79 and 1.11: `robotarium/results.txt`, "waves against slowed to waves, mean" |

## Section 6, Table 2

| number | source |
|---|---|
| pairs that never met seem to be left out of Fig. 8 of Cha and Shell | `online/docs/SIMULATOR.md`, Sections 2 and 4; our reading of the published curve |
| 188, 299, 300 of 300; 125 of 300 (role-based: after 9,000 minutes) | PR 5 [connected]; no noise, 4,000 minutes, 360 laps of the fastest speed 1.5 mHz |
| 112 gained, 99 with a tie; one lost | `online/results/connected.csv`, max-consensus and max repaired compared seed by seed (seed 181 is the one lost). The net counts are 111 and, among the teams with a tie, 98 (19 of 118 connected before, 117 after; ON): the lost team is one of these, so 99 were gained |
| "persistent phase offset"; ten and nine runs | Cha and Shell, Section V-C |
| the age looks normal if pairs that never met are left out | `online/docs/SIMULATOR.md`, Sections 2 and 4 |
| 0 to 6%; the four additions | PR, "Names in the tables" at the start; `online/docs/SIMULATOR.md`, Section 4 |
| in the end every team connects | ST S16, proved, with the list of ratios |
| grids: 1.9, 3.5, 5.6; 3.3, 6.4, 10.5; 100, 100, 40 teams; 15, 22, 29 laps; about two U-turns (1.6 to 2.2) | PR 9 [mirror-grids]: 2% speed noise, 5% reserve |
| 5% noise with 5% reserve: 11.7 against 6.5; reserve of twice the noise; 40% of the meetings lost: 17.4 against 13.0, no team lost | PR 9 [mirror-trouble], 7 × 7, 60 teams |
| told the directions: starts later, loses more | PR 9 [mirror-grids]: 32, 52, 87 laps |
| waves K = 4: .78, 90% of 150 teams; K = 2, K = 3 (1.15 and .92) | PR 6 [frontier], calibrated family, no noise, robots launched together |
| 600 minutes are 54 laps | at 1.5 mHz, the largest preferred speed drawn |
| Table 2, all rows; 595 and 590 are the teams in working order before | `paper/scripts/table_online.py` from `online/results/patience.csv` and `online/results/trouble.csv` |
| whole laps: .60, 800 runs (200 teams, four cases of loss), .92, one cut | ON; PR 7 [poor-radio] |
| first setting: 10 to 18% fresher, .81 to .82 | ON; PR 7 [poor-radio] |
| late teams of 200: 32 (rival 15), 55, 200 (rivals 162 to 200) | PR 7 [poor-radio] |
| about a second | ON |

## Section 7

| number | source |
|---|---|
| peak 3.6, .557W, .84W | GC; `gcs/example.py`, unit of speed: top speed |
| 0, .26, .07 and .31, .43, .38; eight robots, eleven teams | GC, table "Sizes, times", seeds 200 to 202 |
| division by the period | GC, "How it relates" |

## Section 8

| number | source |
|---|---|
| credits, sources not read in full | PA Sections 1, 4, 5, 6, 6b and 8 |
| under 14 minutes | RO: runs of 780 s, with start-up 799 to 808 s |

## Appendix

| number | source |
|---|---|
| Appendix A | ST S12 |
| Appendix B | ST S1 to S4 |
| Table 3 | `checks/paper_setting_planner.csv`; PL "Eleven circles in a row". The wins by peak stand in Fig. 5(a) |
| Table 4 | `checks/grids_planner.csv`; PL "Patrol grids". Plans with equally many laps are at least 1% gentler in 5 and 3 of 5 teams of 16 at 1.1 and 1.2 and are not counted |
| Table 5, above | ST S18, table by range (more ranges there) |
| Table 5, below | `robotarium/four_loops.csv`, parts main and places, first controller with noise; medians and largest values of twelve teams |
