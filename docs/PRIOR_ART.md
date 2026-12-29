# Prior Art and Attribution

This document details what our work builds upon, what appears to be new, and how thoroughly each reference was inspected.

**Reading guide.** Section 1 gives an executive summary. Section 4 maps each statement in [`STATEMENTS.md`](STATEMENTS.md) to the closest prior work. Sections 2, 3, 5, 6, 6b, and 6c examine the key references in detail, and Section 8 lists every source we could not read in full and explains which ones could affect our novelty claims. Corrections are very welcome.

Citation keys such as `ChaShell2026` correspond to entries in [`refs.bib`](refs.bib). Each source is tagged with how thoroughly it was read: **[full]**, **[part]**, **[abstract]** (abstract, search excerpts, and citing-paper summaries), or **[record]** (bibliographic metadata and mentions only). Throughout, $W$ is the common top speed, $P = 1/W$ is one lap at top speed, $S^*$ is the theoretical minimum peak staleness, $K$ laps is the wave period, and the allowed peak staleness is $S^* + (K - 1)P$.

## 1. Executive Summary

**Most building blocks come from prior work.** Seven core foundations underpin this project:

1. **Problem formulation and metrics:** Yu and Hsieh (2020); Cha and Shell (2026).
2. **Single-lap relay waves and latency:** Kingston et al. (2008); Pasqualetti et al. (2012); and for same-direction loops, the $n/2$-lap chain bound of Acevedo et al. (2013).
3. **Inward relay waves on trees of loops:** Scherer and Rinner (2020).
4. **Counter-propagating wave pairs for duty-cycled sensors:** Lu et al. (2005) on trees and Keshavarzian et al. (2006), including the additive delay bound $\text{path length} + c \cdot \text{period}$ (Lu et al., 2005), a matching lower bound across all schedules (Guha et al., 2010), and minimum-energy scheduling under a delay cap (Cohen and Kapchits, 2009).
5. **Multi-lap integer meeting ratios ($m_i\text{–}m_j$ schemes):** Yu et al. (2019).
6. **Alternating travel directions and mirror phases on grids:** Caraballo et al. (2014); Díaz-Báñez et al. (2017).
7. **The same-direction grid patrol rule and its upper bound:** Acevedo et al. (2013).

**Item 4 represents our largest conceptual debt.** In duty-cycled sensor networks, paired opposite waves, additive delay bounds, and a $1/\varepsilon$ cost-versus-slack law were already known — and a size-independent total cost along a line follows immediately from those results (Section 6).

**What appears to be new (to our knowledge).** We found no prior work that bounds the speed-deviation cost of achieving a target staleness for continuously circulating robots, proves a single common speed optimal in the tight-staleness regime, or establishes the exact peak staleness and universal lower bound for alternating turns on grids. Our contribution is the physical and mathematical law for robots that cannot pause: how to realize express waves with whole-lap waiting intervals, what they cost in deviation from preferred speeds, and what no motion strategy can avoid. Because a literature search cannot prove non-existence, every novelty statement below is implicitly qualified by *"to our knowledge."*

**Seven potentially overlapping sources could not be read in full:** Yu and Hsieh (2020), Cohen and Kapchits (2009), and five grid-gossip/patrol references (Section 8). Everything said about them — and any claimed distinction from them — is therefore provisional.

## 2. Yu, Hsieh, Wei, and Tanner (2019)

`YuHsiehWeiTanner2019` **[full, including appendix]**. Autonomous drifters patrol tangent circles, communicating only inside rendezvous zones around each tangency point and updating their speeds only upon meeting.

| Location | Result |
|---|---|
| Lemmas 3.1–3.3, Thm 3.4 & corollaries | Characterizes when two periodic neighbours meet: always if their period ratio is irrational (aperiodically, possibly with long gaps); if rational, either within a bounded time or never (with an exact condition for never). Sufficient dwell-time overlap guarantees rendezvous. |
| §4.1, Def. 1 | Introduces **$m_i\text{–}m_j$ schemes**, where neighbours meet every $m_i$ laps of one robot and $m_j$ laps of the other. The implemented controller covers the $1\text{–}1$ case (averaging speeds). |
| Thm 4.1 | Under pairwise speed averaging on a connected graph with no "never" pairs, **all speeds converge to the mean of initial speeds** (no convergence rate given). |
| Lemma 5.1, Thm 5.2 | Under bounded speed disturbances $\eta$, an $m_i\text{–}m_j$ scheme is preserved iff $\eta$ stays below a threshold scaling as $1/m_i$. |
| Lemmas 5.3–5.4, Thms 5.5–5.7 | Conditions under which a disturbed pair still achieves *some* rendezvous scheme, including Gaussian noise bounds. |

**What is not covered.** All bounds are pairwise (time until one pair meets again). There is no multi-hop staleness bound, no speed-deviation objective, no lower bound over general strategies, and no cross-network ordering of meetings (hence no wave schedule). Team-level analysis stops at convergence to a single shared frequency.

**Two takeaways.** First, Theorem 5.2 shows that long multi-lap intervals become fragile without active phase correction — consistent with our finding that speed-noise tolerance is not an advantage of waves. Second, while Cha and Shell cite this paper alongside Yu and Hsieh (2020) for bounded-time network-wide propagation, the 2019 paper itself proves only frequency convergence and pairwise rendezvous bounds.

**Our debt.** Allowing neighbouring robots to complete different integer numbers of laps between meetings is the exact mechanism we use to absorb waiting time between waves. Precursors: `WeiLiTanner2018` **[abstract]** (pair and chain, single commitment), `WeiYuTannerHsieh2019` **[abstract]** (averaging rule), `WeiTannerYuHsieh2019` **[abstract]**, and `Zavlanos2010` **[record]** (robots wait at rendezvous points).

## 3. Yu and Hsieh (RA-L 2020)

`YuHsieh2020` **[abstract and citing papers only]**. **Full text was unavailable** (closed access with no open copy located).

- *Abstract:* Robots patrol closed perimeters, synchronize speeds with neighbours, exchange information between any pair in finite time, establish *"bounds on the time needed to propagate information throughout the network,"* and validate in simulation.
- *Cha and Shell (2026)* cite this paper as the origin of average-consensus (meeting pairs average their frequencies) with pre-specified rendezvous regions and bounded-window propagation.
- *Shen, Yu, and Hsieh (2022)* (`ShenYuHsieh2022`) note that links recur periodically *"via a sequence of synchronizations"* and that the 2020 paper introduced an event-triggered time-flow graph limited to one-to-one encounters.
- *arXiv:2212.09808 (2022)* notes that information traverses time-ordered link paths and that motion uncertainty reordering links can cause severe delays.

*Inference (unconfirmed):* The propagation bound appears to be an upper bound for a synchronized periodic network; nothing in the excerpts mentions a deviation penalty, lower bounds across arbitrary strategies, or persistent heterogeneous speeds.

**What could change our claims:** A trade-off bound against synchronization cost, a multi-lap schedule designed to order relays, or a strategy-independent lower bound.

**Our debt.** The patrolling-perimeters setting and the core question of network-wide information propagation speed.

## 4. Statement-by-Statement Comparison

Conditions are abbreviated below; see [`STATEMENTS.md`](STATEMENTS.md) for full details. Every claim in the rightmost column is understood *"to our knowledge."*

| Statement | Closest prior work | What remains ours |
|---|---|---|
| **S1** Minimum staleness (any strategy) | Acevedo et al. (2013), Eq. (7): $n/2$ laps on a row of $n$ same-turn loops (= our $S^*$). Pasqualetti et al.: segment-patrol latency. Scherer & Rinner: fastest relay path as lower bound. Peak age = delay + update gap (`CostaCodreanuEphremides2016`). | Extension to all-pairs peak staleness on arbitrary trees of loops under arbitrary motion strategies (not the first bound of this flavour). |
| **S2** Express-wave timetable | Foundations 2–5. Lu et al. (Thm 5) construct the same two-wave tree schedule with an additive delay bound; Guha et al. build line green waves. | Realizing the schedule without stopping: inter-wave waits equal whole laps, allowing each robot to cruise near its preferred speed. |
| **S2** Size-independent $6W/\varepsilon$ law | Lu et al.; Guha et al.; Cohen & Kapchits (for line sensor networks, size-independence follows in one step from the first two). | First such bound for continuously circulating robots (duty-cycled sensors obey an analogous law). |
| **S3** $1/K$ deviation lower bound | Guha et al. (Thm 2), inverted: duty-cycle cost $\ge c/\text{slack}$ for every sleep schedule. | First strategy-independent lower bound on *speed deviation* for a given staleness (the $1/\text{slack}$ scaling itself is not new). |
| **S4** Common-speed optimality (< 1 extra lap) | Consensus papers use equal speeds as an algorithm, not an optimality theorem. On a shared ring, equal spacing at the slowest of the $r$ fastest speeds was conjectured optimal for revisit time (`CzyzowiczEtAl2011`) and disproved (`DumitrescuGhoshToth2014`) — a different objective. Lu et al. (Thm 2) balance two relay directions on trees with one slot per period. | No earlier optimality theorem known for the staleness–deviation trade-off, including the key first step showing that sub-lap slack forces one lap per wave. |
| **S5a** Equal-speed limit with contact width | Díaz-Báñez et al.: equal speeds with radio range (no staleness bound). Pasqualetti et al.: communication range on segments. Directional balance as in Lu et al. (Thm 2). | The explicit formula (elementary, not a headline claim). |
| **S5b** Waves beating the equal-speed limit | None found. | Corner-to-corner wave schedule through contact regions. |
| **S6** Bounded concurrent sprinters | Immediate from the green-wave picture (only nodes under a wave are active). | No novelty claimed. |
| **S7** Exact long-run preferred lap rates | Rational lap ratios: Yu et al. (2019); error-diffused integer rounding is standard. | Guarantee that every robot attains its exact long-run preferred rate with bounded peak staleness. |
| **S8** General trees, convex regions, own limits | Scherer & Rinner: heterogeneous trees with one base station and waiting. Lu et al. (Thm 5): $< d + 4k$ all-pairs delay for sleeping sensors on trees. | All-pairs bound for continuously moving robots with heterogeneous speed limits. |
| **S9** Near-optimality certificates | Problem: none found. Method (Lagrangian pricing decomposing a timetable into per-agent shortest paths): `BrannlundEtAl1998`, `CapraraFischettiToth2002`. | Applying a standard decomposition to this problem; numerical certificates for listed teams only. |
| **S10** General connected graphs | `Farazi2019infocom`: all-pairs age bounds in static networks. | Point-contact lower bound and spanning-tree schedule (no constant-factor guarantee). |
| **S11** One meeting per period is slow | Lu et al. (Thm 2): single slot per $k$ gives $\ge (\text{diameter}) \cdot k/2$ delay on trees. Khodayi-mehr et al. (Prop. III.2): $(\text{period} - 1) \times \text{diameter}$ in epochs. | Explanatory transfer of Lu et al.'s argument to robots (plus inter-update gap), credited rather than claimed new. |
| **S12, S13** Alternating turns on grids | Section 6b: pattern and same-turn upper bound are known; mean broadcast times were simulated. | Exact point-contact peak $\max(k, m)/2$, matching universal lower bound, and quantitative comparison with same-direction turns. |
| **S14, S15** Chains, honeycombs, all 55 small layouts | None found (aside from longer contact duration for opposite turns in Díaz-Báñez et al.). | Straightforward calculations once the bound is in hand. |
| **S16** Guaranteed connection of max-consensus | Yu et al. (2019): pairwise meeting criterion; Cha & Shell: consensus rule. | Team-level convergence statement (pairwise core is Yu et al.'s). |
| **S17** Large grids beating common speed | Lu et al. (Thm 6): four-wave grid schedules for sensors. | Showing a single common speed is suboptimal even at minimum staleness on very large grids (hundreds of robots). |
| **S18, S18b** Fig. 9 four loops & Fig. 4 crossing loops | Reversing one robot to close a ring: Acevedo et al. (2014). Alternating pattern: S12. Loops from `ChaShell2026`. | Concrete application of a known pattern that improves max-consensus (which leaves directions free) rather than replacing it. |
| **Robot-to-loop assignment** (`STATEMENTS.md`, §2) | Linear sum assignment is classical. | Not found applied to wave staleness in three brief searches (not a proof of novelty). |
| **Single-base reporting** (`STATEMENTS.md`, §3) | Sink-directed wave: `Lu2004dmac` **[abstract]**; minimum worst-case delay to one base: Scherer & Rinner (2020). | Measured deviation savings for loop robots only (not claimed as a theorem). |

*"Synchronize the meetings, not the speeds"* is a convenient summary rather than a novelty claim: Yu et al. (2019) already introduced $m_i\text{–}m_j$ meetings. When $K = 1$, express waves reduce to a slowed common speed and are never counted as a wave victory.

## 5. Patrols: Waves on Lines and Trees

**Pasqualetti, Franchi, and Bullo (2012)** (`PasqualettiFranchiBullo2012` **[full, except complexity section]**). Robots sweep line segments of length $d_i$ at speed $\le 1$. One-way latency is at least the sum of interior segment lengths (Lemma IV.1) and is achieved alongside minimum refresh time by having robots on shorter segments wait for the relay wave (Thm IV.2). For equal segments, two-way latency is $(m - 2)d_{\max}$, credited to `KingstonBeardHolt2008` (Remark 3). Setting $d$ to half a lap gives latency plus one refresh lap $= n/2 = S^*$. *Our differences:* periods longer than one sweep, speed-deviation penalties, and no stopping or reversing mid-lap.

**Scherer and Rinner (2020)** (`SchererRinner2020delay` **[full, except hardness proofs]**). On a tree of closed tours, each robot begins its lap at the parent contact and waits only there, minimizing worst-case latency to a single base station. For equal lap times, these offsets match our inward wave, and an event-driven variant avoids a shared clock. *Our differences:* all-pairs staleness (requiring an outward wave as well), whole-lap cruising instead of waiting, and a free wave period. Their companion RA-L paper (`SchererRinner2020min` **[part]**) establishes minimum-latency relay paths as lower bounds for store-and-forward schemes and trades visit interval against latency.

## 6. Duty-Cycled Sensor Networks (Our Largest Debt)

**Keshavarzian, Lee, and Venkatraman (2006)** (`Keshavarzian2006` **[abstract, secondary]**). Paired forward and backward staggered wake-up ladders achieve low bidirectional delay. Lu et al. (below) had published up/down tree waves a year earlier. `YehPanTseng2008` and `YehPan2014` **[abstract]** extend tree ladders; `Lu2004dmac` **[abstract]** uses a unidirectional wave toward a sink (analogous to single-base reporting). Their crossed-ladder and multi-parent designs beat two simple ladders; whether a robotic analogue helps here is untested.

**Lu, Sadagopan, Krishnamachari, and Goel (2005)** (`LuEtAl2005dess` **[full, except complexity section; page numbers from authors' 12-page copy]**). Slotted time; sensors may transmit anytime but listen only in their active slots (averaging 1 in $k$); messages travel at most one hop per slot under light traffic; objective is minimum worst-case all-pairs delay.

| Location | Result |
|---|---|
| Thm 2 (p. 5) | With one active slot per period on a tree of diameter $h$, the two directions across every edge sum to at least $k$, forcing worst-case delay $\ge hk/2$. Alternating half-period slots achieve this up to rounding. |
| Thm 3 (pp. 5–6); Thm 4 (pp. 6, 11–12) | Analogous result on rings: exact optimum when $n$ is a multiple of $k$, lower bound otherwise. |
| Thm 5 (pp. 9–10) | Multiple slots on any tree: **one upward wave to the root and one downward wave every $2k$ slots**, giving delay $< d + 4k$ for all pairs at hop distance $d$, with each sensor awake $\le 1$ slot in $k$. |
| Thm 6 & §VII-C (p. 10) | Grids: four waves in $4k$ slots give delay $< d + 8k$. General graphs: $O((d + k)\log n)$ via multiple spanning trees. |

*Absent:* Lower bounds for multi-slot schedules, heterogeneous sensors, minimum energy for a given delay, or physical motion. (Guha et al., pp. 1–2, note an error in Lu et al.'s hardness proof; we do not use that section.)

**Guha, Chau, and Basu (2010)** (`GuhaChauBasu2010` **[full, except complexity and cited capacity proofs; 10-page copy]**). Same sensor model, with each node awake a fraction $p$ of slots and latency averaged over start times. Detailed calculations for trees, grids, rings, and tori are deferred to a technical report and journal version (`GuhaBasuChauGibbens2011`), neither of which we read **[abstract]**.

| Location | Result |
|---|---|
| Lemma 1 (p. 3) | Any node active a fraction $p$ of the time imposes an average wait of at least $(1 - p)/(2p)$ slots, whether periodic or not. |
| Thm 2 (p. 3) | **On any bounded-degree connected graph under any schedule**, mean latency between any pair at distance $d$ is at least $d + c/p$ (written $d + O(1/p)$). Proof uses only the first-hop wait; for small $p$, the excess scales as $\approx 1/(2p \cdot \deg)$. |
| §IV (pp. 3–4); App. II (pp. 9–10) | **Green waves:** one periodic wave per direction along every path. On a line (1 awake, $r$ asleep per wave), mean latency is $d + r/2$ at duty cycle $p = (2r + 1)/(r + 1)^2$. Extended to grids, trees, rings, and tori. |

*Absent:* Heterogeneous preferred rates, team-wide cost bounds, or continuous motion.

**How our claims compare against Lu et al. and Guha et al.:**

| Our result | Theirs | What remains ours |
|---|---|---|
| (a) Peak $S^* + (K - 1)P$ with one wave each way per $K$ laps | Pattern and $\text{path} + c \cdot \text{period}$ all-pairs delay: Lu et al. (Thm 5), Guha et al. (§IV). On a line, max green-wave wait is $\text{period} - 1$ slot, analogous to our $(K - 1)$ extra laps. | Sharp *peak staleness* for circulating robots with arbitrary contact phases under speed limits (a sensor wakes at will; a robot must physically meet its neighbour). |
| …at total deviation $\le 6W/\varepsilon$ for any $n$ | Immediate corollary (our calculation): setting $4k = \varepsilon d$ in Lu et al. Thm 5 makes summed duty cycles along a line $\approx 4/\varepsilon$, independent of $n$. | Analogous size-independent bound for speed deviation. |
| (b) Deviation $\ge (1/K)\sum_{\text{inner}}(W - w_i)$ | Scaling $\text{cost} \ge c/\text{slack}$ across all schedules: Guha et al. Thm 2 inverted (summing along a path follows easily). | The deviation metric and sharp constant (tight for some teams), handling robots that can spend slack by relaying slower rather than less often and that carry heterogeneous prices. |
| (c) Common speed optimal below 1 extra lap | Absent (closest is Lu et al. Thm 2, sharing the bidirectional balance step). | The theorem itself and its key step showing that sub-lap slack forces one lap per wave. |
| (d) Whole-lap inter-wave waits | Absent (stationary sensors), though inter-wave gaps also grow by one round-trip hop per node in their schedules. | On a loop, a round-trip hop at top speed is always exactly one full lap regardless of contact phases (or zero if coincident), enabling whole-lap cruising near preferred speed. |

**Cohen and Kapchits (2009)** (`CohenKapchits2009`; conference version `CohenKapchits2007` **[abstract, excerpts]**). Optimizes sensor wake-up frequencies to minimize total network energy subject to an end-to-end delay cap, with an optimality proof where each sensor's wake frequency depends on its routing position. Thus, the core optimization question (least total cost for a given delay cap) was already posed there. `AndrewsEtAl2010` **[abstract, excerpts]** similarly trade energy against delay on power-gated links (delay $\le 2T + \text{links}$ on a line).

*Key physical distinction:* Across this sensor literature (for Cohen and Kapchits, insofar as accessible), the scaling law and optimization objective match ours, but the physics differs. Sensors save energy by sleeping; robots must keep moving continuously to patrol and carry updates, paying $|\text{speed} - \text{preferred speed}|$ whether faster or slower. S3 must rule out arbitrary (even aperiodic) speed profiles, and S4 has no counterpart known to us.

## 6b. Grids of Loops: Attribution

| Source | What it establishes | What it lacks |
|---|---|---|
| `Acevedo2013icuas` **[part: §§IV–V, authors' copy]** | Same-direction turns at one speed, neighbours half a lap apart: on an $n \times m$ grid, broadcast takes $\le 5/4 + (n + m - 4)/2 = (n + m)/2 - 3/4$ laps (Eq. 6), and $\le n/2$ on a row (Eq. 7). Recommends minimizing the larger grid dimension. | Alternating turns; universal lower bounds. Showing Eq. (6) is the exact peak is ours (S12). |
| `Acevedo2014jint` **[part: §4]** | Same bound; reverses one robot to close a ring of loops. | Alternating grid patterns. |
| `Caraballo2014icuas` **[full]** | **Alternating neighbour directions (strips and chessboard)** with robots waiting for partners; notes the first split of a $4 \times 4$ block takes 1.25 laps. | Quotes the same-turn upper bound rather than deriving an alternating-turn formula or comparison. |
| `DiazBanez2017` **[full]**, `DiazBanez2019arxiv` **[full]** (`DiazBanez2015icra` **[not read]**) | Mirror phase condition and global grid compatibility. Simulates mean broadcast time: 348.71 s on $3 \times 3$ and 543.30 s on $5 \times 3$ (300 s lap $\Rightarrow$ 1.16 and 1.81 laps). | Closed-form staleness formula, lower bound, or same-turn comparison. |
| `CaraballoEtAl2022` **[part]** | Simulates mean broadcast time on $N \times N$ circles across three strategies (including sparse teams that transfer between loops). Reading their Fig. 14 gives $\approx 0.4N$ laps at full occupancy (consistent with a $N/2$ peak); notes theory remains hard and open. Closest prior work on propagation speed. | Closed-form formula or bound; single shared speed (no deviation objective). |
| `BeregEtAl2021caldam` **[part]**, `BeregEtAl2024dam` **[abstract]** | Under arbitrary robot failures on a $t \times t$ grid, connected components synchronize within $t(t - 1)$ laps, and some failure patterns require $\Omega(t^2)$. | Exact staleness for the intact grid. |
| `BeregEtAl2018kresilience`, `BeregEtAl2020robustness` **[part]** | Resilience to robot loss (count of failures). | Propagation time bounds. |

**Periodic gossip on grids (unread).** Under point contacts, alternating turns induce a 4-round periodic calling schedule — an instance of *periodic*, *systolic*, or *traffic-light* gossip studied by `LiestmanRichards1993edge`, `HromkovicEtAl1995`, `KortsarzPeleg1994`, and (aperiodically) `FarleyProskurowski1980`. **We could not read any of these four papers, nor `Caraballo2020thesis`.** From its abstract, Hromkovič et al. link grid gossip rounds to $k + m$ for a single run from a chosen start. Our metric instead requires the *worst* start of a perpetual schedule (8 rounds vs. 6 on $4 \times 4$; from its best start our pattern takes $2k - 2$ rounds on even squares and $2k$ on odd squares). Because $k + m = 2\max(k, m)$ on squares, Hromkovič et al. should be checked first.

**Impact if an unread paper contains the schedule:** If one of those sources already gives a $2\max(k, m)$-round perpetual schedule, our S12 contribution narrows to the lower bound for circulating robots and the comparison against same-turn patrols. Those papers are unlikely to match our lower bound, because unconstrained call schedules beat it (9 rounds vs. 10 on $2 \times 5$; 7 vs. 8 on $4 \times 4$, verified in `checks/s12_opposite_turns.py`); our bound relies specifically on a robot needing a full lap to revisit a contact.

More distantly related gossip literature: `HromkovicEtAl1994`, `LiestmanRichards1993perpetual`, `LabahnHedetniemiLaskar1994`, `Scott1997` **[abstract]**, `LabahnRaspaud1997` **[not read]**, and `FlamminiPerennes2005` **[abstract]** (logarithmic lower bound, too loose for grids).

**Decentralized discovery of alternating turns** ([`PROTOCOL.md`](../online/docs/PROTOCOL.md)). Waiting for a neighbour under opposite turns appears in Caraballo et al. (2014), and reversing a robot to close a ring in Acevedo et al. (2014). Combining these so a grid autonomously discovers both directions and mirror phases through local meetings — and testing its limits — was not found elsewhere.

## 6c. Graphs of Convex Sets and Lagrangian Pricing Bounds

**Multi-robot GCS planning.** Cha and Shell build on `MarcucciEtAl2024gcs` **[abstract]** (shortest paths through Graphs of Convex Sets via convex mixed-integer programming). `TangEtAl2025stgcs` **[part]** and `TangEtAl2026stgcs` **[part]** add time as a coordinate and plan robots sequentially to *avoid* collisions; the sections we read do not treat repeated rendezvous, information staleness, or preferred speeds. Our prototype in [`gcs/`](../gcs) instead routes the GCS path *spatially along a chain of robots* (one vertex per adjacent pair). Two brief searches found no exact precedent, which is not enough to claim novelty.

**Free-period whole-lap MIPs are classical.** Two-way arterial traffic-signal synchronization ("green waves") shares the exact same MIP structure — shared cycle time, bounded link speeds, and integer cycle counts — dating back to `Little1966` and `LittleKelsonGartner1981` (MAXBAND) **[both abstract]**. Unlike traffic signals, where any speed in bounds is equally acceptable, our robots incur a deviation penalty. Our MIPs in [`gcs/`](../gcs) are standard formulations of this family.

**Lagrangian pricing bounds.** Our S9 lower bounds for 11-robot chains price each meeting so the team problem decomposes into independent single-robot shortest paths (dynamic programs) — a standard railway-timetabling technique since `BrannlundEtAl1998` and `CapraraFischettiToth2002` **[both abstract]**.

**Known manoeuvres tested but not claimed** ([`RESEARCH_LOG.md`](RESEARCH_LOG.md)). Pairwise clock averaging upon rendezvous is standard (`LiRus2006` **[abstract]**). Swapping onto a neighbour's loop at contact points appears in `DiazBanez2017`, `BeregCaraballo2016`, and `BeregEtAl2020robustness` for fault recovery (we did not find it used for packet-loss mitigation).

## 7. Related Fields

- **Synchronized patrolling loops:** `DiazBanez2017` **[full]** (conditions for global single-period rendezvous); `BeregCaraballo2016` **[part]** (robot failures); `Aragues2021` **[part]**, `Acevedo2013icuas` **[part]**, and `Acevedo2013iros` **[abstract]** (absorbing speed heterogeneity by resizing spatial partitions rather than adjusting timing); `SchererSchoelligRinner2022` **[abstract]** (designing tours rather than taking loops as fixed). See also Section 6b.
- **Periodic team rendezvous:** `KantarosZavlanos2017` **[abstract]**, `KantarosGuoZavlanos2019`, `KhodayiMehr2019` **[part]**, `GuoZavlanos2017`, `HollingerSingh2012` **[record]**. Khodayi-mehr et al. obtain worst-case delay $(\text{period} - 1) \times \text{diameter}$ in epochs (Prop. III.2); express waves eliminate that product (S11).
- **Age of Information (AoI):** Peak AoI (`CostaCodreanuEphremides2016` **[abstract]**, building on `KaulYatesGruteser2012` **[record]**); all-pairs static networks (`Farazi2019infocom` **[part]**, `Farazi2019jcn`); single mobile carrier (`Tripathi2019` **[part]`, `AbdElmagidDhillon2019` **[abstract]**). We found no AoI bound for a *chain* of continuously moving relays that must rendezvous.
- **Cyclic railway timetabling:** Periodic Event Scheduling (`SerafiniUkovich1989` **[record]**), variable trip times (`KroonPeeters2003` **[abstract]**), suboptimality of symmetric timetables (`Liebchen2004symmetry` **[abstract]**), travel-time vs. energy trade-offs (`RothEtAl2026` **[abstract]**). Our timetables fit this framework and numerical Pareto frontiers are routine there; we did not find a closed-form scaling law, an aperiodic lower bound, or continuous circulation near preferred speeds.
- **Robotic cells and conveyors:** `DawandeEtAl2005` **[record, secondary]** survey multi-part vs. one-part cyclic schedules (analogous to $K > 1$ vs. $K = 1$), optimizing throughput.
- **Patrol "latency":** In `AfshaniEtAl2020` **[abstract]**, `CzyzowiczEtAl2011`, and `DumitrescuGhoshToth2014` **[part]**, latency refers to revisit idleness rather than information age. `ColemanEtAl2021` **[abstract]** study one-shot message handoff by heterogeneous-speed robots.
- **Traffic waves, message ferries, and aviation:** Two-way green waves (`MorganLittle1964`, `Little1966` **[abstract]**, §6c); crossing-route message ferries (`ZhaoAmmarZegura2005` **[record]**, `Hayashi2015` **[abstract]**); information speed in mobile ad-hoc networks (`Jacquet2009` **[abstract]**). Holding patterns (circling to absorb excess time) are routine in aviation.
- **Background:** `YuSaldanaShishikaHsieh2022`, `Susca2014`, `SmithSchwagerRus2012` **[abstract]**.
- **Recent work (2023–2026, no overlap found):** `RibeiroDaSilva2024`; `Schack2023`; Liu et al., *"Time-Aggregated Connectivity Maintenance for Multi-Robot Networks"* (RSS 2026, **[abstract]** — permits temporary disconnection while maintaining bounded-window information flow).

## 8. What Was Searched — and What Could Not Be Read

**Seven unread sources that could affect novelty claims:**
- `YuHsieh2020` (closed access);
- `CohenKapchits2009` and its conference version `CohenKapchits2007` (no accessible open copy found);
- For S12: `LiestmanRichards1993edge`, `HromkovicEtAl1995`, `KortsarzPeleg1994`, `FarleyProskurowski1980`, and `Caraballo2020thesis` (require library access).

**Additional references cited without a full reading:** `GuhaBasuChauGibbens2011` (journal version of a conference paper we did read), `Keshavarzian2006`, `KingstonBeardHolt2008` (result taken via Pasqualetti et al.), `DiazBanez2015icra`, `LabahnRaspaud1997`, and every source tagged **[part]**, **[abstract]**, or **[record]**.

**Search coverage:** We searched the web, arXiv, and Semantic Scholar across cyclic multi-robot rendezvous, common-speed optimality, speed-deviation lower bounds, equal speeds with finite contact width, exact lap rates, tree bounds, mobile-relay AoI, message ferries, cyclic train timetables, robotic cells, patrol latency, and duty-cycled wake-up scheduling, plus forward citations of Yu & Hsieh (2020), Yu et al. (2019), Pasqualetti et al., Scherer & Rinner (2020), Lu et al. (2005), and Keshavarzian et al. (2006). For S12, we searched opposite-direction patrols, grid broadcast times, periodic gossip, and subsequent work by the groups in Section 6b. For Section 6c and robot-to-loop assignment, we ran two to three brief searches each. A second independent check specifically looking for papers containing our headline results found none. *Known gap:* AoI and message ferries were searched via web and arXiv only.

**Bibliographic verification of [`refs.bib`](refs.bib):** Entries with DOIs were verified against DOI registry metadata where available, and others against arXiv. Exceptions with noted uncertainties: `AndrewsEtAl2010`, `FlamminiPerennes2005`, `Caraballo2020thesis`, and `FarleyProskurowski1980`. `LittleKelsonGartner1981` lacks a DOI and was verified from publisher and university listings. `ChaShell2026` omits page numbers and a DOI because neither could be confirmed yet.
