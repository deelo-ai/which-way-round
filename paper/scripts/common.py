"""Shared by all figures: where things are, one colour per method, one look."""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                   # the top folder
CHECKS, RESULTS = ROOT / "checks", ROOT / "online" / "results"
FIGURES = HERE.parent / "figures"
DATA = FIGURES / "data"
DATA.mkdir(parents=True, exist_ok=True)

COLUMN, FULL = 3.4, 7.1                                  # widths in inches of a two-column letter page
# One colour per method in every figure: ours (waves, opposite turns); one slowed common speed, or everybody turning the same way; one common
# speed at full speed.  Checked for colour-blind readers, all pairs, and 3:1 contrast on white.  Words are always dark, never coloured.
WAVES, SLOWED, TOP_SPEED = "#2370cd", "#e2601c", "#00a07f"
INK, SOFT, AXIS, GRID, SHADE = "#191919", "#5c5c5c", "#a8a8a8", "#e7e7e7", "#ececec"

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"], "mathtext.fontset": "custom",
    "mathtext.rm": "Liberation Sans", "mathtext.it": "Liberation Sans:italic", "mathtext.bf": "Liberation Sans:bold",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 5,
    "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": AXIS, "xtick.color": AXIS, "ytick.color": AXIS,
    "xtick.labelcolor": SOFT, "ytick.labelcolor": SOFT, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.minor.size": 0, "ytick.minor.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.5,
    "lines.linewidth": 1.5, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round", "lines.markersize": 4.5,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "hatch.linewidth": 0.5,
})


def save(fig, name):
    """Vector PDF at its final size; of Figures 1 and 4, which are linked from README files, a PNG as well.  No date in the file, so that runs are repeatable."""
    fig.savefig(FIGURES / f"{name}.pdf", metadata={"CreationDate": None, "Creator": None, "Producer": None})
    if name in ("fig1_four_loops", "fig4_price"):
        fig.savefig(FIGURES / f"{name}.png", dpi=300, metadata={"Software": None})
    plt.close(fig)


def write(name, header, rows):
    with open(DATA / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows([["%.6g" % v if isinstance(v, float) else v for v in r] for r in rows])


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def dot(ax, x, y, color, **k):
    """A marker with a white ring."""
    ax.plot(x, y, **{**dict(ls="none", marker="o", mfc=color, mec="white", mew=0.8, ms=5.5, zorder=5, clip_on=False), **k})
