"""Express waves: timetables for robots on closed loops that exchange news only when they meet.

    from expresswaves import Robot, Team, circle, plan
    team = Team.from_robots([Robot(circle(2.02 * i, 0, 1), preferred=w) for i, w in enumerate(speeds)], radius=0.25)
    p = plan(team, times_consensus=1.4)
    print(p); p.timetable.save("timetable.json")
"""
from .bounds import deviation_bound, floor
from .checker import check
from .paths import Path, circle, lissajous, polyline
from .plan import freshest, frontier, frontier_table, plan
from .team import Contact, Robot, Team
from .timetable import Timetable

__version__ = "0.1.0"
__all__ = [
    "Contact",
    "Path",
    "Robot",
    "Team",
    "Timetable",
    "check",
    "circle",
    "deviation_bound",
    "floor",
    "freshest",
    "frontier",
    "frontier_table",
    "lissajous",
    "plan",
    "polyline",
]
