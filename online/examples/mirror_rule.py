"""Robots on a grid of loops find opposite turning, and their phases, by themselves.  Needs nothing but Python; copy the class.

If neighbours on a square grid turn opposite ways and are mirror images of each other, news is as fresh as it can be with point contacts: half a
lap per row.  Here nobody plans that.  Every robot starts at a random place, all turn the same way, and each knows only its own loop, its own
speeds, and on which sides it has neighbours.  A robot steers towards its own *place*, a point that goes round its loop by its own clock.
When it meets a robot with a better plan it takes that plan over, and its place becomes the mirror image of the other one's.

    python examples/mirror_rule.py               # 4 x 4 loops, one team in pictures, then 8 teams; about 20 s
    python examples/mirror_rule.py --side 7      # 7 x 7 loops, 3 teams; about 40 s

The full rule in expresswaves_online/cpp/mirror.hpp has four more parts, which this example does not need: for clocks that run differently, for
two plans under one name, for robots that have become too slow, and asking the news whether a missing neighbour has the same plan already.  Limits: docs/PROTOCOL.md, section 9.
"""

import argparse
import math
import random
from dataclasses import dataclass, replace

RESERVE = 0.05  # share of the agreed speed that is kept back: about twice the speed noise
IN_PLACE, STEER = 0.04, 0.1  # laps from my place within which I count as being there; over which I correct a distance from it


def wrap(x):
    return x - round(x)


@dataclass
class Plan:
    speed: float  # the fastest preferred speed heard of
    born: float  # when the plan was made: by my clock, or, in a message, before the moment of sending
    name: float  # drawn at random
    place: float  # where I ought to be now
    turn: int  # +1: counter-clockwise

    def better_than(self, other):  # faster, then older, then by name
        rank = lambda p: (p.speed, -round(p.born, 6), p.name)
        return self.name != other.name and rank(self) > rank(other)

    def pace(self):
        return (1 - RESERVE) * self.speed


class MirrorRobot:
    """Angles in laps, counted counter-clockwise (they may grow beyond 1), times by the own clock, speeds in laps per unit of time.

    robot = MirrorRobot(preferred, lowest, highest, sides=[0, .25], now=0, angle=.3)     # sides: angles at which there is a neighbour
    robot.meet(neighbour.message(), side)   # as long as the neighbour on that side is in range
    speed, turn = robot.drive(now, angle)   # every control step
    """

    def __init__(self, preferred, lowest, highest, sides, now, angle, rng=random):
        self.lowest, self.highest, self.sides, self.rng = lowest, highest, sides, rng
        self.now, self.angle, self.turn, self.u_turns = now, angle, 1, 0
        self.start_alone(preferred)
        self.new_leg(turn_round=False)

    def start_alone(self, speed):
        self.plan, self.next_plan = Plan(speed, self.now, self.rng.random(), self.angle, self.turn), None
        self.alone, self.leg_ends = True, self.now
        self.expect_everybody()

    def expect_everybody(self):
        self.met = {side: self.now for side in self.sides}  # when I last met the neighbour there
        self.partner_met = {side: -math.inf for side in self.sides}  # ... and it had my plan
        self.last_partner = self.in_place_since = self.next_search = self.now
        self.searches = {side: 0 for side in self.sides}
        self.looking_for = None  # the side for which I am dropping back a lap

    # ---- meetings
    def message(self):
        sent = lambda plan: replace(plan, born=plan.born - self.now)  # no robot ever sends a clock reading
        return sent(self.plan), sent(self.next_plan or self.plan)

    def meet(self, message, side):
        its_plan, its_best = message
        self.met[side], self.searches[side] = self.now, 0
        its_best = replace(its_best, born=its_best.born + self.now)
        if its_best.better_than(self.next_plan or self.plan):
            if not self.next_plan:
                others = any(self.now - t < 1.6 / self.plan.pace() for s, t in self.partner_met.items() if s != side)
                self.leave_at = self.now + (1 / self.plan.pace() if others and not self.alone else 0)  # a farewell lap: my partners must hear it
            # THE RULE: my place is the mirror image of its place in the line between our loops, going round the other way
            self.next_plan = replace(its_best, place=0.5 + 2 * side - its_best.place, turn=-its_best.turn)
        elif self.alone and not self.next_plan and self.plan.better_than(its_best):
            self.alone = False  # it will follow me
            self.expect_everybody()
        if its_plan.name == self.plan.name:
            self.partner_met[side] = self.last_partner = self.now
            self.alone = False

    # ---- driving
    def drive(self, now, angle):
        step, self.now, self.angle = now - self.now, now, angle
        for plan in filter(None, (self.plan, self.next_plan)):
            plan.place += plan.turn * plan.pace() * step
        if self.next_plan and now >= self.leave_at:
            self.follow_next_plan()
        if not self.alone and now - self.last_partner > 12 / self.plan.pace():
            self.start_alone(self.plan.speed)
        speed = self.drive_alone() if self.alone else self.drive_to_my_place()
        return min(self.highest, max(self.lowest, speed)), self.turn

    def new_leg(self, turn_round=True):  # alone: now slow, now fast, and each time the other way round
        if turn_round:
            self.turn, self.u_turns = -self.turn, self.u_turns + 1
        self.leg_ends = self.now + self.rng.uniform(1.5, 3) / self.highest
        self.leg_speed = self.rng.choice((self.lowest, self.highest))

    def drive_alone(self):
        if self.now >= self.leg_ends:
            self.new_leg()
        self.plan.place, self.plan.turn = self.angle, self.turn
        return self.leg_speed

    def ahead(self):  # laps I am ahead of my place; whole laps count
        return self.turn * (self.angle - self.plan.place)

    def follow_next_plan(self):
        self.plan, self.next_plan, self.alone = self.next_plan, None, False
        if self.turn != self.plan.turn:
            self.turn, self.u_turns = -self.turn, self.u_turns + 1
        back = self.ahead() % 1  # fall back to my place or catch up with it, whichever is quicker
        slower, faster = max(1e-9, self.plan.pace() - self.lowest), max(1e-9, self.highest - self.plan.pace())
        catch_up = back > 0.99 or (1 - back) / faster < back / slower
        self.plan.place = self.angle - self.turn * (back - 1 if catch_up else back)
        self.expect_everybody()

    def drive_to_my_place(self):
        if self.ahead() < -0.3:
            self.plan.place -= self.turn  # too far behind: let that lap go
        if abs(self.ahead()) > IN_PLACE:
            self.in_place_since = self.now
        elif not self.next_plan:
            self.look_for_missing_neighbour()
        if self.looking_for is not None:
            self.last_partner = max(self.last_partner, self.now - 9 / self.plan.pace())  # no fresh start while I am away on purpose
            if self.ahead() > STEER:  # drop back a lap, slowly where the two loops touch
                return self.lowest if abs(wrap(self.angle - self.looking_for)) < 0.08 else self.plan.pace()
            self.looking_for = None
        return self.plan.pace() * (1 - self.ahead() / STEER)

    def look_for_missing_neighbour(self):
        lap = 1 / self.plan.pace()
        for side in self.sides:
            missing = self.now - max(self.met[side], self.in_place_since) > 2.5 * lap
            if missing and self.searches[side] < 2 and self.now >= self.next_search:
                if self.rng.random() < 0.125:
                    self.plan.place -= self.turn
                    self.looking_for = side
                    self.searches[side] += 1
                self.next_search = self.now + self.rng.uniform(1, 2) * 2 ** self.searches[side] * lap
                return


# ---------------------------------------------------------------------------------------------------------------- a tiny simulator
GAP, RADIUS = 0.02, 0.25  # unit circles, clearance between them, radio range
SIDES = {(1, 0): 0.0, (0, 1): 0.25, (-1, 0): 0.5, (0, -1): 0.75}


def simulate(side, seed, laps=120, dt=0.005, noise=0.02, report=None):
    """Time in laps of the fastest robot.  Returns the age of the oldest news anybody has of anybody, once per .05 laps, and the robots."""
    rng = random.Random(seed)
    cells = [(x, y) for y in range(side) for x in range(side)]
    n = len(cells)
    preferred = [rng.uniform(0.35, 1.5) for _ in cells]
    preferred = [p / max(preferred) for p in preferred]
    angle = [rng.random() for _ in cells]
    neighbours = [{SIDES[d]: cells.index((x + d[0], y + d[1])) for d in SIDES if (x + d[0], y + d[1]) in cells} for x, y in cells]
    robots = [MirrorRobot(p, p / 2, 1, near, 0.0, a, rng) for p, a, near in zip(preferred, angle, neighbours)]
    pairs = [(i, j, s) for i in range(n) for s, j in neighbours[i].items() if j > i]
    news = [[0.0 if i == j else -math.inf for j in range(n)] for i in range(n)]
    error, keep = [0.0] * n, math.exp(-dt / 0.45)  # speed errors last about half a lap
    ages = []
    for step in range(int(laps / dt)):
        now = step * dt
        for i, robot in enumerate(robots):
            speed, turn = robot.drive(now, angle[i])
            error[i] = keep * error[i] + math.sqrt(1 - keep * keep) * noise * rng.gauss(0, 1)
            angle[i] += turn * min(1.0, speed * (1 + error[i])) * dt
            news[i][i] = now
        at = [((2 + GAP) * x + math.cos(2 * math.pi * a), (2 + GAP) * y + math.sin(2 * math.pi * a)) for (x, y), a in zip(cells, angle)]
        for i, j, s in pairs:
            if abs(at[i][0] - at[j][0]) < RADIUS and math.dist(at[i], at[j]) <= RADIUS:
                to_j, to_i = robots[i].message(), robots[j].message()
                robots[i].meet(to_i, s)
                robots[j].meet(to_j, (s + 0.5) % 1)
                news[i] = [max(a, b) for a, b in zip(news[i], news[j])]
                news[j] = news[i][:]
        if step % 10 == 0:
            ages.append(now - max(0.0, min(map(min, news))))
        if report and step % int(report / dt) == 0:
            picture(side, robots, now, ages[-1])
    return ages, robots


def picture(side, robots, now, age):
    names = [r.plan.name for r in robots]
    most = max(set(names), key=names.count)
    mark = lambda r: ("(" if r.turn > 0 else ")") if r.plan.name == most else "."
    print(f"after {now:4.0f} laps: {names.count(most):2} robots follow one plan, oldest news {age:5.1f} laps")
    for y in reversed(range(side)):
        print("      " + " ".join(mark(robots[y * side + x]) for x in range(side)))


def settled(ages, peak):
    late = [k for k, age in enumerate(ages) if age > 1.1 * peak]
    return (late[-1] + 1) * 0.05 if late else 0.0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The mirror rule on a square grid of loops, in plain Python.")
    parser.add_argument("--side", type=int, default=4, help="loops per side (default 4)")
    parser.add_argument("--teams", type=int, help="number of teams (default 8, or 3 on larger grids)")
    a = parser.parse_args()
    if a.side < 2:
        parser.error("the grid needs at least 2 loops per side")
    print('"(" turns counter-clockwise, ")" clockwise, "." follows another plan or is alone\n')
    simulate(a.side, 0, laps=41, report=10)
    print("\nteam  settled after (laps)  peak staleness of the last 40 laps  U-turns per robot, most")
    for seed in range(a.teams or (8 if a.side <= 4 else 3)):
        ages, robots = simulate(a.side, seed)
        peak = max(ages[-800:])
        turns = [r.u_turns for r in robots]
        print(f"{seed:4}  {settled(ages, peak):20.0f}  {peak:34.2f}  {sum(turns) / len(turns):17.1f}, {max(turns)}")
    print(f"\nthe pattern itself, planned with this speed reserve: {(a.side / 2 - 0.154) / (1 - RESERVE):.2f} laps")
