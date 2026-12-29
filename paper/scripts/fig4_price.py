"""Figure 4, the price: team deviation against team size when news may be 10% staler than the least possible.

Row of robots, random teams, preferred speeds U[.35, 1.5] over the fastest, point contacts, W = fastest preferred speed.  Timetable:
S2 at full sprint speed with the best meeting place; lower bound: S4 below one lap of slack, else S3; ceiling: 6W/eps.
Usage: python fig4_price.py [teams]   (400 by default, a tenth of it from 3000 robots on; seconds on one core)"""
import sys

import matplotlib.pyplot as plt
import numpy as np

from common import CHECKS, COLUMN, FIGURES, SHADE, SLOWED, SOFT, TOP_SPEED, WAVES, save, write

sys.dont_write_bytecode = True
sys.path.insert(0, str(CHECKS))
from s3_s4_deviation import s3, s4  # noqa: E402
from waves_or_one_speed import common_speed, plain_waves  # noqa: E402

EPS = 0.1
SIZES = (10, 12, 14, 16, 18, 20, 40, 60, 100, 200, 300, 600, 1000, 3000, 10000)   # from 20 on, 10% are a whole number of laps


def one_team(n, seed):
    w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
    w /= w.max()
    S, half, one = (1 + EPS) * n / 2, np.full(n, 0.5), np.ones(n)
    K = 1 + EPS * n / 2
    bound = s3(half, one, w, S)
    if K < 2 - 1e-9:
        value, top = s4(half, one, w, 0.5 * w, S)
        assert S < top
        bound = max(bound, value)
    waves = np.nan
    if abs(K - round(K)) < 1e-9:
        waves = min(plain_waves(w, round(K), h) for h in range(min(round(K), n - 1)))
        assert waves <= 6 / EPS
    return (1 - w).sum(), common_speed(w, S), waves, bound


def main(teams):
    rows = []
    for n in SIZES:
        r = np.array([one_team(n, seed) for seed in range(teams if n < 3000 else max(teams // 10, 1))])
        q = np.percentile(r, (5, 50, 95), axis=0)
        rows.append((n, len(r), *(float(v) for v in q.T.ravel())))
        print(n, len(r), np.round(q[1], 2), flush=True)
    names = ("ideal_max_consensus", "slowed_max_consensus", "waves", "lower_bound")
    write("fig4_price", ["robots", "teams", *(f"{m}_{p}" for m in names for p in ("5%", "median", "95%"))], rows)


def draw():
    d = np.genfromtxt(FIGURES / "data" / "fig4_price.csv", delimiter=",", skip_header=1)
    n = d[:, 0]
    ideal, slowed, waves, bound = (d[:, k:k + 3].T for k in (2, 5, 8, 11))
    fig, ax = plt.subplots(figsize=(COLUMN, 2.4))
    fig.subplots_adjust(0.115, 0.145, 0.885, 0.925)
    k = int((n < 20).sum())                                       # there the slack reaches one lap and the bound changes from S4 to S3
    x, low = np.insert(n, k, n[k]), np.insert(bound[1], k, slowed[1][k])
    ax.fill_between(x, 0.5, low, color=SHADE, lw=0, zorder=0)
    ax.plot([10, 10000], [6 / EPS] * 2, color=SOFT, lw=1, ls=(0, (5, 3)))
    for v, color in ((ideal, TOP_SPEED), (slowed, SLOWED), (waves, WAVES)):
        ok = np.isfinite(v[1])
        ax.fill_between(n[ok], v[0][ok], v[2][ok], color=color, alpha=0.18, lw=0)
        ax.plot(n[ok], v[1][ok], color=color)
    ax.set(xscale="log", yscale="log", xlim=(10, 10000), ylim=(1, 8000), xlabel="number of robots",
           xticks=(10, 100, 1000, 10000), xticklabels=("10", "100", "1,000", "10,000"), yticks=(1, 10, 100, 1000), yticklabels=("1", "10", "100", "1,000"))
    ax.xaxis.labelpad = 1
    at = lambda v, size: float(np.interp(np.log(size), np.log(n), v[1]))
    for v, shift in ((ideal, 1.25), (slowed, 0.8), (waves, 1.03), (bound, 0.93)):
        value = v[1][-1]
        ax.text(11500, value * shift, "{:,.0f}".format(value) if value > 100 else "%.1f" % value, va="center", fontsize=7.5)
    ax.text(900, 1.3 * at(ideal, 900), "ideal max-consensus", ha="right", va="bottom")
    ax.text(1500, 0.78 * at(slowed, 1500), "slowed", ha="left", va="top")
    ax.text(9000, 6 / EPS * 1.08, "proved ceiling, 6W/ε", ha="right", va="bottom", fontsize=7.5, color=SOFT)
    ax.text(9000, 1.1 * at(waves, 9000), "express waves", ha="right", va="bottom")
    ax.text(500, 2.4, "no strategy (proved)", ha="center", va="center", color=SOFT)
    ax.set_title("Team deviation (W) if news may be %d%% older" % round(100 * EPS), fontsize=8, x=-0.145, pad=6)
    save(fig, "fig4_price")


if __name__ == "__main__":
    if "draw" not in sys.argv:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
    draw()
