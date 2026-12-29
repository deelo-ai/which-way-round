# The leaderless protocol: from robots that know nobody to one timetable

Robots are launched at arbitrary phases and know only themselves. They find their neighbours by meeting them, pass news on, and agree on a timetable of express waves. There is no shared clock, the team size is unknown, and no single robot has to survive.

This document gives the rules, what is proved about them, and the measured answer to each question, including what speaks against the protocol. To choose a method, start with [online/README.md](../README.md#which-method-for-which-radio). Every table in full, with special cases, is in [ALL_TABLES.md](ALL_TABLES.md).

**In short**

* In a row of robots that all turn the same way, repaired max-consensus has the freshest news. Waves deviate less from the preferred speeds and keep contact.
* In a row of robots with a poor radio (20 to 40% of the meetings lost), timetables of whole laps are the best exchange of freshness for deviation. With 40% lost in bursts no method we have copes.
* On square grids the mirror rule nearly halves the age of the news.
* Use waves with K = 4 to 6 and 3 to 5% reserve, 15% if speed noise may reach 20%.

| section | |
|---|---|
| [1](#1-what-a-robot-may-know), [2](#2-state), [3](#3-what-a-robot-does) | the protocol |
| [4](#4-the-launch-bit-every-neighbour-within-4-laps-under-stated-conditions) | a mark at launch that bounds the time to meet all neighbours |
| [5](#5-start-up) | start-up; when published max-consensus is safe |
| [6](#6-freshness-against-deviation-and-against-simply-slowing-down) | is it better than simply slowing down? |
| [7](#7-disturbances) | speed noise, halts, lost meetings, dead and slow robots, other graphs; whole laps for a poor radio |
| [8](#8-trying-to-break-it) | random attacks, a second opinion by separate code |
| [9](#9-square-grids-the-mirror-rule) | grids: robots find opposite turns by themselves |
| [10](#10-what-is-not-claimed) | what is not claimed |

**Words.** *Staleness*: age of the oldest news any robot has of any other. *Deviation*: sum over the robots of |speed - preferred speed|. Times are in minutes or laps, deviations in mHz. **[proved]** = proved here or where the text points, **[measured]** = counted in runs.

**Two counts of teams with very old news.** A team is *above 600 minutes* if its staleness exceeds 600 minutes at some time of the judged window, the last 1500 to 9000 minutes of a run. It is **cut** if that holds for at least half of the window. With many lost meetings the two differ widely, because a team can have old news for some hours and recover. The tables of sections 4 to 6 print only the first, stricter count.

**Names in the tables**

| name | meaning |
|---|---|
| average-consensus, max-consensus | the rules of the IROS paper |
| role-based | the IROS paper's role-based accommodation, our re-implementation, not the authors' code ([SIMULATOR.md](SIMULATOR.md)) |
| max repaired | max-consensus with our four local additions: hold your own phase schedule, slow down a little after a meeting if you were ahead (the *trim*), agree on the smallest top speed too, enter with a speed lowered by a random 0 to 6%. The strongest simple rule we could build for robots that all turn the same way |
| ..., trim used up | the trim ends once half of the lead has been given back |
| ..., no trim | without the trim; the better form if some neighbours turn opposite ways |
| ..., slowed to 0.7 | everybody at .7 of the agreed speed |
| waves, K | express waves; K = period of the timetable in laps of the slowest robot |
| ..., reserve | share of the top speed that the timetable does not use |
| ..., regions | the timetable uses the width of the contact regions as a head start |
| ..., launch bit | see section 4 |
| ..., no waiting and no search | nobody waits at a missed meeting, nobody drives faster now and then to look for unknown neighbours |
| whole laps | the timetables for a poor radio, section 7 |

Unless a row says "no phase memory", every robot of every method holds its own phase schedule modulo whole laps and never drives faster than its own limit. Without that the frequency rules would lose for a reason that has nothing to do with the comparison.

## 1. What a robot may know

A robot is a C++ object (`cpp/robot.hpp`, in `../expresswaves_online`) that receives its own clock, its own phase, and copies of the messages of a robot in range at that instant. The world (`cpp/protocol_world.cpp`) holds everything else.

| known at launch | learned by meeting | never known |
|---|---|---|
| own loop, preferred speed, speed limits, id, random numbers, radio range; optional: one launch bit, the largest launch spread, one common pattern speed | who the neighbour is, where on both loops the contact lies, records of all robots passed on by others | global time, team size, whether discovery is complete, positions of robots out of range |

Assumptions: unique ids, fixed loops, instantaneous exchange while in range, own phase known (sections 7 and 8 drop the last two). Messages carry the whole map, one record per robot heard of.

**Two families of teams.** `random`: preferred speeds .35 to 1.5 mHz, and every robot's top speed equals the fastest preferred speed of its team. That is also what max-consensus has to find out; the code never uses it, but the number coincides. `calibrated`: fitted to Fig. 8 of the IROS paper, with the limit 1.5 mHz whatever the team, so without this coincidence. The results are the same there.

## 2. State

```
record[i] = (id, number, preferred, lo, hi,
             neighbours = list of (id, phase, half width, same way, live))
            the higher number wins
label     = (version, issuer, period, table, hash of the map)
            at launch: (0, own id, 2.7 laps * (1 + .25 random), no table)
            better: higher version; then more links in the table; then smaller issuer
table     = for every tree link {u,v}: the times at which the wave going u->v and the wave
            going v->u use it, and whether one meeting serves both
epoch     = my clock reading at the table's time 0
stamp     = how fresh that is, counted in periods by the issuer
link[j]   = the label it was agreed under, its two table times, the last and the next two
            appointments on my clock, misses in a row
            (with a timetable of whole laps, section 7: all its meetings of a period)
health    = only with the self-test of section 7:
            the speed I get as a share of the speed I ask for
```

**Slow sweep.** The table is played 4% faster during part of a cycle of 40 to 90 laps. The cycle is a hash of issuer and version, so everybody who holds the label computes the same. The reason: two clusters with *equal* periods can keep a fixed offset for ever and never meet, the same locking that separates teams under max-consensus. Different sweeps slide past each other.

## 3. What a robot does

```
every control step:
    an appointment is overdue: count a miss (a meeting resets the count);
        the next one is a period later
        16 misses (8 periods): the neighbour is lost: not live in my record, new record number
        2 misses or more, K >= 3: a second chance: both come by once more, 1.1 laps after
            the appointment, if no other appointment is lost by that
        but a link between two robots of the table that the table does not use
            is dropped without a word
    a live link of the table without appointment: take the times from the table
        # on a loop both ends can learn a table without meeting
    the map has been quiet for 1.5 periods and differs from the label's map: ISSUE
    drive so as to be at the planned phase at the planned time, within my limits
    partner not there: wait inside the contact arc, at most .12 lap,
        and only while the next appointment can still be reached
    alone: a random speed between .45 and 1 of my limit, redrawn about every 3.5 laps;
        with a launch bit: section 4

on a meeting:
    exchange (id, parent, label, map, epoch - clock, stamp);
        merge the maps, higher record number wins
    the other holds a different record of me with my number or a higher one: I was rebooted;
        my number becomes higher than that
    the other's label is better: take it with its epoch
    labels equal and the other's stamp fresher: take the other's epoch,
        shift all my appointments by the same amount
    appointments of our link: from the table;  else those we have under this label;
        none if the link only closes a loop;
        else the robot whose label it was gives them by the HOP RULE

HOP RULE (grows a cluster of unknown size):
    pass the arriving wave on after my crossing at top speed, let the opposite wave reach me
    in time, wait as little as possible so that both our legs are whole laps plus the gap
    within our limits, and give the waiting to the direction that has waited less

ISSUE (everybody computes the same from the same map; one acts):
    tree  = breadth first from the smallest id over links that both ends call live
            (in a row, with the setting for a poor radio: whole laps instead, section 7)
    table = best timetable for that tree (cpp/timetable.hpp: dynamic programme over the
            tree, state = time between the two waves in steps of 1/20 lap)
    I issue it if the first wave starts at me; after three attempts without news anybody may,
        at random: that robot may be the lost one
    the new wave leaves with my next old outgoing meeting;
        two issued at once: the label order decides

plan: the heaviest chain of appointments that can be reached one after the other;
    whole laps in between, as close to the preferred speed as possible, spent at random
    moments, now and then faster than preferred, so that a neighbour nobody
    has met yet is found
```

**When a neighbour is let go.** A robot counts the appointments missed in a row; one meeting that serves both waves counts twice. After 16, that is 8 periods, the neighbour is dropped from the map. A meeting resets the count. So does a new timetable that knows both robots but leaves their link out, once two appointments have been missed. That happens only on graphs with loops, because a timetable uses a spanning tree.

**Statement [proved].** Let the top speed be less than 5 K times the lowest one, and let a link have appointments. If the neighbour dies, and no new timetable that knows both robots leaves their link out, it is let go at most 9 periods after the last meeting (the slow sweep can stretch them by 4%), plus the time of .2 laps at the lowest speed, plus at most one period for every new timetable that comes in meanwhile. On chains and trees no timetable can leave the link out.

<details><summary><b>Proof</b></summary>

The link has two appointments per period, one for each wave, or one that counts twice. The robot goes on to the next one by its own clock, wherever it is, after a wait of .12 laps at top speed or .06 laps at the lowest speed, whichever is longer. It counts a miss each time, unless the last meeting was less than three such waits before the appointment. Under the condition three waits are shorter than a period, so this happens at most once per wave, with the first appointment after the last meeting. Within 9 periods each wave has 9 appointments, at least 8 of them counted. That makes 16. A new timetable that uses the link does not touch the count; it only moves the next appointment, by less than a period. On a tree the link is the only way between the two robots, so every spanning tree that contains both contains the link. ∎

</details>

With K = 4, 5% reserve and laps of 11 minutes, 9 periods are 7 hours.

**On graphs with loops the bound does not hold.** When a new timetable leaves the link to a dead robot out, the count is forgotten, and a later timetable that uses the link again starts from zero. In 200 teams each, 40 rings and 66 graphs with extra links took more than 9.4 periods, at worst 28 and 34, against 8.4 on trees ([table](ALL_TABLES.md#trouble)).

*Not proved:* that a neighbour who is there is never dropped. It does happen, with 40% of the meetings lost about once per run of 7000 minutes.

## 4. The launch bit: every neighbour within 4 laps, under stated conditions

Neighbours differ in one bit, set when the robots are placed (any tree can be marked this way). Bit 1 drives at a common speed W, bit 0 at q/(q+1) of it.

**Statement [proved].** Let the contact set contain (s, -s) for |s| <= sigma: one robot s laps past its contact phase, the other s laps short of it. If 2(2q+1) sigma >= 1, two neighbours that both keep the pattern with the same W meet within any q+1 laps of the fast robot, from any phases.

<details><summary><b>Proof</b></summary>

Let the fast robot pass its contact phase at times a+i (in its laps), the slow one at b+j(q+1)/q. They are at (s, -s) when a+i+s = b+(j-s)(q+1)/q, i.e. (2q+1)s = q(b-a) + (q+1)j - qi. The last two terms take every integer value, so some s has |(2q+1)s| <= 1/2, hence |s| <= sigma. Replacing (i,j) by (i+q+1, j+q) keeps s and moves the meeting by q+1 laps, so one falls into every window of q+1 laps. ∎

</details>

**Staggered launch [proved].** If all launches fall within D minutes and everybody keeps its pattern for q+1 laps plus D after its own launch, all neighbours have met within q+1 laps after the last launch.

For unit circles, gap .02 and range .25, sigma = .0771 for robots that pass the contact in opposite directions, so q = 3 and 4 laps suffice. In the same direction it is .0197, so q = 13 and 14 laps. Played from 90,000 pairs of starting phases with q = 3, no pair needed more than 3.96 laps. Without a bit 28.7% of the pairs had not met after 5 laps, and the worst needed 40 ([table](ALL_TABLES.md#launch-bit)).

The bound needs a known launch spread, one common pattern speed that everybody can drive, lower limits that allow 3/4 of it, no noise, and no odd loops. When a condition fails only the bound is lost.

**Starts chosen to hurt [measured]**, ten kinds, 11 robots, 500 teams per cell ([table](ALL_TABLES.md#bad-starts)):

* No wave team (K = 4) stayed out of contact in 15,000 runs. That is a count, not a proof.
* Nearly equal preferred speeds are the hard case for repaired max-consensus: up to a fifth of these teams are out of contact, because two almost equal neighbours drift together slowly. With exactly equal speeds, alternating in phase, it is ready at once and beats waves.
* Launches spread over a long time: keeping the pattern long enough for the bound **delays the information**, 267 against 164 minutes without a bit at a spread of 300 minutes. Then use no bit.

## 5. Start-up

Family `calibrated`, 11 robots, 300 teams, all launched together, no noise. *Connected* = everybody informed and never above 600 minutes in the judged window, the same test for every method. Runs last 4000 minutes and are judged over the last 1500; average-consensus and role-based, which settle later, get 9000 minutes and are judged over the last 2500. Waves without further remark use no reserve and no regions.

<!-- table connected
rows: ^\s*\| (average-consensus|max-consensus|max repaired|role-based|waves|waves, launch bit|waves, launch bit, regions, 3% reserve) \| (-|4|6) \|
columns: 1 2 3 4 5 8 10
-->

| method | K | connected | full information (min), all teams: median | p95 | mean staleness | deviation (mHz) |
|---|---|---|---|---|---|---|
| average-consensus | - | 256 of 300 | 485 | 1423 | 91 | 3.07 |
| max-consensus | - | 188 of 300 | 288 | never | 59 | 5.55 |
| max repaired | - | 299 of 300 | 206 | 717 | 61 | 5.04 |
| role-based | - | 125 of 300 | never | never | 154 | 2.44 |
| waves | 4 | 300 of 300 | 195 | 307 | 82 | 2.57 |
| waves, launch bit | 4 | 300 of 300 | 146 | 177 | 83 | 2.55 |
| waves, launch bit, regions, 3% reserve | 6 | 300 of 300 | 152 | 196 | 89 | 1.91 |

7 of 11 rows; [all of `connected`](ALL_TABLES.md#connected)

<!-- end -->

* **Published max-consensus leaves 112 of 300 teams unconnected; the repair brings that to 1**, and that team connected too in a longer run (after 9100 minutes). It gains 112 teams and loses one. Of the net gain of 111, 98 have two or more equally fast fastest robots, which is common on the IROS paper's 1e-4 Hz grid. With speeds that never tie the repair connects no more teams than the published rule; there it pays off under noise and after halts.
* **Waves without the bit are hardly faster than the rivals where those connect.** What is better is the tail and the number of teams that connect. The bit brings the median down.
* **Other team sizes**, 5 to 80 robots, family `random` ([table](ALL_TABLES.md#startup)): every wave team was informed and stayed in contact. The bit helps little at 40 robots and not at all at 80 (16 teams only), where carrying the map along the chain dominates. With 5 robots plain max-consensus has the better median unless the bit is used. At every size repaired max-consensus *settles* sooner, because waves improve their timetable after information already flows.
* While clusters turn into the final timetable, staleness overshoots: 1.21 times the final peak in the median of 200 teams, 3.62 times at worst, from 100 minutes after full information on ([table](ALL_TABLES.md#hand-over)).

### When the published rule is safe

**Statement [proved].** Every robot follows the published rule: it drives at the largest speed heard of, taken over at once and for as long as the two are in range. No errors of speed, clock or radio, limits that allow the largest preferred speed W, a connected graph of neighbours. Suppose exactly one robot prefers W, and no other preferred speed is in a small whole-number ratio p : q to W. *Small* means p + q <= 6 for loops that turn the same way (range .25, gap up to .02): 1:2, 1:3, 1:4, 1:5 and 2:3.

Then every robot reaches W, and from then on the team stays connected for ever: the links over which W arrived form a tree, and each of them meets once per lap. *Proof:* S16 in [STATEMENTS.md](../../docs/STATEMENTS.md).

If neighbours turn opposite ways the contact region is narrower in the direction that counts, and more ratios can miss it: 28 by a numerical scan (range .25, gap .02), of which 11:12 has the largest sum. Safe are all with p + q >= 26 and all in which p and q differ by 7 or more. Speeds drawn from a continuous range avoid all of them with probability 1. ([Why these ratios](ALL_TABLES.md#late-or-cut))

**Late is not lost.** The statement gives no time. Two neighbours whose speeds differ by a share d slide past each other once in 1/d laps, so nearly equal speeds take long. Only a longer run tells late teams from separated ones ([table](ALL_TABLES.md#late-or-cut)); rows of 11, no errors:

* With speeds from a continuous range 294 of 300 teams were connected after 4000 minutes and all 300 after 40,000. So where these documents count teams of family `random` under the published rule without noise as "never" or "out of contact", read *late within that run*.
* On the IROS paper's grid of speeds 194 of 300 were connected after 4000 minutes, and no more after 40,000. The other 106 stay separated for good: in 93 there was a tie for the fastest robot, in 13 only a ratio of 1:3, 1:2 or 2:3. (The table `connected` counts 112 of 300 on another draw.) A random reduction by a few per cent before the start is enough to avoid this, if nothing slips.

**The statement does not carry over to robots with errors.** A robot takes over W at the first moment of contact, at the rim of the range, and there it stays: the smallest slip can lose the contact. At 2% speed noise 24 of 100 random teams are above 600 minutes at some time, 21 of them cut, even though they remember their phase; without that memory it is all 100 ([table](ALL_TABLES.md#noise)). That is what the repair is for.

## 6. Freshness against deviation, and against simply slowing down

The natural rival is max-consensus slowed to the staleness one is willing to accept, interpolated team by team between the simulated speeds. 11 robots, no noise, all launched together, waves with the launch bit. The last column divides the deviation of the waves by that of the rival slowed to the same mean staleness:

<!-- table frontier
rows: ^family calibrated.*\| (max repaired, slowed to (1|0\.7)|waves K=([12346])) \|
columns: 1 2 3 4 6
-->

family calibrated (150 of 150 teams: those in which the slowed rival connects at every speed)

| method | mean staleness | peak | deviation (mHz) | ratio; waves gentler in |
|---|---|---|---|---|
| max repaired, slowed to 1 | 61 | 63 | 5.09 |  |
| max repaired, slowed to 0.7 | 86 | 91 | 3.22 |  |
| waves K=1 | 60 | 63 | 5.54 | 1.10; 29% |
| waves K=2 | 72 | 80 | 4.58 | 1.15; 17% |
| waves K=3 | 80 | 92 | 3.18 | 0.92; 70% |
| waves K=4 | 82 | 101 | 2.56 | 0.78; 90% |
| waves K=6 | 101 | 125 | 1.90 | 0.62; 98% |

7 of 29 rows; [all of `frontier`](ALL_TABLES.md#frontier)

<!-- end -->

* **K = 1 is no wave timetable.** Inside a team the eleven lap rates differ by less than .1%: it is a common speed, about 7% below the fastest robot.
* **At 11 robots K = 2 is worse than slowing down, K = 3 about a tie, from K = 4 on waves win in most teams**, not in all, and they reach deviations that no common speed reaches, however stale one lets the team become. In family `random` the gain is a little larger: .71 at K = 4, in 97% of 147 teams.
* **Against role-based accommodation**, one fixed setting each: where it connects, waves are both fresher and nearer to the preferred speeds in 46% of 125 teams with K = 4 and in 97% with K = 8.25 ([table](ALL_TABLES.md#versus-role)).

## 7. Disturbances

Rows of 11 robots unless stated otherwise. Zero failures of 100 teams still allow a true rate of 3%.

### Speed noise

Standard deviation as a share of the speed, correlated over 5 minutes; 100 teams per cell.

<!-- table noise
rows: ^family calibrated.*\| (max-consensus|max repaired|max repaired, trim used up, 20% reserve|waves, 5% reserve|waves K=6, regions, 3% reserve) \|
columns: 1 3 4 5 6 7
-->

family calibrated: median mean staleness / 95th percentile of peak staleness, over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]

| method | 2% | 5% | 10% | 20% | deviation (mHz) at 5% |
|---|---|---|---|---|---|
| max-consensus | 60 / 162 [39; 38] | 64 / 280 [48; 43] | 126 / 491 [71; 68] | 204 / 578 [77; 15] | 5.56 |
| max repaired | 61 / 73 | 61 / 73 [1; 1] | 62 / 93 | - [99; 41] | 5.03 |
| max repaired, trim used up, 20% reserve | 76 / 91 | 76 / 91 [1; 0] | 76 / 97 | 100 / 365 [25; 4] | 3.45 |
| waves, 5% reserve | 90 / 109 | 87 / 109 | 96 / 199 | 149 / 337 | 2.45 |
| waves K=6, regions, 3% reserve | 88 / 124 | 90 / 190 | 111 / 264 | 186 / 416 | 2.07 |

5 of 35 rows; [all of `noise`](ALL_TABLES.md#noise)

<!-- end -->

* **Up to 10% noise repaired max-consensus is as reliable as waves within a few teams, and 25 to 40 minutes fresher.** It deviates about twice as much.
* **At 20% noise** the plain repair breaks down. If its trim ends early and 20% of the speed is kept in reserve, it is again fresher than waves in the median, but 25 of 100 teams are above 600 minutes at some time (10 in family `random`), against none with waves at 5% reserve. Waves are the *safer* choice there, not the fresher one.
* The trim matters, not only the phase hold: max-consensus with phase hold alone still loses teams.

### Halts, losses, late joins

At minute 3000 one inner robot is disturbed, 2% noise, 100 teams. A team is *back* once its staleness stays within 15% of its previous peak ([table](ALL_TABLES.md#recovery)).

* **A halt of 20 minutes does not separate the methods** once robots remember their phase: all teams of the repaired rule and of the waves come back, in 74 to 108 minutes in the median.
* **A robot that returns after 300 minutes** finds its place in the timetable kept. Waves with K = 4 or 6 are then back after 71 to 110 minutes in the median, the repaired rule after 57 to 72, mostly with a longer tail. With the trim that ends early the tails are alike, but up to 3 teams of 100 do not come back, against at most one of 100 wave teams.
* **For a late join**, or after a longer absence, waves must first agree on a new timetable and are slower.
* **A robot lost for good:** both halves carry on, but no news crosses the gap, and nothing in this protocol replaces a missing link.

### Lost meetings

**Lost meetings hurt waves more than max-consensus.** A wave that misses a meeting at first waits a whole period, and only after two misses in a row a lap; a common speed always waits one lap. At every loss rate repaired max-consensus is much fresher: 71 against 120 minutes with 5% of the meetings lost, 100 against 180 with 20%. One-sided meetings cost about as much as half as many lost ones; an error of the own phase of .02 laps costs waves with K = 4 nothing ([table](ALL_TABLES.md#lossy)).

**When to give up a neighbour.** The rule of section 3, patience for 8 periods and a second chance after two misses, was chosen on other teams than those of the table. 2% noise, K = 4 and 5% reserve unless the row says otherwise. *Given up* counts live neighbours dropped by mistake, per run.

<!-- table patience
rows: ^mean staleness.*\| (3 periods|8 periods, no|8 periods, second chance after two|the rule, K = [36] \||max repaired)
columns: 1 4 5
-->

mean staleness; deviation (mHz) over teams that never pass 600 minutes [teams above 600 minutes at some time; for at least half of the time]; live neighbours given up, per run

| rule | 40% lost (600 teams) | given up |
|---|---|---|
| 3 periods, no second chance | 309; 2.69 [463; 1] | 34.59 |
| 8 periods, no second chance | 313; 2.28 [224; 0] | 0.76 |
| 8 periods, second chance after two misses in a row (the rule) | 284; 2.56 [50; 0] | 0.96 |
| the rule, K = 3 | 252; 3.03 [40; 1] | 2.44 |
| the rule, K = 6 | 340; 1.93 [279; 0] | 0.11 |
| max repaired | 163; 4.84 [34; 17] | - |
| max repaired, slowed to 0.7 | 232; 3.14 [38; 25] | - |
| max repaired, slowed to 0.6 | 269; 3.28 [50; 27] | - |

8 of 30 rows; [all of `patience`](ALL_TABLES.md#patience)

<!-- end -->

* **Patience.** With 3 periods live neighbours are dropped again and again, and each time the team makes a new timetable. Eight periods stop most of that and halve the number of teams above 600 minutes at some time. Sixteen are hardly better.
* **The second chance** removes most of the remaining long gaps. It costs deviation, only when meetings fail, because both robots drive a lap faster than they like.
* **Against max-consensus the two counts point in opposite directions.** *Above 600 minutes at some time*: 50 of 600 wave teams, 34 with the repaired rule at full speed. **Cut: no wave team, 17 with the rule**, and more if it is slowed. So a wave team that loses contact finds it again, and a team of the repaired rule often does not. At full speed the rule is far fresher; slowed to 0.6 it is a little fresher and deviates 28% more.
* **K = 3** is fresher than K = 4 but gains little: max-consensus slowed to 0.7 is fresher and deviates hardly more. With **K = 6** almost half of the teams pass 600 minutes at some time.

### Lost meetings on trees, rings and graphs with loops

11 robots, 2% noise, contacts at random phases, 100 teams per cell. *Mixed*: every robot turns one way or the other by the toss of a coin, so about half of the neighbours turn opposite ways. The hardest case, 40% lost:

<!-- table poor-radio-graphs
rows: \| 40% \|
columns: 1 2 5 8 9 10
-->

median mean staleness [teams above 600 minutes at some time; for at least half of the time], 100 teams per cell, minutes 4000 to 10000

| robots turn | graph | waves, K = 4 | max repaired | max repaired, trim used up | max repaired, no trim |
|---|---|---|---|---|---|
| all the same way | tree | 212 [3; 0] | 125 [8; 3] | 125 [5; 3] | 138 [12; 3] |
| all the same way | ring | 204 [1; 0] | 158 [6; 0] | 111 [0; 0] | 168 [5; 0] |
| all the same way | loops | 181 [0; 0] | 138 [40; 2] | 110 [5; 0] | 127 [7; 1] |
| mixed | tree | 221 [8; 0] | 3724 [98; 90] | 2366 [53; 49] | 165 [25; 3] |
| mixed | ring | 228 [7; 0] | 1753 [95; 79] | 171 [40; 33] | 183 [16; 2] |
| mixed | loops | 187 [5; 0] | 2826 [98; 90] | 1755 [61; 56] | 158 [11; 2] |

6 of 27 rows; [all of `poor-radio-graphs`](ALL_TABLES.md#poor-radio-graphs)

<!-- end -->

* **Waves keep contact on all these graphs.** With 20% lost no team with K = 4 is above 600 minutes at any time, with 40% at most 8 of 100, and none is cut. K = 3 is 3 to 10% fresher, but 4 of 100 mixed trees are cut at 40% lost.
* **All robots turn the same way:** the repaired rule is fresher than waves, as in rows, at about twice the deviation. On rings and loops the trim that ends early is then the better one.
* **Some neighbours turn opposite ways: both trims drive teams apart.** Two robots that turn opposite ways can meet only within a narrower range of leads, .04 laps instead of .15; a trim that acts on a momentary lead and then misses the next meeting may push them out of it. That is a guess.
* *Without a trim* the rule is much better there: 1 to 3 of 100 cut, and news 105 to 129 minutes old at 20% lost, against 124 to 153 with waves K = 4, at about twice the deviation. With no loss at all waves with K = 3 are fresher.
* **On rings whole laps work too**, with the ring cut open at one link: with 20 and 40% lost they are 6 to 11% fresher than waves with K = 4 and deviate 1.8 mHz against 2.2 to 2.5; no team was cut. Bursts were measured in rows only.

### A dead or a slow robot: the price of patience

**A dead robot** is let go after 8 periods: with K = 4 after 392 minutes in the median, 605 at worst (chains, up to 20% lost), with K = 6 after 9.8 hours in the median, with K = 3 five. With patience for 3 periods it was 144 and 214 minutes. Until then its neighbours keep coming to the meeting point. On a chain or a tree each half keeps fresh news of itself meanwhile in most teams.

**On rings and graphs with loops** the news of the others stops until the dead robot is dropped and a new timetable is out. That took up to 28 periods (23 hours) on a ring and 34 (28 hours) with extra links, so 7 of 200 rings and 3 of 200 graphs with extra links pass 600 minutes for a while. All recover. Repaired max-consensus is far fresher in the median, but passes 600 minutes in 59 of 200 rings and 27 of 193 graphs with extra links, and 31 and 11 of them still do so in the last 2000 minutes ([table](ALL_TABLES.md#trouble)).

**A robot that stays slow for good**, one inner robot of a chain at half its commanded speed from minute 4000 on; the last 2000 of 10,000 minutes, teams in working order before:

<!-- table trouble
rows: one robot at half speed.*\| (3 periods|8 periods, second|max repaired \||max repaired, trim used up( \||, all))
columns: 2 3 4 5 6
-->

a robot that is too slow from t = 4000 on; the last 2000 of 10000 min, teams in working order before the event

| rule | teams above 600 min at some time | for at least half of the time | mean staleness, teams that never pass 600 min | deviation (mHz), same teams, all robots |
|---|---|---|---|---|
| 3 periods, no second chance | 94 of 600 | 0 | 227 | 3.11 |
| 8 periods, second chance after two misses in a row (the rule) | 187 of 600 | 0 | 193 | 2.44 |
| 8 periods, second chance after two misses in a row (the rule), self-test | 0 of 600 | 0 | 143 | 1.57 |
| max repaired | 527 of 594 | 92 | 226 | 4.53 |
| max repaired, trim used up | 0 of 595 | 0 | 125 | 4.83 |
| max repaired, trim used up, all know of the slow robot from the start | 0 of 508 | 0 | 121 | 3.58 |

6 of 39 rows; [all of `trouble`](ALL_TABLES.md#trouble)

<!-- end -->

* *If nobody notices*, patience does harm: the team keeps a timetable that it cannot follow, and 187 of 600 wave teams pass 600 minutes at some time, twice as many as with 3 periods, though none is cut. (Among 80 other teams one was.)
* *The rival depends on its trim.* With the plain one it does worse. If its trim ends early, **no team passes 600 minutes at all**. So with a slow robot that nobody notices this rival is safer than waves.
* *With the self-test* ([below](#the-self-test-a-robot-that-has-become-slow-says-so)) the slow robot tells the others its new limit, and the team makes a timetable that it can follow. Then waves lose no team either, with a third to a half of the rival's deviation (1.57 mHz against 4.83, or 3.32 with the rival slowed to 0.7). The rival has no self-test here; the last row shows what it would gain at best.

### Clocks, changing speeds

* **Clocks with different rates:** ordinary quartz (1e-4 and better) costs nothing. Up to 1% the staleness does not change and the deviation rises from 2.29 to 2.49 mHz; at 2% the worst team passes 600 minutes, and errors of 3% do harm ([table](ALL_TABLES.md#clocks)).
* **Preferred speeds that change**, one robot every 100 minutes, 55 times: waves cope, and repaired max-consensus copes as well and stays fresher ([table](ALL_TABLES.md#changing-speeds)).

### Trees, rings and extra links without lost meetings

Contacts at random phases, 2% noise, eight kinds of graph with 11 or 25 robots ([table](ALL_TABLES.md#trees-and-loops)). **Here the difference in reliability is real:** no wave team (K >= 4) was above 600 minutes on any graph. Of 100 graphs with loops, 11 robots and mixed directions, 27 are cut with published max-consensus, 22 with the repaired rule and 3 with the rule without a trim, whose news is then no fresher than that of waves.

Part of this is a weakness of *our* repair: on a loop the trim asks for phase differences that need not add up to whole laps, and it copes badly with neighbours that turn opposite ways. A better trim may exist. Where the repaired rule works it is fresher than waves.

### A poor radio, robots in a row: timetables of whole laps

Waves suffer from lost meetings because a link meets only once or twice per period. The remedy is a timetable of another kind: every robot drives a whole number of laps per period, neighbours meet several times per period, and each meeting carries news both ways. A lost meeting then costs a lap or so, not a period. Such a timetable has no formula; the robots search for it.

**How it works without a planner and without a leader.** The protocol is the one of sections 2 and 3. Only the table is computed otherwise (`cpp/whole_laps.hpp`):

```
map quiet for 1.5 periods, and the live links form one row:
    read the row from the map: preferred speeds, limits, where the contacts lie
    search the timetable with the least deviation such that, if 20% of all meetings fail,
        its mean staleness is at most 1.8 times that of one common speed, the fastest
        preferred one ("gentle"; 1.45 for fresher news)
        24 starts: laps per robot from a dynamic programme along the row, meetings evenly
            spaced; simulated annealing moves, adds and removes meetings;
        each candidate is played with the same 8 x 8192 drawn losses per link;
            the best 4 starts are refined
        refused: whatever breaks a speed limit; whatever is no better than one common speed
            gives way to that
    a draft (15,000 steps, about .1 s) at once;
        a careful one (200,000 steps, about .7 s on one core) after 8 quiet periods
    more than 11 robots: more steps and longer tests, so the time grows like the cube
        of their number (20 robots 4 s, 40 robots half a minute)
links that do not form a row, more than 40 robots, or limits that no such timetable can keep:
    waves, as before
nobody waits at a missed meeting; nobody drives faster now and then to look for unknown
    neighbours; a neighbour is let go after 36 meetings missed in a row
```

All random numbers of the search come from the map, so every robot that holds the map finds the same timetable; [`examples/poor_radio.py`](../examples/poor_radio.py) computes it from the preferred speeds and finds exactly what the robots drive. The robot at one end of the row puts its result into circulation; if it is lost, any other does so instead. Processors that round differently could find different timetables, which does no harm, because the one in circulation counts.

**What it gains.** Rows of 11, preferred speeds .35 to 1.5 mHz, 2% speed noise, 200 teams that were not used while the programs were written. Bursts: each link by itself is dead for spells of three laps in the mean. The rival is the best common speed *team by team*, taken from the plain repaired rule, the same rule with a trim that ends early, and one common speed timed by this very protocol, each at several speeds and interpolated: the one that deviates least among those at most as stale in the mean. A common speed that leaves the team cut does not count.

"Whole laps, gentle" allows 1.8 times the staleness of the fastest common speed, "whole laps" 1.45. **We tested 1.45 first.** The rows with 1.8, and with waves without waiting and search, were added after its result was known, with settings chosen on other teams.

<!-- table poor-radio
rows: ^deviation divided.*\| [24]0% lost(, in bursts)? \| (whole laps|whole laps, gentle|.*no search) \|
columns: 1 2 3 7 8
-->

deviation divided by that of the best common speed that is at most as stale in the mean, team by team

| meetings | method | median ratio [95% interval] | better in | worst team |
|---|---|---|---|---|
| 20% lost | whole laps, gentle | 0.596 [0.582, 0.618] | 200 of 200 | 0.90 |
| 20% lost | whole laps | 0.817 [0.795, 0.837] | 191 of 200 | 1.05 |
| 20% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.690 [0.658, 0.713] | 190 of 200 | 1.53 |
| 40% lost | whole laps, gentle | 0.598 [0.587, 0.622] | 200 of 200 | 0.92 |
| 40% lost | whole laps | 0.819 [0.801, 0.838] | 189 of 200 | 1.05 |
| 40% lost | waves, K = 4, 5% reserve, no waiting and no search | 0.748 [0.721, 0.779] | 180 of 200 | 1.57 |
| 20% lost, in bursts | whole laps, gentle | 0.595 [0.585, 0.615] | 200 of 200 | 0.91 |
| 20% lost, in bursts | whole laps | 0.817 [0.792, 0.835] | 180 of 200 | 1.22 |
| 20% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 0.716 [0.702, 0.740] | 184 of 200 | 1.37 |
| 40% lost, in bursts | whole laps, gentle | 0.599 [0.585, 0.621] | 200 of 200 | 0.90 |
| 40% lost, in bursts | whole laps | 0.806 [0.786, 0.823] | 179 of 197 | 1.34 |
| 40% lost, in bursts | waves, K = 4, 5% reserve, no waiting and no search | 0.799 [0.769, 0.826] | 169 of 200 | 1.66 |

12 of 147 rows; [all of `poor-radio`](ALL_TABLES.md#poor-radio)

<!-- end -->

* **At the same age of the news the team deviates .60 times as much** as with the best common speed at the gentle setting, in all four cases, and all 200 teams do better than their rival in each (worst .92).
* **The setting 1.45 is for fresher news**: 10 to 18% fresher in these four cases, at 1.4 times the deviation. The ratio is then .81 to .82 (worst team 1.34). That is not a better exchange than waves without waiting and search, .69 to .80.
* **Gentle whole laps against waves.** With 20% lost or more they are about as fresh as waves with K = 4 and deviate less. With 10% lost the lead is small. With 5% or none waves are fresher and whole laps deviate a little less.
* **Contact.** Many teams pass 600 minutes for a while: at the gentle setting 32 of 200 at 40% single losses, 55 at 20% in bursts and all 200 at 40% in bursts (at 1.45: 8, 41 and 191). One of these 800 runs ended cut at the gentle setting and none at 1.45, where it did happen on other teams, with 40% in bursts. That safety comes from the protocol: one common speed timed by it is as safe. The repaired rule leaves 2 to 7 of 200 teams cut with 40% single losses, 10 to 106 with 40% in bursts.
* **The freshest** is still the repaired rule at full speed, 166 minutes against 232 and 282 at 40% lost, at two and almost three times the deviation.
* **Other lengths**, 20% single losses: the gentle whole laps hold their gain up to 40 robots, .60, .62 and .64 times the deviation of the equally stale common speed with 5, 20 and 40 robots (10 teams only with 40). With 5 robots waves without waiting and search are the better exchange (.50). Rows of more than 40 robots use waves ([table](ALL_TABLES.md#poor-radio-rows)).

### The self-test: a robot that has become slow says so

With a timetable of whole laps a robot that cannot keep up does harm: every link has its own times, and the slow one misses them. So a robot tests itself (`cpp/self_test.hpp`). Whole laps have the test on; for waves it is an option.

```
for every lap that I ask my wheels for: value = laps driven / laps asked
scatter = spread of these values, learned from the differences between successive laps
the last 3 laps agree with each other, and the mean of the last m laps (m = 3 .. 20)
        is off by more than 15% and by more than 8 scatters / sqrt(m):
    that mean is my health; my limits shrink with it; new record number,
    so the team makes a new timetable; I ask my wheels for more by the same factor
```

**False alarms**, nobody slow: none in 800 runs at 2 and 5% noise. At 10% one run in 14 had one, at 20% most had; the deviation then changes by less than 1% ([table](ALL_TABLES.md#self-test)).

**It keeps losses below 15% to itself, on purpose.** With many meetings lost every change of the timetable costs hours of old news: with 40% lost a limit of 6% did more harm than good ([details](ALL_TABLES.md#poor-radio-trouble)).

One inner robot at half its speed for good from minute 4000 on, 20% of the meetings lost, 100 other teams. The first two counts are from the event on, the last three columns over the last 3000 minutes:

<!-- table poor-radio-trouble
rows: half speed for good \| 20% \| (whole laps|waves|max repaired, trim used up)
columns: 3 4 6 7 8 10
-->

| method | above 600 min at some time after the event | highest staleness of all teams | last 3000 min: mean staleness | deviation (mHz) | for at least half of the time |
|---|---|---|---|---|---|
| whole laps, gentle | 17 of 100 | 1606 | 179 | 2.14 | 0 |
| whole laps | 10 of 100 | 1158 | 146 | 3.36 | 0 |
| whole laps, no self-test | 81 of 100 | 1788 | 391 | 2.62 | 9 |
| waves, K = 4, 5% reserve, self-test | 39 of 100 | 916 | 295 | 1.65 | 0 |
| waves, K = 4, 5% reserve | 66 of 100 | 1287 | 328 | 2.69 | 0 |
| max repaired, trim used up | 4 of 99 | 3600 | 195 | 4.74 | 1 |
| max repaired, trim used up, slowed to 0.7 | 41 of 97 | 4716 | 275 | 3.27 | 3 |

7 of 89 rows; [all of `poor-radio-trouble`](ALL_TABLES.md#poor-radio-trouble)

<!-- end -->

* **Without the self-test a slow robot is the weak point of whole laps**: 56 of 100 teams pass 600 minutes with no loss and 81 with 20% lost, and 9 of these are cut. *With it* it is 1 and 10, or 1 and 17 at the gentle setting, for a few hours in the median, and no team is cut. With 40% lost such a robot costs most teams some hours of old news with every method.
* **The rival with the trim that ends early is safer with up to 20% lost**: 0 and 4 of 99 teams at full speed, but at about twice the deviation of gentle whole laps. **Waves with the self-test** deviate least, 1.5 to 1.7 mHz, with older news.
* **A dead robot**: with 20% lost 5 of 100 whole-lap teams pass 600 minutes for a while, no team of the other methods does. All recover. The last neighbour lets go after about eleven hours in the median (60 other teams), because it waits for 36 missed meetings.

**What we do not know.** Most of this was measured with 11 robots, a common speed limit and 2% noise, rings with single losses only, faults with 40% lost for slow robots only. On trees and on graphs with extra links the program falls back to waves. One-sided meetings, clocks that run at different rates and robots that share no news about their contacts' places were not tried with these timetables. The search has no guarantee; on 16 teams one three times as long deviated .7% less.

## 8. Trying to break it

Random graph (chain, tree, ring, tree plus links), 3 to 16 robots, limits, directions, settings, noise, speed bias, clock drift, and 1 to 8 events (halts, losses, returns with or without memory, new speeds, late joins); then 3000 minutes to heal and 1000 minutes of measurement. The seeds were not used during development.

<!-- table breaker
rows: K >= 3
columns: 1 2 3 4 6
-->

reliable meetings, 4000 cases

| cases | number | never healed (peak > n+2K+4 laps of the slowest robot) | peak > 1.25 x timetable | > 2 x |
|---|---|---|---|---|
| K >= 3, all | 2401 | 2 (seeds 61075, 61387) | 5.7% | 1.5% |
| K >= 3, reserve or no noise | 1494 | 1 (seeds 61387) | 2.6% | 1.3% |
| K >= 3, noise without reserve | 907 | 1 (seeds 61075) | 10.9% | 1.8% |

lossy meetings, 3000 cases

| cases | number | never healed (peak > n+2K+4 laps of the slowest robot) | peak > 1.25 x timetable | > 2 x |
|---|---|---|---|---|
| K >= 3, no meeting lost, own phase wrong by 0-.005 laps | 186 | 0 | 5.9% | 0.5% |
| K >= 3, no meeting lost, own phase wrong by .02 laps | 117 | 0 | 43.6% | 3.4% |
| K >= 3, 5% of the meetings lost and / or 10% one-sided | 895 | 17 | 89.2% | 26.8% |
| K >= 3, 20% lost, 0 or 10% one-sided | 618 | 173 | 98.1% | 76.7% |

7 of 9 rows; [all of `breaker`](ALL_TABLES.md#breaker)

<!-- end -->

**The first number is not the failure rate**: its limit is loose, about three times what the timetable promises. The columns to the right show how often a team ends clearly staler than its own timetable.

* Reliable meetings: one team healed only after 3000 to 4000 minutes (seed 61387), one with 3% noise and no reserve never settled (seed 61075). Keep the reserve.
* With lost meetings the promised staleness is simply not reached.
* K <= 2 is outside the supported range: there a few teams never found each other, also in a separate test in which all 2000 teams with K = 3 and 4 ended with one timetable ([table](ALL_TABLES.md#one-timetable)).

**Second opinion.** Separate code took the recorded phases only, placed the circles in the plane and propagated the news again (`tables_protocol.replay`). In 27 runs, three teams each of nine kinds, the two differ by at most .7% in the peak, .1% in the mean staleness and .3% in the deviation, and no robot exceeds its upper limit ([table](ALL_TABLES.md#replay)).

## 9. Square grids: the mirror rule

If neighbours on a square grid of equal loops turn opposite ways, and all are mirror images of their neighbours, news is as fresh as it can be: the peak is max(k, m)/2 laps on k x m loops with point contacts, and .15 laps less with our radio range ([STATEMENTS.md](../../docs/STATEMENTS.md), S12 and S13a; the optimality is proved for point contacts). The pattern is known (Díaz-Báñez et al.; Caraballo et al.); a planner can simply write it down. **Here robots find it by themselves**, without a map, a leader, a shared clock or directions given beforehand. At launch a robot knows its loop, its speeds, and, which is more than in section 1, at which places of its loop there is a neighbour.

```
 1 start: my plan = (my preferred speed, age 0, a random name); my place = where I am;
       I turn counter-clockwise like everybody
 2 alone: drive now slow, now fast, 1.5 to 3 laps each, and turn round after each;
       my place is where I am
 3 while a neighbour is in range: exchange news, our plans, our places in them,
       and which robot was last heard to follow which plan
 4 its plan is better (faster, then older, then by name): stay one farewell lap with my old
       partners, then take over plan and direction:
 5     my place := the mirror image of its place in the line between our loops,
           going round the other way
 6 same plan: move my place half way to that mirror image; if they are more than .1 lap apart,
       one of us gives the plan a new name that wins
 7 my place goes round at 95% of the plan's speed by my own clock; I drive at that
       pace * (1 - 10 * laps ahead of my place), within my limits
 8 in place, but one side empty for 2.5 laps, and no fresh news that it has my plan:
       with chance 1/8 per try drop back a lap; at most twice
 9 nobody with my plan met for 12 laps: alone again (line 2) under a new name
10 too slow for the pace: drive so slowly that my place and I come to one of my contacts
       at the same moment
```

The robot is `cpp/mirror.hpp`. A shorter version in plain Python, to copy and to watch, is [`examples/mirror_rule.py`](../examples/mirror_rule.py), about 15 s.

**Why it can work.** Mirroring once round any four neighbouring loops of a square grid leads back to the start, so every pair can be in order at once; holes in the grid do no harm. That condition is known (Díaz-Báñez et al., arXiv 1902.05107, Lemma 4 and Theorem 5). It fails on many other maps with loops, for example three loops that touch each other, and then this rule must not be used. New to our knowledge, after a short search only, is that robots find the directions and phases by meetings alone. There is no proof that they always do; what follows is **[measured]**.

**The rivals.** *Good trim*: whoever was ahead at a meeting gives back about two thirds of what is left of its lead in every lap; the best setting we know on grids. *Directions told*: neighbours turn opposite ways from the start, because somebody told each robot which way. *Same start-up, all turn alike*: lines 1 to 10, but nobody turns round and neighbours meet in the middle of their contact; it shows what the opposite turning itself is worth.

2% speed noise, 5% reserve in the mirror rule, random starts, teams not used while the rule was built. Times in laps of the fastest robot; runs of 600 laps, the last 200 judged. A team is *lost* if somebody never heard of somebody or if the news is above 600 minutes (about 54 laps) at some time of the judged laps.

<!-- table mirror-grids
rows: \| (mirror rule|same start-up, all turn alike|max repaired, good trim|max repaired, good trim, directions told) \|
columns: 1 2 3 4 8 9
-->

| grid | method | settled after: median / worst | peak staleness: median / worst | not informed, or above 600 min, in laps 120 to 200 | in laps 400 to 600 |
|---|---|---|---|---|---|
| 4 x 4 | mirror rule | 15 / 33 | 1.9 / 2.0 | 0 | 0 of 100 |
| 4 x 4 | same start-up, all turn alike | 13 / 27 | 3.4 / 3.4 | 0 | 0 of 100 |
| 4 x 4 | max repaired, good trim | 14 / 92 | 3.3 / 3.5 | 1 | 1 of 100 |
| 4 x 4 | max repaired, good trim, directions told | 32 / 271 | 1.9 / 2.7 | 12 | 2 of 100 |
| 7 x 7 | mirror rule | 22 / 42 | 3.5 / 3.5 | 0 | 0 of 100 |
| 7 x 7 | same start-up, all turn alike | 20 / 30 | 6.5 / 6.5 | 0 | 0 of 100 |
| 7 x 7 | max repaired, good trim | 24 / 197 | 6.4 / 7.6 | 6 | 2 of 100 |
| 7 x 7 | max repaired, good trim, directions told | 52 / 388 | 3.5 / 4.3 | 17 | 2 of 100 |
| 11 x 11 | mirror rule | 29 / 41 | 5.6 / 5.6 | 0 | 0 of 40 |
| 11 x 11 | same start-up, all turn alike | 27 / 42 | 10.8 / 10.8 | 0 | 0 of 40 |
| 11 x 11 | max repaired, good trim | 33 / 218 | 10.5 / 13.6 | 3 | 0 of 40 |
| 11 x 11 | max repaired, good trim, directions told | 87 / 307 | 5.7 / 6.4 | 16 | 5 of 40 |

12 of 24 rows; [all of `mirror-grids`](ALL_TABLES.md#mirror-grids)

<!-- end -->

* **Against rules where all turn alike** the news is much fresher: median peak 1.9, 3.5 and 5.6 laps, against 3.3, 6.4 and 10.5 for the best of them. Nearly all of this comes from the opposite turning, not from our start-up. A central planner that searches the phases gets one direction down to 4.96 on 7 x 7 (STATEMENTS.md, S13), so against planned teams the gain is smaller.
* **Against max-consensus that is told the directions and has good trim** the news is *not* fresher. The gain is the start and its reliability: 15, 22 and 29 laps in the median against 32, 52 and 87, and no team lost after 200 laps against 12 of 100, 17 of 100 and 16 of 40, most of which connect later. No lost team in 100 still allows a true share of up to 3% (95% confidence), and none in 40 up to 7%.
* **Deviation** is about the same: .88 of that of ideal max-consensus (everybody at the top preferred speed), against .92 to .95, and lower only because of the speed reserve.
* **U-turns.** The price of finding the directions is 1.6 to 2.2 U-turns per robot at the start, up to 10 for one robot, so the rule breaks the assumption that robots drive strictly forward. In the simulation a U-turn takes no time; real robots will need longer to start. If somebody tells the robots their directions there are none, and the start takes about 10 laps longer.

**Where it is weak**, 7 x 7, 60 other teams per case, 2% noise unless the case says otherwise, runs of 400 laps, the last 200 judged ([table](ALL_TABLES.md#mirror-trouble)). The rival is the repaired rule with good trim. Median peaks over the teams that are informed and never above 600 minutes, which favours the rival, because it loses teams:

* **Speed noise: the reserve must be about twice the noise.** With 5% reserve the peak is 11.7 laps against 6.5 at 5% noise, and 34.6 against 6.7 at 10%: the rival is much more tolerant. With a reserve of twice the noise the mirror rule leads again in the median, 4.6 and 6.3 laps against 6.5 and 6.7 for the rival at its best, and at less deviation. At 5% noise its worst team is staler, though: 7.8 laps against 6.7.
* **Lost meetings: the lead shrinks and turns round.** At 5% lost it is 5.6 laps against 7.5, at 20% 8.5 against 9.1, at 40% **17.4 against 13.0**. In bursts the mirror rule is behind already at 20% lost (17.2 against 13.4), and at 40% clearly (33.1 against 21.0). What it keeps is contact: none of its 840 teams in 14 cases was lost; the rival loses 4 and 12 of 60 with single losses of 20 and 40%, 8 and 16 with bursts.
* **Rows: no use.** On a row of 11 all methods reach 5.6 to 5.8 laps. Trees were not run in this simulator.
* **Holes in the grid** cost much of the gain: 5.9 laps against 6.9 when a fifth of the cells is empty. Errors of 1% in the clocks do nothing; errors of .01 lap in the own position cost .8 laps.

**One robot in trouble**, 7 x 7, 2% noise, 60 teams ([table](ALL_TABLES.md#mirror-events)). After a halt, a slow spell, a blank return or a late start every team was back at its old peak, at the latest 20 laps after the disturbance ended. A robot at half speed for good raises the peak from 3.5 to 4.9 laps, that of the rival from 6.4 to 7.8.

**A robot that dies for good** hurts for a long time. Its neighbours look for it, each search takes them away from their other partners, and the news of the others is up to 10.5 laps old in the median (worst 16.9), older than with max-consensus, which does not notice the loss at all. From 200 laps after the loss on no team was above 4.3 laps, the level of a grid with that gap ([table](ALL_TABLES.md#mirror-dead)).

**Which parts matter** ([table](ALL_TABLES.md#mirror-parts)): without the farewell lap (line 4) the start takes half as long again. Without the search (line 8) 5 of 100 teams stay out of contact. Without the reserve (line 7) a robot that has slipped can never catch up with the plan's pace, and all teams are lost.

## 10. What is not claimed

* Waves are not fresher than a well-built max-consensus, and not more tolerant of noise up to 10%. The case for waves is lower deviation at moderate staleness, connection (K >= 4) from any start we tried, and graphs other than chains.
* No proof that a timetable is always reached, and no worst-case time beyond section 4 and, for a dead robot on chains and trees, section 3. Without the bit, and after losses, finding a neighbour is a random search with an exponential tail.
* Whole laps and the self-test were measured mostly on rows of 11; other lengths and rings only in one table each. Nobody has compared these timetables with a proven optimum.
* The mirror rule has no proof that it always ends in the pattern, was tested on square grids up to 11 x 11 and one row only, and must know on which sides there are neighbours. It is not better than max-consensus with good trim and directions told in advance once both are settled. The pattern, the mirror condition and the optimum are not new; that nobody has published such a rule is the result of a short search, not a certainty.
* Messages grow with the team; exchange is instantaneous; no collisions or dynamics.
* The timetables use a spanning tree; further links help only by chance. The repaired max-consensus is our own construction, and a better simple rule may exist.
* Known ingredients: flooding of time stamps from a reference (clock synchronisation), overtaking one's own old record (link-state routing), holding a schedule by local speed correction (control). Recovery from a late robot without a shared clock is known for robots that may stop (Pasqualetti et al.; Scherer and Rinner; Aragues et al.); see [PRIOR_ART.md](../../docs/PRIOR_ART.md).
