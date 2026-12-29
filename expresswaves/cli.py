"""Command line: expresswaves plan | freshest | frontier | regions | check | build."""
import argparse
import json
import subprocess
import sys
from . import _native, bounds, checker
from .plan import freshest, frontier, frontier_table, plan
from .team import Team
from .timetable import Timetable


def _effort(s):
    if s in ("fast", "normal", "thorough"):
        return s
    try:
        return float(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"takes fast, normal, thorough or a number of seconds, not {s!r}") from None


def _several(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}{'es' if word.endswith('ch') else 's'}"


def _read(file):
    with open(file) as f:
        try:
            return json.load(f)
        except ValueError as err:                                      # also a file that is no text
            raise ValueError(f"{file} is not a JSON file ({err})") from None


def _load(a):
    """The team of the file, with the settings given on the command line put over those in the file."""
    d = _read(a.team)
    if a.late is not None:
        d["late"] = a.late
    if a.directions is not None:
        d["directions"] = a.directions
        for r in d["robots"]:
            r.pop("direction", None)
    return Team.from_dict(d)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="expresswaves", description="Timetables for robots on closed loops that exchange news only when they meet."
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="timetable for a target staleness or deviation")
    p.add_argument("team", help="team file (JSON, see docs/PLANNER.md)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--staleness", type=float, help="largest staleness, in the team's time unit")
    g.add_argument("--times-floor", type=float, help="largest staleness as a multiple of the least possible")
    g.add_argument("--times-consensus", type=float, help="largest staleness as a multiple of ideal max-consensus")
    g.add_argument("--deviation", type=float, help="largest team deviation")
    p.add_argument("--exact-rates", action="store_true", help="every robot keeps exactly its preferred long-run lap rate")
    p.add_argument("--judge", choices=("peak", "mean"), default="peak", help="staleness judged by its peak or its time mean")
    p.add_argument("--effort", type=_effort, default="normal", help="fast, normal, thorough or seconds of search")
    p.add_argument("--seed", type=int, default=0, help="of the random search")
    p.add_argument("--out", help="write the recommended timetable (.json or .csv)")

    q = sub.add_parser("freshest", help="directions and start offsets that make one common speed freshest")
    q.add_argument("team", help="team file (JSON)")
    q.add_argument("--judge", choices=("peak", "mean"), default="peak", help="staleness judged by its peak or its time mean")
    q.add_argument("--speed", type=float, help="lap rate of everybody; default: the fastest preferred one")
    q.add_argument("--effort", type=_effort, default="normal", help="fast, normal, thorough or seconds of search")
    q.add_argument("--out", help="write the timetable (.json or .csv)")

    f = sub.add_parser("frontier", help="deviation against staleness: waves, slowed common speed, proved least")
    f.add_argument("team", help="team file (JSON)")
    f.add_argument("--points", type=int, default=10, help="number of targets; default: 10")
    f.add_argument("--highest", type=float, help="last staleness as a multiple of the floor")
    f.add_argument("--judge", choices=("peak", "mean"), default="peak", help="staleness judged by its peak or its time mean")
    f.add_argument("--effort", type=_effort, default=2.0, help="fast, normal, thorough or seconds of search per point; default: 2")
    f.add_argument("--csv", help="write the table")

    r = sub.add_parser("regions", help="rendezvous regions found and the floors that follow")
    r.add_argument("team", help="team file (JSON)")
    r.add_argument("--out", help="write the convex patches (JSON)")

    c = sub.add_parser("check", help="replay a saved timetable from positions only")
    c.add_argument("team", help="team file (JSON)")
    c.add_argument("timetable", help="timetable saved as .json by plan or freshest")
    for x in (p, q, f, r):
        x.add_argument(
            "--late", type=float, help="every robot may be off schedule by so many laps, and all planned meetings still take place"
        )
        x.add_argument(
            "--directions",
            choices=("given", "free", "reversed"),
            help="which way the robots drive their loops: as given, or free for the planner to choose",
        )

    sub.add_parser("build", help="compile the C++ core")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        try:
            print(_native.build(verbose=True))
        except (RuntimeError, OSError, subprocess.CalledProcessError) as err:
            print(f"expresswaves: could not build the core: {err}", file=sys.stderr)
            return 2
        return 0
    try:
        team = Team.from_dict(_read(a.team)) if a.cmd == "check" else _load(a)
        if a.cmd == "freshest":
            best = freshest(team, a.judge, a.effort, a.speed)
            print(best)
            if a.out:
                best.timetable.save(a.out)
        elif a.cmd == "plan":
            if not a.exact_rates and all(v is None for v in (a.staleness, a.deviation, a.times_floor, a.times_consensus)):
                raise ValueError("give a target: --staleness, --deviation, --times-floor or --times-consensus")
            out = plan(team, staleness=a.staleness, deviation=a.deviation, times_floor=a.times_floor, times_consensus=a.times_consensus,
                       judge=a.judge, effort=a.effort, exact_rates=a.exact_rates, seed=a.seed)
            print(out)
            if a.out:
                if a.exact_rates:
                    print("note: lap counts change from period to period, so the file holds the first 50 periods", file=sys.stderr)
                out.timetable.save(a.out)
        elif a.cmd == "frontier":
            rows = frontier(team, a.points, a.judge, a.effort, a.highest)
            print(team)
            print(frontier_table(rows))
            if a.csv:
                with open(a.csv, "w") as h:
                    h.write("staleness,times_floor,slowed_common_speed,waves,proved_least,recommended\n")
                    h.writelines(
                        f"{q.staleness:.6g},{q.times_floor:.6g},{q.slowed:.6g},{q.waves:.6g},{q.bound:.6g},{q.plan.recommendation}\n"
                        for q in rows
                    )
        elif a.cmd == "regions":
            print(team)
            if team.margin:
                print(
                    f"plans use {100 * (1 - team.margin):.4g}% of the {'radio range' if team.robots else 'size of the patches'}; the patches counted here are for that, "
                    "floors and saved patches for the full one"
                )
            if not team.points:
                print(
                    f"timing margin planned with: late={team.late:g} laps; "
                    + ("largest" if not team.late else "still more")
                    + f" possible on this map: {team.largest_late():.4f}"
                )
            for k, text in enumerate(team.lap_rates(team.n)):
                print("  " * (k > 0) + ("" if k else "lap rates used, ") + text)
            for k in team.contacts:
                print(
                    f"  {team.names[k.i]} - {team.names[k.j]}: {_several(len(k.outer), 'component')}, {_several(len(k.patches), 'convex patch')}, "
                    f"{100 * k.coverage:.1f}% covered" + ("" if k.certified else " (path error estimated, not proved)")
                )
            low = bounds.floor(team)
            print(f"least peak staleness of any strategy {low.peak:.4g}, least mean {low.mean:.4g} {team.time_unit}   [{low.source}]")
            if a.out:
                with open(a.out, "w") as h:
                    json.dump(
                        [
                            dict(
                                robots=[k.i, k.j],
                                patches=[V.tolist() for V in (k.patches if k.full is None else k.full)],
                                outer=[V.tolist() for V in k.outer],
                            )
                            for k in team.contacts
                        ],
                        h,
                    )
        else:
            rep = checker.check(Timetable.from_dict(team, _read(a.timetable)))
            print(rep)
            return 0 if rep.ok else 1
    except KeyError as err:
        print(f"expresswaves: the file has no {err}; the layout is described in docs/PLANNER.md", file=sys.stderr)
        return 2
    except (TypeError, AttributeError, IndexError) as err:
        print(f"expresswaves: the file does not have the layout described in docs/PLANNER.md ({err})", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"expresswaves: {f'cannot open {err.filename}: ' if err.filename else ''}{err.strerror}", file=sys.stderr)
        return 2
    except ValueError as err:
        print(f"expresswaves: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
