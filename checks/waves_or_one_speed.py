"""Where waves start to pay (measured): half-lap chains, preferred speeds U[.35, 1.5] over the fastest, lowest speed half of
the preferred one.  How often do plain waves (sprints at top speed, best place for the meetings) deviate less than the best
common speed with the same peak staleness?  Also the lower bound S3 next to both, and how much teams differ.

    python waves_or_one_speed.py [teams, 400; a tenth of them for 1000 robots]"""
import numpy as np
from options import counts
from s3_s4_deviation import s3


def plain_waves(w, K, hub):
    """Team deviation of the timetable of S2 with whole laps in every wait; W = 1."""
    n = len(w)
    i = np.arange(n)
    D = np.where(i <= hub, hub - i, i - hub - 1) % K
    end = (i == 0) | (i == n - 1)
    cost = np.where(end, 0, 1 - w)
    for m in (D, np.where(end, K - D, K - 1 - D)):
        y = w * m
        low, high = np.floor(y), np.ceil(y)
        cost = cost + np.where(low >= 0.5 * y - 1e-9, np.minimum(y - low, high - y), high - y)
    return cost.sum() / K


def common_speed(w, S):
    v = max(len(w) / (2 * S), 0.5 * w.max(), np.median(w))
    return np.abs(v - w).sum()


def main(teams, first_seed=5000):
    print("robots  K  peak/S*  waves gentler   waves / best common speed     lower bound S3 / best common speed (medians)"
          "   as shares of ideal max-consensus (5%, median, 95%): best common speed | S3     teams with S3 = 0")
    for n in (11, 30, 100, 1000):
        for K in (2, 3, 4, 5):
            S, wins, ratio, low, share = n / 2 + K - 1, 0, [], [], []
            for seed in range(first_seed, first_seed + (teams if n < 1000 else teams // 10)):
                w = np.random.default_rng(seed).uniform(0.35, 1.5, n)
                w /= w.max()
                one, waves = common_speed(w, S), min(plain_waves(w, K, h) for h in range(min(K, n - 1)))
                wins += waves < one
                ratio.append(waves / one)
                low.append(s3(np.full(n, 0.5), np.ones(n), w, S) / one)
                share.append(np.array([one, low[-1] * one]) / (1 - w).sum())
            q = np.percentile(share, (5, 50, 95), axis=0).T
            print("%6d %2d %8.3f %5d of %4d %12.2f %24.2f" % (n, K, S / (n / 2), wins, len(ratio), np.median(ratio), np.median(low)), end="")
            print("              %.2f %.2f %.2f | %.2f %.2f %.2f %5.0f%%" % (*q[0], *q[1], 100 * (np.array(low) < 1e-9).mean()), flush=True)


if __name__ == "__main__":
    main(*counts(__doc__, 400))
