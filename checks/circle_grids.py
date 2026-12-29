"""Robots on unit circles that all drive one lap per time unit: layouts, turning directions, and how old the news gets with point
contacts.  Used by the checks of S12, S13 and S15; contacts are found from the positions.

A team is (centres, turn, start): robot i is at centre + (cos, sin) of 2 pi (start + turn t), turn +1 anticlockwise, -1 clockwise.
With point contacts two robots meet only when both are where their circles are nearest.  In the teams used here this happens at
whole multiples of a small fraction of a lap ("tick"), so everything is counted in whole numbers and the results are exact."""
import numpy as np

GAP = 0.02
STEP = 2 + GAP                                                     # distance of two neighbouring centres


def grid(k, m):
    """Columns i = 0..k-1 and rows j = 0..m-1 of all cells, column by column."""
    i, j = np.divmod(np.arange(k * m), m)
    return i, j


def opposite_turns(k, m):
    """Neighbours turn opposite ways, robot (i, j) at centre + ((-1)^i cos 2 pi t, (-1)^j sin 2 pi t)."""
    i, j = grid(k, m)
    return STEP * np.c_[i, j], 1 - 2 * ((i + j) % 2), 0.5 * (i % 2)


def same_turn(k, m):
    """The published rule: everybody anticlockwise, neighbours half a lap apart."""
    i, j = grid(k, m)
    return STEP * np.c_[i, j], np.ones(k * m, int), 0.5 * ((i + j) % 2)


def neighbours(centres):
    """Pairs (i, j), i < j, of circles that are next to each other."""
    far = np.hypot(*(centres[:, None] - centres[None]).transpose(2, 0, 1))
    return np.argwhere(np.triu(np.abs(far - STEP) < 1e-6, 1))


def two_colours(centres):
    """+1 or -1 for every robot, neighbours different; None if that is impossible or the circles do not hang together."""
    colour, friends = {0: 1}, [[] for _ in centres]
    for i, j in neighbours(centres):
        friends[i].append(j)
        friends[j].append(i)
    todo = [0]
    for i in todo:
        for j in friends[i]:
            if j not in colour:
                colour[j] = -colour[i]
                todo.append(j)
            elif colour[j] == colour[i]:
                return None
    return np.array([colour[i] for i in range(len(centres))]) if len(colour) == len(centres) else None


def with_all_meetings(centres, turn):
    """The team with these directions in which all neighbours are at their nearest points at the same time; None if there is none."""
    pairs = neighbours(centres)
    line = centres[pairs[:, 1]] - centres[pairs[:, 0]]
    towards = {}
    for (i, j), angle in zip(pairs.tolist(), np.arctan2(line[:, 1], line[:, 0]) / (2 * np.pi)):
        towards.setdefault(i, {})[j], towards.setdefault(j, {})[i] = angle, angle + 0.5
    start, todo = {0: 0.0}, [0]
    for i in todo:
        for j in towards[i]:
            laps = (towards[i][j] - start[i]) * turn[i]            # until robot i is where the two circles are nearest
            place = towards[j][i] - laps * turn[j]
            if j not in start:
                start[j] = place
                todo.append(j)
            elif abs((place - start[j] + 0.5) % 1 - 0.5) > 1e-6:
                return None
    return centres, np.asarray(turn), np.array([start[i] for i in range(len(centres))])


def meetings(centres, turn, start, ticks):
    """For every tick of one lap the pairs that are at their nearest points."""
    pairs = neighbours(centres)
    out = []
    for t in range(ticks):
        angle = 2 * np.pi * (start + turn * t / ticks)
        at = centres + np.c_[np.cos(angle), np.sin(angle)]
        out.append(pairs[np.hypot(*(at[pairs[:, 0]] - at[pairs[:, 1]]).T) < GAP + 1e-6])
    return out


def peak_in_ticks(n, met):
    """Largest age of anybody's news about anybody, once running, for a list of meetings that repeats for ever.  met[t] holds the
    pairs that meet at tick t; no robot may be in two of them at once.  None if news does not reach everybody."""
    never = -10 ** 6
    date = np.full((n, n), never, np.int32)                           # date[r, s]: date of the news robot r has of robot s
    everybody, last = np.arange(n), None
    for period in range(20 * n):
        peak = 0
        for t, pairs in enumerate(met):
            now = period * len(met) + t
            date[everybody, everybody] = now
            peak = max(peak, now - date.min())
            if len(pairs):
                a, b = np.asarray(pairs).T
                date[a] = date[b] = np.maximum(date[a], date[b])
        settled = date - period * len(met)
        if last is not None and (settled == last).all():
            return int(peak)
        last = settled
    return None


def peak(team, ticks):
    """Largest age in laps, or None."""
    found = peak_in_ticks(len(team[0]), meetings(*team, ticks))
    return None if found is None else found / ticks


if __name__ == "__main__":                                         # two robots meet once per lap; three in a row need half a lap more
    print("two robots %.2f laps, three in a row %.2f, by hand 1.00 and 1.50" % (peak(same_turn(2, 1), 4), peak(same_turn(3, 1), 4)))
    assert peak(same_turn(2, 1), 4) == 1 and peak(same_turn(3, 1), 4) == 1.5
