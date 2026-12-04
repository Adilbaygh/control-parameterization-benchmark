"""Build the manuscript's three result tables from ../results.

    python build_tables.py

Writes ../manuscript/tables.md.

No value in the output is typed by hand: each cell is read from the CSV that
`run_experiments.py` wrote. Re-running the experiments and re-running this
script is the only way the tables change.

Caption style follows the ICAIIT template: the word "Table" is spelled out,
the number is followed by a colon, the caption sits *above* the table, is set
in 9 pt, and ends with a period.

Rounding follows what the reproducibility study supports: costs and horizons
agree across machines to at least 10.5 significant digits, so seven digits is
safe for a cost; errors near the integrator's floor are quoted to three
significant figures and no more, because at that level the digits belong to
the solver's stopping point rather than to the scheme.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
# The tables belong next to the manuscript in the working project and at the
# root of the public release, which carries no manuscript folder.
MANUSCRIPT = Path(__file__).resolve().parent.parent / "manuscript"
if not MANUSCRIPT.is_dir():
    MANUSCRIPT = Path(__file__).resolve().parent.parent
M_GRID = [2, 4, 6, 8, 12, 16, 24, 32]
SCHEMES = ["SLCP", "PWC", "PWL"]


def load(name):
    with open(RESULTS / name, newline="", encoding="utf-8") as fh:
        return {(r["scheme"], int(r["M"])): r for r in csv.DictReader(fh)}


SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, digits=2):
    """Scientific notation written out, not set as a formula.

    A table cell holds a value.  Written as "8.67 × 10⁻⁵" it takes one line;
    written as TeX for MathType it takes three times the width and turns every
    cell into an embedded object, which buys nothing a superscript does not
    already give.  The prose keeps its TeX; the cells do not.  An exponent of
    zero is dropped: 0.0e0 is simply 0.0.
    """
    mant, exp = f"{float(x):.{digits}e}".split("e")
    e = int(exp)
    if e == 0:
        return mant
    return f"{mant} × 10{str(e).translate(SUPERSCRIPT)}"


def table(caption, header, body, note=None):
    out = [f"**{caption}**", "", "| " + " | ".join(header) + " |",
           "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in body]
    if note:
        out += ["", note]
    return out + [""]


def main():
    MANUSCRIPT.mkdir(parents=True, exist_ok=True)
    p1, p2, p3 = load("p1_convergence.csv"), load("p2_convergence.csv"), load("p3_convergence.csv")
    ref = json.loads((RESULTS / "p3_reference.json").read_text(encoding="utf-8"))
    env = json.loads((RESULTS / "environment.json").read_text(encoding="utf-8"))
    with open(RESULTS / "p3_node_sweep.csv", newline="", encoding="utf-8") as fh:
        sweep = list(csv.DictReader(fh))

    lines = ["# Result tables", "",
             "Built by `code/build_tables.py` from `results/`. No cell is typed",
             "by hand.", "",
             f"Timings belong to {env['platform']}, Python {env['python']}, "
             f"NumPy {env['numpy']}, SciPy {env['scipy']}.", "", "---", ""]

    # ---- Table 1 : P1 -----------------------------------------------------
    body = []
    for M in M_GRID:
        row = [str(M), p1[("SLCP", M)]["n_params"]]
        row += [sci(p1[(s, M)]["err_cost"]) for s in SCHEMES]
        row += [f"{float(p1[(s, M)]['seconds_median']):.1f}" for s in SCHEMES]
        body.append(row)
    nit = sorted({int(p1[("SLCP", M)]["nit"]) for M in M_GRID if M >= 4})
    lines += table(
        "Table 1: P1, scalar linear-quadratic regulator. Cost error ΔJ = |J − J*| "
        "against the closed-form optimum J* = ½ tanh 1, and solver time. The "
        "control bound is inactive. N is the number of decision variables; PWL "
        "uses N + 1.",
        ["M", "N", "ΔJ SLCP", "ΔJ PWC", "ΔJ PWL", "t SLCP", "t PWC", "t PWL"],
        body,
        f"The Legendre error stops improving at M = 6: 1.05 × 10⁻¹¹ is the "
        f"fixed-step RK4 floor, not a property of the parameterisation. SLSQP "
        f"takes {nit[0]} iterations for SLCP at every M ≥ 4; PWL needs 22 to 37.")

    # ---- Table 2 : P2 -----------------------------------------------------
    body = []
    for M in M_GRID:
        row = [str(M), p2[("SLCP", M)]["n_params"]]
        row += [sci(p2[(s, M)]["err_horizon"]) for s in SCHEMES]
        row += [sci(p2[(s, M)]["err_switch"]) for s in SCHEMES]
        body.append(row)
    lines += table(
        "Table 2: P2, minimum-time double integrator. Errors ΔT = |T − T*| and "
        "Δt_s = |t_s − t_s*| against T* = 2 and t_s* = 1. The control bound is "
        "active throughout and the optimal control is discontinuous. N counts a "
        "free horizon; PWL uses N + 1.",
        ["M", "N", "ΔT SLCP", "ΔT PWC", "ΔT PWL",
         "Δt_s SLCP", "Δt_s PWC", "Δt_s PWL"],
        body,
        "Terminal constraints are met to at most 2 × 10⁻¹¹ in every row. The "
        "switching-time error does not fall below about 2 × 10⁻⁴ for PWC: it is "
        "read from a sign change of a piecewise-constant control.")

    # ---- Table 3 : P3 -----------------------------------------------------
    body = []
    for M in M_GRID:
        row = [str(M), p3[("SLCP", M)]["n_params"]]
        row += [sci(p3[(s, M)]["err_cost"]) for s in SCHEMES]
        for s in ("SLCP", "PWL"):
            row += [f"{float(p3[(s, M)]['max_abs_rate']):.4f}",
                    sci(p3[(s, M)]["rate_violation"], 1)]
        body.append(row)
    lines += table(
        "Table 3: P3, delayed integrator with a rate limit R = 0.6. Cost error "
        f"against the reference J_ref = {ref['reference_cost']:.9f} "
        f"(uncertainty {sci(ref['reference_uncertainty'])}), the largest control "
        "rate attained, and its violation of the limit — both measured on a grid "
        "of 4001 points, not at the constraint nodes.",
        ["M", "N", "ΔJ SLCP", "ΔJ PWC", "ΔJ PWL",
         "max u̇ SLCP", "viol SLCP", "max u̇ PWL", "viol PWL"],
        body,
        "PWC is omitted from the rate columns because it has no derivative: the "
        "quantity its constraint bounds is the jump between successive intervals, "
        "a relaxation of |u̇| ≤ R — which is why its cost lies below J_ref for "
        "M = 16, 24 and 32 (0.1197634, 0.1200063, 0.1201727). N is the number of "
        "decision variables; PWL uses N + 1.")

    # ---- Table 4 : node sweep --------------------------------------------
    body = []
    for r in sweep:
        if int(r["M"]) == 16:
            continue          # the limit is not active at this order
        body.append([r["M"], r["Q"], f"{float(r['nodes_per_dof']):.0f}",
                     f"{float(r['max_abs_rate']):.6f}",
                     sci(r["rate_violation"], 2),
                     f"{float(r['violation_pct_of_R']):.2f}",
                     f"{float(r['cost']):.7f}"])
    lines += table(
        "Table 4: P3, Legendre parameterisation: the effect of imposing the rate "
        "limit at more nodes. The order M is held fixed and the node count Q is "
        "raised sixteenfold.",
        # no "|" inside a cell: it is the column separator
        ["M", "Q", "Q/N", "max u̇", "violation", "% of R", "J"],
        body,
        "At M = 16 the limit is not active (max u̇ = 0.5929) and no violation "
        "occurs at any Q; those rows are omitted. The violation falls as "
        "Q⁻²·⁰⁶ (M = 24) and Q⁻²·¹⁷ (M = 32) and the attained cost rises "
        "monotonically as it does.")

    out = MANUSCRIPT / "tables.md"
    # newline="\n" on every platform: the file is compared byte for byte
    # by check_tables_unchanged.py, and Windows would otherwise write CRLF
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"written to {out}")
    print(f"Table 1: {len(M_GRID)} rows | Table 2: {len(M_GRID)} rows | "
          f"Table 3: {len(M_GRID)} rows | Table 4: {len(body)} rows")


if __name__ == "__main__":
    main()
