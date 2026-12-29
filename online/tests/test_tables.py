"""The code still produces the saved full runs, and the standalone example works."""

import sys
from pathlib import Path

import pytest

from expresswaves_online import _native
from expresswaves_online.cli import TABLES
from expresswaves_online.runner import compare, compute, group, read

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "examples"))
same_arithmetic = pytest.mark.skipif("-march=x86-64-v3" not in _native.flags("protocol"), reason="other compiler flags: rounded differently")


@pytest.mark.parametrize("name", TABLES)
def test_saved_run_is_complete_and_prints(name, capsys):
    table = TABLES[name]
    rows = read(table, HERE / "results" / f"{name}.csv")
    assert [r[: len(table.keys) + 1] for r in rows] == [[*map(str, j.key), str(s)] for j in table.jobs(False) for s in j.seeds]
    table.show(group(table, rows))
    assert capsys.readouterr().out.count("\n") > 2


@same_arithmetic
@pytest.mark.parametrize("name", [n for n in TABLES if n not in ("faults", "launch-bit", "noise", "bad-starts", "versus-role")])
def test_quick_runs_equal_the_saved_rows(name):
    table = TABLES[name]
    compared, different = compare(table, compute(table, quick=True), read(table, HERE / "results" / f"{name}.csv"))
    assert compared and not different


def test_published_rule_loses_teams_and_the_repaired_one_does_not():
    from repaired_consensus import PublishedMaxConsensus, RepairedMaxConsensus, staleness_at_end
    from repaired_consensus_in_simulator import connected

    assert staleness_at_end(RepairedMaxConsensus, 0, halt_at=2000) < 100 < 600 < staleness_at_end(PublishedMaxConsensus, 0, halt_at=2000)
    teams = range(60)
    published, repaired = (sum(connected(Rule, s) for s in teams) for Rule in (PublishedMaxConsensus, RepairedMaxConsensus))
    saved = group(TABLES["connected"], read(TABLES["connected"], HERE / "results" / "connected.csv"))["max-consensus", "-"]
    assert published == ((saved["informed_at"] >= 0) & (saved["staleness_peak"] < 600))[:60].sum() and repaired >= 58
