"""Random teams used by the tests."""
import numpy as np
from expresswaves import Contact, Robot, Team, circle, lissajous, polyline
from expresswaves.regions import hull


def speeds(seed, n):
    """Preferred speeds U[.35, 1.5] divided by the fastest: the calibrated family of the statements."""
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
    return w / w.max()


def tree_edges(r, n, kind):
    parent = dict(chain=lambda i: i - 1, star=lambda i: 0, random=lambda i: int(r.integers(0, i)),
                  long=lambda i: int(r.integers(max(0, i - 3), i)), binary=lambda i: (i - 1) // 2)[kind]
    return [(parent(i), i) for i in range(1, n)]


def random_team(r, n, kind="random", width=0.0, own_limits=False, lattice=0, edges=None, lowest=None):
    """Tree (or graph, with `edges`) with contacts at random phases.  width > 0: convex regions in disjoint arcs, as a share of the room;
    lattice = q: contact phases are multiples of 1/q, so several contacts of a robot coincide."""
    E = edges or tree_edges(r, n, kind)
    nb = [[] for _ in range(n)]
    for i, j in E:
        nb[i].append(j), nb[j].append(i)
    at, room = {}, np.zeros(n)
    for i in range(n):
        d = len(nb[i])
        gap = r.dirichlet(np.ones(d) * 1.5) * 0.6 + 0.4 / d if d > 1 else np.ones(1)
        where = (np.cumsum(gap) + r.random()) % 1
        for k, j in enumerate(r.permutation(nb[i])):
            at[i, int(j)] = where[k] if not lattice else r.integers(0, lattice) / lattice
        room[i] = min(gap.min() / 2.05, 0.24)
    con = []
    for i, j in E:
        m = np.array([at[i, j], at[j, i]])
        if width:
            half = width * np.array([room[i], room[j]])
            con.append(Contact(i, j, [hull(m + r.uniform(-1, 1, (int(r.integers(3, 8)), 2)) * half)]))
        else:
            con.append(Contact(i, j, [m[None]]))
    top = r.uniform(0.4, 1, n) if own_limits else np.ones(n)
    pref = top * r.uniform(0.25, 1, n)
    low = np.minimum(0.5 * top, pref) if lowest is None else lowest * pref
    return Team(pref, con, low, top)


def circle_chain(n, seed=0, gap=0.02, radius=0.25, lowest=0.2, preferred=None, range_margin=0.0):
    """Unit circles in a row, all run in the same sense: the circle world of S5, which uses the full range."""
    w = np.random.default_rng(seed).uniform(0.25, 1, n) if preferred is None else preferred
    return Team.from_robots([Robot(circle((2 + gap) * i, 0, 1), v, min(lowest, v), 1.0) for i, v in enumerate(w)], radius,
                            range_margin=range_margin)


def random_path(r, spread=1.3):
    x, y = r.uniform(-spread, spread, 2)
    k = r.integers(3)
    if k == 0:
        return circle(x, y, r.uniform(0.3, 1), int(r.choice([-1, 1])), r.random())
    if k == 1:
        return lissajous(x, y, *r.uniform(0.4, 1, 2), int(r.integers(1, 4)), int(r.integers(1, 4)), r.random())
    return polyline(r.uniform(-1, 1, (int(r.integers(3, 9)), 2)) + [x, y])
