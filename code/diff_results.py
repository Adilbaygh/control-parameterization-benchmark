"""Compare two result folders number by number.  Writes nothing.

    python diff_results.py OLD NEW
    python diff_results.py results_as_published results

Use it after `run_experiments.py` has been re-run: it says whether anything
the paper quotes has moved, and by how much.

Same machine, same libraries, or another machine?
-------------------------------------------------
Both folders carry an `environment.json`, so this script can tell the two
cases apart and says which one it is using.

*Same interpreter and libraries.*  The package is deterministic, so every
value must agree to 1e-9 relative.  Anything else is a real change.

*Different interpreter or libraries.*  Two groups of columns behave
differently, and the paper says so:

  - the quantities the paper quotes - cost, horizon, switch time, the errors
    against them, the attained rate and its violation - agree to about ten
    significant digits, so they are still compared, at 1e-5 relative;
  - the trajectory-error norms and the iteration counts are not quoted in
    the paper beyond one or two significant figures, and for good reason:
    the cost is quadratic in the solution near an optimum, so a cost that
    matches in the eleventh digit pins the solution itself down only to
    about 1e-6, and these columns then differ by whole percent between
    machines.  They are listed but do not fail the run unless they move by
    more than 25 %.

Wall-clock columns belong to the machine that produced them and are listed
separately in both cases.

Exit code
---------
0  every compared value agrees to the tolerance in force
1  something moved, or a file or column is missing on one side
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

RTOL_SAME = 1e-9      # same interpreter and libraries: the package is exact
RTOL_CROSS = 1e-5     # another machine: the quantities the paper quotes
ATOL = 1e-9           # at the solver's floor a difference this small is noise
DIAG_RTOL = 0.25      # the sensitive columns, across machines

TIME_COLS = {"seconds", "seconds_median", "seconds_min", "seconds_max", "wall"}

# Not quoted in the paper beyond one or two significant figures; see above.
DIAGNOSTIC = {"err_u_L2", "err_u_Linf", "err_x_L2", "err_x_Linf",
              "max_abs_u", "nit", "nfev"}

# Every column that distinguishes one configuration from another has to be in
# the key.  The tolerance sweep repeats the same (problem, scheme, M) at three
# tolerances and two step counts, so without ftol and n_steps its twelve rows
# collapse to two and ten of them are never compared at all.
KEY_COLS = ("problem", "scheme", "M", "Q", "ftol", "n_steps", "parity")

problems: list[str] = []
sensitive: list[str] = []
timing: list[str] = []
checked = 0


def key_of(row):
    return tuple(row.get(k, "") for k in KEY_COLS)


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def environment(folder: Path):
    p = folder / "environment.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    return tuple(d.get(k) for k in ("python", "numpy", "scipy"))


def agrees(x, y, rtol):
    d = abs(x - y)
    if d <= ATOL:
        return True, d / max(abs(x), abs(y)) if max(abs(x), abs(y)) else 0.0
    m = max(abs(x), abs(y))
    rel = d / m if m else d
    return rel <= rtol, rel


def read_csv(path):
    """Rows keyed by KEY_COLS, with the header, and refusing a repeated key.

    A duplicate key would otherwise overwrite the earlier row and hide
    whatever changed in it, which is how a comparator reports success over a
    file it never fully read.
    """
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = list(reader.fieldnames or [])
        rows, dups = {}, []
        for r in reader:
            k = key_of(r)
            if k in rows:
                dups.append(k)
            rows[k] = r
    return header, rows, dups


def compare_csv(old: Path, new: Path, rtol, cross):
    global checked
    head_a, a, dup_a = read_csv(old)
    head_b, b, dup_b = read_csv(new)
    for where, dups in ((old, dup_a), (new, dup_b)):
        for k in sorted(set(dups)):
            problems.append(f"{where.name}: the key {k} appears more than once, "
                            f"so one of its rows was never compared")
    gone = [c for c in head_a if c not in head_b]
    added = [c for c in head_b if c not in head_a]
    if gone:
        problems.append(f"{new.name}: column(s) {', '.join(gone)} disappeared")
    if added:
        problems.append(f"{new.name}: column(s) {', '.join(added)} are new")
    for k in sorted(set(a) - set(b)):
        problems.append(f"{new.name}: row {k} disappeared")
    for k in sorted(set(b) - set(a)):
        problems.append(f"{new.name}: row {k} is new")
    for k in sorted(set(a) & set(b)):
        for col in a[k]:
            if col in KEY_COLS or col not in b[k]:
                continue
            x, y = num(a[k][col]), num(b[k][col])
            if x is None or y is None:
                if a[k][col] != b[k][col]:
                    problems.append(f"{new.name} {k} {col}: "
                                    f"{a[k][col]!r} -> {b[k][col]!r}")
                continue
            if col in TIME_COLS:
                ok, rel = agrees(x, y, 0.0)
                if not ok:
                    timing.append(f"{new.name} {k} {col}: {x!r} -> {y!r}")
                continue
            soft = cross and col in DIAGNOSTIC
            checked += 1
            ok, rel = agrees(x, y, DIAG_RTOL if soft else rtol)
            line = f"{new.name} {k} {col}: {x!r} -> {y!r}  (rel {rel:.1e})"
            if not ok:
                problems.append(line)
            elif soft and rel > rtol:
                sensitive.append(line)


def walk_json(path, a, b, rtol, trail=""):
    global checked
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                problems.append(f"{path}: key {trail}/{k} on one side only")
            else:
                walk_json(path, a[k], b[k], rtol, f"{trail}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            problems.append(f"{path}: list {trail} has {len(a)} vs {len(b)} items")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                walk_json(path, x, y, rtol, f"{trail}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) \
            and not isinstance(a, bool):
        if any(t in trail for t in ("second", "wall", "timestamp")):
            if a != b:
                timing.append(f"{path} {trail}: {a!r} -> {b!r}")
            return
        checked += 1
        ok, rel = agrees(float(a), float(b), rtol)
        if not ok:
            problems.append(f"{path} {trail}: {a!r} -> {b!r}  (rel {rel:.1e})")
    elif a != b:
        if any(t in trail for t in ("timestamp", "platform", "processor",
                                    "python", "numpy", "scipy", "machine")):
            timing.append(f"{path} {trail}: {a!r} -> {b!r}")
        else:
            problems.append(f"{path} {trail}: {a!r} -> {b!r}")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    old, new = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    for d in (old, new):
        if not d.is_dir():
            raise SystemExit(f"not a folder: {d}")

    ea, eb = environment(old), environment(new)
    cross = not (ea and eb and ea == eb)
    rtol = RTOL_CROSS if cross else RTOL_SAME
    if cross:
        print("  different interpreter or libraries"
              + (f": {ea} -> {eb}" if ea and eb else ""))
        print(f"  quoted quantities compared at {rtol:g} relative; the "
              f"trajectory-error norms and")
        print(f"  the iteration counts are listed but allowed to move by "
              f"up to {DIAG_RTOL:.0%}")
    else:
        print(f"  same interpreter and libraries {ea}")
        print(f"  every value compared at {rtol:g} relative")
    print()

    names = sorted({p.name for p in old.glob("*.csv")}
                   | {p.name for p in new.glob("*.csv")})
    for n in names:
        if not (old / n).exists() or not (new / n).exists():
            problems.append(f"{n} exists on one side only")
            continue
        compare_csv(old / n, new / n, rtol, cross)

    # a JSON file present on one side only is a difference, not something to
    # skip quietly: the intersection used to hide exactly that
    jsons = sorted({p.name for p in old.glob("*.json")}
                   | {p.name for p in new.glob("*.json")})
    for n in jsons:
        if not (old / n).exists() or not (new / n).exists():
            problems.append(f"{n} exists on one side only")
            continue
        walk_json(n, json.loads((old / n).read_text(encoding="utf-8")),
                  json.loads((new / n).read_text(encoding="utf-8")), rtol)

    print(f"  {checked} values compared")
    if timing:
        print(f"  {len(timing)} timing / environment field(s) differ, as expected")
    if sensitive:
        print(f"  {len(sensitive)} derived value(s) differ by more than "
              f"{rtol:g} but less than {DIAG_RTOL:.0%};")
        print("  these are the trajectory-error norms and the iteration counts, "
              "which the")
        print("  paper does not quote to that precision:")
        for s in sensitive[:6]:
            print(f"      {s}")
        if len(sensitive) > 6:
            print(f"      ... and {len(sensitive) - 6} more")
    print()
    if problems:
        print(f"  {len(problems)} value(s) MOVED:")
        for p in problems[:40]:
            print(f"      {p}")
        if len(problems) > 40:
            print(f"      ... and {len(problems) - 40} more")
        print()
        print("  the paper quotes these files, so re-run "
              "check_manuscript_numbers.py before")
        print("  relying on any of them.")
        sys.exit(1)
    print("  nothing the paper relies on has moved")


if __name__ == "__main__":
    main()
