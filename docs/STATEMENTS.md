# Statements and Proofs

This document collects every formal claim in the repository together with its exact hypotheses, verification status, proof, and stress-testing script. It accompanies [`which-way-round.pdf`](../which-way-round.pdf), a companion to J. Cha and D. A. Shell, *"Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets"* (IROS 2026; referred to below as *the IROS paper*).

**How to use this reference.** Locate a claim in the summary table below, follow its link to inspect the exact hypotheses and limits, and click **Proof** to expand the complete derivation. Each claim has a corresponding verification script under [`../checks`](../checks) (see Section 4). Please cite directly from here, as abbreviated summaries elsewhere may omit technical hypotheses. For detailed literature attribution, see [`PRIOR_ART.md`](PRIOR_ART.md); every novelty claim is understood *"to our knowledge."*

**Verification tags.**
- *Proved:* Full mathematical proof is provided below.
- *Computed:* Exact calculation for the listed cases or parameters, with no general proof beyond them.
- *Certified numerically:* A floating-point numerical certificate backed by a written validity proof below and confirmed by an independently written second program.
- *Measured:* Empirical simulation or heuristic search across random teams.
- *Conjecture:* Supported by evidence, not proved.
*(Experiments whose scripts are omitted from the repository are catalogued at the end of Section 4.)*

**Review disclosure.** Statements, proofs, and scripts were produced with AI assistance. Automated reviewers re-derived the proofs and built independent checks — except S1, S8, S10, and S11 (checked without re-deriving every algebraic term) and the final corrections to S1–S11 (tested computationally, not re-reviewed). **No human referee has reviewed this file yet.**

## Summary

**Conventions:** A *lap* (as a unit of time) means one revolution at top speed $W$. A *chain* (called a *row* in the paper) assumes equal top speeds and, unless a radio range is stated, point contacts spaced half a lap apart. *Peak staleness* is the worst-case age of the oldest update any robot holds about any other; *deviation* is $\sum_i |\text{speed}_i - w_i|$ averaged over time (exact definitions in Section 0). $K$ is the wave period in laps.

| ID | Statement (with primary hypothesis) | Status | Script in `checks/` |
|---|---|---|---|
| | **Chains and Trees** | | |
| [S1](#s1-least-staleness-any-strategy) | On a tree of loops, no strategy achieves peak staleness below $S^*$ (slowest minimum-time relay plus one lap). On a chain of $n$ robots, $S^* = n/2$ laps. | Proved | `s1_floor.py` |
| [S2](#s2-the-timetable-common-sprint-speed-point-contacts-at-any-phases-any-tree) | Closed-form express-wave timetable with peak $\le S^* + K - 1$ laps on a chain (deviation $\le 3W/K$ per robot) and $\le S^* + K$ laps on a tree from its best hub ($\le 4W/K$). Point contacts, shared top speed. | Proved | `s2_s6_timetable.py` |
| [S3](#s3-least-deviation-for-a-given-staleness-any-strategy) | On a chain, every strategy with peak $S^* + K - 1$ laps incurs deviation $\ge (1/K)\sum_{\text{inner}}(W - w_i)$, provided $K \le \frac{1}{2}\sum_{\text{inner}}(1 - w_i/W)$. Point contacts. | Proved | `s3_s4_deviation.py` |
| [S4](#s4-less-than-one-lap-above-the-minimum-one-common-speed-is-optimal) | Below one extra lap above $S^*$, a single constant common speed is globally optimal across all strategies. Chains and single tree routes with point contacts; false on large grids. | Proved | `s3_s4_deviation.py` |
| [S5](#s5-contact-regions-limit-of-equal-speeds-and-waves-that-pass-it) | With finite contact regions: (a) peak lower bound for equal-speed chains; (b) corner-to-corner waves beating it on long chains. | Proved; tables measured | `s5_regions.py`, `circle_world.py` |
| [S6](#s6-few-robots-sprint-at-once) | At most $\lceil(n - 2)/K\rceil$ interior chain robots carry a wave simultaneously (S2 timetable with end hub). | Proved | `s2_s6_timetable.py` |
| [S7](#s7-every-robot-at-exactly-its-preferred-long-run-lap-rate) | Every robot can match its exact preferred long-run lap rate once $K$ accommodates the smallest $w_i - w_{\min,i}$ gap. Point contacts, shared top speed. | Proved; cost measured | `s7_exact_rates.py` |
| [S8](#s8-any-tree-any-convex-regions-every-robot-its-own-limits) | Timetable for arbitrary trees, convex contact regions, and heterogeneous speed limits ($w_{\min} \le w_{\max}/2$), with peak $\le S^* + 8\sqrt{MS^*} + 28M$ ($M = \max P_i$). | Proved (crude constants) | `s8_any_limits.py` |
| [S9](#s9-how-close-to-optimal-are-the-timetables-found) | Optimality gaps for listed point-contact chains. For 11 robots, strategy-independent numerical lower bounds show our plans capture $\ge 72\%$ of the maximum possible saving (median). | Certified numerically | `s9_certificate.py`, `s9_limits.py` |
| [S10](#s10-general-connected-graphs) | General connected graphs: (a) strategy-independent point-contact lower bound; (b) spanning-tree wave schedule (no constant-factor guarantee). | (a) & bound in (b) proved; quality measured | `s10_s11_graphs.py`, `relay_trees.py` |
| [S11](#s11-every-contact-once-per-period-is-slow) | Any chain using each contact exactly once per period $G$ has peak staleness $\ge nG/2$. | Proved | `s10_s11_graphs.py` |
| | **Travel Directions** | | |
| [S12](#s12-square-grids-let-neighbours-turn-opposite-ways-point-contacts) | On a $k \times m$ square grid of equal circles (point contacts, continuous motion), alternating mirror-image turns at top speed achieves peak $\max(k, m)/2$ laps, and no strategy beats it. The published same-turn rule yields $(k + m)/2 - 3/4$ ($k, m \ge 2$). | Proved | `s12_opposite_turns.py` |
| [S13](#s13-square-grids-with-a-radio-range) | Square grids with finite radio range: (a) exact alternating-turn peak; (b) strategy-independent lower bound (with a gap); (c) near-optimality when every pair meets once per lap; (d) beaten by waves above $\sim 410 \times 410$. | (a–c) proved; (d) computed | `s13_radio_range.py`, `opposite_turns.py` |
| [S14](#s14-one-common-speed-in-a-row-turn-the-two-end-robots-round) | On a chain at one common speed, only the two end robots matter: reversing them saves 0.115 laps (gap 0.02, range 0.25) regardless of chain length. | Proved | `s14_end_robots.py` |
| [S15](#s15-where-turning-opposite-ways-does-not-help) | Topologies where opposite turns fail: (a) honeycombs, (b) trees, (c) irregular maps; (d) exact optimum across all 55 layouts of 2–6 circles (point contacts in a, b, d). | (a) computed; (b, d) proved; (c) measured | `s15_other_layouts.py`, `s15_small_layouts.py` |
| [S16](#s16-when-published-max-consensus-surely-connects-the-team) | Published max-consensus is guaranteed to connect eventually given zero disturbances, a unique fastest preferred speed, and no excluded small rational speed ratios. | Proved | `s16_max_consensus.py` |
| [S17](#s17-large-square-grids-one-common-speed-is-not-the-cheapest-way-to-the-freshest-news) | On large grids, non-uniform timetables match the alternating-turn peak at lower deviation: 7% and 15% less on $15 \times 15$ and $21 \times 21$ (radio range); $0.90\times$ on $41 \times 41$ (point contacts). | (a) measured; (b) computed | `s17_large_grids.py` |
| [S18](#s18-the-four-loops-of-fig-9-of-the-iros-paper) | Four loops fitted to Fig. 9 of the IROS paper (0.30 m range): reversing two opposite robots drops mean staleness $1.03 \to 0.55$ laps and peak $1.18 \to 0.85$ at identical speeds with coordinated phases. | Computed; measured in Robotarium simulator (not hardware) | `s18_four_loops.py`, [`four_loops.py`](../robotarium/four_loops.py) |
| [S18b](#s18b-the-two-crossing-loops-of-fig-4-of-the-iros-paper) | Two crossing loops of Fig. 4: reversing one robot drops peak $0.90 \to 0.64$ laps and mean $0.40 \to 0.22$ with coordinated phases (not a universal rule for crossing loops). | Same as S18 | `s18_four_loops.py`, [`two_loops.py`](../robotarium/two_loops.py) |
| | **Eleven Robots (IROS Team Size)** | | |
| [Section 2](#2-what-may-be-said-about-11-robots-the-size-of-the-iros-paper) | 11-robot chain with radio range and margins (1% lap, 2% range): waves beat the best equally stale common speed in 68, 75, and 79 of 80 random teams at 20%, 25%, and 30% extra staleness. | Measured | `paper_setting_planner.py` |

---

## 0. Model and Definitions

Each robot $i$ patrols a fixed closed loop strictly forward (with minimum speed $> 0$, as in the IROS paper). Phase is measured in laps, speed in laps per unit time, with allowed interval $[w_{\min,i}, w_{\max,i}]$, preferred speed $w_i$, and minimum lap duration $P_i = 1/w_{\max,i}$. Two robots exchange all known information bidirectionally and instantaneously whenever their phase pair lies inside their rendezvous region.

- **Peak staleness:** Steady-state supremum of the IROS paper's $\max_{i \ne j}(t - I_{ij}(t))$. **Mean staleness:** its long-run time average.
- **Team deviation:** Long-run time average of $\sum_i |\text{speed}_i(t) - w_i|$. (The IROS paper measures deviation from initial speed at $t = 0$; the two coincide when robots begin at $w_i$.)
- **Point contact:** A rendezvous region consisting of a single phase pair. **Contact arc:** The segment of a robot's loop from which it can communicate with a given neighbour.
- **Common speed:** All robots travelling at one constant shared speed with optimized fixed phases. **Ideal max-consensus** sets this common speed to $\max_i w_i$; **slowed max-consensus** uses a lower common speed.
- **Standard chain:** $n \ge 3$ robots in a line (called a *row* in the paper), point contacts spaced half a lap apart on every interior robot, shared top speed $W$ with $w_i \le W$, $P = 1/W$, and $S^* = nP/2$. *Interior* (*inner*) robots exclude the two ends.
- **Standing assumptions** (unless stated otherwise): exact timing, no robot failures, unlimited acceleration, a shared clock, and centralized knowledge of the topology. Start-up, noise, and faults are evaluated by simulation in [`../online`](../online).

**What comes from prior art:** The $n/2$ value and single-lap waves (Kingston, Beard, & Holt; Pasqualetti, Franchi, & Bullo; Acevedo et al., 2013), inward tree waves (Scherer & Rinner), counter-propagating wave pairs and $\text{path} + c\cdot\text{period}$ delay bounds for sleeping sensors (Lu et al.; Keshavarzian et al.; Guha et al.), unequal integer lap counts (Yu et al., 2019), and alternating mirror turns on grids (Caraballo et al.; Díaz-Báñez et al.). See [`PRIOR_ART.md`](PRIOR_ART.md) for a claim-by-claim breakdown.

---

## 1. Chains: The Deviation Cost of Fresh Information

For the standard chain:

> **Theorem (The Price of Fresh Information).** Let $S^* = nP/2$.
> - **(i)** No strategy achieves peak staleness strictly below $S^*$.
> - **(ii)** For every integer $K \ge 1$, a closed-form express-wave timetable achieves peak staleness $\le S^* + (K - 1)P$ with per-robot mean deviation $\le 3W/K$. Consequently, peak staleness $(1 + \varepsilon)S^*$ costs the entire team at most **$6W/\varepsilon$, independent of $n$**.
> - **(iii)** Any strategy achieving peak staleness $S^* + (K - 1)P$ (for real $K \ge 1$) incurs team deviation at least **$(1/K)\sum_{\text{inner}}(W - w_i)$**, provided $K \le \frac{1}{2}\sum_{\text{inner}}(1 - w_i/W)$. For every integer $K \ge 3$, concrete teams attain this bound with exact equality.
> - **(iv)** Whenever the allowed peak is strictly less than one top-speed lap above $S^*$, a single constant common speed is globally optimal among all strategies. When $W = \max_i w_i$, **slowed max-consensus cannot be beaten in this regime.** The same holds along any single route in a tree (S4), **but fails on large square grids** (S17).

Parts (i)–(iv) correspond to S1, S2, S3 (which also covers larger $K$), and S4; all are proved. *"Any strategy"* includes centralized, aperiodic, and message-holding schedules.

**Interpreting the gap.** Aside from the two end robots, $\sum_{\text{inner}}(W - w_i)$ is the exact deviation of ideal max-consensus when $W = \max_i w_i$. Thus $K$ laps of slack can reduce cost by at most a factor of $K$, and closed-form express waves match this scaling up to a constant factor:
- Guaranteed ratio whenever (iii)'s condition holds: $3n / \sum_{\text{inner}}(1 - w_i/W)$ — equal to 7.8–8.9 on our benchmark teams for $n \ge 30$ (at $n = 11$, the condition fails for $K \ge 2$).
- Empirical ratio (best timetable found / proved lower bound, $n \ge 100, K \ge 2$): 1.9–2.3 against all strategies (S3), and 1.01–1.13 against non-holding strategies ($K = 3\text{–}11$, S9).
- The ratio can be large if nearly every robot already prefers close to $W$, in which case a common speed can win (e.g., 20,002 robots all preferring $0.99W$ at $K = 50$: wave timetable $200W$, lower bound $4W$, slowed common speed $\approx 102W$).

**Note:** $K = 1$ is simply slowed max-consensus and is never counted as a wave win; every benchmark compares against a common speed slowed to the exact same staleness.

**When express waves begin to pay off (measured).** Random standard chains, preferred speeds $U[0.35, 1.5]$ normalized by $\max w_i$, $W = \max w_i$, plain S2 timetable at sprint speed $W$ (best hub) vs. optimal equally stale common speed across 400 teams per cell (40 at $n = 1{,}000$):

| Share of teams where waves deviate less | $K = 2$ | $K = 3$ | $K = 4$ | $K = 5$ |
|---|---:|---:|---:|---:|
| 11 robots (peak 1.18, 1.36, 1.55, 1.73 $S^*$) | 1% | 55% | 88% | 97% |
| 30 robots (peak 1.07, 1.13, 1.20, 1.27 $S^*$) | 0% | 98% | >99% | 100% |
| 100 robots (peak 1.02, 1.04, 1.06, 1.08 $S^*$) | 0% | 100% | 100% | 100% |
| 1,000 robots (peak 1.002–1.008 $S^*$) | 0% | 100% | 100% | 100% |

**Quantitative trade-off.** Team deviation as a fraction of ideal max-consensus across benchmark teams (3 per size; 2 at $n = 300$; 1 at $n = 1{,}000$):

| $n$ | Peak / $S^*$ | $K$ | Best common speed | Best timetable found | Proved lower bound (S3) |
|---:|---:|---:|---:|---:|---:|
| 11 | 1.18 | 2 | 0.70–0.74 | **same** | 0.41–0.44 |
| 11 | 1.36 | 3 | 0.61–0.69 | 0.50–0.58 | 0.25–0.26 |
| 11 | 1.55 | 4 | 0.59–0.69 | 0.38–0.43 | — |
| 30 | 1.13 | 3 | 0.74–0.77 | 0.63–0.73 | 0.30–0.32 |
| 30 | 1.33 | 6 | 0.53–0.61 | 0.32–0.33 | 0.15–0.16 |
| 100 | 1.02 | 2 | 0.95 | **same** | 0.49 |
| 100 | 1.04 | 3 | 0.90–0.91 | 0.67–0.71 | 0.32–0.33 |
| 100 | 1.10 | 6 | 0.78–0.80 | 0.35–0.37 | 0.16–0.17 |
| 300 | 1.10 | 16 | 0.79 | 0.14–0.15 | 0.062 |
| 1,000 | 1.02 | 11 | 0.95 | 0.21 | 0.091 |

At $n = 11$, random teams exhibit substantial variance: across 400 teams (5th / 50th / 95th percentiles), the best common speed lands at 0.62 / 0.72 / 0.80 ($K = 2$), 0.48 / 0.60 / 0.76 ($K = 3$), and 0.41 / 0.57 / 0.74 ($K = 4$), while S3 gives 0.00 / 0.40 / 0.47, 0.00 / 0.22 / 0.30, and 0.00 / 0.00 / 0.21 (vanishing on 9%, 38%, and 70% of teams). For $n \ge 30$, the listed teams are representative. At $n = 11$, our numerical Lagrangian bound (S9) is much tighter, with medians 0.59, 0.31, and 0.18 for $K = 2, 3, 4$.

---

## S1. Least Staleness, Any Strategy

**Statement.** Let the contact graph be a tree, with one convex rendezvous patch per edge and disjoint contact arcs on every robot (point contacts may coincide). For any pair $(u, v)$, let $f(u, v)$ be the fastest possible relay time along the unique $u \to v$ path (each interior robot running at its own $w_{\max,k}$, with optimal handoff phases inside each patch). Then every strategy satisfies

$$\text{peak staleness} \ge S^* := \max_{(u, v)}\Bigl[\, f(u, v) + \max\bigl(\max_{k \in \text{inner}} P_k,\; (1 - \beta_u)P_u,\; (1 - \beta_v)P_v\bigr)\,\Bigr],$$

where $\beta_u$ is the arc length on $u$'s loop facing its route neighbour. For every pair $(u, v)$, time-averaged staleness is at least $f(u, v) + \frac{1}{2}\max_{k \in \text{inner}} P_k$.

For point contacts, $\beta = 0$, so endpoint lap times $P_u, P_v$ also enter both formulas. On the standard chain, $S^* = (n - 2)P/2 + P = nP/2$.

**Closed form for $f$:** Writing arc centres $c$ and local offsets $(x, y)$ on the sending and receiving robots, $f = \sum_{\text{inner}} ((c_{\text{next}} - c_{\text{prev}}) \bmod 1) P_k + \sum_{\text{edges}} \min_{(x, y) \in \text{patch}} (P_k x - P_{k+1} y)$, retaining only the interior robot's term on the two end edges.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

*Fastest relay $f$:* Any update from $u$ to $v$ must traverse every edge along the path; track its earliest crossing of each edge. Each receiving robot travels at least $((c_{\text{next}} - c_{\text{prev}}) \bmod 1) + x - y$ at speed $\le 1/P_k$. Summing and minimizing each edge independently yields $f$.

*Interior robot $k$:* Let $e$ be the exit of $k$'s upstream arc (toward $u$) and $s$ the entry of $k$'s downstream arc (toward $v$; for point contacts, the two points, possibly coinciding). Decompose $f = f_{\text{up}} + \operatorname{gap}(e \to s)P_k + f_{\text{down}}$. Any update $k$ brings to $s$ was on board when $k$ last left $e$ at time $\tau$, hence dated $\le \tau - f_{\text{up}}$. News from $k$'s next arrival at $s$ reaches $v$ no earlier than $f_{\text{down}}$ later. Immediately prior to that arrival, $v$'s freshest information still comes from the previous lap, whose $\tau$ lies at least $(1 + \operatorname{gap})P_k$ earlier — forcing staleness $\ge f_{\text{up}} + (1 + \operatorname{gap})P_k + f_{\text{down}} = f + P_k$.

*Mean:* At time $t$, staleness is at least $f$ plus the elapsed time since $k$ last crossed $s$ evaluated at $t - f_{\text{down}}$. Because consecutive crossings are separated by $\ge P_k$, this sawtooth averages at least $P_k / 2$.

*End robots:* Between consecutive visits to its route neighbour's arc, $u$ spends at least $(1 - \beta_u)P_u$ outside the arc. Leaving at $a$ and returning at $a'$, news dated $\ge a'$ reaches $v$ no sooner than $a' + f$; just beforehand, staleness is $\ge f + (a' - a)$. Symmetrically, while $v$ is absent from $a$ to $a'$, it holds nothing newer than $a - f$. ∎

</details>

*Scope limits:* Computed per ordered pair, so not always tight. If an edge has multiple contact patches or a robot's arcs overlap, updates can cross multiple times per lap and the full-lap term no longer holds.

## S2. The Timetable (Common Sprint Speed, Point Contacts at Any Phases, Any Tree)

**Statement.** Assume all robots share top speed $W$ ($P = 1/W$), $w_i \le W$, and $w_{\min,i} \le w_i$. For every integer $K \ge 1$ and any contact chosen as hub, there exists an explicit $KP$-periodic timetable with one inward and one outward wave per period such that:
- **Chain (any hub):** $\text{peak} \le S^* + (K - 1)P$;
- **Tree (optimal hub):** $\text{peak} \le S^* + KP$ (**any hub:** $\le S^* + (2K - 2)P$);
- In particular, $K = 1$ attains $S^*$ from every hub;
- **Mean deviation per robot:** $\le 3W/K$ (degree 2), $\le 4W/K$ (degree $> 2$), and $\le 2W/K$ (leaves);
- Constructed in closed form (no optimization solver needed), respecting all speed limits.

If some robots have top speeds exceeding $W$, every bound above still holds with $S^*$ evaluated at uniform speed $W$ (not necessarily for S1's smaller $S^*$ using higher individual limits).

*Status: Proved.*

**Construction** (measuring time in units of $P$). Both waves meet at the hub contact at $t = 0$. Measure each robot $j$'s phase from its parent contact (or hub contact), with a child sitting at offset $x \in [0, 1)$. If the outward and inward waves visit $j$'s parent contact at times $b$ and $a$, then they visit the child contact at $b + x$ (outward) and $a - (1 - x)$ (inward), sprinting at speed $W$ (or at $b$ and $a$ if $x = 0$). Repeat with period $K$.

<details><summary><b>Proof</b></summary>

*Whole-lap waits:* The gap $D = b - a$ starts at $0$ at the hub and increases by $x + (1 - x) = 1$ per parent-to-child hop ($0$ if $x = 0$), so $D$ is always an integer. Thus both waits at every contact — $D$ and $K - D \pmod K$ — equal integer laps at speed $W$. Between its last outward and first inward child contact, an interior robot waits an integer number of laps plus the forward phase offset between those two contacts (when $D \equiv K - 1 \pmod K$, both waves meet at every child, merging the two sprints into one lap with no wait between them). Traversing any wait at speed $W$ is feasible and covers at least the preferred distance; subtracting whole laps until just above preferred distance stays feasible and overshoots preferred distance by $< 1$ lap, so the closest feasible integer lap count errs by $< 1$ lap.

*Deviation:* Per period, a degree-2 robot sprints 1 lap (excess $1 - w_i/W < 1$) and takes two waits ($< 1$ each): total $< 3$ laps, hence $\le 3W/K$. A branching robot sprints at most 2 laps ($< 4$ total); a leaf has only two waits ($< 2$ total).

*Staleness:* An update from $u$ to $v$ switches from the inward to the outward wave at a single robot $j$, waiting some integer $m \le K - 1$ laps for the next outward wave. Transit takes $f(u, v) + m$, and the next refresh arrives $K$ laps later, giving staleness $\le f + K + m$. On a chain no robot has two children, so $m = 0$; since $f + 1 \le S^*$, both chain and arbitrary-hub bounds follow.

*Optimal hub:* Staleness is also bounded by $U + V + K$, where $U$ (resp. $V$) is the maximum transit time to (resp. from) the hub contact. We show some hub satisfies $U + V \le S^*$. If $U = 0$ then $V = 0$; otherwise the slowest source and sink lie strictly off the hub edge. Orient each edge toward whichever side contains both its slowest source and sink if they lie on the same side:
1. If some edge has its slowest source and sink on opposite sides, then $U + V = f(\text{source}, \text{sink}) \le S^* - 1$.
2. Otherwise, acyclicity guarantees a vertex $c$ with all incident edges pointing inward. For each neighbour $d$ of $c$ (testing edge $(c, d)$ as hub), the slowest source lies behind some $g \ne d$ and slowest sink behind some $h \ne d$. If $g \ne h$ for any $d$, then $U + V \le f(\text{source}, \text{sink}) + 1 \le S^*$. Otherwise $g = h =: g(d)$, and writing $U_x, V_x$ for worst-case transit behind $x$ to/from contact $(c, x)$, we get $U + V = U_g + V_g + 1$. Following $d \mapsto g(d)$ enters a cycle of neighbours of $c$; for consecutive cycle members $a, b$, $f(\text{behind } a \to \text{behind } b) + f(\text{behind } b \to \text{behind } a) = (U_a + V_a) + (U_b + V_b) + 1 \le 2(S^* - 1)$. Hence at least one (say $a$) satisfies $U_a + V_a \le S^* - 3/2$, so choosing $d$ with $g(d) = a$ yields $U + V \le S^* - 1/2$. (Coincident contacts at $c$ drop the $+1$ terms, keeping $U + V \le S^*$.) ∎

</details>

*Conjecture:* The optimal hub always achieves peak $\le S^* + (K - 1)P + 0.65P$ (maximum observed in adversarial search: $0.648P$).

*Remark (containing slowed max-consensus):* Replacing $W$ by any shared sprint speed $V$ with $w_{\min,i} \le V \le w_{\max,i}$ preserves all bounds for robots with $w_i \le V$ (using $S^*$ and $P$ for speed $V$). On the standard chain, $K = 1$ with $V = n/(2S)$ recovers max-consensus slowed to peak staleness $S$.

## S3. Least Deviation for a Given Staleness, Any Strategy

**Statement.** Consider a chain (or single route in a tree) with point contacts and **distinct contact phases on every interior robot**. Let interior robot $i$ have forward offset $x_i \in (0, 1)$ from its left to its right contact, fastest lap $P_i$, and $w_i \le 1/P_i$. Set $R = \sum_{\text{inner}} x_i P_i$ and $L = \sum_{\text{inner}} (1 - x_i)P_i$. Any strategy achieving endpoint peak staleness $\le S$ obeys

$$\text{team deviation} \ge B(x; S - R) + B(1 - x; S - L).$$

Here $B(x; D)$ is computed by letting $e_i = x_i(1 - w_i P_i)$ be robot $i$'s excess distance during a top-speed relay, sorting interior robots so $w_1 \ge w_2 \ge \dots$, setting $s_j = \sum_{r=1}^j e_r / w_r$ and $E_j = \sum_{r > j} e_r$, and taking $B(x; D) = \min_{j:\, s_j < D} E_j / (D - s_j)$.

*(Coincident contacts:* If an interior robot's two contacts coincide, updates cross it instantly both ways; substituting $0$ for both $x_i$ and $1 - x_i$ in $R$, $L$, and $B$ preserves both statement and proof. Without this adjustment the bound fails.)

**Closed-form special case:** The $j = 0$ term is $\sum e_i / D$, which attains the minimum whenever $\sum e_i \ge w_1 D$. On the standard chain with $S = S^* + (K - 1)P$, this yields Section 1(iii): $(1/K)\sum_{\text{inner}}(W - w_i)$ whenever $K \le \frac{1}{2}\sum_{\text{inner}}(1 - w_i/W)$.

**Tightness:** For every integer $K \ge 3$, consider a standard chain built from at least $K(K - 1)/(K - 2)$ repeating $K$-robot blocks with preferred speeds $(W/(K-1), W, \dots, W, W/(K-1))$ plus end robots preferring $W/K$. With an end hub, every wait becomes an exact integer number of preferred-speed laps, so S2's timetable achieves *exact* equality with $(1/K)\sum_{\text{inner}}(W - w_i)$. **Thus the factor $1/K$ cannot be improved for any integer $K \ge 3$** ($K = 2$ remains open). Other block patterns are also tight — e.g., $K = 5$ with blocks $(W/4, W, W/2, W, W/4)$ on 52 robots gives exact cost $4W$ for both timetable and bound, vs. $20W$ for an equally stale common speed. On general teams, the gap reflects rounding waits to integer laps.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

*Kept journeys:* Track updates from the left end to the right end. Let $\alpha_1 < \alpha_2 < \dots$ be the arrival times of strictly fresher updates at the right end, $d_k$ the latest timestamp arriving at $\alpha_k$, and pick an earliest-arrival relay crossing each contact $e$ at time $c_k(e)$. Monotonicity gives $c_k(e) < c_{k+1}(e)$ for all $e$ (otherwise the fresher update would join journey $k$ and arrive by $\alpha_k$). Immediately before $\alpha_{k+1}$, staleness is $\alpha_{k+1} - d_k$, yielding

$$\text{transit}_{k+1} + g \le S, \qquad g := d_{k+1} - d_k > 0.$$

Because $\text{transit}_{k+1} \ge R$, setting $D = S - R$ forces $g \le D$, leaving at most $D - g$ of extra transit slack on journey $k + 1$.

*Per-journey excess:* Robot $i$ traverses distance $x_i$ in time $x_i P_i + h_i$, incurring excess distance $\ge \max(0, e_i - w_i h_i)$ with $\sum h_i \le D - g$. Minimizing total excess spends slack greedily on the largest $w_i$ first, producing a convex, decreasing, piecewise-linear function $E(D - g)$ with breakpoints $(s_j, E_j)$.

*Disjointness:* Distinct kept journeys cross robot $i$'s left contact on distinct laps, while leftward journeys occupy the complementary arc $1 - x_i$ — even under message holding, because only first arrivals are tracked.

*Time averaging:* With long-run average inter-journey gap $\bar{g} \le D$, Jensen's inequality bounds mean excess rate below by $E(D - \bar{g}) / \bar{g}$. On each linear segment of $E$, $(A + w\bar{g})/\bar{g}$ is monotonic in $\bar{g}$ and therefore minimized at a breakpoint $\bar{g} = D - s_j$. Since deviation $\ge$ excess, adding the symmetric leftward bound completes the proof. ∎

</details>

*Limits:* Point contacts only (no useful analytical lower bound is known for finite contact regions; see end of S9). When slack is large, $B = 0$ (e.g., for $K \ge 4$ on our listed 11-robot teams). Along a tree route, the sum counts interior route robots only.

## S4. Less Than One Lap Above the Minimum: One Common Speed Is Optimal

**Statement.** Consider a chain (or single route in a tree) of $n$ robots with point contacts, **distinct contact phases on every interior robot**, individual top speeds, and $R, L$ as in S3. If peak staleness is $\le S$ and **$S < \min(R, L) + 2\min_i P_i$**, then every robot along the chain/route shares the exact same long-run lap rate $v$, with $v \ge \max\bigl(n/(2S),\; 1/(S - R),\; 1/(S - L),\; \max_i w_{\min,i}\bigr)$. Hence $\text{team deviation} \ge \min_v \sum_i |v - w_i|$ over feasible $v$. (In a tree, indices run over the route only.)

On a chain with $\sum_{\text{inner}} x_i = (n - 2)/2$ (e.g., half-lap contacts), a constant common speed $v$ achieves peak staleness exactly $n/(2v)$ and attains this lower bound whenever the optimal $v$ lies within every robot's limits.

**On the standard chain** (condition $S < S^* + P$):
- The globally optimal strategy is a single constant common speed: $v = \max\bigl(n/(2S),\; \max_i w_{\min,i},\; \operatorname{median}_i w_i\bigr)$;
- Whenever $W < (1 + 2/n)\max_i w_i$ (e.g., $1.18\times$ at $n = 11$), **nothing beats ideal max-consensus at its own peak staleness.**

*Status: Proved.*

<details><summary><b>Proof</b></summary>

Using S3's kept journeys, splitting consecutive journeys at any contact $e$ gives $c_{k+1}(e) - c_k(e) \le S - R < 2\min_i P_i$. Both incident robots move strictly forward and revisit $e$, so each completes an integer number of laps in $[1, 2)$ — i.e., **exactly one lap**. No robot can hold a message an extra lap, as splitting upstream would force $S \ge R + 2P_i$, contradicting the hypothesis. The same holds leftward.

Over a long horizon $T$, every robot completes $N + O(1)$ laps ($N$ = number of kept journeys), giving a common mean speed $v = N/T \ge \max(1/(S - R), 1/(S - L), \max_i w_{\min,i})$. On every interior robot, rightward and leftward relay legs partition each full lap, so total transits across both directions sum to $(n - 2)T - O(n)$. Summing S3's inequality across both directions yields $(n - 2)T + 2T \le 2NS + O(n)$, i.e., $v \ge n/(2S)$. By convexity, time-averaged $|\text{speed}_i - w_i| \ge |v - w_i|$. A constant common speed $v$ achieves peak $\max(\sum x_i, \sum(1 - x_i))/v + 1/v = n/(2v)$ when $\sum x_i = (n - 2)/2$. ∎

</details>

*Limits:* Both hypotheses are essential: 3 robots with coincident contacts reach peak $1/v < 3/(2v)$; above $S^* + P$, waves and message holding beat S4. If individual $P_i$ vary widely, the condition may be vacuous. Exactly one extra lap ($K = 2$) is not covered. Applies to peak staleness and point contacts only.

**False on cyclic graphs:** S4 relies on a unique path between endpoints and fails on large square grids — S17b constructs an explicit point-contact schedule at *zero slack* achieving $0.90\times$ common-speed deviation on $41 \times 41$, and S17a gives saved radio-range plans on $15 \times 15$ and $21 \times 21$.

## S5. Contact Regions: Limit of Equal Speeds, and Waves That Pass It

**S5a (Equal-speed lower bound).** On a chain with convex patches and disjoint arcs per robot, suppose **every patch spans strictly less than one lap across the diagonal** (range of $x - y < 1$, ensuring at most one contact window per lap at equal speeds). Then any constant common speed $w$ incurs peak staleness $\ge (n - b_1 - b_{n-1})/(2w)$, where $b_1, b_{n-1}$ are the per-lap contact durations at the two end edges ($n \ge 3$; for $n = 2$, peak $= (1 - b_1)/w$).

Without the $< 1$ diagonal-span condition, this fails: a thin patch along $x + y = \text{const}$ spanning 1.8 laps lets two robots reach 0.49 laps (vs. $1 - b_1 = 0.99$), and even a span of exactly 1 lap — vertices $(0.5, 0), (0.6, 0.1), (0.1, 0.6), (0, 0.5)$ — reaches 0.4 vs. 0.9.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

Fixed phase differences give at most one contact window of duration $b_e$ per lap per edge. An interior robot $k$'s lap consists of left contact ($b_{k-1}$), gap $g_k$, right contact ($b_k$), and return gap $g'_k$. Since updates carried into a contact were acquired before leaving the previous one, rightward peak staleness is $1 + \sum g_k + \sum_{\text{inner } e} b_e$, and leftward is identical with $g'_k$. Using $g_k + g'_k = 1 - b_{k-1} - b_k$, the two directions sum to $n - b_1 - b_{n-1}$, so the larger is at least half. ∎

</details>

**S5b (Corner-to-corner waves beating equal speeds).** Consider a standard chain where every edge has the same symmetric convex patch of diagonal span $W_d < 1$, with $w_{\min} \le W/2$. Let the *centre* be the midpoint of two mirror-image extreme corners (maximizing and minimizing $x - y$), spaced half a lap apart on each interior robot with disjoint arcs. For any integer $J \ge 3$, there exists a wave timetable of period $G = J - (J - 3)W_d$ laps whose peak staleness is at most $(n - 2)/2 + G - (W_d / 2)\bigl(n - 3 - 3\lceil(n - 1)/J\rceil\bigr)$ laps. Choosing $J = \Theta(\sqrt{n})$ yields $(1 - W_d)n/2 + O(\sqrt{n})$, strictly below $n/2$ for equal speeds.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

Partition edges into blocks of $J$. Use the patch centre on the first edge of each block (where both waves cross) and its two adjacent edges; use opposite extreme corners for opposite waves on all other edges. By symmetry, each corner-routed edge shortens the two adjacent hops by $W_d/2$ combined, so inter-wave gap $D$ grows by $1 - (s + s')/2$ per hop ($s, s' \in \{0, W_d\}$), summing to $J - (J - 3)W_d = G$ across each block so waves realign at the next block boundary.

*Feasibility of waits:* Centre waits cover integer laps (either 1 lap at top speed, or $\ge 2$ laps where $[D/2, D]$ spans $\ge 1$ lap). Corner waits span $D \ge 2 - W_d/2$ laps and require an integer plus $\delta = W_d/2$; if $D < 2 + \delta$, distance $1 + \delta \in [D/2, D]$, and if $D \ge 2 + \delta$, $[D/2, D]$ again spans $\ge 1$ lap.

*Staleness:* Equals transit plus $G$. At least $n - 3 - 3\lceil(n - 1)/J\rceil$ interior edges use corners saving $W_d/2$ each (and corner-routed end edges shorten transit even further). ∎

</details>

**Unit-circle benchmark (measured).** Unit circles, gap 0.02, range 0.25, same direction ($W_d = 0.308$, so $S^*/n \to 0.35$ vs. $0.50$; opposite directions give $W_d = 0.079$). Preferred speeds $U[0.25, 1]W$, minimum $0.2W$, one team per size, best $J$ and block offset; planned at range 0.245, replayed at 0.25:

| $n$ | Floor (S1) | Best equal-speed peak at $W$ | Its deviation | Waves peak | Waves deviation | Equal speed slowed to waves peak |
|---:|---:|---:|---:|---:|---:|---:|
| 11 | 4.10 | 5.46 | 3.5 | 7.46 | 2.57 | **2.05** |
| 30 | 10.7 | 14.96 | 10.5 | 16.5 | **5.85** | 8.1 |
| 60 | 21.1 | 29.96 | 22.3 | **29.5** | **9.5** | Impossible |
| 100 | 34.9 | 49.96 | 33.9 | **46.0** | **11.6** | Impossible |
| 200 | 69.5 | 99.96 | 69.1 | **85.4** | **16.6** | Impossible |
| 1,000 | 346 | 500 | 362 | **383** | **42** | Impossible |

At $n = 11$, a slowed common speed beats this construction on 71% of 1,000 random teams (waves deviate 1.11× as much in the median; 5–95%: 0.81–1.51). At $n = 30$, waves win on 250/250 teams. From $n = 56$ upward (same direction) — or $n = 57$ if equal-speed end robots may reverse (S14, lowering peaks by 0.115 laps; `opposite_turns.py`) — corner waves are strictly fresher than *any* equal-speed team can be.

## S6. Few Robots Sprint at Once

**Statement.** Under S2 on a chain with an end hub, **distinct interior contact phases**, and constant-speed waits, at most $\lceil(n - 2)/K\rceil$ interior robots carry a wave at any instant (+1 for an interior hub). Instantaneous team deviation never exceeds $\lceil(n - 2)/K\rceil(1 + H)W + 2W$, where $H = \sum_{m=1}^{K-1} 1/m$. Setting $K = 1 + \lfloor\varepsilon n/2\rfloor$ keeps fewer than $2/\varepsilon + 1$ interior robots sprinting simultaneously for any $n$.

*Status: Proved.*

<details><summary><b>Proof (laps at top speed)</b></summary>

Since $D$ grows by 1 per hop, both waves cross at edges $0, K, 2K, \dots$, partitioning interior robots into $\lceil(n - 2)/K\rceil$ blocks of size $\le K$. If outward offsets in a full block sum to $X$, outward transit takes $X$ and inward takes $K - X$; one wave exits exactly as the other enters, so every full block has exactly one active carrier (and a partial tail block at most one).

When the $s$-th robot in a block carries a wave, the remaining robots in that block occupy distinct wait lengths $K - 1, \dots, K - s + 1$ on one side and $s, \dots, K - 1$ on the other, whose reciprocals sum to at most $H$. A wait of $m$ laps misses preferred distance by $< 1$ lap (deviation $< W/m$), the carrier deviates by $< W$, and each end robot by $\le W$. During carrier-free intervals of a partial tail block, all robots hold distinct waits $\le K - 1$, contributing at most $HW$. ∎

</details>

*Example ($\varepsilon = 0.1$, half-lap contacts, one team each):*

| Robots | Mean deviation | Worst instantaneous | Concurrent sprinters | Equally stale common speed | Ideal max-consensus |
|---:|---:|---:|---:|---:|---:|
| 100 | $12.7W$ | $16.9W$ | 17 | $27.3W$ | $34.5W$ |
| 1,000 | $16.8W$ | $31.8W$ | 20 | $290W$ | $370W$ |
| 3,000 | $17.6W$ | $40.4W$ | 20 | $914W$ | $1{,}155W$ |

*Limits:* Coincident contacts break the deviation cap (though not the carrier count); bushy trees sprint many branches in parallel.

## S7. Every Robot at Exactly Its Preferred Long-Run Lap Rate

**Statement.** In the S2 setting with $r_i = w_i/W$ and $q_i = w_{\min,i}/W$, fix the meeting times and let each robot vary its integer lap count from period to period:
- **(a)** Robot $i$ can match its exact long-run rate $w_i$ **iff** $\text{lo}_i \le K r_i$, where $\text{lo}_i$ is its minimum feasible distance per period. Sufficient for the whole team: $K \ge \max_i 3/(r_i - q_i)$ on a chain, or $4/(r_i - q_i)$ on a tree (independent of $n$).
- **(b)** Cumulative distance driven stays within 2.5 laps of $w_i t$ at every instant on a chain (3.5 laps on a tree), counting $t$ from a period start.
- **(c)** Mean deviation is at most $(4 - 2r_i)W/K$ (degree 2), $(6 - 4r_i)W/K$ (branching), or $2W/K$ (leaf).
- **(d)** *Universal lower bound (point contacts):* Any strategy maintaining exact preferred long-run lap rates has peak staleness $\ge f(u, v) + \max_{k \in \text{route}} (1/w_k)$.

*Status: Proved.* *(Note: matching long-run lap rate does **not** mean zero deviation under the IROS metric, since instantaneous speed still varies within each period.)*

<details><summary><b>Proof</b></summary>

(a) Any integer total in $[\text{lo}_i, K]$ is achievable per period, so long-run average $K r_i$ is realizable iff $\text{lo}_i \le K r_i \le K$. On a chain, $\text{lo}_i \le 1 + (q m_1 + 1) + (q m_2 + 1) \le 3 + qK$; on a tree, sprints add at most 2 laps, giving $\text{lo}_i \le 4 + qK$.

(c) Choose period totals via cumulative rounding ($\lfloor K r_i \rfloor$ or $\lceil K r_i \rceil$) so cumulative error at period boundaries stays within $\pm 1/2$ lap. Inside each period, balance integer laps between the two waits so neither exceeds preferred distance by $\ge 1$ while the other falls short. Per-period excess is then $< 1$ plus sprint excess ($1 - r_i$ on a chain, $\le 2(1 - r_i)$ at a branch). Since long-run excess equals long-run shortfall, total deviation is twice the excess.

(b) Starting within $\pm 1/2$ lap, intra-period drift adds at most the excess from (c): $\frac{1}{2} + (2 - r_i) < 2.5$ (chain) or $\frac{1}{2} + (3 - 2r_i) < 3.5$ (tree).

(d) Because robot $k$'s laps average $1/w_k$, some lap lasts at least $1/w_k - \delta$ for arbitrarily small $\delta > 0$; repeat S1's proof on that lap. ∎

</details>

*Empirical cost (standard chains, 10 teams per size, $w_{\min} = 0.1 w_i$, minimal feasible $K$; laps at $W$, deviation in $W$):*

| $n$ | Mean $K$ | Peak (exact rates) | Floor $S^*$ | Floor (d) | Exact-rate deviation | Equally stale common speed |
|---:|---:|---:|---:|---:|---:|---:|
| 11 | 8.3 | 12.8 | 5.5 | 8.0 | 1.23 | 2.11 |
| 30 | 10.6 | 24.6 | 15 | 18.0 | 3.05 | 5.75 |
| 100 | 12.5 | 61.5 | 50 | 53.1 | 8.7 | 23.5 |
| 300 | 13 | 162 | 150 | 153 | 26 | 92 |
| 1,000 | 13 | 512 | 500 | 503 | 88 | 359 |

At $n = 11$, exact rates require $2.3\times$ minimum staleness; the slowest robot governs $K$, and an interior robot preferring its own lower speed bound $w_{\min} < W$ cannot match it when its contacts are distinct (it must sprint).

## S8. Any Tree, Any Convex Regions, Every Robot Its Own Limits

**Statement.** In the S1 setting with $w_{\min,i} \le w_{\max,i}/2$ and $M = \max_i P_i$, every period $G > 8M$ admits a wave timetable (each robot sprinting at its own $w_{\max,i}$, except for occasional stretched sprints) with

$$\text{peak} \le S^* + G + 8M + \frac{16M(S^* + 2M)}{G - 8M}, \qquad \text{mean deviation per robot} < \frac{4}{G}.$$

Optimizing $G$ yields **$\text{peak} \le S^* + 8\sqrt{MS^*} + 28M$**, so the ratio to $S^*$ tends to $1$ on long relays regardless of loop shapes, limits, or contact patches. For point contacts with $G \ge 6M$, $\text{peak} \le S^* + G + 2M + 6MS^*/(G - 3M)$.

*Corollary:* When $S^* \ge 100M/\varepsilon^2$ ($\varepsilon \le 1$), $G = \varepsilon S^*/2$ yields peak $\le (1 + \varepsilon)S^*$ at team deviation $< 8n/(\varepsilon S^*)$.

*Status: Proved (constants are conservative: in testing, the best hub stayed $\le 0.95\times$ the bound, and practical variants achieved $\le S^* + G + 6M$).*

**Construction.** Track inter-wave separation $D$ outward from $D = 0$ at the hub patch centre. Sprint outward using optimal corners (at leaves: optimal for parent) while every child lands in $D \in [2M, G - 3M]$. Whenever a child would exit that window, stretch the parent's sprint so all children align at $D = G$ at patch centres (a *landing*), then stretch immediately afterward to $D = 2M$ at patch centres (a *restart*).

<details><summary><b>Proof</b></summary>

*Feasibility:* Any wait of duration $T \ge 2M$ spans $[w_{\min} T, w_{\max} T]$ of width $\ge 1$ lap, hitting any target phase. Child waits satisfy $D \ge 2M$ and $G - D \ge 3M$; parent waits between last outward and first inward child satisfy $\ge G - D - P \ge 2M$. Stretched sprints cover $m + \sigma$ laps ($\sigma \in (0, 2)$) in $\ge 2M$ time, where feasible duration intervals overlap for all $m \ge 0$ because $w_{\min} \le w_{\max}/2$. Disjoint arcs ensure one $\sigma$ serves all children at centres.

*Hub choice:* Repeating S2's hub walk with heterogeneous $P_i$ and patches gives a hub with $U + V \le S^* + 2M$ (the $2M$ coming from using the hub centre instead of corners).

*Stretch overhead:* Each restart adds $\le 2M$ plus $\le M$ on the next hop; each landing triggers only once $D > G - 5M$, adding $< 5M$ (8M per landing + 3M for the initial restart). Between a restart ($D = 2M$) and the next landing, $D$ grows by $> G - 7M$ ($\le M$ from centre entry), bounding landings along any path by $(S^* + 2M)/(G - 8M)$. Doubling for distinct worst inward/outward paths and adding $G$ gives the stated bound (tightened to $2M + 6MS^*/(G - 3M)$ for point contacts with window $[M, G - 2M]$).

*Deviation:* Normal sprints overshoot by $< 2$ laps and at most two waits err by $< 1$ each ($< 4$ laps/period); stretched robots err by $< 2$ on the stretch plus $< 1$ on at most one wait ($< 3$). ∎

</details>

*Limit:* On bushy trees, $S^*$ grows slowly, so team deviation scales with $n$.

## S9. How Close to Optimal Are the Timetables Found?

**Statement.** Standard chains, point contacts, $W = \max_i w_i$, peak staleness, benchmark teams (3 per size; 2 at $n = 300$; 1 at $n = 1{,}000$). A strategy *never holds* if no robot retains an update for an extra full lap before forwarding. Ratio of best timetable found to lower bound:

| Robots | Peak / $S^*$ ($K$) | Never-hold strategies | Any strategy (S3) | Any strategy (computed) |
|---:|---|---:|---:|---:|
| 11 | 1.18 (2) | 1.10–1.18 | 1.65–1.71 | 1.19–1.31 |
| 11 | 1.36 (3) | 1.31–1.39 | 1.96–2.24 | 1.62–1.80 |
| 11 | 1.55 (4) | 1.36–1.61 | No bound | 2.05–2.31 |
| 11 | 1.73–2.27 (5–8) | 1.50–1.82 | No bound | — |
| 30 | 1.07 (2) | 1.02–1.05 | 1.79–1.91 | 1.19–1.23 |
| 30 | 1.13 (3) | 1.11–1.25 | 1.97–2.30 | 1.35–1.56 |
| 30 | 1.20 (4) | 1.19–1.28 | 2.11–2.28 | 1.53–1.68 |
| 30 | 1.33 (6) | 1.28–1.34 | 2.06–2.18 | 1.79–1.86 |
| 30 | 1.47–1.60 (8, 10) | 1.27–1.53 | 1.95–2.44 | — |
| 100 | 1.02 (2) | 1.01 | 1.92–1.96 | 1.33 (1 team) |
| 100 | 1.04 (3) | 1.02–1.06 | 2.04–2.15 | **1.15–1.24** |
| 100 | 1.06 (4) | 1.03–1.05 | 2.11–2.18 | 1.15–1.66 |
| 100 | 1.10–1.16 (6, 9) | 1.06–1.13 | 2.11–2.22 | — |
| 100 | 1.22–1.40 (12–21) | 1.13–1.38 | 2.11–2.30 | — |
| 300 | 1.007–1.05 (2–8) | 1.01–1.04 | 1.97–2.26 | — |
| 300 | 1.10 (16) | 1.08–1.09 | 2.22–2.32 | — |
| 1,000 | 1.002–1.02 (2–11) | 1.01–1.04 | 1.99–2.27 | — |
| 1,000 | 1.05 (26) | 1.21 (coarse grid) | 2.29 | — |

Column 5 was computed only where listed (11-robot entries come from the Lagrangian pricing bound below; 100-robot runs hit their time cap, so tighter bounds may exist).

*Status:* Columns 3 and 5 are *certified numerically*; Column 4 is *proved*. Note that at $K = 2$, the best plan found on every listed team is a single common speed (not waves). *Conjecture:* Column 3 tends to $1$ as $n \to \infty$ at fixed $\text{peak}/S^*$.

**Strategy-independent lower bounds for 11-robot chains.** Half-lap point contacts, $w_{\max} = \max_i w_i$, arbitrary strategies (any meetings, directions, positive lower limits, or message holding). Medians across random teams, normalized by ideal max-consensus:

| Peak / $S^*$ ($K$) | Teams | Computed lower bound | S3 | Best plan found | Best common speed | Plan / bound |
|---|---:|---:|---:|---:|---:|---:|
| 1.18 (2) | 40 | 0.59 | 0.39 | 0.71 | 0.71 | 1.20 |
| 1.36 (3) | 40 | 0.31 | 0.24 | 0.51 | 0.59 | 1.65 |
| 1.55 (4) | 10 | 0.18 | 0.00 | 0.38 | 0.59 | 2.23 |

- Relative to the maximum possible saving ($1 - \text{bound}$), our plans achieve medians of **72%, 72%, and 75%** (worst team: 45%, 55%, 61%), versus 71%, 60%, and 50% for the best common speed.
- Plans beat the best common speed by $\ge 1\%$ in 8/40 ($K = 2$, saving 2–20% by using the full extra lap right past S4), 36/40 ($K = 3$), and 10/10 ($K = 4$) teams.
- The computed bound strictly improves on S3 in 40/40, 40/40, and 9/10 teams (the 10th team at $K = 4$ has bound 0, counted as $\infty$ in the median ratio).
- *Top-speed assumption matters:* Raising $w_{\max}$ to $3W$ allowed $K = 2$ plans below this bound on all 3 teams tested (lower limits can be arbitrarily small $> 0$).

*Verification:* Certified numerically (`checks/s9_limits.py` checks integer-scaled potentials after floating-point conversion, not exact rational arithmetic). On **shorter chains** ($K = 2$), gaps are tiny: near-optimal at $n = 3$; median 0.005–0.015 (max 0.05) at $n = 4$; 0.05–0.06 (max 0.13) at $n = 5$ (and 0.005, 0.022, 0.075 with half a lap more slack). With a **finite radio range** (0.25, 6 teams of 11), the method is too loose: 0.07–0.20 at 1.08× peak vs. 0.81–0.85 actual, and uninformative from 1.2× upward.

<details><summary><b>Proof (never-hold and cluster-based cell bounds)</b></summary>

*Cells:* In $(e, t)$ space, S3's kept journeys partition each robot's timeline into wait cells spanning integer or half-integer laps (where integer-lap rounding enters). Consecutive same-direction journeys stay $\le K$ laps apart, bounding cell size.

*Lagrangian pricing:* Assign each robot a per-time price, each journey traversal a credit, and each direction a slack price. Whenever every feasible cell's deviation cost is at least its collected prices, the summed prices lower-bound long-run team deviation.

*Discretization:* Evaluating the cheapest cell reduces to a shortest path on a discrete time grid using under-approximating grid costs and a shared random grid shift (unbiased rounding). End robots hold zero credits. An LP proposes dual prices, after which time prices are reduced until zero cells violate the inequality — certifying validity regardless of how prices were generated (up to floating-point rounding).

*Arbitrary strategies (with holding):* Group time-overlapping journeys on a robot into clusters carrying $M$ total extra held laps ($\le 2M$ journeys, $\le 2M - 1$ contact intervals). Each extra lap costs $\ge 1$ top-speed transit lap; charging its slack price for two journeys, internal cut cells, and the worst of (bounding cells vs. inter-cluster wait) — treating motion inside clusters as free — yields a valid lower bound for all strategies. ∎

</details>

<details><summary><b>Proof (11-robot Lagrangian meeting-price bound)</b></summary>

*Meeting prices:* Assign a price to every meeting depending on the edge and four information ages (each end robot's news held by the opposite partner before and after meeting), paid by one partner and received by the other. Team-wide prices telescope to zero, so relaxing inter-robot consistency decomposes the global problem into 11 independent single-robot Markov/shortest-path problems whose summed optimal average costs lower-bound every strategy for *any* price table (a classical railway-timetabling decomposition; see [`PRIOR_ART.md`](PRIOR_ART.md), §6c).

*Single-robot relaxation:* Track only the two end robots' news (valid relaxation). State = (last contact, age carried from it, opposite neighbour's age of that news, age of opposite end's news), bounded by minimum relay times and $S$. Transitions move $d \in \frac{1}{2}\mathbb{Z}_{>0}$ laps in time $t \ge d/W$ at cost $\ge |d - w_i t|$.

*Exact-step discretization:* Round times to $1/8$-lap steps with a shared random shift and replace $|d - w_i t|$ by its piecewise-linear lower convex envelope across grid steps so expected rounded cost never exceeds true cost.

*Potential certificate:* Finding a per-robot potential $V$ with $V(s) + \text{share}\cdot t \le \text{cost} + V(s')$ across all legal steps guarantees long-run cost $\ge \text{share}$ by telescoping; summing shares across all 11 robots certifies the lower bound. ∎

</details>

**Message holding genuinely helps short teams:** Certified on 9 teams of 3–5 robots where holding beats every non-holding strategy by 1–24%. Simplest example: 4 robots preferring $(0.6504, 1, 0.357, 0.999)W$, period 3 laps, contacts 1 & 3 at times $1, 2$ and contact 2 at $0.5, 1.5$: peak $= 3$ laps ($S^* + P$), deviation $= 0.552W$, vs. $\ge 0.593W$ without holding and $0.991W$ for any common speed. Across quarter-lap periodic searches for 3–5 robots ($K \ge 2$), holding beats both waves and common speed by $> 3\%$ in 17/24 cases (up to 47%).

## S10. General Connected Graphs

**S10a (Lower bound).** On any connected graph with distinct point-contact phases per robot and individual top speeds, let $f(u, v)$ be the shortest relay time over all paths. Every strategy obeys

$$\text{peak staleness} \ge \max_{(u, v)}\Bigl[\, f(u, v) + \max\Bigl(\frac{P_u}{\deg u},\; \frac{P_v}{\deg v},\; \max_{k \text{ separates } u, v} \frac{P_k}{m_k}\Bigr)\,\Bigr],$$

where $m_k$ counts how many times per lap robot $k$ transitions from $u$'s side to $v$'s side (ignoring contacts with other components).

*Status: Proved.* *(The naive bound "$P_k$ for any cut vertex" is **false**: two 4-cycles sharing a vertex that alternates sides reach peak 2.55 vs. 3.05. On trees, $m_k = 1$.)*

<details><summary><b>Proof</b></summary>

Any cut vertex $k$ separating $u$ from $v$ can forward at most $m_k$ distinct update timestamps per lap from $u$'s side to $v$'s side. For staleness to stay bounded, timestamps must advance at unit rate while each lap takes $\ge P_k$, so consecutive forwarded timestamps differ by at least $P_k / m_k$ on average — forcing some jump $d \to d'$ of at least $P_k / m_k - \delta$. Updates dated $\ge d'$ reach $v$ no earlier than $d' + f$, leaving $v$ with staleness $\ge f + (d' - d)$ immediately prior. Applying the same counting to $u$'s $\deg u$ departures and $v$'s $\deg v$ arrivals yields the remaining terms. ∎

</details>

**S10b (Spanning-tree timetable).** Running S2 on a spanning relay tree guarantees peak $\le U + V + KP$ (extra edges can only help, though with random point-contact phases they never reduced peak across 1,800 tested graphs). Ratio of replayed peak to $(\text{floor} + (K - 1)P)$ across $K \in \{1, 3, 6\}$ (200 random graphs/row):

| Graph family | Robots | Mean degree | Mean ratio | 95th percentile | Max |
|---|---:|---:|---:|---:|---:|
| Random geometric, sparse | 20 | 3.8 | 1.12 | 1.30 | 2.42 |
| Random geometric, medium | 40 | 4.9 | 1.23 | 1.47 | 2.11 |
| Random geometric, dense | 40 | 7.5 | 1.57 | 2.49 | 3.35 |
| Grid $5 \times 5$ / $7 \times 7$ | 25 / 49 | 3.2 / 3.4 | 1.43 / 1.45 | 1.74 / 1.72 | 1.94 / 1.86 |
| Cycle | 20 / 40 | 2.0 | 1.68 / 1.77 | 1.99 / 1.98 | 2.21 / 2.22 |
| Random tree + 5 chords | 30 | 2.3 | 1.09 | 1.25 | 1.39 |
| Random tree + 30 chords | 30 | 3.9 | 1.39 | 1.92 | 2.22 |

*No constant-factor guarantee:* Two parallel 40-robot chains fast in opposite directions have floor 5.2 laps, yet every single spanning tree guarantees only $75 + K$ (replayed: 5.7 at $K = 1$, 9–78 at $K = 3$, and ~81 at $K = 6$). Handling such graphs requires separate routes for the two waves (open).

## S11. Every Contact Once per Period Is Slow

**Statement.** On a chain with distinct point-contact phases per robot, if every contact occurs exactly once per common period $G$, then at *any* speeds, $\text{peak staleness} \ge nG/2$.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

Let $d_i \in (0, G)$ be the time from interior robot $i$'s left meeting to its next right meeting. Rightward transit takes $\sum d_i$ and refreshes every $G$, while leftward transit takes $\sum (G - d_i)$. Peak staleness is therefore $G + \max(\sum d_i, \sum(G - d_i))$; since the two sums add to $(n - 2)G$, the larger is at least $(n - 2)G/2$. ∎

</details>

Running two counter-propagating waves per period eliminates the multiplicative $nG$ factor — that is the core purpose of express waves.

## S12. Square Grids: Let Neighbours Turn Opposite Ways (Point Contacts)

Statements S1–S11 hold for arbitrary travel directions (phases advance along each robot's own direction of motion, entering only through inter-contact offsets). From S12 onward, travel directions become decision variables; each robot keeps its assigned direction permanently.

**Setting.** A $k \times m$ square grid of identical tangent circles ($\max(k, m) \ge 2$), common top speed $W$ ($P = 1/W$), with robot $(i, j)$ at column $i \in \{0, \dots, k - 1\}$ and row $j \in \{0, \dots, m - 1\}$. Neighbours communicate only at their points of tangency; robots move continuously without stopping.

**The mirror pattern.** Robot $(i, j)$ sits at time $t$ at $\text{centre}_{ij} + \bigl((-1)^i\cos 2\pi W t,\; (-1)^j\sin 2\pi W t\bigr)$ — each robot is the mirror image of every neighbour across the midpoint line between their circles, so adjacent robots turn opposite ways.

**Statement.**
- **(a)** The mirror pattern achieves peak staleness **exactly $\max(k, m)/2$ laps**.
- **(b)** **No strategy beats $\max(k, m)/2$ laps**, regardless of travel directions, speed profiles, waiting, message holding, or skipped meetings.

*Status: Proved.*

<details><summary><b>Proof</b></summary>

Measure time in laps at speed $W$; assume $k \ge m$ by symmetry.

(a) Every row synchronizes identically: column pairs $(0, 1), (2, 3), \dots$ meet at $t \equiv 0 \pmod 1$ and pairs $(1, 2), (3, 4), \dots$ at $t \equiv 1/2$, while column edges meet at $t \equiv 1/4$ and $3/4$. Consequently, the set of robots holding any update is always a Cartesian product $(\text{columns}) \times (\text{rows})$ whose two factors grow independently like single chains. Across $k$ columns, transit takes $(k - 2)/2$ laps and refreshes every 1 lap, giving peak $(k - 2)/2 + 1 = k/2$ (and $m/2 \le k/2$ vertically).

(b) *Unassisted robot in column 0:* Column 0 communicates with column 1 only at east contacts. Suppose robot $s$ in column 0 leaves its east contact at time $e$ (returning no earlier than $e + 1$). If $s$ turns counter-clockwise, it reaches its north contact at $\ge e + 1/4$, where an adjacent counter-clockwise robot above needs $1/4$ lap to reach its east contact (a clockwise robot above needs $3/4$; relaying further up takes $1/2 + 1/4$); relaying south takes $\ge 3/4 + 1/4 = 1$. Thus only a counter-clockwise robot directly above can deliver $s$'s post-$e$ news to an east contact before $e + 1$. By reflection, a clockwise robot can be assisted only by a clockwise robot directly below. If column 0's top robot is counter-clockwise, nothing assists it; if clockwise, follow the contiguous downward run of clockwise robots — nothing assists the bottom robot of that run.

*Horizontal transit:* Traversing between adjacent contacts on a circle takes $1/4$ lap and advances at most half a cell horizontally; crossing the $k - 2$ cells between column contacts $(0, 1)$ and $(k - 2, k - 1)$ therefore takes $\ge (k - 2)/2$ laps.

*Combining:* Post-$e$ updates from $s$ reach column $k - 1$ no earlier than $e + 1 + (k - 2)/2 = e + k/2$, leaving column $k - 1$ with staleness $\ge k/2$ immediately prior. ∎

</details>

*(Allowing stops:* The proof still holds if $e$ marks when $s$ departs its east contact — a robot permanently parked at a contact can serve only one neighbour, which takes $\ge 1$ lap to return, except for a two-robot team parked face-to-face forever, which achieves staleness 0 and disconnects any larger grid.)

*Scope limits:* With a finite radio range, optimality is proved only up to a gap and fails on very large grids (S13). Applies to full rectangles; irregular shapes often favour other patterns (S15d), honeycombs are worse (S15a), trees do not gain (S15b), and on chains only the two end robots matter (S14). Reversing directions costs zero extra deviation.

**Published same-turn rule (Acevedo et al., 2013, 2014).** All robots turn counter-clockwise with neighbours half a lap apart: peak staleness is **exactly $(k + m)/2 - 3/4$ laps for $k, m \ge 2$** (and $k/2$ on a chain). Acevedo et al. proved the upper bound $T_s \le \frac{5}{4}T + \frac{n + m - 4}{2}T$ (Eq. 6 in both papers; also quoted by Caraballo et al., 2014); showing it is achieved tightly between opposite corners is quick:

<details><summary><b>Proof</b></summary>

With counter-clockwise half-lap spacing, news takes $1/2$ lap straight through a robot, $1/4$ on a right turn, and $3/4$ on a left turn. Any simple shortest path from lower-left to upper-right traverses $k + m - 3$ interior robots, and its net (right turns $-$ left turns) depends only on its first and last steps: $+1$ for up-first/right-last, $-1$ for right-first/up-last, and $0$ otherwise. Leaving the lower-left corner just after its north contact, news exits east $3/4$ lap later or north $1$ lap later, arriving no sooner than $\frac{3}{4} + \frac{k + m - 3}{2}$ or $1 + \frac{k + m - 3}{2} - \frac{1}{4}$ — both equal $(k + m)/2 - 3/4$. ∎

</details>

Both formulas were confirmed by position-only replay across all grids up to $20 \times 20$. The ratio $\max(k, m)/(k + m - 1.5)$ equals $0.80, 0.67, 0.62, 0.56, 0.54, 0.53$ on squares $k = 2, 3, 4, 7, 11, 15$ (tending to $1/2$); on long thin strips it tends to $1$. To meet peak target $S$, alternating turns need common speed $\max(k, m)/(2S)$ instead of $(k + m - 1.5)/(2S)$.

**Stronger same-turn baseline:** With a radio range, optimized same-turn phases beat half-lap spacing (e.g., 4.96 vs. 6.21 laps on $7 \times 7$), narrowing the alternating-turn gain from ~50% to 30–35% (S13).

*Independent MIP verification:* Discretizing time into quarter-laps (where rounding meeting times down preserves feasibility) rules out any strategy with peak $\le \max(k, m)/2 - 1/4$ on $2 \times 2, 3 \times 1, 3 \times 2, 3 \times 3$, all $4 \times m$, $5 \times 1$, and $5 \times 2$; separate runs also ruled out $5 \times 5, 6 \times 6, 7 \times 7$ and $\max(k, m)/2 - 1/16$ on $2 \times 2, 3 \times 2, 3 \times 3, 4 \times 4$.

**Specific to circulating robots (not unconstrained gossip):** Under point contacts, the mirror pattern induces a 4-round periodic calling schedule needing $2\max(k, m)$ quarter-lap rounds from its worst start (vs. $2k + 2m - 3$ same-turn). Unconstrained calling schedules beat this (9 rounds vs. 10 on $2 \times 5$ with one call per 4 rounds; 7 vs. 8 on $4 \times 4$ allowing two calls; verified in `s12_opposite_turns.py`), showing part (b) relies specifically on loop kinematics.

**Attribution.** Chessboard alternating turns and the mirror phase condition are prior art (Caraballo et al., ICUAS 2014; Díaz-Báñez et al., 2017 / arXiv:1902.05107, Lemma 4 & Thm 5), as is the same-turn bound (Acevedo et al.). Published simulation figures align cleanly with our formula: 1.25 laps on $4 \times 4$ from best start (Caraballo et al., 2014); simulated mean broadcast times of 1.16 and 1.81 laps on $3 \times 3$ and $5 \times 3$ (Díaz-Báñez et al., 2017, vs. our point-contact means 1.10 and 1.67); and $\approx 0.4k$ laps on $k \times k$ (Caraballo et al., 2022, Fig. 14, vs. our $0.37\text{–}0.40k$ for $k = 4\text{–}14$). *Unread sources that may contain the 4-round schedule:* Liestman & Richards (1993), Hromkovič et al. (1995), Kortsarz & Peleg (1994), Farley & Proskurowski (1980), and Caraballo's PhD thesis ([`PRIOR_ART.md`](PRIOR_ART.md), §6b). What we claim (to our knowledge) is the exact point-contact peak $\max(k, m)/2$ and its universal lower bound across all continuous-motion strategies.

## S13. Square Grids with a Radio Range

**Setting.** Unit circles with centre spacing $D$ and radio range $R$ ($D - 2 < R < D$). Tabulated numbers use $D = 2.02, R = 0.25$ (in laps):

| Quantity | Formula | Value ($D = 2.02, R = 0.25$) |
|---|---|---:|
| $h$ (half-contact duration of mirror pattern) | $\arccos((D - R)/2)/(2\pi)$ | 0.0771 |
| $a = 2h$ (max handoff saving, same direction) | $2h$ | 0.1542 |
| $b$ (max handoff saving, opposite directions; also half-lap same-turn contact duration) | $\arccos((D^2 + 4 - R^2)/(4D))/\pi$ (for $R^2 \le D^2 - 4$) | 0.0395 |
| $A$ (max offset from tangency while in range) | $\arccos((D^2 + 1 - (1 + R)^2)/(2D))/(2\pi)$ | 0.0818 |

**S13a (Exact mirror-pattern peak).** Peak staleness is **exactly $\max(k, m)/2 - 2h$ laps** (0.1542 laps below point contacts). *Proved.*

<details><summary><b>Proof</b></summary>

Each mirror pair stays in range on $[t^* - h, t^* + h]$; diagonal neighbours overlap only while both intermediate neighbours also overlap, preserving the Cartesian block growth of S12. On $k \ge 3$ columns, news leaving the first contact at $h$ enters the next at $1/2 - h$ and reaches column $k - 1$ at $(k - 2)/2 - h$; refreshed 1 lap later, peak staleness is $(k - 2)/2 - h + 1 - h = k/2 - 2h$ (and $1 - 2h$ for $k = 2$). ∎

</details>

*(The published same-turn rule achieves $(k + m)/2 - 3/4 - b$ for $k, m \ge 2$, computed.)*

**S13b (Universal lower bound).** Whenever $A < 1/8$ ($R < 0.49$ here), no strategy with any directions beats the larger of two shortest-path bounds:
- *Corner* ($m \ge 2$): corner absence $(3/4 - A)$ plus fastest relay to the opposite corner (saving $a$ or $b$ per handoff and $A$ at the destination);
- *Outer column:* unassisted robot wait $(1 - A - 2b)$ (or $-b$ for $m = 2$, none for $m = 1$) plus fastest relay to column $k - 1$.

On the square grids below, this evaluates to **$k/2 - 2A - (2k - 3)b$**. *Proved (values computed).*

<details><summary><b>Proof</b></summary>

Every robot-to-robot leg between contact midpoints takes at least S12's time, adjusted at each handoff by $u - v \ge -a$ (same turn) or $-b$ (opposite turn). Alternate exits from column 0 taking 1 lap in S12 use $\le 2$ opposite-turn handoffs (giving $-2b$); longer multi-handoff paths inside the column save at most $a \le 2A < 1/4$ per handoff and arrive strictly later than $1 - b$. Moreover, $A < 1/8$ prevents diagonal-neighbour communication since $(1 + R)^2 < D^2 + 1 - \sqrt{2}D < (\sqrt{2}D - 1)^2$. ∎

</details>

| $k \times k$ | Mirror pattern | Universal lower bound | Gap | Same turn (half-lap) | Same turn (best phases found) |
|---:|---:|---:|---:|---:|---:|
| 2 | 0.846 | 0.797 | 0.05 | 1.211 | — |
| 4 | 1.846 | 1.639 | 0.21 | 3.211 | 2.836 |
| 7 | 3.346 | 2.902 | 0.44 | 6.211 | 4.961 |
| 11 | 5.346 | 4.586 | 0.76 | 10.211 | 7.586 |
| 15 | 7.346 | 6.270 | 1.08 | 14.211 | 10.586 |
| 31 | 15.346 | 13.006 | 2.34 | 30.211 | — |

At smaller ranges $R = 0.05$ and $0.10$, the $31 \times 31$ gap shrinks to 2.8% and 6.0% (vs. 15%). On chains, the bound is intentionally loose (3.95 vs. 5.35 at $n = 11$) because corner waves beat $n/2$ on long chains (S5b).

**S13c (Near-optimality without skipped meetings).** With alternating turns, $A < 1/8$, every pair meeting once per lap of either robot (arbitrary speed profiles), and (if $m \ge 2$) no pair going $\ge 2 - 3b - 2A$ laps (1.72 here) without meeting, peak staleness is $\ge \max(k, m)/2 - 2A$ — **within $2(A - h) = 0.0095$ laps of the mirror pattern.** *Proved.*

<details><summary><b>Proof</b></summary>

Assign each robot an unwrapped "mirror clock" advancing at speed $\le 1$ so $(\text{clock} - t)$ is non-increasing. Adjacent clocks agree at meetings up to $\pm b$ plus a constant integer lap offset; the $2 - 3b - 2A$ gap condition prevents 1-plus-3 lap loops around any 4-cycle, forcing integer offsets to sum to 0 around every cycle and hence globally shiftable to 0. Comparing opposing relays between $s$ (column 0) and $s'$ (column $k - 1$) separated by $\le 1/2$ lap cancels the non-increasing $(\text{clock} - t)$ drift terms, forcing at least one direction's staleness $\ge k/2 - 2A$. ∎

</details>

Adversarial speed-variation searches never dipped below the mirror pattern itself, suggesting the 0.0095 gap is proof slack.

**S13d (Beaten by waves on very large grids, computed).** Skipping meetings circumvents S13c: extending S5b to concentric grid rings saves 0.038 laps on 5 of every 9 handoffs, achieving peak $\le 229.4$ laps on $461 \times 461$ and $296.5$ on $601 \times 601$ (vs. 230.3 and 300.3 for the mirror pattern), crossing over near **$410 \times 410$**. **Therefore, "no strategy beats alternating turns" holds for point contacts only**; optimality for $2 \times 2$ through $410 \times 410$ with radio range remains open.

## S14. One Common Speed in a Row: Turn the Two End Robots Round

**Statement.** On any straight or winding chain of $n \ge 3$ circles at one constant common speed (one contact per lap per pair, disjoint interior arcs, arbitrary directions), peak staleness is at least $(n - L_1 - L_{n-1})/2$ laps, where $L_1, L_{n-1}$ are the per-lap contact durations of the two end pairs. At gap 0.02 and range 0.25, a contact lasts at most 0.1542 laps (opposite turns) vs. 0.0395 laps (same turn). **Reversing only the two end robots reduces the best common-speed peak from $n/2 - 0.040$ to $n/2 - 0.154$ (a fixed 0.115-lap gain for any $n$), and no direction choice does better at one common speed.** Both values are attained on straight chains. *Proved (contact widths computed).*

<details><summary><b>Proof</b></summary>

Identical to S5a: the proof relies only on one contact per pair per lap, not on travel directions, yielding $(n - L_1 - L_{n-1})/2$. ∎

</details>

*Practical magnitude:* 4.7% at $n = 5$, 2.1% at $n = 11$, 0.8% at $n = 30$, and 0.2% at $n = 100$. The gain disappears under 0.02-lap per-robot phase errors, where opposite-turn pairs lose contact (breaking at 0.0395 combined error).

## S15. Where Turning Opposite Ways Does Not Help

**S15a (Honeycombs, computed, point contacts).** On hexagonal patches of $r$ rings, alternating turns give peak $(8r - 3)/3$ laps versus $2r - 1/3$ for half-lap same-turn motion: 4.33 vs. 3.67 (24 circles), 7.00 vs. 5.67 (54), 9.67 vs. 7.67 (96), and 15.0 vs. 11.7 (216) — **18–29% worse** for $r = 2\text{–}6$ (tending to 33% if the formulas continue).

**S15b (Trees, proved).** On any tree with distinct point-contact phases and equal top speeds, peak staleness is $\ge n/2$ laps for *all* directions and strategies ($n$ = longest path length), achieved on chains by either rule. On a staircase (alternating right/up steps), alternating turns force $\ge \frac{3}{4}(n - 2) + 1$ laps for every strategy, whereas same-turn half-lap spacing attains $n/2$ (even $n$) or $n/2 + 1/4$ (odd $n$).

<details><summary><b>Proof</b></summary>

By S1, peak $\ge \max(f_{\to}, f_{\leftarrow}) + 1$; on every interior robot, forward and reverse offsets sum to 1 regardless of direction, so $f_{\to} + f_{\leftarrow} = n - 2$ and the larger is $\ge (n - 2)/2$. On an alternating staircase, every interior robot incurs $3/4$ lap in one direction and $1/4$ in the other, giving $\frac{3}{4}(n - 2) + 1$ by S1. ∎

</details>

Across 300 random trees of 5–9 circles, opposite turns were staler than same turn on 135, fresher on 7, and tied on 158 (optimal directions landed at 1.00–1.20× the lower bound).

**S15c (Irregular maps, measured).** Across 35 random maps, alternating turns (where bipartite) gave median ratio 0.99 vs. same turn (range 0.79–1.15); freely optimizing directions saved 6% median on 40 maps (8 chains) and 8% on the 35 non-chain maps (range 0–21%). On $k \times k$ squares missing one robot ($k = 5, 7, 9$), opposite turns add at most $3/4$ lap over $k/2$ and remain ahead of the published rule everywhere.

**S15d (All 55 small polyomino layouts, proved + computed).** Up to rotation and reflection, there are 55 connected layouts of 2–6 tangent circles on a square lattice. Under point contacts, equal top speeds, and arbitrary strategies (including waiting, holding, and skipped meetings), **a single constant common speed attains the global minimum peak on every single layout**: alternating turns are optimal on 36, same-turn half-lap spacing on 14 more, and 5 require flipping just one or two robots (excluding two robots parked face-to-face forever).

<details><summary><b>Proof</b></summary>

*Lower bound:* When robot $s$ leaves contact $p$ at time $e$, it reaches any other contact $q$ after the forward arc $p \to q$ and revisits $p$ after $\ge 1$ lap, followed by the shortest relay to $r$. Maximizing the minimum arrival delay $L(s, p, r)$ over $(s, p, r)$ bounds every strategy for fixed directions; minimizing over all direction assignments bounds every strategy. *Upper bound:* Explicit common-speed plans replayed from positions match this lower bound exactly on all 55 layouts. ∎

</details>

The exact same program confirms equality on all 108 7-circle and 369 8-circle layouts (across all 532 layouts of 2–8 circles: alternating turns optimal on 280, same turn only on 151, hybrid required on 101; cross-checked for 2–6 circles by two independent exhaustive solvers).

*(Row-by-row notation: `o` = circle, `.` = empty; rotate or mirror to match; "either" = both rules achieve the minimum.)*

| Circles | Least peak (laps) | Optimal rule | Layouts |
|---:|---:|---|---|
| 2 | 1.00 | Either | `oo` |
| 3 | 1.50 | Either | `ooo` |
| 3 | 1.75 | Either | `o./oo` |
| 4 | 1.00 | Opposite turns | `oo/oo` |
| 4 | 1.75 | Either | `.o./ooo` |
| 4 | 2.00 | Either | `oooo` |
| 4 | 2.00 | Same turn | `.oo/oo.` |
| 4 | 2.25 | Either | `o../ooo` |
| 5 | 1.75 | Either | `.o./ooo/.o.` |
| 5 | 1.75 | Opposite turns | `oo./ooo` |
| 5 | 2.25 | Either | `o../ooo/o..` `.o../oooo` |
| 5 | 2.25 | Same turn | `.o./ooo/o..` |
| 5 | 2.50 | Either | `..o/ooo/o..` `ooooo` |
| 5 | 2.50 | Same turn | `.ooo/oo..` |
| 5 | 2.50 | **Special plan below** | `o.o/ooo` |
| 5 | 2.75 | Either | `o../o../ooo` `o.../oooo` |
| 5 | 2.75 | Same turn | `.oo/oo./o..` |
| 6 | 1.50 | Opposite turns | `ooo/ooo` |
| 6 | 1.75 | Opposite turns | `.o./ooo/oo.` |
| 6 | 2.00 | Either | `.oo./oooo` |
| 6 | 2.00 | Opposite turns | `.ooo/ooo.` |
| 6 | 2.25 | Either | `o../ooo/oo.` `.o../oooo/.o..` |
| 6 | 2.25 | Opposite turns | `o../oo./ooo` `oo../oooo` |
| 6 | 2.25 | Same turn | `..o./oooo/.o..` |
| 6 | 2.25 | **Special plan below** | `.oo/oo./oo.` |
| 6 | 2.50 | Either | `..o../ooooo` |
| 6 | 2.50 | Same turn | `.o../.ooo/oo..` |
| 6 | 2.50 | **Special plan below** | `.o./ooo/o.o` |
| 6 | 2.75 | Either | `o.../oooo/o...` `.o../oooo/o...` `..o./oooo/o...` `.o../.o../oooo` `.o.../ooooo` |
| 6 | 2.75 | Same turn | `..o./.ooo/oo..` `..o./..oo/ooo.` |
| 6 | 2.75 | **Special plan below** | `o.o./oooo` |
| 6 | 3.00 | Either | `o../ooo/o.o` `.ooo/.o../oo..` `oooooo` |
| 6 | 3.00 | Opposite turns | `o..o/oooo` |
| 6 | 3.00 | Same turn | `...o/oooo/o...` `..oo/.oo./oo..` `.oooo/oo...` `..ooo/ooo..` |
| 6 | 3.00 | **Special plan below** | `oo./o../ooo` |
| 6 | 3.25 | Either | `o.../o.../oooo` `o..../ooooo` `..oo/ooo./o...` |
| 6 | 3.25 | Same turn | `o.oo/ooo.` `.ooo/oo../o...` |

The five hybrid layouts (`+` = counter-clockwise, `-` = clockwise; common speed, starting at East/North/West/South):

```text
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

*(Checked against the polyomino counts 1, 2, 5, 12, 35, 108, 369; finite radio ranges yield lower peaks and may prefer different plans.)*

**Practical rule of thumb:** Use alternating turns on complete square rectangles; consult the table for small non-rectangular shapes (shapes wrapping around corners often prefer same-direction turns); do not expect gains from alternating turns on honeycombs, chains, or trees; on irregular graphs, let the planner compare.

## S16. When Published Max-Consensus Surely Connects the Team

**Statement.** Under published max-consensus (meeting robots both adopt the larger of their two speeds) on a connected graph with zero errors and feasible maximum preferred speed $W$: if a *unique* robot prefers $W$ and no other preferred speed forms a small rational ratio with $W$ (for same-turn unit circles at gap 0.02, range 0.25: $1:5, 1:4, 1:3, 1:2, 2:3$; opposite turns exclude more ratios — see [`PROTOCOL.md`](../online/docs/PROTOCOL.md), §5), then every robot reaches $W$ in finite time and the team stays connected forever from any directions and initial phases. *Proved (excluded ratio list computed).*

<details><summary><b>Proof</b></summary>

Speeds are non-decreasing over a finite set and therefore stabilize. Suppose a robot at $W$ still borders a neighbour at $v < W$. If $v/W$ is irrational, their phase pair visits every neighbourhood on the torus, forcing a meeting (contradiction). If $v/W = p/q$ in lowest terms, $qx - py \pmod 1$ stays constant; whenever $qx - py$ spans $\ge 1$ across the contact region, they must meet — which fails only for the excluded ratios. Hence all robots reach $W$, and every link that transmitted $W$ meets once per lap forever, forming a connected spanning subgraph. ∎

</details>

**Failure modes when hypotheses fail:**
- *Ties:* Two robots tied at $W$ never update each other and stay permanently split if out of phase.
- *Small ratios:* A neighbour at $W/2$ can pass the contact zone out of phase forever.
- *Errors:* Speed adoption happens right at the rim of radio range, so any tiny slip breaks contact.

*Measured (11-robot noiseless chains):* On the IROS 0.1 mHz grid, 177/300 connected by 2,000 laps (108 split by ties, 15 locked at excluded ratios); with continuous speeds, 300/300 connected (confirming [`PROTOCOL.md`](../online/docs/PROTOCOL.md), §5). Note that "finite time" can still be long ($1/d$ laps for speed difference $d$; a 40-robot opposite-turn grid with top speeds differing by $10^{-5}$ had not connected after 40,000 min).

## S17. Large Square Grids: One Common Speed Is Not the Cheapest Way to the Freshest News

**S17a (Radio range, saved plans).** Alternating turns, gap 0.02, range 0.25, preferred speeds $U[0.35, 1.5]$ normalized by $W = \max w_i$, lower limit $\min(w_i, 0.27W)$. At the mirror pattern's own peak, selected interior robots complete 1 lap per 2 laps of the border (at looser peaks, lap counts span 1–3, 1–4, and 2–7). `s17_plans.npz` holds 34 verified plans. Medians normalized by ideal max-consensus, compared against an equally stale alternating-turn common speed:

| Grid | Teams | Peak (multiples of mirror peak) | Wave plan | One common speed | Ratio, median (worst) |
|---|---:|---|---:|---:|---:|
| $15 \times 15$ | 10 | **1.0000** (guaranteed 1.0045) | 0.917 | 0.989 | **0.93** (0.95) |
| $21 \times 21$ | 3 | **1.0000** (guaranteed 1.0032) | 0.845 | 0.992 | **0.85** (0.86) |
| $15 \times 15$ | 12 | 1.41 | 0.372 | 0.530 | 0.70 (0.75) |
| $21 \times 21$ | 3 | 1.39 | 0.302 | 0.539 | 0.57 (0.58) |
| $15 \times 15$ | 6 | 2.02 | 0.158 | 0.508 | 0.30 (0.32) |

Thus, **even at the mirror pattern's own peak, wave timetables cut deviation by 7% ($15 \times 15$) and 15% ($21 \times 21$)** (0% at $7 \times 7$, $< 1\%$ at $11 \times 11$). *"Guaranteed"* covers simultaneous 0.015-lap fixed phase errors and 2% range shrinkage (validated empirically across random and extremal error placements on all 34 plans; not a written proof).

**S17b (Exact point-contact counterexample to S4 on grids, computed).** Placing top-speed robots on the outer frame, spaced grid rows/columns, and both diagonals — with interior robots hung as vertical wave chains dropping whole laps (`half_speed_timetable.py`) — attains the exact S12 minimum peak $k/2$ at **0.898× common-speed deviation on $41 \times 41$ and 0.826× on $61 \times 61$** (and 0.72× on $151 \times 151$). Any common speed matching peak $k/2$ must run at $W$ (cost 1). **Thus S4 fails on square grids even with point contacts and zero slack.** *(Scaling frame width, spacing, and $K$ as $\sqrt{k}$ should drive the ratio down as $1/\sqrt{k}$; checked for listed sizes, not proved.)*

*Trade-offs and caveats (measured):*
- Only the *global peak* stays unchanged: interior pairs see older news (14% of $15 \times 15$ robots by up to 1.5 laps; ~25% of $21 \times 21$ by up to 2.5 laps), raising all-pairs mean staleness by 7% and 13%.
- Requires slow-preferring robots: a $15 \times 15$ team with all $w_i > 0.6W$ showed zero gain up to $1.4\times$ peak (none at all above $0.8W$).
- Hard margin cliff: at 0.02-lap errors, peak jumps to 1.2–2.2× guarantee (common speed stays $\approx 1.1\times$); at 0.03 laps, most plans break.
- Smaller grids need more slack: $11 \times 11$ wins clearly from ~1.4× peak (25/28 teams), $7 \times 7$ from ~1.75× (28/30; 18/30 at 1.6×). See [`PLANNER.md`](PLANNER.md) for current planner benchmarks. *(Search script omitted; saved plans are verified position-only here.)*

## S18. The Four Loops of Fig. 9 of the IROS Paper

*(Position-based computation and official Robotarium simulation — **simulation, not hardware**.)* Four ellipses fitted to the photograph in Fig. 9 (not the authors' trajectories) with an assumed 0.30 m communication range form a $2 \times 2$ cycle ($1\text{–}2\text{–}3\text{–}4\text{–}1$). All four robots face the same way in the six photos of Fig. 9 (the text does not state directions). Reversing robots 2 and 4 with coordinated phases at identical lap speeds:

| Staleness (laps): same direction $\to$ robots 2 & 4 reversed | Time mean | Peak |
|---|---|---|
| Ideal point kinematics (best starts found) | $1.03 \to 0.54$ | $1.17 \to 0.85$ |
| **Official Robotarium simulator (12 noisy teams, coordinated phases)** | **$1.03 \to 0.55$** | **$1.18 \to 0.85$** |
| Same, 12 additional teams with an independent second controller | $1.03 \to 0.55$ | $1.17 \to 0.85$ |

In simulation, median mean staleness drops to **0.53×** and peak to **0.72×** across all 24 teams with identical deviation (ratio 1.000) and zero simulator errors (minimum centre separation 0.201 m). *(Computed runs use raw fitted gaps 0.20–0.22 m; simulator runs shift centres by $\le 2$ cm to uniform 0.22 m gaps; see [`robotarium/README.md`](../robotarium/README.md).)* This complements max-consensus rather than replacing it, applying the known S12 pattern.

**Requirements and sensitivity:**
- *Coordinated phases:* Computed offline from loop geometry. Starting from random phases and adopting relative phase upon speed consensus converged to the table values in 47/48 noisy runs (one reversed team's two halves never met within 780 s); reversed teams connect slightly later (median 92 and 139 s vs. 67 and 83 s across the two controllers; kinematic estimate ~5% vs. 3% unconnected at 13 min, ~1% at 50 min).
- *Without coordinated phases, gain is luck:* Under published max-consensus from 1,000 random kinematic starts, both modes split roughly 50/50 into good and poor clusters (same turn: 1.04–1.1 vs. 1.6–2.2; reversed: 0.55–0.7 vs. 1.4–1.65); in simulation, only 4/12 same-turn and 3/10 connected reversed teams landed in the good cluster.
- *Phase errors:* Reversed teams hold $\le 0.58$ mean / $\le 0.89$ peak up to 0.03-lap error ($\le 0.90$ peak across 300 kinematic draws); at 0.05 laps, 1/12 drops a contact (mean 1.40). Same-turn teams tolerate up to 0.07 laps at nearly double the staleness.
- *Geometry perturbations:* Shifting centres $\le 4$ cm and half-axes $\le 10\%$ (gaps 0.16–0.29 m) kept reversed mean $\le 0.604\times$ on 599/600 recomputed maps (and $\le 0.58\times$ on 12 noisy simulator maps using the *original* phases).
- *Other direction choices:* The remaining six direction combinations give peak 1.05–1.12 and mean 0.80–0.87.
- *Intra-lap speed modulation (same turn):* Gains at most ~6% in mean staleness (8-team search).
- *Larger block ($4 \times 2$, 12 simulated teams):* Mean $1.83 \to 1.34$ (0.73×), peak $2.17 \to 1.84$ (0.85×).
- *Clearance:* Opposite-turn pairs pass side-by-side (in range 16% vs. 9% of the lap); clean down to 0.16 m gap, proximity violations at 0.15 m (using 0.22 m phases).

**Communication-range sensitivity** (ideal kinematics, exact best starts found via `s18_four_loops.py`; circles radius 0.30 m):

| Configuration | Peak (same $\to$ 2 & 4 reversed) | Time mean (same $\to$ 2 & 4 reversed) |
|---|---|---|
| Range 0.24 m | $1.22 \to 0.93$ (×0.76) | $1.08 \to 0.62$ (×0.58) |
| Range 0.33 m | $1.15 \to 0.82$ (×0.71) | $0.90 \to 0.51$ (×0.57) |
| Range 0.35 m | $1.14 \to 0.80$ (×0.70) | $0.88 \to 0.50$ (×0.56) |
| Range 0.36 m | $0.99 \to 0.79$ (×0.80) | $0.74 \to 0.49$ (×0.66) |
| Range 0.38 m | $0.95 \to 0.78$ (×0.82) | $0.70 \to 0.47$ (×0.67) |
| Range 0.39 m | $0.93 \to 0.77$ (×0.83) | $0.49 \to 0.44$ (**×0.89**) |
| Range 0.40 m | $0.92 \to 0.75$ (×0.82) | $0.48 \to 0.43$ (**×0.90**) |
| Perturbed ellipses (5 draws, range 0.30 m) | $1.16\text{–}1.18 \to 0.82\text{–}0.86$ | $0.93\text{–}1.03 \to 0.52\text{–}0.55$ |
| Four equal circles (gap 0.16 m, range 0.30 m) | $1.13 \to 0.78$ (×0.69) | $0.89 \to 0.47$ (×0.53) |
| Same, range 0.32 m | $0.98 \to 0.76$ (×0.78) | $0.48 \to 0.44$ (**×0.92**) |
| Four equal circles (gap 0.32 m, range 0.46 m) | $1.11 \to 0.78$ (×0.70) | $0.87 \to 0.47$ (×0.54) |
| Same, range 0.48 m | $0.97 \to 0.76$ (×0.79) | $0.47 \to 0.44$ (**×0.93**) |

Near the threshold where excess range reaches ~half a loop radius, optimal same-turn phases become fragile (losing contacts under 0.02-lap errors); restricting to 0.02-lap-robust phases (`four_loops.py places`) keeps same-turn means at ~0.86 (0.39 m) and ~0.69 (0.40 m) vs. 0.48 and 0.45 reversed. At 0.24 m (2 cm above gap), reversed teams lose contacts under 0.02-lap errors (safe from 0.25 m onward). *Untested:* hardware, wheel slip, halts, dropped messages; all phases are heuristic search results.

## S18b. The Two Crossing Loops of Fig. 4 of the IROS Paper

*(Computation and official Robotarium simulation — **simulation, not hardware**.)* Fig. 4 depicts two crossing loops (a square and a diamond) as a methodological illustration. Reading geometry from the drawing (range = 0.24 square sides) at equal lap rates and reversing one robot:

| Staleness (laps): same direction $\to$ one reversed | Peak | Time mean |
|---|---|---|
| Ideal point kinematics (exhaustive over starts) | $0.90 \to 0.64$ | $0.40 \to 0.22$ |
| **Official Robotarium simulator (12 noisy teams, near coordinated phases)** | **$0.90 \to 0.64$** | **$0.41 \to 0.23$** |

Opposite turns enable rendezvous at *both* intersections per lap rather than one, holding across all 12 noisy runs at identical deviation (rounded corners and collision-safe phases add 0.01 laps to the mean; see [`two_loops.py`](../robotarium/two_loops.py) and [`turn_round.py`](../examples/turn_round.py)).

- *Range sensitivity:* $0.93 \to 0.67$ (range 0.16), $0.92 \to 0.66$ (0.18), $0.87 \to 0.62$ (0.30); almost gone at 0.12 ($0.95 \to 0.93$).
- *Phase-error tolerance:* Worst peaks under 0.02-lap error are 0.65 (reversed) vs. 0.91 (same); under 0.05-lap error, 0.89 vs. 0.95.
- *Random starts are unsafe:* Kinematical random starts with unequal speeds drop median peak $0.94 \to 0.65$ (64% full gain), but equal-speed starts never meet in 74% (reversed) vs. 48% (same). With physical robot bodies, random starts cause collisions or push robots out of the arena ([`robotarium/README.md`](../robotarium/README.md)).
- ***Not universal for crossing loops:*** Among 196 random twice-crossing loop pairs with overlap share $< 0.3$, reversing one robot lowered peak in 195 (median 0.81–0.86×; +0.3% in 1; across 71 pairs in `s18_four_loops.py`, median 0.83–0.86× and never worse by $> 1\%$). With deeper overlap or mismatched sizes, reversing was *worse* in 41/200 pairs — always let the planner test both.

---

## 2. What May Be Said About 11 Robots (the Size of the IROS Paper)

*(All measured.)* **Setup:** 11 unit circles in a chain, gap 0.02, range 0.25, preferred speeds $U[0.35, 1.5]$ mHz, speed limits $[\min(0.4, w_i), 1.5]$ mHz (allowing waves to sprint slightly above $\max w_i$). Centralized steady-state schedules (start-up, noise, and faults live in `online/`).

**With robustness margins** (80 random teams, 1% lap fixed phase offset per robot, 2% range shrinkage, free travel directions on both sides, compared at *guaranteed* peak staleness; a wave *win* requires $\ge 1\%$ lower deviation using unequal lap counts):

| Teams (of 80) where waves win; allowed peak vs. ideal max-consensus | ×1.05 | ×1.10 | ×1.20 | ×1.25 | ×1.30 |
|---|---:|---:|---:|---:|---:|
| **Shipped planner** (~8 s/case), vs. constant common speed | 4 | 15 | 68 | 78 | 79 |
| …vs. common-lap baseline allowed intra-lap speed variation | 0 | 9 | 62 | 69 | 78 |
| Straight repetition, vs. constant common speed | 4 | 11 | 70 | 75 | 79 |
| …vs. intra-lap varying baseline | 0 | 6 | 64 | 73 | 78 |
| Second study (longer searches), vs. constant common speed | 5 | 24 | 68 | 77 | 79 |
| …vs. intra-lap varying baseline | 0 | 17 | 64 | 74 | 79 |
| Second study with 2% lap margin (vs. either baseline) | — | — | 62 | 74 | 79 |

> **One-sentence summary (conservatively taking the minimum across all three studies):** *"In our calibrated 11-robot chain setting across 80 random teams with 1% lap timing and 2% radio-range margins and free directions on both sides, centrally planned express waves reduce team deviation by at least 1% relative to the best constant common speed at equal guaranteed peak staleness in **68, 75, and 79 of 80 teams** (62, 69, and 78 against a baseline allowed intra-lap speed variation) at 20%, 25%, and 30% extra staleness above ideal max-consensus."*

- *By mean staleness:* Waves win in 78, 80, and 80 of 80 at ×1.20, ×1.25, and ×1.30 against either baseline (second study: 76, 78, 80 and 75, 76, 80; repetition: 79, 80, 80).
- ***Hard margin cliff:*** Pushing a single pair 2% past the stated error bound (~0.0002 extra laps) at one meeting spikes peak staleness by 23% median (up to 45%); allowing all errors to overrun by 2% inflates the guaranteed peak by 60–130% or breaks it outright (whereas uniform 2× offsets across the team raise the median by only 0.5–0.8% unless hitting a critical meeting). A common speed barely notices.
- *Directions at 2% margin:* Opposite-turn pairs break contact at 0.0387 combined error (98% range), so 2% per-robot margins exclude opposite turns for common speeds (and waves were not searched with opposite turns at 2%).
- *Hold-out stability:* `python checks/paper_setting_planner.py table` prints the saved table. On the 41 strictly held-out teams (excluding 39 inspected during tuning), wins are 36, 40, and 41; on 20 fresh teams, the second study won 15, 17, 19 (and 14, 17, 18 vs. the second baseline).
- *Did we miss much better plans?* At ×1.10 (no margins), three independent searches (two separate from the planner) converged identically on 6/6 teams (0.79–0.83× ideal max-consensus, equal lap counts). At ×1.30, much longer searches saved 2% more median (up to 14%), though neither is a proof.
- *Point-contact contrast:* With point contacts, plain S2 waves still lose to a common speed in 12% of 400 random 11-robot teams at 55% extra staleness and 3% at 73% (Section 1).

**Robot-to-loop assignment ("who drives where").** *Applicable only when loops are interchangeable and preferred speeds belong to robots rather than loops* (**not** Cha and Shell's problem, where loop revisit rates are fixed). One common speed gains nothing from reassigning robots, whereas express waves benefit because interior loops sprint more often. [`who_drives_where.py`](../examples/who_drives_where.py) places the two slowest robots at the chain ends, plans, prices each robot–loop pairing, solves linear assignment, and replans:
- Across 16 fresh teams (×1.30, both margins, six 5-CPU-s plans per side): **22% lower median deviation** (range 2–42%, lower in 16/16), dropping median ratio vs. common speed from 0.81 to 0.61.
- Initialization matters: starting from the arbitrary input order saved only 9% median across 8 earlier teams (and worsened 1 by 2%), motivating the end-placement warm start before drawing the 16 fresh teams.
- Independent zero-margin scripts beat input order on 32/32 teams at ×1.30 and ×1.50 (19–37% median, 1–49% range; even keeping the best of 8 random permutations saved 15% and 11%).

**Zero-margin fragility:** Without a timing margin (range reserve only), 1% fixed phase offsets broke 142/144 draws across 12 wave plans (median staleness 1.8× target), and even 0.2% broke 85/144 draws (`late_robots.py`), while full-range plans failed under 0.1% range shrinkage (only 4/31 stayed within 1% of target at ×1.20). Centered common speeds stayed unaffected.

## 3. Open Questions

- *Chains:* A tight deviation lower bound for finite contact regions (needed to bound suboptimality of region waves, S9).
- *Chains:* Exact optima for $K > 2$, an analytical bound tighter than factor ~2, and whether S9's 11-robot gap lies in the plans or the bound.
- *Chains:* Exact boundary $K = 2$ (where S4 stops): is a common speed optimal on long chains? (It is not on all short or 11-robot chains, S9.)
- *Grids with radio range:* Exact minimum peak between S13's lower bound and the mirror pattern for $2 \times 2$ through ~$410 \times 410$.
- *Grids:* Any deviation lower bound to benchmark S17, plus a proof that S17b's frame loses zero time and drives deviation share to 0.
- *Grids:* Checking the five unread gossip/patrol references listed in S12.
- *Small polyomino layouts:* Does a constant common speed with optimal directions *always* attain the S15d lower bound? (Verified up to 8 circles.)
- *General graphs:* Separate routes for the two waves (S10b), plus the conjectures in S2 and S9.
- *Single-base reporting* (differing from Cha and Shell's all-pairs metric): When updates only need to reach one chain endpoint, waves already save 10–20% deviation at $1.02\text{–}1.2\times$ minimum age, ~40% at $1.3\times$, and ~70% at $2\times$ (medians across two independent 11-robot programs; only a few percent if the base sits in the middle). Sink-directed waves are known ([`PRIOR_ART.md`](PRIOR_ART.md), §6); lossy radios, trees, and decentralized protocols remain unexplored.
- *Question for the IROS authors:* Does a preferred lap rate belong to the robot or to its loop?
- *Unread literature:* Full texts of Yu & Hsieh (2020) and the remaining references in [`PRIOR_ART.md`](PRIOR_ART.md), §8.

## 4. Running the Verification Scripts

Requires Python 3 with `numpy` and `scipy`, plus a C++ compiler for S9, S18, Section 2, and planner grid benchmarks. Run from the repository root:

```bash
python checks/run_all.py                       # runs all 25 checks at default scale (~6–12 min)
python checks/s2_s6_timetable.py 1200 7        # example: single check with larger scale and custom seed
```

**Independent design:** Verification scripts do *not* import the planner (except `paper_setting_planner.py`, `grids_planner.py`, `late_robots.py`, and `who_drives_where.py`, which audit planner outputs from the outside). Staleness is always measured directly from positions (`player.py`, cross-checked `circle_world.py`, `grids_player.py`, and exact quarter-lap counting in `circle_grids.py`). Zero contradictions were observed across all runs below.

| Script | What it verifies | Largest run executed |
|---|---|---|
| `s1_floor.py` | S1 on chains (regions & points), attacked by hill-climbing | 60 chains (lowest found / floor = 1.0000) |
| `s2_s6_timetable.py` | S2 across every hub; S6 and its scaling example | 1,200 trees, 8,391 timetables; 6,000 chains |
| `s3_s4_deviation.py` | S3 & S4 attacked via annealing; S3-tight teams ($K = 3\text{–}8$); S4 counterexamples when hypotheses drop | 48 & 96 chains (ratios 1.44 & 1.0000) |
| `s5_regions.py` | S5a, S5b, and both boundary counterexamples | 400 teams, 200 chains |
| `s7_exact_rates.py` | S7(a–c) and cost table (count > 200 adds $n = 300, 1{,}000$) | 400 teams |
| `s8_any_limits.py` | S8 across speed-limit spreads up to 1:25 | 1,200 teams, 12,379 timetables (max 0.95× bound) |
| `s9_certificate.py` | S9 replay & recomputation; prints Section 1 second table (13–28 s, 1 core) | All listed teams |
| `s9_limits.py` | S9 integer-potential verification of 11-robot bounds + plan replay (~12 s) | 90 bounds, 90 plans |
| `s10_s11_graphs.py` | S10a (including two-4-cycle counterexample), S11 | 60 graphs, 600 timetables |
| `relay_trees.py` | S10b table and parallel-chain failure example | 200 graphs/row (~5 min) |
| `waves_or_one_speed.py` | Section 1 first table and team-to-team variance | 400 teams/cell |
| `circle_world.py` | S5 circle table; 11- and 30-robot distributions | 1,000 & 250 teams |
| `s12_opposite_turns.py` | S12 exact peaks, same-turn corner path, outer-column enumeration, MIP checks, and unconstrained call schedules | Grids up to $20 \times 20$; MIP on 10 grids |
| `s13_radio_range.py` | S13 peaks, lower bounds, speed-variation attack, $461 \times 461$ waves (`large_grid_waves.py`) | 40 (grid, gap, range) configs |
| `opposite_turns.py` | Common speed with alternating turns on grids & chains (`grids_phases.cpp`) | Grids 16–225, chains 11 & 30 |
| `s14_end_robots.py` | S14 on straight and winding chains with free directions/phases | 16 chains |
| `s15_other_layouts.py` | S15a–c: honeycombs, staircases, exhaustive tree directions, missing-robot grids | 300 trees |
| `s15_small_layouts.py` | S15d exhaustive polyomino enumeration & verification; prints table and 5 hybrid plans | 532 layouts (2–8 circles) |
| `s16_max_consensus.py` | S16 excluded ratios; 11-robot chains with/without ties | 600 teams |
| `s17_large_grids.py` | S17 saved plans (nominal & perturbed) + explicit `half_speed_timetable.py` | 34 plans; $41 \times 41$ & $61 \times 61$ |
| `s18_four_loops.py` | S18 all 8 direction choices, errors, ranges, perturbed ellipses, equal circles; S18b ranges, errors, random crossing pairs | Grid $1/60$ lap ($1/96$ at 0.36 m); $1/2000$ lap for 2 loops, 120 pairs |
| `paper_setting_planner.py` | Section 2 margin benchmark | 80 teams, 1,280 cases (2.3 CPU h) |
| `late_robots.py` | Section 2 range-only-margin fragility test | 4 teams, 12 plans, 432 draws |
| `grids_planner.py` | Grid benchmarks in [`PLANNER.md`](PLANNER.md) | 16–225 robots, 5 teams each, 160 cases |
| [`../robotarium/four_loops.py`](../robotarium/README.md), [`two_loops.py`](../robotarium/README.md) | S18 & S18b in official Robotarium simulator (not in `run_all.py`) | 302 runs (all rechecked); 72 runs (18 rechecked) |
| [`../examples/who_drives_where.py`](../examples/who_drives_where.py) | Robot-to-loop assignment (§2; not in `run_all.py`) | 16 teams (16 CPU min) |

**Omitted exploratory scripts** (not re-run by `reproduce.sh`):
- *S9:* Quarter-lap grid search; generators for `s9_certificate.npz` and `s9_limits.npz` (the saved certificates and plans themselves *are* verified); 3–5 robot and radio-range bounds.
- *S12 / S13d / S16:* MIP checks for $\ge 5 \times 5$ and $1/16$-lap steps; S13d exploratory searches; the near-tie 40-robot grid draw.
- *S15:* S15c irregular-map generator; the two independent cross-checking solvers for S15d.
- *S17:* Generator for `s17_plans.npz` (saved plans *are* verified); interior-pair aging, high-speed-preference teams, $7 \times 7$ / $11 \times 11$ sweeps, and $> 61 \times 61$ variants.
- *S18 / S18b:* 1,000-start kinematic sweep, intra-lap modulation search, 600-start S18b sweep, and the extra 260 crossing pairs.
- *Section 2:* Second extended study, beyond-margin cliff test, zero-margin full-range test, long ×1.10/×1.30 searches, and the 8- and 32-team assignment runs.
- *Section 3:* The two single-base-reporting scripts.
