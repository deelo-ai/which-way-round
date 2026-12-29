"""Figure 1: the four loops of the robotarium experiment, all robots turning the same way, and with robots 2 and 4 turned round.

One team (seed 0, with noise) from the study in robotarium/four_loops.py, run in the official Robotarium simulator; not a hardware run.
The recorded positions are large and not included.  The part that is drawn is saved in figures/data/fig1_four_loops.csv (age over time)
and fig1_four_loops_map.csv (loops, and the robots when a pair comes into range); mean and peak are read from robotarium/four_loops.csv.
Usage: python fig1_four_loops.py            draws from the saved data
       python fig1_four_loops.py export     first cuts them out of robotarium/runs again (make those with: python four_loops.py study main)"""
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

from common import DATA, FULL, INK, ROOT, SLOWED, SOFT, WAVES, dot, read, save, write

SIDES = {"same": SLOWED, "turned": WAVES}
FROM, LAPS, DT, REACH = 620.0, 4, 0.033, 0.30                       # seconds into the run, laps drawn, simulator step, radio range (m)


def export():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "robotarium"))
    from four_loops import jobs, news_age
    age, places = {}, []
    for side in SIDES:
        k = next(k for k, o in enumerate(jobs()["main"]) if o["seed"] == 0 and o["directions"] == side and o["disturb"])
        path = ROOT / "robotarium" / "runs" / "four_loops" / ("main_%03d" % k)
        saved, lap = np.load(str(path) + ".npz"), json.loads(open(str(path) + ".json").read())["lap_seconds"] / DT
        x, pairs = saved["poses"][:2].astype(float), saved["pairs"]
        near = {(int(i), int(j)): np.hypot(*(x[:, i] - x[:, j])) <= REACH for i, j in pairs}
        begins = {p: np.flatnonzero(near[p][1:] & ~near[p][:-1]) + 1 for p in near}
        start = begins[0, 3][begins[0, 3] >= FROM / DT][0]           # time 0: robots 1 and 4 come into range
        for (cx, cy, rx, ry), turn, i in zip(saved["ellipses"], saved["turn"], range(4)):
            places.append((side, "loop", i + 1, "", float(cx), float(cy), float(rx), float(ry), int(turn)))
        for p, t in begins.items():
            now = t[np.argmin(abs(t - start - lap / 3))]             # the contact of this pair in the first lap drawn
            now = t[t >= start - 0.05 * lap][0] if now < start - 0.05 * lap else now
            for i in p:
                places.append((side, "meeting %d-%d" % (p[0] + 1, p[1] + 1), i + 1, float((now - start) / lap), *map(float, x[:, i, now]), "", "", ""))
        part = np.arange(start, start + int(LAPS * lap) + 2)
        age[side] = (part - start) / lap, news_age(np.moveaxis(x, 1, 0), DT)[0][part] / (lap * DT)
    n = min(len(t) for t, _ in age.values())
    write("fig1_four_loops", ["laps_driven", "oldest_news_same_way", "oldest_news_2_and_4_turned"],
          [(float(age["same"][0][k]), float(age["same"][1][k]), float(age["turned"][1][k])) for k in range(n)])
    write("fig1_four_loops_map", ["team", "what", "robot", "laps", "x_m", "y_m", "half_width_m", "half_height_m", "turn"], places)


def laps(v):
    return ("%.2f" % abs(v)).replace("0.", ".") if abs(v) >= 0.005 else "0"


def loops(ax, side, color):
    rows = [r for r in read(DATA / "fig1_four_loops_map.csv") if r["team"] == side]
    for r in rows:
        if r["what"] != "loop":
            continue
        c, s, turn = np.array([float(r["x_m"]), float(r["y_m"])]), np.array([float(r["half_width_m"]), float(r["half_height_m"])]), int(r["turn"])
        at = lambda a: c + s * np.array([np.cos(a), np.sin(a)])
        ax.plot(*np.array([at(a) for a in np.linspace(0, 2 * np.pi, 200)]).T, color=color, lw=1.6)
        out = np.arctan2(c[1], c[0])                                 # two arrow heads on the outer side
        for a in (out - 0.9, out + 0.9):
            ax.annotate("", at(a + 0.18 * turn), at(a - 0.05 * turn), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, mutation_scale=11, shrinkA=0, shrinkB=0))
        ax.text(*c, r["robot"], ha="center", va="center", fontsize=9)
    for what in sorted({r["what"] for r in rows} - {"loop"}):
        pair = [r for r in rows if r["what"] == what]
        x, y = (np.array([float(r[q]) for r in pair]) for q in ("x_m", "y_m"))
        ax.plot(x, y, color=INK, lw=1.6, zorder=4)
        dot(ax, x, y, INK, ms=6)
        middle = np.array([x.mean(), y.mean()])
        inwards = np.array([0, -0.08]) - middle                      # the middle of the map is empty
        ax.text(*(middle + 0.215 * inwards / np.hypot(*inwards)), laps(float(pair[0]["laps"])), ha="center", va="center", fontsize=8, fontweight="bold")
    ax.set(xlim=(-0.95, 0.95), ylim=(-0.97, 0.80), aspect="equal", xticks=[], yticks=[])
    ax.grid(False)
    ax.spines[:].set_visible(False)


def draw():
    fig = plt.figure(figsize=(FULL, 2.05))
    for x, side, title, what in ((0.0, "same", "All turn the same way", "one by one"), (0.262, "turned", "2 and 4 turned round", "two by two")):
        ax = fig.add_axes((x, 0.0, 0.25, 0.83))
        loops(ax, side, SIDES[side])
        fig.text(x + 0.012, 0.95, title, fontsize=8.5, fontweight="bold", va="center")
        fig.text(x + 0.012, 0.875, "meetings %s (time in laps)" % what, fontsize=7.5, color=SOFT, va="center")
    ax = fig.add_axes((0.575, 0.165, 0.295, 0.65))
    d = np.genfromtxt(DATA / "fig1_four_loops.csv", delimiter=",", skip_header=1)
    team = {r["directions"]: r for r in read(ROOT / "robotarium" / "four_loops.csv") if r["part"] == "main" and r["seed"] == "0" and r["disturb"] == "1" and r["controller"] == "path"}
    for column, (side, color) in enumerate(SIDES.items(), 1):
        mean, peak = float(team[side]["mean"]), float(team[side]["peak"])
        assert abs(d[:, column].max() - peak) < 0.01                 # the part drawn is a fair sample of the run
        ax.plot(d[d[:, 0] < LAPS - 0.01, 0], d[d[:, 0] < LAPS - 0.01, column], color=color, lw=1.3)
        ax.axhline(mean, color=color, lw=1, ls=(0, (4, 2.5)))
        ax.text(1.03, mean, "%s\nmean %s\npeak %s" % ("same way" if side == "same" else "2 and 4 turned", *(("%.2f" % v).lstrip("0") for v in (mean, peak))),
                transform=ax.get_yaxis_transform(), va="center", fontsize=8, linespacing=1.15)
    ax.set(xlim=(0, LAPS), ylim=(0, 1.3), xticks=range(LAPS + 1), yticks=(0, 0.5, 1), yticklabels=("0", ".5", "1"))
    ax.set_xlabel("laps driven", labelpad=1)
    fig.text(0.545, 0.875, "one team in the Robotarium simulator, with noise; not hardware", fontsize=7.5, color=SOFT, va="center")
    ax.grid(False, axis="x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    fig.text(0.545, 0.95, "Age of the oldest news in the team, laps", fontsize=8.5, fontweight="bold", va="center")
    save(fig, "fig1_four_loops")


if __name__ == "__main__":
    if "export" in sys.argv:
        export()
    draw()
