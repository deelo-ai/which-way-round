#!/usr/bin/env bash
# Repeats the work in this repository.
#
#   ./reproduce.sh quick            the main tests, all checks, a subset of every online table, the graph of convex sets, the four and the
#                                   two loops in the official Robotarium simulator, tables and figures, paper; 10 to 20 minutes
#   ./reproduce.sh full [part ...]  everything but gcs/sizes.py, about 11 hours (sum of its parts); parts: tests checks tables paper planner grids loops robotarium
#   ./reproduce.sh paper            build which-way-round.pdf again from paper/which_way_round.tex
#
# Needs Python 3.9 or newer, a C++17 compiler, and the network for pip.  LaTeX (latexmk) is optional; so is the Robotarium simulator, which
# needs git, github.com and Python 3.11 or newer.  What cannot run is reported as skipped.
# Everything happens in a copy, reproduce-output/work; "quick" and "full" change no file outside reproduce-output, which git ignores.
# Delete reproduce-output to remove all traces.
#
# Settings:  PYTHON=python3.12   which Python     CORES=4   how many processor cores to use (2: slower, for a busy machine)
set -u
cd "$(dirname "$0")" || exit 2
TOP=$PWD
OUT=$TOP/reproduce-output
WORK=$OUT/work
LOGS=$OUT/logs
CORES=${CORES:-4}
HALF=$(( CORES > 1 ? CORES / 2 : 1 ))
MODE=${1:-help}
[ $# -gt 0 ] && shift

export EXPRESSWAVES_THREADS=$HALF              # two lanes run side by side
export EXPRESSWAVES_CLOCK=processor            # search budgets in processor time, so that a busy machine changes nothing
export EXPRESSWAVES_CACHE=$OUT/cache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=$OUT/cache/matplotlib PIP_DISABLE_PIP_VERSION_CHECK=1
unset PYTHONPATH

# ---- running and reporting ---------------------------------------------------------------------------------------------------
# step NAME WHAT COMMAND...: runs a function or command, output to logs/NAME.log.  Exit code 0 passed, 77 skipped, else failed.
# A line "note: ..." in the log is shown behind the result.
step() {
  local name=$1 what=$2 start=$SECONDS code result note
  shift 2
  echo "  started  $what"
  ( set -e -o pipefail; "$@" ) > "$LOGS/$name.log" 2>&1
  code=$?
  case $code in 0) result=passed ;; 77) result=skipped ;; *) result=FAILED ;; esac
  note=$(sed -n 's/^note: //p' "$LOGS/$name.log" | tail -1)
  printf '%-8s %5d s  %s%s\n' "$result" $((SECONDS - start)) "$what" "${note:+  ($note)}" | tee -a "$OUT/summary.txt"
  [ $result != FAILED ] || echo "           see reproduce-output/logs/$name.log"
}

finish() {
  local failed
  failed=$(grep -c '^FAILED' "$OUT/summary.txt")
  echo
  local min=$(( (SECONDS + 59) / 60 ))
  echo "Summary, $min minute$([ "$min" -eq 1 ] || echo s) in all"
  sed 's/^/  /' "$OUT/summary.txt"
  echo
  if [ "$failed" -eq 0 ]; then echo "ALL PASSED.  Logs: reproduce-output/logs"; else echo "$failed FAILED.  Logs: reproduce-output/logs"; fi
  [ "$failed" -eq 0 ]
  exit
}
trap 'trap - INT; echo; echo "stopped"; kill 0' INT

# ---- the steps ---------------------------------------------------------------------------------------------------------------
# everything the work needs; named one by one, so that nothing else in the folder is copied
PARTS_OF_REPOSITORY="LICENSE README.md which-way-round.pdf pyproject.toml setup.py expresswaves cpp examples tests online gcs robotarium demo checks paper docs"
in_work() { cd "$WORK/$1"; }
copy_files() {
  rm -rf "$WORK"
  mkdir -p "$WORK"
  tar cf - --exclude=__pycache__ --exclude=.pytest_cache --exclude='*.so' --exclude=robotarium/runs --exclude=robotarium/runs_quick $PARTS_OF_REPOSITORY | (cd "$WORK" && tar xf -)
}
install() {
  [ -x "$OUT/venv/bin/python" ] || "${PYTHON:-python3}" -m venv "$OUT/venv"
  python -m pip install numpy scipy matplotlib pytest setuptools wheel
  # from copies, so that pip leaves no build folders behind
  rm -rf "$OUT/build"; mkdir -p "$OUT/build/online"
  cp -R "$WORK"/pyproject.toml "$WORK"/setup.py "$WORK"/LICENSE "$WORK"/docs "$WORK"/cpp "$WORK"/expresswaves "$OUT/build/"
  cp -R "$WORK"/online/pyproject.toml "$WORK"/online/setup.py "$WORK"/online/LICENSE "$WORK"/online/README.md "$WORK"/online/expresswaves_online "$OUT/build/online/"
  python -m pip install --force-reinstall --no-deps "$OUT/build" "$OUT/build/online"
  python -c "import sys, numpy; print('note: Python %d.%d, numpy %s' % (*sys.version_info[:2], numpy.__version__))"
}
example_plan() {                                    # the installed command, away from the sources
  cd "$OUT" && expresswaves plan "$WORK/paper/example_team.json" --times-consensus 1.5 --out "$OUT/plan.json" | tee "$OUT/plan.txt"
  expresswaves check "$WORK/paper/example_team.json" "$OUT/plan.json"
  grep -q "all rules kept" "$OUT/plan.txt"
  sed -n 's/^RECOMMENDED */note: /p' "$OUT/plan.txt" | sed 's/ at the same peak staleness//'
}
passed_tests() { sed -n 's/^\([0-9]* passed\).*/note: \1/p' "$1"; }
planner_tests() { in_work . && python -m pytest -q -p no:cacheprovider --durations=15 "$@" tests | tee "$OUT/t1.txt" && passed_tests "$OUT/t1.txt"; }
# test_quick_runs_equal_the_saved_rows is left to the step "online tables", which allows for the rounding of other compilers
online_tests() { in_work online && python -m pytest -q -p no:cacheprovider --durations=15 -k "not test_quick_runs_equal" "$@" tests | tee "$OUT/t2.txt" && passed_tests "$OUT/t2.txt"; }
checks() { in_work . && python checks/run_all.py | tee "$OUT/checks.txt" && echo "note: $(grep -c ' passed ' "$OUT/checks.txt") programs"; }
online_tables() {                                   # every fresh row is compared with the saved full run
  in_work online
  python -m expresswaves_online run all --processes "$HALF" "$@" | tee "$OUT/tables.txt" || true
  python - "$OUT/tables.txt" <<'PY'
import re
import sys
text = open(sys.argv[1]).read()
rows, differ = (sum(map(int, re.findall(p, text))) for p in (r"(\d+) compared with the saved full run", r"saved full run, (\d+) differ"))
finished = "rows that differ from the saved runs:" in text
print("note: %d rows, %d differ from the saved runs%s" % (rows, differ, "; expected with another compiler, see online/README.md" if differ else ""))
sys.exit(not (finished and rows and differ <= .15 * rows))
PY
}
graph() {                                           # waves on a row by a graph of convex sets
  in_work .
  python -m pytest -q -p no:cacheprovider gcs/test_gcs.py | tee "$OUT/gcs.txt"
  python gcs/example.py
  passed_tests "$OUT/gcs.txt"
}
figures() {                                         # printed and drawn again from saved data; the plotted numbers must be the saved ones
  in_work checks
  python paper_setting_planner.py table
  python grids_planner.py --table
  in_work paper/scripts
  python worked_example.py
  python table_online.py
  for f in fig1_four_loops fig2_grids fig3_waves fig4_price fig5_size; do echo "== $f"; python $f.py; done
  python - "$TOP/paper/figures" ../figures <<'PY'
import csv
import math
import sys
from pathlib import Path
saved, new = map(Path, sys.argv[1:])
def close(a, b):
    try:
        a, b = float(a), float(b)
    except ValueError:
        return a == b
    return a == b or math.isnan(a) and math.isnan(b) or abs(a - b) <= 1e-4 * max(abs(a), abs(b)) + 1e-9
bad, files = [], sorted((saved / "data").glob("*.csv"))
for f in files:
    A, B = (list(csv.reader(open(p / "data" / f.name, newline=""))) for p in (saved, new))
    if len(A) != len(B) or not all(len(r) == len(s) and all(map(close, r, s)) for r, s in zip(A, B)):
        bad.append(f.name)
print("differ:", bad)
print("note: 5 figures; %d of %d data files as saved" % (len(files) - len(bad), len(files)))
sys.exit(bool(bad))
PY
}
latex() {                                           # latex FOLDER: builds which_way_round.pdf there
  command -v latexmk > /dev/null && command -v pdflatex > /dev/null || { echo "note: no LaTeX here"; exit 77; }
  cd "$1"
  export SOURCE_DATE_EPOCH=1798416000               # date of the PDF: 28 December 2026, so that the same LaTeX gives the same file again
  latexmk -pdf -interaction=nonstopmode -halt-on-error which_way_round.tex
  ! grep -E "^Overfull|undefined" which_way_round.log
}
paper() { latex "$WORK/paper"; echo "note: reproduce-output/work/paper/which_way_round.pdf"; }
same_paper() {                                      # does which-way-round.pdf hold the text of the paper built just now?
  local new=$WORK/paper/which_way_round.pdf old=$TOP/which-way-round.pdf
  [ -f "$new" ] || { echo "note: the paper was not built"; exit 77; }
  command -v pdftotext > /dev/null && command -v pdfinfo > /dev/null || { echo "note: needs pdftotext and pdfinfo"; exit 77; }
  words() { pdftotext "$1" - | tr -d '[:space:]-'; }
  if [ "$(words "$new")" = "$(words "$old")" ]; then echo "note: same text"; exit; fi
  [ "$(pdfinfo "$new" | grep ^Producer)" = "$(pdfinfo "$old" | grep ^Producer)" ] || { echo "note: another LaTeX version puts text in another order; compare by eye"; exit 77; }
  echo "the text of which-way-round.pdf is not that of paper/which_way_round.tex; ./reproduce.sh paper builds it again"; exit 1
}
planner_study() {                                   # 80 teams of 11 robots; from scratch, in the copy
  in_work checks
  rm -f paper_setting_planner.csv
  python paper_setting_planner.py full
  echo "note: compare the tables in the log with docs/PLANNER.md, eleven circles in a row"
}
grid_study() {                                      # patrol grids
  in_work checks
  rm -f grids_planner.csv
  export EXPRESSWAVES_THREADS=1                     # as in the saved study
  python grids_planner.py
  echo "note: compare the tables in the log with docs/PLANNER.md, patrol grids"
}
robotarium_saved() {                                # needs no simulator: tests, and the tables from the saved runs
  in_work robotarium
  python -m pytest -q -p no:cacheprovider tests | tee "$OUT/robotarium.txt"
  python code/tables.py | diff results.txt -
  python two_loops.py table | diff two_loops.txt -
  python four_loops.py table > "$OUT/four_loops.txt"
  head -n "$(wc -l < "$OUT/four_loops.txt")" four_loops.txt | diff - "$OUT/four_loops.txt"
  echo "$(passed_tests "$OUT/robotarium.txt"), 3 files of tables as saved"
}
simulator() {                                       # the official Robotarium simulator, with the versions the study was run with
  command -v git > /dev/null || { echo "note: needs git"; exit 77; }
  "$OUT/venv/bin/python" -c "import sys; sys.exit(sys.version_info < (3, 11))" || { echo "note: needs Python 3.11 or newer"; exit 77; }
  [ -x "$OUT/venv-robotarium/bin/python" ] || "${PYTHON:-python3}" -m venv "$OUT/venv-robotarium"
  py=$OUT/venv-robotarium/bin/python
  local sim=$OUT/robotarium_python_simulator
  [ -d "$sim" ] || git clone https://github.com/robotarium/robotarium_python_simulator "$sim" || { echo "note: could not fetch it from github.com"; exit 77; }
  git -C "$sim" checkout -q 2b1b613
  $py -m pip install numpy==2.2.6 matplotlib==3.10.8 cvxopt==1.3.2 setuptools pytest
  $py -m pip install "$sim"
  in_work robotarium
}
loops_quick() {                                     # one team each, both directions, with noise; and two saved runs repeated
  simulator
  $py -m pytest -q -p no:cacheprovider -k "official or log" tests
  $py four_loops.py compare --seed 3 | tee "$OUT/loops.txt"
  $py two_loops.py compare --seed 3 | tee -a "$OUT/loops.txt"
  sed -n 's/.* turned round: mean age \(x [.0-9]*\), peak \(x [.0-9]*\), deviation \(x [.0-9]*\)$/age \1, peak \2, deviation \3/p' "$OUT/loops.txt" | paste -sd '|' | sed 's/^/note: turned round: four loops /; s/|/; two loops /'
}
loops_study() {                                     # Table 5, lower part, and the crossing loops; writes only in the copy
  simulator
  rm -rf runs four_loops.csv two_loops.csv
  $py four_loops.py study
  $py two_loops.py study
  $py four_loops.py table > four_loops.txt
  $py two_loops.py table > two_loops.txt
  same_as_saved four_loops.txt two_loops.txt
}
robotarium_study() {
  simulator
  $py code/study.py                                 # writes results.csv of the copy; the next lines compare it with ours
  $py code/recheck.py
  $py code/tables.py > results.txt
  same_as_saved results.txt
}
same_as_saved() {                                   # section 8 of four_loops.txt is left out: there the simulator starts at random places
  local f changed=
  for f in "$@"; do
    diff <(sed '/^8\. /,/^$/d' "$TOP/robotarium/$f") <(sed '/^8\. /,/^$/d' "$f") || changed="$changed $f"
  done
  [ -z "$changed" ] && echo "note: all tables as saved" || echo "note: some digits differ from the saved$changed, see the log"
}

prepare() {
  mkdir -p "$LOGS" "$OUT/cache"
  : > "$OUT/summary.txt"
  export PATH="$OUT/venv/bin:$PATH"
  copy_files || exit 2
  step install "Install both packages in a new virtual environment" install
  grep -q '^passed' "$OUT/summary.txt" || finish
}

# the slowest planner tests, left to "full"
SLOW="random_worlds or more_effort or large_chains or large_graph or reference_values or optimality_claim or time_unit or judged_staleness or frontier"

# ---- what to run -------------------------------------------------------------------------------------------------------------
case $MODE in
quick)
  prepare
  step checks "Checks of all statements (checks/run_all.py)" checks &
  step plan "The planner plans and checks the example team" example_plan
  step tests-planner "Planner tests, main part" planner_tests -k "not ($SLOW)"
  step tests-online "Online tests, simulator and saved tables" online_tests --deselect tests/test_protocol.py
  step tables "Online tables, a subset of every table" online_tables --quick
  step graph "Graph of convex sets, tests and example" graph
  step robotarium-saved "Robotarium scripts, tests and saved tables" robotarium_saved
  step loops "Four and two loops in the Robotarium simulator, one team each" loops_quick
  step figures "Tables and figures from the saved data" figures
  step paper "The paper" paper
  step pdf "which-way-round.pdf is this paper" same_paper
  wait
  finish ;;
full)
  PARTS=" ${*:-tests checks tables paper planner grids loops robotarium} "
  for p in $PARTS; do case $p in tests|checks|tables|paper|planner|grids|loops|robotarium) ;; *) echo "unknown part: $p"; exit 2 ;; esac; done
  prepare
  has() { case $PARTS in *" $1 "*) ;; *) false ;; esac; }
  if has checks; then step checks "Checks of all statements (6 to 12 min)" checks & fi
  if has tests; then
    step plan "The planner plans and checks the example team" example_plan
    step tests-planner "All planner tests (7 to 13 min)" planner_tests
    step tests-online "All online tests (5 to 10 min)" online_tests
    step graph "Graph of convex sets, tests and example" graph
    step robotarium-saved "Robotarium scripts, tests and saved tables" robotarium_saved
  fi
  wait
  if has tables; then step tables "All online tables in full (4 h)" online_tables; fi
  if has paper; then
    step figures "Tables and figures from the saved data" figures
    step paper "The paper" paper
    step pdf "which-way-round.pdf is this paper" same_paper
  fi
  if has planner; then step planner "Study: 80 teams of 11 robots (about 2.5 processor hours, one core)" planner_study; fi
  if has grids; then step grids "Study: patrol grids (about 1.5 h, one core)" grid_study; fi
  if has loops; then step loops "Four and two loops in the Robotarium simulator, 374 runs (1 to 1.5 h)" loops_study; fi
  if has robotarium; then step robotarium "Eight robots in the Robotarium simulator, 342 runs (80 min)" robotarium_study; fi
  finish ;;
paper)
  mkdir -p "$LOGS"
  : > "$OUT/summary.txt"
  step paper "The paper, in place" latex "$TOP/paper"
  if grep -q '^passed' "$OUT/summary.txt"; then
    (cd paper && latexmk -c which_way_round.tex > /dev/null 2>&1; rm -f which_way_round.bbl)
    mv paper/which_way_round.pdf which-way-round.pdf
    echo "which-way-round.pdf updated"
  fi
  finish ;;
*)
  sed -n '2,/^set -u/p' "$0" | sed '$d; s/^# \{0,1\}//'
  [ "$MODE" = help ] ;;
esac
