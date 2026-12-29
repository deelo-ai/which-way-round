# Prior art

What this work owes to earlier work, what appears to be new, and how carefully each source was read.

**How to use it.** Section 1 is the short answer. Section 4 goes through the statements of [STATEMENTS.md](STATEMENTS.md) one by one. Sections 2, 3, 5, 6, 6b and 6c describe the sources behind the debts. Section 8 says what was not read, and which of those sources could change what may be called new. Corrections are very welcome.

Keys such as `ChaShell2026` are entries of [refs.bib](refs.bib). Read level: **[full]**, **[part]**, **[abstract]** (abstract or search excerpts, plus what others say about the work), **[record]** (title data and mentions only).
W is the common top speed; a lap lasts P = 1/W at that speed; S* is the least possible peak staleness; K laps is the wave period; the staleness allowed is S* + (K−1)P.

## 1. In short

**The main ingredients are old.** Seven debts:
1. *The setting, the two measures and the question:* Yu and Hsieh 2020; Cha and Shell 2026.
2. *A wave every lap, and its latency:* Kingston et al. 2008, Pasqualetti et al. 2012. For loops that all turn the same way, n/2 laps for n robots in a row: Acevedo et al. 2013.
3. *The inward wave on a tree of loops:* Scherer and Rinner 2020.
4. *Two opposite waves per period:* Lu et al. 2005 (on trees), Keshavarzian et al. 2006. *Delay = path length + constant × period between any two nodes*, on trees: Lu et al. 2005; *with a lower bound of the same form for every schedule:* Guha et al. 2010. All for sleeping sensors. *Least energy for a given largest delay:* Cohen and Kapchits 2009.
5. *Different whole numbers of laps between meetings:* Yu et al. 2019.
6. *Neighbours that turn opposite ways, and phases that make all of them meet:* Caraballo et al. 2014, Díaz-Báñez et al. 2017.
7. *The same-turn rule on grids and its bound:* Acevedo et al. 2013.

**Debt 4 is the largest.** For sleeping sensors the wave pattern, the additive form of the delay, and a cost inversely proportional to the allowed extra delay were all known. A total cost that does not grow with the length of the line follows there in one step (Section 6).

**What appears to be ours.** We found no source that bounds the deviation from preferred speed needed for a given staleness, or that proves a common speed optimal, for robots circulating on closed paths; nor one that gives the exact age of news, or a lower limit, for opposite turns on grids. Ours is the law for robots that cannot sleep: how the waves are driven without stopping, what they cost in deviation, and what no motion can avoid. This is the result of a search, not a proof of absence, so every claim of novelty is "to our knowledge".

**Seven sources that could change this were not available in full:** Yu and Hsieh 2020, Cohen and Kapchits 2009, and five for the grids (Section 8). What is said about them, and every difference claimed from them, is provisional.

## 2. Yu, Hsieh, Wei and Tanner 2019

`YuHsiehWeiTanner2019` [full, appendix included]. Drifters circulate on tangent circles; two neighbours can talk only while both are in the rendezvous zone around the tangent point; speeds are updated only there.

| where | result |
|---|---|
| Lemmas 3.1 to 3.3, Thm 3.4 and corollaries | When two periodic neighbours meet: always if the ratio of their periods is irrational (though not periodically, and gaps can be long); if it is rational, within a stated time or never, with an exact condition for "never". A meeting is guaranteed if the dwell times add up to enough |
| Sec. 4.1, Def. 1 | An **m_i-m_j scheme**: they meet every m_i laps of one and m_j laps of the other. The worked-out controller is the 1-1 case, in which the pair takes its mean speed |
| Thm 4.1 | If every meeting pair takes its average speed, the graph is connected and no pair is in the "never" case, **all speeds converge to the average of the initial speeds**; no rate of convergence |
| Lemma 5.1, Thm 5.2 | Speed disturbance bounded by η: the pair is guaranteed to keep its scheme if and only if η stays below a stated limit, which shrinks as 1/m_i |
| Lemmas 5.3-5.4, Thms 5.5 to 5.7 | When a disturbed pair still meets in *some* scheme; sufficient limits for Gaussian disturbance |

**Not there.** All bounds are about *one pair* meeting again. There is no staleness bound and no bound on the time for news to cross several robots, no cost of leaving the preferred speed, no lower bound over strategies, and no ordering of meetings along a route, so no wave schedule. The team result ends at one common frequency.

**Two consequences.** By Theorem 5.2, long waits of many laps are fragile unless each robot corrects its own phase; this agrees with our finding that noise tolerance is not an advantage of waves. And Cha and Shell cite this paper together with Yu and Hsieh 2020 for system-wide propagation in bounded time: in the 2019 paper we find only frequency convergence and pairwise bounds.

**Our debt.** Neighbours may complete different whole numbers of laps between meetings; we use that freedom to fill the time between waves.
Precursors: `WeiLiTanner2018` [abstract] (a pair, then a chain; each pair commits once), `WeiYuTannerHsieh2019` [abstract] (the averaging rule), `WeiTannerYuHsieh2019` [abstract], `Zavlanos2010` [record] (robots wait at meeting points).

## 3. Yu and Hsieh, RA-L 2020

`YuHsieh2020` [abstract and citing papers only]. **The full text was not obtained;** it is closed access, and we found no open copy.

- *Its abstract:* robots patrol perimeters; each synchronises its speed with robots on neighbouring perimeters; any pair can exchange information within some finite time; "bounds on the time needed to propagate information throughout the network"; simulations.
- *Cha and Shell 2026* name it as the source of average-consensus: a meeting pair sets both frequencies to their mean. The rendezvous region is given in advance; propagation is within a bounded time window.
- *Shen, Yu and Hsieh 2022* (`ShenYuHsieh2022`): links form periodically "via a sequence of synchronizations"; the 2020 paper introduced an event-triggered time-flow graph, which covers only the case where a robot connects with one other robot at a time.
- *arXiv 2212.09808* (2022): information follows paths whose links appear in the right time order, and delays may be severe if uncertain motion changes the order.

*We infer, but do not know,* that the propagation bound is an upper bound for the synchronised periodic network. Nothing seen mentions a cost for leaving the preferred speed, a lower bound over strategies, or unequal speeds that persist.

**What would change our claims:** a bound there stated against the cost of synchronising; a schedule with several laps between meetings chosen to order the links; or a lower bound for arbitrary motion.

**Our debt.** The setting, and the question of how fast information spreads through robots circulating on neighbouring perimeters.

## 4. Claim by claim

Conditions are shortened here; [STATEMENTS.md](STATEMENTS.md) has them in full. The last column is always "to our knowledge".

| | nearest earlier work | what remains ours |
|---|---|---|
| **S1** least staleness, any strategy | Acevedo et al. 2013, Eq. (7): news needs at most n/2 laps to cross a row of n loops, our S* for that row. Pasqualetti et al.: latency of segment patrols. Scherer and Rinner: fastest relay path as a lower bound. Peak age = delay + gap between updates: `CostaCodreanuEphremides2016` | The extension to the peak staleness of all pairs on a tree of loops, for arbitrary strategies. Not the first lower bound of its kind |
| **S2** timetable | Debts 2 to 5. On a tree, the schedule of Lu et al. (Thm 5) has the same two waves and a delay bound of the same form for all pairs; on a line, so has the green wave of Guha et al. | How robots that never stop can drive it: the time between waves amounts to whole laps, which each robot fills as near its preferred speed as whole laps allow |
| **S2** law, 6W/ε for any number of robots | Lu et al.; Guha et al.; Cohen and Kapchits. For sensors on a line the same independence of size follows at once from the first two | The first such bound for robots that circulate without stopping. Sleeping sensors obey a law of the same form |
| **S3** lower bound, 1/K | Guha et al., Thm 2, read backwards: a cost of at least constant / slack for every sleep schedule | The first lower bound on *deviation from preferred speed* for a given staleness that holds for every strategy. That the least cost falls as one over the slack is not new |
| **S4** common speed optimal | Equal speeds are the *means* in all consensus work above. On one shared ring, letting only the r fastest robots circle, equally spaced and all at the speed of the slowest of them, was conjectured optimal for time between visits (`CzyzowiczEtAl2011`) and disproved (`DumitrescuGhoshToth2014`): another objective. Lu et al., Thm 2: with one slot per sensor and period, half a period per hop is best on a tree; our proof uses the same balance of the two directions | We know of no earlier optimality result for this trade-off. Ours is also the first step of the proof: little slack forces every robot to one lap per wave |
| **S5a** limit of equal speeds with contact width | Díaz-Báñez et al.: equal speeds with a range, no staleness limit. Pasqualetti et al. treat communication range for segments. The balance of the two directions is that of Lu et al., Thm 2 | The formula. Elementary, not a main result |
| **S5b** waves pass that limit | None found | The timetable through the corners of the contact regions |
| **S6** few robots sprint at once | Plain from the picture of a green wave: only the nodes under a wave are awake | No novelty claimed |
| **S7** exact lap rates | Rational lap ratios: Yu et al. 2019. Rounding a total so that errors never add up is standard practice | The guarantee: every robot keeps exactly its preferred long-run lap rate at bounded peak staleness |
| **S8** any tree, convex regions, own limits | Scherer and Rinner: trees, unequal loops, one base station, robots wait. Lu et al., Thm 5: less than path length + 4k for all pairs on any tree of sensors | An all-pairs guarantee of this kind for circulating robots. For sleeping sensors on trees there is one |
| **S9** how close to optimal | For the question: none found. For the method: prices that split a timetable into one shortest path per train, `BrannlundEtAl1998`, `CapraraFischettiToth2002` | The use of a standard method for this question; numbers for the listed teams only |
| **S10** general graphs | `Farazi2019infocom`: all-pairs age bounds in static networks | A lower bound for point contacts, and a schedule without a constant-factor guarantee |
| **S11** one meeting per period is slow | Lu et al., Thm 2: with one slot per sensor in k, the largest delay on a tree is at least (longest path) × k/2, against path + 4k with two waves. Khodayi-mehr et al., Prop. III.2: worst delay (period − 1) × longest path, in epochs | An explanation, with credit, not a discovery: the argument of Lu et al. carried over to robots, plus the time until fresher news follows |
| **S12, S13** opposite turns on grids | Section 6b: the pattern is known, and so is an upper bound for the same turn. Mean broadcast times were simulated | The exact peak with point contacts, max(k, m)/2 laps, the matching limit for every strategy, and the comparison of the two ways of turning |
| **S14, S15** rows, other layouts, all small layouts | None found, except that contacts last longer between robots that turn opposite ways (Díaz-Báñez et al.) | An easy computation once the limit is known |
| **S16** when max-consensus connects | Yu et al. 2019: when a pair at given speeds meets. Cha and Shell state the rule | The statement for the team. Its pairwise step is Yu et al.'s |
| **S17** very large grids | Lu et al., Thm 6: four waves on a grid of sensors | That one common speed is not the cheapest way to the freshest news there; it matters for hundreds of robots |
| **S18, S18b** four loops, two crossing loops | Turning one robot round to close a ring: Acevedo et al. 2014. Opposite turns: as in S12. The loops are those of `ChaShell2026` | An application of a known pattern. It improves max-consensus, which leaves the directions open; it does not beat it |
| **Who drives where** (STATEMENTS.md, Section 2) | The assignment problem, giving n jobs to n workers at the least total price, is standard | We did not find it for waves or for the age of news in three short searches, which is no proof that it is new |
| **News for one base only** (STATEMENTS.md, Section 3) | One wave towards a sink: `Lu2004dmac` [abstract], sensors that wake one after the other along the way. Least worst delay to a base station: Scherer and Rinner 2020 | Only the measured saving in deviation for robots on loops. Not a statement of ours |

"Synchronise the meetings, not the speeds" is a slogan, not a claim of novelty: Yu et al. 2019 have m_i-m_j meetings. With K = 1 the timetable is slowed max-consensus and never a gain of the waves.

## 5. Patrols: the wave on a line and on a tree

**Pasqualetti, Franchi and Bullo 2012** `PasqualettiFranchiBullo2012` [full, except the complexity section]. Robots sweep segments of length d_i at speed at most 1. One-way latency is at least the sum of the inner d_i (Lemma IV.1), and is attained together with the shortest refresh time by a timetable in which robots on short segments wait for the wave (Thm IV.2). For equal segments the two-way latency is (m−2)d_max, credited to `KingstonBeardHolt2008` (Remark 3). With d = half a lap, latency plus one refresh lap is n/2 laps = S*. *Ours:* a period longer than a sweep, preferred speeds with a cost, no stopping or turning.

**Scherer and Rinner 2020** `SchererRinner2020delay` [full, except the hardness proofs]. On a tree of closed tours each robot starts its lap at the contact with its parent and waits only there; this minimises the worst delay to a base station for a given tree. For equal lap times its start offsets are identical to our inward wave. An event-driven version needs no shared clock. *Ours:* all pairs, hence an outward wave; whole laps instead of standing still; a free period. Their RA-L paper `SchererRinner2020min` [part] states that minimum-latency relay paths bound every store-and-forward scheme from below, and trades time between visits against latency.

## 6. Sensors that sleep: the largest debt

**Keshavarzian, Lee and Venkatraman 2006** `Keshavarzian2006` [abstract, secondary]. One forward and one backward ladder of staggered wake-ups per period give low delay both ways. Lu et al. (next) had one wave up and one down a tree a year earlier. `YehPanTseng2008`, `YehPan2014` [abstract] do this on trees too; `Lu2004dmac` [abstract] in one direction, towards a sink; that is also the wave for news that only has to reach one base. Their crossed-ladder and multi-parent variants beat two ladders; whether an analogue helps here is untested.

**Lu, Sadagopan, Krishnamachari and Goel 2005** `LuEtAl2005dess` [full, except the complexity section; pages are those of the authors' 12-page copy]. Time is cut into slots. A sensor can send at any time but receive only in its own slots, on average one in k; a message crosses at most one hop per slot; traffic is light. The goal is the least largest delay over *all pairs*.

| where | result |
|---|---|
| Thm 2, p. 5 | One slot per sensor and period, tree with a longest path of h hops: the two directions of a link add up to at least k, so the largest delay is at least hk/2. Two alternating slots half a period apart reach it, up to rounding |
| Thm 3, p. 5-6; Thm 4, p. 6, 11-12 | The same on a ring, with an optimum if the number of sensors is a multiple of k and a lower bound otherwise |
| Thm 5, p. 9-10 | Several slots, any tree: **one wave up to the root and one wave down in every 2k slots. Delay below d + 4k for every pair** at hop distance d, each sensor awake at most one slot in k |
| Thm 6, p. 10; Sec. VII-C, p. 10 | Grid, four waves in 4k slots: delay below d + 8k. Any graph: O((d + k) log n), over several spanning trees |

*Not there:* a lower bound for schedules with several slots, unequal sensors, least energy for a given delay, any motion. Guha et al. (p. 1-2) report that the hardness proof was later found incorrect; we use nothing from that part.

**Guha, Chau and Basu 2010** `GuhaChauBasu2010` [full, except the complexity section and the capacity proofs it takes from others; pages are those of the authors' 10-page copy]. The same kind of sensor; every node is awake a fraction p of the slots. Latency is a mean over the starting time. The latency calculations for trees, grids, rings and tori are left to a technical report, and a "full version" to the journal paper `GuhaBasuChauGibbens2011`; we have read neither [abstract].

| where | result |
|---|---|
| Lemma 1, p. 3 | A node awake a fraction p of the time makes a message wait at least (1−p)/2p slots on average, periodic schedule or not |
| Thm 2, p. 3 | **Any connected graph of bounded degree, any schedule, any pair: mean latency at least d + a constant times 1/p** (printed as d + O(1/p)). The proof uses only the wait before the first hop; for small p the extra term is about 1/(2p) divided by the number of neighbours |
| Sec. IV, p. 3-4; App. II, p. 9-10 | **Green waves:** on every path one periodic wave each way. On a line, with one slot awake and r asleep per wave, the mean latency is d + r/2, at active rate p = (2r+1)/(r+1)². The same form for grids, trees, rings and tori |

*Not there:* nodes with different rates or preferences, a bound on the total cost of a team, any motion.

**What these two papers leave of our claims**

| ours | theirs | what remains ours |
|---|---|---|
| (a) S* + (K−1)P at one wave each way per K laps | The pattern, and "path + constant × period" for all pairs: Lu et al., Thm 5; Guha et al., Sec. IV. On a line the longest wait for a green wave is the period less one slot, just as ours is K − 1 laps above the least | The sharp value for *peak staleness* of robots on loops, contacts at any phases, everybody within speed limits. A sensor wakes when we like; a robot has to be at the contact, together with its neighbour |
| ... at a team cost of 6W/ε for any n | One step away (our calculation): for extra delay εd take 4k = εd in Thm 5; the active rates along a line then add up to about 4/ε, whatever its length | The same for deviation from preferred speed |
| (b) at least (1/K) Σ_inner(W − w_i) | The form cost ≥ constant / slack for every schedule: Guha et al., Thm 2 read backwards. That every fresh message must wake every sensor on its way makes a bound on the total an easy step too | The quantity and its constant, exact for some teams. A robot may spend slack on carrying more slowly instead of less often, and every robot has its own price; S3 has to settle that exchange |
| (c) one common speed is optimal below one lap of slack | Not there. The nearest is Lu et al., Thm 2. Both use the balance of the two directions | The statement, and its first step: little slack forces every robot to exactly one lap per wave |
| (d) waits of whole laps | Not there; nothing moves. The time between the two waves does grow by one two-way hop from node to node in their schedules too | On a loop that two-way hop is exactly one lap at top speed wherever the two contacts lie (zero if they coincide), so a robot can fill the wait near its own speed |

**Cohen and Kapchits 2009** `CohenKapchits2009`, conference version `CohenKapchits2007` [abstract, excerpts]. Wake-up times that minimise the total energy of a sensor network while the end-to-end delay stays below a given limit, with a proof of optimality; how often a sensor wakes depends on its place in the routes. So our question, the least cost for a given largest delay, was already asked there. `AndrewsEtAl2010` [abstract, excerpts] trade energy against delay on network links that can be switched off, with delay at most 2T + (number of links) on a line, T being a free parameter.

*What differs from this whole group* (for Cohen and Kapchits, as far as we could read) is the physics, neither the form of the law nor which quantity is given and which is optimised. A sensor saves by sleeping. A robot carries news only by moving, always moves, and pays for the difference between its actual and its preferred speed, whether it is too fast or too slow. S3 has to show that no motion, periodic or not, avoids that cost, and S4 has no counterpart that we know of.

## 6b. Grids of loops: who had what

| source | what it has | what it does not have |
|---|---|---|
| `Acevedo2013icuas` [part: Sections IV and V, authors' copy] | All robots turn the same way at one speed, neighbours half a lap apart. On an n × m grid news needs at most 5/4 + (n + m − 4)/2 = (n + m)/2 − 3/4 laps, Eq. (6); in a row of n at most n/2 laps, Eq. (7). They advise grids with a small larger side | opposite turns; a limit for other strategies. We found that their grid bound is the exact peak (S12) |
| `Acevedo2014jint` [part: Section 4] | The same bound; one robot turned round so that a ring of loops fits together | news on grids with other directions |
| `Caraballo2014icuas` [full] | **Opposite turns of neighbours, in strips and like a chessboard**; a robot waits for its neighbour; the first division of a 4 × 4 block takes 1.25 laps | they quote the same-turn bound for it, so no value of its own, and no comparison |
| `DiazBanez2017` [full], preprint `DiazBanez2019arxiv` [full]; conference version `DiazBanez2015icra` [not read] | The mirror condition for the phases, and that all contacts of a grid fit together. Mean broadcast time simulated: 348.71 s on 3 × 3 and 543.30 s on 5 × 3 with a lap of 300 s, so 1.16 and 1.81 laps | a formula, a bound, the same turn |
| `CaraballoEtAl2022` [part] | Mean broadcast time simulated on N × N circles for three strategies, also with fewer robots, which may move over to a neighbouring circle. By our reading of their Fig. 14 about .4 N laps when every circle has a robot, in line with a peak of N/2. They call theory for it hard and open. The closest work on the spread of news | a formula, a bound; all robots have one speed, so no deviation cost |
| `BeregEtAl2021caldam` [part], `BeregEtAl2024dam` [abstract] | With any set of lost robots on a t × t grid everybody knows its connected part after t(t−1) laps, and some sets need order t² | a sharp value for the full grid |
| `BeregEtAl2018kresilience`, `BeregEtAl2020robustness` [part] | how many robots can be lost | time |

**Gossip on grids, not read.** With point contacts, opposite turns make a schedule of calls in four repeating rounds. This is the *periodic*, *systolic* or *traffic-light* gossip of `LiestmanRichards1993edge`, `HromkovicEtAl1995`, `KortsarzPeleg1994` and, without a period, `FarleyProskurowski1980`. **We have read none of these four, and not `Caraballo2020thesis` either.** From what we saw of the abstract, Hromkovič et al. tie the number of rounds on a k × m grid to the sum k + m, and count one run from a chosen start. We need the worst start of a schedule that never ends, which can take more rounds: 8 against 6 on 4 × 4 for our pattern (from its best start it needs 2k − 2 rounds on even and 2k on odd squares). On squares k + m and our 2 max(k, m) are the same number, so this one has to be read first.

**If one of the unread sources has the schedule** with 2 max(k, m) rounds from its worst start, our claim on S12 shrinks to the limit for robots and the comparison with the same turn. It could hardly have our limit, because free call schedules do beat it: 9 rounds against 10 on 2 × 5, 7 against 8 on 4 × 4 (`checks/s12_opposite_turns.py`). A circling robot is back at the same contact only after a full lap, and that is what the limit rests on.

Less close, on paths and trees or for graphs in general: `HromkovicEtAl1994`, `LiestmanRichards1993perpetual`, `LabahnHedetniemiLaskar1994`, `Scott1997` [abstract], `LabahnRaspaud1997` [not read]. `FlamminiPerennes2005` [abstract] bounds such schedules from below by the logarithm of the number of nodes, too little to matter on grids.

**Finding the opposite turns without a leader** ([PROTOCOL.md](../online/docs/PROTOCOL.md)). Waiting for the neighbour on the opposite pattern is in Caraballo et al. 2014, turning one robot round to close a ring in Acevedo et al. 2014. Ours is the combination, robots that find directions and phases by meetings alone, and its tests. We did not find that elsewhere.

## 6c. Planning with graphs of convex sets, and limits by prices

**Graphs of convex sets for several robots.** The method of Cha and Shell rests on `MarcucciEtAl2024gcs` [abstract]: a shortest path through a graph whose vertices are convex sets, solved as one convex mixed-integer program. `TangEtAl2025stgcs` [part] and its longer version `TangEtAl2026stgcs` [part] add time as one more coordinate of the sets, as Cha and Shell do for one robot at a time, and plan several robots one after another so that they do *not* meet. In the parts we read there is nothing on meetings that repeat, on news or on preferred speeds. Our small program in [`../gcs`](../gcs) lets the path run along a row of robots instead of through time, with one vertex per pair of neighbours. We did not find this elsewhere in two short searches, which is too little to call it new.

**Whole laps, a free period and free speeds in one mixed-integer program are not new.** The programs for two-way green waves on a street with traffic lights have the same structure: a common cycle time, speeds between the lights within limits, and whole numbers of cycles. They go back to `Little1966`; the program MAXBAND, `LittleKelsonGartner1981` [both abstract], is the standard reference. There any speed within the limits is as good as another; our robots pay for leaving their preferred speed. The mixed-integer programs in `../gcs` are ordinary ones of this kind.

**Limits by prices.** The limits for rows of 11 robots in S9 put a price on every meeting, so that each robot can be looked at alone. Splitting a timetable in this way into one shortest path, or one dynamic program, per train is standard since `BrannlundEtAl1998` and `CapraraFischettiToth2002` [both abstract].

**Two known manoeuvres that we tested but do not claim** ([RESEARCH_LOG.md](RESEARCH_LOG.md)). Robots that set their clocks to the mean when they meet: averaging with neighbours is a known way to synchronise clocks, `LiRus2006` [abstract]. Robots that move over to the neighbour's loop at a contact point: `DiazBanez2017`, `BeregCaraballo2016` and `BeregEtAl2020robustness`, there to cover for a robot that is missing. We did not find it used against lost messages.

## 7. Neighbouring fields

- **Synchronised loops.** `DiazBanez2017` [full]: when can a team on closed trajectories meet at all links with one common period? `BeregCaraballo2016` [part]: robot loss. `Aragues2021` [part], `Acevedo2013icuas` [part] and `Acevedo2013iros` [abstract] absorb different speeds by resizing regions; we absorb them in time. `SchererSchoelligRinner2022` [abstract] designs the tours; ours are given. More in Section 6b.
- **Periodic team meetings.** `KantarosZavlanos2017` [abstract], `KantarosGuoZavlanos2019`, `KhodayiMehr2019` [part], `GuoZavlanos2017`, `HollingerSingh2012` [record]. Khodayi-mehr et al. show a worst delay of (period − 1) × longest path, in epochs (Prop. III.2); waves avoid the multiplication (S11).
- **Age of information.** Peak age: `CostaCodreanuEphremides2016` [abstract], after `KaulYatesGruteser2012` [record]. All pairs in static networks: `Farazi2019infocom` [part], `Farazi2019jcn`. Moving carriers: one agent on a graph `Tripathi2019` [part], one drone as relay for one pair `AbdElmagidDhillon2019` [abstract]. We found no age bound for a *chain* of moving relays that must meet.
- **Cyclic train timetables.** Periodic events with whole-number multiples of the period, `SerafiniUkovich1989` [record]; variable trip times, `KroonPeeters2003` [abstract]; symmetric timetables, which are not always optimal, `Liebchen2004symmetry` [abstract]; travel time against recovered energy, `RothEtAl2026` [abstract]. Our timetable is a small periodic timetable in this sense, and computing trade-off curves is routine there. Not found: a closed-form law, a lower bound over aperiodic motion, or vehicles that must keep circulating near a preferred speed.
- **Robotic cells and conveyors.** `DawandeEtAl2005` [record, secondary] surveys cyclic schedules for robots serving machines; cycles that produce several parts are compared with one-part cycles, as we compare K > 1 with K = 1. The aim there is throughput.
- **Patrol "latency".** In `AfshaniEtAl2020` [abstract], `CzyzowiczEtAl2011` and `DumitrescuGhoshToth2014` [part] it means time between visits, not age of relayed news. `ColemanEtAl2021` [abstract]: robots of different speeds hand over one message once.
- **Traffic lights and ferries.** `MorganLittle1964`, `Little1966` [abstract]: two-way green waves by offsets under one shared period (Section 6c). `ZhaoAmmarZegura2005` [record], `Hayashi2015` [abstract]: message ferries on crossing routes. `Jacquet2009` [abstract]: speed of information among randomly moving nodes. Circling to lose time is everyday practice in aviation.
- **Background.** `YuSaldanaShishikaHsieh2022`, `Susca2014`, `SmithSchwagerRus2012` [abstract].
- **2023 to 2026, no overlap with the claims.** `RibeiroDaSilva2024`, `Schack2023`; Liu et al., "Time-Aggregated Connectivity Maintenance for Multi-Robot Networks", RSS 2026 (robots may part for a while if information can still flow within a time window) [abstract].

## 8. What was searched, and what was not read

**Not read in full, and able to change what may be called new:**
- `YuHsieh2020` (closed access);
- `CohenKapchits2009` and its conference version `CohenKapchits2007` (no open copy found that we could reach);
- for S12: `LiestmanRichards1993edge`, `HromkovicEtAl1995`, `KortsarzPeleg1994`, `FarleyProskurowski1980`, `Caraballo2020thesis` (they need a library).

**Also credited above without a full reading:** `GuhaBasuChauGibbens2011` (journal version of a paper we did read); `Keshavarzian2006`; `KingstonBeardHolt2008` (its result is taken from Pasqualetti et al.); `DiazBanez2015icra`; `LabahnRaspaud1997`; and every source marked [part], [abstract] or [record].

**Searched:** web, arXiv and Semantic Scholar, for rendezvous of circulating robots, optimal common speed, lower bounds on speed deviation, equal speeds with contact width, exact lap rates, bounds on trees, age of information with moving relays, ferries, train timetables, robotic cells, patrol latency and wake-up scheduling. Also the papers citing Yu and Hsieh 2020, Yu et al. 2019, Pasqualetti et al., Scherer and Rinner 2020, Lu et al. 2005 and Keshavarzian et al. 2006. For S12: turning directions of synchronised robots, broadcast time on grids of circles, periodic gossip, and the later papers of the groups in Section 6b. For Section 6c and for who drives where: two or three short searches on each topic. A second, independent search for a paper that already has the main results found none.
*Weak spot:* age of information and ferries were covered by web and arXiv search only.

**The entries of [refs.bib](refs.bib).** Those with a DOI were compared with the database record of that DOI, where the record has the data; the others with arXiv. The exceptions are `AndrewsEtAl2010`, `FlamminiPerennes2005`, `Caraballo2020thesis` and `FarleyProskurowski1980`; their notes say what is uncertain. `LittleKelsonGartner1981` has no DOI; its data come from search listings of the publisher and of a university. `ChaShell2026` is given without pages and DOI, because neither could be confirmed.
