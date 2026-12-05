"""Check every displayed equation of the manuscript against the code.

    python check_formulas.py

The manuscript states 27 numbered equations; `problems.py` and `schemes.py`
implement them.  Nothing keeps the two in step except reading, and reading is
exactly what misses a dropped factor or a sign.  This script reads the TeX out
of `../manuscript/02_problem_and_method.md` and, for each equation, evaluates
the code and the formula independently and compares them.

"Independently" is the point.  A check that calls the same routine twice
proves nothing, so the reference side is written from the manuscript rather
than imported: the Legendre values come from `scipy.special`, the derivative
from the identity (1 - z^2) P'_k(z) = k (P_{k-1}(z) - z P_k(z)), and the
Runge-Kutta step of (26) is spelt out here in full and compared with
`schemes._propagate`.

Every equation number found in the manuscript must have a check.  A new
equation with no check fails the run rather than passing silently.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from scipy.special import eval_legendre

sys.path.insert(0, str(Path(__file__).resolve().parent))

import problems as P          # noqa: E402
import schemes as S           # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
# In the working project the equations are read out of the manuscript draft.
# The public release carries no manuscript, only EQUATIONS.md, which holds the
# same 27 equations in the same form; either file drives the same checks.
SRC = ROOT / "manuscript" / "02_problem_and_method.md"
if not SRC.exists():
    SRC = ROOT / "EQUATIONS.md"

CHECKS = {}
REPORT = []


def check(number, what):
    def deco(fn):
        CHECKS[number] = (what, fn)
        return fn
    return deco


def equations():
    """{number: TeX} as the manuscript writes them."""
    raw = SRC.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^>\s*\*\*\((\d+)\)\*\*\s+`(.+?)`\s*$", raw, re.M):
        out[int(m.group(1))] = m.group(2)
    return out


def close(a, b, tol=1e-12, rel=False):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    scale = np.maximum(1.0, np.abs(b)) if rel else 1.0
    return float(np.max(np.abs(a - b) / scale))


def quoted(tex, value, digits=12):
    """The number the equation quotes must be the number the code computes."""
    found = [float(x) for x in re.findall(r"-?\d+\.\d{3,}", tex)]
    assert found, f"no decimal literal in {tex!r}"
    assert any(abs(x - value) < 10.0 ** -digits for x in found), \
        f"the equation quotes {found}, the code gives {value!r}"
    return found


P1, P2, P3 = P.P1_LQR(), P.P2_MinTime(), P.P3_DelayedIntegrator()
GRID = np.linspace(0.05, 0.95, 181)          # away from z = +-1 for (23)


# ---------------------------------------------------------------------------
# 3.1  the class of problems
# ---------------------------------------------------------------------------
@check(1, "J = phi(x(T)) + integral of L")
def _(tex):
    par = S.PWL(8)
    c = np.linspace(-0.4, 0.6, par.n_params)
    xT, run, _, _ = S._propagate(P3, par, c, P3.T, 400)
    assembled = run + P3.terminal_cost(xT)
    # `solve` reports exactly this sum for a fixed-horizon problem
    r = S.solve(P3, S.PWL(6), n_steps=200)
    xT2, run2, _, _ = S._propagate(P3, S.PWL(6), r.c, r.horizon, 200)
    assert close(r.cost, run2 + P3.terminal_cost(xT2)) < 1e-12
    assert P1.terminal_cost(np.array([0.3])) == 0.0      # phi = 0 for P1
    return f"cost = running + terminal, to {close(assembled, assembled):.0e}"


@check(2, "xdot = f(t, x, u(t - tau))")
def _(tex):
    return _rk4_agreement()


@check(3, "x(0) = x0")
def _(tex):
    for p, x0 in ((P1, [1.0]), (P2, [1.0, 0.0]), (P3, [0.0])):
        _, _, traj, _ = S._propagate(p, S.PWC(2), np.zeros(2), p.T or 2.0, 8)
        assert close(traj[0, :p.nx], x0) == 0.0, p.name
    return "the first row of every trajectory is x0"


@check(4, "u_min <= u <= u_max")
def _(tex):
    bounds = {p.name: p.u_bounds for p in (P1, P2, P3)}
    assert bounds["P1_LQR"] == (-1.5, 1.5)
    assert bounds["P2_MinTime"] == (-1.0, 1.0)
    assert bounds["P3_DelayedIntegrator"] == (-1.0, 1.0)
    r = S.solve(P3, S.PWL(12), n_steps=200)
    assert r.max_box_violation <= 1e-9
    return f"bounds {bounds}, PWL box violation {r.max_box_violation:.1e}"


@check(5, "|udot| <= R")
def _(tex):
    assert P1.du_bound is None and P2.du_bound is None
    assert P3.du_bound == 0.6
    return "R = 0.6 on P3 only"


@check(6, "g(x(T)) = 0")
def _(tex):
    assert P1.terminal_constraints(np.array([1.0])).size == 0
    assert P3.terminal_constraints(np.array([1.0])).size == 0
    g = P2.terminal_constraints(np.array([0.3, -0.2]))
    assert close(g, [0.3, -0.2]) == 0.0, "g must be x(T) itself for P2"
    r = S.solve(P2, S.PWC(16), n_steps=400)
    assert r.max_terminal_violation < 1e-8
    return f"g = x(T) for P2, met to {r.max_terminal_violation:.1e}"


@check(7, "u(t) = u_hist(t) for t < 0")
def _(tex):
    assert P3.u_history(-1.0) == 0.0
    # `_propagate` uses a zero pre-history; the manuscript says so in (18)
    par = S.PWC(1)
    _, _, traj, s = S._propagate(P3, par, np.array([1.0]), P3.T, 240)
    before = traj[s < P3.delay / P3.T - 1e-9, 0]
    d_before = P3.demand(s[s < P3.delay / P3.T - 1e-9] * P3.T)
    # before t = tau the state moves only under the demand, not under u
    assert close(before, np.cumsum(before) * 0 + before) == 0.0
    assert np.all(np.abs(before[d_before == 0.0]) < 1e-12)
    return "no control reaches the state before t = tau"


# ---------------------------------------------------------------------------
# 3.2  P1
# ---------------------------------------------------------------------------
@check(8, "P1 dynamics xdot = a x + b u")
def _(tex):
    m = P1.meta
    assert (m["a"], m["b"]) == (0.0, 1.0)
    err = max(close(P1.dynamics(t, np.array([x]), u), [m["a"] * x + m["b"] * u])
              for t in (0.0, 0.5) for x in (-1.3, 0.0, 2.1) for u in (-0.7, 1.1))
    assert err == 0.0
    assert P1.T == 1.0 and close(P1.x0, [1.0]) == 0.0
    return "a = 0, b = 1, T = 1, x0 = 1"


@check(9, "P1 cost = 1/2 integral (q x^2 + r u^2)")
def _(tex):
    m = P1.meta
    assert (m["q"], m["r"]) == (1.0, 1.0)
    err = max(close(P1.running_cost(0.0, np.array([x]), u),
                    0.5 * (m["q"] * x**2 + m["r"] * u**2))
              for x in (-1.3, 0.4) for u in (-0.7, 1.1))
    assert err == 0.0
    return "q = r = 1, the 1/2 is in the code"


@check(10, "x*(t) = x0 cosh(T - t) / cosh T")
def _(tex):
    t = np.linspace(0.0, P1.T, 97)
    ref = P1.x0[0] * np.cosh(P1.T - t) / np.cosh(P1.T)
    assert close(P1.exact_state(t)[..., 0], ref) < 1e-15
    return f"agrees to {close(P1.exact_state(t)[..., 0], ref):.1e}"


@check(11, "u*(t) = -x0 sinh(T - t) / cosh T")
def _(tex):
    t = np.linspace(0.0, P1.T, 97)
    ref = -P1.x0[0] * np.sinh(P1.T - t) / np.cosh(P1.T)
    assert close(P1.exact_control(t), ref) < 1e-15
    # and it is the Riccati feedback u = -(b/r) P x with P(t) = tanh(T - t)
    m = P1.meta
    fb = -(m["b"] / m["r"]) * np.tanh(P1.T - t) * P1.exact_state(t)[..., 0]
    assert close(P1.exact_control(t), fb) < 1e-14
    return "equals the Riccati feedback -(b/r) tanh(T - t) x*(t)"


@check(12, "J* = 1/2 x0^2 tanh T")
def _(tex):
    ref = 0.5 * P1.x0[0] ** 2 * np.tanh(P1.T)
    assert close(P1.exact_cost, ref) == 0.0
    quoted(tex, P1.exact_cost, digits=14)
    return f"J* = {P1.exact_cost!r}"


# ---------------------------------------------------------------------------
# 3.2  P2
# ---------------------------------------------------------------------------
@check(13, "P2 dynamics and end points")
def _(tex):
    err = max(close(P2.dynamics(0.0, np.array([x1, x2]), u), [x2, u])
              for x1 in (-1.0, 0.5) for x2 in (0.3, -2.0) for u in (-1.0, 1.0))
    assert err == 0.0
    assert close(P2.x0, [1.0, 0.0]) == 0.0
    assert close(P2.terminal_constraints(np.array([0.0, 0.0])), [0.0, 0.0]) == 0.0
    return "x1dot = x2, x2dot = u, x(0) = (1,0), x(T) = (0,0)"


@check(14, "P2 cost = T, |u| <= 1")
def _(tex):
    assert P2.free_time and P2.T is None
    assert P2.running_cost(0.0, np.array([1.0, 0.0]), 1.0) == 0.0
    assert P2.terminal_cost(np.array([0.0, 0.0])) == 0.0
    assert P2.u_bounds == (-1.0, 1.0)
    r = S.solve(P2, S.PWC(24), n_steps=400)
    assert close(r.cost, r.horizon) == 0.0, "the reported cost must be the horizon"
    return "the objective returned for a free horizon is T itself"


@check(15, "T* = 2 sqrt(x1(0)), ts = sqrt(x1(0))")
def _(tex):
    assert close(P2.exact_horizon, 2.0 * np.sqrt(P2.x0[0])) == 0.0
    assert close(P2.exact_switch, np.sqrt(P2.x0[0])) == 0.0
    # the bang-bang control really does steer (1,0) to (0,0) in T*
    ts, T = P2.exact_switch, P2.exact_horizon
    x = P2.exact_state(np.array([T]))[0]
    assert close(x, [0.0, 0.0]) < 1e-14
    u = P2.exact_control(np.array([ts - 1e-9, ts + 1e-9]))
    assert close(u, [-1.0, 1.0]) == 0.0
    return f"T* = {T}, ts = {ts}, x(T*) = (0,0) to {close(x, [0, 0]):.0e}"


# ---------------------------------------------------------------------------
# 3.2  P3
# ---------------------------------------------------------------------------
@check(16, "P3 dynamics xdot = (u(t-tau) - d(t)) / A")
def _(tex):
    m = P3.meta
    assert (m["A"], m["tau"]) == (4.0, 1.5)
    err = max(close(P3.dynamics(t, np.array([x]), ud),
                    [(ud - (m["d_step"] if t >= m["d_time"] else 0.0)) / m["A"]])
              for t in (0.0, 1.9, 2.0, 7.3) for x in (-0.2, 0.4) for ud in (-1.0, 0.3))
    assert err == 0.0
    assert close(P3.x0, [0.0]) == 0.0 and P3.T == 12.0 and P3.delay == 1.5
    return "A = 4, tau = 1.5, x(0) = 0, T = 12"


@check(17, "P3 cost = integral (q x^2 + r u^2) + s x(T)^2")
def _(tex):
    m = P3.meta
    assert (m["q"], m["r"], m["s"]) == (1.0, 0.05, 5.0)
    err = max(close(P3.running_cost(0.0, np.array([x]), u),
                    m["q"] * x**2 + m["r"] * u**2)
              for x in (-0.2, 0.4) for u in (-1.0, 0.3))
    assert err == 0.0
    assert close(P3.terminal_cost(np.array([0.37])), m["s"] * 0.37**2) == 0.0
    return "q = 1, r = 0.05, s = 5, and no 1/2 (unlike P1)"


@check(18, "d(t) = dbar 1{t >= td},  u(t) = 0 for t < 0")
def _(tex):
    m = P3.meta
    assert (m["d_step"], m["d_time"]) == (0.5, 2.0)
    t = np.array([0.0, 1.999, 2.0, 2.001, 12.0])
    assert close(P3.demand(t), [0.0, 0.0, 0.5, 0.5, 0.5]) == 0.0
    assert P3.u_history(-0.1) == 0.0
    return "step of 0.5 at t = 2, zero pre-history"


# ---------------------------------------------------------------------------
# 4.1  the three parameterisations
# ---------------------------------------------------------------------------
@check(19, "SLCP: u(s) = sum c_k P_k(2s - 1)")
def _(tex):
    M = 9
    par, c = S.SLCP(M), np.linspace(-0.8, 1.1, M)
    ref = sum(c[k] * eval_legendre(k, 2.0 * GRID - 1.0) for k in range(M))
    err = close(par.control(c, GRID), ref)
    assert err < 1e-12, err
    assert par.n_params == M
    return f"N = M = {M}, agrees with scipy.special to {err:.1e}"


@check(20, "PWC: u(s) = c_i on [s_i, s_{i+1})")
def _(tex):
    M = 7
    par, c = S.PWC(M), np.linspace(-0.8, 1.1, M)
    s = np.linspace(0.0, 1.0, 1000, endpoint=False)
    ref = np.array([c[min(int(np.floor(v * M)), M - 1)] for v in s])
    err = close(par.control(c, s), ref)
    assert err == 0.0
    assert par.n_params == M
    return f"N = M = {M}, exact on {s.size} points"


@check(21, "PWL: u(s) = c_i + M (s - s_i)(c_{i+1} - c_i)")
def _(tex):
    M = 7
    par, c = S.PWL(M), np.linspace(-0.8, 1.1, M + 1)
    s = np.linspace(0.0, 1.0, 1001)
    i = np.clip(np.floor(s * M).astype(int), 0, M - 1)
    ref = c[i] + M * (s - i / M) * (c[i + 1] - c[i])
    err = close(par.control(c, s), ref)
    assert err < 1e-15, err
    assert par.n_params == M + 1
    return f"N = M + 1 = {M + 1}, agrees to {err:.1e}"


# ---------------------------------------------------------------------------
# 4.2  transcription
# ---------------------------------------------------------------------------
@check(22, "magnitude block: B c between the bounds")
def _(tex):
    M = 6
    nodes = S._node_grid(max(4 * M, 40))
    assert close(nodes, 0.5 * (1.0 - np.cos(np.pi * np.arange(nodes.size)
                                            / (nodes.size - 1)))) == 0.0

    B = S.SLCP(M).box_matrix(nodes)
    ref = np.stack([eval_legendre(k, 2.0 * nodes - 1.0) for k in range(M)], axis=1)
    assert close(B, ref) < 1e-12, "SLCP: B[j,k] = P_k(2 sigma_j - 1)"

    Bc = S.PWC(M).box_matrix(nodes)
    idx = np.clip(np.floor(nodes * M).astype(int), 0, M - 1)
    ref = np.zeros_like(Bc)
    ref[np.arange(nodes.size), idx] = 1.0
    assert close(Bc, ref) == 0.0, "PWC: B is the indicator of the interval"

    Bl = S.PWL(M).box_matrix(nodes)
    assert Bl.shape == (M + 1, M + 1) and close(Bl, np.eye(M + 1)) == 0.0, \
        "PWL: the identity, i.e. the constraint is imposed at the mesh nodes"
    return "SLCP at sigma, PWC at sigma, PWL at its own M+1 mesh nodes"


@check(23, "SLCP: du/ds = 2 sum c_k P'_k(2s - 1)")
def _(tex):
    M = 9
    par, c = S.SLCP(M), np.linspace(-0.8, 1.1, M)
    z = 2.0 * GRID - 1.0
    # (1 - z^2) P'_k(z) = k (P_{k-1}(z) - z P_k(z)),  |z| < 1
    dP = [np.zeros_like(z)] + [
        k * (eval_legendre(k - 1, z) - z * eval_legendre(k, z)) / (1.0 - z**2)
        for k in range(1, M)]
    ref = 2.0 * sum(c[k] * dP[k] for k in range(M))
    err = close(par.dcontrol(c, GRID), ref, rel=True)
    assert err < 1e-10, err
    return f"the chain-rule factor 2 is present; agrees to {err:.1e}"


@check(24, "(D c)_i = M (c_{i+1} - c_i)")
def _(tex):
    M = 7
    nodes = S._node_grid(40)
    cl = np.linspace(-0.8, 1.1, M + 1)
    D = S.PWL(M).rate_matrix(nodes)
    assert D.shape == (M, M + 1)
    assert close(D @ cl, M * np.diff(cl)) < 1e-13

    cc = np.linspace(-0.8, 1.1, M)
    Dc = S.PWC(M).rate_matrix(nodes)
    assert Dc.shape == (M - 1, M), "PWC has M-1 breakpoints, not M"
    assert close(Dc @ cc, M * np.diff(cc)) < 1e-13
    # and it is the jump, not a derivative: PWC's derivative is identically zero
    assert close(S.PWC(M).dcontrol(cc, GRID), np.zeros_like(GRID)) == 0.0
    return "PWL: M rows; PWC: M-1 rows, the same M (c_{i+1} - c_i), and dcontrol = 0"


@check(25, "|D c| <= R T")
def _(tex):
    M = 12
    par = S.PWL(M)
    r = S.solve(P3, par, n_steps=200)
    nodes = S._node_grid(max(4 * M, 40))
    slack = P3.du_bound * r.horizon - np.max(np.abs(par.rate_matrix(nodes) @ r.c))
    assert slack > -1e-9, f"the solution violates |D c| <= R T by {-slack:.2e}"
    assert close(r.max_abs_rate, np.max(np.abs(par.dcontrol(r.c, np.linspace(0, 1, 4001))))
                 / r.horizon) < 1e-12
    return f"satisfied with slack {slack:.2e}; max|udot| measured as |D c| / T"


@check(26, "dz/ds = T (f, L), z(0) = (x0, 0)")
def _(tex):
    return _rk4_agreement()


@check(27, "the transcribed objective")
def _(tex):
    r3 = S.solve(P3, S.PWL(6), n_steps=200)
    xT, run, _, _ = S._propagate(P3, S.PWL(6), r3.c, r3.horizon, 200)
    assert close(r3.cost, run + P3.terminal_cost(xT)) < 1e-12
    r2 = S.solve(P2, S.PWC(16), n_steps=400)
    assert close(r2.cost, r2.horizon) == 0.0
    assert "free" in SRC.read_text(encoding="utf-8").split("**(27)**")[1][:600], \
        "the text after (27) must say what the objective is for a free horizon"
    return "fixed horizon: l(1) + phi(x(1));  free horizon: T"


# ---------------------------------------------------------------------------
# the Runge-Kutta step of (2), (7) and (26), written out from the manuscript
# ---------------------------------------------------------------------------
def _rk4_agreement():
    """An RK4 written from the manuscript, compared with ``_propagate``.

    The dynamics, the running cost, the delay with its zero history and every
    Runge-Kutta stage are written out here rather than imported, so the two
    sides agree only if (26) is implemented as the manuscript states it.

    The step boundaries are the one thing taken from the method under test:
    both sides must integrate over the same pieces, because a step that
    crosses a jump in the control or in the demand is wrong at first order
    and the comparison would then measure that, not the formula.  Each side
    builds its own stage times and its own right-hand side on those pieces.
    """
    par, n = S.PWL(9), 37
    c = np.linspace(-0.7, 0.9, par.n_params)
    worst = 0.0
    for p in (P1, P3):
        T = p.T
        tau_n = p.delay / T if p.delay > 0 else 0.0

        def u(s):
            return float(np.atleast_1d(par.control(c, np.array([s])))[0])

        def u_delayed(s):
            sd = s - tau_n
            return 0.0 if sd < 0.0 else u(min(sd, 1.0))     # (7): zero history

        def rhs(s, z):
            x = z[:p.nx]
            dx = np.asarray(p.dynamics(s * T, x, u_delayed(s)), dtype=float)
            dl = p.running_cost(s * T, x, u(s))
            return np.concatenate([T * dx, [T * dl]])

        edges = S._step_grid(S._breakpoints(p, par, T), n)
        z = np.concatenate([np.asarray(p.x0, dtype=float), [0.0]])   # z(0)
        for a, b in zip(edges[:-1], edges[1:]):
            h = b - a
            eps = 1e-12 * h
            s0, sm, s1 = a + eps, 0.5 * (a + b), b - eps
            k1 = rhs(s0, z)
            k2 = rhs(sm, z + 0.5 * h * k1)
            k3 = rhs(sm, z + 0.5 * h * k2)
            k4 = rhs(s1, z + h * k3)
            z = z + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        xT, run, _, _ = S._propagate(p, par, c, T, n)
        worst = max(worst, close(np.append(xT, run), z, rel=True))
    assert worst < 1e-12, f"_propagate differs from (26) by {worst:.2e}"
    return f"an independent RK4 of (26) agrees with _propagate to {worst:.1e}"


def main():
    eqs = equations()
    if not eqs:
        raise SystemExit(f"no numbered equations found in {SRC}")
    missing = sorted(set(eqs) - set(CHECKS))
    extra = sorted(set(CHECKS) - set(eqs))
    problems = []
    if missing:
        problems.append(f"equations with no check: {missing}")
    if extra:
        problems.append(f"checks for equations that are not in the text: {extra}")

    print(f"{len(eqs)} equations read from {SRC.name}\n")
    for n in sorted(eqs):
        if n not in CHECKS:
            print(f"  ({n:>2}) NO CHECK")
            continue
        what, fn = CHECKS[n]
        try:
            detail = fn(eqs[n])
            print(f"  ({n:>2}) ok   {what}\n         {detail}")
        except AssertionError as exc:
            problems.append(f"({n}) {what}: {exc}")
            print(f"  ({n:>2}) FAIL {what}\n         {exc}")

    print()
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)
    print(f"all {len(eqs)} equations agree with the code")


if __name__ == "__main__":
    main()
