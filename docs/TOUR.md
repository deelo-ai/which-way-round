# A Guided Tour: One Command per Component

Run all commands below from the repository root. You will need Python 3.9 or newer and a C++ compiler. Start by installing the planner into a fresh virtual environment (`matplotlib` is needed only for plots and paper figures):

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install . matplotlib
```

Every terminal excerpt below was captured directly from the preceding command. Throughout, *staleness* (or *age of the oldest news*) denotes the age of the oldest update that any robot holds about any other.

## Interactive Visualization

<img src="media/demo.png" width="720" alt="Interactive demo showing four loops with robots 2 and 4 reversed, alongside staleness before and after">

Open [`demo/index.html`](../demo/index.html) in a browser — it is a single self-contained file and works completely offline.

- **Which way round?** Click individual robots on the four-loop layout or on a $4 \times 4$ patrol grid to flip their travel directions and watch the staleness respond in real time.
- **When to hurry:** Compare two teams along a chain — max-consensus (where everyone settles at the fastest preferred speed) versus express waves (where each robot speeds up only while relaying a wave). Adjust $K$, the number of laps between consecutive waves, to see which robots accelerate. Enabling *"no staler than the waves"* keeps the common-speed comparison fair.

## Choosing Travel Directions

```bash
python examples/turn_round.py
```

This script evaluates two crossing loops (fitted to Fig. 4 of Cha and Shell) followed by a $4 \times 4$ patrol grid of 16 robots, optimizing initial phases for each configuration. It runs in about 30 seconds (excerpt):

```text
Two crossing loops as in Fig. 4, best starts for each, age of the oldest news in laps:
    both turn the same way   peak 0.90, time mean 0.40
    directions chosen        peak 0.64, time mean 0.23   (one robot turned round)

4 x 4 loops: news at most 2.837 laps old if everybody turns the same way, 1.846 laps with these directions:

    right  left   right  left
    left   right  left   right
    right  left   right  left
    left   right  left   right
```

*(Why 0.23 here vs. 0.22 in the paper?)* For the paper, candidate starts were replayed directly from exact robot positions (giving 0.2235 laps); the planner instead evaluates meetings inside convex inner approximations covering 96% of each rendezvous region (giving 0.2253 laps).

To optimize travel directions on your own loops, run `expresswaves freshest team.json --directions free`. Because alternating directions does not help on every topology (such as honeycombs), the planner tests candidate direction assignments automatically.

## Express-Wave Planning

```bash
expresswaves plan paper/example_team.json --times-consensus 1.5
```

This plans for 11 robots in a row, allowing peak staleness up to 1.5× that of full-speed max-consensus (times are in kiloseconds, ks). After roughly 5 seconds (excerpt):

```text
RECOMMENDED            waves: 27.4% less deviation than one slower common speed at the same peak staleness
  peak staleness       5.46 ks (guaranteed while the timetable is kept)
  mean staleness       4.323 ks
  team deviation       2.179 laps per ks = 35% of ideal max-consensus
slowed common speed    peak 5.46, mean 5.21 ks, deviation 3 laps per ks   [speed 1]
checker                peak staleness 5.4603, mean 4.3234, team deviation 2.1794: all rules kept
```

You can describe your own loops in a JSON team file (see the [planner manual](PLANNER.md#the-team-file)). Whenever slowing everyone to a single common speed outperforms waves, the planner recommends that instead. Because the local search is time-limited, exact savings vary slightly by machine and thread count (roughly 27–35% on this example).

**Tip for physical robots:** Add `--late 0.01` so that every robot can drift by up to 1% of a lap ahead of or behind schedule without missing meetings.

Additional scripts in [`examples/`](../examples) (the first four each run in about a minute or less):

| Example | What it demonstrates |
|---|---|
| `chain11.py` | Full staleness-vs.-deviation trade-off table for an 11-robot chain, with saved timetable output |
| `tree.py` | Touching loops of varying sizes, with speeds specified in metres per second |
| `patrol_map.py` | Nine patrol loops arranged along the streets of a small town |
| `chain1000.py` | Scaling to 1,000 and 100,000 robots |
| `who_drives_where.py` | Optimal assignment of robots to identical loops when preferred rates belong to individual robots (~90 s) |

## Robotarium Simulations

```bash
python robotarium/four_loops.py table
```

This prints summary tables from the saved runs comparing same-direction and reversed-direction teams on the four loops. Similarly, `robotarium/two_loops.py table` and `robotarium/code/tables.py` print tables for the two crossing loops and the 8-robot chain.

Once the official Robotarium simulator is installed, run a single noisy comparison (10–20 seconds):

```bash
python robotarium/four_loops.py compare --seed 3
```

which ends with:

```text
two robots turned round: mean age x 0.53, peak x 0.72, deviation x 1.00
```

See [`robotarium/README.md`](../robotarium/README.md) for installation instructions and a step-by-step guide to running `four_loops.py` on the real Robotarium with your own loops and communication range. Be sure to read its warning about the simulator's default barrier certificate (which keeps robots 0.32 m apart, preventing communication at a 0.30 m range). All Robotarium results here are simulated; a side-by-side video of the 8-robot express waves is available at [`robotarium/media/chain8_side_by_side.mp4`](../robotarium/media/chain8_side_by_side.mp4).

## Decentralized Coordination (No Central Planner)

```bash
python online/examples/repaired_consensus.py
```

This compares published max-consensus against our repaired version in pure Python (15–25 seconds):

```text
teams that keep exchanging news (peak staleness below 600 min), of 16
  no disturbance                             PublishedMaxConsensus    12   worst of these 73 min
  no disturbance                             RepairedMaxConsensus     16   worst of these 72 min
  robot 5 halted for 5 minutes at t = 2000   PublishedMaxConsensus     0
  robot 5 halted for 5 minutes at t = 2000   RepairedMaxConsensus     16   worst of these 72 min
```

The controller class at the top of `repaired_consensus.py` is self-contained and ready to reuse when all robots travel in the same direction (if some neighbours travel in opposite directions, omit its second addition, the phase trim). See [`online/README.md`](../online/README.md) for all decentralized protocols and guidance on choosing between them.

| Command | What it demonstrates | Runtime |
|---|---|---|
| `python online/examples/mirror_rule.py` | 16 robots on a square grid autonomously discover alternating travel directions through local meetings | 15–25 s |
| `python online/examples/poor_radio.py` | 11 robots losing 40% of meetings agree on a whole-lap timetable, compared against baselines including a degraded slow robot | 10–30 s |
| `cd online; python -m expresswaves_online show connected` | Displays saved results across 300 teams modelled on Fig. 8 of the IROS paper (replace `show` with `run` to recompute) | 1 s (show) / 2 min (run) |

## Graphs of Convex Sets (GCS) Study

```bash
python gcs/example.py
```

Plans a 4-robot chain with peak staleness at most 3.6 laps (speed normalized to top speed, ~30 seconds, excerpt):

```text
one common speed: 0.69 laps per time unit, deviation 0.8400
graph of convex sets: deviation 0.5571, limit for plans of this kind 0.5571, 20 s
played from positions: peak staleness 3.6000, mean 2.9366, team deviation 0.5571: all rules kept
```

This is an exploratory companion study rather than a replacement for the main planner (which finds lower-deviation schedules). See [`gcs/README.md`](../gcs/README.md) for details.

## Checks, Paper, and Tests

```bash
python checks/s12_opposite_turns.py
```

Stress-tests the alternating-turns grid theorem (S12 in [`STATEMENTS.md`](STATEMENTS.md)) in 10–15 seconds (excerpt):

```text
1. 77 grids up to 12 x 12: opposite turns max(k, m) / 2, same turn (k + m) / 2 - 3/4 (rows: k / 2): all equal
2. outer columns of 1 to 10 robots, all 2046 choices of directions: some robot is never helped: True
```

| Command | Description | Runtime |
|---|---|---|
| `python checks/run_all.py` | Runs all 25 verification scripts (ends with 25 "passed" lines) | 6–12 min |
| `python checks/s9_limits.py` | Measures how close our 11-robot plans are to the global lower bound (Table 1 of the paper) | ~12 s |
| `python paper/scripts/worked_example.py` | Reproduces the 20-robot worked example in Section 3 (deviation $2W$, provably optimal at that staleness) | Seconds |
| `./reproduce.sh paper` | Recompiles `which-way-round.pdf` (requires LaTeX) | Seconds |
| `python -m pytest` | Runs all 460 planner unit and regression tests | 7–13 min |
| `python -m pytest gcs/test_gcs.py` | Runs 15 GCS tests (one requires Drake) | ~1 min |
| `python -m pytest robotarium/tests` | Runs 21 Robotarium tests (three require the official simulator) | 5 s (20–40 s with simulator) |
| `cd online; python -m pytest tests` | Runs 215 decentralized-protocol and simulator tests | 5–10 min |
| Open `demo/index.html?test` | Replays 540 chain configurations and both four-loop teams from positions, printing "PASSED" under the title | Seconds |

Install `pytest` first (`pip install pytest`); tests whose optional dependencies are absent are skipped automatically. For end-to-end reproduction, run `./reproduce.sh quick` (10–20 minutes) or `./reproduce.sh full` (~11 hours). Both need Python 3.9+, a C++ compiler, and network access; rebuilding the paper also requires LaTeX, and the Robotarium suite requires `git` and Python 3.11+ (missing optional tools simply skip those stages). [`paper/NUMBERS.md`](../paper/NUMBERS.md) traces every numerical claim in the paper to its exact source.
