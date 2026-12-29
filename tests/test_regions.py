"""Region extraction against dense sampling."""
import numpy as np
import pytest
from expresswaves import Path, circle, lissajous, polyline
from expresswaves.regions import extract, _inside
from worlds import random_path


def sampled(a, b, C, N=900):
    s = (np.arange(N) + 0.5) / N
    X, Y = a.at(s), b.at(s)
    return s, np.linalg.norm(X[:, None] - Y[None], axis=-1) <= C


def painted(polys, s):
    M = np.zeros((len(s), len(s)), bool)
    for V in polys:
        for dx in range(-3, 3):
            for dy in range(-3, 3):
                W = V + [dx, dy]
                i0, i1 = np.searchsorted(s, W[:, 0].min()), np.searchsorted(s, W[:, 0].max())
                j0, j1 = np.searchsorted(s, W[:, 1].min()), np.searchsorted(s, W[:, 1].max())
                if i1 > i0 and j1 > j0 and len(W) > 2:
                    Q = np.stack(np.meshgrid(s[i0:i1], s[j0:j1], indexing="ij"), -1).reshape(-1, 2)
                    M[i0:i1, j0:j1] |= _inside(W, Q, -1e-9).reshape(i1 - i0, j1 - j0)
    return M


def compare(a, b, C, least):
    R = extract(a, b, C)
    s, true = sampled(a, b, C)
    if R is None:
        assert not true.any()
        return None
    inner, outer = painted(R.patches, s), painted(R.outer, s)
    assert not (inner & ~true).any(), "a patch contains a phase pair out of range"
    assert not (true & ~outer).any(), "a phase pair in range lies outside the outer hulls"
    if true.sum() > 200:
        assert (true & inner).sum() / true.sum() >= least
    return R


def test_named_cases():
    R = compare(circle(0, 0, 1), circle(2.02, 0, 1), 0.25, 0.98)
    assert len(R.patches) == 1 and R.convex and R.certified
    R = compare(circle(0, 0, 1), circle(1.2, 0, 1), 0.25, 0.98)
    assert len(R.outer) == 2                                                     # two crossings
    R = compare(circle(0, 0, 1), circle(0, 0, 1.1), 0.25, 0.95)                  # always near somewhere: a band round the torus
    assert np.ptp(np.vstack(R.outer)[:, 0]) >= 1 - 1e-9
    R = compare(lissajous(0, 0, 1, 1, 1, 2, 0), lissajous(0.5, 0.3, 1, 1, 2, 1, 0), 0.2, 0.93)
    assert len(R.outer) > 4
    R = compare(polyline([(0, 0), (4, 0), (4, 1), (1, 1), (1, 3), (0, 3)]), polyline([(4.1, 0), (6, 0), (6, 2), (1.2, 2), (1.2, 1.2), (4.1, 1.2)]), 0.3, 0.9)
    assert R.margin == 0 and not R.convex                                        # polylines are exact; the region is bent
    assert extract(circle(0, 0, 1), circle(5, 0, 1), 0.25) is None


@pytest.mark.parametrize("seed", range(40))
def test_random_pairs(seed):
    r = np.random.default_rng(seed)
    compare(random_path(r), random_path(r), float(r.uniform(0.05, 0.5)), 0.85)


def test_callables():
    f = lambda s: np.stack([np.cos(2 * np.pi * s) * (1 + 0.3 * np.cos(6 * np.pi * s)), np.sin(2 * np.pi * s)], -1)
    R = compare(Path(f), circle(1.8, 0, 0.7), 0.3, 0.85)
    assert not R.certified                                                       # estimated chord error is reported as such
    R = compare(Path(f, max_speed=14.0), circle(1.8, 0, 0.7), 0.3, 0.6)
    assert R.certified
    with pytest.raises(ValueError):
        Path(f, max_speed=1.0)
    with pytest.raises(ValueError):
        Path(lambda s: np.stack([s, s], -1))                                     # not closed


def test_tiny_region_is_not_lost():
    """Loops that come within range on a sliver much smaller than the grid."""
    a, b = circle(0, 0, 1), circle(2.2499, 0, 1)
    R = extract(a, b, 0.25)
    assert R is not None and len(R.outer) == 1
    s = np.linspace(-0.01, 0.01, 801)
    X, Y = a.at(s), b.at(0.5 + s)
    near = np.argwhere(np.linalg.norm(X[:, None] - Y[None], axis=-1) <= 0.25)
    assert len(near)
    V = R.outer[0] - np.round(R.outer[0].mean(0) - [0, 0.5])
    assert _inside(V, np.c_[s[near[:, 0]], 0.5 + s[near[:, 1]]]).all()
