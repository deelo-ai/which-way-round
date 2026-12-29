"""Runs a table in parallel, keeps one CSV row per run, prints Markdown.  The tables themselves are in tables_protocol.py and tables_simulator.py."""

import csv
import itertools
from collections import OrderedDict
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

# minutes.  Two counts, never one for the other: teams whose news is older than this at some time of the judged window, and teams that are cut, whose news
# is older than this for at least half of the window (undisturbed peaks: 65-250)
CUT = 600


@dataclass
class Job:
    """Rows key + (seed,) + run(seed, **options) for every seed."""

    key: tuple
    seeds: Sequence[int]
    options: dict


@dataclass
class Table:
    name: str
    title: str
    keys: tuple  # names of the key columns
    columns: tuple  # names of the measured columns
    run: Callable  # one run: run(seed, **options) -> the measured values
    jobs: Callable  # jobs(quick) -> list of Job; the quick runs are a subset of the full ones
    show: Callable  # show(rows) prints the table; rows: see group()
    minutes: str = ""  # rough time of the full run with two processes


def mhz(hertz, form="%.2f"):
    """The results hold deviations in Hz; the tables print mHz."""
    return form % (1e3 * hertz)


def cell(value):
    if isinstance(value, (bool, np.bool_)):
        return str(int(value))
    return "%.6g" % value if isinstance(value, (float, np.floating)) else str(value)


def _call(work):
    run, seed, options = work
    return [cell(v) for v in run(seed, **options)]


def compute(table, quick=False, processes=2, progress=None):
    """All rows of the table as strings, in order.  They do not depend on the number of processes."""
    jobs = table.jobs(quick)
    work = [(table.run, seed, job.options) for job in jobs for seed in job.seeds]
    heads = [[*map(str, job.key), str(seed)] for job in jobs for seed in job.seeds]
    rows = []
    # seed after seed: runs with the same team then follow each other in one process, which keeps the timetables of whole laps that it has searched
    turn = sorted(range(len(work)), key=lambda k: work[k][1])
    work, heads = [work[k] for k in turn], [heads[k] for k in turn]

    def collect(results):
        for head, values in zip(heads, results):
            rows.append(head + values)
            if progress and len(rows) % max(1, len(work) // 20) == 0:
                progress(len(rows), len(work))

    if processes <= 1:
        collect(map(_call, work))
    else:
        with get_context().Pool(processes) as pool:
            collect(pool.imap(_call, work, chunksize=max(1, min(10, len(work) // 40))))
    return [row for _, row in sorted(zip(turn, rows), key=lambda x: x[0])]


def write(table, rows, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow([*table.keys, "seed", *table.columns])
        out.writerows(rows)


def read(table, path):
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if rows[0] != [*table.keys, "seed", *table.columns]:
        raise ValueError(f"{path} was written by another version")
    return rows[1:]


def group(table, rows):
    """{key: {column: array over the runs}}; a key is a tuple of strings, or one string if the table has one key column."""
    parts = OrderedDict()
    k = len(table.keys)
    for row in rows:
        parts.setdefault(tuple(row[:k]) if k != 1 else row[0], []).append(row[k:])
    out = OrderedDict()
    for key, part in parts.items():
        out[key] = {name: _numbers(x) for name, x in zip(("seed", *table.columns), zip(*part))}
    return out


def _numbers(strings):
    try:
        return np.array(strings, float)
    except ValueError:
        return np.array(strings)


def compare(table, rows, saved, tolerance=2e-5):
    """Compares rows with the rows of the same key and seed in a saved run.  Returns (compared, list of differences)."""
    k = len(table.keys) + 1
    index = {tuple(r[:k]): r for r in saved}
    different, compared = [], 0
    for r in rows:
        old = index.get(tuple(r[:k]))
        if old is None:
            different.append((tuple(r[:k]), "not in the saved run"))
            continue
        compared += 1
        for c in range(k, len(r)):
            if r[c] != old[c] and not _close(r[c], old[c], tolerance):
                different.append((tuple(r[:k]), f"{table.columns[c - k]} {r[c]}, saved {old[c]}"))
                break
    return compared, different


def _close(a, b, tolerance):
    try:
        a, b = float(a), float(b)
    except ValueError:
        return False
    return (np.isnan(a) and np.isnan(b)) or a == b or abs(a - b) <= tolerance * max(abs(a), abs(b))


# ---------------------------------------------------------------------------------------------------------------- printing
def markdown(head, rows):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(map(str, r)) + " |")


def number(x, form="%.0f", bad="never"):
    return form % x if np.isfinite(x) else bad


def old_share(r, measure_from):
    """Share of the window from `measure_from` (minutes) on in which the oldest news of a run is older than CUT."""
    return float((r.staleness_t[int(measure_from) :] > CUT).mean())


def above_and_cut(d, text="%d; %d"):
    """The two counts of a group of runs: teams above CUT at some time, and teams above it for at least half of the window."""
    return text % ((d["old_share"] > 0).sum(), (d["old_share"] >= 0.5).sum())


def times(t):
    """Times until something happens, -1 = never.  Returns (happened, median, 95th percentile, worst) with "never" sorted last."""
    happened = t >= 0
    q = np.sort(np.where(happened, t, np.inf))
    return happened, number(np.median(q)), number(q[int(0.95 * len(q))]), number(q[-1])


def unique(items):
    return list(OrderedDict.fromkeys(items))


def product(**axes):
    """Dicts of all combinations, the last axis fastest."""
    return [dict(zip(axes, x)) for x in itertools.product(*axes.values())]
