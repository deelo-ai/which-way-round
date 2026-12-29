"""Max-consensus that does not lose robots: four local lines to add to the published rule.  Needs nothing but Python; copy the class.

Published max-consensus sometimes leaves a team in two halves for ever: two robots end up equally fast but out of phase, so they never meet
again.  Four local additions remove most of these cases:

  1. spread      enter the agreement with the own preferred speed lowered by a random 0-6 %, so that no two robots are exactly equally fast
  2. trim        after a meeting, whoever was ahead drives slower by half its lead per lap, until the next meeting
  3. cap         agree on the smallest top speed as well as on the largest preferred speed
  4. phase hold  each robot holds its own schedule modulo whole laps, so a halt or a slipping wheel is made up for (or that lap is dropped)

Use in any simulator or on a robot (phases in laps, speeds in laps per minute, one meeting point per pair of loops):

    robot = RepairedMaxConsensus(preferred=.05, top_speed=.09)
    robot.meet(neighbour, its_message, lead)      # when it comes into range; and robot.hear(its_message) as long as it stays in range
    v = robot.speed(now, laps_driven)             # every control step

Run this file (about 20 s) to compare both rules on random chains of 11 loops like those of the IROS paper's Fig. 8, in the 40-line simulator below.
"""

import math
import random


class RepairedMaxConsensus:
    def __init__(self, preferred, top_speed, spread=0.06, hold_time=5.0, rng=random):
        self.agreed = preferred * (1 - spread * rng.random())  # 1. spread
        self.cap = top_speed
        self.top_speed = top_speed
        self.lead = {}  # laps I was ahead of each neighbour when we last met
        self.hold_time = hold_time  # minutes over which a phase error is made up for
        self.clock = self.schedule = None

    def message(self):
        return self.agreed, self.cap

    def hear(self, message):
        self.agreed = max(self.agreed, message[0])
        self.cap = min(self.cap, message[1])  # 3. cap

    def meet(self, neighbour, message, lead):
        """lead = (laps I am past our meeting point) - (laps the neighbour is past it), each between -1/2 and 1/2."""
        self.hear(message)
        self.lead[neighbour] = lead

    def planned_speed(self):
        return min(self.agreed, self.cap) * (1 - 0.5 * max([0.0, *self.lead.values()]))  # 2. trim

    def speed(self, now, laps_driven):
        planned = self.planned_speed()
        if self.clock is None:
            self.clock, self.schedule = now, laps_driven
        self.schedule += planned * (now - self.clock)
        self.clock = now
        ahead = laps_driven - self.schedule  # 4. phase hold
        ahead -= math.floor(ahead + 0.3)  # more than .3 lap behind: let that lap go
        correction = max(-0.3 * planned, min(0.3 * planned, ahead / self.hold_time))
        return min(planned - correction, self.top_speed)


class PublishedMaxConsensus:
    def __init__(self, preferred, top_speed, **_):
        self.agreed = preferred

    def message(self):
        return self.agreed

    def hear(self, message):
        self.agreed = max(self.agreed, message)

    def meet(self, neighbour, message, lead):
        self.hear(message)

    def speed(self, now, laps_driven):
        return self.agreed


# ---------------------------------------------------------------------------------------------------------------- a tiny simulator
def wrap(x):
    return x - round(x)


def in_range(a, b, radius=0.25):
    """Two unit circles that touch; the robots are a and b laps past the touching point."""
    a, b = 2 * math.pi * a, 2 * math.pi * b
    return (2 - math.cos(a) - math.cos(b)) ** 2 + (math.sin(a) + math.sin(b)) ** 2 <= radius * radius


def staleness_at_end(Rule, seed, n=11, minutes=4000, dt=0.1, halt_at=None):
    """Age of the oldest news anybody has of anybody, largest value in the last 1000 minutes.  halt_at: robot 5 stands still for 5 minutes."""
    rng = random.Random(seed)
    preferred = [0.006 * rng.randint(4, 15) for _ in range(n)]  # laps/min on the grid of the IROS paper's figures (.0004-.0015 Hz)
    phase = [rng.random() for _ in range(n)]
    robots = [Rule(p, 0.09, rng=rng) for p in preferred]
    news = [[0.0 if i == j else -math.inf for j in range(n)] for i in range(n)]
    near, worst = [False] * (n - 1), 0.0
    for step in range(int(minutes / dt)):
        now = step * dt
        for i in range(n - 1):  # robot i meets robot i + 1 at its own phase 0 and at phase 1/2 of the other
            a, b = wrap(phase[i]), wrap(phase[i + 1] - 0.5)
            if abs(a) > 0.1 or abs(b) > 0.1 or not in_range(a, b):
                near[i] = False
                continue
            p, q = robots[i], robots[i + 1]
            to_q, to_p = p.message(), q.message()
            if near[i]:
                p.hear(to_p)
                q.hear(to_q)
            else:
                p.meet("right", to_p, a - b)
                q.meet("left", to_q, b - a)
            near[i] = True
            news[i][i] = news[i + 1][i + 1] = now
            news[i] = [max(x, y) for x, y in zip(news[i], news[i + 1])]
            news[i + 1] = news[i][:]
        for i, robot in enumerate(robots):
            v = robot.speed(now, phase[i])
            if not (halt_at and i == 5 and halt_at <= now < halt_at + 5):
                phase[i] += v * dt
        if now >= minutes - 1000 and step % 10 == 0:
            worst = max(worst, max(now - max(0.0, news[i][j]) for i in range(n) for j in range(n) if i != j))
    return worst


if __name__ == "__main__":
    teams = range(16)
    print("teams that keep exchanging news (peak staleness below 600 min), of", len(teams))
    for name, halt in (("no disturbance", None), ("robot 5 halted for 5 minutes at t = 2000", 2000)):
        for Rule in (PublishedMaxConsensus, RepairedMaxConsensus):
            peaks = [staleness_at_end(Rule, seed, halt_at=halt) for seed in teams]
            good = sorted(p for p in peaks if p < 600)
            print(f"  {name:42} {Rule.__name__:24} {len(good):2}" + (f"   worst of these {good[-1]:.0f} min" if good else ""))
