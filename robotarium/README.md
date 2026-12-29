# Robotarium Simulation & Upload Scripts

This folder contains three self-contained experiments built for the official Robotarium simulator (a remotely accessible multi-robot testbed), incorporating its unicycle dynamics, wheel-speed limits, arena boundaries, and safety barrier certificates. Each experiment lives in a single standalone `.py` file ready for upload.

**Important:** Every result reported here is from simulation — nothing has been submitted to or run on physical Robotarium hardware.

| Script | Experiment | Main simulated result |
|---|---|---|
| [`four_loops.py`](four_loops.py) | Four loops fitted to Fig. 9 of Cha and Shell (IROS 2026), comparing same-direction motion against reversing robots 2 and 4 | [Mean staleness reduced to 0.53× at identical lap speeds](#four-loops-reversing-two-robots-cuts-staleness-at-the-same-speeds) |
| [`two_loops.py`](two_loops.py) | Two crossing loops from Fig. 4, comparing same-direction vs. reversing one robot | [Mean staleness reduced to 0.55× at identical lap speeds](#two-crossing-loops-the-same-effect-on-fig-4) |
| [`express_wave_robotarium.py`](express_wave_robotarium.py) | Express waves on an 8-robot chain (or 4-loop layout) | [Deviation reduced to 0.41× with higher staleness](#eight-robots-in-a-row-express-waves) |

**Recommended starting point for hardware:** If you plan to test one script on the physical Robotarium, start with `four_loops.py`. Step-by-step instructions follow below.

## Four Loops: Reversing Two Robots Cuts Staleness at the Same Speeds

![Two teams on the four loops, and the age of the oldest news](../paper/figures/fig1_four_loops.png)

All four robots cruise at the team's fastest preferred lap rate (just as in max-consensus). The only modification is that robots 2 and 4 travel clockwise instead of counter-clockwise, and all four start at coordinated phases suited to those directions. Because our ellipses were fitted to a photograph and our 0.30 m communication range is an estimate, **substitute your own loops and range first**.

### With Your Own Loops and Range

**1. Install the official Robotarium simulator.** Requires Python 3.11+ (tested with 3.13) and `git`. From `robotarium/`:

```bash
python3 -m venv venv
venv/bin/pip install numpy==2.2.6 matplotlib==3.10.8 cvxopt==1.3.2 setuptools
git clone https://github.com/robotarium/robotarium_python_simulator venv/simulator
git -C venv/simulator checkout 2b1b613          # version 2.1.0, used for all saved runs
venv/bin/pip install ./venv/simulator
```

**2. Verify the setup on our default loops** before editing anything (10–20 seconds):

```bash
venv/bin/python four_loops.py compare --seed 3
```

This simulates one team under both direction assignments for 400 s with motion noise, printing:

```text
same   given     path  team  3, noisy | age of the oldest news: mean 1.036, peak 1.179 laps of 15.4 s | deviation 5.16 laps/min | nearest 0.225 m | errors 0 0 0, barrier 0
turned given     path  team  3, noisy | age of the oldest news: mean 0.545, peak 0.843 laps of 15.4 s | deviation 5.16 laps/min | nearest 0.213 m | errors 0 0 0, barrier 0
two robots turned round: mean age x 0.53, peak x 0.72, deviation x 1.00
```

**3. Enter your own loops and communication range** near the top of `four_loops.py`:

- `RANGE`: Communication radius in metres, measured between robot centres.
- `MAPS['fig9']['loops']`: One `(cx, cy, rx, ry)` tuple per robot (axis-aligned ellipses, in metres). For non-elliptical shapes, swap out the `Loop` class (see `two_loops.py` for a rounded-polygon example).
- `MAPS['fig9']['pairs']` and `turn`: Adjacent loop pairs (0-indexed) and per-robot directions (`1` or `-1`, alternating around the ring). Leave both unchanged if your four loops form the same 4-cycle.

Adjacent loops must come closer than `RANGE` for communication to occur. Two robots whose centres stay at least 0.185 m apart never trigger collision errors regardless of heading; under noise, robots approached up to ~2 cm closer than their nominal loop separation (our loops use 0.22 m gaps). The arena measures 3.2 m × 2.0 m; we kept all loops within $\pm 1.5\text{ m} \times \pm 0.94\text{ m}$.

**4. Compute coordinated starting phases** (~10 seconds):

```bash
venv/bin/python four_loops.py places
```

On our default loops, this outputs:

```text
gaps between the loops: 0.22, 0.22, 0.22, 0.22 m; range 0.30 m
same  =[0.0000, 0.4833, 0.0083, 0.5500]   age of the oldest news: mean 1.04, peak 1.19 laps; mean 1.04 if places are wrong by up to 0.02 lap
turned=[0.0000, 0.2667, 0.5000, 0.7333]   age of the oldest news: mean 0.56, peak 0.86 laps; mean 0.56 if places are wrong by up to 0.02 lap
```

Copy both phase lists into `MAPS['fig9']['places']['path']`. Phases are measured in laps from each loop's rightmost point along that robot's travel direction. **Without updating the phases, gains occur only by chance.** Staleness values of tens of laps indicate disconnected neighbours — check your loop gaps against `RANGE`. If the `same` and `turned` means are nearly equal, your geometry/range combination leaves little room for improvement (see [Limitations and sensitivity](#limitations-and-sensitivity)). Note that the automatic phase search is written for four loops; for other team sizes, provide phases manually (as in the `block` map).

**5. Re-run step 2 and inspect safety.** Check staleness, `nearest` (keep above 0.185 m), and the three simulator error counts (collision, arena boundary, wheel speed); `CUT` at the end of a line indicates lost connectivity. Try several seeds (or override `World.draw` to supply your own preferred lap rates in laps/s, capped at `self.rate_cap`).

**6. Confirm the [barrier certificate](#warning-about-the-barrier-certificate) with the Robotarium operators.** At a 0.30 m communication range, the simulator's default barrier certificate prevents all communication.

**7. Upload `four_loops.py` twice** — once with `directions='same'` and once with `directions='turned'` in `CONFIG`, holding everything else constant (leave `disturb=0`, which injects synthetic noise). Run without arguments, the script executes one team in real time using the arena's built-in initial-positioning drive and renders loops, links, and staleness (`venv/bin/python four_loops.py run --headless` tests this without opening a window). Eight full runs with start-up completed in 799–808 s with zero errors (well within the Robotarium's 900 s limit).

At completion, the script prints a summary line and writes trajectories to `four_loops_log.npz` and metrics to `four_loops_log.json`. Two notes: communication is modelled purely from arena positions within `RANGE` (no radio packets are transmitted), and the three error counters come from the simulator (so environments that do not track them report zeros).

We tested steps 3–5 in simulation on four newly invented ellipses with `RANGE = 0.35 m`, and the workflow ran cleanly. (Note that unit tests in `tests/` validate our default loops and phases, so some will naturally fail after you customize them.)

### Warning About the Barrier Certificate

The Robotarium simulator's **default** barrier certificate enforces a minimum separation of 0.32 m. With a 0.30 m communication range, no pair can ever come into range: 6 of 6 teams disconnect regardless of travel direction.

Accordingly, `four_loops.py` configures a smaller-radius barrier certificate activated only when two robots come closer than 0.155 m (measured between points 25 mm ahead of their centres, matching the simulator's convention); in all our runs, it never had to intervene. **Check with the Robotarium operators whether this configuration is acceptable before running on hardware.**

If they require the standard wall-guarding certificate, set `barrier='walls'` in `CONFIG`. It allows meetings (minimum centre separation 0.27–0.29 m) at the cost of deflecting robots during every encounter; even then, reversing robots 2 and 4 remains substantially fresher (0.60 vs. 1.11 laps mean), while 3 of 6 same-direction teams miss some meetings (peak 1.98 laps).

### Measured Results

Reversing diagonally opposite robots (2 and 4) lowered median time-averaged staleness from **1.03 to 0.55 laps** and peak staleness from **1.18 to 0.85 laps** at identical lap speeds across all 24 noisy random teams (12 teams each with two independently written tracking controllers).

Geometrically, reversing robots 2 and 4 brings all four robots near the centre almost simultaneously once per lap: two pairs exchange updates, and roughly a quarter-lap later the other two pairs meet, propagating every robot's news across the whole team. When all four travel the same way, meetings are staggered throughout the lap. This pattern is known ([`STATEMENTS.md`](../docs/STATEMENTS.md), S12 and S18) and complements max-consensus (which fixes speeds while leaving directions open; in the six photos of Fig. 9, all four robots face the same way around their loops).

Below, *places given* means every robot starts knowing the common lap rate and aligns to its coordinated phase during the opening laps; *places kept* starts robots at arbitrary phases and lets each robot adopt its neighbour's relative phase whenever it adopts its lap rate. Table reports medians (and min–max ranges) over 12 teams, in laps at the common rate, measured over the last 240 s of 780 s noisy runs:

| Condition (with noise) | Same direction: mean | Same direction: peak | Robots 2 & 4 reversed: mean | Robots 2 & 4 reversed: peak |
|---|---|---|---|---|
| **Places given** | **1.03** (1.03–1.04) | **1.18** (1.18–1.18) | **0.55** (0.54–0.56) | **0.85** (0.84–0.86) |
| Places given (second controller) | 1.03 (1.03–1.04) | 1.17 (1.17–1.18) | 0.55 (0.54–0.55) | 0.85 (0.84–0.86) |
| Places kept, random starts (11/12 reversed connected) | 1.03 (1.03–1.04) | 1.18 (1.18–1.18) | 0.55 (0.54–0.56) | 0.85 (0.84–0.86) |
| Published max-consensus, random starts (10/12 reversed connected) | 1.75 (1.05–1.85) | 2.26 (1.22–2.35) | 1.43 (0.55–1.55) | 1.93 (0.85–2.05) |
| Coordinated phases perturbed up to 0.03 lap | 1.03 (1.03–1.04) | 1.19 (1.18–1.20) | 0.57 (0.56–0.58) | 0.87 (0.86–0.89) |
| Coordinated phases perturbed up to 0.05 lap | 1.04 (1.03–1.04) | 1.19 (1.18–1.21) | 0.59 (0.56–1.40) | 0.90 (0.86–1.89) |
| Perturbed loop geometry, original phases | 1.03 (1.02–1.05) | 1.18 (1.16–1.19) | 0.56 (0.53–0.60) | 0.87 (0.84–0.93) |
| Eight circles in a $4 \times 2$ block | 1.83 (1.82–1.84) | 2.17 (2.17–2.19) | 1.34 (1.33–1.35) | 1.84 (1.84–1.85) |
| Wall-guarding barrier always on (6 teams) | 1.11 (1.07–1.13) | 1.61 (1.21–1.99) | 0.60 (0.58–0.61) | 0.90 (0.88–0.91) |

A team is counted as *connected* (*in touch*) if no robot's information is more than 8 laps old at the end; all teams connected unless noted, and staleness covers connected teams only. Speeds (and thus deviations) matched between both direction modes within 0.2% team-by-team (2.5% with the wall-guarding barrier). Zero simulator errors occurred in any run except the 0.15 m clearance stress test below.

Full tables (including noiseless runs and the second controller from random starts, where all 24 teams connected) are in `four_loops.txt`, and all 302 raw runs in `four_loops.csv`. An independent position-only verifier (`code/recheck.py`) re-scored all 302 runs: staleness agreed within 0.0011 laps, first-controller deviation within 0.3% (2% with always-on barrier), and error counts matched identically.

### Limitations and Sensitivity

See [`STATEMENTS.md`](../docs/STATEMENTS.md) (S18) for complete sensitivity tables.

- **Coordinated phases are essential.** Without them, improvements happen only by luck. Under *places kept* from random starts, 24/24 same-direction teams and 23/24 reversed teams converged to the target phases (in the remaining team, two halves never met within 780 s). Under published max-consensus from random starts, only 3/12 reversed and 4/12 same-direction teams landed near the optimal values.
- **Phase-error tolerance:** Reversed teams withstand phase errors up to 0.03 laps; at 0.05 laps, 1 of 12 teams drops a contact and its mean jumps to 1.40 laps. Same-direction teams tolerate larger offsets (~0.07 laps computed) at nearly double the staleness.
- **Communication-range sensitivity:** What governs the advantage is how far `RANGE` exceeds the loop-to-loop gap. The big gain persists up to roughly 0.13 m of excess range (just under half a loop radius): for ranges 0.24–0.35 m, reversed mean staleness is 0.52–0.58× same-direction; at 0.36–0.38 m it narrows to ~2/3; and at 0.39–0.40 m it shrinks to 0.9× because same-direction teams also become much fresher. *(Ideal kinematics, exact phases.)* The `places` command selects phases resilient to 0.02-lap errors; tighter threshold phases can help same-direction teams slightly but break easily. At 0.24 m, reversed teams lose contacts under 0.02-lap errors, whereas 0.25 m and above stay connected.
- **Loop-fitting sensitivity:** Shifting loop centres by up to 4 cm and scaling half-axes by up to 10% (yielding gaps of 0.185–0.27 m) while keeping the original phases still kept reversed mean staleness $\le 0.58\times$ across all 12 perturbed maps, with minimum separation 0.179 m and zero errors.
- **Side-by-side passing clearance:** Reversed neighbours travel side by side through contact zones and stay in range 16% of the time versus 9% for same-direction pairs. On a square of four circles, zero simulator errors occurred down to a 0.16 m gap; at 0.15 m, both triggered proximity violations (9 steps same-direction, 28 steps reversed). *(Those runs tested clearance using the 0.22 m phases; phases re-optimized for 0.16 m and 0.15 m give same-direction computed means of ~0.9 and ~0.5 laps if held exactly.)*
- **Unmodelled hardware effects:** Wheel slip, robot halts, and dropped radio packets were not simulated.

## Two Crossing Loops: The Same Effect on Fig. 4

Fig. 4 of Cha and Shell illustrates two crossing loops (a square and a diamond) as a conceptual diagram rather than an experiment. `two_loops.py` simulates those loops read off the figure (1.4 m square side, 0.16 m corner rounding, range $0.24 \times 1.4 = 0.336\text{ m}$) with noise at the fastest preferred lap rate. Medians over 12 noisy 780 s teams (last 240 s, full laps; see `two_loops.txt`, `two_loops.csv`):

| Initial placement | Same direction: mean | Same direction: peak | Robot 2 reversed: mean | Robot 2 reversed: peak | Simulator errors (same / reversed) |
|---|---:|---:|---:|---:|---|
| **Near coordinated phases** | 0.41 | **0.90** | 0.23 | **0.64** | 0 / 0 |
| Random starts, then align to coordinated phases | 0.41 | 0.90 | 0.22 | 0.64 | 0 / proximity violation in 1/12 |
| Random starts, published max-consensus | 0.45 | 0.95 | 0.22 | 0.64 | proximity violation in 2/12 / out-of-bounds in 2/12 |

Reversing one robot reduces peak staleness to **0.71×** and mean staleness to **0.55×** at identical speeds across all 12 teams with coordinated phases: the robots meet at *both* intersections each lap instead of only one. An independent script confirmed all 12 teams, and `code/recheck.py` re-scored 18 of 72 runs (staleness agreed to 0.0001 laps; error counts matched exactly). For sensitivity and why crossing loops are not universally improved, see [`STATEMENTS.md`](../docs/STATEMENTS.md) (S18b).

**Safety warning: never start robots from arbitrary phases on crossing loops.** Random starts caused proximity violations under same-direction motion and head-on deadlocks under reversed motion where the barrier certificate pushed robots off-loop and outside the arena (4 of 12 runs reflect off-loop trajectories). Coordinated phases maintain $\ge 0.17\text{ m}$ centre separation (worst noisy separation 0.162 m, safe here due to passing angles); started near those phases, the barrier triggered 10 steps across all 12 same-direction runs and 0 times with one robot reversed.

Run `two_loops.py compare --seed 3` (~10 s) to test one team both ways. Uploaded without arguments, `two_loops.py` recomputes coordinated phases automatically from `SIDE` and `RANGE` and finishes in 796–806 s including start-up.

## Eight Robots in a Row: Express Waves

Under express waves, robots synchronize *meeting times* rather than lap speeds: each robot speeds up only while carrying a wave and fills the intervening interval with whole laps near its preferred speed. `express_wave_robotarium.py` benchmarks express waves against our implementations of Cha and Shell's max-consensus and average-consensus rules, as well as a slowed common-speed baseline (theory in [`STATEMENTS.md`](../docs/STATEMENTS.md); literature credit in [`PRIOR_ART.md`](../docs/PRIOR_ART.md)).

![First 165 s of the film, chain of eight](media/chain8_first_165s.gif)

Our headline Robotarium result uses the *"calm"* wave setting (trading higher staleness for lower deviation):

> In the official Robotarium simulator (simulation, not hardware), across 12 random 8-robot chains, calm express waves incurred **0.41×** the speed deviation of the lowest-deviation common speed matching their staleness (mean ratio; range 0.28–0.68, lower on all 12 teams). Their mean staleness was **1.28×** that slowed baseline and **1.86×** full-speed max-consensus with optimized phases (peaks **1.45×** and **2.12×**). Across all 342 runs on the 8-robot chain and Fig. 9 four-loop layouts (half with pose noise, wheel error, and latency), the simulator reported zero errors.

**Full-speed max-consensus therefore remains the freshest method on the chain.**

**8-robot chain summary** (12 random teams, 780 s runs, identical initial states, position-only scoring, noiseless, mean ± std over last 240 s; deviation in laps/min summed across all robots):

| Method | Connected | Mean staleness (s) | Peak staleness (s) | Deviation (laps/min) |
|---|---:|---:|---:|---:|
| Express waves | 12/12 | 73.9 ± 7.2 | 88.2 ± 9.2 | 4.5 ± 0.9 |
| Express waves (calm setting) | 12/12 | 87.4 ± 11.3 | 113.6 ± 14.2 | **2.3 ± 0.4** |
| Slowed max-consensus (≤ waves mean staleness) | 12/12 | 67.3 ± 11.6 | 77.2 ± 13.3 | 6.0 ± 1.8 |
| Slowed max-consensus (≤ calm waves mean staleness) | 12/12 | 69.6 ± 14.7 | 79.8 ± 16.9 | 6.0 ± 1.8 |
| Ideal max-consensus (optimized phases) | 12/12 | **46.9 ± 3.4** | 53.7 ± 3.9 | 11.2 ± 2.6 |
| Published max-consensus | 10/12 | 54.5 ± 3.8 *(10 teams)* | 61.4 ± 4.2 | 11.2 ± 2.6 |
| Published average-consensus | 2/12 | 79.5 ± 3.5 *(2 teams)* | 91.2 ± 7.3 | 5.9 ± 1.8 |

A team is *connected* if final staleness stays below 240 s (staleness averages exclude disconnected teams, favouring consensus rules; deviations include all 12). Peak-matched baselines, noisy runs, and the corresponding four-loop tables appear in `results.txt`.

**How the slowed baseline is defined:** For each team, we pick whichever common lap rate — from the slowest rate matching the waves' staleness up to the fastest preferred rate — minimizes total deviation, paired with optimized starting phases. On 11–12 of the 12 chains, this optimum is simply the *median* preferred speed; slowing further worsens both staleness and deviation, which explains why the slowed baseline is often fresher than calm waves yet still deviates far more.

**Travel directions:** Every method in this table runs counter-clockwise. On the four-loop layout, reversing robots 2 and 4 makes a single common speed dramatically fresher (as shown above), so the four-loop slowed/max-consensus numbers here apply to same-direction motion only (waves were not co-optimized with direction flips here).

- **Calm waves beat *every* possible common speed** (regardless of staleness or travel direction) on 24 of 24 draws across both layouts — since no common speed can beat the median preferred rate (6.0 laps/min on the chain, 2.9 on four loops).
- **Standard waves gain less:** On the chain, standard waves achieve 0.79× the slowed baseline's deviation (saving ≥ 1% in 10/12 draws) at 1.11× mean staleness (and peak staleness favours the common speed because infrequent waves produce wider sawtooth swings).
- **Four-loop layout:** Calm waves cut deviation to 0.50× the slowed baseline at 1.18× mean staleness. Standard waves beat the slowed baseline by ≥ 1% in 9/12 draws (mean-matched) and 6/12 (peak-matched), though on 8/12 draws the schedule barely resembles a wave.
- **Information asymmetry:** Waves and the slowed baseline use a centralized offline plan; consensus runs online with local information only. Time until full team awareness on the chain averaged 82 s (waves), 95 s (calm), 78 s (slowed), and 194 s (published max-consensus).
- **Average-consensus frequently disconnects on the chain** as neighbours settle at nearly identical speeds out of phase (a failure mode also noted in Cha and Shell, amplified here by different contact zones and durations).
- **Under motion noise** on the chain, planned methods are barely affected, whereas published max-consensus keeps 8/12 teams connected and average-consensus keeps 0/12.

Overall, on small teams (4–8 robots), express waves pay off only when significantly higher staleness is acceptable — consistent with the 11-robot results in [`STATEMENTS.md`](../docs/STATEMENTS.md), Section 2.

### Safety and Execution Details

Across all 342 runs (half noisy), the simulator logged zero errors, the barrier certificate never intervened, and all 8,987 planned wave meetings occurred on schedule both with and without noise (within 0.5 s of nominal time). Minimum centre separation was 0.202 m; along-track error never exceeded 23.5 mm and cross-track error never exceeded 24 mm after the first 5 s; peak wheel speed reached 0.1999 m/s (limit 0.20 m/s). `code/recheck.py` independently confirmed exact staleness agreement, deviation within 0.42%, and zero errors.

With the arena's built-in initial-positioning drive, 24 runs finished in 801–821 s with zero errors (`official_start.txt`), and the upload script was verified once end-to-end in real time.

### If You Change the Plan

*(Findings from follow-up stress tests; scripts omitted from the repository.)*

- **Keep a communication-range reserve.** Waves are planned assuming 0.275 m effective range against a true 0.30 m range. That reserve preserved all 2,116 planned calm-wave meetings on the chain even under simultaneous 10% wheel errors, heavier pose noise, and extra latency — though it used up the entire margin (partners reached 0.33 m at nominal times, and minimum separation dipped to 0.176 m, below the 0.185 m all-heading threshold, with zero simulator errors).
- **Do not stiffen lateral steering.** Tripling the cross-track gain (`GAIN_SIDE = 180` vs. `60`) caused 625 of 2,116 meetings to fail under those disturbances and triggered a proximity violation in one run.
- **Recovery from temporary halts.** A delayed robot should sprint to the nearest whole-lap phase of the unchanged timetable (gaining or dropping a lap). In a motion-model replica using plans with a 1% lap timing margin, a single halt up to 10 s caused a one-time staleness bump of at most one period (longer halts cost more; multiple or permanent halts were untested). **Note:** the current upload script does not implement lap-skipping and always catches up its full delay.

### Video Comparison

[`media/chain8_side_by_side.mp4`](media/chain8_side_by_side.mp4) (10× playback) compares published max-consensus, slowed max-consensus, and calm waves side by side on a median chain draw. Violet highlights a robot carrying news from robot 1 that its downstream neighbour has not yet received; yellow highlights the reverse wave from robot 8.

## Experimental Setup

- **Four loops:** Ellipses fitted to Fig. 9(a) of Cha and Shell, adjusted by 1–2 cm to give uniform 0.22 m inter-loop gaps (not the authors' raw trajectories); 0.30 m communication range matches the circles depicted there.
- **Chain:** Eight 0.30 m-radius circles arranged in a horseshoe with $\ge 0.22\text{ m}$ gaps (robots 1 and 8 at the ends).
- **Proximity threshold:** Simulator flags robots whose points 25 mm ahead of their centres come within 0.135 m, so $\ge 0.185\text{ m}$ centre separation is safe at any heading.
- **Random teams:** Preferred lap rates drawn uniformly from 30–100% of a common feasible cap (90% of physical max), requiring fastest $\ge 1.8\times$ slowest (Cha and Shell do not publish their rate distribution). Wave plans stay between half a robot's preferred speed and the team's fastest preferred speed.
- **Start conditions:** Study runs bypass the arena's start-up drive, initializing robots with up to 4 cm and 0.18 rad pose offset.
- **Noise model:** 3 mm and 0.02 rad pose noise, up to 4% constant per-wheel bias plus 3% per-step wheel noise, and 2 control steps (66 ms) latency (our synthetic model, not measured on hardware).
- **Consensus rules:** Pairwise max- or average-frequency updates while within range, executed using the same loop-tracking controller as waves.
- **Wave planner:** Standalone periodic timetable search seeded from two-wave schedules (10–30 s before motion starts; separate from the `expresswaves` package), targeting either the mean-preferred-speed staleness or up to $1.3\times$ that value ("calm"), calibrated on draws 0–3.
- **Terminology mapping:** *Lap rate* and *phase* correspond to *speed* and *place* in [`which-way-round.pdf`](../which-way-round.pdf); *connected* (*in touch*) uses the thresholds stated beneath each table.
- **Phase parameterization:** Arc length rolled by the outer wheel, so constant lap rate equals constant wheel speed (measured over 0.5 s windows).
- **Controllers:** Primary controller steers toward the nearest loop point and corrects along-track phase error within 0.195 m/s wheel speed; the second four-loop controller tracks a constant-ground-speed moving carrot. Both sit behind the small barrier certificate.

## Commands Reference

Run from `robotarium/` after installing the simulator above:

```bash
venv/bin/python four_loops.py                       # upload mode: robots 2 & 4 reversed, live GUI, ~13 min
venv/bin/python four_loops.py study                 # all 302 runs (~45–90 min on 1 core; resumable)
venv/bin/python four_loops.py table > four_loops.txt

venv/bin/python two_loops.py                        # upload mode: robot 2 reversed, live GUI, ~13 min
venv/bin/python two_loops.py compare --seed 3
venv/bin/python two_loops.py study                  # all 72 runs (~10 min)
venv/bin/python two_loops.py table > two_loops.txt

venv/bin/python express_wave_robotarium.py          # upload mode: chain, draw 4, calm waves, live GUI (~13 min)
venv/bin/python express_wave_robotarium.py --headless --skip-init --scenario fig9 --method slowed --rate 2.5 --seed 6
venv/bin/python code/study.py --quick               # 1 draw per layout, cross-checked against results.csv (~3 min)
venv/bin/python code/study.py                       # full 342-run study (~80 min on 1 core)
venv/bin/python code/tables.py > results.txt
venv/bin/python code/recheck.py                     # independent position-only audit of all runs
venv/bin/python code/common_phases.py               # search for optimal common-speed phases
venv/bin/python code/official_start.py > official_start.txt
venv/bin/python code/render.py chain8 4 media/chain8_side_by_side.mp4 --crf 31   # requires ffmpeg
ffmpeg -t 16.5 -i media/chain8_side_by_side.mp4 -filter_complex "fps=10,crop=1920:700:0:0,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" media/chain8_first_165s.gif

venv/bin/pip install pytest
venv/bin/python -m pytest tests                     # most tests need neither the simulator nor saved study data
```

`../reproduce.sh full loops` reruns the 374 runs of the first two scripts (~1 hour). On the reference machine, 366 matched digit-for-digit; the other 8 use randomized arena start-up positions and agreed within 0.001 laps.

## Limitations

- **Simulation only.** The Robotarium simulator omits wheel slip, inertia, battery sag, and dropped robots, and applies instantaneous speed changes. Results like "2,116 of 2,116 meetings" verify planner-controller compatibility rather than guaranteeing identical hardware performance.
- **Centralized planning.** Wave timetables and phase-optimized slowed baselines require global knowledge of loops, preferred rates, initial phases, and a shared clock; published consensus rules require none of these.
- **Decentralized & lossy regimes** live in [`../online`](../online) (leaderless waves, packet loss — which hurts plain waves more than repaired max-consensus — and our re-implementation of Cha and Shell's role-based couriers).
- **Average savings, heuristic plans.** Wave deviation fluctuates across a period (0.5–5.9 laps/min in the filmed chain run), and neither the wave search nor the common-speed phase search carries an optimality guarantee.
- **Small sample scope.** Two primary layouts, 12 draws each (12–24 for reversed four-loop runs, 12 for crossing loops), with our own chosen geometries, preferred speeds, and ranges.
