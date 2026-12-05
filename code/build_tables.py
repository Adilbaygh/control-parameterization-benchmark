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
import math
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
    nit_pwl = sorted({int(p1[("PWL", M)]["nit"]) for M in M_GRID if M >= 4})
    plateau = max(float(p1[("SLCP", M)]["err_cost"]) for M in M_GRID if M >= 6)
    lines += table(
        "Table 1: P1, scalar linear-quadratic regulator. Cost error ΔJ = |J − J*| "
        "against the closed-form optimum J* = ½ tanh 1, and solver time. The "
        "control bound is inactive. N is the number of decision variables; PWL "
        "uses N + 1.",
        ["M", "N", "ΔJ SLCP", "ΔJ PWC", "ΔJ PWL", "t SLCP, s", "t PWC, s", "t PWL, s"],
        body,
        f"The Legendre error stops improving at M = 6 and stays at "
        f"{sci(plateau)}: that level is set by the convergence tolerance of the "
        f"solver, not by the integrator and not by the basis. SLSQP takes "
        f"{nit[0]} iterations for SLCP at every M ≥ 4; PWL needs "
        f"{nit_pwl[0]} to {nit_pwl[-1]}.")

    # ---- Table 2 : P2 -----------------------------------------------------
    body = []
    for M in M_GRID:
        row = [str(M), p2[("SLCP", M)]["n_params"]]
        row += [sci(p2[(s, M)]["err_horizon"]) for s in SCHEMES]
        row += [sci(p2[(s, M)]["err_switch"]) for s in SCHEMES]
        body.append(row)
    term_worst = max(float(p2[(sc, M)]["terminal_violation"]) for sc in SCHEMES
                     for M in M_GRID)
    sw_pwc = max(float(p2[("PWC", M)]["err_switch"]) for M in M_GRID)
    lines += table(
        "Table 2: P2, minimum-time double integrator. Errors ΔT = |T − T*| and "
        "Δt_s = |t_s − t_s*| against T* = 2 and t_s* = 1. The control bound is "
        "active throughout and the optimal control is discontinuous. N counts a "
        "free horizon; PWL uses N + 1.",
        ["M", "N", "ΔT SLCP", "ΔT PWC", "ΔT PWL",
         "Δt_s SLCP", "Δt_s PWC", "Δt_s PWL"],
        body,
        f"Terminal constraints are met to at most {sci(term_worst, 1)} in every "
        f"row. Every M here is even, so the mesh of the piecewise-constant "
        f"scheme has a node at the switch and the basis contains the optimum; "
        f"Table 3 reports what happens when it does not. Its switching-time "
        f"error is {sci(sw_pwc, 2)} at every order, which is the resolution of "
        f"the 4001-point grid the switch is read from, not an error of the "
        f"scheme.")

    # ---- Table 3 : does the mesh contain the switch? ----------------------
    par_path = RESULTS / "p2_parity.csv"
    if par_path.exists():
        par = load("p2_parity.csv")
        rows_par = sorted(par.values(), key=lambda r: int(r["M"]))
        body = [[r["M"], r["parity"], r["n_params"], sci(r["err_horizon"]),
                 f"{float(r['t_minus']):.6f}", f"{float(r['t_plus']):.6f}",
                 sci(r["err_t_centre"])] for r in rows_par]
        even = [float(r["err_horizon"]) for r in rows_par if r["parity"] == "even"]
        even_band = max(abs(float(r["t_plus"]) - float(r["t_minus"]))
                        for r in rows_par if r["parity"] == "even")
        odds = [(int(r["M"]), float(r["err_horizon"])) for r in rows_par
                if r["parity"] == "odd"]
        formula = max(float(r["err_horizon_vs_formula"]) for r in rows_par)

        def odd_order(key):
            """Least-squares slope of log(error) against log(M), odd orders."""
            pts = [(int(r["M"]), float(r[key])) for r in rows_par
                   if r["parity"] == "odd" and float(r[key]) > 0]
            n = len(pts)
            xs = [math.log(m) for m, _ in pts]
            ys = [math.log(v) for _, v in pts]
            mx, my = sum(xs) / n, sum(ys) / n
            num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            return -num / sum((x - mx) ** 2 for x in xs)

        lines += table(
            "Table 3: P2, piecewise-constant mesh at even and at odd order. The "
            "time-optimal control switches at the midpoint of the horizon, which "
            "is a mesh point when M is even and interior to an interval when it "
            "is odd. t_1 and t_2 are the two transitions of the computed control, "
            "read off the mesh: it leaves \u22121 at t_1 and reaches +1 at t_2. "
            "\u0394t_c is the distance from the midpoint of that band to "
            "t_s* = 1.",
            ["M", "mesh", "N", "\u0394T", "t_1", "t_2", "\u0394t_c"],
            body,
            f"With a node at the switch the band closes to a point"
            + ("" if even_band == 0 else f", to within {sci(even_band, 1)},")
            + f" the basis contains the "
            f"optimum, and the horizon error is at the solver's own resolution, "
            f"at most {sci(max(even))}. Without one the optimum is k intervals "
            f"at \u22121, one at zero and k at +1 with M = 2k+1, so the control "
            f"has two transitions and a band of width T/M between them; the "
            f"horizon is then 2M/sqrt(M\u00b2 \u2212 1) = 2 + M\u207b\u00b2 + "
            f"O(M\u207b\u2074), which every computed horizon in this table "
            f"matches to {sci(formula, 1)}. Over the odd orders the band ends "
            f"approach t_s* at first order, M^-{odd_order('err_t_minus'):.2f} "
            f"and M^-{odd_order('err_t_plus'):.2f}, and its midpoint at "
            f"M^-{odd_order('err_t_centre'):.2f}, the same order as the horizon, "
            f"M^-{odd_order('err_horizon'):.2f}. Nothing about the "
            f"parameterisation changes between the two halves of this table.")

    # ---- Table 4 : P3 -----------------------------------------------------
    body = []
    for M in M_GRID:
        row = [str(M), p3[("SLCP", M)]["n_params"]]
        row += [sci(p3[(s, M)]["err_cost"]) for s in SCHEMES]
        for s in ("SLCP", "PWL"):
            row += [f"{float(p3[(s, M)]['max_abs_rate']):.4f}",
                    sci(p3[(s, M)]["rate_violation"], 1)]
        body.append(row)
    below = [(M, float(p3[("PWC", M)]["cost"])) for M in M_GRID
             if float(p3[("PWC", M)]["cost"]) < ref["reference_cost"]]
    below_text = ", ".join(f"M = {M} with J = {c:.7f}" for M, c in below)
    lines += table(
        "Table 4: P3, delayed integrator with a rate limit R = 0.6. Cost error "
        f"against the reference J_ref = {ref['reference_cost']:.9f} "
        f"(uncertainty {sci(ref['reference_uncertainty'])}), the largest control "
        "rate attained, and its violation of the limit – both measured on a grid "
        "of 4001 points, not at the constraint nodes.",
        ["M", "N", "ΔJ SLCP", "ΔJ PWC", "ΔJ PWL",
         "max u̇ SLCP", "viol SLCP", "max u̇ PWL", "viol PWL"],
        body,
        f"PWC is omitted from the rate columns because it has no derivative: "
        f"the quantity its constraint bounds is the jump between successive "
        f"intervals, a relaxation of |u̇| ≤ R – which is why its cost lies "
        f"below J_ref at {below_text}. N is the number of decision variables; "
        f"PWL uses N + 1, one coefficient more at the same order.")

    # ---- Table 5 : node sweep --------------------------------------------
    body = []
    ZERO = 1e-12       # below this a violation is round-off, not an excursion
    omitted = sorted({int(r["M"]) for r in sweep
                      if all(float(q["rate_violation"]) < ZERO
                             for q in sweep if int(q["M"]) == int(r["M"]))})
    for r in sweep:
        if int(r["M"]) in omitted:
            continue          # no excursion at this order at any Q
        body.append([r["M"], r["Q"], f"{float(r['nodes_per_dof']):.0f}",
                     f"{float(r['max_abs_rate']):.6f}",
                     sci(r["rate_violation"], 2),
                     f"{float(r['violation_pct_of_R']):.2f}",
                     f"{float(r['cost']):.7f}"])
    def fitted_slope(M):
        pts = sorted((float(r["Q"]), float(r["rate_violation"])) for r in sweep
                     if int(r["M"]) == M and float(r["rate_violation"]) >= ZERO)
        n = len(pts)
        xs = [math.log(q) for q, _ in pts]
        ys = [math.log(v) for _, v in pts]
        mx, my = sum(xs) / n, sum(ys) / n
        num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        return num / sum((x - mx) ** 2 for x in xs)

    shown = sorted({int(r["M"]) for r in sweep if int(r["M"]) not in omitted})
    slope_text = " and ".join(
        "Q" + f"{fitted_slope(M):.2f}".replace(".", "·").translate(SUPERSCRIPT)
        + f" for M = {M}" for M in shown)
    lines += table(
        "Table 5: P3, Legendre parameterisation: the effect of imposing the rate "
        "limit at more nodes. The order M is held fixed and the node count Q is "
        "raised sixteenfold.",
        # no "|" inside a cell: it is the column separator
        ["M", "Q", "Q/N", "max u̇", "violation", "% of R", "J"],
        body,
        f"At M = {', '.join(str(m) for m in omitted)} the control rate reaches "
        f"the limit but never passes it at any Q, to within round-off; those "
        f"rows are omitted. The violation falls as {slope_text}, and the "
        f"attained cost rises monotonically as it does.")

    out = MANUSCRIPT / "tables.md"
    # newline="\n" on every platform: the file is compared byte for byte
    # by check_tables_unchanged.py, and Windows would otherwise write CRLF
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"written to {out}")
    n_tables = sum(1 for ln in lines if ln.startswith("**Table "))
    print(f"{n_tables} tables, {sum(1 for ln in lines if ln.startswith('| ') and '---' not in ln) - n_tables} data rows")


if __name__ == "__main__":
    main()
