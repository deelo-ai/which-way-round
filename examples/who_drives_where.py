"""Who should drive which loop?

WHEN THIS APPLIES.  Only if the loops are alike, so that every robot could drive any of them, and if the preferred lap rate belongs to
the robot and not to the loop.  In the paper of Cha and Shell each robot has its own path, and its rate says how often that path is to be
revisited.  Then nothing can be exchanged, and this example has no use.  It is meant for whoever hands out the loops.

With one common speed it makes no difference who drives where.  With express waves it does: how often a robot has to hurry, and how much
time it has in between, depends on its place in the row.  So: put the two slowest robots at the ends, plan, price every robot at every
loop for the meetings of this plan, hand out the loops at the least total price (a standard assignment problem), and plan again.  Repeat
a few times and keep the best.

Eleven loops in a row, 1.3 times the staleness of ideal max-consensus, every robot up to 1% of a lap off schedule.  The other side keeps
the loops as given and may plan equally often.  About a minute and a half.  Needs scipy, as the planner does.

    python examples/who_drives_where.py
"""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.append(str(Path(__file__).resolve().parent.parent))     # runs without installing the planner, too
from expresswaves import Robot, Team, circle, plan

TOP, LOWEST = 1.0, 0.27                                             # in laps at top speed; a robot that likes it slower may drive slower


def row(speeds):
    """speeds[i]: preferred lap rate of the robot on loop i"""
    return Team.from_robots([Robot(circle(2.02 * i, 0, 1), preferred=w, minimum=min(w, LOWEST), maximum=TOP) for i, w in enumerate(speeds)],
                            radius=0.25, directions="free", late=0.01)


def price(timetable, speeds):
    """price[r, i]: deviation of robot r if it drove loop i and kept all meetings that the timetable has there.  Between two meetings a
    robot may drive a whole lap more or less, as long as it keeps its speed limits; infinite if it cannot keep a meeting."""
    out = np.zeros((len(speeds), len(timetable.times)))
    for i, (times, laps) in enumerate(zip(timetable.times, timetable.laps)):
        time, part = np.diff(times), np.mod(np.diff(laps) + 1e-7, 1) - 1e-7      # part of a lap from one meeting to the next
        for r, w in enumerate(speeds):
            least = np.ceil(min(w, LOWEST) * time - part - 1e-6)
            most = np.floor(TOP * time - part + 1e-6)
            whole = np.clip(np.rint(w * time - part), least, most)
            out[r, i] = np.abs(part + whole - w * time).sum() / timetable.period if (least <= most).all() else np.inf
    return out


def slowest_at_the_ends(speeds):
    """a good first guess for a row: an inner robot has to meet two neighbours and hurries more often"""
    v = np.array(speeds, float)
    first, last = sorted(np.argsort(v)[:2])
    return np.r_[v[first], np.delete(v, [first, last]), v[last]]


def hand_out(speeds, rounds=6, effort=5, factor=1.3, seed=0):
    """Preferred speeds in the order of the loops, and the plan for them; and the deviations of all plans made on the way"""
    random, now = np.random.default_rng(seed), slowest_at_the_ends(speeds)
    best = p = plan(row(now), times_consensus=factor, effort=effort, seed=seed)
    order, found = now, [p.deviation]
    for k in range(1, rounds):
        robot, loop = linear_sum_assignment(np.minimum(price(p.timetable, now), 1e6))
        new = now.copy()
        new[loop] = now[robot]
        if np.allclose(new, now):                                   # nothing left to exchange here: let two robots swap by chance
            i, j = random.choice(len(now), 2, replace=False)
            new[[i, j]] = now[[j, i]]
        now = new
        p = plan(row(now), staleness=best.target["staleness"], effort=effort, seed=seed + k)
        found.append(p.deviation)
        if p.deviation < best.deviation:
            best, order = p, now
    return order, best, found


if __name__ == "__main__":
    ROUNDS, EFFORT = 6, 5
    speeds = np.random.default_rng(4).uniform(0.35, 1.5, 11) / 1.5  # made up
    order, chosen, found = hand_out(speeds, ROUNDS, EFFORT)
    kept = [plan(row(speeds), times_consensus=1.3, effort=EFFORT, seed=k) for k in range(ROUNDS)]
    given = min(kept, key=lambda p: p.deviation)
    show = lambda v: "  ".join(f"{w:.2f}" for w in v)
    print("team deviation in laps per lap at top speed, all at the same staleness:\n")
    print(f"  one common speed, whoever drives where       {given.slowed.deviation:.3f}")
    print(f"  waves, loops as given, best of {ROUNDS} plans       {given.deviation:.3f}     preferred speeds along the row  {show(speeds)}")
    print(f"  waves, loops handed out, best of {ROUNDS} plans     {chosen.deviation:.3f}     preferred speeds along the row  {show(order)}")
    print(f"\n{100 * (1 - chosen.deviation / given.deviation):.0f}% less deviation for this team.  The plans made on the way: {show(found)}")
    print("checker:", chosen.report)
