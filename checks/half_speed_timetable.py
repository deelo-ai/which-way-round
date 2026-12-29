"""S17b: an explicit timetable for large square grids with point contacts.  The peak is k / 2 laps, the least possible (S12), but only part
of the robots drive at top speed.

Everybody turns opposite to their neighbours and is, whenever they meet somebody, exactly where the pattern of S12 has them.  Full speed is
kept in a frame along the border, on some rows and columns, and on both diagonals.  The robots between two such rows hang on the nearer
one as a vertical chain: once per period one wave runs down the chain and one comes back, half a lap per robot.  In between every robot
drops whole laps, so that it comes as close to its preferred speed as it can.  A timetable is a list of meetings for every quarter lap."""
import numpy as np


def frame(k, spacing, depth, wide):
    """Which robots keep full speed: `depth` rings along the border, rows and columns at most `spacing` apart, diagonals 2 wide + 1 across.
    Robot number = row * k + column."""
    row, column = np.divmod(np.arange(k * k), k)
    first, last = depth - 1, k - depth
    lines = np.linspace(first, last, int(np.ceil((last - first) / spacing)) + 1).round().astype(int)
    border = np.minimum.reduce([row, column, k - 1 - row, k - 1 - column]) < depth
    diagonal = (abs(row - column) <= wide) | (abs(row + column - k + 1) <= wide)
    return border | diagonal | np.isin(row, lines) | np.isin(column, lines)


def robot_deviation(ticks, period, preferred, lowest):
    """Time mean of |speed - preferred| for a robot that meets others at these ticks (quarter laps) of a period.  Between two meetings it
    drives what the pattern drives in this time, or whole laps less: whichever of the legal distances is nearest to the preferred one."""
    ticks = np.unique(ticks)
    missed = 0.0
    for time in np.diff(np.r_[ticks, ticks[0] + period]) / 4:
        laps = time - np.arange(int(time) + 1)
        laps = laps[(laps >= lowest * time - 1e-9) & (laps > 0)]
        missed += np.abs(laps - preferred * time).min()
    return missed / (period / 4)


def timetable(k, laps, spacing, depth, preferred, lowest, wide=2):
    """meetings[t]: pairs that meet at quarter lap t of a period of `laps` laps."""
    fast, period = frame(k, spacing, depth, wide), 4 * laps
    row, column = np.divmod(np.arange(k * k), k)
    meetings = [[] for _ in range(period)]
    for apart, along, quarter in ((1, column, 0), (k, row, 1)):    # to the right neighbour at quarters 0 or 2, to the one above at 1 or 3
        for a in np.flatnonzero(fast & (along < k - 1)):
            if fast[a + apart]:
                for t in range(quarter + 2 * (along[a] % 2), period, 4):
                    meetings[t].append((a, a + apart))
    for c in range(k):
        slow = np.flatnonzero(~fast[column == c])
        for between in np.split(slow, np.flatnonzero(np.diff(slow) > 1) + 1) if len(slow) else ():
            half = (len(between) + 1) // 2
            hang(meetings, between[:half] * k + c, -k, preferred, lowest)
            hang(meetings, between[half:][::-1] * k + c, k, preferred, lowest)
    return meetings


def hang(meetings, chain, towards, preferred, lowest):
    """Adds the meetings of a chain of slower robots; robot chain[0] hangs on the full-speed robot chain[0] + towards."""
    if not len(chain):
        return
    period, k = len(meetings), abs(towards)
    start = 1 + 2 * (min(chain[0], chain[0] + towards) // k % 2)   # when the pattern lets the first pair meet

    def times(back, j):                                            # the wave that leaves, and the one that is back on the frame `back` laps later
        return {(start + 2 * j) % period, (start + 4 * back - 2 * j) % period}

    def cost(back):
        own = [times(back, j) | (times(back, j + 1) if j + 1 < len(chain) else set()) for j in range(len(chain))]
        return sum(robot_deviation(list(t), period, preferred[i], lowest[i]) for t, i in zip(own, chain))

    back = min(range(period // 4), key=cost)
    for j, i in enumerate(chain):
        for t in times(back, j):
            meetings[t].append((i, i + towards))


def team_deviation(meetings, preferred, lowest):
    own = [[] for _ in preferred]
    for t, pairs in enumerate(meetings):
        for a, b in pairs:
            own[a].append(t)
            own[b].append(t)
    return sum(robot_deviation(t, len(meetings), w, low) for t, w, low in zip(own, preferred, lowest))
