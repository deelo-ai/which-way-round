"""Plays a plan from positions with the checker of the package next door (../expresswaves/checker.py).  The checker knows only the loops, the
talking range and the motion of the robots; it never sees the planned meetings."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from expresswaves import Robot, Team, Timetable, checker, circle, waves

GAP, RANGE = 0.02, 0.25


def circles(w, low, high, columns=None):
    """Unit circles, a row or a block with so many columns, as a team of the package."""
    columns = columns or len(w)
    at = [((2 + GAP) * (i % columns), (2 + GAP) * (i // columns)) for i in range(len(w))]
    return Team.from_robots([Robot(circle(x, y, 1), *v) for (x, y), v in zip(at, zip(w, low, high))], RANGE)


def replay(team, plan, share=1.0):
    """The checker's report: peak and mean staleness, deviation and broken rules.  share: play with less than the whole talking range."""
    t = Timetable(team.with_turn(plan.turn), plan.period, plan.times, plan.laps, [])
    return checker.check(t, checker.world_of(t.team, share))


def common_speed(team):
    """The best team at one common speed that uses 98% of the range, as our plans do.  laps: its peak staleness times its speed;
    best(S), deviation(v): the cheapest speed that keeps S, and what it costs."""
    return waves.common_speed(team)
