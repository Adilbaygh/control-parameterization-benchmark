"""Report this interpreter and compare it with the run recorded in ../results.

    python check_environment.py

The paper names one machine for the wall-clock columns and claims that every
other number reproduces across environments.  Running the checks under a
different NumPy or SciPy is therefore allowed and even useful - but you have
to know that you are doing it, because the last digits of a cost can move.
This prints both sides and says plainly whether they are the same.

Exit code is 0 unless a required library is missing.
"""

from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"


def main():
    here = {"python": platform.python_version(), "platform": platform.platform(),
            "processor": platform.processor() or "unknown",
            "machine": platform.machine()}
    missing = []
    for mod in ("numpy", "scipy"):
        try:
            here[mod] = __import__(mod).__version__
        except Exception as exc:                      # pragma: no cover
            missing.append(f"{mod}: {exc}")
            here[mod] = "MISSING"

    rec_path = RESULTS / "environment.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}

    width = max(len(k) for k in here)
    print(f"  {'':{width}}   this run                  recorded in results/")
    same = True
    for k in ("python", "numpy", "scipy", "platform", "processor"):
        a, b = str(here.get(k, "-")), str(rec.get(k, "-"))
        if k in ("python", "numpy", "scipy") and a != b:
            same = False
            mark = "  <- differs"
        else:
            mark = ""
        print(f"  {k:{width}} : {a:<25} {b}{mark}")

    print()
    if missing:
        for m in missing:
            print(f"  MISSING  {m}")
        print("  install them with:  python -m pip install -r requirements.txt")
        sys.exit(1)
    if not rec:
        print(f"  no {rec_path.name} yet - run run_experiments.py first")
    elif same:
        print("  same interpreter and libraries as the recorded run: every number "
              "below must match to the last digit")
    else:
        print("  different interpreter or libraries: costs and horizons should "
              "still agree to about 10 significant digits, and the wall-clock "
              "columns are not comparable at all")
    sys.exit(0)


if __name__ == "__main__":
    main()
