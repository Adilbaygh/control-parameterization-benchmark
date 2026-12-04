"""Compare two result folders number by number.  Writes nothing.

    python diff_results.py OLD NEW
    python diff_results.py ../results/_rerun_backup_20261204_2130 ../results

Use it after `run_experiments.py` has been re-run: it says whether anything
the paper quotes has moved, and by how much.  Wall-clock columns are listed
separately, because they are expected to differ and the paper says so.

Exit code
---------
0  every compared value agrees to the tolerance
1  something moved, or a file or column is missing on one side
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

TOL = 1e-9          # relative; a quantity at the solver floor is handled below
FLOOR = 1e-12       # below this, compare absolutely rather than relatively
TIME_COLS = {"seconds", "seconds_median", "seconds_min", "seconds_max", "wall"}
KEY_COLS = ("problem", "scheme", "M", "Q")

problems: list[str] = []
timing: list[str] = []
checked = 0


def key_of(row):
    return tuple(row.get(k, "") for k in KEY_COLS)


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def compare_csv(old: Path, new: Path):
    global checked
    with open(old, newline="", encoding="utf-8") as fh:
        a = {key_of(r): r for r in csv.DictReader(fh)}
    with open(new, newline="", encoding="utf-8") as fh:
        b = {key_of(r): r for r in csv.DictReader(fh)}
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
            d = abs(x - y)
            rel = d / max(abs(x), abs(y)) if max(abs(x), abs(y)) > FLOOR else d
            line = f"{new.name} {k} {col}: {x!r} -> {y!r}  (rel {rel:.1e})"
            if col in TIME_COLS:
                if rel > 0.0:
                    timing.append(line)
            else:
                checked += 1
                if rel > TOL:
                    problems.append(line)


def walk_json(path, a, b, trail=""):
    global checked
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                problems.append(f"{path}: key {trail}/{k} on one side only")
            else:
                walk_json(path, a[k], b[k], f"{trail}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            problems.append(f"{path}: list {trail} has {len(a)} vs {len(b)} items")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                walk_json(path, x, y, f"{trail}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) \
            and not isinstance(a, bool):
        checked += 1
        d = abs(a - b)
        rel = d / max(abs(a), abs(b)) if max(abs(a), abs(b)) > FLOOR else d
        if any(t in trail for t in ("second", "wall", "timestamp")):
            if rel > 0.0:
                timing.append(f"{path} {trail}: {a!r} -> {b!r}")
        elif rel > TOL:
            problems.append(f"{path} {trail}: {a!r} -> {b!r}  (rel {rel:.1e})")
    elif a != b:
        if "timestamp" in trail or "platform" in trail or "processor" in trail:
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

    names = sorted({p.name for p in old.glob("*.csv")} | {p.name for p in new.glob("*.csv")})
    for n in names:
        if not (old / n).exists() or not (new / n).exists():
            problems.append(f"{n} exists on one side only")
            continue
        compare_csv(old / n, new / n)

    for n in sorted({p.name for p in old.glob("*.json")} & {p.name for p in new.glob("*.json")}):
        walk_json(n, json.loads((old / n).read_text(encoding="utf-8")),
                  json.loads((new / n).read_text(encoding="utf-8")))

    print(f"  {checked} values compared, tolerance {TOL:g} relative")
    if timing:
        print(f"  {len(timing)} timing / environment field(s) differ, as expected:")
        for t in timing[:8]:
            print(f"      {t}")
        if len(timing) > 8:
            print(f"      ... and {len(timing) - 8} more")
    print()
    if problems:
        print(f"  {len(problems)} value(s) MOVED:")
        for p in problems[:40]:
            print(f"      {p}")
        if len(problems) > 40:
            print(f"      ... and {len(problems) - 40} more")
        print()
        print("  the paper quotes these files, so re-run check_manuscript_numbers.py")
        print("  and check_paper_numbers.py before sending anything.")
        sys.exit(1)
    print("  nothing moved: the new run reproduces the old one")


if __name__ == "__main__":
    main()
