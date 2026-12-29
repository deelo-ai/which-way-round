# Nobody in charge: rules and protocols without a planner

Robots drive on closed loops, never stop, and exchange news only when they meet. What can they do if nobody plans centrally? This folder is the part of the [companion](../README.md) to J. Cha and D. A. Shell, *Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets* (IROS 2026), that answers this, by simulation. It contains

* **the IROS paper's rules, re-implemented** (average- and max-consensus, role-based accommodation; not the authors' code), and **a repaired max-consensus**, the strongest simple rule we could build;
* **a leaderless protocol** that takes robots from "knows nobody" to a timetable of express waves, tested with noise, drifting clocks, halts, lost robots and lost meetings;
* **timetables of whole laps for a poor radio**, which the robots of a row compute by themselves within that protocol, and a self-test with which a robot finds out that it has become slow;
* **the mirror rule** for square grids: robots find out by themselves to turn opposite ways, which nearly halves the age of the news there;
* **two simulators** that share no code, and every table of the documents as **one command**, with the saved full runs.

| to | read or run |
|---|---|
| see it work, 10 to 30 s each | `python examples/repaired_consensus.py`, `examples/mirror_rule.py`, `examples/poor_radio.py` |
| take one rule home | the class at the top of [examples/repaired_consensus.py](examples/repaired_consensus.py): nothing but Python |
| choose a method | [the table below](#which-method-for-which-radio) |
| know how it works, what is proved, what was measured | [docs/PROTOCOL.md](docs/PROTOCOL.md); every table in full: [docs/ALL_TABLES.md](docs/ALL_TABLES.md) |
| know how close our model is to the IROS paper's figures, or run your own loops and rules | [docs/SIMULATOR.md](docs/SIMULATOR.md) |

All commands on this page start in this folder. Theorems are in [../docs/STATEMENTS.md](../docs/STATEMENTS.md); timetables made by a central planner come from the package [`../expresswaves`](../expresswaves).

**Words.** *Staleness* is the age of the oldest news any robot has of any other. *Deviation* is the sum over the robots of |speed - preferred speed|. A team is *above 600 minutes* if its staleness is so at some time of the judged window (the last 1500 to 9000 minutes of a run, see each table), and *cut* if it is so for at least half of the window.

## The remark that may be useful at once

On chains like those of the IROS paper's Fig. 8, published max-consensus sometimes splits a team in two for ever: two robots become equally fast but stay out of phase, and never meet again. In our model such runs would not show in the staleness as we believe Fig. 8 plots it, because pairs that have never communicated seem to be left out. Four local additions remove most of these cases: a small random lowering of the entry speed, a phase trim after each meeting, a common speed cap, and a phase hold. In our model of the IROS paper's teams **299 instead of 188 of 300 teams connect** within 4000 minutes, at about the same staleness.

**Where the gain comes from.** The preferred speeds of the IROS paper lie on a 0.0001 Hz grid, so they often tie. The repair gains 112 teams and loses one. Of the net gain of 111, 98 have two or more equally fast fastest robots (117 instead of 19 of 118 connect), 13 do not (182 instead of 169 of 182). With 11 robots and speeds that never tie the repair connects *no more* teams: both rules leave 1 to 2% out of contact within that time. There it pays off under speed noise (2%: 1 instead of 21 of 100 teams cut) and after halts.

```
# both rules in a tiny simulator, with and without a halt; 15 s
python examples/repaired_consensus.py
# the same class in our simulator, 300 teams; 10 s
python examples/repaired_consensus_in_simulator.py
```

The second prints 188 and 297: the class draws other random numbers than the table (299), and its three missing teams connect only after 3500 to 6600 minutes.

**The repair is no cure for everything.** With nearly equal preferred speeds up to a fifth of the teams stay out of contact. On graphs with loops it loses more. **Where some neighbours turn opposite ways its trim drives teams apart: leave it out there** ([PROTOCOL.md](docs/PROTOCOL.md), sections 4 and 7).

## Which method for which radio

| the radio | robots in a row or a ring | trees, graphs with loops |
|---|---|---|
| up to about 10% of the meetings lost | express waves, K = 4 to 6 laps per period, 5% speed reserve (`"waves, 5% reserve"`) | the same |
| more than that lost, also in bursts | timetables of whole laps (`"whole laps, gentle"`) | waves with K = 3 or 4 |
| any radio, and news must be as fresh as possible | all robots turn the same way: repaired max-consensus, `"max repaired, trim used up"`; it deviates about twice as much, and a few teams lose contact. For other turns see the next column | all robots turn the same way: the same. **Some neighbours turn opposite ways: not this rule.** With 40% of the meetings lost 33 to 56 of 100 such teams are cut, with the plain trim 79 to 90. Then `"max repaired, no trim"` (1 to 3 of 100 cut), or with a reliable radio waves with K = 3 |

The names are those of `methods.METHODS`. None of these methods needs a leader, a planner or a shared clock. On square grids see the mirror rule ([PROTOCOL.md](docs/PROTOCOL.md), section 9). If a robot may become slow, switch the self-test on (`self_test=1`; whole laps have it on); it reports losses of about 15% or more.

With 40% of the meetings lost in long bursts nothing we have works well: with every method most teams have news older than ten hours now and then. Bursts were measured in rows only.

**Whole laps.** Every robot drives a whole number of laps per period, and neighbours meet several times per period, so a lost meeting costs a lap and not a period. The robots compute the timetable themselves from the preferred speeds they have heard of: about a second for 11 robots, half a minute for 40, the most we allow.

On 200 fresh teams of 11, in four cases (20 and 40% lost, singly and in bursts of three laps), they deviate **.60 times as much as the best common speed that is equally stale** (median; less in all 800 runs, worst .92). Waves reach .79 to .92, and .69 to .80 at their best (`"waves, 5% reserve, no waiting and no search"`), with news of the same age.

*Limits.* The setting was chosen on other teams, after a first one had been measured: `"whole laps"`, with news 10 to 18% fresher and a ratio of .81 to .82, worse than waves at their best. One of the 800 runs ended cut, none at the first setting; there it happened on other teams, with 40% lost in bursts, in about one of a hundred. Most runs have 11 robots; rows of 5, 20 and 40 (ratio .60 to .64; 10 teams of 40) and rings were tried with single losses only. With a reliable radio waves are fresher or deviate less. After a robot dies or becomes slow some teams have old news for hours before they recover.

## What came out

| question | answer |
|---|---|
| freshest | if all robots turn the same way, repaired max-consensus, also with up to 10% speed noise, after halts, and with lost meetings. Noise and halt tolerance are not advantages of waves. If some neighbours turn opposite ways it depends, see above |
| least deviation at moderate staleness | waves with K >= 4. At 11 robots and up to 5% noise, K = 4 with 5% reserve has a little under half the deviation of the repaired rule for 43 to 49% more mean staleness; K = 6 with contact regions and 3% reserve has 36 to 41% of it for 46 to 52% more |
| against max-consensus slowed to the same staleness | at 11 robots in a row waves save 17 to 29% of the deviation at K = 4 and about 40% at K = 6, in the mean and in most teams, not in all. K = 1 *is* a slowed max-consensus, K = 2 is worse than slowing down, K = 3 about a tie. Centrally timed waves with K = 3 win in 98% of random teams of 30 robots and in all tested teams of 100 and more ([STATEMENTS.md](../docs/STATEMENTS.md)) |
| connection | with K >= 4 every wave team was informed and stayed below 600 minutes at the end of our start-up runs and on trees and loops (without lost meetings); the repaired rule loses some teams, the published one many |
| is the published rule safe? | yes, in the end every team connects (proved), if nothing goes wrong, no two robots tie for the fastest preferred speed, and no other preferred speed is a simple fraction of it such as 1/2 |
| lost meetings | with 40% lost, 600 rows: waves (K = 4) have news 284 minutes old, the repaired rule 163. **Cut: no wave team, 17 with the rule**. Above 600 minutes at some time: 50 and 34 |
| a robot that dies | is let go by the wave protocol only after 8 periods: on chains and trees 6.5 hours in the median with K = 4, 9.6 to 9.8 with K = 6; on graphs with loops it can take 28 to 34 periods. That is the price of patience with lost meetings |
| a robot that stays slow, at half speed for good | with the self-test no wave team passes 600 minutes; without it 187 of 600 do, none is cut. The repaired rule depends on its trim: 527 of 594 with the plain one, **none of 595** if the trim ends early. It then deviates three times as much as the waves with the self-test (4.8 against 1.6 mHz), with fresher news (125 against 143 minutes) |
| square grids | the mirror rule reaches a peak staleness of 1.9, 3.5 and 5.6 laps on 4 x 4, 7 x 7 and 11 x 11 loops, against 3.3, 6.4 and 10.5 for the best rule in which all turn alike, at about the same deviation. The gain comes from the opposite turning: max-consensus that is told the directions ends equally fresh, but starts later and loses more teams. The mirror rule needs a reserve of about twice the speed noise, falls behind when 40% of the meetings are lost, or 20% in bursts, and is of no use on rows |

What is *not* claimed: [PROTOCOL.md](docs/PROTOCOL.md), section 10.

## Install

Python 3.9+, numpy, a C++17 compiler. matplotlib only for the figure.

```
pip install -e .
ew-online list
```

The package is called `expresswaves_online` and does not depend on the planner `expresswaves`. `python -m expresswaves_online` is the same as `ew-online` and works in this folder without installing. Use an editable install (or `--results`) for the commands that read the saved runs in `results/`.

## Tables

```
ew-online list              all 36 tables, what each shows, how long its full run takes
ew-online show connected    print a table from the saved full run (all: every table)
ew-online run connected     compute it again and compare it with the saved run row by row
ew-online run all --quick   a subset of every table, compared; 1 to 3 minutes
ew-online figure fig8.png   the IROS paper's Fig. 8 with our curves
```

Full runs take about four hours in all with two processes. Some of the times that `list` gives are estimates from a busy machine. Two processes are the default (`--processes`); results do not depend on their number.

**Rounding.** On the machine that saved the runs (x86-64 with AVX2 and FMA, g++ 13.3.0) the results repeat digit for digit; we tried no other. Elsewhere sums are rounded differently and single runs may drift apart after a borderline meeting: with a plain `-O3` build about one quick row in ten changed.

## Files

| in `expresswaves_online/` | |
|---|---|
| `simulator.py`, `instances.py`, `timetables.py` | event-driven simulator, teams, centrally timed references on a chain |
| `protocol.py`, `methods.py` | the protocol and its rivals in one fixed-step world; every method and disturbance by name |
| `whole_laps.py` | the timetable of whole laps that follows from given preferred speeds, rows of up to 40 robots |
| `tables_*.py`, `runner.py`, `cli.py` | one entry per table; run, save, compare, print |
| `cpp/` | the C++ code of both simulators; `robot.hpp` is all a robot may know and do |
| `data/` | curves of the IROS paper's Fig. 8 as read from the vector art |

`docs/fill_tables.py` writes the tables into the three documents next to it. The saved full runs are in `results/`.

Tests: `pip install pytest scipy && python -m pytest tests` (5 to 10 minutes). `tests/test_protocol.py` tests the claims above.
