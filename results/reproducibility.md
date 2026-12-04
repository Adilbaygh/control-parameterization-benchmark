# Reproducibility across environments

This file is written by `code/compare_runs.py`; no number in it is typed
by hand. It compares the result files currently in `results/` against the
archived run in `results/reference_runs/linux-py3.11-numpy2.4.4`.

## The two environments

| | this run | archived run |
|---|---|---|
| platform | Windows-10-10.0.19045-SP0 | Linux-6.18.44-fc-v24-x86_64-with-glibc2.39 |
| Python | 3.13.5 | 3.11.15 |
| NumPy | 2.5.3 | 2.4.4 |
| SciPy | 1.18.1 | 1.17.1 |
| run at (UTC) | 2026-09-09T11:44:53Z | 2026-09-08T21:41:41Z |

Wall-clock timings are **not** compared: they belong to the machine that
produced them. Everything else must agree.

## Self-tests

| test | this run | archived run | agreement |
|---|---|---|---|
| `rk4_grid_independence` | 1.038059e-14 | 1.038059e-14 | identical |
| `p1_exact_cost` | 3.173309e-10 | 3.173309e-10 | identical |
| `p2_exact_terminal` | 0.000000e+00 | 0.000000e+00 | identical |
| `p3_zero_demand` | 0.000000e+00 | 0.000000e+00 | identical |

## P3 reference

* this run &nbsp; `0.12025668592112608`
* archived &nbsp; `0.12025668592073217`
* matching significant digits: **11.5**

## Result tables

Two thresholds are applied. Values below 1e-09 are at the
integrator's or the solver's own floor and have no significant digits
left to agree in. Trajectory errors are held to a second, coarser
threshold — the *solution resolution*, quoted under each table: near an
optimum the cost is quadratic in the solution, so a cost that agrees to
an absolute delta pins the solution down only to about the square root
of that delta. Both counts appear in the last column.

### `p1_convergence.csv` — 24 rows, 8 of them with the cost error already at the floor

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 10.5 | PWL M=12 | 0 |
| `horizon` | 24 | identical | — | 0 |
| `err_cost` | 16 | 2.7 | PWL M=12 | 0 |
| `err_u_L2` | 16 | 3.0 | PWL M=12 | 0 |
| `err_u_Linf` | 16 | 1.7 | PWL M=12 | 0 |
| `err_x_L2` | 14 | 1.6 | PWC M=24 | 2 |
| `err_x_Linf` | 16 | 1.4 | PWL M=12 | 0 |
| `max_abs_u` | 16 | 4.5 | PWC M=24 | 0 |
| `max_abs_rate` | 0 | — | — | 16 |
| `box_violation` | 0 | — | — | 16 |
| `rate_violation` | 0 | — | — | 16 |
| `terminal_violation` | 0 | — | — | 16 |

Solver counters differ: `nit` by at most 0, `nfev` by at most 0, `success` by at most 0.

Solution resolution between the two runs: **3.5e-06** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

Rows excluded from the derived columns (cost error at the floor): PWL M=24, PWL M=32, SLCP M=6, SLCP M=8, SLCP M=12, SLCP M=16, SLCP M=24, SLCP M=32.

### `p2_convergence.csv` — 24 rows

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 11.7 | SLCP M=16 | 0 |
| `horizon` | 24 | 11.7 | SLCP M=16 | 0 |
| `err_cost` | 24 | 8.1 | PWC M=32 | 0 |
| `err_horizon` | 24 | 8.1 | PWC M=32 | 0 |
| `err_switch` | 24 | 9.0 | PWC M=32 | 0 |
| `err_u_L2` | 24 | 11.3 | PWC M=32 | 0 |
| `err_u_Linf` | 24 | 10.5 | SLCP M=16 | 0 |
| `err_x_L2` | 24 | 9.5 | PWC M=32 | 0 |
| `err_x_Linf` | 24 | 9.5 | PWC M=32 | 0 |
| `max_abs_u` | 24 | 13.2 | SLCP M=16 | 0 |
| `max_abs_rate` | 0 | — | — | 24 |
| `box_violation` | 7 | 10.3 | SLCP M=16 | 17 |
| `rate_violation` | 0 | — | — | 24 |
| `terminal_violation` | 0 | — | — | 24 |

Solver counters differ: `nit` by at most 1, `nfev` by at most 33, `success` by at most 0.

Solution resolution between the two runs: **2.0e-06** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

### `p3_convergence.csv` — 24 rows

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 11.8 | PWL M=16 | 0 |
| `horizon` | 24 | identical | — | 0 |
| `err_cost` | 24 | 7.6 | PWL M=32 | 0 |
| `max_abs_u` | 24 | 6.7 | PWL M=16 | 0 |
| `max_abs_rate` | 24 | 6.1 | PWL M=16 | 0 |
| `box_violation` | 0 | — | — | 24 |
| `rate_violation` | 2 | 6.5 | SLCP M=32 | 22 |
| `terminal_violation` | 0 | — | — | 24 |

Solver counters differ: `nit` by at most 0, `nfev` by at most 0, `success` by at most 0.

Solution resolution between the two runs: **4.3e-07** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

## Summary

| file | costs & horizons | cost-derived errors | trajectory errors | solution resolution |
|---|---|---|---|---|
| `p1_convergence.csv` | 10.5 | 2.7 | 1.4 | 3.5e-06 |
| `p2_convergence.csv` | 11.7 | 8.1 | 9.5 | 2.0e-06 |
| `p3_convergence.csv` | 11.8 | 7.6 | identical | 4.3e-07 |

Read the table as *matching significant digits, worst case over all rows*.

What this says:

* **Costs and horizons agree to at least 10.5 significant
  digits** on every row of every problem, across two operating systems, two
  CPython minor versions and two NumPy/SciPy releases. That is the number the
  manuscript rests on: it is the quantity each scheme is being judged by.
* Error measures derived from the cost agree to 7-9 digits on P2 and P3. On P1
  they agree to fewer, because there the errors themselves are within a few
  decades of the floor: an error of 1e-11 has no digits left to reproduce.
* Trajectory L2 and Linf errors are limited by the solution resolution quoted
  above, not by the agreement of the cost. Near an optimum the cost is
  quadratic in the solution, so costs matching to ~1e-11 absolute fix the
  solution only to ~1e-6. Trajectory errors of that size are reported to one
  or two significant figures in the manuscript, and are not claimed to more.
* Solver iteration counts are identical on P1 and P3; on P2, whose free
  horizon makes the NLP harder, `nit` differs by at most one.

Nothing in the study's conclusions depends on a digit that does not
reproduce: the three findings are separations of one to six orders of
magnitude.

