# Robotarium scripts

Three experiments in the official simulator of the Robotarium, a robot laboratory that can be used remotely, with its wheels, speed limits, arena and collision checks. Each script is one file, ready to upload to the Robotarium.

**Everything here is simulation. Nothing has run on real robots, and nothing was submitted.**

| file | what it drives | main result |
|---|---|---|
| [`four_loops.py`](four_loops.py) | four loops as in Fig. 9 of J. Cha and D. A. Shell (IROS 2026): all robots turn the same way, or two are turned round | [news .53 times as old in the mean, at the same speeds](#four-loops-turn-two-robots-round-and-the-news-gets-fresher-at-the-same-speeds) |
| [`two_loops.py`](two_loops.py) | the two crossing loops of their Fig. 4, one robot turned round or not | [.55 times as old in the mean, at the same speeds](#two-crossing-loops-the-same-on-fig-4) |
| [`express_wave_robotarium.py`](express_wave_robotarium.py) | express waves with eight robots on a chain of loops, or four robots | [.41 times the deviation, with older news](#eight-robots-in-a-row-express-waves) |

**If you want to run one thing on the real Robotarium, run `four_loops.py`.** The recipe comes first.

## Four loops: turn two robots round, and the news gets fresher at the same speeds

![Two teams on the four loops, and the age of the oldest news](../paper/figures/fig1_four_loops.png)

Everybody drives at the fastest preferred lap rate, as with max-consensus. The only change is that robots 2 and 4 circle clockwise, and that the robots take the places on their loops that suit this. Our loops are ellipses fitted to a photograph, and our talking range of .30 m is an assumption. **So put in your own first.**

### With your own loops and range

**1. Install the simulator.** Python 3.11 or newer (we used 3.13) and git. In this folder:

```bash
python3 -m venv venv
venv/bin/pip install numpy==2.2.6 matplotlib==3.10.8 cvxopt==1.3.2 setuptools
git clone https://github.com/robotarium/robotarium_python_simulator venv/simulator
git -C venv/simulator checkout 2b1b613          # version 2.1.0, the one we used
venv/bin/pip install ./venv/simulator
```

**2. Check that it works**, with our loops, before you change anything (about 10 to 20 seconds):

```bash
venv/bin/python four_loops.py compare --seed 3
```

It drives one team both ways for 400 s with noise and should print

```
same   given     path  team  3, noisy | age of the oldest news: mean 1.036, peak 1.179 laps of 15.4 s | deviation 5.16 laps/min | nearest 0.225 m | errors 0 0 0, barrier 0
turned given     path  team  3, noisy | age of the oldest news: mean 0.545, peak 0.843 laps of 15.4 s | deviation 5.16 laps/min | nearest 0.213 m | errors 0 0 0, barrier 0
two robots turned round: mean age x 0.53, peak x 0.72, deviation x 1.00
```

**3. Put in your loops and your range**, near the top of `four_loops.py`:

* `RANGE`: the talking range in metres, between the robots' centres.
* `MAPS['fig9']['loops']`: one line per robot, `(centre x, centre y, half width, half height)` in metres. The loops are ellipses with upright axes. For another shape you have to replace the class `Loop`; the one in `two_loops.py`, for polygons with rounded corners, is a starting point.
* `MAPS['fig9']['pairs']`: which loops come into range of each other, counted from 0. `turn`: 1 or −1 for each robot, neighbours opposite. Leave both as they are if your robots 1, 2, 3, 4 also sit round a ring in this order.

Neighbouring loops must be closer than the range, or nobody talks. Two robots whose centres are at least .185 m apart are never too close, whichever way they face. With noise robots came up to about 2 cm closer than the gap between their loops; we used gaps of .22 m. The arena is 3.2 m × 2 m. We kept all loops within ±1.5 m and ±.94 m.

**4. Compute the agreed places** (about 10 seconds):

```bash
venv/bin/python four_loops.py places
```

For our loops this prints

```
gaps between the loops: 0.22, 0.22, 0.22, 0.22 m; range 0.30 m
same  =[0.0000, 0.4833, 0.0083, 0.5500]   age of the oldest news: mean 1.04, peak 1.19 laps; mean 1.04 if places are wrong by up to 0.02 lap
turned=[0.0000, 0.2667, 0.5000, 0.7333]   age of the oldest news: mean 0.56, peak 0.86 laps; mean 0.56 if places are wrong by up to 0.02 lap
```

Copy the two lists into `MAPS['fig9']['places']['path']`. Places are in laps from the rightmost point of the loop, in the robot's own direction. **Without new places the robots gain only by chance.** Ages of tens of laps mean that some neighbours never come into range: check the gaps against `RANGE`. If the two means are close to each other, there is little to gain on your loops ([what limits it](#what-limits-it)). The search is for four loops only; for another number you have to supply the places yourself, as the map `block` does.

**5. Run step 2 again.** Look at the ages, at `nearest` (smallest distance between two centres; stay above .185 m) and at the three error counts: robots too close, outside the arena, wheels too fast. `CUT` at the end of a line means that the team lost touch. Try several seeds: each draws other preferred lap rates and starting points. To use your own preferred rates, let `World.draw` return them, in laps per second and none above `self.rate_cap`.

**6. Settle the [barrier certificate](#warning-about-the-barrier-certificate) with the operators.** With our range of .30 m the default one makes the experiment fail.

**7. Upload `four_loops.py` alone, twice:** once with `directions='same'` in `CONFIG`, once with `directions='turned'`, everything else equal. Leave `disturb=0`; it adds artificial noise. Called without arguments the file runs one team in real time, with the arena's own start-up drive, and draws the loops, the links and the age of the news. `venv/bin/python four_loops.py run --headless` tries the same without a window. Eight such runs took 799 to 808 s in the simulator, start-up included, without an error; the Robotarium's guide allows 900 s.

At the end the script prints a line as in step 2 and saves the positions in `four_loops_log.npz` and the scores in `four_loops_log.json`. Two things to know: the robots send no messages, a pair counts as talking when the arena's positions put it within `RANGE`; and the three error counts are read from the simulator, so an arena that does not keep them shows zeros.

We tried steps 3 to 5 in the simulator with four other, invented loops and a range of .35 m, and they worked as described. The tests in `tests/` check our own loops and places, so some fail once you have put in yours.

### Warning about the barrier certificate

The simulator's **default** barrier certificate keeps robots at least .32 m apart. With a talking range of .30 m nobody ever talks: 6 of 6 teams cut, whichever way they turn.

`four_loops.py` therefore uses a certificate with a small radius, and asks it only when two robots are closer than .155 m (measured between points 25 mm ahead of their centres, as the simulator does). It never had to act. **Ask the Robotarium's operators whether they accept that before anything runs on hardware.**

If they do not, `barrier='walls'` in `CONFIG` selects the simulator's version that also guards the walls. It lets robots meet, but it interferes at every meeting (nearest centres .27 to .29 m) and delays the robots. The turned team is still far fresher, .60 against 1.11 laps in the mean, and three of six same-turn teams miss some meetings (peak 1.98 laps).

### What we measured

With two diagonally opposite robots (2 and 4) turned round the age of the oldest news fell from 1.03 to .55 laps in the time mean and from 1.18 to .85 laps at its peak, at the same speeds, in all 24 random teams with noise: twelve teams with each of two separately written controllers.

Once per lap all four robots then come to the middle at nearly the same time: first two pairs talk, about a quarter of a lap later the other two, and news of everybody is everywhere. With the same turn the meetings are spread over the lap. The pattern is known ([STATEMENTS.md](../docs/STATEMENTS.md), S12 and S18). It is an addition to max-consensus, not a rival: max-consensus sets the speeds and leaves the directions open. In the six photographs of Fig. 9 all robots point the same way round their loops.

*Places given*: every robot knows the common lap rate from the start, and moves to its agreed place in the first laps. *Places kept*: robots start anywhere, and a robot that takes over a neighbour's lap rate also takes its agreed place relative to that neighbour. Median over twelve teams (smallest to largest), in laps of the common lap rate, last 240 s of 780 s:

| with noise | same turn: mean | peak | 2 and 4 turned: mean | peak |
|---|---|---|---|---|
| **places given** | **1.03** (1.03 to 1.04) | **1.18** (1.18 to 1.18) | **.55** (.54 to .56) | **.85** (.84 to .86) |
| the same, second controller | 1.03 (1.03 to 1.04) | 1.17 (1.17 to 1.18) | .55 (.54 to .55) | .85 (.84 to .86) |
| places kept, random starts; 11 of 12 turned teams in touch | 1.03 (1.03 to 1.04) | 1.18 (1.18 to 1.18) | .55 (.54 to .56) | .85 (.84 to .86) |
| max-consensus as published, random starts; 10 of 12 turned teams in touch | 1.75 (1.05 to 1.85) | 2.26 (1.22 to 2.35) | 1.43 (.55 to 1.55) | 1.93 (.85 to 2.05) |
| places wrong by up to .03 lap | 1.03 (1.03 to 1.04) | 1.19 (1.18 to 1.20) | .57 (.56 to .58) | .87 (.86 to .89) |
| places wrong by up to .05 lap | 1.04 (1.03 to 1.04) | 1.19 (1.18 to 1.21) | .59 (.56 to 1.40) | .90 (.86 to 1.89) |
| loops redrawn, old places | 1.03 (1.02 to 1.05) | 1.18 (1.16 to 1.19) | .56 (.53 to .60) | .87 (.84 to .93) |
| eight circles in a 4 × 2 block | 1.83 (1.82 to 1.84) | 2.17 (2.17 to 2.19) | 1.34 (1.33 to 1.35) | 1.84 (1.84 to 1.85) |
| certificate that guards the walls, always on (6 teams) | 1.11 (1.07 to 1.13) | 1.61 (1.21 to 1.99) | .60 (.58 to .61) | .90 (.88 to .91) |

*In touch*: at the end nobody's news is more than eight laps old. All teams were in touch unless the first column says otherwise, and ages cover only teams that were. In these teams the speeds, and so the deviation, are the same for both directions, team by team, to within .2% (with the certificate that guards the walls, 2.5%). The simulator reported no error in any run except those with a gap of only .15 m between the loops (below).

`four_loops.txt` has the full tables, also without noise and for the second controller from random starts, where all 24 teams were in touch; `four_loops.csv` has all 302 runs. `code/recheck.py`, which shares no code with `four_loops.py`, scored all 302 again from the positions: ages agree to .0011 laps, deviations of the first controller to .3% (2% with a certificate always on), error counts exactly.

### What limits it

[STATEMENTS.md](../docs/STATEMENTS.md), S18, has the details and more numbers.

- **Places are needed; without them robots gain only by chance.** They come from the map of the loops, beforehand. A team that starts anywhere can reach them while it drives (*kept*): all 24 same-turn teams and 23 of 24 turned ones got there; in the last one the two halves of the team never met in 780 s. Under max-consensus as published only 3 of 12 turned teams and 4 of 12 same-turn teams happened to end near the good values.
- **Places may be wrong by .03 lap.** At .05 lap one of twelve turned teams loses a contact and its mean goes up to 1.40. The same turn tolerates more (.07 lap in a computation), at nearly twice the age.
- **The range matters.** What counts is by how much it exceeds the gap between the loops. The large gain is there while the excess is at most about .13 m on our loops, a little less than half the radius of a loop: for ranges of .24 to .35 m the mean falls to .52 to .58 times that of the same turn, at .36 to .38 m to two thirds, and at .39 and .40 m only to .9 times, because there the same turn gets much fresher too. (Computed without wheels, for places kept exactly.) The command `places` looks for places that tolerate errors of about .02 lap. Near these thresholds other places make the same turn fresher than `places` shows, but robots would have to keep them very exactly. At .24 m the turned team loses contacts under such errors, from .25 m on it does not.
- **The loops are our reading of a photograph.** With centres moved by up to 4 cm, half axes changed by up to 10%, gaps of .185 to .27 m and the old places, the mean was at most .58 times as large in all twelve maps, and neighbours came as close as .179 m without an error.
- **Turned neighbours pass side by side** and are in range 16% instead of 9% of the time. On a square of four circles neither team had a simulator error down to a gap of .16 m. At .15 m both had robots too close, the same turn in 9 steps and the turned team in 28. These runs test clearance, not the gain: they used the places for a gap of .22 m. Places chosen for the small gaps give the same turn a computed mean of about .9 laps at .16 m and, if kept exactly, .5 at .15 m, instead of the 1.0 in `four_loops.txt`.
- **Not simulated:** wheel slip, robots that stop, lost messages.

## Two crossing loops: the same on Fig. 4

Fig. 4 of the IROS paper shows two robots on loops that cross, a square and a diamond. It explains a method and is not an experiment. `two_loops.py` drives them: loops and range read off the picture (side of the square 1.4 m, corners rounded with .16 m, range .24 of the side = .336 m), noise as above, everybody at the fastest preferred lap rate. Twelve random teams, 780 s; medians, ages in laps, over the whole laps in the last 240 s (`two_loops.txt`, `two_loops.csv`):

| robots start | same turn: mean | peak | robot 2 turned round: mean | peak | simulator errors, same / turned |
|---|---|---|---|---|---|
| **near their agreed places** | .41 | **.90** | .23 | **.64** | none / none |
| anywhere, then move to agreed places | .41 | .90 | .22 | .64 | none / too close in 1 run of 12 |
| anywhere, max-consensus as published | .45 | .95 | .22 | .64 | too close in 2 runs / outside the arena in 2 runs |

Turning one robot round lowers the peak to .71 times and the mean to .55 times, at the same speeds, in all 12 teams with agreed places: the robots can then meet at both crossings in every lap, with the same turn only at one. A second script, written separately, gave the same values on all 12 teams, and `code/recheck.py` scored 18 of the 72 runs again: ages agree to .0001 laps, error counts exactly. Range, tolerated errors, and why this is not a rule for all loops that cross: [STATEMENTS.md](../docs/STATEMENTS.md), S18b.

**Warning: do not start robots anywhere on loops that cross.** From random starts robots came too close with the same turn. With one robot turned round they stood in each other's way, and the safety certificate pushed them off their loops and out of the arena; in 4 of the 12 runs of that kind the ages are those of robots beside their loops. Agreed places keep the centres at least .17 m apart (.162 m at worst with noise). That is less than the .185 m that is safe at any heading; it is enough here because of the angles at which these robots pass. Started near these places the robots needed the certificate for 10 steps in all 12 same-turn runs together and never with one robot turned.

`two_loops.py compare --seed 3` drives one team both ways in about 10 seconds. The file alone, without arguments, is the upload. It computes the agreed places itself, so for another size or range only `SIDE` and `RANGE` change. With the arena's own start-up drive a run takes 796 to 806 s.

## Eight robots in a row: express waves

With express waves the robots agree on when to meet, not on how fast to lap: a robot hurries only while it carries news, and fills the wait with whole laps near its own rate. `express_wave_robotarium.py` compares them with the IROS paper's two consensus rules, in which robots that meet take the faster of their lap rates (max-consensus) or the mean (average-consensus), and with max-consensus slowed down. The theory is in [STATEMENTS.md](../docs/STATEMENTS.md), what is owed to earlier work in [PRIOR_ART.md](../docs/PRIOR_ART.md).

![First 165 s of the film, chain of eight](media/chain8_first_165s.gif)

The main result is for the "calm" waves, a setting that accepts older news in order to deviate less:

> In the official Robotarium simulator (a simulation, not a hardware run), with eight robots on a chain of loops and twelve random teams, express waves deviated from the preferred lap rates .41 times as much as max-consensus slowed to the gentlest common rate that is at least as fresh (mean over teams; range .28 to .68, lower in all twelve). Their news was older: 1.28 times as old as in that slowed team, and 1.86 times as old as at full-speed max-consensus with the best phases (starting places) we found (time means; peaks 1.45 and 2.12 times). In all 342 runs of the study, on this layout and on four loops as in the IROS paper's Fig. 9, half of them with pose noise, wheel-speed error and delay, the simulator reported no error.

**So full-speed max-consensus stays the freshest on the chain.**

**Chain of eight loops.** Twelve random teams, 780 s each, the same start for every method, everything computed from recorded positions. Mean and standard deviation over the teams, last 240 s, without noise. *News age* is the IROS paper's system information staleness, *deviation* its total frequency deviation, in laps per minute summed over the robots.

| | teams in touch | news age, mean (s) | news age, peak (s) | deviation |
|---|---|---|---|---|
| waves | 12/12 | 73.9 ± 7.2 | 88.2 ± 9.2 | 4.5 ± .9 |
| waves, calm setting | 12/12 | 87.4 ± 11.3 | 113.6 ± 14.2 | **2.3 ± .4** |
| max-consensus slowed, at least as fresh as the waves | 12/12 | 67.3 ± 11.6 | 77.2 ± 13.3 | 6.0 ± 1.8 |
| max-consensus slowed, at least as fresh as the calm waves | 12/12 | 69.6 ± 14.7 | 79.8 ± 16.9 | 6.0 ± 1.8 |
| max-consensus, best phases given | 12/12 | **46.9 ± 3.4** | 53.7 ± 3.9 | 11.2 ± 2.6 |
| max-consensus as published | 10/12 | 54.5 ± 3.8 (those 10) | 61.4 ± 4.2 | 11.2 ± 2.6 |
| average-consensus as published | 2/12 | 79.5 ± 3.5 (those 2) | 91.2 ± 7.3 | 5.9 ± 1.8 |

*In touch*: at the end nobody's news is 240 s old. News ages cover only these teams, which flatters the consensus rules; deviations cover all twelve. The slowed rows match the waves by mean news age. Matching by peak, all runs with noise, and the same table for the four loops are in `results.txt`.

**What "slowed" means.** For each team we take the slowest common rate that is as fresh as the waves were, or any faster one up to the fastest preferred rate, whichever deviates least. The slowed team also gets the best phases our search found, from the start. On the chain this is the median preferred rate in 11 or 12 of the 12 draws; slowing down further would make the news older *and* the deviation larger. That is why the slowed teams are often fresher than the waves, and still deviate more.

**All robots drive counter-clockwise, the slowed team and max-consensus too.** With robots 2 and 4 of the four loops turned round, a team at one common rate has far fresher news at the same speeds (above). So the news ages of the slowed team and of max-consensus here, and the words "best phases", hold for this turn only. The waves were not planned for other directions here.

- **Calm waves deviate less than any common rate could**, whatever its staleness and whichever way the robots turn, in 24 of 24 draws (both layouts). The least a common rate can do is everybody at the median preferred rate: 6.0 laps/min on the chain, 2.9 on the four loops.
- **The first setting ("waves" in the table) gains less.** On the chain it deviates .79 times as much as the slowed team on average, with news 1.11 times as old, and at least 1% less in 10 of 12 draws. (Peaks favour the common rate: waves come seldom, so their news age swings more.)
- **Four loops.** Calm waves deviate .50 times as much as the slowed team, with news 1.18 times as old. The other setting deviates at least 1% less in 9 of 12 draws when matched by mean news age and in 6 when matched by peak; in 8 of 12 what the planner found is hardly a wave. Its news is fresher than under published max-consensus in 9 of 12 draws, but mostly because of unlucky phases there: with the best phases, max-consensus is fresher in 9 of 12.
- **Not a race on equal terms.** Waves and the slowed team know the map and all preferred rates in advance, consensus does not. On the chain everybody has heard of everybody after 82 s (waves), 95 s (calm), 78 s (slowed) and 194 s (published max-consensus).
- **Average-consensus often loses contact on the chain.** Neighbours end at nearly the same rate and out of step. The IROS paper reports a run of this kind; it is more common here, with other contact zones, teams and run lengths.
- **Noise** hardly changes the planned methods on the chain. Published max-consensus then keeps 8 of 12 teams in touch and average-consensus none.

In short: with few robots, waves pay only when clearly staler news is acceptable. That fits the results for 11 robots in [STATEMENTS.md](../docs/STATEMENTS.md), Section 2.

### Safety and execution

In all 342 runs, half of them with noise, the simulator reported no error, the barrier certificate was never needed, and all planned meetings of the waves were kept, 8987 with and 8987 without noise (in range within half a second of the planned time). The nearest two centres were .202 m apart. Robots were at worst 23.5 mm early or late along the loop, and 24 mm beside it after the first 5 s. The fastest wheel did .1999 m/s of the allowed .2. `code/recheck.py` recomputed all runs from the positions alone: news ages agree exactly, deviations to .42%, error counts are zero in both.

With the arena's own start-up drive 24 runs took 801 to 821 s without an error (`official_start.txt`). The script as it would be uploaded was run once in real time from beginning to end.

### If you change the plan

Later tests; their programs are not included.

- **Keep the reserve in range.** The waves are planned for meetings within .275 m, although robots can talk up to .30 m. With this reserve all 2116 planned meetings of the calm waves on the chain were kept, even with wheels up to 10% off, more pose noise and more delay at once. The reserve is used up then: partners were up to .33 m apart at the planned moments, and two centres came as close as .176 m, less than the .185 m that is safe at any heading, though the simulator reported no error.
- **Do not make the steering stiffer.** Three times the side gain (`GAIN_SIDE = 180` instead of 60) lost 625 of the 2116 meetings under the same disturbances, and in one run two robots came too close.
- **A late robot should drive as fast as it can to the nearest whole-lap place of the unchanged timetable,** giving up a lap or gaining one. In a copy of the simulator's motion model, with other plans that had a timing margin of 1% of a lap, a stop of up to 10 s then made the news too old one time only, by at most one period; longer stops cost more. Several robots stopping, or one that never starts again, were not tested. **The upload script does not do this:** its robots always make up the whole delay.

### Film

[`media/chain8_side_by_side.mp4`](media/chain8_side_by_side.mp4) (the whole run at ten times the speed) shows published max-consensus, slowed max-consensus and calm waves side by side. Violet marks a robot that carries news of robot 1 which a neighbour further on has not heard yet; yellow is the same for the far robot. The draw is one near the middle of the twelve.

## Set-up

- **Four loops**: ellipses fitted to the photograph in Fig. 9(a), moved by 1 to 2 cm so that neighbours are .22 m apart. Not the authors' data. The talking range, .30 m, matches the circles in that figure if they show it.
- **Chain**: eight circles of radius .30 m along a horseshoe, neighbours at least .22 m apart; robots 1 and 8 are its ends.
- **Too close**, for the simulator, are two robots when points 25 mm ahead of their centres come within .135 m. So centres .185 m apart are safe at any heading.
- **Teams** differ in preferred rates, starting points and noise. Preferred rates are uniform between 30% and 100% of a rate every loop can hold (90% of its physical top), fastest at least 1.8 times slowest. The IROS paper does not give its values. Waves never plan above the team's fastest preferred rate nor below half of a robot's own.
- **Start**: the runs of the studies skip the arena's start-up drive and place each robot up to 4 cm and .18 rad off instead.
- **Noise**: pose noise 3 mm and .02 rad, a fixed error of up to 4% per wheel plus 3% per step, two steps (66 ms) of delay. This model is ours, not measured on the hardware.
- **Consensus**: while two robots are in range both take the maximum, or the mean, of their rates. This is our implementation of the IROS paper's rules, with the same tracking controller as the waves.
- **Waves**: a periodic timetable found by a search that starts from two-wave schedules, which takes 10 to 30 s and ends before the script takes control of the robots. This search is separate from the planner package `expresswaves`. The target is news about as fresh as that of a team which all drives at the mean preferred rate, or up to 1.3 times as old for the calm setting. Both targets were chosen after trying the search on draws 0 to 3 and then kept.
- **Words**: *lap rate* and *phase* are what [our paper](../which-way-round.pdf) calls speed and place. *In touch* is its *connected*, with the limits given under the tables here.
- **Phase** is distance rolled by the outer wheel, so a constant lap rate is a constant wheel speed. Lap rates are measured over .5 s.
- **Controller**: steers to the nearest point of its own loop and removes lateness only along the loop, within .195 m/s at the wheel. The second controller of the four loops chases a point that moves along the loop at a steady ground speed. The small barrier certificate stands behind both.

## All commands

After the installation above, in this folder:

```bash
venv/bin/python four_loops.py                       # the upload: robots 2 and 4 turned, window, real time, 13 minutes
venv/bin/python four_loops.py study                 # all 302 runs, 45 to 90 minutes on one core; resumes where it stopped
venv/bin/python four_loops.py table > four_loops.txt

venv/bin/python two_loops.py                        # the upload: robot 2 turned round, window, real time, 13 minutes
venv/bin/python two_loops.py compare --seed 3
venv/bin/python two_loops.py study                  # all 72 runs, 10 minutes
venv/bin/python two_loops.py table > two_loops.txt

venv/bin/python express_wave_robotarium.py          # the upload: chain, draw 4, calm waves, window, real time, 13 minutes; CONFIG picks the run
venv/bin/python express_wave_robotarium.py --headless --skip-init --scenario fig9 --method slowed --rate 2.5 --seed 6
venv/bin/python code/study.py --quick               # one draw on each layout, compared with results.csv and scored again; 3 minutes
venv/bin/python code/study.py                       # the whole study, 342 runs, 80 minutes on one core
venv/bin/python code/tables.py > results.txt
venv/bin/python code/recheck.py                     # second opinion on all runs
venv/bin/python code/common_phases.py               # the search for the best phases of a common rate
venv/bin/python code/official_start.py > official_start.txt
venv/bin/python code/render.py chain8 4 media/chain8_side_by_side.mp4 --crf 31               # the film; needs ffmpeg
ffmpeg -t 16.5 -i media/chain8_side_by_side.mp4 -filter_complex "fps=10,crop=1920:700:0:0,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" media/chain8_first_165s.gif

venv/bin/pip install pytest
venv/bin/python -m pytest tests                     # most tests need neither the simulator nor the study
```

`../reproduce.sh full loops` repeats the studies of the first two scripts, 374 runs, in about an hour. On the machine that saved the results 366 of them came out the same digit for digit. The other eight use the arena's own start-up drive, which begins at random places; their ages of the news differ by at most .001 laps.

## Limits

- **Simulation.** The simulator has no wheel slip, inertia, lost robots or battery limits, and its robots change speed at once. So counts such as "2116 of 2116 meetings" show that the plan and the controller fit together, not that a real run will go the same way.
- **Central plan.** The timetable of the waves needs all loops, preferred rates, starting phases and one clock; so does the slowed team with its best phases. The published rules need none of that.
- **Not here, but in [../online](../online)**, with other simulators: waves without a leader; lost meetings, which hurt waves more than the repaired max-consensus; and the IROS paper's own method, role-based accommodation, in which some robots act as couriers, in our re-implementation.
- **The saving is an average, and the plans are not proved best.** Waves deviate in bursts: in the filmed chain run between about .5 and 5.9 laps/min. Neither the wave search nor the search for common phases comes with a guarantee.
- **Few cases.** Two layouts, twelve draws each (four loops turned round: twelve or 24; two crossing loops: twelve). Loops, preferred rates and range are our choices.
