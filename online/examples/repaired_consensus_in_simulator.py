"""The class of repaired_consensus.py dropped into the event-driven simulator, on the 300 teams of the table "connected".

python examples/repaired_consensus_in_simulator.py [teams]
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # also runs without an install

from expresswaves_online.protocol import calibrated_chain  # noqa: E402
from expresswaves_online.simulator import Team, circle  # noqa: E402

from repaired_consensus import PublishedMaxConsensus, RepairedMaxConsensus, wrap  # noqa: E402


class Everybody:
    """Adapter: hands the simulator's events to one object per robot.  Without noise the wheels follow the plan, so no phase hold is needed."""

    def __init__(self, Rule, preferred, top_speed, seed):
        rng = random.Random(seed)
        self.robots = [Rule(p, top_speed, rng=rng) for p in preferred]

    def start(self, team):
        for i, robot in enumerate(self.robots):
            team.set_speed(i, robot.speed(0, team.get_phase(i)))

    def contact(self, team, i, j):  # j = i + 1; they touch at phase 0 of i and phase 1/2 of j
        a, b = self.robots[i], self.robots[j]
        to_a, to_b = b.message(), a.message()
        lead = wrap(team.get_phase(i)) - wrap(team.get_phase(j) - 0.5)
        a.meet(j, to_a, lead)
        b.meet(i, to_b, -lead)
        for k in (i, j):
            team.set_speed(k, self.robots[k].planned_speed() if hasattr(self.robots[k], "planned_speed") else self.robots[k].agreed)


def connected(Rule, seed, n=11):
    preferred, phase, lo, hi = calibrated_chain(seed, n)
    team = Team([circle(2.02 * i, 0) for i in range(n)], 0.25, preferred, phase, pairs=[(i, i + 1) for i in range(n - 1)])
    r = team.run(4000, Everybody(Rule, preferred, hi[0], seed), measure_from=2500)
    return r.informed and r.staleness_peak < 600


if __name__ == "__main__":
    teams = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    for Rule in (PublishedMaxConsensus, RepairedMaxConsensus):
        print(f"{Rule.__name__:24} {sum(connected(Rule, s) for s in range(teams))} of {teams} teams connected")
