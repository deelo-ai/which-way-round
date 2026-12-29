# Research log

How the results came about, what failed, and what is left to do. Everything is computed or simulated; nothing has run on real robots. To quote a result, use [STATEMENTS.md](STATEMENTS.md), which has every condition; labels such as S12 point there.

**Words.** *Age*: how old the oldest news is that any robot has of any other, at its *peak* or as a *time mean*. *Deviation*: how far the robots are from their preferred speeds, summed over the team. *Max-consensus*: robots that meet both take the faster of their two speeds, so in the end everybody drives at the fastest preferred one. *1.3x*: news may be 1.3 times as old as with max-consensus from the best starting places. *Waves*: robots hurry only while they carry news, once every K laps, and drive whole laps in between. *Same turn*, *opposite turns*: all robots circle the same way, or neighbours circle opposite ways. *Point contact*: robots talk only where their loops come nearest; otherwise they have a *radio range*. *The rival*: one common speed, slowed until its news is as old as ours.

## 1. The question, and how the work went

Cha and Shell (IROS 2026) show that robots on fixed loops must trade fresh news against their preferred speeds. We asked how good that trade can get. Waves came first, with the bounds S1 to S11, a planner and a method without a leader. Two rounds of automated review found false statements in them (Section 4). Then came five rounds of search for better ideas, all by automated means:

| round | lines of inquiry | what it brought |
|---|---|---|
| 1 | 8 | opposite turns on grids; plans with a margin for errors; our rival on grids had been too weak |
| 2 | 7 | the exact peak on grids, and the proof for point contacts; the four loops of Fig. 9; robots that find opposite turns by themselves |
| 3 | 4 | the four loops in the official Robotarium simulator; timetables for a poor radio without a leader; all small layouts |
| 4 | 4 | a computed limit for 11 robots; waves in a graph of convex sets; plans under noise |
| 5 | 3 | the crossing loops of Fig. 4; who drives where; a separate search for better plans |

Each idea went through the same steps:

1. *A cheap test* on a few teams. Most ideas ended here.
2. *Replay.* A separate program sees only the robots' positions and measures age and deviation.
3. *Fresh teams,* drawn after the method was fixed, where we could (see Section 3).
4. *Attack.* The result was rebuilt with separate programs that tried to break it: in round 1 for the most promising ideas, later for nearly every line of inquiry.

**The rival was made as strong as we could,** and this changed more results than anything else. Step by step we let the one common speed slow down until its news is as old as ours, start from the best places a search could find, choose turning directions, and keep the same safety margins as our plans. A second rival may also vary its speed inside the lap. Where nobody leads, the rival is a repaired max-consensus. With a poor radio it is tried at several speeds and with two ways of correcting positions, and whichever deviates least counts.

**Why it stopped.** The last two rounds changed none of the main findings. What is left mostly needs people (Section 7). No human has refereed any of this.

## 2. Hypotheses tested

| hypothesis | tested by | outcome | more |
|---|---|---|---|
| Hurrying only while carrying news beats slowing everybody down | plans for 80 teams of 11, and for grids | **Held in part.** At 11 robots clearly from 1.2x on; at 1.05x and 1.1x in only 4 and 15 of the 80 teams | STATEMENTS, Section 2 |
| The price of fresh news need not grow with the team | proof; teams of up to 10,000 | **Held** on rows with point contacts | S2, S3 |
| With less than one extra lap of age nothing beats one common speed | proof; attack by search | **Held** on rows and along one route in a tree, with point contacts. **Failed** on large grids | S4, S17 |
| Opposite turns make news fresher on square grids, at no cost in deviation | played from positions | **Held:** 30 to 35% against the best same turn found. They tolerate smaller errors | S12, S13 |
| Nothing beats opposite turns on square grids | proof; exhaustive search on small grids | **Held** with point contacts. **Failed** with a radio range from about 410 robots a side; open below | S12, S13d |
| Opposite turns are a good rule everywhere | honeycombs, trees, irregular maps, all small layouts | **Failed.** 18 to 29% staler on honeycombs; not best on 19 of 55 layouts | S15 |
| Turning robots round helps on the loops drawn in the IROS paper | official simulator, noise | **Held** for Figs. 9 and 4 as we read them, with agreed places. From random starts it is luck, and on crossing loops unsafe | S18, S18b |
| Waves can be fresher than any team at one common speed | rows of up to 1000, radio range | **Held** from 57 robots on; not at 11 | S5, S14 |
| Our plans for 11 robots are near the best possible | computed limit, point contacts | **Held in part.** At least 72% of the possible saving in the median, 45% in the worst team. Unknown with a radio range | S9 |
| Much better plans were missed | three searches, two written separately | **None found.** At 1.1x all agree on 6 of 6 teams; at 1.3x long searches save 2% more in the median, at most 14% (programs not included). No proof | STATEMENTS, Section 2 |
| A small margin makes plans robust | errors of up to 1% of a lap, 2% less range | **Held** inside the margin. In the official simulator with noise all 24 teams, and 12 more by a second program, kept the promised age; robots started on schedule. Just beyond the margin one late meeting raises the peak by 23% in the median, up to 45% (programs not included) | [PLANNER](PLANNER.md), "Late robots" |
| Waves tolerate noise better than one common speed | speed noise of 0 to 20% | **Failed** up to 10%: the repaired max-consensus is fresher and about as reliable. At 20% waves lose fewer teams | [PROTOCOL](../online/docs/PROTOCOL.md), 7 |
| Robots can agree on waves without a leader | 300 teams, several graphs, faults | **Held** in our simulator for K = 4. K = 2 is worse than slowing down | PROTOCOL, 5 to 7 |
| Robots can find opposite turns by meetings alone | grids of 16 to 121 | **Held** with a good radio. Falls behind if noise is as large as the speed reserve, with 40% of the meetings lost, or with 20% lost in bursts. No use on rows | PROTOCOL, 9 |
| Published max-consensus can split a team so that the parts never exchange news again | 300 teams; proof | **Held in part.** It keeps news flowing through the whole team in 188 of 300 teams if speeds come from a fixed list, our repair in 299. Without errors, ties and simple speed ratios it always connects in the end | S16; PROTOCOL, 5 |
| Waves survive a poor radio | 20 and 40% of the meetings lost | **Failed** for plain waves: much older news. **Held** in rows for timetables of whole laps, where neighbours meet several times per period; not with 40% lost in bursts | PROTOCOL, 7 |
| Waves fit into a graph of convex sets | small teams in a row | **Held in part.** Each pair is given one meeting per direction of news. Rounding is not reliable from 8 robots on; our planner finds better plans | [gcs](../gcs/README.md) |

## 3. The experiments that carry the paper

Commands start in the top folder. ONLINE stands for `cd online; python -m expresswaves_online run`; with `show` for `run` it prints the saved result.

| experiment | teams, and which were fresh | program |
|---|---|---|
| Row of 11, radio range, margins, two rivals | 80. Results of 39 were seen while the planner was still changing; the other 41 alone give 36, 40, 41 wins at 1.2, 1.25, 1.3x | `checks/paper_setting_planner.py full` |
| Row of 11, point contacts: limit for every strategy | 40, 40 and 10, at three allowed ages | `checks/s9_limits.py` checks the saved limits and plans; the search for them is not included |
| Grids of 16, 49, 121 and 225 robots, margins | 5 per size; the search had been tuned on rows of 11, 30 and 60 | `checks/grids_planner.py` |
| Price of fresh news, rows of 10 to 10,000 | 400 per size, 40 from 3,000 robots on; nothing tuned | `paper/scripts/fig4_price.py` |
| Opposite turns: exact values, attacks | none: all robots drive alike | `checks/s12_opposite_turns.py`, `checks/s13_radio_range.py` |
| All 55 layouts of 2 to 6 circles | none: all robots drive alike | `checks/s15_small_layouts.py` |
| Four loops of Fig. 9, official simulator | 12, and 12 others with a second controller | `robotarium/four_loops.py study` |
| Two crossing loops of Fig. 4, official simulator | 12 | `robotarium/two_loops.py study` |
| Eight robots in a row, waves, official simulator | 12; settings chosen on draws 0 to 3 | `robotarium/code/study.py` |
| Who connects, 11 robots, no noise | 300 | ONLINE `connected` |
| Waves against the slowed repaired rule | 150 | ONLINE `frontier` |
| 40% of the meetings lost; one robot at half speed | 600 each; the rule for giving up a neighbour was set on other teams | ONLINE `patience`, `trouble` |
| Whole laps for a poor radio, row of 11 | 200 fresh ones, the same in all four cases of loss. The setting quoted (.60 of the rival's deviation) was chosen on other teams, after the result of a first one (.81 to .82) was known | ONLINE `poor-radio` |
| Opposite turns found by meetings alone | 100, 100 and 40; not used while the rule was built | ONLINE `mirror-grids` |
| Waves in a graph of convex sets | one example; eleven teams of 4 to 11 | `gcs/example.py`, `gcs/sizes.py` |

`./reproduce.sh full` repeats all of these but `gcs/sizes.py`. [NUMBERS.md](../paper/NUMBERS.md) traces every number of the paper.

## 4. What we got wrong and corrected

Claims we made on the way and had to withdraw. The first group cost us most.

*The rival was too weak*

- "Our plans beat one common speed on grids": it had not been allowed to choose directions. With opposite turns it wins most of those comparisons when little extra age is allowed.
- "11 robots: 22, 28, 36 of 40 teams": plans with a margin met a rival without one.
- "With one robot at half speed the rival loses most teams": only with its first phase correction. With a better one it loses none, if the robot stays slow and no meetings are lost.

*The claim was too wide*

- "Nothing beats opposite turns": with point contacts only.
- "Opposite turns halve the age of news": on large squares, against the published rule. Against the best same turn found it is about a third.
- "On square cells let neighbours turn opposite ways": on full rectangles. On other outlines the same turn is often better, sometimes a third plan.
- "Below one lap of slack one common speed is optimal": not on grids.
- "Plans fail when robots are up to 1% of a lap late": only plans without a timing margin.
- "The graph of convex sets finds waves without being told": it is given one meeting per pair and direction of news.

*We gave up too early*

- "No gain from whole-lap timetables on 11 × 11 grids": a better search gives 2 to 8% on four teams (program not included).
- "Overlapping circles give nothing": right only for rows.
- "News for one base only gives no gain": right only for a base in the middle of the row (a few percent at 1.3x).
- "Robots that change loops give no gain": right only with a perfect radio. For these three see Section 6 and S18b.

*A statement was wrong*

- "The published patrol rule takes about k laps" on k × k loops: a misquotation. Acevedo et al. prove at most (k+m)/2 − ¾ on k × m; that it is reached is ours.
- The first wordings of S1 to S11 were false or incomplete in places. They show which conditions matter:

| wrong, or said too broadly | right |
|---|---|
| S2 for robots that "can run at speed W" | false with the S* of S1 if some can go faster than W; S* is tied to W |
| S3 and S4 for "point contacts at any phases" | false if the two contacts of an inner robot coincide; S3 has a form for that case, S4 has not |
| S4 without saying where; on grids "a warning, not a counterexample" | true on chains and along one route in a tree; S17b is a counterexample on large grids, with point contacts at zero slack |
| below one extra lap "the best strategy is slowed max-consensus" | one common speed; it is a slowed max-consensus if top speed is the fastest preferred speed |
| S5a without a condition on the patch, later with "at most one lap" | the patch must extend less than one lap across the diagonal |
| S5b with an unspecified "centre" | the midpoint of two mirror-image extreme corners; another centre can exceed the formula (5.12 against 5.00) |
| S6 without "different phases" | the cap on deviation fails for coincident contacts |
| S7: exact lap rates "at the cost of S2"; one common speed at the same peak 3.0 and 6.0 at 11 and 30 robots | the cost is S7(c); 2.11 and 5.75, because the best common speed is often faster than needed. Exact lap rates still deviate less |
| S9: the first program overlooked some cells; the argument for "any strategy" had a gap; one common speed costs .794W in the four-robot example | program and argument repaired, factors recomputed and confirmed by the second program (small changes); .991W |
| S10: "one lap more for any separating robot" | false in general graphs; S10a |
| "best timetable found" at K = 1.5 and 2 as a gain of the waves | one slowed common speed was missing in the comparison. It is exactly optimal for K < 2 and the best found at K = 2 in every listed team of S9 |
| "at 11 robots the advantage of waves is deviation" (S5b: 2.57 against 3.5 at top speed) | a slowed common speed has the same peak at 2.05. In 29% of random teams the waves do deviate less |

## 5. Tried and dropped

Most of the programs behind this section are not in the repository.

**Grids and other maps**

- *Waves from one hub, same turn:* errors of .002 laps raise the peak by 32 to 72%, and opposite turns do better.
- *Robots at a third or a quarter of the common speed:* the longer period costs more than the better fit saves (short searches).
- *One-way lanes, same turn:* 5.1 laps on 7 × 7, against 3.3 with opposite turns.
- *Robots or pairs that improve their places one at a time:* end near the published half-lap spacing, or lock the team apart.

**Eleven robots in a row; late robots**

- *More waves per period, all 1024 orders of crossing with one wave, longer annealing:* nothing better than the planner.
- *Meeting in the middle of each contact:* safe, but gives the gain away.
- *A smaller range as the only margin:* does not help robots that are late.
- *Waves at 5% speed noise without correction:* hold in 9 of 40 teams, a slowed common speed in 40.
- *Letting a late robot shift the common clock:* the team never settles. *Letting its partner wait for it:* nothing gained.
- *The Robotarium's default barrier certificate on the four loops:* keeps robots .32 m apart, so at .30 m of range nobody talks.

**Poor radio and start-up**

- *Calling meetings off once a wave got through:* no gain up to 1.4x.
- *Waiting at the contact until the neighbour comes:* the fastest start with a perfect radio, but robots stand still, and it is no longer fastest once 5% of the meetings are lost.
- *Giving up a neighbour after 3 periods instead of 8:* many live neighbours are dropped.
- *The peak of the repaired max-consensus with 40% of the meetings lost:* three programs gave three different values. Not settled, so it stands only in the [full tables](../online/docs/ALL_TABLES.md).

**Borrowed ideas.** Railways, traffic lights, fireflies, lifts and others were waves or phase patterns we already had, or gave nothing by estimate.

## 6. Side results that may be worth a student's time

Numbers without a named program or document come from tests that are not included.

- **Theorems with little or no room in the paper.** Few robots hurry at once (S6); every robot can keep exactly its preferred long-run lap rate (S7); trees with contact regions and different speed limits (S8); general graphs (S10).
- **Who drives where.** *Only if loops are alike and a preferred rate belongs to the robot,* which is not the task of Cha and Shell. With slow robots at the ends and a standard assignment step, waves deviate 22% less at 1.3x (median of 16 fresh teams of 11; 2 to 42%). [Example](../examples/who_drives_where.py); STATEMENTS, Section 2.
- **Robots that change loops at every meeting.** Another task: robots are interchangeable, one per loop. In a row of 11 with 40% of the meetings lost the mean age falls from 13.4 to 6.4 laps at the same lap rate. Without losses nothing is gained, on a star news gets older, and at 1.45 times the age timetables of whole laps are better. Paths cross, so timing becomes a matter of safety; and robots must change every time, not only when they hear nobody, or two may end on one loop. The manoeuvre is known ([PRIOR_ART.md](PRIOR_ART.md), 6c).
- **News for one base only.** Another task too. With the base at one end of a row, waves pay from about 2% extra age on: 10 to 20% less deviation at 1.02 to 1.2 times the least age, about 40% at 1.3 (medians). A wave towards a sink is known.
- **No shared clock while driving.** Two robots that meet set their clocks to the mean, a known method. Plans with a 1% margin held with clocks up to .3% fast or slow, and broke between .3 and 1%. Clocks started at most .2 s apart.
- **A late robot** should drive as fast as it can to the nearest whole-lap place of the unchanged timetable. In a copy of the simulator's motion model, with plans that had a timing margin of 1% of a lap, one stop of up to 10 s then cost at most one period of extra age, one time only; longer stops cost more ([robotarium](../robotarium/README.md#if-you-change-the-plan)).
- **A softer timing margin.** Ask only that partners are in range at some moment near the planned one. At the same deviation such plans withstand errors of 2.5 instead of 1.5% of a lap. This was measured, not guaranteed.
- **Four overlapping circles in a square,** centres 1.7 to 1.9 radii apart: the best mixed directions have .63 to .67 times the peak of the same turn.
- **The other maps drawn in the IROS paper.** On the triangle of Fig. 1 turning a robot round helps only in a narrow window of ranges; on that of Fig. 2 it gains 7 to 13%.

## 7. Open questions, best first

1. **Real robots.** Do the four loops, and the two crossing ones, behave as in the simulator, with the authors' own loops and talking range? See [robotarium/README.md](../robotarium/README.md).
2. **Couriers.** Our re-implementation of the role-based method connects only 125 of 300 teams, which may be our fault. A fair comparison needs the authors' code.
3. **Robot or loop?** To which does a preferred lap rate belong? Only the authors can say.
4. **Unread sources.** Five could contain part of S12: Liestman and Richards 1993, Hromkovič et al. 1995, Kortsarz and Peleg 1994, Farley and Proskurowski 1980, and Caraballo's doctoral thesis. Of Yu and Hsieh 2020 and Cohen and Kapchits 2009 we had only abstracts or excerpts ([PRIOR_ART.md](PRIOR_ART.md), 6b and 8).
5. **A lower bound on deviation** that is useful with a radio range, and any at all on grids.
6. **The least peak on square grids with a radio range,** from 2 × 2 to about 410 × 410. Opposite turns are the best we know, not proved best.
7. **Exactly one extra lap,** where S4 stops. Is one common speed still optimal for long rows? For some short ones it is not.
8. **Proofs for the methods without a leader.** That robots always reach a timetable, or always find the opposite turns, is only measured.
9. **A poor radio beyond rows and rings,** and 40% loss in bursts anywhere: no method we have copes.
10. **Small layouts.** With point contacts one common speed reaches the least peak on every layout of up to 8 square cells. On all?

More are in [STATEMENTS.md](STATEMENTS.md), Section 3.
