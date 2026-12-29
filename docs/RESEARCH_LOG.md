# Research Log

This log records how the project evolved, which hypotheses held or failed, what mistakes we caught and corrected, and which questions remain open. Everything reported here is computed or simulated — nothing has been run on physical robots. When citing a specific result, please consult [`STATEMENTS.md`](STATEMENTS.md) for the exact hypotheses and conditions (labels such as S12 refer to entries there).

**Key terminology.**
- **Staleness (age):** How old the oldest information is that any robot holds about any other, measured either at its *peak* or as a *time average*.
- **Deviation:** The sum across all robots of $|\text{actual speed} - \text{preferred speed}|$.
- **Max-consensus:** A decentralized rule where any two meeting robots adopt the faster of their two speeds, eventually converging to the team's fastest preferred speed.
- **$1.3\times$ (etc.):** Allowing staleness up to $1.3$ times that of ideal max-consensus from its best starting phases.
- **Express waves:** Schedules in which each robot accelerates only while relaying a wave of updates (once every $K$ laps) and completes whole laps near its preferred speed in between.
- **Same turn / opposite turns:** All robots circling in the same direction, versus neighbouring robots circling in opposite directions.
- **Point contact vs. radio range:** Communicating only at the single closest point between two loops, versus communicating anywhere within a finite radio radius.
- **Slowed common speed (baseline):** A single shared speed for the entire team, slowed until its staleness matches ours.

## 1. The Question and Research Process

Cha and Shell (IROS 2026) demonstrated that robots patrolling fixed loops face a fundamental trade-off between keeping information fresh and staying near their preferred lap speeds. We set out to understand how sharp that trade-off really is.

The initial phase developed express waves, bounds S1–S11, the centralized planner, and a decentralized protocol. Two rounds of automated review uncovered several overstatements and errors in those initial claims (documented in Section 4). We then ran five additional automated research rounds to test deeper ideas:

| Round | Lines of inquiry | Key outcomes |
|---:|---:|---|
| 1 | 8 | Alternating travel directions on grids; timing margins for robustness; discovered our earlier grid baseline was too weak |
| 2 | 7 | Exact peak staleness and optimality proof for grids with point contacts; four-loop Fig. 9 analysis; decentralized discovery of opposite turns |
| 3 | 4 | Four-loop experiments in the official Robotarium simulator; decentralized whole-lap timetables for lossy radios; exhaustive census of small layouts |
| 4 | 4 | Certified lower bounds for 11-robot chains; express waves formulated via Graphs of Convex Sets (GCS); noisy-execution studies |
| 5 | 3 | Crossing loops of Fig. 4; robot-to-loop assignment ("who drives where"); independent search baselines to check for missed plans |

Every idea went through a four-stage filter:

1. **Quick test** on a handful of teams (most ideas were discarded here).
2. **Independent replay** using a separate position-only checker to verify staleness and deviation directly from trajectories.
3. **Fresh test teams**, drawn after tuning was frozen whenever feasible (see Section 3).
4. **Adversarial stress-testing**, rebuilding results with independent code designed to break them (for top ideas in Round 1, and nearly all tracks thereafter).

**Strengthening the baseline mattered most.** Making the single-speed baseline as strong as possible overturned more preliminary claims than any other step. Incrementally, we allowed the shared speed to slow down to match our staleness, optimize its starting phases, choose travel directions freely, and match our timing/range margins. We also added a second baseline permitted to vary its speed within a lap. For decentralized protocols, the baseline is our repaired max-consensus; under lossy radios, we evaluate it across multiple speeds and two phase-correction rules, keeping whichever yields the lowest deviation.

**Why we stopped.** The final two rounds did not alter any headline finding. Most remaining questions require human judgement, access to the IROS authors' code/data, or physical hardware runs (Section 7). No human peer reviewer has checked this work.

## 2. Hypotheses Tested

| Hypothesis | How it was tested | Outcome | Reference |
|---|---|---|---|
| Hurrying only while relaying news beats slowing everyone down | Planned schedules on 80 teams of 11 robots, plus grids | **Partially held.** Clear advantage at 11 robots from $1.2\times$ staleness upward; at $1.05\times$ and $1.1\times$, waves win in only 4 and 15 of 80 teams. | `STATEMENTS.md`, §2 |
| The deviation cost of fresh news stays bounded as team size grows | Proof; chains up to 10,000 robots | **Held** on chains with point contacts. | S2, S3 |
| With less than one extra lap of staleness, no strategy beats a common speed | Proof; adversarial search | **Held** on chains and along a single route in a tree (point contacts). **Failed** on large grids. | S4, S17 |
| Alternating turns improve freshness on square grids at zero deviation cost | Position-based replay | **Held:** 30–35% fresher than the best same-direction schedules found, though with tighter error tolerance. | S12, S13 |
| Nothing beats alternating turns on square grids | Proof; exhaustive search on small grids | **Held** for point contacts. **Failed** with a finite radio range starting around $410 \times 410$ robots; open for smaller grids. | S12, S13d |
| Alternating turns are universally helpful | Honeycombs, trees, irregular maps, all small layouts | **Failed.** 18–29% staler on honeycombs; suboptimal on 19 of 55 small layouts. | S15 |
| Reversing robots helps on the loops depicted in the IROS paper | Official Robotarium simulator with noise | **Held** for our reconstructions of Figs. 9 and 4 with coordinated starting phases. From random starts, gains occur only by chance (and crossing loops become unsafe). | S18, S18b |
| Express waves can be strictly fresher than any common-speed team | Chains up to 1,000 robots with radio range | **Held** starting at 57 robots; does not hold at 11 robots. | S5, S14 |
| Our 11-robot plans are close to globally optimal | Certified lower bounds (point contacts) | **Partially held.** Captures at least 72% of the maximum possible saving in the median (45% worst case). Unknown with a finite radio range. | S9 |
| Much better wave schedules exist that our planner missed | Three search algorithms, two independently written | **None found.** All agree on 6/6 teams at $1.1\times$; at $1.3\times$, long searches save 2% more in the median (up to 14%; scripts omitted). No optimality proof. | `STATEMENTS.md`, §2 |
| A small timing/range margin makes wave plans robust | Phase errors up to 1% of a lap, 2% range reduction | **Held within the margin.** All 24 noisy Robotarium runs (and 12 with an independent controller) held their target when started on schedule. Just beyond the margin, one missed meeting raises peak staleness by 23% median (up to 45%; scripts omitted). | [`PLANNER.md`](PLANNER.md#late-robots) |
| Express waves tolerate speed noise better than a common speed | 0–20% speed noise | **Failed up to 10% noise:** repaired max-consensus is fresher and equally reliable. At 20% noise, waves lose fewer teams. | [`PROTOCOL.md`](../online/docs/PROTOCOL.md), §7 |
| Robots can establish express waves without a central planner | 300 teams across graphs and fault modes | **Held** in simulation for $K = 4$. At $K = 2$, waves perform worse than slowing down. | `PROTOCOL.md`, §§5–7 |
| Robots can discover alternating grid directions via meetings alone | Grids from 16 to 121 robots | **Held** with reliable radio. Degrades when noise matches the speed reserve, at 40% random loss, or at 20% burst loss. Not useful on chains. | `PROTOCOL.md`, §9 |
| Published max-consensus can permanently split a team | 300 teams; proof | **Partially held.** Connects 188/300 teams on discrete-grid speeds (vs. 299/300 with our repair). Without noise, speed ties, or simple speed ratios, it always connects eventually. | S16; `PROTOCOL.md`, §5 |
| Express waves survive a lossy radio | 20% and 40% lost meetings | **Failed** for standard waves (staleness spikes). **Held** on chains using decentralized whole-lap timetables with multiple meetings per period (except under 40% burst loss). | `PROTOCOL.md`, §7 |
| Express waves fit cleanly into a Graph of Convex Sets (GCS) | Small robot chains | **Partially held** when given one meeting per pair per wave direction. Rounding degrades from 8 robots onward; our main planner finds better plans. | [`gcs/README.md`](../gcs/README.md) |

## 3. Core Experiments Supporting the Paper

Run commands from the repository root. `ONLINE` abbreviates `cd online; python -m expresswaves_online run` (substituting `show` for `run` prints saved results).

| Experiment | Team counts & held-out freshness | Command / script |
|---|---|---|
| 11-robot chain, radio range, margins, two baselines | 80 teams (39 inspected during development; the 41 held-out teams give 36, 40, and 41 wins at $1.2\times$, $1.25\times$, and $1.3\times$) | `checks/paper_setting_planner.py full` |
| 11-robot chain, point contacts: universal lower bounds | 40, 40, and 10 teams across three staleness budgets | `checks/s9_limits.py` (verifies saved certificates and plans; search script omitted) |
| Patrol grids of 16, 49, 121, and 225 robots with margins | 5 teams per size (search tuned on chains of 11, 30, and 60) | `checks/grids_planner.py` |
| Deviation cost vs. size on chains of 10 to 10,000 robots | 400 teams per size (40 from 3,000 upward); no tuning | `paper/scripts/fig4_price.py` |
| Alternating turns: exact values and stress tests | Deterministic (identical robots) | `checks/s12_opposite_turns.py`, `checks/s13_radio_range.py` |
| All 55 layouts of 2 to 6 tangent circles | Deterministic (identical robots) | `checks/s15_small_layouts.py` |
| Four loops of Fig. 9 in the official Robotarium simulator | 12 teams, plus 12 with an independent controller | `robotarium/four_loops.py study` |
| Two crossing loops of Fig. 4 in the official simulator | 12 teams | `robotarium/two_loops.py study` |
| Eight robots in a row, express waves, official simulator | 12 teams (targets calibrated on draws 0–3) | `robotarium/code/study.py` |
| Connectivity across 11-robot teams, noiseless | 300 teams | `ONLINE connected` |
| Express waves vs. slowed repaired consensus | 150 teams | `ONLINE frontier` |
| 40% lost meetings; single robot stuck at half speed | 600 teams each (timeout threshold tuned on separate teams) | `ONLINE patience`, `ONLINE trouble` |
| Whole-lap timetables under lossy radio, 11-robot chain | 200 fresh teams across all 4 loss regimes (quoted $0.60\times$ setting tuned on separate teams after an initial $0.81\text{–}0.82\times$ setting) | `ONLINE poor-radio` |
| Autonomous grid direction discovery (mirror rule) | 100, 100, and 40 held-out teams | `ONLINE mirror-grids` |
| Express waves via Graphs of Convex Sets | 1 worked example; 11 teams of 4–11 robots | `gcs/example.py`, `gcs/sizes.py` |

`./reproduce.sh full` reproduces all experiments above except `gcs/sizes.py`. [`paper/NUMBERS.md`](../paper/NUMBERS.md) maps every number in the paper to its source.

## 4. Mistakes Caught and Corrected

Below is a transparent log of claims we originally made and later withdrew or narrowed.

### Baselines that were initially too weak
- **"Our plans beat a common speed on grids."** Early comparisons prevented the common-speed baseline from optimizing travel directions. Once allowed to use opposite turns, the common speed wins most tight-staleness comparisons.
- **"11 robots: 22, 28, and 36 wins of 40 teams."** Plans carrying margins were compared against a baseline with no margins.
- **"With one robot stuck at half speed, the baseline loses most teams."** True only under its first phase-correction rule. With an improved trim rule, it loses zero teams when the robot remains slow and communication is reliable.

### Claims that were stated too broadly
- **"Nothing beats opposite turns"** → Holds for point contacts only.
- **"Opposite turns halve staleness on grids"** → True on large squares relative to the *published* same-turn rule; relative to the *best* same-turn phases found, the gain is roughly one-third.
- **"On square cells, always alternate turns"** → Holds on complete rectangles; on irregular polyomino shapes, same-direction or hybrid patterns are often better.
- **"Below one extra lap of slack, a common speed is always optimal"** → Fails on large square grids.
- **"Plans fail if robots are up to 1% of a lap late"** → True only for plans generated without a timing margin.
- **"GCS discovers express waves automatically"** → Our GCS formulation explicitly supplies one meeting per neighbour pair per wave direction.

### Ideas we dismissed too quickly
- **"Whole-lap timetables give no gain on $11 \times 11$ grids."** A better search later found 2–8% savings on four teams (script omitted).
- **"Overlapping circles offer no advantage."** True only on chains.
- **"Single-base reporting gives no extra gain."** True only when the base sits at the middle of a chain (a few percent at $1.3\times$).
- **"Loop-swapping gives no gain."** True only under lossless communication. (See Section 6 and S18b for these three.)

### Mathematical statements revised after review
- **"The published patrol rule takes roughly $k$ laps on $k \times k$ grids."** Misquoted: Acevedo et al. prove an upper bound of $(k+m)/2 - 3/4$ on $k \times m$ grids; proving this bound is achieved exactly is ours.
- Initial versions of S1–S11 contained missing hypotheses or minor errors, which clarified which assumptions are genuinely essential:

| Original wording (flawed or overbroad) | Corrected statement |
|---|---|
| S2 for robots that "can run at speed $W$" | Fails with the $S^*$ of S1 if some robots can exceed $W$; $S^*$ is tied to $W$. |
| S3 and S4 for "point contacts at arbitrary phases" | Fails if an interior robot's two contacts coincide; S3 now includes a dedicated case for coincident contacts, while S4 excludes them. |
| S4 stated without topology scope (calling grids "a warning, not a counterexample") | Holds on chains and single routes in trees; S17b gives an explicit counterexample on large grids with point contacts at zero slack. |
| Below one extra lap, "slowed max-consensus is optimal" | A *single common speed* is optimal; this coincides with slowed max-consensus only when the top speed equals the fastest preferred speed. |
| S5a without a patch condition (later: "at most one lap") | The contact patch must span strictly less than one lap across the diagonal. |
| S5b with an unspecified "centre" | Must be the midpoint of two mirror-image extreme corners; another choice can exceed the formula (5.12 vs. 5.00). |
| S6 without requiring distinct contact phases | The deviation cap fails when contacts coincide. |
| S7 exact lap rates "at the cost of S2", quoting common-speed costs 3.0 and 6.0 (at 11 and 30 robots) | Cost is given by S7(c); the common-speed costs are 2.11 and 5.75 because the optimal common speed is often faster than the minimum needed. Exact rates still deviate less. |
| S9: initial code missed cells; "any strategy" proof had a gap; 4-robot common-speed cost listed as $0.794W$ | Code and proof fixed, bounds recomputed and cross-checked by an independent program (minor adjustments); corrected common-speed cost is $0.991W$. |
| S10: "one extra lap per separating robot" | False on general graphs; corrected in S10a. |
| Quoting "best timetable found" at $K = 1.5$ and $2$ as a wave victory | A slowed common speed had been omitted from the comparison. It is provably optimal for $K < 2$ and tied for best found at $K = 2$ across all listed S9 teams. |
| "At 11 robots, waves already save deviation" (S5b: 2.57 vs. 3.5 at top speed) | A slowed common speed matches the peak at deviation 2.05; waves beat it in 29% of random teams. |

## 5. Approaches Explored and Dropped

Most exploratory scripts behind this section were not kept in the repository.

**Grids and alternative maps:**
- *Single-hub waves with same-direction turns:* Phase errors of just 0.002 laps spiked peak staleness by 32–72%, and alternating turns outperformed them regardless.
- *Sub-harmonic speeds (1/3 or 1/4 of the common rate):* Longer periods cost more staleness than the better speed match saved (in short searches).
- *One-way lanes with same-direction turns:* 5.1 laps on $7 \times 7$, compared to 3.3 laps with alternating turns.
- *Greedy local phase adjustment (per robot or per pair):* Converged near the published half-lap spacing or deadlocked the team out of contact.

**11-robot chains and timing disturbances:**
- *Multiple waves per period, exhaustive search over all 1,024 crossing orders for single-wave plans, extended annealing:* Did not improve on our main planner.
- *Forcing meetings at contact centres:* Safe, but sacrifices the entire deviation advantage.
- *Shrinking radio range alone as a safety margin:* Does not protect against late robots.
- *Express waves under 5% speed noise without closed-loop correction:* Held in only 9 of 40 teams (versus 40 of 40 for a slowed common speed).
- *Letting a late robot shift the shared clock:* Prevents convergence. *Having its partner wait for it:* Yields no benefit.
- *Robotarium's default barrier certificate on the four loops:* Enforces 0.32 m separation, blocking all communication at a 0.30 m range.

**Lossy radios and start-up:**
- *Cancelling scheduled meetings after a wave passes:* No benefit up to $1.4\times$ staleness.
- *Waiting at contact points until the neighbour arrives:* Fastest cold start under lossless radio, but violates continuous motion and loses its lead once 5% of meetings fail.
- *Dropping an unresponsive neighbour after 3 periods instead of 8:* Causes frequent false drops of healthy neighbours.
- *Peak staleness of repaired max-consensus under 40% packet loss:* Three independent programs produced three different numbers; left unsettled and reported only in [`ALL_TABLES.md`](../online/docs/ALL_TABLES.md).

**Analogies from other domains:** Ideas borrowed from railway timetabling, traffic-signal green waves, firefly synchronization, and elevator dispatching either reduced to schedules we already had or showed no estimated benefit.

## 6. Side Results Worth Future Exploration

Numbers below without a linked script or document come from exploratory experiments omitted from the repository.

- **Under-emphasized theorems:** Bounded concurrency of sprinting robots (S6); maintaining exact preferred long-run lap rates for every robot (S7); heterogeneous speed limits on trees with contact regions (S8); general graphs (S10).
- **Robot-to-loop assignment ("who drives where").** *Applies only when loops are interchangeable and preferred speeds belong to robots rather than loops* (differing from Cha and Shell's problem). Placing slower robots toward the ends via standard linear assignment cuts wave deviation by a further 22% at $1.3\times$ staleness (median over 16 fresh 11-robot teams; range 2–42%). See [`examples/who_drives_where.py`](../examples/who_drives_where.py) and `STATEMENTS.md`, §2.
- **Swapping loops at every meeting.** Another variant with interchangeable robots (one per loop): on an 11-robot chain with 40% lost meetings, mean staleness drops from 13.4 to 6.4 laps at identical lap rates. However, swapping gives no benefit without packet loss, hurts on star topologies, and loses to whole-lap timetables at $1.45\times$ staleness. Crossing paths also introduce collision risk, and robots must swap unconditionally rather than only on missed contacts (to prevent two robots sharing one loop). The loop-swap manoeuvre itself is known ([`PRIOR_ART.md`](PRIOR_ART.md), §6c).
- **Single-base reporting.** When information only needs to reach a base at one end of a chain, waves beat a common speed starting around just 2% extra staleness: 10–20% lower deviation at $1.02\text{–}1.2\times$ minimum staleness, and ~40% lower at $1.3\times$ (medians). Unidirectional waves toward a sink are known in sensor networks.
- **Operating without a shared clock.** Averaging local clocks upon meeting (a standard consensus method) preserved plans with a 1% timing margin under clock drifts up to 0.3%, breaking down between 0.3% and 1% (initial clock skew $\le 0.2$ s).
- **Catch-up strategy for a delayed robot.** A delayed robot should sprint to the nearest whole-lap slot of the unchanged timetable. In a motion-model replica using plans with a 1% timing margin, a single halt of up to 10 s caused at most one extra period of staleness once (longer halts degraded further; see [`robotarium/README.md`](../robotarium/README.md#if-you-change-the-plan)).
- **Soft timing margins.** Requiring only that neighbours overlap within a small window around the planned instant (rather than strictly at the exact instant) expanded tolerance from 1.5% to 2.5% of a lap at equal deviation (measured, not formally guaranteed).
- **Four overlapping circles in a square** (centres 1.7–1.9 radii apart): optimal mixed travel directions achieve 0.63–0.67× the peak staleness of same-direction motion.
- **Other diagrams from the IROS paper.** On the triangle of Fig. 1, reversing a robot helps only in a narrow range window; on Fig. 2, it yields a 7–13% improvement.

## 7. Open Questions (Ordered by Priority)

1. **Physical hardware validation.** Do the four-loop and two-crossing-loop improvements hold on real Robotarium robots with the authors' actual trajectories and communication range? (See [`robotarium/README.md`](../robotarium/README.md).)
2. **Fair courier comparison.** Our re-implementation of role-based accommodation connects only 125 of 300 teams, which may reflect implementation differences; a fair head-to-head comparison needs the authors' code.
3. **Robot vs. loop speeds.** In the intended application, does a preferred lap rate belong to the robot or to its loop?
4. **Unread literature.** Five unread references could overlap S12 (Liestman & Richards 1993; Hromkovič et al. 1995; Kortsarz & Peleg 1994; Farley & Proskurowski 1980; Caraballo's PhD thesis), and we had only abstracts/excerpts of Yu & Hsieh 2020 and Cohen & Kapchits 2009 ([`PRIOR_ART.md`](PRIOR_ART.md), §§6b and 8).
5. **Deviation lower bounds with finite radio range** (and any non-trivial deviation lower bound on grids).
6. **Exact minimum peak staleness on square grids with a finite radio range** for sizes from $2 \times 2$ up to ~$410 \times 410$: alternating turns are the best known, but optimality is unproved.
7. **The boundary at exactly one extra lap**, where S4 stops: is a single common speed still optimal on long chains? On certain short chains it is not.
8. **Convergence proofs for our decentralized protocols.** Guaranteed convergence to express waves or to alternating grid turns is currently established only empirically.
9. **Lossy communication beyond chains and rings**, and 40% bursty loss on any topology: none of our methods cope well here.
10. **Arbitrary small layouts.** With point contacts, a single common speed attains the global minimum peak staleness on all layouts up to 8 square cells. Does this hold for all layouts?

Additional open questions are listed in [`STATEMENTS.md`](STATEMENTS.md), Section 3.
