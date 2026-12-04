"""Rebuild the four tables from ../results and check that nothing moved.

    python check_tables_unchanged.py

`build_tables.py` writes `../manuscript/tables.md` from the result files, and
`check_paper_numbers.py` proves that the paper's cells are that file's cells.
This script closes the remaining link: it runs the builder and compares the
file with what was there before, so a result that has shifted since the
tables were last written shows up as a diff instead of passing unnoticed.

The comparison ignores line endings, because Windows writes CRLF where Linux
writes LF and that is not a changed number.  If only the line endings differ
the file is left as the builder wrote it and the run still passes.  If a cell
really moved, the previous file is put back and the diff is printed, so a
check never quietly rewrites the manuscript.

Exit code
---------
0  the tables rebuild to the same content
1  a cell changed (the old file has been restored), or the builder failed
"""

from __future__ import annotations

import contextlib
import difflib
import io
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = HERE.parent / "manuscript" / "tables.md"
if not TABLES.parent.is_dir():          # the public release has no manuscript
    TABLES = HERE.parent / "tables.md"
BUILDER = HERE / "build_tables.py"


def norm(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n")


def main():
    if not BUILDER.exists():
        raise SystemExit(f"not found: {BUILDER}")
    before = TABLES.read_bytes() if TABLES.exists() else None

    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            runpy.run_path(str(BUILDER), run_name="__main__")
    except SystemExit as exc:                     # the builder refused to write
        if exc.code:
            print(out.getvalue(), end="")
            print(f"  build_tables.py exited with {exc.code}")
            sys.exit(1)
    except Exception as exc:                      # noqa: BLE001
        print(out.getvalue(), end="")
        print(f"  build_tables.py failed: {exc.__class__.__name__}: {exc}")
        sys.exit(1)

    for line in out.getvalue().splitlines():
        print(f"  {line}")

    after = TABLES.read_bytes()
    if before is None:
        print("  tables.md did not exist before; it has just been written")
        return

    if before == after:
        print("  tables.md rebuilt byte for byte from ../results")
        return

    if norm(before) == norm(after):
        print("  tables.md rebuilt with the same content; only the line endings "
              "changed (CRLF <-> LF), which is not a changed number")
        return

    TABLES.write_bytes(before)                    # never rewrite silently
    a = norm(before).decode("utf-8").splitlines()
    b = norm(after).decode("utf-8").splitlines()
    print()
    print("  a table cell MOVED - ../results no longer gives the tables in the "
          "manuscript.")
    print("  The previous tables.md has been restored; the rebuilt version "
          "would have been:")
    print()
    for line in difflib.unified_diff(a, b, "tables.md (now)",
                                     "tables.md (from ../results)", lineterm="",
                                     n=1):
        print("    " + line)
    print()
    print("  If the new numbers are the ones you want: run build_tables.py, then")
    print("  update check_manuscript_numbers.py and code/paper_content.py, then")
    print("  rebuild the paper with build_paper.py.")
    sys.exit(1)


if __name__ == "__main__":
    main()
