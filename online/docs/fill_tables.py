"""Writes the tables into the documents from the saved runs, so that no number in a table is typed by hand.

    python docs/fill_tables.py [--check]

Everything between "<!-- table NAME -->" and "<!-- end -->" is replaced by the output of `ew-online show NAME`.  An excerpt says what it keeps:

    <!-- table NAME
    rows: REGEX
    columns: 1 2 5
    -->

keeps the rows in which REGEX is found, and these columns; either line may be missing.  REGEX sees the line of text above a part of the
table, if there is one, and the row behind it; parts without a kept row are left out.  ALL_TABLES.md must hold every table in full."""

import argparse
import contextlib
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALL = "ALL_TABLES.md"
sys.path.insert(0, str(HERE.parent))
from expresswaves_online.cli import TABLES  # noqa: E402
from expresswaves_online.runner import group, read  # noqa: E402

MARKED = re.compile(r"(<!-- table ([\w-]+)(?:\nrows: ([^\n]*))?(?:\ncolumns: ([\d ]*))?\s-->\n).*?(<!-- end -->)", re.S)


def text(name):
    out, table = io.StringIO(), TABLES[name]
    with contextlib.redirect_stdout(out):
        table.show(group(table, read(table, HERE.parent / "results" / f"{name}.csv")))
    return out.getvalue().strip()


def excerpt(name, rows, columns):
    parts, above, kept, total = [], "", 0, 0
    for part in re.split(r"\n\s*\n", text(name)):
        if not part.startswith("|"):
            above = part
            continue
        head, line, *body = part.split("\n")
        found = [r for r in body if re.search(rows or "", f"{above} {r}")]
        kept, total = kept + len(found), total + len(body)
        if found:
            parts += [above] * bool(above) + ["\n".join([head, line, *found])]
        above = ""
    if columns:
        wanted = [int(c) for c in columns.split()]
        pick = lambda row: "|".join(["", *(row.split("|")[c] for c in wanted), ""])
        parts = ["\n".join(map(pick, p.split("\n"))) if p.startswith("|") else p for p in parts]
    if not 0 < kept <= total or kept == total and not columns:
        raise ValueError(f"{name}: the excerpt has {kept} of {total} rows")
    share = f"{kept} of {total} rows" if kept < total else "Some columns"
    return "\n\n".join(parts) + f"\n\n{share}; [all of `{name}`]({ALL}#{name})"


def filled(document):
    return MARKED.sub(lambda m: f"{m[1]}\n{excerpt(m[2], m[3], m[4]) if m[3] or m[4] else text(m[2])}\n\n{m[5]}", document)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="write nothing; fail if a document is out of date")
    check = parser.parse_args().check
    old = {p: p.read_text() for p in sorted(HERE.glob("*.md"))}
    missing = [t for t in TABLES if f"\n### {t}\n" not in old[HERE / ALL] or f"<!-- table {t} -->" not in old[HERE / ALL]]
    if missing:
        sys.exit(f"{ALL} lacks {missing}")
    stale = [p for p, s in old.items() if filled(s) != s]
    if check:
        sys.exit(f"out of date: {[p.name for p in stale]}" if stale else 0)
    for p in stale:
        p.write_text(filled(old[p]))
