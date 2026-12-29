"""Figure 3: a row of robots at one slowed common speed and with express waves, with the same peak staleness.

The timetable is the one of statement S2, built by checks/s2_s6_timetable.py; its peak staleness is measured again from the
positions by checks/player.py before anything is drawn.  Time in laps at top speed, speeds as shares of top speed W."""
import sys

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle

from common import CHECKS, FULL, INK, SLOWED, SOFT, WAVES, save, write

sys.dont_write_bytecode = True
sys.path.insert(0, str(CHECKS))
from player import periodic, staleness  # noqa: E402
from s2_s6_timetable import timetable  # noqa: E402
from waves_or_one_speed import common_speed, plain_waves  # noqa: E402

N, K, T0, T1 = 16, 6, -2.0, 14.5
S = N / 2 + K - 1                                        # peak staleness of both, in laps at top speed
RAMP = LinearSegmentedColormap.from_list("distance", ["#f4f2fb", "#d9d1f5", "#b3a4ea", "#8c76de", "#6a4ce2", "#4a30b0"])
NORM = Normalize(0, 0.6)


def team():
    """A typical team: among random teams for which one common speed must be n/(2S), the one with the median gain of the waves."""
    found = []
    for seed in range(1001):
        w = np.random.default_rng(seed).uniform(0.35, 1.5, N)
        w /= w.max()
        if abs(common_speed(w, S) - np.abs(N / (2 * S) - w).sum()) < 1e-12 and np.median(w) <= N / (2 * S):
            costs = [plain_waves(w, K, h) for h in range(N - 1)]
            found.append((min(costs) / common_speed(w, S), seed, int(np.argmin(costs)), w))
    found.sort(key=lambda f: f[0])
    print("teams %d, waves / slowed: 5%% %.2f, median %.2f, 95%% %.2f" % (len(found), *(found[int(q * len(found))][0] for q in (0.05, 0.5, 0.95))))
    return found[len(found) // 2]


def waves(w, hub):
    """Legs (robot, start, end, laps, sprint) over the picture, and meeting times of the two waves at every edge."""
    phase = [{i - 1: 0.0, i + 1: 0.5} for i in range(N)]
    del phase[0][-1], phase[-1][N]
    legs, begin = timetable(phase, (hub, hub + 1), K, w, 0.5 * w)
    motions, rows = [], []
    for i in range(N):
        t, s, sprint = (np.array(x) for x in zip(*legs[i]))
        start = begin[i][0] % K + np.r_[0, np.cumsum(t)]
        motions.append(periodic(start, begin[i][1] + np.r_[0, np.cumsum(s)], K, 0, 4 * S))
        for r in range(-3, 6):
            rows += [(i, a + r * K, a + d + r * K, x, bool(q)) for a, d, x, q in zip(start, t, s, sprint)]
    peak = staleness(N, [(i, i + 1, [(0.5, 0.0)]) for i in range(N - 1)], motions, 2 * S, 2 * S + K)[0].max()
    assert abs(peak - S) < 1e-6, peak
    e = np.arange(N - 1)
    return rows, {+1: (e - hub) / 2, -1: (hub - e) / 2}, float(K)


def slowed(w):
    v = N / (2 * S)
    motions = [(np.array([0, 6 * S]), np.array([0, 6 * S * v]) + i / 2) for i in range(N)]
    peak = staleness(N, [(i, i + 1, [(0.0, 0.5)]) for i in range(N - 1)], motions, 2 * S, 2 * S + 3)[0].max()
    assert abs(peak - S) < 1e-6, peak
    e = np.arange(N - 1)
    return [(i, T0, T1, (T1 - T0) * v, False) for i in range(N)], {+1: e / (2 * v), -1: -e / (2 * v)}, 1 / v


def picture(ax, w, rows, cross, period, numbers):
    """Draws one space-time picture; time 0 is the moment at which robot 1 hands over the news that we follow."""
    t0 = cross[1][0]
    patches, color, drawn = [], [], []
    for i, a, b, laps, sprint in rows:
        a_, b_ = max(a - t0, T0), min(b - t0, T1)
        if b_ - a_ > 1e-9:
            patches.append(Rectangle((a_, i + 0.55), b_ - a_, 0.9))
            color.append(abs(laps / (b - a) - w[i]))
            drawn.append(("speed", i + 1, float(a_), float(b_), float(laps / (b - a)), float(w[i])))
            if numbers and not sprint and b_ - a_ > 0.6:
                ax.text((a_ + b_) / 2, i + 1.06, "%d" % round(laps), ha="center", va="center", fontsize=7, color=INK if color[-1] < 0.3 else "white", zorder=2)
    ax.add_collection(PatchCollection(patches, array=color, cmap=RAMP, norm=NORM, lw=0, zorder=1))
    e, halo = np.arange(N - 1), [pe.Stroke(linewidth=2.4, foreground="white"), pe.Normal()]
    for way in (1, -1):
        for r in range(-20, 21):
            t = cross[way] - t0 + r * period
            first, last = (0, -1) if way > 0 else (-1, 0)
            if t[last] < T0 or t[first] > T1:
                continue
            follow = way == 1 and r == 0
            ax.plot(t, e + 1.5, color=INK, lw=2.2 if follow else 0.8, path_effects=None if follow else halo, zorder=4 if follow else 3)
            drawn += [("news down" if way > 0 else "news up", k + 1, float(t[k]), float(t[k]), "", "") for k in e if T0 <= t[k] <= T1]
    end = cross[1][-1] - t0 + period
    for t, y in ((0, 1.5), (end, N - 0.5)):
        ax.plot([t, t], [y, N + 1.95], color=INK, lw=0.6, ls=(0, (2, 2)), zorder=3, clip_on=False)
    ax.annotate("", (0, N + 1.9), (end, N + 1.9), annotation_clip=False,
                arrowprops=dict(arrowstyle="<|-|>", lw=0.8, color=INK, mutation_scale=7, shrinkA=0, shrinkB=0))
    ax.text(end / 2, N + 1.9, "robot %d still uses this news\nof robot 1 at age %.3g laps" % (N, end), ha="center", va="center", fontsize=7, linespacing=1.25, bbox=dict(fc="white", ec="none", pad=1.0))
    ax.set(xlim=(T0, T1), ylim=(N + 0.5, 0.5), yticks=(1, 4, 8, 12, 16), xticks=range(-2, 15, 2))
    ax.set_xlabel("time in laps at top speed W", labelpad=1.5)
    ax.grid(False)
    ax.tick_params(length=0)
    ax.tick_params(axis="x", pad=23.5)
    ax.spines[["left", "bottom"]].set_visible(False)
    return drawn


def deviations(ax, w, rows, t):
    """Time mean of |speed - preferred speed| per robot over [0, t], a whole number of periods; drawn as bars."""
    dev = np.zeros(N)
    for i, a, b, laps, _ in rows:
        dev[i] += max(0, min(b, t) - max(a, 0)) / t * abs(laps / (b - a) - w[i])
    ax.barh(np.arange(N) + 1, dev, height=0.62, color=RAMP(NORM(dev)), lw=0)
    ax.set(ylim=(N + 0.5, 0.5), xlim=(0, 0.46), yticks=[], xticks=(0, 0.4), xticklabels=("0", ".4"))
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0, pad=1)
    return dev


def main():
    ratio, seed, hub, w = team()
    v = N / (2 * S)
    fig = plt.figure(figsize=(FULL, 2.95))
    out, table = [], [w]
    for x, name, color, plan, t in ((0.045, "One slowed common speed", SLOWED, slowed(w), 1.0), (0.555, "Express waves", WAVES, waves(w, hub), 5 * K)):
        ax, side = fig.add_axes((x, 0.28, 0.365, 0.575)), fig.add_axes((x + 0.37, 0.28, 0.07, 0.575))
        is_wave = color == WAVES
        out += [(name, *r) for r in picture(ax, w, *plan, is_wave)]
        table.append(deviations(side, w, plan[0], t))
        fig.add_artist(plt.Line2D([x + 0.005], [0.972], marker="s", ms=6, color=color))
        fig.text(x + 0.016, 0.97, name, fontsize=8.5, fontweight="bold", va="center")
        fig.text(x, 0.905, "every %d laps two opposite waves of news, at speed W;\nin between: whole laps (their number is printed)" % K if is_wave
                 else "everybody drives at %s W for ever;\nnews moves on at every meeting" % ("%.2f" % v).lstrip("0"), fontsize=7.5, color=SOFT, va="center", linespacing=1.05)
        fig.text(x + 0.44, 0.905, "deviation\n%.2f W" % table[-1].sum(), ha="right", va="center", fontsize=8, fontweight="bold", linespacing=1.05)
    fig.text(0.008, 0.567, "robot", rotation=90, ha="center", va="center", fontsize=8)
    cax = fig.add_axes((0.42, 0.045, 0.12, 0.022))
    fig.colorbar(plt.cm.ScalarMappable(NORM, RAMP), cax=cax, orientation="horizontal", ticks=[])
    cax.spines[:].set_visible(False)
    fig.text(0.413, 0.055, "colour: distance from the preferred speed   0", ha="right", va="center", fontsize=7.5)
    fig.text(0.547, 0.055, ("%.1f W" % NORM.vmax).lstrip("0"), va="center", fontsize=7.5)
    save(fig, "fig3_waves")
    write("fig3_waves", ["panel", "what", "robot_or_edge", "start", "end", "speed", "preferred_speed"], out)
    write("fig3_waves_deviation", ["robot", "preferred_speed", "slowed_max_consensus", "express_waves"], [(i + 1, *map(float, r)) for i, r in enumerate(np.transpose(table))])
    print("team", seed, "hub", hub, "ratio %.3f, slowed %.3f W, waves %.3f W" % (ratio, table[1].sum(), table[2].sum()))
    assert abs(table[2].sum() / table[1].sum() - ratio) < 1e-9


if __name__ == "__main__":
    main()
