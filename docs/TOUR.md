# A tour, one command per part

Run all commands from the top folder of the repository. You need Python 3.9 or newer and a C++ compiler. Install the planner first, in an environment of its own; matplotlib is only for pictures and the paper's scripts:

```
python3 -m venv .venv && . .venv/bin/activate
pip install . matplotlib
```

Every excerpt below was printed by the command above it. *Age of the oldest news* means: how old the oldest news is that any robot has of any other.

## See it move

<img src="media/demo.png" width="720" alt="The demo: four loops with robots 2 and 4 turned round, and the age of the oldest news before and after">

Open `demo/index.html` in a browser; it is one file and works offline. **Which way round?** Click robots on the four loops or on a 4 × 4 patrol grid to turn them round, and watch the age of the oldest news. **When to hurry** compares two teams in a row: max-consensus, where everybody ends at the fastest preferred speed, and express waves, where a robot hurries only while it carries news. Move K, the number of laps from one wave to the next, and watch which robots speed up. The box "no staler than the waves" keeps the comparison fair.

## Which way round

```
python examples/turn_round.py
```

This runs two crossing loops as in Fig. 4 of the IROS paper, then a patrol grid of 16 robots. Each team starts from the best places on its loops that a search finds. It takes half a minute (excerpt):

```
Two crossing loops as in Fig. 4, best starts for each, age of the oldest news in laps:
    both turn the same way   peak 0.90, time mean 0.40
    directions chosen        peak 0.64, time mean 0.23   (one robot turned round)

4 x 4 loops: news at most 2.837 laps old if everybody turns the same way, 1.846 laps with these directions:

    right  left   right  left
    left   right  left   right
    right  left   right  left
    left   right  left   right
```

The paper says .22 where this program says .23. For the paper every start was played from the positions (.2235 laps); the planner counts only meetings inside its convex patches, which cover 96% of the region where the two are in range (.2253 laps).

For your own loops: `expresswaves freshest team.json --directions free`. Opposite turns do not suit every map, so the planner tries the directions out.

## When to hurry

```
expresswaves plan paper/example_team.json --times-consensus 1.5
```

This team has eleven loops in a row, and its news may be 1.5 times as old as with max-consensus at full speed. Times are in kiloseconds (ks). After about 5 seconds (excerpt):

```
RECOMMENDED            waves: 27.4% less deviation than one slower common speed at the same peak staleness
  peak staleness       5.46 ks (guaranteed while the timetable is kept)
  mean staleness       4.323 ks
  team deviation       2.179 laps per ks = 35% of ideal max-consensus
slowed common speed    peak 5.46, mean 5.21 ks, deviation 3 laps per ks   [speed 1]
checker                peak staleness 5.4603, mean 4.3234, team deviation 2.1794: all rules kept
```

Put your own loops into the JSON file; the [manual](PLANNER.md#the-team-file) describes it. If slowing everybody down is the better choice for your team, the planner says so. The search has a time limit, so the gain depends on the machine and the number of threads: here it lay between about 27 and 35%.

**For real robots add `--late 0.01`.** Then every robot may be up to 1% of a lap off its timetable; without it a late robot can miss meetings.

More [examples](../examples) to start from, the first four about a minute or less each:

| example | what it shows |
|---|---|
| `chain11.py` | a row, the whole trade-off as a table, the plan saved as a file |
| `tree.py` | loops of different sizes that touch, speeds in metres per second |
| `patrol_map.py` | nine rounds along the streets of a small town |
| `chain1000.py` | a thousand robots, and a hundred thousand |
| `who_drives_where.py` | who should drive which loop, if the loops are alike and a preferred speed belongs to the robot; a minute and a half |

## Robotarium

```
python robotarium/four_loops.py table
```

prints the tables from the saved runs, with and without robots turned round; `robotarium/two_loops.py table` and `robotarium/code/tables.py` do the same for the crossing loops and for eight robots in a row. Once the official simulator is installed,

```
python robotarium/four_loops.py compare --seed 3
```

drives one team both ways, with noise, in 10 to 20 seconds, and ends with

```
two robots turned round: mean age x 0.53, peak x 0.72, deviation x 1.00
```

[robotarium/README.md](../robotarium/README.md) says how to install the simulator and how to run `four_loops.py` on the real Robotarium with your own loops and talking range. Read its warning first: the simulator's safety filter, the "barrier certificate", by default keeps robots .32 m apart, too far to talk at .30 m. All of this is simulation; there is a [film](../robotarium/media/chain8_side_by_side.mp4) of the waves.

## Nobody in charge

```
python online/examples/repaired_consensus.py
```

Published max-consensus and our repair of it. Nothing but Python, 15 to 25 seconds:

```
teams that keep exchanging news (peak staleness below 600 min), of 16
  no disturbance                             PublishedMaxConsensus    12   worst of these 73 min
  no disturbance                             RepairedMaxConsensus     16   worst of these 72 min
  robot 5 halted for 5 minutes at t = 2000   PublishedMaxConsensus     0
  robot 5 halted for 5 minutes at t = 2000   RepairedMaxConsensus     16   worst of these 72 min
```

The class at the top of that file can be copied as it is, if all robots turn the same way. If some neighbours turn opposite ways, leave out the second of its four additions, the "trim". More methods, and when to use which: [online/README.md](../online/README.md).

| command | what it shows | time |
|---|---|---|
| `python online/examples/mirror_rule.py` | 16 robots on a grid find opposite turns by meeting each other | 15 to 25 s |
| `python online/examples/poor_radio.py` | 11 robots, two of five meetings lost: they agree on a timetable in which everybody drives whole laps between meetings. It is compared with its rivals, also when one robot becomes slow | 10 to 30 s |
| `cd online; python -m expresswaves_online show connected` | all methods on 300 teams like those of Fig. 8 of the IROS paper, from the saved runs; `run connected` computes them again | 1 s; 2 min |

## Inside a graph of convex sets

```
python gcs/example.py
```

Four robots in a row, allowed peak 3.6 laps, about half a minute (excerpt; the unit of speed is the top speed):

```
one common speed: 0.69 laps per time unit, deviation 0.8400
graph of convex sets: deviation 0.5571, limit for plans of this kind 0.5571, 20 s
played from positions: peak staleness 3.6000, mean 2.9366, team deviation 0.5571: all rules kept
```

It does not compete with the planner above, which finds better plans. Details: [gcs/README.md](../gcs/README.md).

## Checks, paper and tests

```
python checks/s12_opposite_turns.py
```

tries to break the theorem on opposite turns on grids (S12 in [STATEMENTS.md](STATEMENTS.md)), in 10 to 15 seconds (excerpt):

```
1. 77 grids up to 12 x 12: opposite turns max(k, m) / 2, same turn (k + m) / 2 - 3/4 (rows: k / 2): all equal
2. outer columns of 1 to 10 robots, all 2046 choices of directions: some robot is never helped: True
```

| command | what it does | time |
|---|---|---|
| `python checks/run_all.py` | all 25 programs; ends with a list of 25 times "passed" | 6 to 12 min |
| `python checks/s9_limits.py` | how far our plans for 11 robots are from the best possible (Table 1 of the paper) | 12 s |
| `python paper/scripts/worked_example.py` | the example of Section 3 of the paper, twenty robots: the waves deviate by 2 W, and no strategy can do better at that age | seconds |
| `./reproduce.sh paper` | builds `which-way-round.pdf` again; needs LaTeX | seconds |
| `python -m pytest` | 460 tests of the planner | 7 to 13 min |
| `python -m pytest gcs/test_gcs.py` | 15 tests, one needs Drake | 1 min |
| `python -m pytest robotarium/tests` | 21 tests, three need the simulator | 5 s, 20 to 40 s with it |
| `cd online; python -m pytest tests` | 215 tests | 5 to 10 min |
| open `demo/index.html?test` | plays 540 rows of robots and both teams on the four loops from positions, and prints "PASSED" under the headline | |

`pip install pytest` first. Tests whose extra software is missing are skipped. To run everything in one go, use `./reproduce.sh quick` (10 to 20 minutes) or `./reproduce.sh full` (about 11 hours). They need Python 3.9 or newer, a C++ compiler and the network; the paper also needs LaTeX, and the Robotarium part git and Python 3.11 or newer. Without these the two parts are skipped. [paper/NUMBERS.md](../paper/NUMBERS.md) names the source of every number in the paper.
