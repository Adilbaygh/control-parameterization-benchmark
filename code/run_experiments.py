"""Produce every number the manuscript reports.

    python run_experiments.py

Writes into ``../results``:

    environment.json      interpreter, libraries and machine of this run
    selftests.json        the four checks below, and their thresholds
    p1_convergence.csv    error vs number of decision variables, all schemes
    p2_convergence.csv        "
    p3_convergence.csv        "
    p3_reference.json     the refinement sequence that defines the P3 reference
    p3_node_sweep.csv     violation and cost against the constraint-node count
    trajectories.npz      state and control on a dense grid, for the figures
    summary.json          the headline numbers quoted in the abstract

The script aborts before doing any work if a self-test fails.  There is no
randomness anywhere: no seed is needed and none is set.

Wall-clock timings belong to the machine named in ``environment.json``.  A
different machine will differ in the timings and must agree in every other
number.
"""

from __future__ import annotations

import csv
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np
import scipy

import problems as P
import schemes as S

RESULTS = Path(__file__).resolve().parent.parent / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

# --- experiment grid --------------------------------------------------------
M_GRID = [2, 4, 6, 8, 12, 16, 24, 32]
TIMING_REPEATS = 3
N_DENSE = 4001

# RK4 substeps per unit of normalised time, per problem.  Chosen so that the
# integration error is far below the parameterisation error being measured;
# self-test 1 checks that claim.
N_STEPS = {"P1_LQR": 800, "P2_MinTime": 400, "P3_DelayedIntegrator": 200}

# P3 has no closed form.  Its reference is a refinement sequence of the
# baseline scheme; the last entry is the reference and the change from the
# previous entry is the reference uncertainty.
P3_REFERENCE_GRID = [32, 48, 64, 96]

# The obvious objection to the inter-node excursion of Section 4.3 is "impose
# the constraint at more nodes".  This sweep answers it: for the Legendre
# parameterisation on P3, hold the order fixed and vary the number of
# constraint nodes Q, measuring the violation on the dense grid each time.
# P2's optimal control switches at t_s = T*/2, which is a mesh point of the
# piecewise-constant scheme when M is even and interior to an interval when it
# is odd.  The two cases are reported separately because the difference is the
# paper's point: a basis that contains the optimum is not merely more accurate.
PARITY_M = [3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33]

NODE_SWEEP_M = [16, 24, 32]
NODE_SWEEP_MULT = [2, 4, 8, 16, 32]


# ---------------------------------------------------------------------------
def environment():
    return {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "machine": platform.machine(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# ---------------------------------------------------------------------------
# self-tests -- the script stops if any of these fails
# ---------------------------------------------------------------------------
def self_tests():
    checks = []

    # 1. the RK4 grid is fine enough that halving the step does not move the
    #    cost of a fixed control by more than the tolerance
    p1 = P.P1_LQR()
    par = S.SLCP(6)
    c = np.array([-0.5, 0.3, -0.1, 0.02, -0.003, 0.0004])
    _, j_coarse, _, _ = S._propagate(p1, par, c, p1.T, N_STEPS["P1_LQR"])
    _, j_fine, _, _ = S._propagate(p1, par, c, p1.T, 2 * N_STEPS["P1_LQR"])
    checks.append(_check("rk4_grid_independence", abs(j_coarse - j_fine), 1e-12))

    # 2. the analytic P1 solution satisfies its own dynamics and reproduces
    #    the analytic cost when integrated numerically
    t = np.linspace(0.0, p1.T, 20001)
    x = p1.exact_state(t)[:, 0]
    u = p1.exact_control(t)
    j = np.trapezoid(0.5 * (x**2 + u**2), t)
    checks.append(_check("p1_exact_cost", abs(j - p1.exact_cost), 1e-9))

    # 3. the analytic P2 bang-bang control drives the state to the origin
    p2 = P.P2_MinTime()
    xT = p2.exact_state(np.array([p2.exact_horizon]))[0]
    checks.append(_check("p2_exact_terminal", float(np.max(np.abs(xT))), 1e-12))

    # 4. with the demand switched off, the P3 optimum is the zero control and
    #    a zero cost -- the problem is driven only by the offtake step
    p3_quiet = P.P3_DelayedIntegrator()
    p3_quiet.meta = dict(p3_quiet.meta, d_step=0.0)
    r = S.solve(p3_quiet, S.SLCP(6), n_steps=N_STEPS["P3_DelayedIntegrator"])
    checks.append(_check("p3_zero_demand", abs(r.cost), 1e-10))

    # 5. the same grid-independence test on the problem that has jumps in it:
    #    P3 carries a step in the demand and a jump in the delayed control, and
    #    RK4 loses its order across either unless the step grid is cut there.
    #    A fixed control's cost must therefore not move with n_s.  This is the
    #    check that distinguishes a correct integrator from one that merely
    #    looks convergent on a smooth problem; breakpoint_study.py measures
    #    what a uniform grid does to the same control.
    p3 = P.P3_DelayedIntegrator()
    par3 = S.PWL(6)
    c3 = np.array([0.0, 0.08, 0.16, 0.22, 0.26, 0.28, 0.29])
    costs = [S._propagate(p3, par3, c3, p3.T, n)[1] for n in (100, 200, 400)]
    checks.append(_check("p3_grid_independence",
                         float(max(costs) - min(costs)), 1e-6))

    return checks


def _check(name, value, threshold):
    ok = bool(value <= threshold)
    return {"name": name, "value": float(value), "threshold": float(threshold), "ok": ok}


# ---------------------------------------------------------------------------
# errors
# ---------------------------------------------------------------------------
def _errors_vs_exact(problem, param, result):
    """L2 and Linf errors of the control and the state against the exact one."""
    s = np.linspace(0.0, 1.0, N_DENSE)
    T = result.horizon
    _, t, x, u = S.trajectory(problem, param, result.c, T, n_steps=N_DENSE - 1)
    ue = problem.exact_control(t)
    xe = problem.exact_state(t)
    du = u - ue
    dx = x - xe
    w = t[-1] - t[0]
    return {
        "err_u_L2": float(np.sqrt(np.trapezoid(du**2, t) / w)),
        "err_u_Linf": float(np.max(np.abs(du))),
        "err_x_L2": float(np.sqrt(np.trapezoid(np.sum(dx**2, axis=1), t) / w)),
        "err_x_Linf": float(np.max(np.abs(dx))),
    }


def _switch_estimate(problem, param, c, T):
    """First sign change of the control, in physical time."""
    s = np.linspace(0.0, 1.0, N_DENSE)
    u = np.atleast_1d(param.control(c, s))
    sign = np.sign(u)
    idx = np.where(np.diff(sign) != 0)[0]
    if idx.size == 0:
        return float("nan")
    i = idx[0]
    # linear interpolation of the zero crossing
    s0, s1, u0, u1 = s[i], s[i + 1], u[i], u[i + 1]
    frac = 0.0 if u1 == u0 else -u0 / (u1 - u0)
    return float((s0 + frac * (s1 - s0)) * T)


# ---------------------------------------------------------------------------
def run_problem(problem, m_grid, reference_cost=None):
    rows = []
    n_steps = N_STEPS[problem.name]
    for M in m_grid:
        for cls in (S.SLCP, S.PWC, S.PWL):
            param = cls(M)
            secs = []
            result = None
            for _ in range(TIMING_REPEATS):
                r = S.solve(problem, param, n_steps=n_steps, n_dense=N_DENSE)
                secs.append(r.seconds)
                result = r
            row = {
                "problem": problem.name,
                "scheme": cls.key,
                "M": M,
                "n_params": result.n_params,
                "success": int(result.success),
                "nit": result.nit,
                "nfev": result.nfev,
                "seconds_median": float(np.median(secs)),
                "seconds_min": float(np.min(secs)),
                "cost": result.cost,
                "horizon": result.horizon,
                "max_abs_u": result.max_abs_u,
                "max_abs_rate": result.max_abs_rate,
                "box_violation": result.max_box_violation,
                "rate_violation": result.max_rate_violation,
                "terminal_violation": result.max_terminal_violation,
            }
            if problem.has_exact:
                row["cost_ref"] = problem.exact_cost
                row["err_cost"] = abs(result.cost - problem.exact_cost)
                row.update(_errors_vs_exact(problem, param, result))
                if problem.free_time:
                    row["err_horizon"] = abs(result.horizon - problem.exact_horizon)
                    ts = _switch_estimate(problem, param, result.c, result.horizon)
                    row["switch_time"] = ts
                    row["err_switch"] = abs(ts - problem.exact_switch)
            elif reference_cost is not None:
                row["cost_ref"] = reference_cost
                row["err_cost"] = abs(result.cost - reference_cost)
            rows.append(row)
            print(
                f"  {problem.name:22s} {cls.key:4s} M={M:3d} "
                f"J={result.cost:.10f} err={row.get('err_cost', float('nan')):.3e} "
                f"t={row['seconds_median']:.3f}s",
                flush=True,
            )
    return rows


def p3_reference(problem):
    seq = []
    n_steps = N_STEPS[problem.name]
    for M in P3_REFERENCE_GRID:
        r = S.solve(problem, S.PWL(M), n_steps=n_steps, maxiter=500, n_dense=N_DENSE)
        seq.append({"M": M, "cost": r.cost, "nit": r.nit, "success": int(r.success),
                    "max_abs_rate": r.max_abs_rate, "seconds": r.seconds})
        print(f"  reference PWL M={M:3d} J={r.cost:.10f}", flush=True)
    ref = seq[-1]["cost"]
    tail = [e["cost"] for e in seq[-3:]]
    unc = float(max(tail) - min(tail))  # spread over the last three grids
    return ref, unc, seq


def node_sweep(problem, reference_cost):
    """Violation and cost against the number of constraint nodes, SLCP only."""
    rows = []
    n_steps = N_STEPS[problem.name]
    R = problem.du_bound
    for M in NODE_SWEEP_M:
        for mult in NODE_SWEEP_MULT:
            Q = max(mult * M, 40)
            r = S.solve(problem, S.SLCP(M), n_nodes=Q, n_steps=n_steps,
                        n_dense=N_DENSE)
            rows.append({
                "problem": problem.name, "scheme": "SLCP", "M": M,
                "n_params": r.n_params, "Q": Q, "nodes_per_dof": Q / r.n_params,
                "success": int(r.success), "nit": r.nit,
                "max_abs_rate": r.max_abs_rate,
                "rate_violation": r.max_rate_violation,
                "violation_pct_of_R": 100.0 * r.max_rate_violation / R,
                "cost": r.cost, "err_cost": abs(r.cost - reference_cost),
                "seconds": r.seconds,
            })
            print(f"  node sweep  M={M:3d} Q={Q:5d}  max|du/dt|={r.max_abs_rate:.6f}"
                  f"  viol={r.max_rate_violation:.3e} ({rows[-1]['violation_pct_of_R']:.2f}% of R)"
                  f"  J={r.cost:.9f}", flush=True)
    return rows


def tolerance_sweep(problem):
    """P1 only: what sets the plateau of the Legendre expansion?

    The cost error of SLCP stops falling at about 1e-11 and stays there from
    M = 6 to M = 32.  Two things could hold it: the fixed-step integrator or
    the point at which the solver stops.  Halving the step and tightening the
    tolerance separate the two.
    """
    rows = []
    base = N_STEPS[problem.name]
    for M in (6, 12):
        for n_steps in (base, 2 * base):
            for ftol in (1e-10, 1e-12, 1e-14):
                r = S.solve(problem, S.SLCP(M), n_steps=n_steps, ftol=ftol,
                            n_dense=N_DENSE)
                rows.append({
                    "problem": problem.name, "scheme": "SLCP", "M": M,
                    "n_params": r.n_params, "n_steps": n_steps, "ftol": ftol,
                    "success": int(r.success), "nit": r.nit,
                    "cost": r.cost,
                    "err_cost": abs(r.cost - problem.exact_cost),
                    "seconds": r.seconds,
                })
                print(f"  tolerance  M={M:3d} n_steps={n_steps:5d} ftol={ftol:.0e}"
                      f"  |J-J*|={rows[-1]['err_cost']:.3e}  nit={r.nit}",
                      flush=True)
    return rows


def _transition_band(c, T, M, level=0.5):
    """Where a piecewise-constant bang-bang control leaves -1 and reaches +1.

    A single "switch time" is the wrong quantity for this scheme.  On an odd
    mesh the optimum is k intervals at -1, one interval at (nearly) zero and
    k intervals at +1, so the control has *two* transitions and there is a
    whole interval between them on which it is neither.  Reading one sign
    change off a dense grid returns whichever of the two the search meets
    first, and which one that is depends on the sign of a coefficient that is
    numerically zero -- so the figure jumps between the two ends from one M to
    the next and measures the estimator, not the scheme.

    What is well defined is the band itself, read straight off the mesh:

        t_minus   the end of the last interval on which u <= -level
        t_plus    the start of the first later interval on which u >= +level

    For an even mesh the two coincide at the mesh point that carries the
    switch.  Returns (t_minus, t_plus, centre, width) in physical time.
    """
    c = np.asarray(c, dtype=float).ravel()
    h = T / M
    lo = [i for i, v in enumerate(c) if v <= -level]
    hi = [i for i, v in enumerate(c) if v >= level]
    if not lo or not hi or min(hi) <= max(lo):
        return (float("nan"),) * 4
    t_minus = (max(lo) + 1) * h          # the -1 block ends here
    t_plus = min(hi) * h                 # the +1 block starts here
    return t_minus, t_plus, 0.5 * (t_minus + t_plus), t_plus - t_minus


def parity_sweep(problem):
    """P2 only: the piecewise-constant mesh at even and at odd order.

    The switch of the time-optimal control lies at the midpoint of the
    horizon.  For even M the mesh has a node there, so the basis contains the
    optimum exactly; for odd M it does not, and the scheme converges like any
    other local parameterisation.

    For odd M the optimum is known in closed form -- k intervals at -1, one at
    zero, k at +1, with M = 2k+1 -- which gives the horizon

        T_M = 2M / sqrt(M^2 - 1) = 2 + 1/M^2 + O(M^-4)

    and the band ends sqrt((M-1)/(M+1)) and sqrt((M+1)/(M-1)).  The solve
    below does not use any of that; the column `err_horizon_vs_formula` is
    how far the computed horizon lands from it.
    """
    rows = []
    n_steps = N_STEPS[problem.name]
    for M in PARITY_M:
        r = S.solve(problem, S.PWC(M), n_steps=n_steps, n_dense=N_DENSE)
        tm, tp, tc, width = _transition_band(r.c, r.horizon, M)
        t_star = problem.exact_switch
        formula = 2.0 * M / math.sqrt(M * M - 1.0) if M % 2 else 2.0
        rows.append({
            "problem": problem.name, "scheme": "PWC", "M": M,
            "n_params": r.n_params, "parity": "even" if M % 2 == 0 else "odd",
            "success": int(r.success), "nit": r.nit,
            "horizon": r.horizon, "err_horizon": abs(r.horizon - 2.0),
            "err_horizon_vs_formula": abs(r.horizon - formula),
            "t_minus": tm, "t_plus": tp, "t_centre": tc, "band_width": width,
            "err_t_minus": abs(tm - t_star), "err_t_plus": abs(tp - t_star),
            "err_t_centre": abs(tc - t_star),
            "max_terminal_violation": r.max_terminal_violation,
            "seconds": r.seconds,
        })
        print(f"  parity  M={M:3d} {rows[-1]['parity']:4s}  T={r.horizon:.12f}"
              f"  |T-T*|={rows[-1]['err_horizon']:.3e}"
              f"  band=[{tm:.6f}, {tp:.6f}]", flush=True)
    return rows


def write_csv(path, rows):
    if not rows:
        return
    keys = sorted({k for r in rows for k in r})
    head = ["problem", "scheme", "M", "n_params"]
    keys = head + [k for k in keys if k not in head]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ---------------------------------------------------------------------------
def main():
    env = environment()
    print("environment:", env["platform"], "| python", env["python"],
          "| numpy", env["numpy"], "| scipy", env["scipy"])
    (RESULTS / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")

    print("\nself-tests")
    checks = self_tests()
    for c in checks:
        print(f"  {c['name']:26s} {c['value']:.3e}  threshold {c['threshold']:.1e}  "
              f"{'ok' if c['ok'] else 'FAILED'}")
    (RESULTS / "selftests.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    if not all(c["ok"] for c in checks):
        raise SystemExit("a self-test failed; no results were written")

    summary = {"environment": env, "self_tests": checks,
               "M_grid": M_GRID, "timing_repeats": TIMING_REPEATS,
               "rk4_substeps": N_STEPS, "n_dense": N_DENSE}

    print("\nP1 -- scalar LQR (closed form)")
    p1 = P.P1_LQR()
    rows1 = run_problem(p1, M_GRID)
    write_csv(RESULTS / "p1_convergence.csv", rows1)

    print("\nP2 -- minimum-time double integrator (bang-bang, free horizon)")
    p2 = P.P2_MinTime()
    rows2 = run_problem(p2, M_GRID)
    write_csv(RESULTS / "p2_convergence.csv", rows2)

    print("\nP3 -- reference refinement")
    p3 = P.P3_DelayedIntegrator()
    ref, unc, seq = p3_reference(p3)
    (RESULTS / "p3_reference.json").write_text(
        json.dumps({"reference_cost": ref, "reference_uncertainty": unc,
                    "sequence": seq, "grid": P3_REFERENCE_GRID}, indent=2),
        encoding="utf-8")
    print(f"  reference J = {ref:.10f}  (change from previous grid {unc:.2e})")

    print("\nP3 -- delayed integrator with a rate limit")
    rows3 = run_problem(p3, M_GRID, reference_cost=ref)
    write_csv(RESULTS / "p3_convergence.csv", rows3)

    print("\nP1 -- what holds the Legendre plateau: the step or the tolerance?")
    rows_tol = tolerance_sweep(p1)
    write_csv(RESULTS / "p1_tolerance.csv", rows_tol)

    print("\nP2 -- does the mesh contain the switch?  (PWC, even and odd M)")
    rows_par = parity_sweep(p2)
    write_csv(RESULTS / "p2_parity.csv", rows_par)

    print("\nP3 -- constraint nodes vs the inter-node excursion (SLCP)")
    rows4 = node_sweep(p3, ref)
    write_csv(RESULTS / "p3_node_sweep.csv", rows4)

    # trajectories for the figures
    traj = {}
    for problem, M in ((p1, 6), (p2, 16), (p3, 24)):
        n = N_STEPS[problem.name]
        for cls in (S.SLCP, S.PWC, S.PWL):
            param = cls(M)
            r = S.solve(problem, param, n_steps=n, n_dense=N_DENSE)
            s, t, x, u = S.trajectory(problem, param, r.c, r.horizon, n_steps=N_DENSE - 1)
            key = f"{problem.name}_{cls.key}"
            traj[key + "_t"] = t
            traj[key + "_x"] = x
            traj[key + "_u"] = u
            if problem.du_bound is not None and cls in (S.SLCP, S.PWL):
                traj[key + "_du"] = np.atleast_1d(param.dcontrol(r.c, s)) / r.horizon
        if problem.has_exact:
            t = traj[f"{problem.name}_SLCP_t"]
            traj[f"{problem.name}_exact_u"] = problem.exact_control(t)
            traj[f"{problem.name}_exact_x"] = problem.exact_state(t)
    np.savez(RESULTS / "trajectories.npz", **traj)

    def pick4(M, mult):
        Q = max(mult * M, 40)
        for r in rows4:
            if r["M"] == M and r["Q"] == Q:
                return r
        return {}
    summary["P3_node_sweep"] = {
        f"M{M}_mult{mult}": {k: pick4(M, mult).get(k) for k in
                             ("Q", "max_abs_rate", "rate_violation",
                              "violation_pct_of_R", "cost")}
        for M in NODE_SWEEP_M for mult in NODE_SWEEP_MULT}
    summary["P3_reference_cost"] = ref
    summary["P3_reference_uncertainty"] = unc
    summary["headline"] = _headline(rows1, rows2, rows3)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nheadline numbers")
    for k, v in summary["headline"].items():
        print(f"  {k}: {v}")
    print(f"\nwritten to {RESULTS}")


def _headline(rows1, rows2, rows3):
    def pick(rows, scheme, M, key):
        for r in rows:
            if r["scheme"] == scheme and r["M"] == M:
                return r.get(key)
        return None

    return {
        "P1_err_cost_SLCP_M6": pick(rows1, "SLCP", 6, "err_cost"),
        "P1_err_cost_PWC_M6": pick(rows1, "PWC", 6, "err_cost"),
        "P1_err_cost_PWC_M32": pick(rows1, "PWC", 32, "err_cost"),
        "P2_err_horizon_SLCP_M16": pick(rows2, "SLCP", 16, "err_horizon"),
        "P2_err_horizon_PWC_M16": pick(rows2, "PWC", 16, "err_horizon"),
        "P2_err_horizon_PWL_M16": pick(rows2, "PWL", 16, "err_horizon"),
        "P3_rate_violation_SLCP_M24": pick(rows3, "SLCP", 24, "rate_violation"),
        "P3_rate_violation_PWL_M24": pick(rows3, "PWL", 24, "rate_violation"),
        "P3_max_abs_rate_PWC_M24": pick(rows3, "PWC", 24, "max_abs_rate"),
        "P3_err_cost_SLCP_M16": pick(rows3, "SLCP", 16, "err_cost"),
        "P3_err_cost_PWC_M16": pick(rows3, "PWC", 16, "err_cost"),
        "P3_err_cost_PWL_M16": pick(rows3, "PWL", 16, "err_cost"),
    }


def main_one(name):
    """Re-run a single experiment and rewrite only its own result file."""
    if name == "parity":
        rows = parity_sweep(P.P2_MinTime())
        write_csv(RESULTS / "p2_parity.csv", rows)
        print(f"\nwritten to {RESULTS / 'p2_parity.csv'}")
        return 0
    if name == "tolerance":
        rows = tolerance_sweep(P.P1_LQR())
        write_csv(RESULTS / "p1_tolerance.csv", rows)
        print(f"\nwritten to {RESULTS / 'p1_tolerance.csv'}")
        return 0
    print(f"unknown experiment: {name}; known: parity, tolerance")
    return 2


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main_one(sys.argv[1]))
    main()
