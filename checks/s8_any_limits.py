"""S8: any tree, any convex regions, every robot its own limits.  Builds the timetable by the rule in the text from every
hub, checks limits and patches, and plays it.  Limits spread up to 1 : 25, lowest speed down to exactly half the top speed.

    python s8_any_limits.py [teams, 40] [seed, 1]"""
import numpy as np
from options import counts
from player import periodic

AROUND = np.array([np.cos(np.linspace(0, 2 * np.pi, 361)), np.sin(np.linspace(0, 2 * np.pi, 361))])


class Team:
    def __init__(self, r, points):
        n = int(r.integers(3, 20))
        reach = (1, 3, n)[r.integers(3)]                           # chain, long tree, bushy tree
        self.n, self.edges = n, [(int(r.integers(max(0, j - reach), j)), j) for j in range(1, n)]
        self.P = np.exp(r.uniform(0, np.log(r.choice([1, 2, 5, 25])), n))
        self.top = 1 / self.P
        self.low = self.top * r.choice([0.5, 0.5, 0.25, 0.01], n)
        self.pref = self.low + (self.top - self.low) * r.choice([0, 1, r.random()], n)
        self.nb = [[b if a == k else a for a, b in self.edges if k in (a, b)] for k in range(n)]
        self.centre, self.patch = {}, {}                           # keys (robot, neighbour); the robot's own phase first
        width = {}
        fill = 0 if points else r.choice([0.3, 0.95])
        for k in range(n):                                         # disjoint arcs, in random order round the loop
            cut = np.sort(r.random(len(self.nb[k])))
            gap = np.diff(np.r_[cut, cut[0] + 1])
            for j, c, g in zip(r.permutation(self.nb[k]), cut, gap):
                self.centre[k, j], width[k, j] = c + g / 2, g * fill * r.uniform(0.3, 1)
        for a, b in self.edges:
            q = r.uniform(-1, 1, (6, 2))
            if r.random() < 0.4:                                   # thin and slanted
                q[:, 1] = np.clip(r.choice([-1, 1]) * q[:, 0] + r.uniform(-0.05, 0.05, 6), -1, 1)
            q = (q - (q.min(0) + q.max(0)) / 2) / np.ptp(q, axis=0) * [width[a, b], width[b, a]]
            self.patch[a, b], self.patch[b, a] = q, q[:, ::-1]

    def corners(self, k, j):
        """Offsets (own phase, other's phase) used by news from k to j, and by news from j to k; k is the parent."""
        V = self.patch[k, j]
        cost = self.P[k] * V[:, 0] - (0 if len(self.nb[j]) == 1 else self.P[j] * V[:, 1])
        return V[cost.argmin()], V[cost.argmax()]

    def floor(self):
        """S1."""
        best = 0.0
        for u in range(self.n):
            quiet = {j: (1 - np.ptp(self.patch[u, j][:, 0])) * self.P[u] for j in self.nb[u]}
            todo = [(j, u, j, 0 * self.patch[u, j][:, 0], 0.0, 0.0) for j in self.nb[u]]
            while todo:                                            # news of u reaches j from k; it left u towards `first`
                j, k, first, give, f, lap = todo.pop()
                V = self.patch[k, j]
                best = max(best, f + give.min() + max(lap, quiet[first], (1 - np.ptp(V[:, 1])) * self.P[j]))
                f += (give - self.P[j] * V[:, 1]).min()
                for c in self.nb[j]:
                    if c != k:
                        go = (self.centre[j, c] - self.centre[j, k]) % 1 * self.P[j]
                        todo.append((c, j, first, self.P[j] * self.patch[j, c][:, 0], f + go, max(lap, self.P[j])))
        return best


def build(team, hub, G, points):
    """Legs (time, laps) of every robot over one period, from the inward crossing of its parent contact on, and all meetings."""
    M = team.P.max()
    lowest, room = (M, 2 * M) if points else (2 * M, 3 * M)
    legs, begin, meetings = {}, {}, [(0.0, *hub, np.zeros(2))]
    # robot, parent, inward and outward crossing: time and offset of the robot's phase from the arc centre; is this the hub or a landing?
    todo = [(hub[0], hub[1], 0.0, 0.0, 0.0, 0.0, True), (hub[1], hub[0], 0.0, 0.0, 0.0, 0.0, True)]
    while todo:
        k, parent, back, y_back, out, y_out, restart = todo.pop()
        children = sorted((c for c in team.nb[k] if c != parent), key=lambda c: (team.centre[k, c] - team.centre[k, parent]) % 1)
        x = np.array([(team.centre[k, c] - team.centre[k, parent]) % 1 for c in children])
        plan = []

        def drive(t, fraction):
            """Whole laps plus `fraction`, as near the preferred distance as the limits allow."""
            laps = np.arange(max(0, np.ceil(team.low[k] * t - fraction - 1e-9)), np.floor(team.top[k] * t - fraction + 1e-9) + 1)
            assert len(laps), "no legal lap count"
            s = fraction + laps[np.abs(laps + fraction - team.pref[k] * t).argmin()]
            plan.append((t, s))
            return s / t
        if out > back:
            drive(out - back, (y_out - y_back) % 1)
        if not children:
            drive(G - out + back, (y_back - y_out) % 1)
        elif restart:                                              # stretch the sprint so that every child gets D = lowest
            v = drive(lowest, 0.0)
            plan.pop()
            t_in = out - (1 - x) / v
            t_out = t_in + lowest
            plan.append((t_out[-1] - out, v * (t_out[-1] - out)))
            drive(t_in[0] + G - t_out[-1], (x[0] - x[-1]) % 1)
            plan.append((out - t_in[0], v * (out - t_in[0])))
            for c, a, b in zip(children, t_in, t_out):
                meetings += [(a, k, c, np.zeros(2)), (b, k, c, np.zeros(2))]
                todo.append((c, k, a, 0.0, b, 0.0, False))
        else:
            corner = [team.corners(k, c) for c in children]
            t_out = np.array([out + (d + o[0] - y_out) * team.P[k] for d, (o, _) in zip(x, corner)])
            t_in = np.array([back - (1 - d - i[0] + y_back) * team.P[k] for d, (_, i) in zip(x, corner)])
            D = t_out - t_in
            assert D.min() >= lowest - 1e-9
            if D.max() <= G - room + 1e-9:                         # sprint at top speed, corner to corner
                a, b = x[-1] + corner[-1][0][0], x[0] + corner[0][1][0]
                plan.append((t_out[-1] - out, a - y_out))
                drive(t_in[0] + G - t_out[-1], (b - a) % 1)
                plan.append((back - t_in[0], 1 - b + y_back))
                for c, a, b, (o, i) in zip(children, t_in, t_out, corner):
                    meetings += [(a, k, c, i), (b, k, c, o)]
                    todo.append((c, k, a, i[1], b, o[1], False))
            else:                                                  # landing: both waves meet at every child
                T = G - out + back
                v = drive(T, 1 + y_back - y_out)                   # at least once past every child
                for c, t in zip(children, out + (x - y_out) / v):
                    meetings.append((t, k, c, np.zeros(2)))
                    todo.append((c, k, t, 0.0, t, 0.0, True))
        legs[k], begin[k] = np.array(plan), (back, team.centre[k, parent] + y_back)
    return legs, begin, meetings


def play(team, legs, begin, meetings, G, end):
    """Peak staleness when news is exchanged at the planned meetings only; first checks that the positions are in the patches."""
    motions = {k: periodic(begin[k][0] + np.r_[0, np.cumsum(legs[k][:, 0])], begin[k][1] + np.r_[0, np.cumsum(legs[k][:, 1])], G, -G, 2 * G)
               for k in legs}
    for t, a, b, _ in meetings:
        z = [(np.interp(t % G, *motions[k]) - team.centre[k, j] + 0.5) % 1 - 0.5 for k, j in ((a, b), (b, a))]
        V = team.patch[a, b]
        assert ((V - z) @ AROUND).max(0).min() >= -1e-6, "outside the patch"
    order = sorted((t % G, a, b) for t, a, b, _ in meetings)
    date, peak = np.full((team.n, team.n), -1e18), 0.0
    warm = int(end / G) + 2
    for p in range(warm + 3):
        for t, a, b in order:
            now = p * G + t
            date[a, a] = date[b, b] = now
            if p >= warm:
                peak = max(peak, now - date[a].min(), now - date[b].min())
            date[a] = date[b] = np.maximum(date[a], date[b])
    return peak


def main(teams, points, seed):
    r = np.random.default_rng(seed)
    played, tight, laps = 0, 0.0, 0.0
    for _ in range(teams):
        team = Team(r, points)
        S, M = team.floor(), team.P.max()
        if points:
            G = M * r.choice([6, 8, 12, 20, 40])
            bound = S + G + 2 * M + 6 * M * S / (G - 3 * M)
        else:
            G = r.choice([M * r.choice([8.01, 10, 14, 20, 40]), 8 * M + 4 * np.sqrt(M * (S + 2 * M))])
            bound = S + G + 8 * M + 16 * M * (S + 2 * M) / (G - 8 * M)
        best = np.inf
        for hub in team.edges:
            legs, begin, meetings = build(team, hub, G, points)
            for k, plan in legs.items():
                t, s = plan.T
                assert abs(t.sum() - G) < 1e-6 and abs(s.sum() - round(s.sum())) < 1e-6 and (t > -1e-9).all()
                assert (s <= team.top[k] * t + 1e-6).all() and (s >= team.low[k] * t - 1e-6).all()
                laps = max(laps, np.abs(s - team.pref[k] * t).sum())
            best = min(best, play(team, legs, begin, meetings, G, bound))
            played += 1
        assert best <= bound + 1e-6, (best, bound)
        tight = max(tight, best / bound)
    assert laps < 4
    print(f"S8, {'point contacts' if points else 'regions'}: {teams} teams, {played} timetables, all legal; best hub at most {tight:.2f} of the bound; "
          f"deviation at most {laps:.2f}/G per robot (proved: 4/G)")


if __name__ == "__main__":
    count, seed = counts(__doc__, 40, 1)
    main(count, False, seed)
    main(count, True, seed)
