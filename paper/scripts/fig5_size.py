"""Figure 5: what waves save at eleven robots in a row, and on patrol grids of 16 to 225 robots.

(a) 80 random teams of 11, circles with a radio range, margins of 1% of a lap and 2% of the range on both sides, both sides choose directions, judged by
    the peak they guarantee.  Medians of the team deviation as a share of ideal max-consensus, and the numbers of teams won.
    From checks/paper_setting_planner.csv; a team is won as in the table that checks/paper_setting_planner.py prints.
(b) Five random teams per size: best plan divided by the slowed common speed, both with opposite turns.  From checks/grids_planner.csv.
"Best plan" is what the planner recommends: the slowed common speed itself where nothing gentler was found.
Usage: python fig5_size.py"""
import matplotlib.pyplot as plt
import numpy as np

from common import AXIS, CHECKS, FULL, INK, SLOWED, SOFT, WAVES, dot, read, save, write

SIZES = {16: "#84b9f3", 49: "#519ced", 121: "#2370cd", 225: "#0f4a96"}       # one hue, larger grids darker


def eleven():
    rows = [{k: float(v) for k, v in r.items() if k != "judge"} for r in read(CHECKS / "paper_setting_planner.csv") if r["judge"] == "peak"]
    out = []
    for x in sorted({r["limit"] for r in rows}):
        X = {c: np.array([r[c] for r in rows if r["limit"] == x]) for c in rows[0]}
        kept = np.maximum(X["found_staleness"], X["worst"]) <= 1 + 1e-6
        plan = np.minimum(np.where(kept, X["found"], np.inf), X["slowed"])
        wave = np.where(kept | (X["found_same_laps"] == 1), X["wave"], np.inf)
        won = [int((wave < 0.99 * rival).sum()) for rival in (X["slowed"], np.minimum(X["slowed"], X["equal"]))]
        out.append((x, len(plan), *(float(np.percentile(v, q)) for v in (X["slowed"], plan) for q in (5, 50, 95)), *won))
    write("fig5_size_11_robots", ["allowed_peak_over_ideal", "teams", *(f"{m}_{p}" for m in ("slowed", "best_plan") for p in ("5%", "median", "95%")),
                                  "won_against_one_speed", "won_if_the_rival_varies_its_speed"], out)
    return out


def grids():
    rows = [r for r in read(CHECKS / "grids_planner.csv")]
    out = []
    for n in SIZES:
        for x in sorted({float(r["times_consensus"]) for r in rows}):
            v = sorted(float(r["found"]) / float(r["slowed"]) for r in rows if int(r["robots"]) == n and float(r["times_consensus"]) == x)
            out.append((n, x, float(np.median(v)), *v))
    write("fig5_size_grids", ["robots", "allowed_peak_over_ideal", "median", *("team_%d" % (k + 1) for k in range(len(out[0]) - 3))], out)
    return out


def main():
    fig = plt.figure(figsize=(FULL, 2.75))
    a, b = fig.add_axes((0.045, 0.345, 0.415, 0.505)), fig.add_axes((0.545, 0.135, 0.385, 0.715))

    rows = eleven()
    x, teams = [r[0] for r in rows], rows[0][1]
    a.fill_between(x, [r[5] for r in rows], [r[7] for r in rows], color=WAVES, alpha=0.16, lw=0)
    for k, color in ((3, SLOWED), (6, WAVES)):
        a.plot(x, [r[k] for r in rows], color=color)
        dot(a, x, [r[k] for r in rows], color, ms=5)
    a.text(1.75, 0.60, "one common speed, slowed", ha="center", va="bottom")
    a.text(1.75, 0.34, "best plan", ha="left", va="center")
    a.set(xlim=(1.03, 2.0), xticks=(1.05, 1.2, 1.3, 1.4, 1.5, 2), xticklabels=("1.05", "1.2", "1.3", "1.4", "1.5", "2"))
    fig.text(0.004, 0.965, f"(a) {teams} teams of eleven robots in a row", fontsize=8.5, fontweight="bold", va="center")
    fig.text(0.004, 0.9, "team deviation as a share of ideal max-consensus, median", fontsize=7.5, color=SOFT, va="center")

    for n, color in SIZES.items():
        r = np.array([q for q in grids() if q[0] == n])
        for team in r[:, 3:].T:
            b.plot(r[:, 1], team, ls="none", marker="o", ms=2.6, mew=0, color=color, alpha=0.6, clip_on=False)
        b.plot(r[:, 1], r[:, 2], color=color)
        b.text(2.55, r[-1, 2], "%d" % n, va="center")
    b.text(2.55, 0.75, "robots", va="center")
    b.set(xlim=(1.07, 2.5), xticks=(1.1, 1.3, 1.5, 1.75, 2, 2.5), xticklabels=("1.1", "1.3", "1.5", "1.75", "2", "2.5"))
    fig.text(0.505, 0.965, "(b) Patrol grids of 16 to 225 robots", fontsize=8.5, fontweight="bold", va="center")
    fig.text(0.505, 0.9, "deviation of best plan / slowed common speed, median; dots: single teams", fontsize=7.5, color=SOFT, va="center")
    for ax in (a, b):
        ax.set(ylim=(0, 1.02), yticks=(0, .25, .5, .75, 1), yticklabels=("0", ".25", ".5", ".75", "1"))
        ax.set_xlabel("allowed peak staleness / that of ideal max-consensus", labelpad=1)
        ax.grid(False, axis="x")

    # the counts under panel (a)
    fig.add_artist(plt.Line2D([0.004, 0.46], [0.137, 0.137], color=AXIS, lw=0.6))
    for y, name, k, color in ((0.165, "allowed peak", 0, SOFT), (0.103, "teams won by waves", 8, INK), (0.045, "if the rival varies its speed", 9, INK)):
        fig.text(0.004, y, name, fontsize=7.5, va="center", color=color)
        for i, r in enumerate(rows):
            fig.text(0.226 + 0.032 * i, y, "%g" % r[k], ha="center", va="center", fontsize=7.5, color=color)
    save(fig, "fig5_size")


if __name__ == "__main__":
    main()
