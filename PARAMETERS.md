# Every numerical parameter of the study

No parameter of this study is hidden inside the narrative of the paper. Each
one is listed here with the file and the symbol it appears under, and each is a
**declared constant**: nothing below is fitted, calibrated or tuned against
data of any kind.

## Benchmark problems (`code/problems.py`)

### P1 – scalar linear-quadratic regulator

| Symbol | Value | Meaning |
|---|---|---|
| `a` | 0.0 | state coefficient |
| `b` | 1.0 | input coefficient |
| `q` | 1.0 | state weight |
| `r` | 1.0 | control weight |
| `T` | 1.0 | horizon (fixed) |
| `x0` | 1.0 | initial state |
| `u_bounds` | (−1.5, 1.5) | control box – **inactive** at the optimum (max\|u\*\| = tanh 1 = 0.7616) |
| `du_bound` | none | no rate limit |

Closed form: `P(t) = tanh(T − t)`, `x*(t) = x0 cosh(T − t)/cosh T`,
`u*(t) = −x0 sinh(T − t)/cosh T`, `J* = ½ x0² tanh T = 0.380797077977882…`

### P2 – minimum-time double integrator

| Symbol | Value | Meaning |
|---|---|---|
| `x0` | (1, 0) | initial position and velocity |
| `u_bounds` | (−1, 1) | control box – **active everywhere** |
| `T` | free | the horizon is a decision variable |
| `T_guess` | 2.5 | initial value of the horizon in the NLP |
| terminal | `x(T) = (0, 0)` | equality constraints |

Closed form: `T* = 2√x0₁ = 2`, single switch at `t_s = √x0₁ = 1`, bang-bang.

### P3 – delayed integrator with a rate-limited input

| Symbol | Value | Meaning |
|---|---|---|
| `A` | 4.0 | storage area |
| `tau` | 1.5 | input delay |
| `q` | 1.0 | level weight |
| `r` | 0.05 | control weight |
| `s` | 5.0 | terminal level weight |
| `d_step` | 0.5 | offtake step magnitude |
| `d_time` | 2.0 | time of the offtake step |
| `T` | 12.0 | horizon (fixed) |
| `x0` | 0.0 | initial level deviation |
| `u_bounds` | (−1, 1) | control box – **inactive** (max\|u\| ≈ 0.50, set by the demand) |
| `du_bound` `R` | 0.6 | control-rate limit – **active** for N ≳ 16 |
| `u(t)`, `t < 0` | 0 | control history for the delay |

The units are those of the benchmark; the problem is a declared synthetic
construction with the structure of an integrator-delay pool, not a model of any
physical structure, and no field data enters it.

## Parameterisations (`code/schemes.py`)

| Symbol | Value | Meaning |
|---|---|---|
| `M_GRID` | 2, 4, 6, 8, 12, 16, 24, 32 | parameterisation orders swept |
| `n_params` | `M` (SLCP, PWC), `M+1` (PWL) | decision variables, excluding a free horizon |
| `n_nodes` | `max(4M, 40)` | Chebyshev–Gauss–Lobatto nodes at which path constraints are imposed |

## Transcription and solver (`code/schemes.py`)

| Symbol | Value | Meaning |
|---|---|---|
| integrator | classical RK4 | on normalised time `s ∈ [0, 1]` |
| `N_STEPS` | 800 (P1), 400 (P2), 200 (P3) | RK4 substeps per unit of normalised time |
| step grid | cut at every breakpoint | `[0, 1]` is divided at the mesh nodes of PWC and PWL, at the time of the exogenous demand step, and at the images of both under `s ↦ s + τ/T`; each piece then takes its proportional share of `N_STEPS`, at least one |
| stage inset | `1e-12` relative | the two end stages of a step are moved that far into its interior, so no stage reads the control or the dynamics from the other side of a jump |
| solver | SLSQP (`scipy.optimize.minimize`) | |
| `maxiter` | 300 (500 for the P3 reference) | |
| `ftol` | 1e-10 | |
| gradients | finite differences (SLSQP default step) for the objective; closed form for the linear path constraints | |
| initial guess | `c = 0` for every scheme | fixed, not random |

## Evaluation (`code/run_experiments.py`)

| Symbol | Value | Meaning |
|---|---|---|
| `N_DENSE` | 4001 | grid on which feasibility and trajectory errors are measured |
| `TIMING_REPEATS` | 3 | repeats of each solve; the reported time is the median |
| `P3_REFERENCE_GRID` | 32, 48, 64, 96 | PWL refinement defining the P3 reference |
| reference uncertainty | spread of the last three grids | reported alongside the reference cost |
| `PARITY_M` | 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33 | PWC orders swept on P2, even and odd, to separate the mesh from the parameterisation |
| tolerance sweep | `ftol` 1e-10, 1e-12, 1e-14 × `N_STEPS` 800, 1600 at `M` = 6, 12 | separates the solver's stopping point from the integrator on P1 |
| `N_GRID` (breakpoint study) | 100, 150, 200, 300, 400, 600, 2400 | substep counts at which a fixed control is integrated, with and without the breakpoint splitting |

## Self-tests (`code/run_experiments.py`)

| Test | Threshold |
|---|---|
| `rk4_grid_independence` – halving the RK4 step moves a fixed control's cost on P1 by less than | 1e-12 |
| `p1_exact_cost` – numerically integrating the analytic P1 solution reproduces `J*` to | 1e-9 |
| `p2_exact_terminal` – the analytic bang-bang control reaches the origin to | 1e-12 |
| `p3_zero_demand` – with the offtake step removed the optimum is the zero control, cost | 1e-10 |
| `p3_grid_independence` – a fixed control's cost on P3, whose integrand jumps, moves across `n_s` = 100, 200, 400 by less than | 1e-6 |

The script writes nothing if any of these fails. The last one is the test that
distinguishes a correct integrator from one that only looks convergent on a
smooth problem; `code/breakpoint_study.py` measures what a single uniform grid
does to the same control, and writes `results/breakpoint_study.json`.

## Determinism

There is no randomness anywhere in this package: no seed is set because none
is needed. Two runs on one machine produce byte-identical result files; two
machines must agree in every number except the wall-clock timings, which
belong to the machine recorded in `results/environment.json`.
