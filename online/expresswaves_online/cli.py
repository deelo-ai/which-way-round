"""Command line of the online part: ew-online (or python -m expresswaves_online)."""

import argparse
import signal
import sys
import time
from pathlib import Path

from . import tables_mirror, tables_poor_radio, tables_protocol, tables_simulator
from .runner import compare, compute, group, read, write

TABLES = {t.name: t for t in tables_simulator.TABLES + tables_protocol.TABLES + tables_poor_radio.TABLES + tables_mirror.TABLES}
RESULTS = Path(__file__).resolve().parent.parent / "results"  # the saved full runs (source tree or editable install)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ew-online",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
ew-online list                 the tables
ew-online show connected       print a table from the saved full run (all: every table)
ew-online run connected        recompute it completely, print it, and compare every row with the saved run
ew-online run all --quick      a small subset of the runs of every table, compared with the saved rows; under 3 minutes
ew-online figure fig8.png      the IROS paper's Fig. 8 with our curves (needs matplotlib)""",
    )
    parser.add_argument("command", choices=("list", "show", "run", "figure"))
    parser.add_argument("name", nargs="?", help="a table, 'all', or the file for the figure")
    parser.add_argument("--quick", action="store_true", help="a small subset of the teams")
    parser.add_argument("--processes", type=int, default=2, help="how many at a time; default: 2")
    parser.add_argument("--results", type=Path, default=RESULTS, help="folder of the saved full runs")
    parser.add_argument("--out", type=Path, help="folder for the CSV files of this run")
    a = parser.parse_args(argv)
    if hasattr(signal, "SIGPIPE"):  # quiet end in `ew-online show all | head`
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if a.command == "list":
        parts = {
            "event-driven simulator": tables_simulator,
            "leaderless protocol": tables_protocol,
            "whole laps for a poor radio": tables_poor_radio,
            "mirror rule on grids": tables_mirror,
        }
        for part, tables in parts.items():
            print(part)
            for t in tables.TABLES:
                print(f"  {t.name:18} {t.title}  (about {t.minutes} min)")
        return 0
    if a.command == "figure":
        tables_simulator.draw_fig8(tables_simulator.fig8_curves(60 if a.quick else 600, a.processes), a.name or "fig8.png")
        return 0
    if a.name is None:
        parser.error("name a table, or all; see ew-online list")
    names = list(TABLES) if a.name == "all" else [a.name]
    if not set(names) <= set(TABLES):
        parser.error(f"unknown table {a.name}; see ew-online list")
    different = 0
    for name in names:
        table, saved = TABLES[name], a.results / f"{name}.csv"
        print(f"\n## {name}: {table.title}\n")
        if a.command == "show":
            if not saved.exists():
                parser.error(f"no saved run {saved}; give the folder with --results")
            table.show(group(table, read(table, saved)))
        else:
            different += run(table, saved, a)
    if a.command == "run" and len(names) > 1:
        print(f"\nrows that differ from the saved runs: {different}")
    return 1 if different else 0


def run(table, saved, a):
    note = (lambda done, all_: print(f"\r{done}/{all_} runs", end="", file=sys.stderr, flush=True)) if sys.stderr.isatty() else None
    start = time.time()
    rows = compute(table, a.quick, a.processes, note)
    seconds = time.time() - start
    if note:
        print("\r" + " " * 30 + "\r", end="", file=sys.stderr)
    if a.out:
        write(table, rows, a.out / f"{table.name}.csv")
    table.show(group(table, rows))
    text, different = "no saved run to compare with", []
    if saved.exists():
        compared, different = compare(table, rows, read(table, saved))
        text = f"{compared} compared with the saved full run, {len(different)} differ"
    print(f"\n{len(rows)} rows in {seconds:.0f} s; {text}")
    for key, what in different[:5]:
        print("  ", *key, "|", what)
    return len(different)


if __name__ == "__main__":
    sys.exit(main())
