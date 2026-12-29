# Statements

Every claim of this repository, with its conditions, its status and the program that tests it. It belongs to the paper [which-way-round.pdf](../which-way-round.pdf), a companion to J. Cha and D. A. Shell, "Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets", IROS 2026 (below: *the IROS paper*).

**How to use it.** Find the claim in the table, follow the link, and read the statement with its conditions and limits. The arguments are complete but folded: click *Argument* to open one. To test a claim, run its program in [`../checks`](../checks) (Section 4). Please quote from here; short versions elsewhere may leave a condition out. What is owed to earlier work is in [PRIOR_ART.md](PRIOR_ART.md); every "new" means "to our knowledge".

**Status.** *Proved*: the full argument is below. *Computed*: calculated for the listed cases or values, no proof beyond them. *Certified numerically*: a bound for the listed teams, computed in ordinary floating point; the argument why it is valid is written below, and a second, separately written program confirms the numbers. *Measured*: simulation, or a search over random teams. *Conjecture*: believed, not proved. Results whose programs are not included are listed at the end.

**Who checked.** Statements, proofs and programs were made with AI assistance. Automated reviewers derived the arguments again and tested the claims with programs of their own. S1, S8, S10 and S11 were read without deriving every term again, and the last repairs to S1 to S11 were tested but not reviewed again. No human referee has read this file yet.

## Summary

Words: a *lap*, used as a time, is one round at top speed W. *Row* means equal top speeds and, unless a range is named, news exchanged at single points half a lap apart. *Peak* is the age of the oldest news in the team at the worst moment. *Deviation* is the distance from the preferred speeds w_i, added over the team. Exact definitions are in Section 0. *K* is the number of laps from wave to wave.

| | claim, with its main condition | status | program in `checks/` |
|---|---|---|---|
| | **Rows and trees** | | |
| [S1](#s1-least-staleness-any-strategy) | On a tree of loops no strategy has a smaller peak than S*, the slowest of the fastest relays plus one lap. In a row of n robots S* = n/2 laps | proved | `s1_floor.py` |
| [S2](#s2-the-timetable-common-sprint-speed-point-contacts-at-any-phases-any-tree) | A closed-form timetable has peak at most S* + K − 1 laps in a row at a deviation of at most 3W/K per robot; in a tree, with the best meeting place, S* + K laps and 4W/K. Point contacts, one top speed | proved | `s2_s6_timetable.py` |
| [S3](#s3-least-deviation-for-a-given-staleness-any-strategy) | In a row every strategy with peak S* + K − 1 laps deviates by at least (1/K) Σ (W − w_i) over the inner robots, if K is at most half of Σ (1 − w_i/W). Point contacts | proved | `s3_s4_deviation.py` |
| [S4](#s4-less-than-one-lap-above-the-minimum-one-common-speed-is-optimal) | With less than one lap above S*, one constant common speed is optimal among all strategies. Rows, and one route of a tree, with point contacts; false on large grids | proved | `s3_s4_deviation.py` |
| [S5](#s5-contact-regions-limit-of-equal-speeds-and-waves-that-pass-it) | With contact regions, (a) a limit for teams at one common speed in a row, (b) waves that pass it in long rows | proved; tables measured | `s5_regions.py`, `circle_world.py` |
| [S6](#s6-few-robots-sprint-at-once) | At most ⌈(n−2)/K⌉ inner robots of a row carry a wave at any instant (timetable of S2, waves meeting at an end) | proved | `s2_s6_timetable.py` |
| [S7](#s7-every-robot-at-exactly-its-preferred-long-run-lap-rate) | Every robot can keep exactly its preferred long-run lap rate, if K is large enough for the smallest margin between preferred and lowest speed. Point contacts, one top speed | proved; cost measured | `s7_exact_rates.py` |
| [S8](#s8-any-tree-any-convex-regions-every-robot-its-own-limits) | A timetable for any tree, any convex regions and every robot's own speed limits (lowest at most half the highest), with peak at most S* + 8√(M S*) + 28M, M being the longest fastest lap | proved, crude constants | `s8_any_limits.py` |
| [S9](#s9-how-close-to-optimal-are-the-timetables-found) | How far the best plans found are from the least possible, for listed teams in a row with point contacts. For 11 robots a limit for every strategy: the plans reach at least about 72% of the largest possible saving in the median | certified numerically | `s9_certificate.py`, `s9_limits.py` |
| [S10](#s10-general-connected-graphs) | General connected graphs: (a) a limit for every strategy, point contacts; (b) a timetable on one relay tree, without a constant-factor guarantee | (a) and the bound in (b) proved; quality measured | `s10_s11_graphs.py`, `relay_trees.py` |
| [S11](#s11-every-contact-once-per-period-is-slow) | A row in which every contact is used once per period G has peak at least nG/2 | proved | `s10_s11_graphs.py` |
| | **Which way round** | | |
| [S12](#s12-square-grids-let-neighbours-turn-opposite-ways-point-contacts) | On a k × m grid of equal circles, let every robot be the mirror image of its neighbours, so that neighbours turn opposite ways, all at top speed: the peak is exactly max(k, m)/2 laps, and no strategy does better. Point contacts, robots never stop. The published same-turn rule has (k + m)/2 − ¾ (k, m ≥ 2) | proved | `s12_opposite_turns.py` |
| [S13](#s13-square-grids-with-a-radio-range) | The same with a radio range: (a) exact peak, (b) a limit for every strategy, with a gap, (c) near-optimal if every pair meets once a lap, (d) beaten by waves from about 410 robots a side | a, b, c proved; d computed | `s13_radio_range.py`, `opposite_turns.py` |
| [S14](#s14-one-common-speed-in-a-row-turn-the-two-end-robots-round) | In a row at one common speed only the two end robots matter: turning them round gains .115 laps at gap .02 and range .25, whatever the length | proved | `s14_end_robots.py` |
| [S15](#s15-where-turning-opposite-ways-does-not-help) | Where opposite turns do not help: (a) honeycombs, (b) trees, (c) irregular maps; (d) the least peak of all 55 layouts of 2 to 6 circles. Point contacts in (a), (b) and (d) | a computed, b and d proved, c measured | `s15_other_layouts.py`, `s15_small_layouts.py` |
| [S16](#s16-when-published-max-consensus-surely-connects-the-team) | Published max-consensus surely connects the team in the end if there are no errors, one fastest robot and no small whole-number ratio to its speed | proved | `s16_max_consensus.py` |
| [S17](#s17-large-square-grids-one-common-speed-is-not-the-cheapest-way-to-the-freshest-news) | On large grids some timetables have the peak of opposite turns at less deviation than one common speed: 7 and 15% less at 15 × 15 and 21 × 21 (range), .90 of it at 41 × 41 (point contacts) | (a) measured, (b) computed | `s17_large_grids.py` |
| [S18](#s18-the-four-loops-of-fig-9-of-the-iros-paper) | Four loops fitted to Fig. 9 of the IROS paper, assumed range .30 m: two opposite robots turned round, time mean 1.03 → .55 laps, peak 1.18 → .85, at the same speeds, with agreed places | computed; measured in the official Robotarium simulator, not on hardware | `s18_four_loops.py`, [`four_loops.py`](../robotarium/four_loops.py) |
| [S18b](#s18b-the-two-crossing-loops-of-fig-4-of-the-iros-paper) | Two crossing loops of its Fig. 4: one robot turned round, peak .90 → .64 laps, time mean .40 → .22, with agreed places. Not a rule for all loops that cross | as S18 | `s18_four_loops.py`, [`two_loops.py`](../robotarium/two_loops.py) |
| | **Eleven robots** | | |
| [Section 2](#2-what-may-be-said-about-11-robots-the-size-of-the-iros-paper) | Row of 11 with a radio range, 1% of a lap and 2% of the range in reserve: waves beat the best equally stale common speed in 68, 75 and 79 of 80 random teams at 20, 25 and 30% more staleness than ideal max-consensus | measured | `paper_setting_planner.py` |

---

## 0. Model and words

Robot i circulates for ever, strictly forward (lowest speed above 0, as in the IROS paper), on its closed path. Phase is counted in laps, speed in laps per unit time. Limits [wmin_i, wmax_i], preferred speed w_i, fastest lap P_i = 1/wmax_i. Two robots exchange everything they know, both ways and at once, while their phase pair is in the rendezvous region.

- *Peak staleness*: largest value of the IROS paper's max_{i≠j}(t − I_ij(t)) once running. *Mean staleness*: its time average.
- *Team deviation*: time average of Σ_i |speed_i(t) − w_i|. The IROS paper measures from the speed at t = 0; the two agree if robots start at their preferred speed.
- *Point contact*: the region is a single phase pair. *Arc*: the part of a robot's path from which it can reach one given neighbour.
- *Common speed*: all robots at one constant speed with well-chosen fixed phases. **Ideal max-consensus** is the common speed equal to the fastest preferred speed. **Slowed max-consensus** is any lower common speed.
- *Chain*: what the README and the paper call a row. **Standard chain**: n ≥ 3 robots in a row, point contacts half a lap apart on every inner robot, the same top speed W for all, w_i ≤ W. P = 1/W and S* = nP/2. "Inner" means not one of the two end robots.
- Unless a statement says otherwise: no timing error, no lost robot, no limit on acceleration. A timetable needs a shared clock and knowledge of the chain or tree. Start-up, noise and faults are treated in [`../online`](../online), by simulation only.

**Not ours.** The value n/2 and the wave every lap (Kingston, Beard and Holt; Pasqualetti, Franchi and Bullo; for loops Acevedo et al. 2013), the inward wave on a tree of loops (Scherer and Rinner), two opposite waves per period and "delay = path + constant × period" (Lu et al.; Keshavarzian et al.; Guha et al., for sleeping sensors), different whole numbers of laps between meetings (Yu et al. 2019), and opposite turns on grids (Caraballo et al.; Díaz-Báñez et al.). [PRIOR_ART.md](PRIOR_ART.md) goes through this claim by claim.

---

## 1. Rows: the price of fresh news

For the standard chain.

> **The price of fresh news.** Let S* = nP/2.
> - (i) No strategy has peak staleness below S*.
> - (ii) For every whole K ≥ 1 there is a closed-form timetable with peak staleness at most S* + (K−1)P in which each robot's mean deviation is at most 3W/K. Hence peak staleness (1+ε)S* costs the whole team at most **6W/ε, however many robots there are**.
> - (iii) Peak staleness S* + (K−1)P, K ≥ 1 real, costs every strategy at least **(1/K) Σ_inner (W − w_i)**, provided K ≤ ½ Σ_inner (1 − w_i/W). For every whole K ≥ 3 some teams reach this value exactly.
> - (iv) While the allowed peak is less than one top-speed lap above S*, the exact optimum over all strategies is one constant common speed. When top speed is the fastest preferred speed, this is **slowed max-consensus: it cannot be beaten there.** The same holds along one route in a tree (S4). **It is false on large grids** (S17).

(i) is S1, (ii) S2, (iii) S3, which also covers larger K, and (iv) S4; all are proved. "Every strategy" includes centralised, aperiodic and message-holding ones.

**How to read it.** Σ_inner (W − w_i) is, up to the two end robots, what ideal max-consensus costs when W is the fastest preferred speed. So K laps of slack can divide that cost by at most K, and the timetable achieves this up to a constant.
- Guaranteed constant, wherever the condition in (iii) holds: 3n/Σ_inner(1 − w_i/W). That is 7.8 to 8.9 for the listed teams of 30 or more robots. For the listed teams of 11 robots the condition fails from K = 2 on.
- Found for those teams (best timetable found / proved least, n ≥ 100, K ≥ 2): 1.9-2.3 against all strategies by S3, and 1.01-1.13 against strategies that never hold a message (K = 3 to 11, S9).
- The constant is large when everybody already prefers nearly top speed; then one common speed can be the better choice. Example: 20,002 robots that all prefer .99W, K = 50: timetable 200W, lower bound 4W, one common speed at the same peak about 102W.

**K = 1 is a slowed max-consensus, never a gain of the waves.** Every comparison must include one common speed slowed to the same staleness.

**Where the waves start to pay (measured).** Random teams, preferred speeds U[.35, 1.5] over the fastest, point contacts, W = fastest preferred speed; plain timetable of S2 at full sprint speed with the best meeting place, against the best common speed at the same peak. 400 teams per entry (40 at n = 1000):

| teams in which waves deviate less | K = 2 | K = 3 | K = 4 | K = 5 |
|---|---|---|---|---|
| 11 robots (peak 1.18, 1.36, 1.55, 1.73 S*) | 1% | 55% | 88% | 97% |
| 30 robots (peak 1.07, 1.13, 1.20, 1.27 S*) | 0 | 98% | > 99% | 100% |
| 100 robots (peak 1.02, 1.04, 1.06, 1.08 S*) | 0 | 100% | 100% | 100% |
| 1000 robots (peak 1.002 to 1.008 S*) | 0 | 100% | 100% | 100% |

**The trade in numbers.** Team deviation as a fraction of ideal max-consensus, range over the teams (3; 2 at n = 300; 1 at n = 1000). "Best found" comes from a search, "proved least" is S3:

| n | peak / S* | K | best common speed | best timetable found | proved least, any strategy |
|---|---|---|---|---|---|
| 11 | 1.18 | 2 | .70-.74 | **the same** | .41-.44 |
| 11 | 1.36 | 3 | .61-.69 | .50-.58 | .25-.26 |
| 11 | 1.55 | 4 | .59-.69 | .38-.43 | - |
| 30 | 1.13 | 3 | .74-.77 | .63-.73 | .30-.32 |
| 30 | 1.33 | 6 | .53-.61 | .32-.33 | .15-.16 |
| 100 | 1.02 | 2 | .95 | **the same** | .49 |
| 100 | 1.04 | 3 | .90-.91 | .67-.71 | .32-.33 |
| 100 | 1.10 | 6 | .78-.80 | .35-.37 | .16-.17 |
| 300 | 1.10 | 16 | .79 | .14-.15 | .062 |
| 1000 | 1.02 | 11 | .95 | .21 | .091 |

At 11 robots teams differ far more than these three do. Over 400 random teams (5% / median / 95%) the best common speed is at .62 / .72 / .80 for K = 2, .48 / .60 / .76 for K = 3 and .41 / .57 / .74 for K = 4; the proved least at .00 / .40 / .47, .00 / .22 / .30 and .00 / .00 / .21. It is zero, so says nothing, in 9%, 38% and 70% of the teams. From 30 robots on the listed teams are typical. For 11 robots a computed limit is better than S3; its medians are .59, .31 and .18 for K = 2, 3 and 4 (S9).

---

## S1. Least staleness, any strategy

**Statement.** The contact graph is a tree. Every rendezvous region is one convex patch; on each robot the arcs towards different neighbours do not overlap (point contacts may share a phase). For robots u, v let f(u,v) be the fastest relay time along their route: every inner robot at its own top speed, every hand-over point chosen best. Then for every strategy

peak staleness ≥ S* := max over (u,v) of [ f(u,v) + max( P_k for inner robots k of the route; (1−β_u)P_u ; (1−β_v)P_v ) ],

where β_u is the length of u's arc towards its neighbour on the route. For every pair (u,v) the time mean of the staleness is at least f(u,v) + ½ max P_k over the inner robots k of the route.

With point contacts β = 0, so all robots of the route count, ends included, in both formulas. For the standard chain S* = (n−2)P/2 + P = nP/2.

**Closed form of f.** With arc centres c and offsets (x,y) on the giving and receiving robot, f = Σ_inner ((c_next − c_prev) mod 1) P_k + Σ_edges min over the patch of (P_k x − P_{k+1} y); at the two end edges only the inner robot's term counts.

*Proved.*

<details><summary><b>Argument</b></summary>

*f is a lower bound for any relay.* News from u to v must cross every edge of the route; take its first crossing of each. The robot that received it drives on to the next arc, a distance of at least ((c_next − c_prev) mod 1) + x − y, at speed at most 1/P_k. Sum, and minimise each edge separately.

*Inner robot k.* Let e be the end of k's arc towards u and s the start of its arc towards v (for point contacts, the two contacts; they may coincide). Split the best relay at the moments when k is at e and at s: f = f_up + gap(e→s)P_k + f_down. News that k brings to s was on board when k last left e, at time τ, so it is dated at most τ − f_up. News from the next passage of s reaches v no earlier than f_down after that passage. Just before that, v's knowledge is still from the earlier lap, whose τ lies at least (1 + gap)P_k before the next passage. Hence staleness ≥ f_up + (1+gap)P_k + f_down = f + P_k.

*Mean.* At time t the staleness is at least f plus the time since k last passed s, counted at t − f_down. Passages are at least P_k apart, so this term has mean at least P_k/2.

*End robots.* Between two contacts with its route neighbour, u is outside the arc for at least (1−β_u)P_u. If it leaves at a and returns at a', news dated ≥ a' reaches v at a' + f or later; just before that, staleness ≥ f + a' − a. If v leaves its arc at a and returns at a', it knows only news dated ≤ a − f until a'. ∎

</details>

*Limits.* Per pair and per direction, so it can be loose. With several patches per pair or overlapping arcs, news may cross several times per lap and the lap term is no longer valid.

## S2. The timetable (common sprint speed, point contacts at any phases, any tree)

**Statement.** All robots have the same top speed W (P = 1/W) and prefer at most W; any wmin_i ≤ w_i. For every whole K ≥ 1 and every contact chosen as hub there is a periodic timetable with period KP, one inward and one outward wave per period, such that:
- *chain, any hub:* peak ≤ S* + (K−1)P;
- *tree, best hub:* peak ≤ S* + KP; *tree, any hub:* peak ≤ S* + (2K−2)P;
- so K = 1 reaches the floor from every hub;
- time-mean deviation ≤ 3W/K for a robot with two contacts, 4W/K with more, 2W/K for a leaf;
- finding it takes no solver, and every leg respects the speed limits.

If some robots can go faster than W, all this stays true with S* computed as if every top speed were W. The S* of S1 with the true top speeds may then be smaller, and the bounds are not claimed for that one.

*Proved.*

**Construction** (time in units of P). Both waves meet at the hub at time 0, for both robots there. Measure the phases of robot j from its contact with its parent (at the hub: from the hub contact), and let a child sit at offset x in [0,1). If the outward wave is at j's parent contact at time b and the inward one at a, the child is met at b + x (outward) and at a − (1−x) (inward), all at speed W; if x = 0, at b and at a. Everything repeats with period K.

<details><summary><b>Argument</b></summary>

*Whole laps.* D = b − a grows by x + (1−x) = 1 from parent to child (by 0 if x = 0) and is 0 at the hub: always a whole number. So at every contact both waits, D and K − D (mod K), are whole numbers of laps at top speed. The wait of an inner robot between its last outward and its first inward child contact is a whole number of laps plus the forward distance between these two contacts. (If D = K−1 mod K, both waves meet at all of j's children, the two sprints are one and the same lap, and there is no such wait.) Running a wait at top speed is legal and covers at least the preferred distance. Take away whole laps as long as the distance stays at or above the preferred one: the result is legal and exceeds the preferred distance by less than one lap. So the nearest legal distance misses it by less than one lap.

*Cost.* Per period a two-contact robot sprints one lap in total, missing its preferred distance by 1 − w_i/W < 1, and has two waits: below 3 laps. A branching robot sprints at most two laps: below 4. A leaf has only the two waits.

*Staleness.* News from u to v changes from the inward to the outward wave at one robot j, arriving from one child and leaving to another. It waits there for the next outward wave, so the relay takes f(u,v) + m with a whole number m ≤ K−1. The next news follows K later: staleness ≤ f + K + m. On a chain no robot has two children, so m = 0. Since f + 1 ≤ S*, the chain and any-hub bounds follow.

*Best hub.* Staleness is also at most U + V + K, where U is the longest time from any robot to the hub contact and V from the hub contact to any robot. Claim: some hub has U + V ≤ S*. If U = 0 then V = 0 and there is nothing to prove; otherwise the slowest source and sink are not the hub robots themselves. For each edge look on which side its slowest source and slowest sink lie.

(1) Different sides for some edge: U + V = f(source, sink) ≤ S* − 1.

(2) Same side for every edge: orient each edge towards that side. A tree has no cycle, so some robot c has all its edges pointing to it. For a neighbour d of c, seen as hub edge, the slowest source lies behind some neighbour g ≠ d and the slowest sink behind some h ≠ d. If g ≠ h for some d, U + V is f(source, sink) or one lap more: at most S*. Otherwise put g = g(d), and let U_x, V_x be the slowest times from behind x to the contact (c,x) and back. Then U + V = U_g + V_g + 1. Following d → g(d) leads into a cycle of neighbours. For two consecutive members a, b of it, f(behind a → behind b) + f(behind b → behind a) = (U_a+V_a) + (U_b+V_b) + 1 ≤ 2(S*−1). So one of them, say a, has U_a + V_a ≤ S* − 3/2, and the hub at the d with g(d) = a has U + V ≤ S* − 1/2. (If two contacts of c coincide, the one-lap terms between them drop out and the same count gives U + V ≤ S*.) ∎

</details>

*Conjecture.* The best hub always gives at most S* + (K−1)P + about .65P: the largest excess seen is .648, after a search for bad cases.

*Remark: the family containing max-consensus.* W may be replaced by any common sprint speed V with wmin_i ≤ V for all i, at or below the true limit; waits may still use the true limit. S* and P are then those of speed V, and the deviation bounds (3V/K and so on) are claimed only for robots that prefer at most V. On the standard chain, K = 1 with V = n/(2S) is max-consensus slowed to peak staleness S.

## S3. Least deviation for a given staleness, any strategy

**Statement.** Chain (or one route in a tree), point contacts, **the two contacts of every inner robot at different phases**. Inner robot i has offset x_i from its left to its right contact, 0 < x_i < 1, fastest lap P_i and w_i ≤ 1/P_i. Let R = Σ x_i P_i, L = Σ (1−x_i) P_i, sums over inner robots. If the peak staleness between the two ends is at most S, then

team deviation ≥ B(x; S−R) + B(1−x; S−L).

Here B(x; D) is computed as follows. Let e_i = x_i(1 − w_iP_i) be the excess distance of robot i when it carries at top speed. Sort the inner robots so that w_1 ≥ w_2 ≥ ...; let s_j = e_1/w_1 + ... + e_j/w_j and E_j = e_{j+1} + e_{j+2} + ... (all remaining ones). Then B(x; D) = min of E_j/(D − s_j) over j = 0, 1, 2, ... with s_j < D.

If the two contacts of a robot coincide, news passes it at once in both directions: put 0 for its x_i *and* for its 1 − x_i, in R, L and both B. With that the statement and the argument hold unchanged. Without it the statement is false.

*Simple form.* The term j = 0 is Σe_i/D. It is the smallest whenever Σe_i ≥ w_1 D. On the standard chain with S = S* + (K−1)P this gives (iii) of Section 1: (1/K) Σ_inner (W − w_i), if K ≤ ½ Σ_inner(1 − w_i/W).

*Exact for some teams.* Take any whole K ≥ 3 and a standard chain whose inner robots come in blocks of K that prefer W/(K−1), W, ..., W, W/(K−1), at least K(K−1)/(K−2) blocks, and two end robots that prefer W/K. With the hub at an end every wait is then a whole number of laps at preferred speed, and the timetable of S2 costs exactly the lower bound, (1/K) Σ_inner (W − w_i). **So for no whole K ≥ 3 can the factor 1/K be improved.** For K = 2 this is open. Other blocks work too: with K = 5, blocks W/4, W, W/2, W, W/4 and 52 robots both values are 4W, against 20W for one common speed at the same peak. For other teams the gap comes from rounding waits to whole laps.

*Proved.*

<details><summary><b>Argument</b></summary>

*Kept journeys.* Take the left end's news. Let α_1 < α_2 < ... be the times at which fresher news of it reaches the right end, d_k the latest date arriving at α_k, and follow for each k an earliest-arrival relay, crossing contact e at c_k(e). Then c_k(e) < c_{k+1}(e) for every e: otherwise the fresher news could join journey k at e and arrive at α_k. Just before α_{k+1} the right end is stale by α_{k+1} − d_k, so

(1) transit_{k+1} + g ≤ S, with g = d_{k+1} − d_k > 0.

Transit is at least R, so with D = S − R the gap g is at most D, and journey k+1 has at most D − g to spare.

*Excess on one journey.* Robot i gets the journey at its left contact and first reaches its right contact after a time x_iP_i + h_i. It drives x_i in that time, so it exceeds its preferred distance by at least e_i − w_i h_i, and never by less than 0. The h_i sum to at most D − g. The least total excess is E(D − g): spend the time on the largest w_i first. This function is convex, decreasing and piecewise linear, with value E_j at D − g = s_j.

*Nothing is counted twice.* Different kept journeys meet robot i at its left contact at different times, hence on different laps; leftward journeys use the complementary part of the loop. This stays true if a robot holds a message for extra laps, because only the first arrival is used.

*Average.* Over a long time the journeys follow each other with mean gap g ≤ D. As E is convex, the mean excess per unit time is at least E(D−g)/g. On each linear piece of E this is of the form (A + wg)/g, which is monotone, so its minimum lies at a corner g = D − s_j. Deviation is at least excess. Add the leftward part. ∎

</details>

*Limits.* Point contacts only. **With contact regions we have no useful lower bound on deviation**; a computed one is far too weak (end of S9). With enough slack the bound is 0; for the listed teams of 11 robots this happens from K = 4 on. On a route in a tree the bound counts the inner robots of the route only.

## S4. Less than one lap above the minimum: one common speed is optimal

**Statement.** Chain (or one route in a tree) of n robots, point contacts, **the two contacts of every inner robot at different phases**, own top speeds, R and L as in S3. If the peak staleness is at most S and **S < min(R,L) + 2 min_i P_i**, then all robots of the chain (of the route) have the same long-run speed v, and v ≥ max( n/(2S), 1/(S−R), 1/(S−L), max wmin_i ). Hence team deviation ≥ min over such v of Σ|v − w_i|. In a tree, n, the sum and all maxima and minima run over the robots of the route; nothing is said about the others.

If the graph is a chain and Σ_inner x_i = (n−2)/2, for example with half-lap contacts, a constant common speed v has peak staleness exactly n/(2v), so it attains the bound whenever the best v is within everybody's limits.

**For the standard chain** (condition: S < S* + P):
- the best strategy of all is one constant common speed: the largest of n/(2S), the largest wmin_i and the median preferred speed;
- if top speed is less than 1 + 2/n times the fastest preferred speed (1.18 at 11 robots), **nothing beats ideal max-consensus at its own peak staleness.**

*Proved.*

<details><summary><b>Argument</b></summary>

Use the kept journeys of S3. Splitting journeys k and k+1 at contact e gives c_{k+1}(e) − c_k(e) ≤ S − R < 2 min P_i. Both robots at e are there at both moments and move strictly forward, so between them each drives a whole number of laps, at least one and fewer than two: **exactly one.** Nobody holds a message for an extra lap: with a hold at robot i, split at the contact before it; the gap there is at least P_i and the transit at least R + P_i, so S ≥ R + 2P_i, a contradiction. The same holds leftwards.

So over a time T every robot drives N + O(1) laps, N being the number of kept journeys: one mean speed v = N/T, at least 1/(S−R), 1/(S−L) and every wmin_i. On an inner robot each lap consists of one rightward stretch and one leftward stretch. These fill its whole time, so the transits of all kept journeys in both directions add up to (n−2)T − O(n). Summing (1) over both directions: (n−2)T + 2T ≤ 2NS + O(n), that is v ≥ n/(2S). The time average of |speed_i − w_i| is at least |v − w_i|. A constant common speed v needs Σx_i/v or Σ(1−x_i)/v for the transit and 1/v for the lap between waves; if both sums are (n−2)/2 this is n/(2v). ∎

</details>

*Limits.* Both conditions are needed. Three robots with all contacts at one phase and common speed v have peak 1/v, not 3/(2v). And above the limit on S, waves and held messages do beat the S4 value. If the P_i differ much, no strategy satisfies the condition (compare S1) and the statement is empty. K = 2, exactly one lap above S*, is not covered. Peak staleness and point contacts only.

**Not on graphs with loops.** The argument needs a single route between the two ends, and on large square grids the conclusion is false. S17b gives a timetable with point contacts that has the least possible peak, so no slack at all, and deviates less than the only common speed with this peak: .90 of it on 41 × 41 circles. S17a has saved plans with a radio range on 15 × 15 and 21 × 21.

## S5. Contact regions: limit of equal speeds, and waves that pass it

**S5a Statement.** Chain, convex patches, arcs of one robot disjoint. **On every edge the patch extends less than one lap across the diagonal** (range of x − y below 1, x and y being the two phases), so that a pair at equal constant speeds has at most one contact window per lap. If all robots run at one constant common speed w, then peak staleness ≥ (n − b_1 − b_{n−1})/(2w), where b_1, b_{n−1} are the laps spent in contact per pass at the two end edges (n ≥ 3; for n = 2 the peak is (1 − b_1)/w).

Without the condition this is false: two robots with a thin patch along x + y = const that extends 1.8 laps reach .49 laps instead of 1 − b_1 = .99. Exactly one lap is already too much: with the patch (.5, 0), (.6, .1), (.1, .6), (0, .5) two robots reach .4 instead of .9.

*Proved.*

<details><summary><b>Argument</b></summary>

Phase differences are frozen, so the pair at edge e is in contact once per lap for b_e laps, or never. On inner robot k one lap consists of: contact with the left neighbour, a gap g_k, contact with the right neighbour, a gap g'_k. What a robot brings into a contact window it had when it left the previous one. So rightward news from the end of the first window arrives, at the start of the last window, Σ g_k + Σ_{inner edges} b_e laps old, and is replaced one lap later. Rightward peak: 1 + Σ g_k + Σ_{inner e} b_e; leftward the same with g'_k. As g_k + g'_k = 1 − b_{k−1} − b_k, the two add up to n − b_1 − b_{n−1}. The larger is at least half. ∎

</details>

**S5b Statement.** Standard chain, but every region is the same convex patch, symmetric under exchange of the two robots, extending W_d laps across the diagonal (W_d < 1, because the arcs are disjoint); wmin ≤ W/2. Choose two opposite extreme corners of the patch (largest and smallest x − y) that are mirror images; their midpoint is called the centre. The centres on an inner robot are half a lap apart and its two arcs are disjoint. For every J ≥ 3 there is a wave timetable of period G = J − (J−3)W_d laps with peak staleness at most (n−2)/2 + G − (W_d/2)(n − 3 − 3⌈(n−1)/J⌉) laps. With J of order √n this is (1−W_d)n/2 + O(√n), against n/2 for equal speeds.

*Proved.*

<details><summary><b>Argument</b></summary>

Number the edges in blocks of J. The first edge of a block, where both waves meet, and its two neighbours are used at the centre; all others at the corner that shortens the hop, opposite corners for opposite directions. By symmetry each use of a corner shortens the hop before and the hop after by W_d/2 together. So the time D between the two waves grows by 1 − (s + s')/2 per hop, s and s' being W_d or 0 for the two edges involved. Over a block that is J − (J−3)W_d = G: the waves meet again at the next block.

*Waits.* At a centre a wait covers a whole number of laps. It lasts exactly one lap (top speed, legal), or at least two; then [D/2, D] is at least one lap long and contains a whole number. At a corner a wait lasts D ≥ 2 − W_d/2 laps and covers a whole number plus δ = W_d/2. If D < 2 + δ, the distance 1 + δ lies between D/2 and D; if D ≥ 2 + δ, the interval [D/2, D] is longer than one lap.

*Staleness* is transit plus G. At least n − 3 − 3⌈(n−1)/J⌉ inner edges are used at corners, each saving W_d/2; at the two end edges a corner only shortens the hop further. ∎

</details>

**In a circle world (measured).** Unit circles, gap .02, radio range .25, same sense of rotation: W_d = .308, so S*/n tends to .35 instead of .5. (Opposite sense: W_d = .079.) Our calibration, not the authors' paths. Laps at top speed; preferred speeds U[.25,1]W, lowest speed .2W, **one team per size**. J and the place where the blocks start are those with the lowest peak. The corners are planned for a range of .245 and played with .25.

| n | floor S1 | best peak of any equal-speed team at top speed | its deviation | waves: peak | waves: deviation | equal speed slowed to the waves' peak |
|---|---|---|---|---|---|---|
| 11 | 4.10 | 5.46 | 3.5 | 7.46 | 2.57 | **2.05** |
| 30 | 10.7 | 14.96 | 10.5 | 16.5 | **5.85** | 8.1 |
| 60 | 21.1 | 29.96 | 22.3 | **29.5** | **9.5** | impossible |
| 100 | 34.9 | 49.96 | 33.9 | **46.0** | **11.6** | impossible |
| 200 | 69.5 | 99.96 | 69.1 | **85.4** | **16.6** | impossible |
| 1000 | 346 | 500 | 362 | **383** | **42** | impossible |

At 11 robots the team shown is better served by a slowed common speed: same peak, less deviation. So are 71% of 1000 random teams; the waves deviate 1.11 times as much in the median (5% to 95%: .81 to 1.51). At 30 the waves win on deviation, in all of 250 random teams. In the rows from 60 on they are fresher than any equal-speed team *can* be, and gentler than one at top speed. If all robots turn the same way they are fresher from 56 robots on. If the two end robots of the equal-speed team may turn round (S14), its best peaks fall by .115 laps, to 5.35 at 11 and 14.85 at 30 robots, and the waves are fresher from 57 robots on (`opposite_turns.py`).

## S6. Few robots sprint at once

**Statement.** Chain, setting of S2, hub at an end, **the two contacts of every inner robot at different phases**, waits at constant speed. At any instant at most ⌈(n−2)/K⌉ inner robots carry a wave (one more for another hub). The team's deviation at every instant is at most ⌈(n−2)/K⌉(1 + H)W + 2W, H = 1 + 1/2 + ... + 1/(K−1). With K = 1 + ⌊εn/2⌋ fewer than 2/ε + 1 inner robots carry at once, for every n.

*Proved.*

<details><summary><b>Argument (laps at top speed)</b></summary>

D grows by one lap per hop, so both waves meet at edges 0, K, 2K, ... from the hub. These edges cut the inner robots into ⌈(n−2)/K⌉ blocks of K, the last one possibly shorter. Let X be the sum of the K outward offsets in a full block. The outward wave crosses the block in X laps and the inward one in K − X. Both start or end at the moments when waves meet at the block's ends, so one wave leaves the block exactly when the other enters: a full block has exactly one carrier at any time, a shorter one at most one.

If the carrier is the s-th robot of its block, the robots on one side of it are in waits of K−1, K−2, ..., K−s+1 laps and those on the other side in waits of s, s+1, ..., K−1 laps, all different on each side. The reciprocals of all of them add up to at most H, because 1/1 + ... + 1/(s−1) + 1/1 + ... + 1/(K−s) ≥ H; in a shorter block some of these waits are missing. A wait of m laps misses its preferred distance by less than one lap, so its robot deviates by less than W/m. The carrier deviates by less than W, the two end robots by at most W each.

A shorter block is without a carrier after the outward wave has left it and before the inward one enters. Its robots are then in waits of K−1, K−2, ... laps, again all different, so its share is at most H·W. ∎

</details>

*Example (measured, one team each), ε = .1, half-lap contacts:*

| robots | mean deviation | worst instant | inner robots carrying | one common speed at the same peak | ideal max-consensus |
|---|---|---|---|---|---|
| 100 | 12.7 W | 16.9 W | 17 | 27.3 W | 34.5 W |
| 1000 | 16.8 W | 31.8 W | 20 | 290 W | 370 W |
| 3000 | 17.6 W | 40.4 W | 20 | 914 W | 1155 W |

*Limits.* With many coincident contacts the cap on carriers stays true, the cap on deviation does not. In a bushy tree many branches sprint at the same time; no such cap holds there.

## S7. Every robot at exactly its preferred long-run lap rate

**Statement.** Setting of S2, r_i = w_i/W, q_i = wmin_i/W. Keep the meeting times and let robots change their lap counts from period to period.

(a) Robot i can have exactly its preferred long-run lap rate **if and only if** lo_i ≤ K r_i, where lo_i is the least distance it can drive per period in this timetable. Sufficient for everybody: K ≥ max 3/(r_i − q_i) on a chain, 4/(r_i − q_i) on a tree. This K depends only on the smallest margin r_i − q_i in the team, not on n.

(b) Its distance driven then stays within 2.5 laps of w_i t at every moment on a chain, 3.5 on a tree, t counted from the start of a period.

(c) Its mean deviation is at most (4 − 2r_i)W/K with two contacts, (6 − 4r_i)W/K at a branching, 2W/K for a leaf.

(d) *Point contacts, any strategy with exact lap rates:* peak staleness ≥ f(u,v) + the longest *preferred* lap on the route.

*Proved.* **Zero lap-rate error is not zero deviation** as the IROS paper measures it: speed still varies inside the period.

<details><summary><b>Argument</b></summary>

(a) All whole distances between lo_i and K are possible per period, in any order; their long-run mean can be K r_i exactly if K r_i lies between them, and r_i ≤ 1. On a chain lo_i ≤ 1 + (q m_1 + 1) + (q m_2 + 1) ≤ 3 + qK; on a tree the sprints take up to two laps: 4 + qK.

(c) Choose period totals by cumulative rounding: each total is the floor or ceiling of K r_i and the running error at period ends stays within half a lap. Within a period start from any legal split of the total over the two waits. While one wait is a full lap or more above its preferred distance and the other below, move one lap across; this stays legal. At the end either only one wait is above, by less than a lap, or neither is below, and then their joint excess is less than the period's total rounding, below one lap. So the total excess per period is below 1 plus that of the sprints: 1 − r on a chain robot, at most 2(1 − r) at a branching. In the long run excess and shortfall balance, so the deviation is twice the excess.

(b) Within a period the error starts and ends within ±½ and moves between by at most the excess of (c): ½ + (2 − r) < 2.5 on a chain, ½ + (3 − 2r) < 3.5 on a tree.

(d) Laps of robot k last 1/w_k on average, so some lap lasts at least that long, up to any small margin. Repeat S1 with this lap. ∎

</details>

*Cost (measured).* Standard chain, 10 teams per size, preferred speeds as in Section 1, wmin = .1 of preferred, least K that works; laps at top speed, deviation in W:

| n | mean K | peak, all at exact lap rate | floor S* | floor (d) | deviation, exact lap rates | best common speed, same peak |
|---|---|---|---|---|---|---|
| 11 | 8.3 | 12.8 | 5.5 | 8.0 | 1.23 | 2.11 |
| 30 | 10.6 | 24.6 | 15 | 18.0 | 3.05 | 5.75 |
| 100 | 12.5 | 61.5 | 50 | 53.1 | 8.7 | 23.5 |
| 300 | 13 | 162 | 150 | 153 | 26 | 92 |
| 1000 | 13 | 512 | 500 | 503 | 88 | 359 |

At 11 robots this costs 2.3 times the minimum staleness. The slowest robot sets K; an inner robot that prefers its own lowest speed cannot do it if that speed is below W and its two contacts are at different phases, because it has to sprint.

## S8. Any tree, any convex regions, every robot its own limits

**Statement.** Setting of S1, wmin_i ≤ wmax_i/2, M = max P_i. For every period G > 8M there is a wave timetable, each robot sprinting at its *own* top speed except on a few stretched sprints, with

peak ≤ S* + G + 8M + 16M(S* + 2M)/(G − 8M), and mean deviation below 4/G for every robot (laps per unit time).

At the best G: **peak ≤ S\* + 8√(M S\*) + 28M**. So for long relays the ratio to the floor tends to 1 whatever the shapes, limits and contact points. With point contacts and G ≥ 6M: peak ≤ S* + G + 2M + 6M S*/(G − 3M).

Corollary: S* ≥ 100M/ε², ε ≤ 1, G = εS*/2 give peak ≤ (1+ε)S* at team deviation below 8n/(εS*).

*Proved.* The constants are crude: in the tests the best hub needed at most .95 of the bound's value, and the best plans of a practical variant at most S* + G + 6M (measured).

**Rule.** D is the time from the inward to the outward crossing of an edge; D = 0 at the hub contact, used at its centre. Go outwards at top speed, each wave using the patch corner best for it (at a leaf: best for its parent), as long as all children of a robot get D in [2M, G−3M]. If a child would leave this range, stretch the parent's sprint so that all its children get D = G exactly, at patch centres: both waves meet there ("landing"). Right after the hub or a landing, stretch to D = 2M at patch centres ("restart").

<details><summary><b>Argument</b></summary>

*Legal.* A wait of length T ≥ 2M can cover any distance between wmin T and wmax T, an interval at least one lap long, so it contains the required phase. A child's waits are D ≥ 2M and G − D ≥ 3M. A parent's wait, from its last outward to its first inward child contact, is at least G − D − P ≥ 2M. A stretched sprint must cover m + σ laps, σ in (0,2) fixed, in a time of at least 2M; the possible durations for m = 0, 1, 2, ... overlap from 2M on because wmin ≤ wmax/2. At a landing at least 3M is left. All children of a robot need the same σ at centres, because the arcs are disjoint.

*Hub.* Let U, V be the slowest unstretched times into and out of the hub contact. The walk of S2 works with unequal P and patches: case (1) gives U + V ≤ f + 2M, the 2M because the hub is used at its centre; the other cases give U + V ≤ f + P_c, or ≤ max f + P_c/2, with c an inner robot of the route in question, hence ≤ S*. (In the cycle argument the corner savings of an edge used both ways add the same amount to both sides.) So some hub has U + V ≤ S* + 2M.

*Cost of stretching.* Compare with the unstretched sprints along one path from the hub. A restart adds at most 2M, and at most M more on the next hop because its entry point is the centre instead of a corner. A landing happens only if D > G − 5M already, so it adds less than 5M. Together 8M per landing, plus 3M for the first restart. A final edge used at its centre may be crossed up to M before the unstretched time in one direction; the M just charged for a next hop, which a final edge does not have, covers this. Between a restart (D = 2M) and the next landing D grows by more than G − 7M, of which at most M is due to the changed entry point. The unstretched growth along the path is at most U + V in all, so there are at most (S* + 2M)/(G − 8M) landings. The slowest inward and outward path may differ, so count the extra twice: U + V + 6M + 16M(S* + 2M)/(G − 8M). Add G. With point contacts there are no corners, the range is [M, G−2M], and the same count gives 2M + 6M S*/(G−3M).

*Deviation.* Sprints exceed the preferred distance by less than two laps per period and each of the at most two waits misses it by less than one: below four. A robot that stretches a sprint misses there by less than two laps and has at most one other wait: below three. ∎

</details>

*Limits.* For bushy trees S* grows slowly, so the deviation bound grows with n; no constant bound is claimed there.

## S9. How close to optimal are the timetables found?

**Statement.** Standard chain, point contacts, W = fastest preferred speed, peak staleness, the listed teams (3; 2 at n = 300; 1 at n = 1000; preferred speeds as in Section 1). A strategy *never holds* if no robot keeps a message for a whole extra lap before handing it on. The best timetable found exceeds the least possible team deviation by at most these factors:

| robots | peak / S* (K) | strategies that never hold | any strategy, by S3 | any strategy, computed |
|---|---|---|---|---|
| 11 | 1.18 (2) | 1.10-1.18 | 1.65-1.71 | 1.19-1.31 |
| 11 | 1.36 (3) | 1.31-1.39 | 1.96-2.24 | 1.62-1.80 |
| 11 | 1.55 (4) | 1.36-1.61 | no bound | 2.05-2.31 |
| 11 | 1.73-2.27 (5 to 8) | 1.50-1.82 | no bound | - |
| 30 | 1.07 (2) | 1.02-1.05 | 1.79-1.91 | 1.19-1.23 |
| 30 | 1.13 (3) | 1.11-1.25 | 1.97-2.30 | 1.35-1.56 |
| 30 | 1.20 (4) | 1.19-1.28 | 2.11-2.28 | 1.53-1.68 |
| 30 | 1.33 (6) | 1.28-1.34 | 2.06-2.18 | 1.79-1.86 |
| 30 | 1.47-1.60 (8, 10) | 1.27-1.53 | 1.95-2.44 | - |
| 100 | 1.02 (2) | 1.01 | 1.92-1.96 | 1.33 (1 team) |
| 100 | 1.04 (3) | 1.02-1.06 | 2.04-2.15 | **1.15-1.24** |
| 100 | 1.06 (4) | 1.03-1.05 | 2.11-2.18 | 1.15-1.66 |
| 100 | 1.10-1.16 (6, 9) | 1.06-1.13 | 2.11-2.22 | - |
| 100 | 1.22-1.40 (12 to 21) | 1.13-1.38 | 2.11-2.30 | - |
| 300 | 1.007-1.05 (2 to 8) | 1.01-1.04 | 1.97-2.26 | - |
| 300 | 1.10 (16) | 1.08-1.09 | 2.22-2.32 | - |
| 1000 | 1.002-1.02 (2 to 11) | 1.01-1.04 | 1.99-2.27 | - |
| 1000 | 1.05 (26) | 1.21 (coarse grid) | 2.29 | - |

Column 5 was computed only where shown. Its values for 11 robots come from the limit below. For 100 robots the computation was stopped by its time limit, so better values may exist.

*Certified numerically* (columns 3 and 5), *proved* (column 4). Column 3 holds only for strategies that never hold; for short teams holding does help (end of this section). At K = 2 the best timetable found is one common speed in every listed team, so those rows are **not a result about waves**.

*Conjecture.* The factor of column 3 tends to 1 as n grows at fixed peak/S*.

**A limit for every strategy at 11 robots.** Row of 11 robots, point contacts half a lap apart, nobody can drive faster than the fastest preferred speed. For random teams (the teams of Section 1 are the first three) we computed a limit on the team deviation that no strategy can beat, whatever its meetings, turning directions, lowest speeds or held messages. Medians over the teams; deviations as a share of ideal max-consensus:

| peak / S* (K) | teams | limit | S3 | best plan found | best common speed | plan / limit |
|---|---|---|---|---|---|---|
| 1.18 (2) | 40 | .59 | .39 | .71 | .71 | 1.20 |
| 1.36 (3) | 40 | .31 | .24 | .51 | .59 | 1.65 |
| 1.55 (4) | 10 | .18 | 0 | .38 | .59 | 2.23 |

- Ideal max-consensus deviates by 1 and no plan by less than the limit, so no plan can save more than the difference. The plans reach at least .72, .72 and .75 of the largest possible saving in the median, .45, .55 and .61 in the worst team. The best common speed reaches .71, .60 and .50 in the median.
- The plan is at least 1% better than the best common speed in 8 of 40, 36 of 40 and 10 of 10 teams. The 8 teams at K = 2 gain 2 to 20%. They need the whole extra lap (S4).
- The new limit is above S3 in 40, 40 and 9 teams; the table and the shares use the better of the two. In the tenth team at K = 4 nothing better than zero is known, and its factor counts as infinite in the median.
- We do not know how much of the remaining gap is owed to the limit and how much to the plans.
- *Condition.* The limit on top speed is needed: when robots were allowed to drive three times as fast, plans at K = 2 went below the limit for all three teams we tried. The lowest speeds may be as low as you like, but above 0.

*Certified numerically, not proved in exact arithmetic.* The second program, [`s9_limits.py`](../checks/s9_limits.py), compares whole numbers only; floating point is used to turn the stored prices and the costs into whole numbers.

*Shorter rows* (same conditions, K = 2). With 3 robots the plans are practically optimal. With 4 robots the median gap between plan and limit is .005 of ideal max-consensus on 10 teams and .015 on 5 others, the largest .05. With 5 robots the median gap is .05 to .06, the largest .13. With half a lap more, the median gaps on 5 other teams of each size were .005, .022 and .075.

*With a radio range* the same method says too little to judge the plans: for range .25, six teams of 11 and 1.08 times the ideal peak the limit is .07 to .20 of ideal max-consensus, while the best plans need .81 to .85. At 1.2 times the ideal peak and above there is no useful limit.

<details><summary><b>Arguments for "never holds" and for "any strategy, computed"</b></summary>

*Cells.* In the picture (contact, time) the kept journeys of S3, in both directions, cut the strip into cells. In each robot's strip a cell is one wait between two journeys. Its two ends lie at known contacts, so the distance driven in it is a **whole number of laps, or a whole number plus one half**; this is where the rounding to whole laps enters. By (1), successive journeys of one direction are at most K laps apart at every contact, which limits the size of a cell.

*Prices.* Give every robot a price per unit time, every journey over a robot a credit, and every direction a price for slack (transit above the least plus gap to the next journey, at most K). If no possible cell costs less deviation than the prices it collects, the sum of the prices is a lower bound on the long-run team deviation.

*Computation.* The cheapest cell is a shortest path over (contact, bounding directions, length) on a time grid. Costs are replaced by grid functions below them, and all times are rounded with one common random shift, so rounding is unbiased. End robots carry no credits, since no cell would collect them; the program sets them to zero. A linear program proposes prices; afterwards all time prices are lowered until no cell is violated. So the bound is valid however the prices were found, up to floating-point rounding.

*Any strategy, computed.* Held messages make a robot's strip irregular. Call journeys that overlap in time on one robot a cluster, and let M be its extra laps. Kept journeys of one direction never overtake each other, so an unheld journey can only overlap held ones of the other direction, and a journey held for h extra laps covers h passages of the other direction. So a cluster has at most 2M journeys, and at most 2M − 1 closed intervals at each of the robot's two contacts. Each extra lap costs at least one top-speed lap of transit. Its slack price must pay for the credits and the time of two journeys, for the cells cut at these intervals, for the two cells that pass below and above the cluster, and for the wait between two neighbouring clusters. The shared items are charged as follows. In a run of r neighbouring clusters one cell passes below, one passes above, and there are r − 1 waits in between; so each cluster pays for either the two passing cells or one wait, whichever is dearer. A held journey that overlaps nothing counts as a cluster of its own. The motion inside a cluster is taken as free. ∎

</details>

<details><summary><b>Argument for the limit at 11 robots</b></summary>

*Prices.* Put a price on every meeting. It may depend on the contact and on four ages: that of the left end robot's news held by the right partner and that of the right end robot's news held by the left partner, before and after the meeting. One partner pays the price, the other receives it. Over the whole team the prices cancel, so the deviation is the sum of what the robots pay for deviation and prices together. Now let every robot choose its own motion and the ages its neighbours bring, without asking whether they fit together. This can only lower the cost. So the sum of the least long-run costs of the single robots is a limit for every strategy, **whatever the prices are**. Splitting a timetable by prices in this way is standard for trains ([PRIOR_ART.md](PRIOR_ART.md), Section 6c); its use here is new to our knowledge.

*One robot alone.* We only follow the news of the two end robots; asking for less keeps the limit valid. News of an end robot reaches the others in the order of the row. So all that matters for robot i is the contact it met last, the age of the news it brought from there, how old the same news is at the neighbour on the other side, and the age of the news from the other end. An age at a contact is at least the least transit from its end, and at most S minus the least transit still ahead. Between two meetings the robot drives d laps in a time t, with d whole or a whole number plus one half and t at least d laps at top speed (d is never 0: robots do not stand still, and with point contacts two meetings with the same neighbour are at least one lap apart); this costs at least |d − w_i t|, at any speeds in between.

*Whole steps.* All times are rounded to steps of 1/8 lap, up or down, with one common random shift. A time difference is then rounded up or down such that its mean is right, and the bounds on ages and driving times, being whole numbers of steps, still hold. The cost at the rounded times is chosen such that the straight line between two steps never lies above |d − w_i t|. So the mean cost after rounding is not above the true one. If one age is lower than another after rounding, it was lower before; if they are equal, both cases are allowed.

*Certificate.* For each robot the program looks for a function V of its state such that V(state) + share · t ≤ cost + V(next state) for every possible step. Added up along any motion, V cancels but for its first and last value, so the long-run cost is at least the share. The shares of the 11 robots add up to the limit. ∎

</details>

**Holding does help short teams.** *Certified for the listed teams:* nine timetables for 3 to 5 robots that hold messages deviate less than anything that never holds, by at least 1 to 24%. The simplest: 4 robots preferring .6504, 1, .357 and .999 of top speed, contacts numbered 1, 2, 3; contacts 1 and 3 are used at times 1 and 2 (laps at top speed), contact 2 at .5 and 1.5, all repeated every 3 laps. The peak is 3 laps (S* + P) and the team deviation .552W; never holding costs at least .593W, and the best common speed .991W, whatever its peak.

*Measured by search:* over all periodic timetables on a quarter-lap grid for 3 to 5 robots, the best is more than 3% better than both the best wave timetable and one common speed in 17 of 24 cases with K ≥ 2, by up to 47%. That holds for this grid and the periods tried, not in continuous time.

## S10. General connected graphs

**S10a Statement.** Any connected graph, point contacts at different phases on each robot, own top speeds. Let f(u,v) be the fastest relay over all routes. Then the peak staleness of every strategy is at least the maximum over pairs of f(u,v) + max( P_u/deg u, P_v/deg v, P_k/m_k ), the last over robots k whose removal separates u from v. Here m_k is the number of times per lap that k passes from a contact on u's side to a contact on v's side, ignoring its contacts with any other part of the graph.

*Proved.* The simpler claim "one whole lap for any separating robot" is **false**: in two 4-cycles that share a robot meeting the two sides alternately, peak 2.55 is reached, and "one lap" would say 3.05. In trees m_k = 1.

<details><summary><b>Argument</b></summary>

Let k separate u and v. All news from u to v passes through k. The date of the freshest news on board changes only during k's contacts on u's side, so v's side can be handed at most m_k different dates per lap. If staleness is bounded, these dates advance as fast as time, while a lap takes at least P_k. So the steps between successive dates average at least P_k/m_k, and some step from d to d' is at least that, up to any small margin. News dated d' or later reaches v at d' + f or later, and until then v has nothing newer than d: staleness ≥ f + d' − d. The same argument with u itself (at most deg u departures per lap) or v itself (at most deg v arrivals per lap) gives the other two terms. ∎

</details>

**S10b Timetable** *(bound proved, quality measured).* S2 on one relay tree of the graph has peak ≤ U + V + KP, known before use; all other contacts can only help. With point contacts at random phases they did not: in none of the 1800 graphs tested did they lower the peak, so the table shows the relay tree alone. Played peak / (floor + (K−1)P), K in {1, 3, 6}, 200 random graphs per row:

| graph | robots | neighbours, mean | mean | 95% of the values below | largest |
|---|---|---|---|---|---|
| random points, short links | 20 | 3.8 | 1.12 | 1.30 | 2.42 |
| the same | 40 | 4.9 | 1.23 | 1.47 | 2.11 |
| the same, denser | 40 | 7.5 | 1.57 | 2.49 | 3.35 |
| grid 5x5 / 7x7 | 25 / 49 | 3.2 / 3.4 | 1.43 / 1.45 | 1.74 / 1.72 | 1.94 / 1.86 |
| cycle | 20 / 40 | 2 | 1.68 / 1.77 | 1.99 / 1.98 | 2.21 / 2.22 |
| random tree + 5 links | 30 | 2.3 | 1.09 | 1.25 | 1.39 |
| random tree + 30 links | 30 | 3.9 | 1.39 | 1.92 | 2.22 |

*Failed.* No constant factor can be guaranteed from one relay tree. With two parallel chains of 40, each quick in one direction only, the floor is 5.2 laps and the best tree found guarantees only 75 + K. Played: 5.7 at K = 1, where everybody runs at one common speed and the other contacts do help; between 9 and 78 at K = 3, depending on which of many equally good trees the search returns; nearly always the full 81 at K = 6. The two waves should use different routes there; not solved.

## S11. Every contact once per period is slow

**Statement.** Chain, point contacts, the two contacts of a robot at different phases, every contact used exactly once per common period G: at any speeds, peak staleness ≥ nG/2.

*Proved.*

<details><summary><b>Argument</b></summary>

Let d_i be the time from inner robot i's left meeting to its next right meeting, 0 < d_i < G. Rightward news needs Σ d_i and is replaced G later, leftward news needs Σ (G − d_i). So the peak between the two ends is exactly G + max(Σ d_i, Σ (G − d_i)), and the two sums add up to (n−2)G. ∎

</details>

With two waves per period, transit is not multiplied by the period. That is what the waves are for.

## S12. Square grids: let neighbours turn opposite ways (point contacts)

S1 to S11 hold for any turning directions: phases are counted along each robot's own direction of travel, and the directions enter only through the offsets between its contacts. From here on the directions are part of the choice. Each robot keeps the one it is given.

**Setting.** k × m equal circles on a square grid, max(k, m) ≥ 2, everybody with top speed W, P = 1/W; robot (i, j) in column i = 0..k−1 and row j = 0..m−1. Neighbours exchange only when both are where their two circles are nearest. As everywhere here, robots never stop.

**The pattern.** Robot (i, j) is at time t at centre + ( (−1)^i cos 2πWt, (−1)^j sin 2πWt ). Each robot is the mirror image of each neighbour in the line half way between their circles, so neighbours turn opposite ways.

**Statement.** (a) The pattern has peak staleness exactly max(k, m)/2 laps. (b) No strategy does better, whatever its directions, speeds, waits, held messages and skipped meetings.

*Proved.*

<details><summary><b>Argument</b></summary>

Lengths of time in laps at top speed; k ≥ m, otherwise turn the grid by a quarter.

(a) All rows meet in the same way at once: columns 0-1, 2-3, ... at t = 0 and columns 1-2, 3-4, ... at t = ½, every lap again. All columns do so at t = ¼ and ¾. So the robots that have a given piece of news always form a block, a set of columns times a set of rows, and each factor grows as in a single row. Along k columns news starts with the first pair, crosses one more pair every half lap, and arrives (k−2)/2 later; the next newer piece follows one lap behind. The oldest news is therefore (k−2)/2 + 1 = k/2 old, and m/2 ≤ k/2 along the other axis.

(b) *Some robot s of column 0 gets no help from its column.* Column 0 can hand news to column 1 only at the east points. Let s leave its east point at time e; it is there again at e + 1 or later. Let s turn anticlockwise. Its news can go up at its north point, at e + ¼ or later. The robot above receives it at its south point and needs ¼ more to its east point if it turns anticlockwise too, ¾ if it turns clockwise; passing the news further up costs ½, and then at least ¼. Or the news goes down at the south point, at e + ¾ or later, and then needs at least ¼. So only an anticlockwise robot directly above can get news of s that is dated after e to an east point before e + 1. By reflection, a clockwise robot can be helped only by a clockwise robot directly below. If the top robot of column 0 is anticlockwise, nobody helps it. If it is clockwise, go down through the unbroken run of clockwise robots; nobody helps the last of them.

*Transit.* Between two neighbouring contact points of its circle a robot needs ¼ lap and moves the news sideways by at most half a cell. From the points between columns 0 and 1 to those between columns k−2 and k−1 there are k−2 cells: at least (k−2)/2.

*Together:* news of s dated after e reaches column k−1 at e + 1 + (k−2)/2 = e + k/2 or later. Just before, every robot of column k−1 has news of s that is at least k/2 old. This happens after every passage e of s. ∎

</details>

*If robots may stand still,* the argument still holds. Read e as the moment at which s leaves the point. A robot that stops for good can meet only one neighbour, which leaves it and is back a lap later at the earliest, so the same count holds from that moment. The one exception is a pair that parks face to face for ever: the team of two robots then has staleness 0, and a larger team is cut.

*Limits.* With a radio range "no strategy does better" is proved only up to a gap, and it is false on very large grids (S13). The pattern is for full rectangles of square cells. Where a layout goes round corners it is often not the best (S15d). It is worse on honeycombs and usually does nothing or harm on trees (S15); in a row only the two end robots matter (S14). It costs nothing: the lap rate, and with it the deviation, stays the same as with everybody turning the same way.

**The published rule** [Acevedo et al. 2013, 2014]: everybody turns the same way, neighbours are half a lap apart. Its peak is **(k + m)/2 − ¾ laps for k, m ≥ 2**, and k/2 for one row. *Proved.* That it is at most this is their result: eq. (6) of the paper of 2013 and again of the one of 2014, T_s ≤ 5T/4 + (n + m − 4)T/2. Caraballo et al. (2014) quote the same bound, and in the same paper let neighbours on a grid turn opposite ways. That it is reached, between opposite corners, is short:

<details><summary><b>Argument</b></summary>

All turn anticlockwise and neighbours are half a lap apart, so news needs ½ lap to pass a robot straight on, ¼ if its route turns right there and ¾ if it turns left. A shortest route from the lower left to the upper right corner visits no robot twice and passes at least k + m − 3 robots in between. As it joins two corners of the grid without crossing itself, its right turns minus its left turns depend only on its first and last step: 1 for up first and right last, −1 for right first and up last, otherwise 0. News that the corner robot has just after its north contact can leave east ¾ lap later or north 1 lap later. So it arrives no sooner than ¾ + (k + m − 3)/2, or 1 + (k + m − 3)/2 − ¼. Both are (k + m)/2 − ¾. Just before, the news in the upper right corner is that old. ∎

</details>

Both rules were also played from the positions for all grids up to 20 × 20, with exactly these values.

So opposite turns need max(k, m)/(k + m − 1.5) of it: .80, .67, .62, .56, .54, .53 on squares with k = 2, 3, 4, 7, 11, 15, tending to ½. On long thin rectangles the ratio tends to 1, and in a single row with point contacts the directions change nothing. To keep the peak at S, one common speed of max(k, m)/(2S) laps per unit time is enough, instead of (k + m − 1.5)/(2S).

**The published rule is not the strongest same-turn rival.** With a radio range, searched phases do better than half a lap: 4.96 instead of 6.21 laps on 7 × 7. Against those, opposite turns are 30 to 35% fresher, not 50% (S13).

*A check that does not use the proof.* Time is cut into quarter laps and an integer program looks for any strategy at all. Rounding the meeting times of a real strategy down keeps it legal and keeps "news at most N quarter laps old", so "no plan" is a statement about all strategies. It finds no plan with news at most max(k, m)/2 − ¼ laps old on 2 × 2, 3 × 1, 3 × 2, 3 × 3, all grids with k = 4, 5 × 1 and 5 × 2. Separate programs excluded the same on 5 × 5, 6 × 6 and 7 × 7, and max(k, m)/2 − 1/16 on 2 × 2, 3 × 2, 3 × 3 and 4 × 4.

**It is a limit for robots, not for calls.** With point contacts the pattern is a schedule of calls in four repeating rounds, a quarter lap each, and the peak in quarter laps is the number of rounds it needs from its worst starting round: 2 max(k, m) here, 2k + 2m − 3 under the published rule. If pairs could call as we like, fewer rounds would do: 9 instead of 10 on 2 × 5 even if each pair calls only once in four rounds, and 7 instead of 8 on 4 × 4 if some call twice (both schedules are printed and replayed in the check). So (b) does not follow from results on call schedules. It rests on two facts of circling: a robot is back at the same contact only after a full lap, and opposite contacts are half a lap apart.

**Credit.** *The pattern is known:* opposite turns like the colours of a chessboard, the mirror condition for the phases and the fact that all contacts of a grid fit together are in Caraballo et al. (ICUAS 2014) and Díaz-Báñez et al. (2017; arXiv 1902.05107, Lemma 4 and Theorem 5), for sharing areas, swapping loops and longer contacts. The same-turn rule and its bound are Acevedo et al.'s. None of these papers compares the two ways of turning, gives a formula for the pattern or a lower limit.

*Published values fit ours.* The first division of a 4 × 4 block takes 1.25 laps (Caraballo et al. 2014): the pattern from its best start. Mean broadcast times were simulated by Díaz-Báñez et al. (2017), 1.16 and 1.81 laps on 3 × 3 and 5 × 3, where the pattern with point contacts has 1.10 and 1.67 (computed: random sender, random moment), 6 and 8% less; and by Caraballo et al. (2022), about .4 k laps on full k × k grids by our reading of their Fig. 14, where the pattern has .37 to .40 k for k = 4 to 14.

*Not read:* four papers on gossip on grids (Liestman and Richards 1993, Hromkovič et al. 1995, Kortsarz and Peleg 1994, Farley and Proskurowski 1980) and Caraballo's doctoral thesis (Sevilla). One of them may have the schedule; see [PRIOR_ART.md](PRIOR_ART.md), Section 6b.

*What we claim, to our knowledge only:* that the peak is exactly max(k, m)/2 laps on every k × m grid when neighbours exchange only at the nearest points of their loops, and that no choice of directions, speeds or waiting does better.

## S13. Square grids with a radio range

**Setting.** Unit circles, neighbouring centres D apart, radio range R, D − 2 < R < D. Values below: D = 2.02, R = .25. In laps:

| | meaning | value |
|---|---|---|
| h = arccos((D−R)/2)/2π | half a contact of the pattern of S12 | .0771 |
| a = 2h | most that one hand-over can save if both robots turn the same way | .1542 |
| b = arccos((D²+4−R²)/4D)/π, if R² ≤ D²−4 | the same if they turn opposite ways; also the contact time of two same-turn robots half a lap apart | .0395 |
| A = arccos((D²+1−(1+R)²)/2D)/2π | farthest from the nearest point at which a robot can be in contact | .0818 |

**S13a Statement.** The pattern has peak exactly **max(k, m)/2 − 2h** laps: .1542 below the value for point contacts.

*Proved.*

<details><summary><b>Argument</b></summary>

The pairs of S12 are in contact from h before to h after the moments given there. Robots of diagonal neighbours are in range only while both robots between them are too, and all others are never in range, so the block argument stays valid. In a row of k ≥ 3, news from the end of the first contact, at h, crosses the next pair when its contact begins, at ½ − h, and reaches the last robot at (k−2)/2 − h. Newer news arrives one lap later. Just before, the age is (k−2)/2 − h + 1 − h. For k = 2 it is the pause between two contacts, 1 − 2h. ∎

</details>

The published same-turn rule has (k + m)/2 − ¾ − b for k, m ≥ 2 (computed).

**S13b Statement.** If A < 1/8 (R < .49 here), no strategy with any directions has a peak below the larger of two shortest-path values:
- *corner* (only for m ≥ 2): a corner robot is away from both its contacts for ¾ − A after it has left the second of them; then the fastest relay to the opposite corner, in which every hand-over saves its most, a or b, and the last one A;
- *outer column:* some robot gets no help from its column (S12), so its news waits 1 − A − 2b (−b if m = 2, no such term if m = 1); then the fastest relay to column k−1 in the same way.

On the squares below the value is **k/2 − 2A − (2k−3)b**.

*Proved* (the values are computed).

<details><summary><b>Argument</b></summary>

Every way through a robot, from the middle of one contact to the middle of the next, takes at least as long as in S12. If a hand-over happens with the giver u and the receiver v laps past the middle, it changes the length of the relay by u − v, and u − v ≥ −a or ≥ −b. In S12 the other ways out of the column that take exactly one lap use at most two hand-overs, all between robots that turn opposite ways; this is where 2b comes from. Longer ways are never better. With j hand-overs inside the column they take at least 3/2 laps, and also at least (j + 1)/2 on the side of s where the news leaves later (below an anticlockwise s) or j/2 on the other side, where the first hand-over saves b only. As every hand-over saves at most a ≤ 2A < ¼, they arrive later than 1 − b. A < 1/8 also keeps robots of diagonal neighbours out of range of each other: it says (1 + R)² < D² + 1 − √2 D, which is less than (√2 D − 1)². ∎

</details>

| k × k | pattern | no strategy below | gap | same turn, half a lap apart | same turn, best phases found |
|---|---|---|---|---|---|
| 2 | .846 | .797 | .05 | 1.211 | |
| 4 | 1.846 | 1.639 | .21 | 3.211 | 2.836 |
| 7 | 3.346 | 2.902 | .44 | 6.211 | 4.961 |
| 11 | 5.346 | 4.586 | .76 | 10.211 | 7.586 |
| 15 | 7.346 | 6.270 | 1.08 | 14.211 | 10.586 |
| 31 | 15.346 | 13.006 | 2.34 | 30.211 | |

At range .05 and .10 the gap at 31 × 31 is 2.8 and 6.0% of the peak instead of 15%. On rows the limit is weak, 3.95 against 5.35 laps for 11 robots. It has to be, since waves on long rows go below n/2 (S5b).

**S13c Statement.** Neighbours turn opposite ways, A < 1/8, every two neighbours meet once in every lap of either of them, at any speeds, and (unless the grid is one row) never go 2 − 3b − 2A laps or longer without meeting: 1.72 at this range. Then the peak is at least max(k, m)/2 − 2A. **The pattern is within 2(A − h) = .0095 laps of that.**

*Proved.*

<details><summary><b>Argument</b></summary>

Give every robot a clock: the time at which the pattern with point contacts would have it where it is, counted on through the laps. It never runs faster than time, so (clock − time) never rises. When two neighbours meet, their clocks agree up to b and up to a whole number of laps, which never changes because both drive one lap between meetings. Around a square of four robots, go from meeting to next meeting until the first pair meets again. One way round this takes as many laps as in the pattern, 2, or 1 and 3 for the two ways round, which add up to 4. A way round contains legs of ¼, ¾, ¼, ¾ and so lasts at least 2 − 3b − 2A; under the condition it is not the very next meeting, so both ways take 2. Hence the whole numbers add up to 0 around every loop, and the laps can be counted so that all of them are 0.

Let s be in column 0 and s' in column k−1. Let s leave its east contact at time t with its clock at x + A at most. On the clocks a relay has the same legs as in the pattern, so news of s dated after t reaches s' at a time T at which the clock of s' shows at least x + k/2 − A. Hence T − t ≥ k/2 − 2A + (clock − time of s at t) − (clock − time of s' at T). For news of s' that leaves at t' and arrives at T' the same holds with s and s' exchanged. Choose the two passages at most half a lap apart; then t' ≤ T and t ≤ T'. As (clock − time) never rises, the extra terms of the two inequalities add up to at least 0. So one of the two ages is at least k/2 − 2A. ∎

</details>

Attacked with random changes of all speeds inside the lap: nothing fell below the pattern itself, so the .0095 are probably slack in the argument.

**S13d. Not optimal on very large grids** *(computed)*. Plans that skip meetings are not covered by S13c, and on very large squares they win. If rings of robots around the centre run a little ahead of the pattern while a wave runs outwards and a little behind it while one runs inwards, five of every nine hand-overs save .038 laps: S5b carried over to grids. The upper limit for the age of all news between all pairs is then 229.4 laps on 461 × 461 and 296.5 on 601 × 601, against 230.3 and 300.3 for the pattern. This construction breaks even near 410 robots a side. **So say "nothing beats it" with point contacts only.** For all sizes up to there, 2 × 2 included, the question is open: every search that kept all meetings gave no gain, and searches that may skip them were coarse.

## S14. One common speed in a row: turn the two end robots round

**Statement.** Row of n ≥ 3 circles, straight or winding, one constant common speed, every two neighbours in contact once per lap, the two contacts of an inner robot not overlapping, any directions. Then the peak is at least (n − L_1 − L_{n−1})/2 laps, L_1 and L_{n−1} being the times in contact, per lap, of the two end pairs. At gap .02 and range .25 a contact lasts at most .1542 laps if the two turn opposite ways and .0395 if they turn the same way. So **turning only the two end robots round lowers the best peak from n/2 − .040 to n/2 − .154, by .115 laps whatever the length of the row, and nothing gives more at one common speed.** On a straight row both values are reached.

*Proved* (the two contact times are computed).

<details><summary><b>Argument</b></summary>

This is S5a: its argument uses one contact per pair and lap, not the directions. On an inner robot the time between its contacts, both ways, and the contacts themselves fill one lap; adding the two directions of travel of the news leaves n − L_1 − L_{n−1}. ∎

</details>

*Size.* 4.7% at 5 robots, 2.1% at 11, .8% at 30, .2% at 100. The gain vanishes when each robot may be .02 laps off schedule, because a pair that turns opposite ways can then miss each other (they part at a joint error of .0395 laps). Longer contact between robots that turn opposite ways is known (Díaz-Báñez et al.); the rest is elementary.

## S15. Where turning opposite ways does not help

**S15a Honeycombs** *(computed, point contacts)*. On hexagonal patches with r rings of hexagons opposite turns have peak (8r − 3)/3 laps and the same turn, half a lap apart, 2r − 1/3: 4.33 against 3.67 at 24 circles, 7.00 against 5.67 at 54, 9.67 against 7.67 at 96, 15.0 against 11.7 at 216. That is 18 to 29% **worse** for r = 2 to 6, tending to a third if the two formulas go on. Computed for r ≤ 6; no other phases were tried.

**S15b Trees. Statement.** The contact graph is a tree, point contacts at different phases, equal top speeds. Whatever the directions and the strategy, the peak is at least n/2 laps, n being the number of robots on the longest route. A row reaches this with either rule. On a staircase (one circle to the right, one up, and so on) opposite turns cost every strategy at least ¾(n−2) + 1 laps, while the same turn, half a lap apart, reaches n/2 for even and n/2 + ¼ for odd n.

*Proved.*

<details><summary><b>Argument</b></summary>

By S1 the peak is at least the relay time f + 1 for both directions of the longest route. On an inner robot the ways from one contact to the other and back add up to one lap, whichever way it turns. So the two relay times add up to n − 2, and the larger is at least (n−2)/2. On a staircase with opposite turns every inner robot needs ¾ in one direction of travel and ¼ in the other, the same direction for all of them; then use S1. ∎

</details>

So on a tree directions can only balance the two ways of travel, never halve anything. In 300 random trees of 5 to 9 circles opposite turns were staler than the same turn in 135, fresher in 7 and equal in 158; the best of all directions was 1.00 to 1.20 times the limit (*computed*, all directions tried).

**S15c Irregular maps** *(measured)*. Neither rule is reliable there: over 35 random maps, opposite turns wherever possible had .99 of the peak of the same turn in the median, from .79 to 1.15, best phases each. Freely chosen directions gave 6% (40 maps, 8 of them rows) and 8% (the 35 maps, no rows) in the median, 0 to 21%.

*A missing robot* hurts less: on k × k squares with one robot missing opposite turns have at most ¾ lap more than k/2 and stay ahead of the published rule everywhere (computed for k = 5, 7, 9, every place).

**S15d All small layouts. Statement.** There are 55 ways to join 2 to 6 equal circles on a square grid, not counting turned and mirrored ones. With point contacts, equal top speeds, any directions, waiting, held messages and skipped meetings allowed, the least possible peak is the one in the table, and **one constant common speed reaches it on every layout**. Letting all neighbours turn opposite ways is best in 36 layouts, letting all turn the same way, half a lap apart, in 14 more. In the other five only one or two robots must turn against the rest. (Two robots parked face to face for ever are excepted; see S12.)

*Proved*, with shortest paths computed for every layout and every choice of directions (`s15_small_layouts.py`).

<details><summary><b>Argument</b></summary>

*From below,* as in S12: let robot s leave its contact point p at time e. It is at another of its contacts q no sooner than after the part of a lap from p to q, and at p again no sooner than after a whole lap. From there the news needs at least the shortest relay to robot r. So nothing of s that is dated after e reaches r before e + L(s, p, r), L being the smallest such sum over q. Just before, r's news of s is at least L old. This happens after every passage. If s stays at p for ever, its neighbour there must come and go, and is back a lap after leaving at the earliest, so the same holds. The largest L over s, p and r is a limit for every strategy with these directions; the smallest of these over all directions is a limit for every strategy. *From above:* the plans at one common speed, played from the positions. The two are equal on all 55 layouts. ∎

</details>

The same holds, with the same program, on all 108 layouts of 7 circles and all 369 of 8. There the simple rules do less well: over all 532 layouts opposite turns are best in 280, only the same turn in 151, neither in 101. Two exhaustive programs and a separate count of the plans agree for 2 to 6 circles.

Layouts are written row by row from top to bottom, `o` for a circle; turn or mirror yours to find it. *Either* means that both rules reach the least peak.

| circles | least peak, laps | rule | layouts |
|---|---|---|---|
| 2 | 1.00 | either | `oo` |
| 3 | 1.50 | either | `ooo` |
| 3 | 1.75 | either | `o./oo` |
| 4 | 1.00 | opposite turns | `oo/oo` |
| 4 | 1.75 | either | `.o./ooo` |
| 4 | 2.00 | either | `oooo` |
| 4 | 2.00 | same turn | `.oo/oo.` |
| 4 | 2.25 | either | `o../ooo` |
| 5 | 1.75 | either | `.o./ooo/.o.` |
| 5 | 1.75 | opposite turns | `oo./ooo` |
| 5 | 2.25 | either | `o../ooo/o..` `.o../oooo` |
| 5 | 2.25 | same turn | `.o./ooo/o..` |
| 5 | 2.50 | either | `..o/ooo/o..` `ooooo` |
| 5 | 2.50 | same turn | `.ooo/oo..` |
| 5 | 2.50 | **special plan below** | `o.o/ooo` |
| 5 | 2.75 | either | `o../o../ooo` `o.../oooo` |
| 5 | 2.75 | same turn | `.oo/oo./o..` |
| 6 | 1.50 | opposite turns | `ooo/ooo` |
| 6 | 1.75 | opposite turns | `.o./ooo/oo.` |
| 6 | 2.00 | either | `.oo./oooo` |
| 6 | 2.00 | opposite turns | `.ooo/ooo.` |
| 6 | 2.25 | either | `o../ooo/oo.` `.o../oooo/.o..` |
| 6 | 2.25 | opposite turns | `o../oo./ooo` `oo../oooo` |
| 6 | 2.25 | same turn | `..o./oooo/.o..` |
| 6 | 2.25 | **special plan below** | `.oo/oo./oo.` |
| 6 | 2.50 | either | `..o../ooooo` |
| 6 | 2.50 | same turn | `.o../.ooo/oo..` |
| 6 | 2.50 | **special plan below** | `.o./ooo/o.o` |
| 6 | 2.75 | either | `o.../oooo/o...` `.o../oooo/o...` `..o./oooo/o...` `.o../.o../oooo` `.o.../ooooo` |
| 6 | 2.75 | same turn | `..o./.ooo/oo..` `..o./..oo/ooo.` |
| 6 | 2.75 | **special plan below** | `o.o./oooo` |
| 6 | 3.00 | either | `o../ooo/o.o` `.ooo/.o../oo..` `oooooo` |
| 6 | 3.00 | opposite turns | `o..o/oooo` |
| 6 | 3.00 | same turn | `...o/oooo/o...` `..oo/.oo./oo..` `.oooo/oo...` `..ooo/ooo..` |
| 6 | 3.00 | **special plan below** | `oo./o../ooo` |
| 6 | 3.25 | either | `o.../o.../oooo` `o..../ooooo` `..oo/ooo./o...` |
| 6 | 3.25 | same turn | `o.oo/ooo.` `.ooo/oo../o...` |

The five special plans, `+` anticlockwise, `-` clockwise. All drive one lap in the same time and start at the East, North, West or South point of their circle:

```
o.o/ooo   2.50 laps; opposite 3.00, same 3.00
    (+E)        (+W)
      |           |
    (-E)--(+W)--(+E)

oo./o../ooo   3.00 laps; opposite 3.50, same 3.50
    (+W)--(+E)
      |
    (+E)
      |
    (-E)--(+W)--(+E)

.oo/oo./oo.   2.25 laps; opposite 2.50, same 2.50
          (+E)--(+W)
            |
    (-E)--(+W)
      |     |
    (+E)--(-W)

o.o./oooo   2.75 laps; opposite 3.00, same 3.00
    (+E)        (+W)
      |           |
    (-E)--(+W)--(+E)--(+W)

.o./ooo/o.o   2.50 laps; opposite 3.00, same 3.00
          (+E)
            |
    (-E)--(+W)--(+E)
      |           |
    (+E)        (+W)
```

*Limits:* point contacts; with a radio range the values are lower and other plans may win. That the program covers every layout up to turning and mirroring is checked by the known numbers 1, 2, 5, 12, 35, 108 and 369.

**Rule of thumb.** On full rectangles of square cells let neighbours turn opposite ways. On other layouts of up to six square cells look into the table: where the layout goes round corners, the same turn is often better. On honeycombs, single rows and trees do not expect anything from opposite turns. On other maps compare.

## S16. When published max-consensus surely connects the team

**Statement.** Every robot follows the published rule: two robots that come into range both take the larger of their two speeds. No errors of speed, clock or radio, a connected graph, speed limits that allow the largest preferred speed W. If exactly one robot prefers W, and no other preferred speed is in a small whole-number ratio to W, then every robot reaches W after a finite time, and from then on the team is connected for ever. This holds for all directions and start phases. *Small* means for unit circles .02 apart with range .25 and the same turn: 1:5, 1:4, 1:3, 1:2 and 2:3. For opposite turns the contact region is narrower and more ratios count, see [PROTOCOL.md](../online/docs/PROTOCOL.md), Section 5.

*Proved* (the list of ratios is computed).

<details><summary><b>Argument</b></summary>

Speeds only rise and take finitely many values, so in the end nothing changes. Suppose a robot at W then has a neighbour at v < W. If v/W is not a ratio of whole numbers, their pair of phases comes near every pair of phases, so they meet, a contradiction. If v : W = p : q in lowest terms, q x − p y stays constant up to whole numbers, x and y being their phases; if this expression takes a range of at least 1 inside the contact region, they meet too. That fails for the listed ratios only. So all robots reach W. Each robot took over W while in contact with a robot that had it. Both have driven at the same speed ever since, so the same two places, which are in range, come back every lap. These pairs join the whole team. ∎

</details>

**Why it cuts teams otherwise.**
- *Ties.* Two fastest robots with equal speed never change each other, and if their places never bring them into range, the news stops between the two parts.
- *Small ratios.* A neighbour at half the top speed can pass at the same two places for ever, out of range.
- *Errors.* A robot takes over W at the first moment of contact, at the rim of the range, and stays there. The smallest slip can lose the contact.

The first two come from preferred speeds on a grid of values. *Measured*, rows of 11, no errors: with speeds in steps of .1 mHz, as in the IROS paper, 177 of 300 teams were connected after 2000 laps; of the 123 others, 108 have a tie for the fastest robot and 15 are locked at a listed ratio. With speeds from a continuous range all 300 were connected. The event-driven simulator of [`../online`](../online) gives the same picture on other draws ([PROTOCOL.md](../online/docs/PROTOCOL.md), Section 5).

**"In the end" can be long:** two neighbours whose speeds differ by a share d pass each other once in 1/d laps. In another draw one team of 40 on a grid with opposite turns had two fastest robots 1 in 100,000 apart and was still not connected after 40,000 minutes.

## S17. Large square grids: one common speed is not the cheapest way to the freshest news

**S17a** *(measured: saved plans, which a reader can check)*. Neighbours turn opposite ways, gap .02, range .25; preferred speeds U[.35, 1.5] over the fastest, W = the fastest; a robot may slow down to its preferred speed or to .27 W, whichever is smaller. At the pattern's own peak some inner robots drive one lap where the others drive two; with more slack the laps per period spread from 1 to 3 (15 × 15 at 1.41), 1 to 4 (21 × 21 at 1.39) and 2 to 7 (15 × 15 at 2.02). `s17_plans.npz` holds 34 plans. Deviation as a share of ideal max-consensus, medians; the rival is one common speed with opposite turns, slowed until its news is as old as the plan guarantees:

| grid | teams | peak, in units of the pattern's own | plan | one common speed | ratio, median (worst) |
|---|---|---|---|---|---|
| 15 × 15 | 10 | **1.0000** (guaranteed 1.0045) | .917 | .989 | **.93** (.95) |
| 21 × 21 | 3 | **1.0000** (guaranteed 1.0032) | .845 | .992 | **.85** (.86) |
| 15 × 15 | 12 | 1.41 | .372 | .530 | .70 (.75) |
| 21 × 21 | 3 | 1.39 | .302 | .539 | .57 (.58) |
| 15 × 15 | 6 | 2.02 | .158 | .508 | .30 (.32) |

So **at the pattern's own peak the plans deviate 7% and 15% less.** At 7 × 7 nothing was found at this peak, at 11 × 11 less than 1%.

*Guaranteed* means: every robot off schedule by its own fixed amount of up to .015 laps, and 2% less range. The guarantee comes from the search, which places every meeting inside a contact region trimmed by these errors; it is not a written proof. It was tested on all 34 plans with random errors and with every robot off by the full .015, early or late in five arrangements. The peaks came up to the guarantee and never above it.

**S17b** *(computed exactly; explicit timetable, point contacts)*. In a frame along the border, on every few rows and columns and on both diagonals robots keep top speed. The others hang on this frame as vertical chains, carry one wave out and one in every K laps, and drop whole laps in between (`half_speed_timetable.py`). The peak is exactly k/2, the least possible by S12, at **.898 of the deviation of ideal max-consensus on 41 × 41 and .826 on 61 × 61**, one team each. Any single common speed with this peak has to be top speed (S12 with its speed in place of W), so it costs 1.

**Hence S4 is false on grids,** also with point contacts and at zero slack. A variant was checked exactly up to 151 × 151, at .72. With frame width, spacing and K growing like √k the share should fall like 1/√k; that the frame alone never loses time is checked for listed sizes, not proved.

*What it costs, and when it fails* (measured):
- Only the team's peak stays the same. **Inner robots get older news than before**, still within the peak: 14% of the robots at 15 × 15, by up to 1.5 laps, and about a quarter at 21 × 21, by up to 2.5 laps. Averaged over all pairs the age rises by 7 and 13%; by that measure one common speed is better at this peak.
- It needs many robots that prefer to be slow. On one 15 × 15 team whose preferences all lie above 60% of top speed there was no gain up to 1.4 times the peak, above 80% none at all.
- The plans hold the errors they were made for and nothing beyond: at .02 laps the peak rises to 1.2 to 2.2 times the guarantee, one common speed stays within about 1.1; at .03 laps most plans fall apart.
- On smaller grids waves pay later: at 11 × 11 clearly from about 1.4 times the pattern's peak (25 of 28 teams), at 7 × 7 from about 1.75 times (all but 2 of 30 teams). At 1.6 times on 7 × 7 they won in 18 of 30 teams and lost by up to 20% in others. For what the planner of this repository finds, see [PLANNER.md](PLANNER.md).

The saved plans are checked here from the positions alone; the search that made them is not included.

## S18. The four loops of Fig. 9 of the IROS paper

*(Computed from positions, and measured in the official Robotarium simulator. **Simulation, not hardware.**)* Four ellipses fitted to the photograph of Fig. 9, not the authors' data, with an assumed radio range of .30 m. Loops 1-2, 2-3, 3-4 and 4-1 come into range, so this is a 2 × 2 grid of unequal loops. In all six photographs of that figure the four robots point the same way round their loops; the text does not say which way they turn. Everybody makes one lap in the same time. Turn robots 2 and 4 round, and agree on places on the loops that suit the new directions:

| age of the oldest news, laps | time mean, all the same way → 2 and 4 turned | peak |
|---|---|---|
| computed for points, best starts found | 1.03 → .54 | 1.17 → .85 |
| **official simulator, 12 random teams with noise, best places given** | **1.03 → .55** | **1.18 → .85** |
| the same, another 12 teams and a second, separately written controller | 1.03 → .55 | 1.17 → .85 |

In the simulator the mean is .53 times and the peak .72 times as large, in the median of the teams, and it fell in all 24. The speeds and so the deviation are the same (ratio 1.000). No run had a simulator error: no two robots too close (smallest distance between centres .201 m), nobody outside, no wheel too fast. The computed values are for the ellipses as fitted (gaps .20 to .22 m); in the simulator their centres are moved by up to 2 cm, so that all gaps are .22 m. The program is [`four_loops.py`](../robotarium/four_loops.py); set-up, tables and what to change for the real Robotarium are in [robotarium/README.md](../robotarium/README.md).

**This improves max-consensus; it does not beat it.** Max-consensus says which speed the team ends at, and leaves directions and places open. The pattern is the known one of S12.

**What it needs, and which errors it tolerates**
- *Agreed places.* The table of places is computed from the map of the loops beforehand. Robots that start anywhere can reach their places during the run: each keeps to the rule of max-consensus, and moves to its place relative to the robot whose lap rate it takes over. In the simulator 47 of 48 noisy teams (24 per direction) ended at the values of the table; in the last one, with robots 2 and 4 turned, two halves of the team never met within 780 s. Turned robots find each other later: everybody has heard of everybody after 92 and 139 s in the median, against 67 and 83 s (first and second controller). In a computation without wheels about 5% of the turned and 3% of the same-turn teams are still apart after 13 minutes, about 1% after 50.
- *Without agreed places the gain is a matter of luck.* Published max-consensus from random starts ends in two groups of about equal size (computed for points, 1000 starts per direction; 600 others gave the same groups). With everybody turning the same way the time mean is near 1.04 to 1.1 laps in one group and 1.6 to 2.2 in the other, with robots 2 and 4 turned .55 to .7 and 1.4 to 1.65. In the simulator, with twelve noisy teams per direction, 4 of 12 (same turn) and 3 of the 10 that were in touch (turned) ended in the good group.
- *Places wrong* by up to .03 lap per robot: in the simulator the time mean is at most .58 laps and the peak at most .89. At .05 lap one of twelve turned teams loses a contact, and its mean goes up to 1.40. The same turn tolerates places wrong by up to .07 lap, at nearly twice the age (computed). In the computation, with fixed errors of up to .03 lap, the peak of the turned team is .90 at worst of 300 draws.
- *Other loops.* Loops redrawn by up to 4 cm and 10% of the half axes, gaps .16 to .29 m, places computed again: the time mean is at worst .604 times as large, and above .60 in one of 600 such maps (computed). Twelve redrawn maps in the simulator with the old places: at most .58 times.
- *Other choices of directions.* The other six give a peak of 1.05 to 1.12 laps and a time mean of .80 to .87 (computed).
- *The same turn with speed varied inside the lap* gains at most about 6% in the mean (a search on 8 teams).
- *More loops.* A 4 × 2 block of eight circles in the simulator, 12 teams: time mean 1.83 → 1.34 laps (× .73), peak 2.17 → 1.84 (× .85). There the same turn has only the best places a search could find.
- *Closeness.* Neighbours that turn opposite ways drive side by side past each other. They are in range for a larger part of each lap (16% instead of 9% of the time) and pass more slowly. With .16 m between two loops both teams were clean in the simulator, with .15 m both had robots too close, the turned team more often (places chosen for a gap of .22 m).

**With another range.** What decides is by how much the range exceeds the gap between the loops, compared with the size of the loops. If the robots keep their places exactly, the gain in the mean holds while this excess is less than about half the radius. Beyond that the same turn gets much fresher too. Best starts found for each case (`s18_four_loops.py`; circles have radius .30 m):

| | peak, same way → 2 and 4 turned | time mean |
|---|---|---|
| range .24 m | 1.22 → .93 (× .76) | 1.08 → .62 (× .58) |
| range .33 m | 1.15 → .82 (× .71) | .90 → .51 (× .57) |
| range .35 m | 1.14 → .80 (× .70) | .88 → .50 (× .56) |
| range .36 m | .99 → .79 (× .80) | .74 → .49 (× .66) |
| range .38 m | .95 → .78 (× .82) | .70 → .47 (× .67) |
| range .39 m | .93 → .77 (× .83) | .49 → .44 (**× .89**) |
| range .40 m | .92 → .75 (× .82) | .48 → .43 (**× .90**) |
| loops redrawn, five draws, range .30 m | 1.16 to 1.18 → .82 to .86 | .93 to 1.03 → .52 to .55 |
| four equal circles, gap .16 m, range .30 m | 1.13 → .78 (× .69) | .89 → .47 (× .53) |
| the same, range .32 m | .98 → .76 (× .78) | .48 → .44 (**× .92**) |
| four equal circles, gap .32 m, range .46 m | 1.11 → .78 (× .70) | .87 → .47 (× .54) |
| the same, range .48 m | .97 → .76 (× .79) | .47 → .44 (**× .93**) |

The best places for the same turn are hard to find near these thresholds; a coarser search missed the ones at .36 and .39 m. They must also be kept well: several of them lose contacts if places are wrong by .02 lap. Among places that tolerate such errors in most draws (`four_loops.py places`), the same turn has a mean of about .86 at .39 m and .69 at .40 m, and the turned team .48 and .45, so for robots with errors the gain lasts longer than the table says. At .24 m, only 2 cm more than the gap, it is the turned team that loses contacts under such errors; from .25 m on it keeps them.

**Not tested:** real robots, wheel slip, a robot that stops, lost messages. The noise model (pose, wheels, delay) is ours. All values are found by search, not proved best.

## S18b. The two crossing loops of Fig. 4 of the IROS paper

*(Computed from positions, and measured in the official Robotarium simulator. **Simulation, not hardware.**)* Fig. 4 shows two robots on two loops that cross, a square and a square standing on its corner. The figure explains a method and is not an experiment. We read the loops and the range off the drawing: with the side of the square as unit, the range is .24. Both robots make one lap in the same time. Turn one of them round, with the best starts found for each side:

| age of the oldest news, laps: both the same way → one turned | peak | time mean |
|---|---|---|
| computed for points, all starts tried | .90 → .64 | .40 → .22 |
| **official simulator, 12 random teams with noise, robots started near agreed places** | **.90 → .64** | **.41 → .23** |

The loops cross at two places. With opposite turns the robots can meet at both crossings in every lap, with the same turn only at one. In the simulator all 12 teams reached these values, at the same speeds and so the same deviation. The corners were rounded there so that wheeled robots can drive them, and the places were chosen to keep the robots apart, which is why the means are .01 higher. The program is [`two_loops.py`](../robotarium/two_loops.py); the planner finds the turned plan by itself in seconds ([`turn_round.py`](../examples/turn_round.py)). As in S18, this improves max-consensus, which leaves directions and places open.

- *Range.* Computed: .93 → .67 at a range of .16 sides, .92 → .66 at .18, .87 → .62 at .30. At .12 hardly anything is left, .95 → .93.
- *Errors.* With starts chosen for it and each robot off schedule by up to .02 lap, the peak is at worst .65 with one robot turned and .91 without; by up to .05 lap it is .89 and .95.
- *Random starts.* Under published max-consensus the places are left to chance. Computed for points and 600 random starts with different preferred speeds, the median peak falls from .94 to .65 laps, and 64% of the starts get the full gain. If both robots start at equal speeds, the turned pair never meets from 74% of the starts, the other one from 48%. With bodies **random starts are not safe on loops that cross**: in the simulator robots then came too close (same turn) or were pushed out of the arena (one turned), see [robotarium/README.md](../robotarium/README.md).
- ***Not a rule for all loops that cross.*** What decides is the overlap, the larger share of a loop that lies inside the other. In 196 random pairs that cross twice with a share below .3, turning one robot round lowered the peak in 195, to .81 to .86 times in the median of two samples, and raised it by .3% in one. In the 71 such pairs of `s18_four_loops.py` it never rose by more than 1%, and fell to .86 and .83 times in the median of two samples. With deeper overlap or very different sizes the opposite turn was often worse, in 41 of 200 pairs of a wider sample. Let the program try both.

---

## 2. What may be said about 11 robots (the size of the IROS paper)

*(All measured.)* **Setting.** A row of 11 unit circles, gap .02, radio range .25; preferred speeds U[.35, 1.5] mHz; every robot may use speeds from .4 to 1.5 mHz, and one that prefers less than .4 has its preferred speed as its lowest. So waves may sprint a little faster than the fastest preferred speed. This is our calibration, not the authors' data. The plans are planned centrally and running steadily: these counts say nothing about start-up, noise or faults.

**With a margin for errors.** 80 random teams. Every robot may be off schedule by its own fixed amount of up to 1% of a lap and the range may be 2% smaller. Turning directions are free on both sides, and both sides are compared at the peak they *guarantee* under these errors. Waves *win* in a team if a plan in which robots make different numbers of laps deviates at least 1% less.

| teams of 80 in which waves win; allowed peak, relative to ideal max-consensus | ×1.05 | ×1.10 | ×1.20 | ×1.25 | ×1.30 |
|---|---|---|---|---|---|
| **planner of this repository**, about 8 s per case, against one constant common speed | 4 | 15 | 68 | 78 | 79 |
| the same if the rival may also vary its speed inside the lap | 0 | 9 | 62 | 69 | 78 |
| the first study repeated, constant common speed | 4 | 11 | 70 | 75 | 79 |
| the same if the rival may also vary its speed inside the lap | 0 | 6 | 64 | 73 | 78 |
| second study with longer searches, constant common speed | 5 | 24 | 68 | 77 | 79 |
| the same if the rival may also vary its speed inside the lap | 0 | 17 | 64 | 74 | 79 |
| second study with a margin of 2% of a lap instead of 1%, either rival | | | 62 | 74 | 79 |

> **In one sentence.** "In a simulated setting like that of the IROS paper (our calibration), 11 robots, 80 random teams, every robot off schedule by up to 1% of a lap and 2% of the radio range in reserve, both sides free to choose turning directions, planned express waves deviate at least 1% less than the best single common speed with the same guaranteed peak staleness in 68, 75 and 79 teams (62, 69 and 78 if the rival may also vary its speed inside the lap) at 20, 25 and 30% more staleness than ideal max-consensus." It takes the lowest count of the three studies each time.

- *By time mean* waves win in 78, 80 and 80 of 80 at ×1.20, ×1.25 and ×1.30 against either rival; the second study had 76, 78 and 80, and 75, 76 and 80 against the second rival; the repetition had 79, 80 and 80 against either.
- ***There is a cliff behind the margin.*** If one pair is 2% further off than stated (2% of the error bound, about .0002 laps) at one single meeting, the peak rises by 23% in the median and by up to 45%; if all errors may be 2% larger than stated, the guaranteed peak rises by about 60 to 130% or is lost. Such errors must hit the right meeting: with everybody off by twice the stated error at once the median rise was .5 to .8%. One common speed hardly notices.
- *Directions and margins.* Two robots that turn opposite ways lose each other when their errors add up to .0387 laps (98% of the range), so with 2% per robot one common speed cannot guarantee anything with opposite turns; with 1% it can. Waves with opposite turns were not searched at 2%.
- *How firm the counts are.* They depend on how long one searches. `python checks/paper_setting_planner.py table` prints ours from the saved runs. 39 of the 80 teams were looked at while the planner was still being changed; the other 41 alone give 36, 40 and 41 wins against the first rival. On 20 fresh teams the second study won 15, 17 and 19 against the first rival and 14, 17 and 18 against the second.
- *Were much better plans missed?* At ×1.10, without margins, three searches, two of them written separately from the planner, end at the same deviation on 6 of 6 teams, .79 to .83 of ideal max-consensus. All robots make equally many laps there. At ×1.30 the best plans known after much longer searches deviate 2% less in the median than those of the usual 8 seconds, at most 14%. This is agreement of searches, not a proof. At ×1.30 and ×1.50 no search is reliable, so better plans may exist.
- *Always name the conditions.* With point contacts, plain waves still lose to one common speed in 12% of 400 random teams of 11 at 55% more peak staleness, and in 3% at 73% more (first table of Section 1).

**Who drives where.** *Only if the loops are alike and a preferred lap rate belongs to the robot*, one may also choose which robot drives which loop. **This does not apply where paths and revisit rates are given, as in the IROS paper**; it is advice for whoever hands out the loops. One common speed gains nothing from it, because its deviation does not depend on who drives where. Express waves do: a robot has to hurry more often on some loops than on others. [`who_drives_where.py`](../examples/who_drives_where.py) puts the two slowest robots at the ends of the row and makes a plan. It then prices every robot on every loop for the meetings of this plan, hands out the loops at the least total price (a standard assignment problem) and plans again.

- With the shipped example, ×1.30, both margins as above, six plans of 5 processor seconds on each side: 22% less deviation in the median of 16 fresh teams, 2 to 42%, better in all 16. Compared with one common speed the median deviation is then .61 instead of .81.
- The start matters. Beginning with the loops as given saved only 9% in the median of eight other teams, and in one of them it was 2% worse. The start was changed after these eight, before the 16 were drawn.
- Separate programs, without the timing margin, equal computing time on both sides: better in all 32 teams at ×1.30 and ×1.50, by 19 to 37% in the median, depending on team set, target and computing time; single teams 1 to 49%. Trying random arrangements and keeping the best of eight already saves 15 and 11%.

**Without any margin** the plans do not survive small errors. Twelve wave plans with a reserve in range only were played with each robot off schedule by its own fixed amount of up to 1% of a lap: 142 of 144 draws missed the target, and news was 1.8 times as old as allowed in the median. Even up to .2% of a lap was too much in 85 of 144 draws. One common speed, whose meetings lie in the middle of the regions, kept its staleness (`late_robots.py`; the figures vary a little from run to run). Plans that use the full range are as fragile: with .1% less range only 4 of 31 such plans at ×1.20 stayed within 1% of the staleness allowed.

## 3. Open

- *Rows.* A useful lower bound on deviation with contact regions; without one nobody can say how close the region waves are to optimal (S9).
- *Rows.* The exact optimum for K > 2, and a hand-checkable bound for every strategy better than a factor of about 2. At 11 robots with point contacts: whether the gap in S9 belongs to the plans or to the limit.
- *Rows.* K = 2 exactly, where S4 stops: is one common speed still optimal for long chains? (Not for all short ones, nor for all teams of 11: S9.)
- *Grids with a radio range.* The least peak between the limit and the pattern of S13, on all sizes from 2 × 2 to about 410 × 410.
- *Grids.* A lower bound on deviation, to judge the plans of S17; and a written proof that the frame of S17b never loses time and that its share of the deviation tends to 0.
- *Grids.* The five unread sources named in S12: is there a schedule of period four on k × m grids that needs 2 max(k, m) rounds from its worst start, with a matching limit?
- *Layouts of square cells.* Whether one common speed with the right directions always reaches the limit of S15d. It does with up to 8 circles.
- *General graphs.* Different routes for the two waves. Also the conjectures in S2 and S9.
- *News for one base only*, another task than that of Cha and Shell, who count all pairs. If news only has to reach a base at one end of a row, waves can pay from about 2% extra age on. *Measured* for rows of 11 by two programs: 10 to 20% less deviation than the best common speed at 1.02 to 1.2 times the least age, about 40% less at 1.3 times and 70% at 2 times (medians; in single teams the common speed stays best). For all pairs nothing helps below one extra lap (S4). With the base in the middle the gain is only a few percent at 1.3 times. A wave towards a sink is known ([PRIOR_ART.md](PRIOR_ART.md), Section 6). Lost messages, trees and an online method were not looked at.
- *A question for the authors of the IROS paper.* Does a preferred lap rate belong to the robot or to its loop (Section 2, who drives where)?
- *Reading.* The full text of Yu and Hsieh 2020 and of the other sources listed in [PRIOR_ART.md](PRIOR_ART.md), Section 8.

## 4. Running the checks

Python 3 with numpy and scipy; a C++ compiler for S9, S18, Section 2 and the grids of the planner. From the top folder:

```
python checks/run_all.py                       every check at its default size, 6 to 12 minutes
python checks/s2_s6_timetable.py 1200 7        one check with more cases and another seed
```

**The checks do not use the planner.** The exceptions measure its plans from outside: `paper_setting_planner.py`, `grids_planner.py` and `late_robots.py`, and the example `who_drives_where.py`. Staleness is always measured from positions: by `player.py`, for rows of circles by `circle_world.py`, which was compared with it, for grids by `grids_player.py`, and for point contacts on grids by exact counting in quarter laps (`circle_grids.py`). In all the runs below nothing contradicted a statement.

| program | tests | largest run made |
|---|---|---|
| `s1_floor.py` | S1: chains with regions or points, attacked by hill-climbing over speeds | 60 chains (lowest found / floor 1.0000) |
| `s2_s6_timetable.py` | S2 for every hub, S6 and its example | 1200 trees, 8391 timetables; 6000 chains |
| `s3_s4_deviation.py` | S3, S4: arbitrary strategies attacked by annealing; teams that attain S3, K = 3 to 8; S4 beaten once either condition fails | 48 and 96 chains (lowest found / bound 1.44 and 1.0000) |
| `s5_regions.py` | S5a, S5b and the two examples that need the condition | 400 teams, 200 chains |
| `s7_exact_rates.py` | S7 (a) to (c) and its table (a count above 200 adds n = 300 and 1000) | 400 teams |
| `s8_any_limits.py` | S8, limits spread up to 1:25 | 1200 teams, 12,379 timetables, largest .95 of the bound |
| `s9_certificate.py` | S9: replays every best timetable, computes every bound again, prints the second table of Section 1; 13 to 28 s on one core | all listed teams |
| `s9_limits.py` | S9: checks the stored limit at 11 robots in whole numbers and replays the plan next to it; about 12 s | 90 limits, 90 plans |
| `s10_s11_graphs.py` | S10a with the counterexample, S11 | 60 graphs, 600 timetables |
| `relay_trees.py` | the table of S10b (exact recipes for graphs and phases) and the two parallel chains | 200 graphs per row, 5 minutes |
| `waves_or_one_speed.py` | the first table of Section 1; how much teams of one size differ | 400 teams per entry |
| `circle_world.py` | the table of S5; many teams of 11 and 30 robots | 1000 and 250 teams |
| `s12_opposite_turns.py` | S12: peaks of both rules, the way from corner to corner under the published one, all direction choices of an outer column, the crossing time, the integer program, two free call schedules that robots cannot drive | grids up to 20 × 20; the integer program on 10 grids |
| `s13_radio_range.py` | S13: both peaks, the lower limits, an attack with varied speeds, waves on 461 × 461 (`large_grid_waves.py`) | 40 combinations of grid, gap and range |
| `opposite_turns.py` | one common speed with robots that turn opposite ways, on grids and in rows (phases from `grids_phases.cpp`) | grids of 16 to 225 robots, rows of 11 and 30 |
| `s14_end_robots.py` | S14 on straight rows, and an attack with free directions and phases on straight and winding rows | 16 rows |
| `s15_other_layouts.py` | S15a to c: honeycombs, staircases, random trees with all directions tried, grids with one robot missing | 300 trees |
| `s15_small_layouts.py` | S15d: every layout and all directions played, the limit for all strategies as shortest paths; prints the table and the five plans | 532 layouts of 2 to 8 circles |
| `s16_max_consensus.py` | S16: the list of ratios, and rows of 11 with and without ties | 600 teams |
| `s17_large_grids.py` | S17: the saved plans without errors, with random ones and with all robots off by the full amount; the explicit timetable (`half_speed_timetable.py`) | 34 plans; 41 × 41 and 61 × 61 |
| `s18_four_loops.py` | S18: all eight choices of directions, errors, other ranges, redrawn loops, four equal circles. S18b: other ranges, errors, random pairs that cross | all starts on a grid of 1/60 lap, at .36 m also 1/96; for two loops of 1/2000 lap, 120 pairs |
| `paper_setting_planner.py` | Section 2 with a margin for errors | 80 teams, 1280 cases, 2.3 processor hours |
| `late_robots.py` | Section 2: plans with a reserve in range only, robots off schedule | 4 teams, 12 plans, 432 draws |
| `grids_planner.py` | the grids in [PLANNER.md](PLANNER.md) | 16 to 225 robots, 5 teams each, 160 cases |
| [`../robotarium/four_loops.py`](../robotarium/README.md), [`two_loops.py`](../robotarium/README.md) | S18 and S18b with wheels, noise and collision checks; need the official simulator, so they are not part of `run_all.py` | 302 runs, scored twice; 72 runs, 18 of them scored twice |
| [`../examples/who_drives_where.py`](../examples/who_drives_where.py) | who drives where (Section 2), one team; not part of `run_all.py` | 16 teams, 16 processor minutes |

**Results whose programs are not included**, so `reproduce.sh` does not repeat them:
- *S9:* the grid search; the searches that produced `s9_certificate.npz` and `s9_limits.npz` (the stored bounds and plans are checked again); the limits for 3 to 5 robots and with a radio range.
- *S12:* the programs for grids from 5 × 5 on and for steps of 1/16 lap. *S13d:* the searches for better plans. *S16:* the draw with two nearly equal robots.
- *S15:* the irregular maps of S15c; the two exhaustive programs and the third count named in S15d.
- *S17:* the search that produced `s17_plans.npz` (the plans are checked again); the older news of inner robots, the teams with other preferred speeds, the grids of 7 × 7 and 11 × 11, and the timetables above 61 × 61.
- *S18:* the 1000 random starts and the search with varied speeds. *S18b:* the 600 random starts and the 260 pairs that are not in the check.
- *Section 2:* the second study; the errors just beyond the margin; the plans that use the full range; the longer searches at ×1.10 and ×1.30; the eight and the 32 teams for who drives where.
- *Section 3:* the two programs for one base.
