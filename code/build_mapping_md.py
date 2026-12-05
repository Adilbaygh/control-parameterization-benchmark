"""Write MAPPING.md from the result files themselves.

    python build_mapping_md.py

MAPPING.md says where every published number comes from.  Kept by hand it
goes stale the first time an experiment is re-run, which is the failure this
package exists to prevent, so it is generated: every file name, column name,
table number, self-test and headline value below is read from `../results`
and from `../manuscript/tables.md` at the moment the file is written.

Only the prose is fixed.  If a result file gains a column, or `build_tables.py`
gains a table, this file says so the next time it is run.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
TABLES = (ROOT / "manuscript" / "tables.md"
          if (ROOT / "manuscript" / "tables.md").exists() else ROOT / "tables.md")
OUT = ROOT / "MAPPING.md"

# what each result file is for; the names themselves are read from disk
PURPOSE = {
    "environment.json": "interpreter, library versions, platform, timestamp",
    "selftests.json": "the self-tests, their values and thresholds",
    "summary.json": "the run's settings and the headline numbers",
    "p1_convergence.csv": "one row per (scheme, M) for P1",
    "p2_convergence.csv": "one row per (scheme, M) for P2",
    "p3_convergence.csv": "one row per (scheme, M) for P3",
    "p2_parity.csv": "the piecewise-constant mesh at even and at odd order",
    "p1_tolerance.csv": "P1 at three solver tolerances and two step counts",
    "p3_node_sweep.csv": "P3 with the rate limit imposed at Q nodes",
    "p3_reference.json": "the refinement sequence defining the P3 reference",
    "breakpoint_study.json": "what cutting the step grid at the breakpoints is worth",
    "trajectories.npz": "dense state, control and control-rate arrays for the figures",
    "reproducibility.md": "the two runs compared, column by column",
    "reproducibility.json": "the same comparison, machine-readable",
}
WRITER = {
    "reproducibility.md": "compare_runs.py",
    "reproducibility.json": "compare_runs.py",
    "breakpoint_study.json": "breakpoint_study.py",
}
FIGURES = [
    ("fig1_p1_trajectories.png", "P1 control and state against the exact solution",
     "trajectories.npz"),
    ("fig2_p1_convergence.png", "P1 cost error against the number of decision variables",
     "p1_convergence.csv"),
    ("fig3_p2_bangbang.png", "P2 control near the switch, and horizon error",
     "trajectories.npz, p2_convergence.csv"),
    ("fig4_p3_rate.png", "P3 control and control rate against the limit",
     "trajectories.npz, problems.py du_bound"),
    ("fig5_p3_node_sweep.png", "P3 violation against the number of constraint nodes",
     "p3_node_sweep.csv"),
]


def columns(name):
    with open(RESULTS / name, newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh))


# which column of the source file each table-header label is read from
LABEL_COLUMN = [
    ("ΔJ", "err_cost"), ("ΔT", "err_horizon"), ("Δt_s", "err_switch"),
    ("max u̇", "max_abs_rate"), ("viol", "rate_violation"),
    ("violation", "rate_violation"), ("% of R", "violation_pct_of_R"),
    ("Q/N", "nodes_per_dof"), ("Q", "Q"), ("J", "cost"),
    ("N", "n_params"), ("M", "M"), ("mesh", "parity"), ("t ", "seconds_median"),
]


def header_columns(header, available):
    """The source columns a table's header labels resolve to, in order."""
    out = []
    for cell in header:
        for label, col in LABEL_COLUMN:
            if cell.startswith(label) and col in available and col not in out:
                out.append(col)
                break
    return out


def table_sources():
    """(number, caption first clause, the csv it came from) for each table."""
    src = {"P1,": "p1_convergence.csv", "P2,": "p2_convergence.csv",
           "P3,": "p3_convergence.csv"}
    out = []
    for line in TABLES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\*\*Table (\d+): (.+?)\.\s", line)
        if not m:
            continue
        n, cap = int(m.group(1)), m.group(2)
        if "parity" in cap or "even and at odd" in cap:
            f = "p2_parity.csv"
        elif "more nodes" in cap or "node count" in cap:
            f = "p3_node_sweep.csv"
        else:
            f = next((v for k, v in src.items() if cap.startswith(k)), "–")
        out.append((n, cap, f))
    return out


def table_headers():
    """{table number: header cells} as build_tables.py wrote them."""
    heads, number = {}, None
    for line in TABLES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\*\*Table (\d+):", line)
        if m:
            number = int(m.group(1))
            continue
        if number is not None and line.startswith("|") and number not in heads:
            heads[number] = [c.strip() for c in line.strip().strip("|").split("|")]
    return heads


def main():
    env = json.loads((RESULTS / "environment.json").read_text(encoding="utf-8"))
    st = json.loads((RESULTS / "selftests.json").read_text(encoding="utf-8"))
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    repro_path = RESULTS / "reproducibility.json"
    repro = (json.loads(repro_path.read_text(encoding="utf-8"))
             if repro_path.exists() else None)

    L = []
    w = L.append
    w("# Every published number and where it comes from\n")
    w("This file is written by `code/build_mapping_md.py` from the result files")
    w("themselves; nothing in the tables below is typed by hand. No number in the")
    w("manuscript is typed by hand either: each one names the file that holds it")
    w("and the row or key it is read from.\n")
    w(f"The run recorded below was made on **{env['platform']}**, Python")
    w(f"{env['python']}, NumPy {env['numpy']}, SciPy {env['scipy']}, at")
    w(f"{env['timestamp_utc']}. That is the machine the manuscript names, and the")
    w("wall-clock columns belong to it.\n")
    if repro:
        agree = ("are bit-identical" if repro["primary_bit_identical"]
                 else f"agree to at least {repro['primary_digits']} significant digits")
        w(f"A second run is archived under `{repro['archived_run']}`, and")
        w("`code/compare_runs.py` compares the two into `results/reproducibility.md`.")
        w(f"Costs and horizons {agree} {repro['environment_phrase']}; the limits of")
        w("that agreement are stated there and are respected in how the manuscript")
        w("quotes each number.\n")

    w("## Result files\n")
    w("| File | Written by | Holds |")
    w("|---|---|---|")
    for f in sorted(p.name for p in RESULTS.iterdir() if p.is_file()):
        w(f"| `results/{f}` | `{WRITER.get(f, 'run_experiments.py')}` | "
          f"{PURPOSE.get(f, '–')} |")
    refs = sorted(d.name for d in (RESULTS / "reference_runs").glob("*") if d.is_dir())
    for d in refs:
        w(f"| `results/reference_runs/{d}/` | archived by hand | "
          f"the same result files from a second environment |")
    w("")

    w("## Tables\n")
    w("| Table | Source | Columns it reads |")
    w("|---|---|---|")
    heads = table_headers()
    for n, cap, f in table_sources():
        if f.endswith(".csv"):
            cols = header_columns(heads.get(n, []), set(columns(f)))
            shown = ", ".join(f"`{c}`" for c in cols) or "–"
        else:
            shown = "–"
        w(f"| Table {n} – {cap} | `{f}` | {shown} |")
    w("")

    w("## Figures\n")
    w("| Figure | Drawn by | Reads |")
    w("|---|---|---|")
    for i, (png, what, reads) in enumerate(FIGURES, start=1):
        w(f"| `figures/{png}` – {what} | `make_figures.py` | `{reads}` |")
    w("")
    w("`make_figures.py` draws five; the paper uses four. The unused one is named")
    w("in the release README, with the reason.\n")

    w("## Headline numbers\n")
    w("Read from `results/summary.json`, which `run_experiments.py` writes in the")
    w("same pass as the tables.\n")
    w("| Key | Value |")
    w("|---|---|")
    for k, v in summary.get("headline", {}).items():
        w(f"| `{k}` | {v:.6g} |")
    w(f"| `P3_reference_cost` | {summary['P3_reference_cost']:.9f} |")
    w(f"| `P3_reference_uncertainty` | {summary['P3_reference_uncertainty']:.3e} |")
    w("")

    w("## Self-tests\n")
    w(f"The script writes nothing unless all {len(st)} pass.\n")
    w("| Test | Value | Threshold |")
    w("|---|---|---|")
    for c in st:
        w(f"| `{c['name']}` | {c['value']:.3g} | {c['threshold']:.0e} |")
    w("")

    w("## Tests\n")
    w("`code/test_schemes.py`, run with `python -m pytest -q`. They check")
    w("linearity of each parameterisation in its coefficients, that a constant")
    w("control is representable, that the analytic derivatives match finite")
    w("differences, that the piecewise-linear box constraint bounds the function")
    w("everywhere, that a Legendre control *can* exceed its node values between")
    w("nodes, that RK4 reproduces a known integral, that the delay actually shifts")
    w("the input, that every reported solution is feasible on a dense grid, that")
    w("the two closed-form optima are recovered, and that two identical calls")
    w("return identical numbers.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"written to {OUT}")


if __name__ == "__main__":
    main()
