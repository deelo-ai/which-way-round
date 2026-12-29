"""Which way should every robot drive its loop?

The staleness of one common speed depends on the start offsets and on the directions.  Two neighbours that drive opposite ways, like
two gear wheels, run side by side where they meet: they stay in range longer, and on a square grid every contact can then be used at
its centre once per lap.  There the best pattern known is a chessboard: neighbours always turn opposite ways.  In a row of loops only
the two end robots matter.  On other maps no simple rule holds (on honeycombs the chessboard is worse than one direction for all), so
directions and offsets are searched together, from these patterns and from random ones.  The result is the best found, not proved best.
"""
import numpy as np
from . import _native, clock, phases, waves
from .bounds import chord

STRAIGHT = 0.02                          # laps: how far the way between two contacts may be from half a lap in a straight row


# ---- patterns ----------------------------------------------------------------------------------------------------------
def opposite(team, rng=None):
    """Neighbours drive opposite ways as far as possible: breadth first from one robot, then robots that agree with most of their
    neighbours are turned round.  Returns a boolean array, True: turned; robots without a free direction stay as they are."""
    side = np.zeros(team.n, int)
    way = team.turn > 0
    root = 0 if rng is None else int(rng.integers(team.n))
    if not team.free.all():
        root = int(np.flatnonzero(~team.free)[0])
    seen, todo = {root}, [root]
    side[root] = 1 if way[root] else -1
    for r in todo:
        for v, _ in team.nb[r]:
            if v not in seen:
                seen.add(v), todo.append(v)
                side[v] = -side[r] if team.free[v] else (1 if way[v] else -1)
    for _ in range(2 * team.n):
        alike = [r for r in range(team.n) if team.free[r] and 2 * sum(side[v] == side[r] for v, _ in team.nb[r]) > len(team.nb[r])]
        if not alike:
            break
        side[alike[0]] *= -1
    return (side > 0) != way


def loose_ends(team):
    """End robots (one neighbour only) drive the way that keeps them in range longest; everybody else as given."""
    back = np.zeros(team.n, bool)
    for r in team.leaves():
        if not team.free[r]:
            continue
        c = team.contacts[team.nb[r][0][1]]
        longest = lambda k: max(chord(V)[1] for V in k.patches)
        back[r] = longest(c.turned(c.i == r, c.j == r)) > longest(c) + 1e-9
    return back


def _straight_row(team):
    """A chain in which every inner robot has half a lap between its two contacts, and free ends: only the ends matter."""
    order = team.chain_order()
    return order is not None and team.free[order[0]] and team.free[order[-1]] and bool(
        (np.abs(waves.chain_offsets(team, order) - 0.5) < STRAIGHT).all())


# ---- the search ------------------------------------------------------------------------------------------------------
def _starts(team, back, judge):
    """Offsets that use the contacts of this pattern near their centres: (staleness in laps, offsets, back)."""
    turned = team.turned(back)
    phi = phases.centred(turned)
    return phases.measure(turned, phi, judge == "mean")[judge], phi, back


def choose(team, judge="peak", seconds=1.0, seed=0, start=()):
    """Directions for the free robots of a team at one common speed.  Returns (back, offsets): back[r] is True if robot r should drive
    the other way than it does in `team`; the offsets belong to team.turned(back) and are a start for a longer search.
    start: patterns to try as well."""
    if not team.free.any():
        return np.zeros(team.n, bool), None
    rng, t0 = np.random.default_rng(seed), clock.now()
    patterns = [np.zeros(team.n, bool), loose_ends(team), opposite(team), *start]
    patterns = list({p.tobytes(): p for p in patterns}.values())
    if team.n > 3000:                                              # closed form only: see waves.common_speed
        return patterns[0], None
    if _straight_row(team) or team.points or not _native.available():
        return _one_by_one(team, patterns, judge, t0 + seconds)
    pool = [_starts(team, p, judge) for p in patterns]
    order = lambda: sorted((p for p in pool if np.isfinite(p[0])), key=lambda p: p[0])
    run = float(np.clip(0.02 * team.n ** 1.2 / 16, seconds / 40, seconds / 8))
    first = list(pool)
    while clock.now() - t0 < seconds:
        done, best = (clock.now() - t0) / seconds, order()
        if first:
            _, phi, back = first.pop(0)
            heat = 0.1
        elif best and rng.random() < 0.3 + 0.6 * done:
            _, phi, back = best[min(int(rng.exponential(1.5)), len(best) - 1)]
            heat = float(rng.choice([0.01, 0.02, 0.04]))
        else:
            back = opposite(team, rng) if rng.random() < 0.4 else team.free & (rng.random(team.n) < rng.random())
            phi, heat = phases.random_phases(team.turned(back), rng), float(rng.choice([0.05, 0.1, 0.2]))
        v, phi, more = phases.anneal(
            team.turned(back), phi, judge, run, int(rng.integers(1 << 31)), heat, turns=float(rng.choice([0.1, 0.3]))
        )
        pool.append((v, phi, back != more))
        pool = order()[:10] or pool[:1]
    v, phi, back = (order() or pool)[0]
    return back, phi


def _one_by_one(team, patterns, judge, deadline):
    """Without the annealer: the best of the patterns, then single robots are turned round as long as this helps.  In a straight row
    only the patterns are compared."""
    def rate(back):
        C = waves.common_speed(team.turned(back), judge=judge, climb=0.0)
        return (C.laps if judge == "peak" else C.mean_laps) if C else np.inf, C and C.offsets, back
    best = min((rate(p) for p in patterns), key=lambda p: round(p[0], 4))          # among equals the first: fewest robots turned
    better = not _straight_row(team)
    while better:
        better = False
        for r in np.flatnonzero(team.free):
            if clock.now() > deadline:
                break
            back = best[2].copy()
            back[r] ^= True
            new = rate(back)
            if new[0] < best[0] - 1e-9:
                best, better = new, True
    return best[2], best[1]
