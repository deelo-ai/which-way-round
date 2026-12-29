# Which Way Round, and When to Hurry

**Fresher information for robots patrolling fixed loops.** A companion to J. Cha and D. A. Shell, *Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets* (IROS 2026). Prepared for Dylan A. Shell by Dylan Lowry, Christmas 2026.

**[Read the paper (`which-way-round.pdf`)](which-way-round.pdf)** (8 pages) · [Where to go from here](#where-to-go-from-here)

<img src="docs/media/four_loops.gif" width="830" alt="Animation: four robots on four loops, comparing all robots travelling in the same direction against reversing robots 2 and 4. Below, the staleness of the oldest information in each team: 1.03 laps on average versus 0.55. Simulation of ideal motion, not hardware.">

## The Simplest Finding

Our simplest observation starts from a parenthetical remark in Section III of Cha and Shell (IROS 2026): robots travel only forward along their loops, *"though this may be chosen to be either clockwise or anticlockwise."* In the hardware photographs of their Fig. 9, all four robots travel in the same direction.

We simulated four loops fitted to those photographs in the official Robotarium simulator (with motion noise) and reversed the travel direction of two diagonally opposite robots (robots 2 and 4). With this change, all four robots converge near the center at nearly the same point in each cycle. Holding lap speeds unchanged, the **staleness** (the age of the oldest information any robot holds about any other) drops from **1.03 to 0.55 laps** on average and from **1.18 to 0.85 laps** at its peak (where one lap is the duration of a single loop). Staleness decreased across all 24 random teams tested.

**Important caveats — nothing here has run on physical hardware.** Whether this improvement carries over to real robots depends primarily on three factors:

- **Loop geometry:** Our loops are ellipses fitted to the photographs, not the authors' exact trajectories.
- **Communication range:** We assumed a 0.30 m range; near 0.40 m, most of the advantage disappears (computed).
- **Coordinated starting phases:** Robots must align to agreed starting positions along their loops; starting from arbitrary phases yields improvements only by chance.

Wheel slip, dropped messages, and halted robots were not modelled on these loops. Note also that choosing travel directions complements **max-consensus** (where meeting robots adopt the faster of their two speeds); the hardware run in Fig. 9 used couriers and is not a direct comparison.

## Four Main Findings

Throughout this repository:
- **Staleness** (referred to as *age of the oldest news* in some tables) is the IROS paper's system information staleness: the age of the oldest update any robot holds about any other.
- **Deviation** is the sum across all robots of $|\text{actual speed} - \text{preferred speed}|$.
- **Slowed common speed** (the baseline competitor) assigns every robot one shared lap rate, slowed down until its staleness matches ours, using the same travel directions.

1. **On a square patrol grid, alternating travel directions is optimal.** When neighbouring robots mirror each other (alternating clockwise and counter-clockwise like a chessboard) and move at top speed, peak staleness on a $k \times m$ grid is at most $\max(k, m)/2$ laps, and no strategy can improve on this (proved). By contrast, the published same-direction rule (Acevedo et al., 2013) requires $(k + m)/2 - 3/4$ laps ($k, m \ge 2$).

   *Conditions:* Equal circles, continuous motion (no stopping), and point-contact communication (exchanging information only at points of closest approach). With a finite communication range, the true optimum is open, but alternating directions beats the best same-direction schedules we found by **30–35%**. This is not a universal rule: on honeycomb lattices, alternating directions actually increases staleness.

2. **Along a chain of robots, the cost of fresh information does not grow with team size.** Under an **express wave** schedule, each robot speeds up only while relaying a wave of updates and completes whole laps near its preferred speed in between. Achieving staleness a fraction $\varepsilon$ above the theoretical minimum then incurs a total team deviation of at most $6W/\varepsilon$, where $W$ is the top speed (proved). At 10% extra staleness, a team of 10,000 robots deviates by $17.5W$ under express waves, compared to $3{,}034W$ for a slowed common speed ([medians](paper/figures/fig4_price.png)).

   *Conditions:* Point contacts spaced half a lap apart on each interior loop. At 10% extra staleness, waves beat a common speed starting around 40 robots. When less than one extra lap of staleness is permitted, no strategy beats a single common speed (proved).

3. **Planned express waves already pay off at the IROS paper's team size.** On a chain of 11 robots with a finite communication range, allowing 30% higher peak staleness than ideal max-consensus cuts median team deviation to **0.52×** max-consensus under express waves, versus **0.62×** for a slowed common speed. At double the staleness, deviation drops to **0.15×** versus **0.54×** (medians over 80 random teams).

   *Conditions:* Speeds and communication range follow our calibration rather than the authors' unpublished data. Waves reduce deviation by at least 1% relative to the slowed common speed in **68 of 80 teams** at 20% extra staleness and **79 of 80** at 30%. At 10% extra staleness or less, slowing everyone to a common speed is the better choice. These plans include a timing margin tolerating up to 1% of a lap of phase error, but no more.

4. **Central planning is not required.** On square grids, robots can discover alternating travel directions purely through local meetings. Along a chain, robots can agree on a decentralized whole-lap timetable whose median deviation is **0.60×** that of an equally stale common speed — even when 40% of meetings fail independently.

   *Conditions:* Grid direction discovery requires reliable communication and some speed reserve. On chains, all robots travel in the same direction, and 32 of 200 teams briefly exceed 10 hours of staleness (versus 15 with the common-speed baseline). None of our methods handle 40% message loss occurring in sustained bursts.

**A practical repair to max-consensus.** In our model of the IROS paper's teams, [four local additions to max-consensus](online/README.md#a-practical-repair-to-max-consensus) keep information flowing across the entire team in **299 of 300 teams** instead of **188 of 300**, mainly by resolving cases where multiple robots tie for the fastest preferred speed. Note: if some neighbours travel in opposite directions, omit the "trim" addition.

**Relationship to prior work.** Alternating travel directions on grids (Caraballo et al., 2014; Díaz-Báñez et al., 2017) and paired counter-propagating waves for duty-cycled sensors (Lu et al., 2005; Keshavarzian et al., 2006) were known previously. To our knowledge, what is new here is: (i) the exact staleness formula and universal lower bound for alternating turns on grids, (ii) whole-lap express waves for robots that cannot stop, and (iii) matching bounds on the speed-deviation cost of fresh information. See [Prior Art](docs/PRIOR_ART.md) for a full accounting of credits and debts.

## Where to Go from Here

- **2 minutes:** Read page 1 of [the paper (`which-way-round.pdf`)](which-way-round.pdf).
- **20 minutes:** Experiment interactively by reversing robots yourself — open [`demo/index.html`](demo/index.html), click *Download raw file*, and open it locally in any browser (works completely offline).
- **An afternoon:** Follow [the guided tour](docs/TOUR.md) (one command per component), then test [the planner](docs/PLANNER.md#the-team-file) on your own loop geometries.
- **On the Robotarium:** Try [`robotarium/four_loops.py`](robotarium/four_loops.py) — a standalone upload script requiring two runs under 14 minutes each. [The setup guide](robotarium/README.md#with-your-own-loops-and-range) explains how to plug in your own loops and range, and what to check with the Robotarium operators beforehand.

## Repository Layout

| Folder | Contents |
|---|---|
| [`paper/`](paper) | LaTeX source for the PDF, figure scripts, and [provenance of every number in the paper](paper/NUMBERS.md) |
| [`docs/`](docs) | [Research log](docs/RESEARCH_LOG.md), [complete theorem statements and proofs](docs/STATEMENTS.md), [prior art](docs/PRIOR_ART.md), [guided tour](docs/TOUR.md), and [planner manual](docs/PLANNER.md) |
| [`expresswaves/`](expresswaves), [`cpp/`](cpp), [`examples/`](examples), [`tests/`](tests) | The centralized express-wave planner, C++ search core, examples, and test suite |
| [`online/`](online) | Decentralized (leaderless) protocols and simulators |
| [`robotarium/`](robotarium) | Three standalone Robotarium upload scripts and simulated study results |
| [`gcs/`](gcs) | Small study planning express waves via Graphs of Convex Sets (GCS) |
| [`checks/`](checks) | Verification programs that stress-test and attempt to break each claim |
| [`demo/`](demo) | Standalone interactive browser visualization |

To verify the repository, run `./reproduce.sh quick` (samples every component in 10–20 minutes) or `./reproduce.sh full` (reproduces nearly everything in ~11 hours). Both require Python 3.9+, a C++ compiler, and network access ([details](docs/TOUR.md#checks-paper-and-tests)).

## Limitations and Open Questions

- **No human peer review yet.** This project was developed with AI assistance and checked via independent verification programs and automated reviewers. Seven potentially relevant sources [were not accessible in full](docs/PRIOR_ART.md#8-what-was-searched--and-what-could-not-be-read), which could affect novelty claims.
- **No access to the IROS code or raw data.** We worked solely from the published paper. Role-based couriers are excluded from headline comparisons because our re-implementation connects too few teams.
- **Full experimental record.** Everything we tested, what failed, mistakes we corrected, and open problems are documented in the [Research Log](docs/RESEARCH_LOG.md).

Three questions can only be answered by the authors of the IROS paper:
1. Does reversing two robots produce the same staleness reduction on real hardware with your actual loops and communication range?
2. Is a preferred lap rate an intrinsic property of a robot, or of the loop it patrols?
3. Did all pairs of robots stay connected throughout the ten max-consensus runs in Fig. 8? ([A disconnected team may not be visible in that plot](online/docs/SIMULATOR.md#4-teams-that-never-connect-and-why).)

Licence: [MIT](LICENSE).
