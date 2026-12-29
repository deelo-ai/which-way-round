"""Figure 2: patrol grids, neighbours that turn opposite ways against everybody turning the same way.

(a) 4 x 4 loops, point contacts: how long one piece of news of the corner robot takes to reach every robot, if it is dated at the worst moment.
    The meetings come from checks/circle_grids.py; the last robot has the news after exactly the peak staleness.
(b) Squares of k x k loops with a radio range (gap .02, range .25 loop radii): peak staleness of opposite turns, of the published same-turn rule
    and the limit for every strategy (statement S13, checks/s13_radio_range.py), and the best same-turn phases found by a search
    (checks/grids_phases.csv, played from positions by checks/opposite_turns.py).
Usage: python fig2_grids.py      (seconds)"""
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

from common import CHECKS, COLUMN, SHADE, SLOWED, SOFT, WAVES, dot, save, write

sys.dont_write_bytecode = True
sys.path.insert(0, str(CHECKS))
from circle_grids import meetings, opposite_turns, peak_in_ticks, same_turn  # noqa: E402
from opposite_turns import chessboard, peak, same_turn_grids  # noqa: E402
from s13_radio_range import limit, played, sizes  # noqa: E402

K, TICKS, RANGE = 4, 4, 0.25
FRACTION = {0: "", 1: "¼", 2: "½", 3: "¾"}


def slowest_news(team):
    """Laps after which each robot has a piece of news of robot 0, dated just after a meeting; the date that takes longest."""
    met, worst = meetings(*team, TICKS), None
    for date in range(TICKS):
        has, late = np.zeros(K * K, bool), np.full(K * K, -1)
        has[0], late[0] = True, 0
        for t in range(date + 1, date + 100 * TICKS):
            for i, j in met[t % TICKS]:                              # at one tick a robot meets only one other
                if has[i] != has[j]:
                    late[j if has[i] else i] = t - date
            has = late >= 0
        if worst is None or late.max() > worst.max():
            worst = late
    assert worst.max() == peak_in_ticks(K * K, met)                  # the peak staleness of the whole team
    return worst


def news(ax, team, color):
    late = slowest_news(team)
    for (x, y), turn, t in zip(team[0] / 2.02, team[1], late):
        shade = 0.06 + 0.62 * t / 13                                 # the same scale for both pictures: 13 quarter laps are the longest
        ax.add_patch(plt.Circle((x, y), 0.44, fc=1 - shade * (1 - np.array(to_rgb(color))), ec=color, lw=0.9))
        for a in (np.pi / 4, 5 * np.pi / 4):
            at = [(x + 0.44 * np.cos(b), y + 0.44 * np.sin(b)) for b in (a - 0.25 * turn, a + 0.35 * turn)]
            ax.annotate("", at[1], at[0], arrowprops=dict(arrowstyle="-|>", color=color, lw=0.9, mutation_scale=6, shrinkA=0, shrinkB=0))
        ax.text(x, y - 0.02, "%s%s" % (t // 4 or ("" if t else "0"), FRACTION[t % 4]), ha="center", va="center", fontsize=7)
    ax.set(xlim=(-0.56, K - 0.44), ylim=(-0.56, K - 0.44), aspect="equal", xticks=[], yticks=[])
    ax.grid(False)
    ax.spines[:].set_visible(False)
    return late


def squares():
    h, _, b, _ = sizes(2.02, RANGE)
    found, rows = same_turn_grids(), []
    for k in range(2, 16):
        rows.append((k, k / 2 - 2 * h, k - 0.75 - b, limit(k, k, 2.02, RANGE), float(found[k]) if k in found else ""))
        assert abs(played(same_turn(k, k), 2.02, RANGE) - rows[-1][2]) < 1e-6 and abs(played(opposite_turns(k, k), 2.02, RANGE) - rows[-1][1]) < 1e-6
        if k in found:
            assert abs(peak(*chessboard(k)) - rows[-1][1]) < 1e-3
    return rows


def main():
    fig = plt.figure(figsize=(COLUMN, 3.3))
    fig.text(0.0, 0.977, "(a) Laps until news of the corner robot arrives", fontsize=8, fontweight="bold", va="center")
    out = []
    for x, team, color, title in ((0.0, opposite_turns(K, K), WAVES, "opposite turns"), (0.52, same_turn(K, K), SLOWED, "same turn, published rule")):
        ax = fig.add_axes((x, 0.515, 0.48, 0.39))
        late = news(ax, team, color)
        fig.text(x + 0.24, 0.927, title, ha="center", va="center", fontsize=8)
        out += [(title, i // K + 1, i % K + 1, int(turn), t / TICKS) for i, (turn, t) in enumerate(zip(team[1], late))]
    write("fig2_grids_news", ["team", "column", "row", "turn", "laps_until_news_arrives"], out)

    rows = squares()
    write("fig2_grids", ["side", "opposite_turns", "same_turn_published_rule", "limit_for_every_strategy", "same_turn_best_places_found"], rows)
    k, opposite, same, low = (np.array([float(r[c]) for r in rows]) for c in range(4))
    ax = fig.add_axes((0.075, 0.105, 0.60, 0.325))
    fig.text(0.0, 0.476, "(b) Peak staleness in laps, with a radio range", fontsize=8, fontweight="bold", va="center")
    ax.fill_between(k, 0, low, color=SHADE, lw=0, zorder=0.5)
    ax.plot(k, same, color=SLOWED, ls=(0, (4, 2)))
    ax.plot(k, opposite, color=WAVES)
    best = [(r[0], r[4]) for r in rows if r[4] != ""]
    dot(ax, *np.transpose(best), SLOWED)
    for y, words in ((same[-1], "same turn,\npublished rule"), (best[-1][1], "same turn, best\nplaces found"), (opposite[-1], "opposite turns")):
        ax.text(15.6, y, words, va="center", linespacing=1.05)
    ax.text(14.7, 1.3, "no strategy (proved)", ha="right", va="center", color=SOFT)
    ax.set(xlim=(2, 15), ylim=(0, 15), xticks=(2, 4, 7, 11, 15), yticks=(0, 5, 10, 15))
    ax.set_xlabel("robots along one side", labelpad=1)
    save(fig, "fig2_grids")
    print(*(" ".join("%.3f" % v if v != "" else "-" for v in r) for r in rows), sep="\n")


if __name__ == "__main__":
    main()
