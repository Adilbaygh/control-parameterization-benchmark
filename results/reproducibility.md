# Reproducibility across environments

This file is written by `code/compare_runs.py`; no number in it is typed
by hand. It compares the result files currently in `results/` against the
archived run in `results/reference_runs/linux_py3.13.18_numpy2.4.4_scipy1.17.1`.

## The two environments

| | this run | archived run |
|---|---|---|
| platform | Windows-10-10.0.19045-SP0 | Linux-6.18.44-fc-v1252-x86_64-with-glibc2.39 |
| Python | 3.13.5 | 3.13.18 |
| NumPy | 2.5.3 | 2.4.4 |
| SciPy | 1.18.1 | 1.17.1 |
| run at (UTC) | 2026-12-05T01:27:58Z | 2026-12-05T00:11:14Z |

Wall-clock timings are **not** compared: they belong to the machine that
produced them. Everything else must agree.

## Self-tests

| test | this run | archived run | agreement |
|---|---|---|---|
| `rk4_grid_independence` | 9.103829e-15 | 9.103829e-15 | identical |
| `p1_exact_cost` | 3.173309e-10 | 3.173309e-10 | identical |
| `p2_exact_terminal` | 0.000000e+00 | 0.000000e+00 | identical |
| `p3_zero_demand` | 0.000000e+00 | 0.000000e+00 | identical |
| `p3_grid_independence` | 1.751425e-09 | 1.751425e-09 | identical |

## P3 reference

* this run &nbsp; `0.12018194995971093`
* archived &nbsp; `0.12018194995977276`
* matching significant digits: **12.3**

## Result tables

Two thresholds are applied. Values below 1e-09 are at the
solver's own stopping level and have no significant digits left to agree
in. Trajectory errors are held to a second, coarser threshold – the
*solution resolution*, quoted under each table. That figure is a scale,
not a bound on the distance between the two solutions: two controls
equally far from the optimum on opposite sides return the same cost.
Where the optimum is known and the cost is quadratic, each run can be
bounded on its own by the square root of twice its own gap, and the two
bounds added; both runs sit at the solver's stopping level, so that sum
is of the order of the square root of the disagreement quoted here. A
trajectory error far below it carries no information about portability.
Both counts appear in the last column.

### `p1_convergence.csv` – 24 rows, 8 of them with the cost error already at the floor

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 10.8 | PWL M=24 | 0 |
| `horizon` | 24 | identical | – | 0 |
| `err_cost` | 16 | 3.0 | PWL M=16 | 0 |
| `err_u_L2` | 16 | 3.3 | PWL M=16 | 0 |
| `err_u_Linf` | 16 | 1.7 | PWL M=12 | 0 |
| `err_x_L2` | 15 | 2.3 | PWC M=16 | 1 |
| `err_x_Linf` | 16 | 1.2 | PWL M=12 | 0 |
| `max_abs_u` | 16 | 4.9 | PWL M=12 | 0 |
| `max_abs_rate` | 0 | – | – | 16 |
| `box_violation` | 0 | – | – | 16 |
| `rate_violation` | 0 | – | – | 16 |
| `terminal_violation` | 0 | – | – | 16 |

Solver counters differ: `nit` by at most 0, `nfev` by at most 0, `success` by at most 0.

Solution resolution between the two runs: **2.6e-06** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

Rows excluded from the derived columns (cost error at the floor): PWL M=24, PWL M=32, SLCP M=6, SLCP M=8, SLCP M=12, SLCP M=16, SLCP M=24, SLCP M=32.

### `p2_convergence.csv` – 24 rows, 8 of them with the cost error already at the floor

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 11.2 | SLCP M=16 | 0 |
| `horizon` | 24 | 11.2 | SLCP M=16 | 0 |
| `err_cost` | 16 | 9.2 | SLCP M=16 | 0 |
| `err_horizon` | 16 | 9.2 | SLCP M=16 | 0 |
| `err_switch` | 16 | 9.1 | PWL M=16 | 0 |
| `err_u_L2` | 16 | 11.7 | SLCP M=16 | 0 |
| `err_u_Linf` | 16 | 10.7 | PWL M=16 | 0 |
| `err_x_L2` | 16 | 10.2 | SLCP M=16 | 0 |
| `err_x_Linf` | 16 | 9.9 | SLCP M=16 | 0 |
| `max_abs_u` | 16 | 13.9 | SLCP M=16 | 0 |
| `max_abs_rate` | 0 | – | – | 16 |
| `box_violation` | 7 | 11.0 | SLCP M=16 | 9 |
| `rate_violation` | 0 | – | – | 16 |
| `terminal_violation` | 0 | – | – | 16 |

Solver counters differ: `nit` by at most 0, `nfev` by at most 0, `success` by at most 0.

Solution resolution between the two runs: **3.6e-06** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

Rows excluded from the derived columns (cost error at the floor): PWC M=2, PWC M=4, PWC M=6, PWC M=8, PWC M=12, PWC M=16, PWC M=24, PWC M=32.

### `p3_convergence.csv` – 24 rows

| column | compared | matching digits (worst) | worst row | at floor |
|---|---|---|---|---|
| `cost` | 24 | 11.6 | PWL M=16 | 0 |
| `horizon` | 24 | identical | – | 0 |
| `err_cost` | 24 | 7.6 | PWL M=32 | 0 |
| `max_abs_u` | 24 | 6.6 | PWL M=32 | 0 |
| `max_abs_rate` | 24 | 5.7 | SLCP M=12 | 0 |
| `box_violation` | 0 | – | – | 24 |
| `rate_violation` | 2 | 6.0 | SLCP M=24 | 22 |
| `terminal_violation` | 0 | – | – | 24 |

Solver counters differ: `nit` by at most 0, `nfev` by at most 0, `success` by at most 0.

Solution resolution between the two runs: **5.3e-07** (the square root of the largest absolute cost disagreement). Trajectory errors below it are counted in the last column and left out of the agreement figure.

## Summary

| file | costs & horizons | cost-derived errors | trajectory errors | solution resolution |
|---|---|---|---|---|
| `p1_convergence.csv` | 10.8 | 3.0 | 1.2 | 2.6e-06 |
| `p2_convergence.csv` | 11.2 | 9.1 | 9.9 | 3.6e-06 |
| `p3_convergence.csv` | 11.6 | 7.6 | identical | 5.3e-07 |

Read the table as *matching significant digits, worst case over all rows*.

What this says:

* **Costs and horizons agree to at least 10.8 significant digits** on every row of every problem,
  across two operating systems, two CPython patch releases and different NumPy and SciPy releases. That is the quantity each scheme
  is judged by, and it is the one the manuscript rests on.
* Error measures derived from the cost are reported in the same way in the
  per-file tables above; where a value sits at the floor it has no significant
  digits left to reproduce and is counted separately rather than averaged in.
* Trajectory L2 and Linf errors are limited by the solution resolution quoted
  above, not by the agreement of the cost. Near an optimum the cost is
  quadratic in the solution, so costs matching to ~1e-11 absolute fix the
  solution only to ~1e-6. Trajectory errors of that size are reported to one
  or two significant figures in the manuscript, and are not claimed to more.
* Solver counters over all three problems differ by at most 0 between the two runs.

Nothing in the study's conclusions depends on a digit that does not
reproduce: the three findings are separations of one to six orders of
magnitude.

