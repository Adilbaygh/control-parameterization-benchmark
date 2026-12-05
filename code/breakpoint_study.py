"""How much the step grid matters when the integrand jumps.

    python breakpoint_study.py

Writes ../results/breakpoint_study.json.

Runge-Kutta of any order loses that order across a discontinuity, and a
stage that lands exactly on one is worse still: the classical fourth-order
weights give such a stage the weight 1/6, so an error of h*du/6 survives
however small h is made.  `schemes.py` avoids both by cutting [0, 1] at every
breakpoint of the control, of the exogenous demand and of their delayed
images, and by nudging the stage times at the two ends of a step a relative
1e-12 into its interior.

This script measures what that buys, by integrating the same fixed controls
twice: once with `schemes._propagate`, and once with a plain uniform-grid RK4
written out in full below -- the integrator without the splitting.  Nothing
here is fitted or tuned; the two functions differ only in where they put
their steps and their stage times.

Two measurements:

  P3  a fixed piecewise-linear control, cost at six values of n_s.  The
      exogenous demand steps at t_d = 2 of T = 12, so s = 1/6, which is
      interior to a step for most n_s.  Reported: the spread of the cost over
      n_s, which is what a grid-independence self-test sees, and the error at
      the n_s this study actually uses.

  P2  the exact bang-bang control as a piecewise-constant parameterisation of
      order 2, whose switch at s = 1/2 is a grid point of every uniform grid
      used here, so a stage lands on the jump.  Reported: the largest
      component of |x(T)|, which the analytic solution puts at zero.

A third measurement guards the other two: on P1, where neither the control
nor the dynamics jumps anywhere, the two integrators must agree to rounding.
They do, to 1.7e-16, so the differences below are the breakpoints and not two
different integrators.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import problems as P
import schemes as S

RESULTS = Path(__file__).resolve().parent.parent / "results"
N_GRID = [100, 150, 200, 300, 400, 600]
# the substep counts run_experiments.py actually uses, per problem
N_PRODUCTION = {"P3_DelayedIntegrator": 200, "P2_MinTime": 400, "P1_LQR": 800}


# --------------------------------------------------------------------------- #
# the integrator without the splitting, written out in full
# --------------------------------------------------------------------------- #
def propagate_uniform(problem, param, c, T, n_steps):
    """Classical RK4 on a single uniform grid over [0, 1].

    Deliberately plain: n_steps equal steps, stage times exactly at the step
    ends and midpoint, no knowledge of where anything jumps.  This is the
    reference for "what the breakpoint splitting is worth".
    """
    tau_n = problem.delay / T if problem.delay > 0 else 0.0
    h = 1.0 / n_steps
    nx = problem.nx
    z = np.concatenate([np.asarray(problem.x0, dtype=float), [0.0]])

    def u_at(s):
        s = np.asarray(s, dtype=float)
        return float(np.atleast_1d(param.control(c, np.clip(s, 0.0, 1.0)))[0])

    def u_delayed(s):
        if tau_n <= 0.0:
            return u_at(s)
        sd = s - tau_n
        return problem.u_history(0.0) if sd < 0.0 else u_at(sd)

    def rhs(s, z):
        x = z[:nx]
        dx = np.asarray(problem.dynamics(s * T, x, u_delayed(s)), dtype=float)
        dl = problem.running_cost(s * T, x, u_at(s))
        out = np.empty(nx + 1)
        out[:nx] = T * dx
        out[nx] = T * dl
        return out

    for i in range(n_steps):
        s0 = i * h
        k1 = rhs(s0, z)
        k2 = rhs(s0 + 0.5 * h, z + 0.5 * h * k1)
        k3 = rhs(s0 + 0.5 * h, z + 0.5 * h * k2)
        k4 = rhs(s0 + h, z + h * k3)
        z = z + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
    return z[:nx], z[nx]


# --------------------------------------------------------------------------- #
def p3_study():
    """Cost of one fixed control at several n_s, split grid and uniform grid."""
    p3 = P.P3_DelayedIntegrator()
    par = S.PWL(6)
    # a fixed, feasible, non-trivial control: |c| <= 1 and |M (c_{i+1} - c_i)|
    # well below R = 0.6 at M = 6
    c = np.array([0.0, 0.08, 0.16, 0.22, 0.26, 0.28, 0.29])
    n_prod = N_PRODUCTION["P3_DelayedIntegrator"]
    grid = sorted(set(N_GRID) | {n_prod, 4 * max(N_GRID)})
    split, plain = [], []
    for n in grid:
        _, j, _, _ = S._propagate(p3, par, c, p3.T, n)
        split.append(float(j))
        _, j2 = propagate_uniform(p3, par, c, p3.T, n)
        plain.append(float(j2))
    converged = split[-1]          # finest split grid
    err_plain = [abs(v - converged) for v in plain]
    i = grid.index(n_prod)
    return {
        "n_steps": grid,
        "n_production": n_prod,
        "cost_split": split,
        "cost_uniform": plain,
        "converged_cost": converged,
        "spread_split": float(max(split) - min(split)),
        "spread_uniform": float(max(plain) - min(plain)),
        "worst_error_uniform": float(max(err_plain)),
        "error_uniform_at_production": float(err_plain[i]),
        "error_split_at_production": float(abs(split[i] - converged)),
    }


def p2_study():
    """Terminal state under the exact bang-bang control, both integrators."""
    p2 = P.P2_MinTime()
    par = S.PWC(2)
    c = np.array([-1.0, 1.0])           # the analytic optimum
    T = p2.exact_horizon                # = 2
    n_prod = N_PRODUCTION["P2_MinTime"]
    grid = sorted(set(N_GRID) | {n_prod})
    split, plain = [], []
    for n in grid:
        xT, _, _, _ = S._propagate(p2, par, c, T, n)
        split.append(float(np.max(np.abs(xT))))
        xT2, _ = propagate_uniform(p2, par, c, T, n)
        plain.append(float(np.max(np.abs(xT2))))
    i = grid.index(n_prod)
    return {
        "n_steps": grid,
        "n_production": n_prod,
        "terminal_split": split,
        "terminal_uniform": plain,
        "worst_split": float(max(split)),
        "worst_uniform": float(max(plain)),
        "split_at_production": float(split[i]),
        "uniform_at_production": float(plain[i]),
    }


def p1_guard():
    """On a problem with no breakpoint anywhere the two integrators agree."""
    p1 = P.P1_LQR()
    par = S.SLCP(6)
    c = np.array([-0.5, 0.3, -0.1, 0.02, -0.003, 0.0004])
    worst = 0.0
    for n in (100, 200, 400, 800):
        _, j1, _, _ = S._propagate(p1, par, c, p1.T, n)
        _, j2 = propagate_uniform(p1, par, c, p1.T, n)
        worst = max(worst, abs(j1 - j2))
    return {"n_steps": [100, 200, 400, 800], "worst_difference": float(worst),
            "threshold": 1e-14, "ok": bool(worst <= 1e-14)}


def main():
    guard = p1_guard()
    out = {"p1_no_breakpoint_guard": guard,
           "p3_fixed_control_cost": p3_study(),
           "p2_exact_bangbang_terminal": p2_study()}

    a = out["p3_fixed_control_cost"]
    b = out["p2_exact_bangbang_terminal"]
    print("P1, no breakpoint: the two integrators differ by at most "
          f"{guard['worst_difference']:.2e}  "
          f"{'ok' if guard['ok'] else 'FAILED'}")
    print(f"\nP3, cost of one fixed PWL control, n_s = {a['n_steps']}")
    print(f"  split grid     spread over n_s      {a['spread_split']:.3e}")
    print(f"  uniform grid   spread over n_s      {a['spread_uniform']:.3e}")
    print(f"  uniform grid   error at n_s = {a['n_production']:<4d}   "
          f"{a['error_uniform_at_production']:.3e}")
    print(f"  split grid     error at n_s = {a['n_production']:<4d}   "
          f"{a['error_split_at_production']:.3e}")
    print("\nP2, |x(T)| under the exact bang-bang control")
    print(f"  split grid     worst over n_s       {b['worst_split']:.3e}")
    print(f"  uniform grid   worst over n_s       {b['worst_uniform']:.3e}")
    print(f"  uniform grid   at n_s = {b['n_production']:<4d}        "
          f"{b['uniform_at_production']:.3e}")
    print(f"  split grid     at n_s = {b['n_production']:<4d}        "
          f"{b['split_at_production']:.3e}")

    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "breakpoint_study.json"
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8",
                    newline="\n")
    print(f"\nwritten to {path}")
    return 0 if guard["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
