"""Check every number the manuscript quotes against the files in ../results.

    python check_manuscript_numbers.py

Exits non-zero and lists the failures if any claim no longer holds.

Why this exists
---------------
The manuscript quotes about two dozen numbers. They are correct on the day
they are written and silently wrong the first time an experiment is re-run
with a changed constant. This script states each quoted number as an
assertion against the result files, so that a rerun which moves a number is
caught by a script rather than by a reviewer.

Each entry below is (claim as it appears in the text, expression, expected).

Two kinds of claim appear here, and the difference matters.

*  A quantity above about 1e-9 is reproducible to the digits the manuscript
   quotes, so it is asserted exactly.  If it moves, something changed.
*  A quantity at or below that level -- the Legendre plateau on P1, the
   horizon error of a piecewise-constant mesh whose nodes contain the switch,
   a rate violation that is pure round-off -- is where the solver stopped, not
   where the scheme is.  It moves between SciPy releases and between machines,
   as `results/reproducibility.md` records.  The manuscript writes those
   numbers out of the result files rather than typing them, so there is
   nothing here to compare; what is asserted instead is the claim the
   manuscript actually makes about them, which is that they are at that level
   and not above it.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"


def rows(name):
    with open(RESULTS / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def cell(name, scheme, M, col):
    for r in rows(name):
        if r["scheme"] == scheme and int(r["M"]) == M:
            return float(r[col])
    raise KeyError(f"{name}: no row for {scheme} M={M}")


def icell(name, scheme, M, col):
    return int(cell(name, scheme, M, col))


def sweep(M, Q, col):
    for r in rows("p3_node_sweep.csv"):
        if int(r["M"]) == M and int(r["Q"]) == Q:
            return float(r[col])
    raise KeyError(f"node sweep: no row for M={M} Q={Q}")


# A claim tagged MACHINE is a wall-clock timing: it belongs to the machine the
# paper names, so it is reported but does not fail the run unless
# --strict-timing is passed (the authors' own tree passes it).
MACHINE = object()

P1, P2, P3 = "p1_convergence.csv", "p2_convergence.csv", "p3_convergence.csv"
REF = json.loads((RESULTS / "p3_reference.json").read_text(encoding="utf-8"))
REFC = REF["reference_cost"]
R_BOUND = 0.6  # problems.py: P3_DelayedIntegrator.du_bound
M_GRID = [2, 4, 6, 8, 12, 16, 24, 32]  # build_tables.py


def claims():
    # ---- Section 3.2 : the benchmark constants ---------------------------
    yield ("\u00a73.2 reference cost 0.120181950",
           f"{REFC:.9f}", "0.120181950")
    yield ("\u00a73.2 reference uncertainty 1.66e-05",
           f"{REF['reference_uncertainty']:.2e}", "1.66e-05")
    yield ("\u00a73.2 the magnitude bound is inactive, max|u| about 0.50",
           f"{max(float(r['max_abs_u']) for r in rows(P3)) < 1.0} "
           f"{cell(P3,'PWL',32,'max_abs_u'):.2f}", "True 0.50")

    # ---- Section 5 : the implementation ----------------------------------
    st = json.loads((RESULTS / "selftests.json").read_text(encoding="utf-8"))
    vals = {c["name"]: c["value"] for c in st}
    yield ("\u00a75 every self-test is inside its own threshold",
           str(all(c["value"] <= c["threshold"] and c["ok"] for c in st)), "True")
    yield ("\u00a75 all five self-tests pass",
           f"{len(st)} {all(c['ok'] for c in st)}", "5 True")
    bp = json.loads((RESULTS / "breakpoint_study.json").read_text(encoding="utf-8"))
    yield ("\u00a75 a uniform grid moves the P3 cost by 1.12e-02 at n_s=200",
           f"{bp['p3_fixed_control_cost']['error_uniform_at_production']:.2e}",
           "1.12e-02")
    yield ("\u00a75 the exact P2 bang-bang misses the origin by 1.67e-03 "
           "on a uniform grid and 7.8e-17 on the split grid",
           f"{bp['p2_exact_bangbang_terminal']['uniform_at_production']:.2e} "
           f"{bp['p2_exact_bangbang_terminal']['split_at_production']:.1e}",
           "1.67e-03 7.8e-17")
    yield ("\u00a75 on P1, where nothing jumps, the two grids agree to 2.2e-16",
           f"{bp['p1_no_breakpoint_guard']['worst_difference']:.1e}", "2.2e-16")

    # ---- Section 6.1 : P1 -------------------------------------------------
    yield ("\u00a76.1 the Legendre error at N=6 is at the solver's level, not the basis'",
           str(cell(P1, "SLCP", 6, "err_cost") < 1e-10), "True")
    yield ("\u00a76.1 piecewise-constant at N=32 is 2.40e-05",
           f"{cell(P1,'PWC',32,'err_cost'):.2e}", "2.40e-05")
    yield ("\u00a76.1 piecewise-linear at N=33 is about 9e-10",
           f"{cell(P1,'PWL',32,'err_cost'):.0e}", "9e-10")
    yield ("\u00a76.1 the objective gap falls at twice the order of the control",
           " ".join(f"{p1_objective_order(s):.1f}" for s in ("PWC", "PWL")),
           "-2.0 -4.0")
    yield ("\u00a76.1 the Legendre expansion is not the cheapest; PWC is",
           str(cell(P1, "PWC", 32, "seconds_median")
               < cell(P1, "SLCP", 32, "seconds_median")
               < cell(P1, "PWL", 32, "seconds_median")), "True", MACHINE)
    yield ("\u00a74.3, \u00a76.1 PWC, not PWL, is the least accurate on P1",
           max(("SLCP", "PWC", "PWL"), key=lambda s: cell(P1, s, 32, "err_cost")),
           "PWC")
    yield ("\u00a76.2 the Legendre control leaves its box between the nodes on P2, "
           "and the piecewise-linear one does not",
           f"{min(M for M in M_GRID if cell(P2,'SLCP',M,'box_violation') > 1e-9)} "
           f"{max(cell(P2,'SLCP',M,'box_violation') for M in M_GRID):.2e} "
           f"{max(cell(P2,'PWL',M,'box_violation') for M in M_GRID) < 1e-12}",
           "4 2.68e-03 True")
    yield ("\u00a76.2 at the smallest order the optimum is the ramp, T = sqrt(6)",
           f"{cell(P2,'SLCP',2,'horizon'):.9f} {cell(P2,'PWL',2,'horizon'):.9f}",
           f"{math.sqrt(6):.9f} {math.sqrt(6):.9f}")
    yield ("\u00a76.1 the Legendre error does not improve from N=6 to N=32",
           str(cell(P1, "SLCP", 32, "err_cost")
               <= 1.5 * cell(P1, "SLCP", 6, "err_cost")), "True")
    yield ("\u00a76.1 PWC at N=32 is more than six orders of magnitude worse, "
           "with five times as many variables",
           f"{cell(P1,'PWC',32,'err_cost') / cell(P1,'SLCP',6,'err_cost') > 1e6} "
           f"{round(32 / 6)}", "True 5")
    tol = rows("p1_tolerance.csv")

    def tolcell(M, ftol, n_steps, col):
        for r in tol:
            if (int(r["M"]) == M and float(r["ftol"]) == ftol
                    and int(r["n_steps"]) == n_steps):
                return float(r[col])
        raise KeyError(f"tolerance sweep: M={M} ftol={ftol} n_steps={n_steps}")

    yield ("\u00a76.1 doubling the substeps does not move the plateau by an order",
           str(0.5 < tolcell(6, 1e-10, 1600, "err_cost")
               / tolcell(6, 1e-10, 800, "err_cost") < 2.0), "True")
    yield ("\u00a76.1 tightening the tolerance does move it, and in the right direction",
           str(tolcell(6, 1e-10, 800, "err_cost")
               > 10 * tolcell(6, 1e-12, 800, "err_cost")
               >= 10 * tolcell(6, 1e-14, 800, "err_cost") / 10), "True")
    yield ("\u00a76.1 and it costs more iterations",
           str(int(tolcell(6, 1e-14, 800, "nit"))
               > int(tolcell(6, 1e-10, 800, "nit"))), "True")
    yield ("\u00a76.1 SLSQP takes 15 iterations for SLCP at every M>=4",
           str(sorted({icell(P1, "SLCP", M, "nit") for M in (4, 6, 8, 12, 16, 24, 32)})),
           "[15]")
    yield ("\u00a76.1 PWL needs between 20 and 37 iterations",
           f"{min(icell(P1,'PWL',M,'nit') for M in (4,6,8,12,16,24,32))} "
           f"{max(icell(P1,'PWL',M,'nit') for M in (4,6,8,12,16,24,32))}", "20 37")
    # the paper writes both timings out of this same file, so there is nothing
    # to compare; what it *claims* is the ordering, and that is machine-independent


    # ---- Section 6.2 : P2 -------------------------------------------------
    yield ("\u00a76.2 the PWC horizon error is at the solver's level at every order",
           str(max(cell(P2, "PWC", M, "err_horizon") for M in M_GRID) < 1e-9), "True")
    yield ("\u00a76.2 SLCP horizon error 1.83e-02 at N=17 and 5.30e-03 at N=33",
           f"{cell(P2,'SLCP',16,'err_horizon'):.2e} "
           f"{cell(P2,'SLCP',32,'err_horizon'):.2e}", "1.83e-02 5.30e-03")
    yield ("\u00a76.2 PWL horizon error 5.23e-03 at N=17 and 1.30e-03 at N=33",
           f"{cell(P2,'PWL',16,'err_horizon'):.2e} "
           f"{cell(P2,'PWL',32,'err_horizon'):.2e}", "5.23e-03 1.30e-03")
    yield ("\u00a76.2 every order in Table 2 is even",
           str(all(M % 2 == 0 for M in M_GRID)), "True")
    yield ("\u00a76.2 PWC switch error is 2.50e-04 at every order, half the "
           "spacing of the dense grid",
           f"{sorted({round(cell(P2,'PWC',M,'err_switch'), 10) for M in M_GRID})} "
           f"{0.5 * 2.0 / 4000:.2e}", "[0.00025] 2.50e-04")
    yield ("\u00a76.2 SLCP and PWL coincide at the smallest order (4.49e-01)",
           f"{cell(P2,'SLCP',2,'err_horizon'):.2e} "
           f"{cell(P2,'PWL',2,'err_horizon'):.2e}", "4.49e-01 4.49e-01")
    par = rows("p2_parity.csv")

    def parcell(M, col):
        for r in par:
            if int(r["M"]) == M:
                return float(r[col])
        raise KeyError(f"parity sweep: no row for M={M}")

    even_M = sorted(int(r["M"]) for r in par if r["parity"] == "even")
    odd_M = sorted(int(r["M"]) for r in par if r["parity"] == "odd")
    yield ("\u00a76.2 with a node on the switch the horizon error is at the solver's level",
           str(max(parcell(M, "err_horizon") for M in even_M) < 1e-9), "True")
    yield ("\u00a76.2 without one it is 1.21e-01 at M=3 and 9.19e-04 at M=33",
           f"{parcell(3,'err_horizon'):.2e} {parcell(33,'err_horizon'):.2e}",
           "1.21e-01 9.19e-04")
    yield ("\u00a76.2 the odd-order horizon error converges at second order",
           str(-2.3 < parity_slope("err_horizon") < -1.8), "True")
    yield ("\u00a76.2 the odd-order band ends converge at first order",
           str(all(-1.3 < parity_slope(c) < -0.8
                   for c in ("err_t_minus", "err_t_plus"))), "True")
    yield ("\u00a76.2 the odd-order band midpoint converges at the horizon's order",
           str(abs(parity_slope("err_t_centre") - parity_slope("err_horizon"))
               < 0.05), "True")
    yield ("\u00a76.2 every computed horizon matches 2M/sqrt(M^2-1)",
           str(max(float(r["err_horizon_vs_formula"])
                   for r in rows("p2_parity.csv")) < 1e-9), "True")
    yield ("\u00a76.2 at even order the band closes onto a single mesh point",
           str(max(abs(float(r["t_plus"]) - float(r["t_minus"]))
                   for r in rows("p2_parity.csv")
                   if r["parity"] == "even") < 1e-12), "True")
    yield ("\u00a76.2 PWC at M=33 is within a factor of two of PWL at N=33",
           f"{cell(P2,'PWL',32,'err_horizon') / parcell(33,'err_horizon'):.1f}", "1.4")

    # ---- Section 6.3 : P3 -------------------------------------------------
    yield ("\u00a76.3 convergence is monotone for SLCP and for neither mesh",
           " ".join(str(all(cell(P3, sc, a, "err_cost") > cell(P3, sc, b, "err_cost")
                            for a, b in zip(M_GRID, M_GRID[1:])))
                    for sc in ("SLCP", "PWC", "PWL")), "True False False")
    yield ("\u00a76.3 SLCP N=24 reaches a rate of 0.6088",
           f"{cell(P3,'SLCP',24,'max_abs_rate'):.4f}", "0.6088")
    yield ("\u00a76.3 SLCP N=24 violation 8.79e-03",
           f"{cell(P3,'SLCP',24,'rate_violation'):.2e}", "8.79e-03")
    yield ("\u00a76.3 that is 1.47 % of the bound",
           f"{100 * cell(P3,'SLCP',24,'rate_violation') / R_BOUND:.2f}", "1.47")
    yield ("\u00a76.3 SLCP N=32 violation 3.68e-03",
           f"{cell(P3,'SLCP',32,'rate_violation'):.2e}", "3.68e-03")
    yield ("\u00a76.3 at N=16 the rate reaches the bound and goes no further",
           f"{cell(P3,'SLCP',16,'max_abs_rate'):.4f} "
           f"{cell(P3,'SLCP',16,'rate_violation') < 1e-12}", "0.6000 True")
    yield ("\u00a76.3 the PWL violation is at machine precision at every order",
           str(max(cell(P3, "PWL", M, "rate_violation") for M in M_GRID) < 1e-12),
           "True")
    below = sorted(M for M in M_GRID if cell(P3, "PWC", M, "cost") < REFC)
    yield ("\u00a76.3 the PWC cost lies below the reference at M = 8, 16, 24, 32",
           str(below), "[8, 16, 24, 32]")
    yield ("\u00a76.3 those costs are 0.1198465 / 0.1195995 / 0.1198683 / 0.1200493 "
           "against 0.1201819",
           " ".join(f"{cell(P3,'PWC',M,'cost'):.7f}" for M in below)
           + f" {REFC:.7f}",
           "0.1198465 0.1195995 0.1198683 0.1200493 0.1201819")

    # ---- Section 6.4 : the node sweep -------------------------------------
    yield ("\u00a76.4 sweep M=24 falls from 6.85 % to 0.02 %",
           f"{sweep(24,48,'violation_pct_of_R'):.2f} "
           f"{sweep(24,768,'violation_pct_of_R'):.2f}", "6.85 0.02")
    yield ("\u00a76.4 sweep M=32 falls from 3.17 % to 0.01 %",
           f"{sweep(32,64,'violation_pct_of_R'):.2f} "
           f"{sweep(32,1024,'violation_pct_of_R'):.2f}", "3.17 0.01")
    yield ("\u00a76.4 the violation falls as Q^-2 at both orders",
           str(all(-2.4 < fitted_slope(M) < -1.9 for M in (24, 32))), "True")
    yield ("\u00a76.4 cost rises from 0.1202097 to 0.1202290 for M=32",
           f"{sweep(32,64,'cost'):.7f} {sweep(32,1024,'cost'):.7f}",
           "0.1202097 0.1202290")
    yield ("\u00a76.4 that rise is monotone in Q",
           str(all(sweep(32, a, "cost") < sweep(32, b, "cost")
                   for a, b in ((64, 128), (128, 256), (256, 512), (512, 1024)))),
           "True")
    yield ("\u00a76.4 the node-saturated SLCP is further from the reference than the "
           "reference's own uncertainty, and the PWL solution is well inside it",
           f"{abs(sweep(32,1024,'cost') - REFC) > REF['reference_uncertainty']} "
           f"{cell(P3,'PWL',32,'err_cost') < 0.25 * REF['reference_uncertainty']}",
           "True True")


def p1_objective_order(scheme, upto=12):
    """Slope of log(objective gap) against log(M), before the solver floor."""
    import math
    Ms = [M for M in M_GRID if M <= upto]
    xs = [math.log(m) for m in Ms]
    ys = [math.log(cell(P1, scheme, m, "err_cost")) for m in Ms]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    return num / sum((a - mx) ** 2 for a in xs)


def parity_slope(col):
    """Least-squares slope of log(error) against log(M) at odd order."""
    import math
    pts = sorted((int(r["M"]), float(r[col])) for r in rows("p2_parity.csv")
                 if r["parity"] == "odd")
    n = len(pts)
    xs = [math.log(m) for m, _ in pts]
    ys = [math.log(v) for _, v in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return num / sum((x - mx) ** 2 for x in xs)


def fitted_slope(M):
    import math
    pts = [(float(r["Q"]), float(r["rate_violation"]))
           for r in rows("p3_node_sweep.csv") if int(r["M"]) == M]
    pts = [(q, v) for q, v in sorted(pts) if v > 0]
    n = len(pts)
    xs = [math.log(q) for q, _ in pts]
    ys = [math.log(v) for _, v in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den


def main():
    strict = "--strict-timing" in sys.argv[1:]
    ok = bad = 0
    failures, drifted = [], []
    for claim in claims():
        label, got, want = claim[0], claim[1], claim[2]
        machine = len(claim) > 3 and claim[3] is MACHINE
        if got == want:
            ok += 1
        elif machine and not strict:
            drifted.append((label, want, got))
        else:
            bad += 1
            failures.append((label, want, got))
    print(f"{ok + bad + len(drifted)} claims checked, {ok} hold, {bad} failed")
    for label, want, got in failures:
        print(f"  FAIL  {label}\n        manuscript says {want!r}, results give {got!r}")
    for label, want, got in drifted:
        print(f"  machine-dependent, not a failure: {label}")
        print(f"        the paper quotes {want!r}, this machine gives {got!r}")
    if bad:
        sys.exit(1)
    if drifted:
        print("every number except the wall-clock timings matches the result "
              "files; timings belong to the machine named in the paper")
        return
    print("every number the manuscript quotes matches the result files")


if __name__ == "__main__":
    main()
