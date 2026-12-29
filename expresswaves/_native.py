"""Loads the C++ core (cpp/core.cpp).

Order: library built by `pip install`; library built earlier from this source tree; compile now with g++ (or $CXX).
If there is no compiler everything still works except the optimiser: `available()` is False, the planner then uses
the closed-form waves and the linear program, and staleness is computed by the numpy routine below.
"""
import ctypes as ct
import hashlib
import os
import platform
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from .clock import PROCESSOR

_HERE = Path(__file__).resolve().parent
_lib, _why = None, ""
_d, _i, _l, _u = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float64, np.int32, np.int64, np.uint8))


def source():
    for p in (_HERE / "core.cpp", _HERE.parent / "cpp" / "core.cpp"):
        if p.exists():
            return p


def build(verbose=False):
    """Compile the core into the user cache and return the path of the library."""
    src = source()
    if src is None:
        raise RuntimeError("core.cpp not found: the package is incomplete")
    tag = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
    cache = Path(os.environ.get("EXPRESSWAVES_CACHE") or Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "expresswaves")
    out = cache / f"core-{tag}.so"
    if not out.exists():
        cache.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=cache, suffix=".so")
        os.close(fd)
        cmd = [os.environ.get("CXX", "g++"), "-O3", "-std=c++17", "-shared", "-fPIC", str(src), "-o", tmp]
        if platform.machine() in ("x86_64", "AMD64"):
            cmd.insert(2, "-msse4.2")
        if verbose:
            print(" ".join(cmd))
        subprocess.run(cmd, check=True, capture_output=not verbose)
        os.replace(tmp, out)                      # atomic, so two processes may build at once
    return out


def _declare(L):
    L.ew_processor_clock.argtypes, L.ew_processor_clock.restype = [ct.c_int], None
    L.ew_processor_clock(int(PROCESSOR))
    L.ew_stale.argtypes = [ct.c_int, ct.c_int, _d, _i, _i, ct.c_double, ct.c_int, _i, _u, ct.c_int, _d, ct.c_int,
                           ct.c_void_p, ct.POINTER(ct.c_int), ct.c_void_p, ct.POINTER(ct.c_int)]
    L.ew_tree_dp.argtypes = [ct.c_int, _i, _i, ct.c_int, ct.c_int, _i, _d, _d, _d, _d, _d, _d, ct.c_double, ct.c_int, ct.c_int, _d, _d, _i]
    L.ew_tree_dp.restype = ct.c_double
    L.ew_anneal.argtypes = (
        [ct.c_int, _d, _d, _d, ct.c_int, _i, _i, _i, _d, _d, ct.c_int, _i, _u, ct.c_int]
        + [ct.c_double] * 5
        + [ct.c_long, ct.c_uint]
        + [ct.c_double] * 3
        + [_u, ct.c_double, _i, ct.c_int, ct.POINTER(ct.c_int), _d, _i, _i, ct.POINTER(ct.c_double), _d]
    )
    L.ew_anneal.restype = ct.c_double
    L.ew_phases.argtypes = [ct.c_int, ct.c_int, _i, _i, _i, _i, _d, _d, _u, ct.c_int, ct.c_int, ct.c_double, ct.c_uint, ct.c_double,
                            ct.c_double, _i, _d, _d, ct.c_double, _u, _i]
    L.ew_phases.restype = ct.c_double
    L.ew_clockwork.argtypes = (
        [ct.c_int, ct.c_int, _i, _i, _i, ct.c_int, ct.c_int, ct.c_int, ct.c_double, _d, _d, _d, ct.c_double, ct.c_uint, ct.c_int]
        + [ct.c_double] * 5
        + [_i]
    )
    L.ew_clockwork.restype = ct.c_double
    return L


def lib():
    """The loaded library, or None."""
    global _lib, _why
    if _lib is None and not _why:
        if os.environ.get("EXPRESSWAVES_NO_NATIVE"):
            _why = "switched off by EXPRESSWAVES_NO_NATIVE"
            return None
        found = sorted(_HERE.glob("_core*.so"))
        try:
            _lib = _declare(ct.CDLL(str(found[0] if found else build())))
        except (OSError, RuntimeError, AttributeError, subprocess.CalledProcessError) as err:
            _why = f"{type(err).__name__}: {err}"
    return _lib


def available():
    return lib() is not None


def why_not():
    lib()
    return _why


# ---- staleness ----------------------------------------------------------------------------------------------------
def staleness(n, t, a, b, H, column, measured, mean=False, rows=False):
    """Peak (and mean) age of the oldest news over one period of a periodic meeting list.

    column[r] >= 0: robot r is a source with that column; measured[r]: robot r is a listener.
    Returns dict(peak, mean) and with rows=True also `relays` (arrival code, code of the replaced news) and `oldest`;
    a code is  period * (number of meetings) + meeting."""
    t, a, b = np.ascontiguousarray(t, float), np.ascontiguousarray(a, np.int32), np.ascontiguousarray(b, np.int32)
    column, measured = np.ascontiguousarray(column, np.int32), np.ascontiguousarray(measured, np.uint8)
    ns, M, L = int(column.max()) + 1, len(t), lib()
    if L is None:
        return _stale_numpy(n, t, a, b, H, column, measured, ns, rows)
    out, nr, nm = np.zeros(2), ct.c_int(0), ct.c_int(0)
    cap = 4 * M * (ns + 4) + 64 if rows else 0
    R = np.zeros((max(cap, 1), 2), np.int64)
    Q = np.zeros((max(cap, 1), 2), np.int64)
    L.ew_stale(n, M, t, a, b, float(H), ns, column, measured, int(mean), out, cap,
               R.ctypes.data if rows else None, ct.byref(nr), Q.ctypes.data if rows else None, ct.byref(nm))
    res = dict(peak=out[0] if out[0] < 1e14 else np.inf, mean=out[1] if out[1] < 1e14 else np.inf)
    if rows:
        res.update(relays=R[:nr.value].copy(), oldest=Q[:nm.value].copy())
    return res


def _stale_numpy(n, t, a, b, H, column, measured, ns, rows):
    M, order = len(t), np.argsort(t, kind="stable")
    I, O = np.full((n, ns), -np.inf), np.full((n, ns), -1, np.int64)
    own = np.zeros((n, ns), bool)
    own[np.flatnonzero(column >= 0), column[column >= 0]] = True
    watch = measured.astype(bool)[:, None] & ~own
    groups, k = [], 0
    while k < M:
        e = k + 1
        while e < M and t[order[e]] - t[order[k]] <= 1e-9 * H:
            e += 1
        groups.append(order[k:e])
        k = e
    relays, oldest, peak, area, start, last, low = set(), [], 0.0, 0.0, None, 0.0, 0.0
    for step in range((4 * n + 40) * len(groups)):
        per, g = step // len(groups), groups[step % len(groups)]
        T = t[g[0]] + per * H
        for q in g:
            for r in (a[q], b[q]):
                if column[r] >= 0 and I[r, column[r]] < T:
                    I[r, column[r]], O[r, column[r]] = T, per * M + q
        for _ in g:
            again = False
            for q in g:
                for r, s in ((a[q], b[q]), (b[q], a[q])):
                    up = I[s] > I[r]
                    if up.any():
                        again = True
                        if start is not None:
                            w = up & watch[r]
                            if w.any():
                                peak = max(peak, T - I[r][w].min())
                                relays |= {(per * M + q, int(c)) for c in O[r][w]}
                        I[r][up], O[r][up] = I[s][up], O[s][up]
            if not again:
                break
        v = I[watch]
        if start is None:
            if len(v) and v.min() > -np.inf:
                start, last, low = step, T, v.min()
                oldest.append((per * M + g[0], O[watch][v.argmin()]))
        else:
            if v.min() > low or step == start + len(groups):
                area += (T - last) * (0.5 * (T + last) - low)
                last, low = T, v.min()
                oldest.append((per * M + g[0], O[watch][v.argmin()]))
            if step == start + len(groups):
                res = dict(peak=peak, mean=area / H)
                if rows:
                    res.update(
                        relays=np.array(sorted(relays), np.int64).reshape(-1, 2), oldest=np.array(oldest[:-1], np.int64).reshape(-1, 2)
                    )
                return res
    res = dict(peak=np.inf, mean=np.inf)
    if rows:
        res.update(relays=np.zeros((0, 2), np.int64), oldest=np.zeros((0, 2), np.int64))
    return res


if __name__ == "__main__":
    print(build(verbose=True))
