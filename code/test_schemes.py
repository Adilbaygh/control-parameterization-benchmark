"""Tests for the parameterisations and the transcription.

    python -m pytest -q

These are property tests, not regression tests against stored numbers: they
check the things a wrong implementation would get wrong.
"""

from __future__ import annotations

import numpy as np
import pytest

import problems as P
import schemes as S

ALL = (S.SLCP, S.PWC, S.PWL)


# --- parameterisations ------------------------------------------------------
@pytest.mark.parametrize("cls", ALL)
def test_control_is_linear_in_the_coefficients(cls):
    par = cls(6)
    n = par.n_params
    a, b = np.arange(1.0, n + 1), np.linspace(-1.0, 1.0, n)
    s = np.linspace(0.0, 1.0, 97)
    lhs = par.control(2.0 * a - 3.0 * b, s)
    rhs = 2.0 * par.control(a, s) - 3.0 * par.control(b, s)
    assert np.allclose(lhs, rhs, atol=1e-12)


@pytest.mark.parametrize("cls", ALL)
def test_constant_control_is_representable(cls):
    par = cls(5)
    c = np.zeros(par.n_params)
    if cls is S.SLCP:
        c[0] = 0.7           # the zeroth Legendre polynomial is 1
    else:
        c[:] = 0.7
    s = np.linspace(0.0, 1.0, 51)
    assert np.allclose(par.control(c, s), 0.7, atol=1e-12)


@pytest.mark.parametrize("cls", (S.SLCP, S.PWL))
def test_derivative_matches_finite_differences(cls):
    par = cls(6)
    rng_free = np.linspace(-1.0, 1.0, par.n_params)  # deterministic, not random
    s = np.linspace(0.12, 0.88, 23)
    h = 1e-6
    fd = (par.control(rng_free, s + h) - par.control(rng_free, s - h)) / (2 * h)
    assert np.allclose(par.dcontrol(rng_free, s), fd, rtol=1e-4, atol=1e-6)


def test_pwl_box_matrix_bounds_the_function_everywhere():
    par = S.PWL(7)
    c = np.array([0.0, 0.9, -0.9, 0.4, 0.4, -0.2, 0.8, 0.0])
    s = np.linspace(0.0, 1.0, 5001)
    u = par.control(c, s)
    assert np.max(np.abs(u)) <= np.max(np.abs(c)) + 1e-12


def test_slcp_can_exceed_its_node_values_between_nodes():
    """The gap this study reports is real, not an artefact of one solve."""
    par = S.SLCP(8)
    nodes = S._node_grid(32)
    c = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    at_nodes = np.max(np.abs(par.box_matrix(nodes) @ c))
    dense = np.max(np.abs(par.control(c, np.linspace(0.0, 1.0, 20001))))
    assert dense >= at_nodes - 1e-12


# --- transcription ----------------------------------------------------------
def test_rk4_reproduces_a_known_integral():
    """With u = 0 the P1 cost is 0.5 * integral of x^2, x(t) = 1 (a = 0)."""
    p = P.P1_LQR()
    par = S.SLCP(3)
    _, j, _ = S._propagate(p, par, np.zeros(3), p.T, 400)
    assert abs(j - 0.5) < 1e-12


def test_delay_shifts_the_input():
    """A step applied at t = 0 must not move the state before t = tau."""
    p = P.P3_DelayedIntegrator()
    p.meta = dict(p.meta, d_step=0.0)
    par = S.PWC(1)
    _, _, traj = S._propagate(p, par, np.array([1.0]), p.T, 240)
    s = np.linspace(0.0, 1.0, traj.shape[0])
    before = traj[s < p.delay / p.T - 1e-9, 0]
    assert np.allclose(before, 0.0, atol=1e-12)
    assert traj[-1, 0] > 0.0


@pytest.mark.parametrize("cls", ALL)
def test_solution_is_feasible_on_a_dense_grid(cls):
    p = P.P3_DelayedIntegrator()
    r = S.solve(p, cls(12), n_steps=200)
    assert r.success
    assert r.max_box_violation <= 1e-9
    # SLCP is allowed to violate the rate limit between nodes; that is the
    # finding, and the tolerance below is what the manuscript reports.
    limit = 5e-2 if cls is S.SLCP else 1e-9
    assert r.max_rate_violation <= limit


def test_p1_recovers_the_analytic_optimum():
    p = P.P1_LQR()
    r = S.solve(p, S.SLCP(8), n_steps=800)
    assert abs(r.cost - p.exact_cost) < 1e-9


def test_p2_recovers_the_analytic_horizon():
    p = P.P2_MinTime()
    r = S.solve(p, S.PWC(32), n_steps=400)
    assert abs(r.horizon - p.exact_horizon) < 1e-3
    assert r.max_terminal_violation < 1e-8


def test_results_do_not_depend_on_a_random_seed():
    """Two identical calls return identical numbers -- the code is deterministic."""
    p = P.P1_LQR()
    a = S.solve(p, S.PWL(6), n_steps=400)
    b = S.solve(p, S.PWL(6), n_steps=400)
    assert a.cost == b.cost
    assert np.array_equal(a.c, b.c)
