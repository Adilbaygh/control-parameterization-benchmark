#!/usr/bin/env python3
"""Run this package.  One entry point, the same on every operating system.

    python main.py                 the checks, about a minute
    python main.py verify          the same, written out
    python main.py reproduce       recompute everything, 20-30 minutes
    python main.py reproduce -y    the same, without the question

    python main.py env             what interpreter and libraries are in use
    python main.py experiments     only run_experiments.py
    python main.py figures         only make_figures.py
    python main.py tables          rebuild tables.md from results/
    python main.py breakpoints     what the breakpoint splitting is worth

`verify` checks the package against the result files it ships with and
recomputes nothing:

    1  environment   this interpreter against the one that wrote results/
    2  unit tests    the parameterizations, the transcription and the
                     analytic solutions
    3  equations     the 27 equations of EQUATIONS.md against the code
    4  numbers       every number the paper quotes, against results/
    5  tables        tables.md rebuilt from results/ and compared

`reproduce` runs the experiments and the figures again, puts that run in
`rerun/`, restores the published `results/` and `figures/` so the repository
is left exactly as it was, compares the two value by value, and then runs the
checks.  Only the wall-clock columns, the trajectory-error norms and the
iteration counts are expected to differ on another machine; `diff_results.py`
says so in one line.

Exit code is 0 when every step passes and 1 otherwise, so this file can be
used in a continuous-integration job as it stands.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CODE = ROOT / "code"
RERUN = ROOT / "rerun"
KEEP = ROOT / ".rerun_published"
RULE = "-" * 74


def run(title: str, args: list[str], cwd: Path | None = None) -> int:
    """Run one step, streaming its output, and return its exit code."""
    print()
    print(RULE)
    print(f"  {title}")
    print(RULE)
    sys.stdout.flush()
    started = time.monotonic()
    rc = subprocess.call([sys.executable, "-X", "utf8", "-B", *map(str, args)],
                         cwd=str(cwd or ROOT))
    seconds = time.monotonic() - started
    print(f"  -> {'PASS' if rc == 0 else f'FAIL (exit {rc})'}   {seconds:.1f} s")
    return rc


def verify() -> int:
    steps = [
        ("1/5  environment", [CODE / "check_environment.py"], None),
        ("2/5  unit tests", ["-m", "pytest", "-q"], CODE),
        ("3/5  27 equations against the code", [CODE / "check_formulas.py"], None),
        ("4/5  quoted numbers against results/",
         [CODE / "check_manuscript_numbers.py"], None),
        ("5/5  tables rebuilt from results/",
         [CODE / "check_tables_unchanged.py"], None),
    ]
    report = []
    for title, args, cwd in steps:
        report.append((title, run(title, args, cwd)))

    print()
    print("=" * 74)
    for title, rc in report:
        print(f"  {'PASS' if rc == 0 else 'FAIL'}  {title}")
    print()
    failed = [t for t, rc in report if rc]
    if failed:
        print(f"{len(failed)} step(s) failed; see the messages above.")
        return 1
    print("All checks passed: the code, the results and the published numbers "
          "agree.")
    return 0


def reproduce(assume_yes: bool) -> int:
    if not assume_yes:
        print()
        print("This recomputes every result in the package (20-30 minutes).")
        print("Your repository is left unchanged; the new run goes into rerun/.")
        try:
            answer = input("Continue? (y/yes) ").strip().lower()
        except EOFError:
            answer = ""
        if not answer.startswith("y"):
            print("Cancelled.")
            return 0

    for d in (RERUN, KEEP):
        shutil.rmtree(d, ignore_errors=True)
    KEEP.mkdir()
    shutil.copytree(ROOT / "results", KEEP / "results")
    shutil.copytree(ROOT / "figures", KEEP / "figures")

    def restore():
        for name in ("results", "figures"):
            live = ROOT / name
            if (KEEP / name).is_dir():
                shutil.rmtree(live, ignore_errors=True)
                shutil.move(str(KEEP / name), str(live))
        shutil.rmtree(KEEP, ignore_errors=True)

    try:
        rc = run("1/4  run_experiments.py   (self-tests, then every experiment)",
                 ["run_experiments.py"], CODE)
        if rc:
            return 1
        rc = run("2/4  make_figures.py", ["make_figures.py"], CODE)
        if rc:
            return 1
        rc = run("2b/4  breakpoint_study.py   (what the step grid is worth)",
                 ["breakpoint_study.py"], CODE)
        if rc:
            return 1
        RERUN.mkdir()
        shutil.move(str(ROOT / "results"), str(RERUN / "results"))
        shutil.move(str(ROOT / "figures"), str(RERUN / "figures"))
    finally:
        restore()

    diff_rc = run("3/4  diff_results.py   (published run vs this run)",
                  [CODE / "diff_results.py", ROOT / "results",
                   RERUN / "results"])
    print()
    print(RULE)
    print("  4/4  the checks, against the published results")
    print(RULE)
    verify_rc = verify()

    print()
    print("=" * 74)
    print(f"The new run is in {RERUN.name}/; results/ and figures/ are the "
          "published ones.")
    if diff_rc == 0 and verify_rc == 0:
        print("Reproduced: nothing the paper relies on moved on this machine.")
        return 0
    if diff_rc:
        print("Some values moved; the list is above. Wall-clock columns always")
        print("differ, and on another machine the trajectory-error norms and the")
        print("iteration counts move by percent - the paper does not quote them")
        print("to that precision. Anything else we would like to hear about:")
        print("please open an issue with the output of python main.py env.")
    if verify_rc:
        print("A check failed; see the messages above.")
    return 1


def main() -> int:
    args = sys.argv[1:]
    command = args[0] if args and not args[0].startswith("-") else "verify"
    rest = args[1:] if args and not args[0].startswith("-") else args

    if command in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if command == "verify":
        return verify()
    if command == "reproduce":
        return reproduce("-y" in rest or "--yes" in rest)
    if command == "env":
        return run("environment", [CODE / "check_environment.py"])
    if command == "experiments":
        return run("run_experiments.py", ["run_experiments.py"], CODE)
    if command == "figures":
        return run("make_figures.py", ["make_figures.py"], CODE)
    if command == "tables":
        return run("tables", [CODE / "check_tables_unchanged.py"])
    if command == "breakpoints":
        return run("breakpoint_study.py", ["breakpoint_study.py"], CODE)
    print(f"unknown command: {command}\n")
    print(__doc__)
    return 2


if __name__ == "__main__":
    print()
    print(f"Control parameterization benchmark   {ROOT}")
    print(f"Python : {sys.executable}")
    sys.exit(main())
