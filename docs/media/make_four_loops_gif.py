"""The moving picture at the top of the README: Figure 1 of the paper, driving.

Four loops, once with all robots turning the same way and once with robots 2 and 4 turned round, and below them the age of the
oldest news in each team.  Loops, agreed places, talking range and the rule for the age all come from robotarium/four_loops.py.
The motion is ideal: every robot keeps its lap rate and its place exactly, without noise.  Nothing here ran on hardware.

One lap is one round of the film.  In ideal motion everything repeats after a lap, so the film has no seam.

Some 20 seconds.  Needs numpy and matplotlib (which brings Pillow)."""
import argparse
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Ellipse
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "robotarium"), str(ROOT / "paper" / "scripts")]
from common import AXIS, GRID, INK, SLOWED, SOFT, WAVES, plt  # noqa: E402
from four_loops import CONFIG, RANGE, World, news_age  # noqa: E402

FRAMES, SECONDS = 200, 8                                 # for one lap
WIDTH, HEIGHT, SHARP = 830, 580, 2                       # size on the page in pixels; file pixels per page pixel
FINE = 4000                                              # time steps per lap for the age
SHOWN, LAP_WIDTH = 3, 200                                # laps in the chart; page pixels per lap, so that it moves by whole pixels
TEAMS = {"same": ("All turn the same way", "all the same way", SLOWED, 0), "turned": ("2 and 4 turned round", "2 and 4 turned", WAVES, WIDTH / 2)}


def drive(directions):
    """Positions of the robots, the pairs in range and the age of the oldest news in laps, over SHOWN + 1 laps, long after the start."""
    world = World({**CONFIG, "directions": directions})
    laps = np.arange((SHOWN + 5) * FINE) / FINE
    xy = np.stack([loop.xy[loop.index(place + laps)].T for loop, place in zip(world.loops, world.place)])
    age, near, pairs = news_age(xy, 1 / FINE, RANGE)
    late = slice(-(SHOWN + 1) * FINE, None)
    assert np.allclose(age[-FINE:], age[-2 * FINE:-FINE])    # settled: every lap is the same
    return world, xy[:, :, late], near[:, late], pairs, age[late]


def number(v):
    return ("%.2f" % v).lstrip("0")


def points(pixels):
    """page pixels -> points, for fonts and lines, in a figure with 100 page pixels to the inch"""
    return 0.72 * pixels


def box(fig, x, y, w, h):
    """axes placed in page pixels from the upper left corner"""
    return fig.add_axes((x / WIDTH, 1 - (y + h) / HEIGHT, w / WIDTH, h / HEIGHT))


def words(fig, x, y, text, size=14, **k):
    fig.text(x / WIDTH, 1 - y / HEIGHT, text, fontsize=points(size), va="center", **k)


def draw_map(ax, world, color):
    """the loops with two arrow heads each; returns the parts that move"""
    for i, ((cx, cy, rx, ry), turn) in enumerate(zip(world.ellipses, world.turn)):
        def at(a):
            return cx + rx * np.cos(a), cy + ry * np.sin(a)
        ax.add_patch(Ellipse((cx, cy), 2 * rx, 2 * ry, fill=False, ec=color, lw=points(2.5)))
        out = np.arctan2(cy, cx)                         # on the outer side, away from the meetings
        for a in (out - 0.9, out + 0.9):
            ax.annotate("", at(a + 0.18 * turn), at(a - 0.05 * turn),
                        arrowprops=dict(arrowstyle="-|>", color=color, lw=points(2), mutation_scale=points(18), shrinkA=0, shrinkB=0))
        ax.text(cx, cy, str(i + 1), ha="center", va="center", fontsize=points(17))
    ax.set(xlim=(-0.95, 0.95), ylim=(-0.99, 0.82), aspect="equal")
    ax.axis("off")
    glow = [ax.plot([], [], color=INK, alpha=0.16, lw=points(17), animated=True)[0] for _ in world.pairs]
    link = [ax.plot([], [], color=INK, lw=points(4), animated=True)[0] for _ in world.pairs]
    robots, = ax.plot([], [], "o", mfc=INK, mec="white", mew=points(2), ms=points(16), animated=True)
    return glow, link, robots


def film():
    fig = plt.figure(figsize=(WIDTH / 100, HEIGHT / 100), dpi=100 * SHARP)
    chart = box(fig, 50, 382, SHOWN * LAP_WIDTH, 140)
    chart.set(xlim=(-SHOWN, 0), ylim=(0, 1.3), xticks=range(-SHOWN, 1), yticks=(0, 0.5, 1), yticklabels=("0", ".5", "1"))
    chart.set_xticklabels(["3 laps ago", "2 laps ago", "1 lap ago", "now"])
    chart.tick_params(length=0, labelsize=points(12.5), pad=5)
    chart.tick_params(axis="x", pad=8)
    chart.grid(False)
    chart.spines["left"].set_visible(False)
    chart.spines["bottom"].set(color=AXIS, linewidth=points(1))
    for y in (0.5, 1):
        chart.axhline(y, color=GRID, lw=points(1), zorder=0)
    words(fig, 24, 358, "Age of the oldest news in the team, laps", 16, fontweight="bold")
    words(fig, 24, 562, "Simulation, ideal motion without noise; not hardware. Loops fitted to photographs in Cha and Shell (2026), Fig. 9; assumed talking range .30 m.",
          12, color=SOFT)
    words(fig, 806, 358, "same loops, same speeds; each team from the best places we found", 13, color=SOFT, ha="right")
    parts, still = [], []
    for side, (title, name, color, left) in TEAMS.items():
        world, xy, near, pairs, age = drive(side)
        mean, peak = age[-FINE:].mean(), age[-FINE:].max()
        print("%-6s mean %.3f, peak %.3f laps" % (side, mean, peak))
        words(fig, left + 24, 22, title, 18, fontweight="bold")
        words(fig, left + 24, 44, "two pairs talk at about the same time" if left else "the pairs talk one after another", 14, color=SOFT)
        moving = draw_map(box(fig, left + 50, 56, 300, 286), world, color)
        chart.axhline(mean, color=color, lw=points(1.5), ls=(0, (4, 2.5)))
        chart.text(1 + 18 / (SHOWN * LAP_WIDTH), mean, name + "\nmean " + number(mean) + " laps", transform=chart.get_yaxis_transform(), va="center",
                   fontsize=points(14), linespacing=1.25)
        curve, = chart.plot([], [], color=color, lw=points(2), animated=True)
        end, = chart.plot([], [], "o", mfc=color, mec="white", mew=points(1.5), ms=points(11), clip_on=False, animated=True)
        parts.append((world, xy, near, pairs, age, moving, curve, end))
    fig.canvas.draw()
    empty = fig.canvas.copy_from_bbox(fig.bbox)
    ago = np.arange(-SHOWN * FINE, 1) / FINE
    for frame in range(FRAMES):
        fig.canvas.restore_region(empty)
        now = SHOWN * FINE + frame * FINE // FRAMES
        for world, xy, near, pairs, age, (glow, link, robots), curve, end in parts:
            for pair, wide, thin in zip(world.pairs, glow, link):
                if near[pairs.index(pair), now]:
                    for line in (wide, thin):
                        line.set_data(*xy[list(pair), :, now].T)
                        line.axes.draw_artist(line)
            robots.set_data(*xy[:, :, now].T)
            robots.axes.draw_artist(robots)
            curve.set_data(ago, age[now - SHOWN * FINE:now + 1])
            end.set_data([0], [age[now]])
            chart.draw_artist(curve)
            chart.draw_artist(end)
        still.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()))
    plt.close(fig)
    return still


def save(still, path):
    """One table of 63 colours for all frames, from white to each ink; no dithering, so that flat colours stay flat and the file small."""
    white, inks = np.full(3, 255), [np.array([int(c[k:k + 2], 16) for k in (1, 3, 5)]) for c in (INK, SLOWED, WAVES)]
    table = np.array([white] + [white + (ink - white) * k / n for ink, n in zip(inks, (26, 18, 18)) for k in range(1, n + 1)]).round().astype(int)
    steps = 4 * np.arange(64) + 2                        # nearest colour of the table, for each box of 4 x 4 x 4 colours
    nearest = sum((steps.reshape([-1 if k == c else 1 for k in range(3)] + [1]) - table[:, c]) ** 2 for c in range(3)).argmin(-1).astype(np.uint8)
    nearest[tuple(table.T // 4)] = np.arange(len(table))  # the colours of the table themselves stay exact
    flat = []
    for s in still:
        flat.append(Image.fromarray(nearest[tuple(np.moveaxis(np.asarray(s) // 4, 2, 0))], "P"))
        flat[-1].putpalette(table.astype(np.uint8).tobytes())
    flat[0].save(path, save_all=True, append_images=flat[1:], duration=1000 * SECONDS // len(still), loop=0, optimize=True)
    print("%s: %d x %d, %d frames, %.2f MB" % (path.name, *flat[0].size, len(flat), path.stat().st_size / 1e6))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", nargs="?", type=Path, default=HERE, help="where four_loops.gif is written; default: beside this file")
    folder = p.parse_args().folder
    if not folder.is_dir():
        p.error("no such folder: %s" % folder)
    plt.rcParams["path.simplify"] = False
    save(film(), folder / "four_loops.gif")
