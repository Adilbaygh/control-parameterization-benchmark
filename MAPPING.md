# Every published number and where it comes from

No number in the manuscript is typed by hand. Each one below names the file
that holds it and the row or key it is read from. The files are written by
`code/run_experiments.py`; the figures are drawn from the same files by
`code/make_figures.py`.

The run recorded below was made on **Windows-10-10.0.19045-SP0**, Python 3.13.5,
NumPy 2.5.3, SciPy 1.18.1. That is the machine the manuscript
names, and the wall-clock columns belong to it.

An earlier run of the same package on a different machine is archived under
`results/reference_runs/`, and `code/compare_runs.py` compares the two and
writes `results/reproducibility.md`. Costs and horizons agree to at least
**10.5 significant digits** across two operating systems, two CPython minor
versions and two NumPy/SciPy releases; the limits of that agreement are stated
there and are respected in how the manuscript quotes each number.

## Result files

| File | Written by | Holds |
|---|---|---|
| `results/environment.json` | `run_experiments.py` | interpreter, library versions, platform, timestamp |
| `results/selftests.json` | `run_experiments.py` | the four self-tests, their values and thresholds |
| `results/p1_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P1 |
| `results/p2_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P2 |
| `results/p3_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P3 |
| `results/p3_reference.json` | `run_experiments.py` | the PWL refinement sequence defining the P3 reference |
| `results/trajectories.npz` | `run_experiments.py` | dense state, control and control-rate arrays for the figures |
| `results/summary.json` | `run_experiments.py` | the headline numbers quoted in the abstract |
| `results/reference_runs/<name>/` | archived by hand | the same result files from a second machine |
| `results/reproducibility.md` | `compare_runs.py` | the two runs compared, column by column |

## Tables

| Table | Source | Columns |
|---|---|---|
| Table 1 — P1 accuracy vs cost | `p1_convergence.csv` | `n_params`, `err_cost`, `err_u_L2`, `err_u_Linf`, `seconds_median`, `nit` |
| Table 2 — P2 bang-bang | `p2_convergence.csv` | `n_params`, `err_horizon`, `err_switch`, `terminal_violation`, `seconds_median` |
| Table 3 — P3 feasibility and accuracy | `p3_convergence.csv` | `n_params`, `err_cost`, `max_abs_rate`, `rate_violation`, `box_violation`, `seconds_median` |

## Figures

| Figure | Drawn by | Reads |
|---|---|---|
| Fig. 1 — P1 control and state, three schemes against the exact solution | `make_figures.py:fig1_p1_trajectories` | `trajectories.npz` keys `P1_LQR_*` |
| Fig. 2 — P1 cost error against the number of decision variables | `make_figures.py:fig2_p1_convergence` | `p1_convergence.csv` |
| Fig. 3 — P2 control near the switch, and horizon error | `make_figures.py:fig3_p2` | `trajectories.npz` keys `P2_MinTime_*`, `p2_convergence.csv` |
| Fig. 4 — P3 control, control rate against the limit, with an inset on the excursion | `make_figures.py:fig4_p3` | `trajectories.npz` keys `P3_DelayedIntegrator_*`, `problems.py` `du_bound` |

## Numbers quoted in the abstract and conclusions

Values below are from the run recorded in `results/environment.json`
(Windows 10, Python 3.13.5, NumPy 2.5.3, SciPy 1.18.1).

| Claim | Value | Source |
|---|---|---|
| P1: Legendre reaches the integrator floor at N = 6 | 1.05e-11 | `summary.json` → `headline.P1_err_cost_SLCP_M6` |
| P1: piecewise-constant at the same N | 0.0006843 | `headline.P1_err_cost_PWC_M6` |
| P1: piecewise-constant at N = 32, still worse than Legendre at N = 6 | 2.402e-05 | `headline.P1_err_cost_PWC_M32` |
| P2: Legendre horizon error at N = 17 | 0.01829 | `headline.P2_err_horizon_SLCP_M16` |
| P2: piecewise-constant horizon error at N = 17 | 0.0001028 | `headline.P2_err_horizon_PWC_M16` |
| P2: piecewise-linear horizon error at N = 18 | 0.005229 | `headline.P2_err_horizon_PWL_M16` |
| P3: Legendre rate-limit violation between nodes at N = 24 | 0.008815 (1.47 % of R = 0.6) | `headline.P3_rate_violation_SLCP_M24` |
| P3: piecewise-linear rate-limit violation at N = 25 | 1.11e-16 (machine precision) | `headline.P3_rate_violation_PWL_M24` |
| P3: reference cost | 0.120256686 | `p3_reference.json` → `reference_cost` |
| P3: reference uncertainty (spread of the last three grids) | 2.22e-05 | `p3_reference.json` → `reference_uncertainty` |

> Values at or near the floor — the P1 Legendre error of ~1e-11 above all —
> are quoted to one or two significant figures only. `results/reproducibility.md`
> says why: costs matching to ~1e-11 absolute pin the solution down only to
> ~1e-6, so a smaller trajectory error has no further digits to claim.

## Self-tests

The script writes nothing unless all four pass; the values of the reference
run are in `results/selftests.json`.

| Test | Value | Threshold |
|---|---|---|
| `rk4_grid_independence` | 1.04 × 10⁻¹⁴ | 10⁻¹² |
| `p1_exact_cost` | 3.17 × 10⁻¹⁰ | 10⁻⁹ |
| `p2_exact_terminal` | 0.0 | 10⁻¹² |
| `p3_zero_demand` | 0.0 | 10⁻¹⁰ |

## Tests

`code/test_schemes.py`, 18 tests, run with `python -m pytest -q`. They check
linearity of each parameterisation in its coefficients, that a constant
control is representable, that the analytic derivatives match finite
differences, that the piecewise-linear box constraint bounds the function
everywhere, that a Legendre control *can* exceed its node values between
nodes, that RK4 reproduces a known integral, that the delay actually shifts
the input, that every reported solution is feasible on a dense grid, that the
two closed-form optima are recovered, and that two identical calls return
identical numbers.
