"""Benchmark optimal control problems.

Three problems, chosen so that the numerical schemes can be judged against
something that is not itself a numerical solution:

    P1  scalar linear-quadratic regulator     -- closed-form state, control and cost
    P2  minimum-time double integrator        -- closed-form switching time and horizon
    P3  delayed integrator with rate limits   -- no closed form; a refined-grid reference

Nothing here is fitted to data.  Every constant is declared in this file.

References for the closed forms are given in each class docstring; both are
textbook results and are re-derived in the manuscript appendix.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["Problem", "P1_LQR", "P2_MinTime", "P3_DelayedIntegrator", "PROBLEMS"]


@dataclass
class Problem:
    """A fixed- or free-horizon optimal control problem.

    Attributes
    ----------
    name        short identifier used in result files
    nx          state dimension
    T           horizon; ``None`` when the horizon is a decision variable
    x0          initial state
    u_bounds    (u_min, u_max), applied pointwise
    du_bound    limit on |du/dt|; ``None`` when the control rate is unconstrained
    terminal    terminal equality constraints g(x(T)) = 0; ``None`` when free
    """

    name: str
    nx: int
    T: float | None
    x0: np.ndarray
    u_bounds: tuple[float, float]
    du_bound: float | None = None
    free_time: bool = False
    meta: dict = field(default_factory=dict)

    # --- to be overridden -------------------------------------------------
    def dynamics(self, t, x, u):
        raise NotImplementedError

    def running_cost(self, t, x, u):
        raise NotImplementedError

    def terminal_cost(self, xT):
        return 0.0

    def terminal_constraints(self, xT):
        """Return an array that must vanish at the optimum (empty if none)."""
        return np.zeros(0)

    # --- optional exact solution -----------------------------------------
    @property
    def has_exact(self) -> bool:
        return False

    def exact_state(self, t):
        raise NotImplementedError

    def exact_control(self, t):
        raise NotImplementedError

    @property
    def exact_cost(self) -> float:
        raise NotImplementedError

    # --- delay ------------------------------------------------------------
    @property
    def delay(self) -> float:
        return 0.0

    def u_history(self, t):
        """Control value for t < 0 (only used when ``delay`` > 0)."""
        return 0.0

    # --- where the dynamics are not smooth --------------------------------
    def dynamics_breakpoints(self):
        """Times in (0, T) at which the right-hand side jumps.

        Runge-Kutta of any order loses its order across a jump, so the
        integrator splits the interval at these times instead of stepping
        over them.  Only P3 has one: the demand switches on at ``t_d``.
        """
        return ()


# ---------------------------------------------------------------------------
# P1 -- scalar LQR with a closed-form solution
# ---------------------------------------------------------------------------
class P1_LQR(Problem):
    r"""Scalar linear-quadratic regulator.

        minimise  J = 1/2 \int_0^T (q x^2 + r u^2) dt
        subject to  xdot = a x + b u,   x(0) = x0

    With a = 0, b = 1, q = 1, r = 1, T = 1, x0 = 1 the Riccati equation

        -Pdot = q + 2 a P - b^2 P^2 / r = 1 - P^2,   P(T) = 0

    has the solution P(t) = tanh(T - t), whence

        x*(t) = x0 cosh(T - t) / cosh(T)
        u*(t) = -x0 sinh(T - t) / cosh(T)
        J*    = 1/2 x0^2 tanh(T)

    (Standard finite-horizon LQR; see e.g. Bryson & Ho, *Applied Optimal
    Control*, Ch. 5.)  The control bound below is inactive at the optimum --
    max |u*| = |x0| tanh(T) = 0.7616 < 1.5 -- so P1 measures approximation
    accuracy on a smooth problem and nothing else.
    """

    def __init__(self):
        super().__init__(
            name="P1_LQR",
            nx=1,
            T=1.0,
            x0=np.array([1.0]),
            u_bounds=(-1.5, 1.5),
            du_bound=None,
            meta={"a": 0.0, "b": 1.0, "q": 1.0, "r": 1.0},
        )

    def dynamics(self, t, x, u):
        m = self.meta
        return np.array([m["a"] * x[0] + m["b"] * u])

    def running_cost(self, t, x, u):
        m = self.meta
        return 0.5 * (m["q"] * x[0] ** 2 + m["r"] * u**2)

    @property
    def has_exact(self):
        return True

    def exact_state(self, t):
        t = np.asarray(t, dtype=float)
        T = self.T
        return (self.x0[0] * np.cosh(T - t) / np.cosh(T))[..., None]

    def exact_control(self, t):
        t = np.asarray(t, dtype=float)
        T = self.T
        return -self.x0[0] * np.sinh(T - t) / np.cosh(T)

    @property
    def exact_cost(self):
        return 0.5 * self.x0[0] ** 2 * np.tanh(self.T)


# ---------------------------------------------------------------------------
# P2 -- minimum-time double integrator (bang-bang, free horizon)
# ---------------------------------------------------------------------------
class P2_MinTime(Problem):
    r"""Minimum-time double integrator.

        minimise  T
        subject to  x1dot = x2,  x2dot = u,  |u| <= 1,
                    x(0) = (1, 0),  x(T) = (0, 0)

    The time-optimal control is bang-bang with a single switch.  For
    x(0) = (x10, 0) with x10 > 0 the optimum is u = -1 on [0, ts), u = +1 on
    (ts, T] with

        T* = 2 sqrt(x10),   ts = T*/2 = sqrt(x10)

    (Textbook result; see e.g. Athans & Falb, *Optimal Control*, Ch. 7.)
    For x10 = 1 this gives T* = 2 and ts = 1.

    P2 is deliberately adversarial for a global polynomial parameterisation:
    the optimal control is discontinuous.
    """

    def __init__(self):
        super().__init__(
            name="P2_MinTime",
            nx=2,
            T=None,
            x0=np.array([1.0, 0.0]),
            u_bounds=(-1.0, 1.0),
            du_bound=None,
            free_time=True,
            meta={"T_guess": 2.5},
        )

    def dynamics(self, t, x, u):
        return np.array([x[1], u])

    def running_cost(self, t, x, u):
        return 0.0  # the cost is the horizon itself

    def terminal_cost(self, xT):
        return 0.0

    def terminal_constraints(self, xT):
        return np.array([xT[0], xT[1]])

    @property
    def has_exact(self):
        return True

    @property
    def exact_horizon(self):
        return 2.0 * np.sqrt(self.x0[0])

    @property
    def exact_switch(self):
        return np.sqrt(self.x0[0])

    def exact_control(self, t):
        t = np.asarray(t, dtype=float)
        return np.where(t < self.exact_switch, -1.0, 1.0)

    def exact_state(self, t):
        t = np.asarray(t, dtype=float)
        ts, x10 = self.exact_switch, self.x0[0]
        x2 = np.where(t < ts, -t, -ts + (t - ts))
        x1 = np.where(t < ts, x10 - 0.5 * t**2, x10 - 0.5 * ts**2 - ts * (t - ts) + 0.5 * (t - ts) ** 2)
        return np.stack([x1, x2], axis=-1)

    @property
    def exact_cost(self):
        return self.exact_horizon


# ---------------------------------------------------------------------------
# P3 -- delayed integrator with input-rate limit
# ---------------------------------------------------------------------------
class P3_DelayedIntegrator(Problem):
    r"""Level control of a delayed integrator with a rate-limited input.

        minimise  J = \int_0^T (q x^2 + r u^2) dt + s x(T)^2
        subject to  xdot(t) = (u(t - tau) - d(t)) / A,   x(0) = x0
                    |u| <= u_max,   |du/dt| <= R
                    u(t) = 0 for t < 0

    This is the integrator-delay form used for a canal pool: ``x`` is the
    level deviation at the downstream end, ``u`` the head-gate discharge,
    ``d`` a step change in offtake withdrawal, ``A`` the backwater surface
    area and ``tau`` the wave travel time.  All parameter values below are
    *declared design constants* of a synthetic benchmark; they are not
    calibrated to any structure, and no field data is used anywhere in this
    package.

    The rate limit R is what a real gate hoist imposes, and it is the reason
    the problem is included: it is a path constraint on the *derivative* of
    the control, which the two parameterisations impose in different ways.

    No closed form is available.  The reference solution is the scheme's own
    fine-grid solve, refined until the cost changes by less than the
    tolerance recorded in the result file.
    """

    def __init__(self):
        super().__init__(
            name="P3_DelayedIntegrator",
            nx=1,
            T=12.0,
            x0=np.array([0.0]),
            u_bounds=(-1.0, 1.0),
            du_bound=0.6,
            meta={
                "A": 4.0,      # storage area (dimensionless in benchmark units)
                "tau": 1.5,    # input delay
                "q": 1.0,      # level penalty
                "r": 0.05,     # control penalty
                "s": 5.0,      # terminal level penalty
                "d_step": 0.5, # offtake step magnitude
                "d_time": 2.0, # offtake step time
            },
        )

    def dynamics_breakpoints(self):
        return (float(self.meta["d_time"]),)

    def demand(self, t):
        m = self.meta
        return np.where(np.asarray(t) >= m["d_time"], m["d_step"], 0.0)

    def dynamics(self, t, x, u_delayed):
        m = self.meta
        return np.array([(u_delayed - float(self.demand(t))) / m["A"]])

    def running_cost(self, t, x, u):
        m = self.meta
        return m["q"] * x[0] ** 2 + m["r"] * u**2

    def terminal_cost(self, xT):
        return self.meta["s"] * xT[0] ** 2

    @property
    def delay(self):
        return self.meta["tau"]

    def u_history(self, t):
        return 0.0


PROBLEMS = {
    "P1_LQR": P1_LQR,
    "P2_MinTime": P2_MinTime,
    "P3_DelayedIntegrator": P3_DelayedIntegrator,
}
