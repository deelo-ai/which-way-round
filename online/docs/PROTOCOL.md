# The Leaderless Protocol: From Zero Knowledge to a Shared Timetable

Robots start from arbitrary phases knowing only themselves. Through local encounters, they discover neighbours, gossip topology information, and converge on a shared express-wave timetable — with no synchronized clock, no prior knowledge of team size, and no single point of failure.

This document specifies the protocol rules, summarizes what is proved analytically, and reports empirical performance across disturbances — including cases where the protocol falls short. For quick method selection, see [`online/README.md`](../README.md#which-method-for-which-radio). Complete unabridged tables appear in [`ALL_TABLES.md`](ALL_TABLES.md).

**At a glance:**

- On chains where all robots turn the same way, repaired max-consensus achieves the lowest staleness; express waves achieve much lower speed deviation while reliably maintaining connectivity.
- On chains with lossy radios (20–40% lost meetings), decentralized whole-lap timetables offer the best staleness–deviation trade-off (though no method handles 40% bursty loss well).
- On square grids, the decentralized mirror rule nearly halves staleness.
- Recommended express-wave defaults: $K = 4\text{–}6$ with 3–5% speed reserve (15% if speed noise can reach 20%).

| Section | Topic |
|---|---|
| [1](#1-what-a-robot-knows), [2](#2-robot-state), [3](#3-protocol-behaviour) | Core protocol specification |
| [4](#4-the-launch-bit-meeting-every-neighbour-within-4-laps) | Optional launch bit bounding initial neighbour discovery |
| [5](#5-start-up-and-connectivity) | Start-up behaviour; when published max-consensus is safe |
| [6](#6-staleness-vs-deviation-against-a-slowed-common-speed) | Comparison against simply slowing down |
| [7](#7-disturbances) | Speed noise, halts, lost meetings, dead/slow robots, cyclic graphs, and whole-lap timetables for lossy radios |
| [8](#8-adversarial-stress-testing) | Randomized fuzzing and independent position-only replay |
| [9](#9-square-grids-the-mirror-rule) | Autonomous discovery of alternating turns on square grids |
| [10](#10-what-is-not-claimed) | Explicit non-claims and scope limits |

**Conventions.** *Staleness*: age of the oldest update any robot holds about any other. *Deviation*: $\sum_i |\text{speed}_i - \text{preferred speed}_i|$. Times are in minutes or laps; deviations in mHz. **[proved]** = analytical proof given here or referenced; **[measured]** = simulation result.

**Two failure metrics:** A team is counted as *above 600 minutes* if its staleness exceeds 600 min at any point in the evaluation window (the last 1,500–9,000 min of a run), and **cut** (disconnected) if staleness stays above 600 min for at least half of that window. Under heavy packet loss, these two diverge sharply because teams can briefly spike and recover; Sections 4–6 report the stricter first metric.

### Method Names in Tables

| Name | Meaning |
|---|---|
| `average-consensus`, `max-consensus` | Our re-implementations of the IROS paper's rules |
| `role-based` | Our re-implementation of role-based accommodation ([`SIMULATOR.md`](SIMULATOR.md)) |
| `max repaired` | Max-consensus with four local additions: phase-schedule memory, pairwise phase trim (leading robot slows slightly after a meeting), shared minimum-cap agreement, and a random 0–6% initial speed reduction. Our strongest simple baseline for same-direction teams |
| `..., trim used up` | Phase trim stops once half the observed lead has been shed |
| `..., no trim` | Disables phase trim (preferred when some neighbours turn opposite ways) |
| `..., slowed to 0.7` | Scales the agreed consensus speed down to 0.7× |
| `waves, K` | Express waves with timetable period $K$ laps of the slowest robot |
| `..., reserve` | Fraction of top speed held back by the timetable for closed-loop correction |
| `..., regions` | Exploits contact-region width as a head start in the timetable |
| `..., launch bit` | Uses the 1-bit launch parity scheme (Section 4) |
| `..., no waiting and no search` | Disables contact-arc waiting and periodic exploration sprints |
| `whole laps` | Decentralized whole-lap timetables for lossy radios (Section 7) |

Unless explicitly labelled `"no phase memory"`, every robot across all methods tracks its phase schedule modulo whole laps and respects its speed limits (otherwise frequency-only consensus fails on trivial phase drift).

## 1. What a Robot Knows

Each robot is an isolated C++ object (`cpp/robot.hpp` in `../expresswaves_online`) receiving only its local clock, local phase, and messages from robots currently in range; all global state stays inside `cpp/protocol_world.cpp`.

| Known at launch | Learned via meetings | Never known |
|---|---|---|
| Own loop, preferred speed, speed limits, unique ID, local RNG, radio range; optionally: 1 launch bit, max launch spread, common pattern speed | Neighbour IDs, pairwise contact phases, gossiped records for all discovered robots | Global time, team size, whether discovery is complete, remote robot positions |

Assumptions: unique IDs, fixed loops, instantaneous exchange in range, and accurate local phase (Sections 7–8 relax the last two). Messages carry the known topology map (one record per robot).

**Two benchmark families.** In `random`, preferred speeds span 0.35–1.5 mHz and every robot's top speed equals the team's fastest preferred speed (matching what max-consensus targets, though the protocol never reads that value). In `calibrated` (fitted to Fig. 8 of the IROS paper), every robot's cap is fixed at 1.5 mHz regardless of the team's draw; results agree across both families.

## 2. Robot State

```text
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

**Slow phase sweep.** Each active timetable runs 4% faster during part of a 40–90 lap cycle derived deterministically from a hash of `(issuer, version)`, so everyone sharing a label stays synchronized. This prevents two separate clusters with identical periods from staying permanently out of phase — distinct sweeps slide past each other until they meet and merge.

## 3. Protocol Behaviour

```text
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

**Dropping an unresponsive neighbour.** Each robot counts consecutive missed appointments (a combined bidirectional meeting counts twice). After 16 consecutive misses (8 periods), the neighbour is marked non-live in the local map. Any successful meeting resets the counter — as does adopting a new spanning-tree timetable that includes both robots without using their edge (which occurs only on cyclic graphs) after two misses.

**Dead-neighbour detection bound [proved].** Suppose top speed is less than $5K$ times minimum speed and a link has active appointments. If the neighbour dies and no newly issued timetable containing both robots omits that link, the robot drops it within at most $9$ periods after the last meeting (up to 4% longer due to the slow sweep), plus $0.2$ laps at minimum speed, plus at most one period per intervening new timetable. On chains and trees, no spanning tree can omit the link.

<details><summary><b>Proof</b></summary>

The link has two appointments per period (one per wave, or one combined appointment counting twice). By its local clock, the robot advances past each appointment after waiting at most $0.12$ laps at top speed or $0.06$ laps at minimum speed (whichever is longer), counting a miss unless the last meeting occurred within three wait lengths prior. The speed-ratio condition ensures three waits are shorter than one period, so at most one appointment per wave is skipped. Across 9 periods, each wave has 9 appointments with at least 8 counted (16 total). A new timetable retaining the link preserves the miss counter and shifts the next appointment by less than one period. On trees, every spanning tree spanning both endpoints must contain the link. ∎

</details>

At $K = 4$, 5% reserve, and 11-minute laps, 9 periods is roughly 7 hours.

**Cyclic graphs lack this bound:** When a spanning tree excludes the dead edge, the miss counter resets, and a subsequent tree re-including it starts from zero. Across 200 rings and 200 graphs with extra chords, 40 and 66 teams respectively exceeded 9.4 periods (worst cases 28 and 34 periods, vs. 8.4 on trees; [table](ALL_TABLES.md#trouble)).

*Unproved:* That a healthy neighbour is never falsely dropped — under 40% packet loss, false drops occur roughly once per 7,000-minute run.

## 4. The Launch Bit: Meeting Every Neighbour Within 4 Laps

Assigning a 1-bit parity label at deployment so every adjacent pair differs (possible on any bipartite graph, including all trees) lets bit-1 robots cruise at a common speed $W$ and bit-0 robots at $\frac{q}{q+1}W$.

**Discovery-time guarantee [proved].** Suppose the pairwise rendezvous region contains $(s, -s)$ for all $|s| \le \sigma$ (one robot $s$ laps past the nominal contact, the other $s$ laps before it). Whenever $2(2q + 1)\sigma \ge 1$, any two neighbours maintaining this speed ratio meet within every window of $q + 1$ laps of the faster robot, from *any* initial phases.

<details><summary><b>Proof</b></summary>

Let the faster robot cross its contact phase at times $a + i$ (in its laps) and the slower robot at $b + j(q+1)/q$. They reach $(s, -s)$ simultaneously when $a + i + s = b + (j - s)(q+1)/q$, i.e., $(2q + 1)s = q(b - a) + (q + 1)j - qi$. Because $(q + 1)j - qi$ spans all integers, some $(i, j)$ satisfies $|(2q + 1)s| \le 1/2$, hence $|s| \le \sigma$. Shifting $(i, j) \mapsto (i + q + 1, j + q)$ preserves $s$ and advances the meeting by exactly $q + 1$ laps, guaranteeing one encounter in every $(q + 1)$-lap window. ∎

</details>

**Staggered launches [proved].** If all robots launch within a window of $D$ minutes and hold their launch-bit speeds for $q + 1$ laps plus $D$ after their own start, every adjacent pair meets within $q + 1$ laps of the final launch.

For unit circles (gap 0.02, range 0.25), $\sigma = 0.0771$ when neighbours traverse the contact in opposite directions ($q = 3 \Rightarrow 4$ laps) and $\sigma = 0.0197$ in the same direction ($q = 13 \Rightarrow 14$ laps). Tested across 90,000 phase pairs at $q = 3$, the worst pair met in 3.96 laps; without a launch bit, 28.7% had not met by 5 laps and the worst took 40 laps ([table](ALL_TABLES.md#launch-bit)).

This guarantee requires a known launch window, a shared pattern speed achievable by all robots, lower speed limits $\le \frac{3}{4}W$, no speed noise, and no odd cycles; violating a condition loses only the deterministic guarantee, not protocol operation.

**Adversarial start-up tests [measured]** (10 scenarios, 11 robots, 500 teams per cell; [table](ALL_TABLES.md#bad-starts)):

- Zero $K = 4$ wave teams failed to connect across 15,000 runs (empirical count, not a proof).
- Nearly identical preferred speeds are the toughest case for repaired max-consensus (up to 20% fail to connect within the horizon due to slow relative drift), whereas identical speeds with alternating phases connect immediately and beat waves.
- Under very wide launch spreads (e.g., 300 min), holding the launch-bit speed long enough for the bound delays information flow (267 vs. 164 min without a bit); omit the bit when launches are widely staggered.

## 5. Start-Up and Connectivity

Benchmarked on 300 `calibrated` 11-robot teams launched simultaneously without noise. *Connected* requires full awareness and staleness never exceeding 600 min during the evaluation window (last 1,500 min of 4,000 min; average-consensus and role-based receive 9,000 min, evaluated over the last 2,500 min, since they converge more slowly). Unqualified wave rows use no reserve and no region head-start.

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

- **Repair impact:** Published max-consensus leaves 112 of 300 teams disconnected; our repair cuts that to 1 (and that final team connected at 9,100 min in a longer run). It rescues 112 teams and loses 1 (net +111, of which 98 involve tied fastest preferred speeds on the 0.0001 Hz grid). With tie-free continuous speeds, both connect equally often without noise — there the repair's advantage appears under noise and halts.
- **Start-up speed:** Without the launch bit, waves match repaired max-consensus in median time to full awareness while eliminating the heavy tail; adding the launch bit drops the median noticeably.
- **Scaling (5 to 80 robots, `random` family; [table](ALL_TABLES.md#startup)):** Every wave team connected cleanly. At 40–80 robots (16 teams at 80), map propagation dominates start-up so the launch bit adds little. At 5 robots, plain max-consensus has a faster median unless the bit is used. Across all sizes, repaired max-consensus settles earlier because waves continue refining their timetable after connectivity is established.
- **Transition overshoot:** While merging clusters switch to the final timetable, peak staleness overshoots by 1.21× median (3.62× worst case across 200 teams, starting 100 min after full awareness; [table](ALL_TABLES.md#hand-over)).

### When Published Max-Consensus Is Safe

**Theorem [proved].** Suppose every robot runs published max-consensus (immediately adopting the higher speed upon contact) on a connected graph with no speed, clock, or radio errors and speed limits permitting the maximum preferred speed $W$. If a *unique* robot prefers $W$ and no other preferred speed forms a small rational ratio $p:q$ with $W$ — where *small* means $p + q \le 6$ for same-direction unit circles (gap $\le 0.02$, range $0.25$), i.e., $1:2, 1:3, 1:4, 1:5,$ and $2:3$ — then every robot eventually reaches $W$ and the team stays connected forever (the links along which $W$ propagated form a spanning tree meeting once per lap). *Proof:* S16 in [`STATEMENTS.md`](../../docs/STATEMENTS.md).

When neighbours turn opposite ways, the relevant cross-section of the contact region is narrower, admitting 28 excluded ratios (up to $11:12$ at gap 0.02, range 0.25; all ratios with $p + q \ge 26$ or $|q - p| \ge 7$ are safe). Continuous random speeds avoid all excluded ratios with probability 1 ([details](ALL_TABLES.md#late-or-cut)).

**Slow convergence vs. permanent split:** The theorem gives no finite time bound — two robots differing in speed by fraction $d$ lap each other once every $1/d$ laps. On 11-robot noiseless chains ([table](ALL_TABLES.md#late-or-cut)):

- With continuous speeds, 294/300 connected by 4,000 min and 300/300 by 40,000 min (so "unconnected" counts on noiseless `random` runs reflect slow convergence within the cutoff window).
- On the discrete IROS frequency grid, 194/300 connected by 4,000 min and **zero more** by 40,000 min: the remaining 106 are permanently split (93 with tied fastest robots, 13 locked at $1:3$, $1:2$, or $2:3$). A small random initial speed offset prevents these splits in noiseless runs.

**Sensitivity to noise:** This guarantee collapses under real-world errors because a robot adopts $W$ right at the boundary of radio range, so the slightest slip breaks contact permanently. At just 2% speed noise, 24 of 100 `random` teams exceed 600 min and 21 are cut even *with* phase memory (100 of 100 without it; [table](ALL_TABLES.md#noise)) — motivating our repair.

## 6. Staleness vs. Deviation Against a Slowed Common Speed

The fair baseline is repaired max-consensus slowed down to match each team's mean staleness (interpolated team-by-team across simulated speeds). Results below cover 150 noiseless 11-robot teams launched simultaneously (waves with launch bit); the last column gives wave deviation divided by equally stale common-speed deviation:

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

- **$K = 1$ is not a wave timetable:** All 11 lap rates agree within 0.1% — it is simply a shared speed ~7% below the fastest robot.
- **Crossover at 11 robots:** $K = 2$ loses to slowing down, $K = 3$ nearly breaks even, and from $K = 4$ onward waves beat slowing down on most teams while reaching low deviations impossible for any common speed (on `random` teams, $K = 4$ achieves ratio 0.71, winning in 97% of 147 teams).
- **Versus role-based accommodation:** Among the 125 teams where role-based connects, waves dominate on *both* staleness and deviation in 46% of teams at $K = 4$ and 97% at $K = 8.25$ ([table](ALL_TABLES.md#versus-role)).

## 7. Disturbances

All experiments below use 11-robot chains unless noted otherwise. *(Statistical note: 0 failures out of 100 teams still permits a true failure rate up to ~3%.)*

### Speed Noise

Correlated speed noise (5-minute correlation time, standard deviation as a fraction of commanded speed), 100 teams per cell:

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

- **Up to 10% noise:** Repaired max-consensus matches waves in reliability (within a few teams) while staying 25–40 min fresher — at roughly double the deviation.
- **At 20% noise:** Plain repaired max-consensus collapses. Adding decaying trim plus a 20% reserve restores median freshness ahead of waves, yet 25/100 teams still exceed 600 min (10/100 on `random`) versus **0/100** for waves with 5% reserve. At extreme noise, waves are safer (though not fresher).
- Phase trim is essential alongside phase memory: max-consensus with phase memory alone still loses teams.

### Halts, Absences, and Late Joins

One interior robot is disturbed at $t = 3{,}000$ min under 2% noise (100 teams); recovery means staleness returns within 15% of its pre-event peak ([table](ALL_TABLES.md#recovery)):

- **20-minute halt:** With phase memory, both repaired max-consensus and waves recover 100% of teams (median recovery 74–108 min).
- **300-minute absence and return:** The returning robot rejoins its unchanged timetable slot. Waves ($K = 4, 6$) recover in 71–110 min median; repaired max-consensus recovers in 57–72 min median (typically with a heavier tail; decaying trim matches the tail but fails to recover up to 3/100 teams vs. at most 1/100 for waves).
- **Late joins (or longer absences):** Waves must negotiate a new timetable and therefore take longer to integrate a brand-new robot.
- **Permanent robot loss:** Both sides of a split chain continue operating internally, but no information crosses the gap (the protocol cannot bridge missing links).

### Lost Meetings

**Dropped meetings penalize standard express waves more heavily than max-consensus:** a missed wave appointment initially waits an entire period (falling back to a 1-lap retry only after two consecutive misses), whereas a common-speed pair retries every lap. Accordingly, repaired max-consensus stays fresher at every loss rate: 71 vs. 120 min at 5% loss, and 100 vs. 180 min at 20% loss. Unidirectional meetings cost roughly half as much as full losses; local phase-estimation errors of 0.02 laps cost $K = 4$ waves virtually nothing ([table](ALL_TABLES.md#lossy)).

**Tuning patience and retries.** Our default rule (8-period timeout + retry after 2 consecutive misses) was tuned on separate teams. Below: 2% noise, $K = 4$, 5% reserve unless noted; *given up* counts false drops of healthy neighbours per run:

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

- **Patience (8 periods):** A 3-period timeout repeatedly drops healthy neighbours and triggers constant replanning; 8 periods eliminates almost all false drops and halves teams exceeding 600 min (16 periods adds little).
- **Retry encounters:** Scheduling a 1.1-lap retry after two consecutive misses cuts most remaining long stalls, incurring extra deviation only when drops actually occur.
- **Transient stalls vs. permanent cuts:** At 40% loss across 600 chains, 50 wave teams briefly pass 600 min vs. 34 for full-speed repaired max-consensus — yet **0 wave teams end cut vs. 17 repaired-rule teams** (and more when slowed). Wave teams self-heal after temporary dropouts, whereas consensus teams frequently stay split. At full speed, repaired max-consensus is much fresher; slowed to 0.6, it is slightly fresher at 28% higher deviation.
- **$K = 3$ vs. $K = 6$:** $K = 3$ gains little over slowed max-consensus (0.7), while $K = 6$ pushes nearly half of teams briefly above 600 min.

### Lost Meetings on Trees, Rings, and Cyclic Graphs

11 robots, 2% noise, random contact phases, 100 teams per cell. Under *mixed* directions, each robot flips a fair coin (so ~half of adjacent pairs travel opposite ways). Worst case (40% lost):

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

- **Waves stay connected across all topologies:** At 20% loss, 0/100 $K = 4$ teams exceed 600 min; at 40% loss, at most 8/100 exceed 600 min and **0 are cut**. ($K = 3$ is 3–10% fresher but cuts 4/100 mixed trees at 40% loss.)
- **Same direction:** Repaired max-consensus stays fresher than waves (at ~2× deviation); decaying trim works best on rings and cyclic graphs.
- **Mixed / opposite directions — disable phase trim:** Both trim variants tear mixed-direction teams apart. Likely cause: opposite-direction pairs have a much narrower phase-lead tolerance (0.04 vs. 0.15 laps), so reacting to a noisy lead followed by a dropped meeting pushes them out of contact.
- Without trim (`"max repaired, no trim"`), cuts drop to 1–3/100 with 105–129 min staleness at 20% loss (vs. 124–153 min for $K = 4$ waves, at ~2× deviation). With lossless radio, $K = 3$ waves are fresher.
- **Rings with whole-lap timetables:** Opening one link turns a ring into a chain; under 20% and 40% independent loss, whole-lap timetables are 6–11% fresher than $K = 4$ waves at lower deviation (1.8 vs. 2.2–2.5 mHz) with zero cuts. *(Bursts were tested on chains only.)*

### Permanent Robot Failures and Speed Degradation

**Dead robot:** Dropped after 8 periods — median 392 min, worst 605 min at $K = 4$ on chains (up to 20% loss); median 9.8 h at $K = 6$, 5 h at $K = 3$ (vs. 144 / 214 min with a 3-period timeout). On chains and trees, each surviving component stays internally fresh in the meantime. On **rings and cyclic graphs**, global flow pauses until the dead link is dropped and replaced (up to 28 periods / 23 h on rings and 34 periods / 28 h with chords, briefly pushing 7/200 rings and 3/200 chorded graphs past 600 min before all recover). Repaired max-consensus is fresher in the median, yet exceeds 600 min on 59/200 rings and 27/193 chorded graphs — with 31 and 11 still above 600 min in the final 2,000 min ([table](ALL_TABLES.md#trouble)).

**Robot permanently stuck at half speed** (one interior chain robot from $t = 4{,}000$ min onward; evaluated over the last 2,000 of 10,000 min across teams healthy beforehand):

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

- **Unannounced slowdowns hurt patient waves:** Without self-diagnosis, 187/600 teams briefly exceed 600 min (double the 3-period count), though 0 are cut (1/80 was cut on another draw).
- **Consensus sensitivity to trim:** Plain trim fails catastrophically (527/594), whereas decaying trim (`"trim used up"`) achieves **0/595** — making it safer than waves when slowdowns go unannounced.
- **Self-test closes the gap:** With the [self-test](#the-self-test-detecting-a-degraded-robot), the degraded robot announces its reduced capability and the team re-plans, giving **0/600** failures at 1/3 to 1/2 the deviation of the baseline (1.57 vs. 4.83 mHz, or 3.32 mHz at 0.7× slowed consensus). The final row bounds the best consensus could do with full foreknowledge.

### Clock Drift and Changing Preferred Speeds

- **Clock-rate mismatch:** Ordinary quartz drift ($\le 10^{-4}$) is negligible. Up to 1% mismatch leaves staleness unchanged while nudging deviation from 2.29 to 2.49 mHz; worst-case teams exceed 600 min at 2%, and 3% degrades performance ([table](ALL_TABLES.md#clocks)).
- **Time-varying preferred speeds** (one robot changing every 100 min, 55 times): both waves and repaired max-consensus adapt smoothly, with repaired max-consensus staying fresher ([table](ALL_TABLES.md#changing-speeds)).

### Trees, Rings, and Cyclic Graphs (Lossless Radio)

With random contact phases and 2% noise across eight topologies of 11 or 25 robots ([table](ALL_TABLES.md#trees-and-loops)), **waves ($K \ge 4$) never once exceeded 600 min**. On 100 mixed-direction cyclic 11-robot graphs, published max-consensus cut 27 teams, repaired max-consensus cut 22, and no-trim cut 3 (matching waves in staleness). Much of this weakness reflects limitations of our pairwise trim on cycles and mixed directions; where repaired consensus works, it stays fresher.

### Decentralized Whole-Lap Timetables for Lossy Radios (Chains)

Standard waves struggle under heavy packet loss because each pair meets only once or twice per period. On a chain, robots can instead compute a **whole-lap timetable**: every robot completes an integer number of laps per period, neighbours meet multiple times per period, and every meeting exchanges updates bidirectionally — so a dropped meeting costs roughly one lap rather than a full period.

**Leaderless synthesis** (same Sections 2–3 protocol, swapping only the table generator in `cpp/whole_laps.hpp`):

```text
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

Because the search RNG is seeded from the map itself, every robot derives the exact same timetable (`examples/poor_radio.py` reproduces it locally). One end robot publishes the result (any robot steps in if it fails); minor cross-CPU rounding differences are harmless since the circulating label governs execution.

**Benchmark results:** 200 strictly held-out 11-robot chains (0.35–1.5 mHz, 2% speed noise). Bursts knock each link out for an average of 3 consecutive laps independently. The baseline is the lowest-deviation *non-cut* common speed per team across plain repaired consensus, decaying-trim consensus, and protocol-timed common speed (interpolated across speeds to match mean staleness). Note that the 1.45× target (`"whole laps"`) was tested *first*; `"whole laps, gentle"` (1.8×) and quiet waves were tuned on separate teams afterward.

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

- **Consistent 0.60× deviation:** Under `"whole laps, gentle"`, median deviation is **0.60×** the best equally stale common speed across all four loss regimes — winning on **800 of 800 runs** (worst 0.92×).
- **Tighter staleness target (1.45×):** Cuts staleness by 10–18% at 1.4× the deviation (ratio 0.81–0.82×, worst 1.34×), trailing quiet waves (0.69–0.80×).
- **Comparison with express waves:** Above 20% loss, gentle whole laps match $K = 4$ wave freshness at lower deviation; at 10% loss the margin narrows; at $\le 5\%$ loss, waves are fresher while whole laps remain slightly gentler.
- **Connectivity:** Under heavy loss, brief stalls past 600 min are common (gentle: 32/200 at 40% random, 55/200 at 20% bursts, 200/200 at 40% bursts; 1.45×: 8, 41, and 191), yet only 1 of 800 gentle runs ended cut (0 at 1.45× here; ~1% on other 40%-burst draws). This resilience comes from the protocol backbone (a protocol-timed common speed is equally resilient), whereas repaired max-consensus cuts 2–7/200 at 40% random loss and 10–106/200 at 40% bursts.
- **Freshest overall:** Full-speed repaired max-consensus remains freshest (166 vs. 232 and 282 min at 40% loss) at 2–3× the deviation.
- **Chain length scaling (20% single loss):** Gentle whole laps maintain ratios of 0.60, 0.62, and 0.64 at 5, 20, and 40 robots (10 teams at 40). At 5 robots, quiet waves win (0.50); chains over 40 robots fall back to waves ([table](ALL_TABLES.md#poor-radio-rows)).

### The Self-Test: Detecting a Degraded Robot

Because whole-lap timetables assign bespoke meeting times per link, an unannounced slow robot disrupts meetings across the chain. Each robot therefore monitors its own actuation health (`cpp/self_test.hpp`; always on for whole-lap timetables, optional for waves):

```text
for every lap that I ask my wheels for: value = laps driven / laps asked
scatter = spread of these values, learned from the differences between successive laps
the last 3 laps agree with each other, and the mean of the last m laps (m = 3 .. 20)
        is off by more than 15% and by more than 8 scatters / sqrt(m):
    that mean is my health; my limits shrink with it; new record number,
    so the team makes a new timetable; I ask my wheels for more by the same factor
```

**False-alarm rate (no degraded robot):** 0 across 800 runs at 2% and 5% noise; 1 in 14 runs at 10% noise; frequent at 20% noise (with $< 1\%$ impact on deviation; [table](ALL_TABLES.md#self-test)).

**Why the 15% deadband is deliberate:** Under 40% packet loss, unnecessary timetable rebuilds cause hours of elevated staleness; a tighter 6% threshold did more harm than good ([details](ALL_TABLES.md#poor-radio-trouble)).

Degraded-robot test (one interior robot permanently at half speed from $t = 4{,}000$ min, 20% lost meetings, 100 fresh teams; first two counts from the fault onward, last three over the final 3,000 min):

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

- **Self-test impact:** Without it, a degraded robot breaks whole-lap timetables (56/100 exceed 600 min with lossless radio; 81/100 with 20% loss, 9 cut). With the self-test, counts drop to 1 and 10 (1 and 17 gentle), with **0 teams cut**. At 40% loss, all methods experience multi-hour stalls.
- **Baselines:** Full-speed repaired max-consensus with decaying trim has the fewest stalls up to 20% loss (0 and 4 of 99), at ~2× the deviation of gentle whole laps; waves with self-test achieve the lowest deviation (1.5–1.7 mHz) at higher staleness.
- **Dead robot:** Under 20% loss, 5/100 whole-lap teams briefly pass 600 min before all recover; dropping a dead neighbour takes ~11 hours median (60 separate teams) due to the 36-miss threshold.

**Untested areas:** Most whole-lap tests used 11 robots, uniform speed limits, and 2% noise (rings with single losses only; 40% loss faults for slow robots only). Trees and cyclic graphs fall back to waves. One-sided links, clock drift, and unshared contact locations were not tested with whole-lap timetables. The local search has no optimality proof (tripling search effort saved 0.7% across 16 teams).

## 8. Adversarial Stress-Testing

Fuzzed across random topologies (chains, trees, rings, chorded trees), 3–16 robots, heterogeneous limits, mixed directions, parameter settings, speed noise, speed bias, clock drift, and 1–8 injected events (halts, failures, stateless/stateful returns, speed changes, late joins), followed by 3,000 min recovery and 1,000 min evaluation on held-out seeds:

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

**Interpreting the columns:** The `"never healed"` column checks a generous threshold (~3× nominal staleness); the rightmost columns measure how often actual peak staleness meaningfully exceeds the nominal timetable promise.

- Under reliable communication, seed `61387` simply needed 3,000–4,000 min to heal, while seed `61075` (3% noise, zero reserve) never settled — underscoring the importance of a speed reserve.
- Under packet loss, nominal timetable peaks are routinely exceeded.
- $K \le 2$ is unsupported: occasional teams fail to merge (whereas 2,000 of 2,000 teams at $K = 3, 4$ converged to a single timetable; [table](ALL_TABLES.md#one-timetable)).

**Independent verification:** Separate position-only replay code (`tables_protocol.replay`) re-evaluated 27 runs (3 teams × 9 regimes), matching peak staleness within 0.7%, mean staleness within 0.1%, and deviation within 0.3%, with zero speed-limit violations ([table](ALL_TABLES.md#replay)).

## 9. Square Grids: The Mirror Rule

On a $k \times m$ square grid of identical loops, alternating mirror-image travel directions achieve peak staleness $\max(k, m)/2$ laps with point contacts (proved optimal) and 0.15 laps less with our radio range ([`STATEMENTS.md`](../../docs/STATEMENTS.md), S12 and S13a). While the pattern itself is known (Díaz-Báñez et al.; Caraballo et al.), **the mirror rule enables robots to discover both directions and mirror phases autonomously** — without a map, leader, shared clock, or pre-assigned directions. Each robot knows only its own loop, speeds, and (beyond Section 1) which phases along its loop border a neighbour:

```text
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

Implemented in `cpp/mirror.hpp`, with a concise pure-Python version in [`examples/mirror_rule.py`](../examples/mirror_rule.py) (~15 s).

**Why it works on square grids (and where it fails):** Reflecting around any 4-cycle of a square grid returns to the starting phase and orientation, so mirror constraints are globally consistent (even with holes in the grid; Díaz-Báñez et al., arXiv:1902.05107, Lemma 4 & Thm 5). It is *inconsistent* on non-bipartite topologies such as 3-cycles and must not be used there. To our knowledge (after a brief search), autonomous discovery of both directions and phases purely via local encounters is new, though convergence is currently **[measured]** rather than proved.

**Baselines compared below:** *Good trim* sheds ~2/3 of remaining lead per lap (our strongest grid tuning); *directions told* pre-assigns alternating directions at launch; *same start-up, all turn alike* runs lines 1–10 without direction flips to isolate the pure effect of opposite turns.

Setup: 2% speed noise, 5% reserve for the mirror rule, random starts, held-out teams; times in fastest-robot laps over 600-lap runs (last 200 laps judged; *lost* = incomplete awareness or staleness $> 600$ min $\approx 54$ laps):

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

- **Versus same-direction rules:** Peak staleness drops to 1.9, 3.5, and 5.6 laps vs. 3.3, 6.4, and 10.5 laps — driven almost entirely by alternating turns rather than the start-up routine. (Against centrally phase-optimized same-direction schedules — 4.96 on $7 \times 7$ — the margin is narrower.)
- **Versus pre-assigned opposite-turn max-consensus:** Steady-state freshness is identical; the mirror rule's advantage is faster, more reliable convergence (15, 22, and 29 laps median vs. 32, 52, and 87 laps, with 0 teams lost at lap 200 vs. 12/100, 17/100, and 16/40). *(0/100 allows up to 3% true failure rate at 95% confidence; 0/40 up to 7%.)*
- **Deviation:** Comparable — 0.88× ideal max-consensus vs. 0.92–0.95× (slightly lower purely from the 5% speed reserve).
- **U-turns:** Discovering directions requires 1.6–2.2 U-turns per robot during start-up (up to 10 for a single robot), relaxing the strict forward-only assumption during initialization (modelled as instantaneous here; physical robots will start slower). Pre-assigning directions eliminates U-turns at the cost of ~10 extra start-up laps.

**Weaknesses of the mirror rule** ($7 \times 7$ grids, 60 fresh teams per regime, 400 laps, last 200 judged, vs. repaired max-consensus with good trim; medians exclude lost teams, favouring the baseline; [table](ALL_TABLES.md#mirror-trouble)):

- **Speed noise (keep reserve $\approx 2\times$ noise):** With only 5% reserve, peak staleness degrades to 11.7 laps at 5% noise and 34.6 laps at 10% (vs. 6.5 and 6.7 for the baseline). Raising reserve to $2\times$ noise restores the mirror rule's median lead (4.6 and 6.3 vs. 6.5 and 6.7 at lower deviation), though its worst 5%-noise team reaches 7.8 vs. 6.7 laps.
- **Lost meetings:** The lead shrinks at 5% loss (5.6 vs. 7.5) and 20% loss (8.5 vs. 9.1), and **reverses at 40% loss (17.4 vs. 13.0)** and under bursts (20% bursts: 17.2 vs. 13.4; 40% bursts: 33.1 vs. 21.0). However, the mirror rule stayed connected on **840 of 840 teams** across all 14 cases, while the baseline lost 4 and 12 of 60 under 20% and 40% random loss (8 and 16 under bursts).
- **Chains:** Unhelpful — on an 11-robot chain all methods land at 5.6–5.8 laps. (Trees were not tested in this simulator.)
- **Grid holes & sensor errors:** Removing 20% of grid cells erodes much of the gain (5.9 vs. 6.9 laps). Clock drift of 1% has no effect; 0.01-lap phase error adds 0.8 laps.

**Single-robot disturbances** ($7 \times 7$, 2% noise, 60 teams; [table](ALL_TABLES.md#mirror-events)): Every team recovered its baseline peak within 20 laps after a halt, temporary slowdown, stateless reset, or late launch. A robot permanently stuck at half speed raises peak staleness from 3.5 to 4.9 laps (baseline: 6.4 to 7.8 laps).

**Permanent robot death** causes a prolonged transient as neighbours periodically search for the missing partner, raising staleness to 10.5 laps median (16.9 worst) — worse than max-consensus, which ignores missing neighbours. By 200 laps post-failure, all teams settle to $\le 4.3$ laps (the static level of a grid with one hole; [table](ALL_TABLES.md#mirror-dead)).

**Ablation study** ([table](ALL_TABLES.md#mirror-parts)): Dropping the farewell lap (line 4) increases start-up time by 50%; dropping neighbour search (line 8) leaves 5/100 teams disconnected; dropping the speed reserve (line 7) causes 100% of teams to lose contact once any robot slips.

## 10. What Is Not Claimed

- Express waves are *not* fresher than well-tuned max-consensus, nor more tolerant of speed noise up to 10%. Their value lies in substantially lower deviation at moderate staleness, reliable connectivity ($K \ge 4$) across adversarial starts, and robustness on non-chain topologies.
- No general convergence proof or worst-case settling bound exists beyond the launch-bit bound (Section 4) and tree dead-neighbour timeout (Section 3); without the bit, or after losses, neighbour discovery is randomized with an exponential tail.
- Whole-lap timetables and the self-test were evaluated primarily on 11-robot chains (other lengths and rings appear in one table each) and have not been benchmarked against a proven optimum.
- The mirror rule lacks a convergence proof, was tested only on square grids up to $11 \times 11$ plus one chain, requires robots to know which sides hold neighbours, and does not beat pre-assigned alternating-turn max-consensus once both have settled. The mirror pattern itself is prior art; our novelty check on autonomous discovery was brief and is not exhaustive.
- Messages scale with team size; communication is instantaneous; physical dynamics and collisions are omitted.
- Wave timetables use spanning trees (extra cycle edges help only incidentally). Our repaired max-consensus is our own baseline, and stronger local rules may exist.
- Standard building blocks (timestamp flooding for clock sync, sequence-numbered link-state updates, local phase-tracking control, and clockless recovery for stoppable robots — Pasqualetti et al., Scherer & Rinner, Aragues et al.) are credited in [`PRIOR_ART.md`](../../docs/PRIOR_ART.md).
