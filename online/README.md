# Decentralized Coordination: Rules and Protocols Without a Central Planner

When robots patrol closed loops continuously and communicate only upon meeting, how well can they coordinate with **no central planner, no leader, and no shared clock**? This folder explores that question in simulation, as the decentralized companion to J. Cha and D. A. Shell, *Planning and Execution for Multi-robot Cyclic Rendezvous via Graphs of Convex Sets* (IROS 2026) and our main repository ([`../README.md`](../README.md)).

Contents:

- **Re-implementations of the IROS paper's rules** (average-consensus, max-consensus, and role-based accommodation — our own code, not the authors'), plus a **repaired max-consensus** that serves as our strongest simple baseline;
- **A leaderless express-wave protocol** that brings robots from zero initial knowledge to a synchronized express-wave schedule, stress-tested under speed noise, clock drift, halts, robot failures, and packet loss;
- **Decentralized whole-lap timetables for lossy radios**, computed locally by chain robots within the protocol, paired with a self-test that detects when a robot suffers a speed drop;
- **The mirror rule for square grids**, enabling robots to discover alternating travel directions purely through local meetings (nearly halving staleness);
- **Two completely independent simulators** sharing no code, plus one-command reproduction of every documented table from saved full runs.

| If you want to… | Run or read |
|---|---|
| See each method in action (10–30 s) | `python examples/repaired_consensus.py`, `examples/mirror_rule.py`, `examples/poor_radio.py` |
| Copy a standalone drop-in controller | The class at the top of [`examples/repaired_consensus.py`](examples/repaired_consensus.py) (pure Python) |
| Pick the right method for your radio | [Method selection guide below](#which-method-for-which-radio) |
| Read protocol details, proofs, and benchmarks | [`docs/PROTOCOL.md`](docs/PROTOCOL.md) (complete tables in [`docs/ALL_TABLES.md`](docs/ALL_TABLES.md)) |
| Check calibration against IROS Fig. 8 or run custom loops | [`docs/SIMULATOR.md`](docs/SIMULATOR.md) |

Run all commands on this page from the `online/` directory. Theoretical statements live in [`../docs/STATEMENTS.md`](../docs/STATEMENTS.md), and the centralized planner lives in [`../expresswaves`](../expresswaves).

**Terminology.** *Staleness* is the age of the oldest update any robot holds about any other. *Deviation* is the sum across all robots of $|\text{speed} - \text{preferred speed}|$. A team is flagged *above 600 minutes* if its staleness exceeds 600 min at any point during the evaluation window (the last 1,500–9,000 min of a run, noted per table), and *cut* (disconnected) if it remains above 600 min for at least half of that window.

## A Practical Repair to Max-Consensus

On chains modelled after Fig. 8 of Cha and Shell, published max-consensus frequently splits a team permanently: two robots adopt identical speeds out of phase and never meet again. In our model, such splits can remain hidden in Fig. 8's staleness curve because pairs that never communicated appear to be omitted from the plotted average.

Four local additions eliminate nearly all of these splits: (1) a small random initial lowering of entry speed, (2) a pairwise phase trim after meetings, (3) a shared speed cap, and (4) a phase hold modulo whole laps. On our model of the IROS teams, **299 of 300 teams connect** within 4,000 minutes instead of **188 of 300**, at virtually the same staleness.

**Why this helps so much:** In the IROS paper, preferred speeds lie on a 0.0001 Hz grid, creating frequent ties for the fastest robot. Our repair rescues 112 teams and loses 1 (net +111): 98 of that net gain come from teams with tied fastest robots (117/118 connect vs. 19/118 before), and 13 from tie-free teams (182/182 vs. 169/182). When preferred speeds are continuous (no ties), both rules connect 98–99% of noiseless 11-robot teams within 4,000 min — there, the repair's main payoff appears under speed noise (at 2% noise, 1/100 teams cut vs. 21/100) and after temporary halts.

```bash
# Compare published vs. repaired max-consensus in a tiny standalone simulator, with and without a halt (~15 s)
python examples/repaired_consensus.py
# Run the exact same class in our main simulator across 300 teams (~10 s)
python examples/repaired_consensus_in_simulator.py
```

The second script reports 188 vs. 297 (the standalone class draws a different RNG stream than the 299 table run; its three remaining teams connect between 3,500 and 6,600 min).

**Limitations of the repair:** When preferred speeds are nearly identical across the team, up to one-fifth of teams still fail to connect, and cyclic graphs lose more. **Critical warning: when neighbouring robots travel in opposite directions, the phase trim drives teams apart — disable it there** (see [`PROTOCOL.md`](docs/PROTOCOL.md), §§4 and 7).

## Which Method for Which Radio

| Radio reliability | Chains and rings | Trees and cyclic graphs |
|---|---|---|
| **Up to ~10% lost meetings** | Express waves, $K = 4\text{–}6$ laps/period with 5% speed reserve (`"waves, 5% reserve"`) | Same (`"waves, 5% reserve"`) |
| **> 10% loss (including bursts)** | Decentralized whole-lap timetables (`"whole laps, gentle"`) | Express waves with $K = 3$ or $4$ |
| **Any radio, maximum freshness required** | *Same direction:* repaired max-consensus (`"max repaired, trim used up"` — ~2× deviation, occasional disconnects). *Mixed directions:* see next column | *Same direction:* `"max repaired, trim used up"`. **Mixed/opposite directions: do NOT use trim** (at 40% loss, 33–56/100 cut with decaying trim and 79–90/100 with plain trim). Use `"max repaired, no trim"` (1–3/100 cut), or $K = 3$ waves if radio is reliable |

Method names match `methods.METHODS`. None require a leader, central planner, or synchronized clock. For square grids, use the mirror rule ([`PROTOCOL.md`](docs/PROTOCOL.md), §9). If a robot can suffer permanent speed degradation, enable the self-test (`self_test=1`, enabled by default for whole-lap timetables), which detects speed losses of ~15% or more.

Under **40% loss in sustained bursts**, no method here performs well — every method leaves most teams briefly above 10 hours of staleness (bursts were tested on chains only).

**How decentralized whole-lap timetables work:** Each robot completes an integer number of laps per period, and adjacent robots meet multiple times per period, so a single dropped meeting costs only one lap rather than a full wave period. Each robot computes the same timetable locally from the preferred speeds collected via gossip (~1 s for 11 robots, ~30 s for the 40-robot cap).

Across 200 fresh 11-robot chains tested under four loss regimes (20% and 40% loss, independent and in 3-lap bursts), whole-lap timetables achieved **0.60× the deviation of the best equally stale common speed** (median; strictly lower across all 800 runs, worst 0.92×). By comparison, standard express waves scored 0.79–0.92× (0.69–0.80× for `"waves, 5% reserve, no waiting and no search"`).

*Caveats:* The `"whole laps, gentle"` parameters were tuned on separate teams after an initial `"whole laps"` setting gave 10–18% fresher news at 0.81–0.82× deviation (behind the best waves). One of the 800 runs ended disconnected (0 at the first setting, which cut ~1% of teams under 40% bursts on other draws). Most tests used 11 robots; chains of 5, 20, and 40 (ratio 0.60–0.64; 10 teams of 40) and rings were tested under independent loss only. Under reliable radios, express waves are either fresher or gentler. After a permanent robot failure or slowdown, some teams experience multi-hour staleness before recovering.

## Summary of Main Findings

| Topic | Key result |
|---|---|
| **Freshest overall** | When all robots turn the same way, repaired max-consensus is freshest — including under up to 10% speed noise, temporary halts, and lost meetings. (Noise and halt resilience are *not* advantages of waves.) With opposite turns, see the table above. |
| **Lowest deviation at moderate staleness** | Express waves with $K \ge 4$. On 11-robot chains with up to 5% noise, $K = 4$ (5% reserve) cuts deviation just below half of repaired max-consensus at 43–49% higher mean staleness; $K = 6$ (contact regions, 3% reserve) uses 36–41% of its deviation at 46–52% higher staleness. |
| **Waves vs. equally stale common speed** | On 11-robot chains, waves save 17–29% deviation at $K = 4$ and ~40% at $K = 6$ (mean and most teams, not all). $K = 1$ *is* a slowed common speed, $K = 2$ loses to slowing down, and $K = 3$ roughly ties. Centrally timed $K = 3$ waves win on 98% of random 30-robot chains and 100% of tested chains with $\ge 100$ robots ([`STATEMENTS.md`](../docs/STATEMENTS.md)). |
| **Connectivity** | With $K \ge 4$ and lossless radio, every wave team reached full awareness and stayed below 600 min across start-up, tree, and cyclic-graph runs; repaired max-consensus loses a few teams, and published max-consensus loses many. |
| **When published max-consensus is safe** | Proved to connect eventually whenever there are no disturbances, a unique fastest preferred speed, and no small rational ratio (such as 1/2) to that top speed. |
| **40% lost meetings (600 chains)** | Express waves ($K = 4$) average 284 min staleness vs. 163 min for repaired max-consensus — **0 wave teams cut vs. 17 repaired-rule teams cut** (50 vs. 34 briefly exceeded 600 min). |
| **Permanent robot failure** | Express waves wait 8 periods before declaring a neighbour dead: median recovery is 6.5 hours on chains/trees at $K = 4$ (9.6–9.8 h at $K = 6$), and 28–34 periods on cyclic graphs — the cost of tolerating lost meetings. |
| **Robot stuck at half speed permanently** | With the self-test enabled, 0/600 wave teams exceed 600 min (without it, 187/600 exceed 600 min, 0 cut). Repaired max-consensus depends critically on its trim: 527/594 fail with plain trim vs. **0/595** with decaying trim — though at 3× the waves' deviation (4.8 vs. 1.6 mHz) for fresher news (125 vs. 143 min). |
| **Square grids (mirror rule)** | Reaches peak staleness 1.9, 3.5, and 5.6 laps on $4 \times 4$, $7 \times 7$, and $11 \times 11$ grids, vs. 3.3, 6.4, and 10.5 laps for the best same-direction rule at comparable deviation. (Max-consensus pre-assigned opposite directions matches the steady-state freshness but starts slower and disconnects more teams.) Needs speed reserve $\approx 2\times$ speed noise; degrades under 40% random loss or 20% burst loss; unhelpful on chains. |

For an explicit list of what is *not* claimed, see [`PROTOCOL.md`](docs/PROTOCOL.md), Section 10.

## Installation

Requires Python 3.9+, `numpy`, and a C++17 compiler (`matplotlib` is needed only for regenerating `fig8.png`):

```bash
pip install -e .
ew-online list
```

The package `expresswaves_online` is completely independent of the centralized planner `expresswaves`. You can also invoke `python -m expresswaves_online` directly from `online/` without installing. Use an editable install (`pip install -e .`) or pass `--results` so table commands locate the saved CSVs in `results/`.

## Working with Tables

```bash
ew-online list              # list all 36 tables, descriptions, and full-run durations
ew-online show connected    # print a table from saved full runs (`all` prints every table)
ew-online run connected     # recompute a table and diff row by row against the saved CSV
ew-online run all --quick   # verify a quick subset of all 36 tables (1–3 min)
ew-online figure fig8.png   # regenerate Fig. 8 comparison curves against Cha and Shell
```

Recomputing all 36 full tables takes ~4 hours with 2 worker processes (the default `--processes`; outputs are invariant to process count; some `list` estimates reflect a loaded CPU).

**Floating-point reproducibility:** On the reference platform (x86-64 with AVX2/FMA, `g++ 13.3.0`), runs match digit-for-digit. Other architectures or compiler flags round sums differently, which can flip borderline grazing meetings (a plain `-O3` build altered ~1 in 10 quick-test rows).

## Code Layout

| Path inside `expresswaves_online/` | Role |
|---|---|
| `simulator.py`, `instances.py`, `timetables.py` | Event-driven simulator, benchmark team generators, and centrally timed chain references |
| `protocol.py`, `methods.py` | Decentralized protocol and baselines in a shared fixed-step simulator; named methods and disturbances |
| `whole_laps.py` | Local solver for decentralized whole-lap timetables (chains up to 40 robots) |
| `tables_*.py`, `runner.py`, `cli.py` | Definitions, execution, caching, and diffing for all 36 tables |
| `cpp/` | C++17 cores for both simulators (`robot.hpp` enforces strict local-knowledge boundaries) |
| `data/` | Digitized curves from Fig. 8 of Cha and Shell |

[`docs/fill_tables.py`](docs/fill_tables.py) automatically injects formatted tables from `results/` into the three documentation files in `docs/`.

**Tests:** Run `pip install pytest scipy && python -m pytest tests` (5–10 min). `tests/test_protocol.py` directly tests the behavioral claims summarized above.
