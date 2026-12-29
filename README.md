# Which way round, and when to hurry

**Fresher news for robots on fixed loops.** A companion to J. Cha and D. A. Shell, *Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets* (IROS 2026). Made for Dylan A. Shell by Dylan Lowry, Christmas 2026.

**[The paper](which-way-round.pdf)** (8 pages) · [Where to go from here](#where-to-go-from-here)

<img src="docs/media/four_loops.gif" width="830" alt="Animation: four robots on four loops, once all turning the same way and once with robots 2 and 4 turned round. Below, the age of the oldest news in each team: 1.03 laps on average against .55. Simulation of ideal motion, not hardware.">

**The simplest finding hangs on a remark in brackets.** In the IROS paper robots drive only forward, "though this may be chosen to be either clockwise or anticlockwise" (Section III). In the photographs of its Fig. 9 all four circle the same way. We drove four such loops in the official Robotarium simulator, with noise, and turned two robots round. Now all four come to the middle at nearly the same time. The oldest news in the team is .55 instead of 1.03 laps old on average, and .85 instead of 1.18 at worst (a lap is the time of one round). The age fell in all 24 random teams, at the same speeds.

**Nothing here has run on real robots.** Whether it holds there depends above all on three things:

- *The loops:* ours are fitted to the photographs.
- *The talking range:* we assume .30 m; near .40 m most of the gain is gone (computed).
- *Agreed places:* the robots must know beforehand who is where on its loop, or they gain only by chance.

Wheel slip, lost messages and robots that stop were not simulated on these loops.

Turning robots round adds to max-consensus, where robots that meet take the faster of their two speeds. The run in Fig. 9 used couriers and is no comparison.

## Four findings

*Age* is the IROS paper's staleness: how old the oldest news is that any robot has of any other. *Deviation* is the distance from the preferred speeds, added up over the team. *The rival* is one common speed for everybody, slowed until its news is as old as ours, with the same choice of directions.

1. **On a patrol grid, turn opposite ways.** If neighbours are mirror images of each other, all at top speed, no news on k × m loops is older than max(k, m)/2 laps, and no strategy does better (proved). The published rule, where all turn the same way (Acevedo et al. 2013), needs (k + m)/2 − ¾ laps (k, m ≥ 2).

   *Conditions:* equal circles; robots never stop, and talk only where the circles come nearest. With a radio range the best is not known, but opposite turns beat the best same-way teams we found by 30 to 35%. Not every map gains: on honeycombs opposite turns make news older.

2. **In a row, the cost of fresh news does not grow with the team.** Let a robot hurry only while it passes news along (an *express wave*), and drive whole laps near its own speed in between. News a fraction ε older than the least possible then costs the whole team a deviation of at most 6W/ε, W being the top speed (proved). At 10% older news 10,000 robots deviate 17.5 W, and the rival 3,034 W ([medians](paper/figures/fig4_price.png)).

   *Conditions:* contact at single points, half a lap apart on each inner loop. At 10% older news this pays from about 40 robots on. With less than one extra lap of age nothing beats one common speed (proved).

3. **Planned waves pay at the size of the IROS paper.** Take eleven robots in a row with a radio range. If news may be 30% older than with max-consensus at its best, our plans deviate .52 times as much as max-consensus, and the rival .62 times; at twice the age .15 against .54 (medians of 80 random teams).

   *Conditions:* speeds and range are our calibration, not the authors' data. Waves deviate at least 1% less than the rival in 68 of the 80 teams at 20% older news and in 79 at 30%. At 10% or less, slow everybody down instead. The plans allow for robots that are up to 1% of a lap off, not more.

4. **Nobody has to be in charge.** On a grid, robots find the opposite turns by meeting each other. In a row they agree on a timetable that deviates .60 times as much as the rival (median), even if 40% of the meetings fail independently of each other.

   *Conditions:* the grid needs a good radio and some speed in reserve. In the row all turn the same way, and 32 of 200 teams have news older than ten hours at some time, against 15 with the rival. No method we have copes when 40% fail in bursts.

**A small repair of max-consensus may be useful at once.** In our model of the IROS paper's teams, [four local additions](online/README.md#the-remark-that-may-be-useful-at-once) keep news flowing through the whole team in 299 instead of 188 of 300 teams, mostly where several robots share the fastest preferred speed. If some neighbours turn opposite ways, leave out the one called "trim".

**Known before:** opposite turns on grids (Caraballo et al. 2014, Díaz-Báñez et al. 2017), and pairs of opposite waves for sensors that sleep (Lu et al. 2005, Keshavarzian et al. 2006). **New, to our knowledge:** the exact age and the limit on grids, waves in whole laps for robots that cannot stop, and the bounds on what fresh news must cost them. [Prior art](docs/PRIOR_ART.md) says what is owed to whom.

## Where to go from here

- **2 minutes:** page one of [the paper](which-way-round.pdf).
- **20 minutes:** turn the robots round yourself. Open [the demo](demo/index.html), press *Download raw file*, and open the file in a browser.
- **An afternoon:** [the tour](docs/TOUR.md), one command per part. Then give [the planner](docs/PLANNER.md#the-team-file) your own loops.
- **Time on the Robotarium:** [four_loops.py](robotarium/four_loops.py), one file, two runs of under 14 minutes. [The recipe](robotarium/README.md#with-your-own-loops-and-range) says how to put in your loops and range, and what to ask the operators first.

## What is in the repository

| folder | what is in it |
|---|---|
| [paper](paper) | source of the PDF, and [where every number comes from](paper/NUMBERS.md) |
| [docs](docs) | [research log](docs/RESEARCH_LOG.md), [every claim with conditions and proof](docs/STATEMENTS.md), [prior art](docs/PRIOR_ART.md), [tour](docs/TOUR.md), [planner manual](docs/PLANNER.md) |
| [expresswaves](expresswaves), [cpp](cpp), [examples](examples), [tests](tests) | the planner |
| [online](online) | methods with nobody in charge |
| [robotarium](robotarium) | three scripts for upload, and their simulated results |
| [gcs](gcs) | waves inside a graph of convex sets, a small study |
| [checks](checks) | programs that try to break each statement |
| [demo](demo) | the robots in a browser |

`./reproduce.sh quick` repeats a sample of each part in 10 to 20 minutes, `./reproduce.sh full` nearly everything in about 11 hours. Both need Python 3.9 or newer, a C++ compiler and the network ([more](docs/TOUR.md#checks-paper-and-tests)).

## Limits and open questions

- **No human referee has read this yet.** It was made with AI assistance and checked by programs and automated reviewers. Seven sources that could change what may be called new [were not available in full](docs/PRIOR_ART.md#8-what-was-searched-and-what-was-not-read).
- **We had only the IROS paper,** not its code or data. Couriers are not compared, because our version of them connects too few teams.
- **What we tested, what failed, our mistakes and more open questions** are in the [research log](docs/RESEARCH_LOG.md).

Three questions only the authors of the IROS paper can answer. Does turning two robots round help on real ones, with their loops and range? Does a preferred speed belong to the robot or to its loop? And did every pair of robots stay in touch in the ten max-consensus runs of Fig. 8? [A split team might not show there](online/docs/SIMULATOR.md#4-teams-that-never-connect-and-why).

Licence: [MIT](LICENSE).
