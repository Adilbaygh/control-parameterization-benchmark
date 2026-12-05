# Every published number and where it comes from

This file is written by `code/build_mapping_md.py` from the result files
themselves; nothing in the tables below is typed by hand. No number in the
manuscript is typed by hand either: each one names the file that holds it
and the row or key it is read from.

The run recorded below was made on **Windows-10-10.0.19045-SP0**, Python
3.13.5, NumPy 2.5.3, SciPy 1.18.1, at
2026-12-05T01:27:58Z. That is the machine the manuscript names, and the
wall-clock columns belong to it.

A second run is archived under `results/reference_runs/linux_py3.13.18_numpy2.4.4_scipy1.17.1`, and
`code/compare_runs.py` compares the two into `results/reproducibility.md`.
Costs and horizons agree to at least 10.8 significant digits across two operating systems, two CPython patch releases and different NumPy and SciPy releases; the limits of
that agreement are stated there and are respected in how the manuscript
quotes each number.

## Result files

| File | Written by | Holds |
|---|---|---|
| `results/README.md` | `run_experiments.py` | – |
| `results/breakpoint_study.json` | `breakpoint_study.py` | what cutting the step grid at the breakpoints is worth |
| `results/environment.json` | `run_experiments.py` | interpreter, library versions, platform, timestamp |
| `results/p1_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P1 |
| `results/p1_tolerance.csv` | `run_experiments.py` | P1 at three solver tolerances and two step counts |
| `results/p2_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P2 |
| `results/p2_parity.csv` | `run_experiments.py` | the piecewise-constant mesh at even and at odd order |
| `results/p3_convergence.csv` | `run_experiments.py` | one row per (scheme, M) for P3 |
| `results/p3_node_sweep.csv` | `run_experiments.py` | P3 with the rate limit imposed at Q nodes |
| `results/p3_reference.json` | `run_experiments.py` | the refinement sequence defining the P3 reference |
| `results/reproducibility.json` | `compare_runs.py` | the same comparison, machine-readable |
| `results/reproducibility.md` | `compare_runs.py` | the two runs compared, column by column |
| `results/selftests.json` | `run_experiments.py` | the self-tests, their values and thresholds |
| `results/summary.json` | `run_experiments.py` | the run's settings and the headline numbers |
| `results/trajectories.npz` | `run_experiments.py` | dense state, control and control-rate arrays for the figures |
| `results/reference_runs/linux_py3.13.18_numpy2.4.4_scipy1.17.1/` | archived by hand | the same result files from a second environment |

## Tables

| Table | Source | Columns it reads |
|---|---|---|
| Table 1 – P1, scalar linear-quadratic regulator | `p1_convergence.csv` | `M`, `n_params`, `err_cost`, `seconds_median` |
| Table 2 – P2, minimum-time double integrator | `p2_convergence.csv` | `M`, `n_params`, `err_horizon`, `err_switch` |
| Table 3 – P2, piecewise-constant mesh at even and at odd order | `p2_parity.csv` | `M`, `parity`, `n_params`, `err_horizon` |
| Table 4 – P3, delayed integrator with a rate limit R = 0.6 | `p3_convergence.csv` | `M`, `n_params`, `err_cost`, `max_abs_rate`, `rate_violation` |
| Table 5 – P3, Legendre parameterisation: the effect of imposing the rate limit at more nodes | `p3_node_sweep.csv` | `M`, `Q`, `nodes_per_dof`, `max_abs_rate`, `rate_violation`, `violation_pct_of_R`, `cost` |

## Figures

| Figure | Drawn by | Reads |
|---|---|---|
| `figures/fig1_p1_trajectories.png` – P1 control and state against the exact solution | `make_figures.py` | `trajectories.npz` |
| `figures/fig2_p1_convergence.png` – P1 cost error against the number of decision variables | `make_figures.py` | `p1_convergence.csv` |
| `figures/fig3_p2_bangbang.png` – P2 control near the switch, and horizon error | `make_figures.py` | `trajectories.npz, p2_convergence.csv` |
| `figures/fig4_p3_rate.png` – P3 control and control rate against the limit | `make_figures.py` | `trajectories.npz, problems.py du_bound` |
| `figures/fig5_p3_node_sweep.png` – P3 violation against the number of constraint nodes | `make_figures.py` | `p3_node_sweep.csv` |

`make_figures.py` draws five; the paper uses four. The unused one is named
in the release README, with the reason.

## Headline numbers

Read from `results/summary.json`, which `run_experiments.py` writes in the
same pass as the tables.

| Key | Value |
|---|---|
| `P1_err_cost_SLCP_M6` | 1.09799e-11 |
| `P1_err_cost_PWC_M6` | 0.000684351 |
| `P1_err_cost_PWC_M32` | 2.40398e-05 |
| `P2_err_horizon_SLCP_M16` | 0.0182874 |
| `P2_err_horizon_PWC_M16` | 8.88178e-16 |
| `P2_err_horizon_PWL_M16` | 0.00522877 |
| `P3_rate_violation_SLCP_M24` | 0.0087939 |
| `P3_rate_violation_PWL_M24` | 0 |
| `P3_max_abs_rate_PWC_M24` | 0.6 |
| `P3_err_cost_SLCP_M16` | 0.000163608 |
| `P3_err_cost_PWC_M16` | 0.00058244 |
| `P3_err_cost_PWL_M16` | 0.000467594 |
| `P3_reference_cost` | 0.120181950 |
| `P3_reference_uncertainty` | 1.661e-05 |

## Self-tests

The script writes nothing unless all 5 pass.

| Test | Value | Threshold |
|---|---|---|
| `rk4_grid_independence` | 9.1e-15 | 1e-12 |
| `p1_exact_cost` | 3.17e-10 | 1e-09 |
| `p2_exact_terminal` | 0 | 1e-12 |
| `p3_zero_demand` | 0 | 1e-10 |
| `p3_grid_independence` | 1.75e-09 | 1e-06 |

## Tests

`code/test_schemes.py`, run with `python -m pytest -q`. They check
linearity of each parameterisation in its coefficients, that a constant
control is representable, that the analytic derivatives match finite
differences, that the piecewise-linear box constraint bounds the function
everywhere, that a Legendre control *can* exceed its node values between
nodes, that RK4 reproduces a known integral, that the delay actually shifts
the input, that every reported solution is feasible on a dense grid, that
the two closed-form optima are recovered, and that two identical calls
return identical numbers.

