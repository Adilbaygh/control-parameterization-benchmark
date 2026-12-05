"""Three direct transcription schemes for the benchmark problems.

Both schemes parameterise the *control* and integrate the state exactly the
same way, so that a difference in the reported error is a difference between
the parameterisations and not between two integrators or two solvers.

    SLCP   shifted-Legendre control parameterisation
    PWC    piecewise-constant control on a uniform mesh (the usual baseline)
    PWL    piecewise-linear control on a uniform mesh

Shared machinery
----------------
*  time is normalised to s in [0, 1]; the physical time is t = s T, where T is
   fixed for P1 and P3 and a decision variable for P2;
*  the state and the running cost are propagated together by classical RK4
   with a fixed number of substeps per unit of normalised time, so the
   quadrature of the cost and the integration of the dynamics use one grid;
*  an input delay is handled by the method of steps: the control is a
   *function* in both schemes, so u(t - tau) is evaluated directly and no
   interpolation of stored samples is involved;
*  the control box and the control-rate limit are linear in the decision
   vector for both schemes, and their Jacobians are supplied to the solver in
   closed form;
*  the NLP is solved by SLSQP.

Determinism: there is no randomness anywhere.  Initial guesses are fixed
constants declared in ``initial_guess``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.polynomial import legendre as L
from scipy.optimize import minimize

__all__ = ["SLCP", "PWC", "PWL", "solve", "SolveResult"]

RK4_SUBSTEPS_PER_UNIT = 200  # RK4 substeps per unit of normalised time


# ---------------------------------------------------------------------------
# control parameterisations
# ---------------------------------------------------------------------------
class SLCP:
    """u(s) = sum_{k<M} c_k P_k(2s - 1), s in [0, 1], P_k Legendre."""

    key = "SLCP"
    label = "Shifted-Legendre"

    def __init__(self, M: int):
        if M < 1:
            raise ValueError("M must be >= 1")
        self.M = M

    n_params = property(lambda self: self.M)

    # --- basis ---------------------------------------------------------
    def _basis(self, s):
        """Value matrix B with B[j, k] = P_k(2 s_j - 1)."""
        s = np.atleast_1d(np.asarray(s, dtype=float))
        out = np.empty((s.size, self.M))
        for k in range(self.M):
            coef = np.zeros(k + 1)
            coef[k] = 1.0
            out[:, k] = L.legval(2.0 * s - 1.0, coef)
        return out

    def _dbasis(self, s):
        """Derivative matrix D with D[j, k] = d/ds P_k(2 s_j - 1)."""
        s = np.atleast_1d(np.asarray(s, dtype=float))
        out = np.empty((s.size, self.M))
        for k in range(self.M):
            coef = np.zeros(k + 1)
            coef[k] = 1.0
            dcoef = L.legder(coef)
            out[:, k] = 2.0 * L.legval(2.0 * s - 1.0, dcoef) if dcoef.size else 0.0
        return out

    # --- evaluation -----------------------------------------------------
    def control(self, c, s):
        scalar = np.isscalar(s)
        v = self._basis(s) @ np.asarray(c, dtype=float)
        return float(v[0]) if scalar else v

    def dcontrol(self, c, s):
        scalar = np.isscalar(s)
        v = self._dbasis(s) @ np.asarray(c, dtype=float)
        return float(v[0]) if scalar else v

    # --- linear constraint blocks --------------------------------------
    def box_matrix(self, nodes):
        return self._basis(nodes)

    def rate_matrix(self, nodes):
        return self._dbasis(nodes)

    def breakpoints(self):
        """Normalised times where this basis is not smooth: none, it is a
        polynomial."""
        return np.empty(0)

    def initial_guess(self):
        c = np.zeros(self.M)
        c[0] = 0.0
        return c


class PWC:
    """u(s) = c_i on [i/M, (i+1)/M), the standard first-order baseline."""

    key = "PWC"
    label = "Piecewise-constant"

    def __init__(self, M: int):
        if M < 1:
            raise ValueError("M must be >= 1")
        self.M = M

    n_params = property(lambda self: self.M)

    def _index(self, s):
        s = np.atleast_1d(np.asarray(s, dtype=float))
        idx = np.floor(s * self.M).astype(int)
        return np.clip(idx, 0, self.M - 1)

    def control(self, c, s):
        scalar = np.isscalar(s)
        c = np.asarray(c, dtype=float)
        v = c[self._index(s)]
        return float(v[0]) if scalar else v

    def dcontrol(self, c, s):
        # zero inside every interval; the jumps are handled by rate_matrix
        s = np.atleast_1d(np.asarray(s, dtype=float))
        return np.zeros(s.size)

    def box_matrix(self, nodes):
        nodes = np.atleast_1d(np.asarray(nodes, dtype=float))
        B = np.zeros((nodes.size, self.M))
        B[np.arange(nodes.size), self._index(nodes)] = 1.0
        return B

    def rate_matrix(self, nodes):
        """Forward differences between successive intervals, scaled to a rate.

        The nodes are ignored: a piecewise-constant control has no derivative,
        and the constraint that a solver can impose is on the jump between
        successive intervals.  Dividing by the interval width 1/M turns the
        jump into the rate that the jump represents, so that the limit passed
        by ``solve`` is the same number for both schemes.
        """
        D = np.zeros((self.M - 1, self.M))
        for i in range(self.M - 1):
            D[i, i] = -float(self.M)
            D[i, i + 1] = float(self.M)
        return D

    def breakpoints(self):
        """The mesh points, where the control jumps."""
        return np.arange(1, self.M) / float(self.M)

    def initial_guess(self):
        return np.zeros(self.M)


class PWL:
    """u(s) linear between M+1 equally spaced nodes.

    The parameterisation matters here for a reason that is not about accuracy.
    A piecewise-linear control attains its extremes at the nodes and has a
    piecewise-constant derivative, so **both** path constraints of this study
    -- the box on u and the limit on du/dt -- are imposed exactly by finitely
    many linear inequalities, with nothing left to violate between the nodes.
    """

    key = "PWL"
    label = "Piecewise-linear"

    def __init__(self, M: int):
        if M < 1:
            raise ValueError("M must be >= 1")
        self.M = M
        self.nodes = np.linspace(0.0, 1.0, M + 1)

    n_params = property(lambda self: self.M + 1)

    def control(self, c, s):
        scalar = np.isscalar(s)
        v = np.interp(np.atleast_1d(np.asarray(s, dtype=float)), self.nodes,
                      np.asarray(c, dtype=float))
        return float(v[0]) if scalar else v

    def dcontrol(self, c, s):
        c = np.asarray(c, dtype=float)
        s = np.atleast_1d(np.asarray(s, dtype=float))
        idx = np.clip(np.floor(s * self.M).astype(int), 0, self.M - 1)
        return (c[idx + 1] - c[idx]) * self.M

    def box_matrix(self, nodes):
        """Identity: a piecewise-linear function attains its extremes at nodes,
        so bounding the node values bounds the function everywhere."""
        return np.eye(self.M + 1)

    def rate_matrix(self, nodes):
        D = np.zeros((self.M, self.M + 1))
        for i in range(self.M):
            D[i, i] = -float(self.M)
            D[i, i + 1] = float(self.M)
        return D

    def breakpoints(self):
        """The mesh points, where the slope of the control jumps."""
        return np.arange(1, self.M) / float(self.M)

    def initial_guess(self):
        return np.zeros(self.M + 1)


# ---------------------------------------------------------------------------
# propagation
# ---------------------------------------------------------------------------
def _breakpoints(problem, param, T):
    """Normalised times in [0, 1] at which the integrand is not smooth.

    Three things can break smoothness: the parameterisation itself (a
    piecewise-constant control jumps at its mesh, a piecewise-linear one
    changes slope there), the same mesh seen through the input delay, and a
    jump in the dynamics (the demand step of P3).  A Runge-Kutta step that
    straddles one of these is wrong at first order in the step, which is far
    larger than the error the method is supposed to make, so the integrator
    splits the interval here instead of stepping over it.
    """
    bps = {0.0, 1.0}
    mesh = np.atleast_1d(param.breakpoints())
    bps.update(float(b) for b in mesh)

    tau_n = problem.delay / T if problem.delay > 0 else 0.0
    if tau_n > 0.0:
        if tau_n < 1.0:
            bps.add(float(tau_n))          # the control history ends here
        for b in mesh:
            shifted = float(b) + tau_n
            if shifted < 1.0:
                bps.add(shifted)

    for t in problem.dynamics_breakpoints():
        sb = float(t) / T
        if 0.0 < sb < 1.0:
            bps.add(sb)

    out = np.array(sorted(b for b in bps if 0.0 <= b <= 1.0))
    # drop points that coincide to within rounding, so no interval is empty
    keep = np.concatenate([[True], np.diff(out) > 1e-12])
    return out[keep]


def _step_grid(bps, n_steps):
    """Step boundaries: no step crosses a breakpoint, about `n_steps` in all."""
    edges = [bps[0]]
    for a, b in zip(bps[:-1], bps[1:]):
        k = max(1, int(round((b - a) * n_steps)))
        edges.extend(a + (b - a) * np.arange(1, k + 1) / k)
    out = np.array(edges)
    out[-1] = bps[-1]
    return out


def _propagate(problem, param, c, T, n_steps):
    """RK4 on the augmented state [x; running cost], in normalised time.

    The grid is uniform inside each smooth piece and never steps over a
    breakpoint; `_breakpoints` says where those are.  Stage times at the two
    ends of a step are nudged a relative 1e-12 into its interior, so a stage
    always takes the control and the dynamics of the piece it belongs to and
    never the value from the other side of a jump.

    The control does not depend on the state, so every value the RK4 stages
    need is known before the loop starts: they are evaluated once, vectorised,
    over all 3*n stage times.  This is what makes the finite-difference
    gradients of the NLP affordable, and it changes no result.

    Returns (x(1), running cost, trajectory, step boundaries in normalised
    time).  The trajectory has one row per step boundary.
    """
    tau_n = problem.delay / T if problem.delay > 0 else 0.0

    edges = _step_grid(_breakpoints(problem, param, T), n_steps)
    a, b = edges[:-1], edges[1:]
    n = a.size
    hs = b - a
    inset = 1e-12 * hs
    stages = np.concatenate([a + inset, 0.5 * (a + b), b - inset])

    u_now = np.atleast_1d(param.control(c, stages))
    if tau_n > 0.0:
        sd = stages - tau_n
        u_dyn = np.where(sd < 0.0,
                         problem.u_history(0.0),
                         np.atleast_1d(param.control(c, np.clip(sd, 0.0, 1.0))))
    else:
        u_dyn = u_now
    t_stage = stages * T

    u_now = u_now.reshape(3, n)
    u_dyn = u_dyn.reshape(3, n)
    t_stage = t_stage.reshape(3, n)

    dyn = problem.dynamics
    run = problem.running_cost
    nx = problem.nx

    z = np.concatenate([np.asarray(problem.x0, dtype=float), [0.0]])
    traj = np.empty((n + 1, nx + 1))
    traj[0] = z

    def rhs(stage, i, z):
        x = z[:nx]
        dx = np.asarray(dyn(t_stage[stage, i], x, u_dyn[stage, i]), dtype=float)
        dl = run(t_stage[stage, i], x, u_now[stage, i])
        out = np.empty(nx + 1)
        out[:nx] = T * dx
        out[nx] = T * dl
        return out

    for i in range(n):
        h = hs[i]
        k1 = rhs(0, i, z)
        k2 = rhs(1, i, z + 0.5 * h * k1)
        k3 = rhs(1, i, z + 0.5 * h * k2)
        k4 = rhs(2, i, z + h * k3)
        z = z + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        traj[i + 1] = z
    return z[:nx], z[nx], traj, edges


# ---------------------------------------------------------------------------
# NLP assembly and solve
# ---------------------------------------------------------------------------
@dataclass
class SolveResult:
    problem: str
    scheme: str
    M: int
    n_params: int
    success: bool
    status: int
    message: str
    nit: int
    nfev: int
    cost: float
    horizon: float
    c: np.ndarray
    seconds: float
    max_box_violation: float
    max_rate_violation: float
    max_terminal_violation: float
    max_abs_u: float = 0.0
    max_abs_rate: float = 0.0
    n_steps: int = 0


def _node_grid(n_nodes):
    """Chebyshev-Gauss-Lobatto nodes mapped to [0, 1], plus the endpoints."""
    k = np.arange(n_nodes)
    return 0.5 * (1.0 - np.cos(np.pi * k / (n_nodes - 1)))


def solve(problem, param, *, n_nodes=None, maxiter=300, ftol=1e-10, T_fixed=None,
          n_steps=None, n_dense=4001):
    """Solve one problem with one parameterisation.

    Returns a :class:`SolveResult`.  The wall-clock time recorded is for the
    solver call only and belongs to the machine that ran it.
    """
    import time

    M = param.M
    free_T = problem.free_time and T_fixed is None
    n_nodes = n_nodes or max(4 * M, 40)
    nodes = _node_grid(n_nodes)

    umin, umax = problem.u_bounds
    B = param.box_matrix(nodes)
    Dm = param.rate_matrix(nodes) if problem.du_bound is not None else None

    def split(z):
        if free_T:
            return z[:-1], float(z[-1])
        return z, (T_fixed if T_fixed is not None else problem.T)

    n_steps = int(n_steps or RK4_SUBSTEPS_PER_UNIT)

    def objective(z):
        c, T = split(z)
        xT, run, _, _ = _propagate(problem, param, c, T, n_steps)
        if problem.free_time:
            return T
        return run + problem.terminal_cost(xT)

    cons = []
    # control box: umax - B c >= 0 and B c - umin >= 0
    cons.append({"type": "ineq", "fun": lambda z: umax - B @ split(z)[0], "jac": lambda z: _pad(-B, z, free_T)})
    cons.append({"type": "ineq", "fun": lambda z: B @ split(z)[0] - umin, "jac": lambda z: _pad(B, z, free_T)})

    if Dm is not None:
        R = problem.du_bound

        def rate_hi(z):
            c, T = split(z)
            return R - (Dm @ c) / T

        def rate_lo(z):
            c, T = split(z)
            return (Dm @ c) / T + R

        cons.append({"type": "ineq", "fun": rate_hi})
        cons.append({"type": "ineq", "fun": rate_lo})

    if problem.terminal_constraints(np.asarray(problem.x0, dtype=float)).size:
        def terminal(z):
            c, T = split(z)
            xT, _, _, _ = _propagate(problem, param, c, T, n_steps)
            return problem.terminal_constraints(xT)

        cons.append({"type": "eq", "fun": terminal})

    z0 = param.initial_guess()
    bounds = None
    if free_T:
        n_c = z0.size
        z0 = np.concatenate([z0, [problem.meta.get("T_guess", 1.0)]])
        bounds = [(None, None)] * n_c + [(1e-3, None)]

    t0 = time.perf_counter()
    res = minimize(
        objective,
        z0,
        method="SLSQP",
        bounds=bounds,
        constraints=cons,
        options={"maxiter": maxiter, "ftol": ftol},
    )
    seconds = time.perf_counter() - t0

    c, T = split(res.x)
    xT, run, _, _ = _propagate(problem, param, c, T, n_steps)

    # Feasibility is re-checked on a dense grid, not on the nodes the solver
    # was given.  A global polynomial can satisfy a path constraint at every
    # collocation node and violate it between them; that gap is a result, not
    # an artefact, and it must be measured where the constraint actually lives.
    dense = np.linspace(0.0, 1.0, n_dense)
    u_dense = np.atleast_1d(param.control(c, dense))
    box_viol = float(max(0.0, np.max(u_dense - umax), np.max(umin - u_dense)))
    if problem.du_bound is not None:
        if isinstance(param, (SLCP, PWL)):
            rate = np.atleast_1d(param.dcontrol(c, dense)) / T
        else:
            # a piecewise-constant control has no derivative; the quantity the
            # constraint bounds is the jump between successive intervals,
            # expressed as a rate
            rate = np.diff(c) * param.M / T
        rate_viol = float(max(0.0, np.max(np.abs(rate)) - problem.du_bound))
        max_rate = float(np.max(np.abs(rate)))
    else:
        rate_viol = 0.0
        max_rate = 0.0
    g = problem.terminal_constraints(xT)
    term_viol = float(np.max(np.abs(g))) if g.size else 0.0

    cost = T if problem.free_time else run + problem.terminal_cost(xT)

    return SolveResult(
        problem=problem.name,
        scheme=param.key,
        M=M,
        n_params=int(res.x.size),
        success=bool(res.success),
        status=int(res.status),
        message=str(res.message),
        nit=int(res.nit),
        nfev=int(res.nfev),
        cost=float(cost),
        horizon=float(T),
        c=np.asarray(c, dtype=float),
        seconds=float(seconds),
        max_box_violation=box_viol,
        max_rate_violation=rate_viol,
        max_terminal_violation=term_viol,
        max_abs_u=float(np.max(np.abs(u_dense))),
        max_abs_rate=max_rate,
        n_steps=int(n_steps),
    )


def _pad(A, z, free_T):
    if not free_T:
        return A
    return np.hstack([A, np.zeros((A.shape[0], 1))])


def trajectory(problem, param, c, T, n_steps=None):
    """Return (s, t, x, u) on the propagation grid, for figures and errors.

    The grid is the integrator's own: uniform inside each smooth piece, with
    a boundary wherever the control or the dynamics jump.  It is returned
    rather than assumed, because it is no longer a single linspace.
    """
    n_steps = n_steps or int(RK4_SUBSTEPS_PER_UNIT)
    _, _, traj, s = _propagate(problem, param, c, T, n_steps)
    u = param.control(c, s)
    return s, s * T, traj[:, :-1], np.atleast_1d(u)
