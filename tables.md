# Result tables

Built by `code/build_tables.py` from `results/`. No cell is typed
by hand.

Timings belong to Windows-10-10.0.19045-SP0, Python 3.13.5, NumPy 2.5.3, SciPy 1.18.1.

---

**Table 1: P1, scalar linear-quadratic regulator. Cost error ΔJ = |J − J*| against the closed-form optimum J* = ½ tanh 1, and solver time. The control bound is inactive. N is the number of decision variables; PWL uses N + 1.**

| M | N | ΔJ SLCP | ΔJ PWC | ΔJ PWL | t SLCP, s | t PWC, s | t PWL, s |
|---|---|---|---|---|---|---|---|
| 2 | 2 | 8.67 × 10⁻⁵ | 6.20 × 10⁻³ | 8.10 × 10⁻⁶ | 1.1 | 0.7 | 1.3 |
| 4 | 4 | 2.34 × 10⁻⁹ | 1.54 × 10⁻³ | 4.77 × 10⁻⁷ | 2.1 | 1.0 | 3.3 |
| 6 | 6 | 1.10 × 10⁻¹¹ | 6.84 × 10⁻⁴ | 9.29 × 10⁻⁸ | 2.9 | 1.6 | 6.0 |
| 8 | 8 | 1.07 × 10⁻¹¹ | 3.85 × 10⁻⁴ | 2.93 × 10⁻⁸ | 3.8 | 2.5 | 8.6 |
| 12 | 12 | 1.10 × 10⁻¹¹ | 1.71 × 10⁻⁴ | 6.43 × 10⁻⁹ | 5.5 | 3.6 | 8.5 |
| 16 | 16 | 1.04 × 10⁻¹¹ | 9.62 × 10⁻⁵ | 2.24 × 10⁻⁹ | 7.4 | 4.7 | 16.4 |
| 24 | 24 | 1.11 × 10⁻¹¹ | 4.27 × 10⁻⁵ | 8.74 × 10⁻¹⁰ | 11.3 | 6.9 | 26.4 |
| 32 | 32 | 1.09 × 10⁻¹¹ | 2.40 × 10⁻⁵ | 9.15 × 10⁻¹⁰ | 16.1 | 11.1 | 26.9 |

The Legendre error stops improving at M = 6 and stays at 1.11 × 10⁻¹¹: that level is set by the convergence tolerance of the solver, not by the integrator and not by the basis. SLSQP takes 15 iterations for SLCP at every M ≥ 4; PWL needs 20 to 37.

**Table 2: P2, minimum-time double integrator. Errors ΔT = |T − T*| and Δt_s = |t_s − t_s*| against T* = 2 and t_s* = 1. The control bound is active throughout and the optimal control is discontinuous. N counts a free horizon; PWL uses N + 1.**

| M | N | ΔT SLCP | ΔT PWC | ΔT PWL | Δt_s SLCP | Δt_s PWC | Δt_s PWL |
|---|---|---|---|---|---|---|---|
| 2 | 3 | 4.49 × 10⁻¹ | 2.22 × 10⁻¹⁶ | 4.49 × 10⁻¹ | 2.25 × 10⁻¹ | 2.50 × 10⁻⁴ | 2.25 × 10⁻¹ |
| 4 | 5 | 1.54 × 10⁻¹ | 9.33 × 10⁻¹⁵ | 8.89 × 10⁻² | 7.70 × 10⁻² | 2.50 × 10⁻⁴ | 4.45 × 10⁻² |
| 6 | 7 | 9.21 × 10⁻² | 1.28 × 10⁻¹³ | 3.81 × 10⁻² | 4.60 × 10⁻² | 2.50 × 10⁻⁴ | 1.90 × 10⁻² |
| 8 | 9 | 5.59 × 10⁻² | 2.46 × 10⁻¹⁴ | 2.12 × 10⁻² | 2.79 × 10⁻² | 2.50 × 10⁻⁴ | 1.06 × 10⁻² |
| 12 | 13 | 2.94 × 10⁻² | 2.00 × 10⁻¹⁵ | 9.32 × 10⁻³ | 1.47 × 10⁻² | 2.50 × 10⁻⁴ | 4.66 × 10⁻³ |
| 16 | 17 | 1.83 × 10⁻² | 8.88 × 10⁻¹⁶ | 5.23 × 10⁻³ | 9.14 × 10⁻³ | 2.50 × 10⁻⁴ | 2.61 × 10⁻³ |
| 24 | 25 | 8.83 × 10⁻³ | 1.54 × 10⁻¹¹ | 2.32 × 10⁻³ | 4.42 × 10⁻³ | 2.50 × 10⁻⁴ | 1.16 × 10⁻³ |
| 32 | 33 | 5.30 × 10⁻³ | 4.29 × 10⁻¹³ | 1.30 × 10⁻³ | 2.65 × 10⁻³ | 2.50 × 10⁻⁴ | 6.52 × 10⁻⁴ |

Terminal constraints are met to at most 2.1 × 10⁻¹¹ in every row. Every M here is even, so the mesh of the piecewise-constant scheme has a node at the switch and the basis contains the optimum; Table 3 reports what happens when it does not. Its switching-time error is 2.50 × 10⁻⁴ at every order, which is the resolution of the 4001-point grid the switch is read from, not an error of the scheme.

**Table 3: P2, piecewise-constant mesh at even and at odd order. The time-optimal control switches at the midpoint of the horizon, which is a mesh point when M is even and interior to an interval when it is odd. t_1 and t_2 are the two transitions of the computed control, read off the mesh: it leaves −1 at t_1 and reaches +1 at t_2. Δt_c is the distance from the midpoint of that band to t_s* = 1.**

| M | mesh | N | ΔT | t_1 | t_2 | Δt_c |
|---|---|---|---|---|---|---|
| 3 | odd | 4 | 1.21 × 10⁻¹ | 0.707107 | 1.414214 | 6.07 × 10⁻² |
| 4 | even | 5 | 9.33 × 10⁻¹⁵ | 1.000000 | 1.000000 | 4.66 × 10⁻¹⁵ |
| 5 | odd | 6 | 4.12 × 10⁻² | 0.816497 | 1.224745 | 2.06 × 10⁻² |
| 7 | odd | 8 | 2.07 × 10⁻² | 0.866025 | 1.154701 | 1.04 × 10⁻² |
| 8 | even | 9 | 2.46 × 10⁻¹⁴ | 1.000000 | 1.000000 | 1.23 × 10⁻¹⁴ |
| 9 | odd | 10 | 1.25 × 10⁻² | 0.894427 | 1.118034 | 6.23 × 10⁻³ |
| 15 | odd | 16 | 4.46 × 10⁻³ | 0.935414 | 1.069045 | 2.23 × 10⁻³ |
| 16 | even | 17 | 8.88 × 10⁻¹⁶ | 1.000000 | 1.000000 | 4.44 × 10⁻¹⁶ |
| 17 | odd | 18 | 3.47 × 10⁻³ | 0.942809 | 1.060660 | 1.73 × 10⁻³ |
| 31 | odd | 32 | 1.04 × 10⁻³ | 0.968246 | 1.032796 | 5.21 × 10⁻⁴ |
| 32 | even | 33 | 4.29 × 10⁻¹³ | 1.000000 | 1.000000 | 2.14 × 10⁻¹³ |
| 33 | odd | 34 | 9.19 × 10⁻⁴ | 0.970143 | 1.030776 | 4.59 × 10⁻⁴ |

With a node at the switch the band closes to a point the basis contains the optimum, and the horizon error is at the solver's own resolution, at most 4.29 × 10⁻¹³. Without one the optimum is k intervals at −1, one at zero and k at +1 with M = 2k+1, so the control has two transitions and a band of width T/M between them; the horizon is then 2M/sqrt(M² − 1) = 2 + M⁻² + O(M⁻⁴), which every computed horizon in this table matches to 9.4 × 10⁻¹². Over the odd orders the band ends approach t_s* at first order, M^-0.96 and M^-1.07, and its midpoint at M^-2.03, the same order as the horizon, M^-2.03. Nothing about the parameterisation changes between the two halves of this table.

**Table 4: P3, delayed integrator with a rate limit R = 0.6. Cost error against the reference J_ref = 0.120181950 (uncertainty 1.66 × 10⁻⁵), the largest control rate attained, and its violation of the limit – both measured on a grid of 4001 points, not at the constraint nodes.**

| M | N | ΔJ SLCP | ΔJ PWC | ΔJ PWL | max u̇ SLCP | viol SLCP | max u̇ PWL | viol PWL |
|---|---|---|---|---|---|---|---|---|
| 2 | 2 | 2.18 × 10⁻² | 2.17 × 10⁻² | 1.05 × 10⁻² | 0.0041 | 0.0 | 0.0496 | 0.0 |
| 4 | 4 | 4.84 × 10⁻³ | 1.28 × 10⁻² | 2.19 × 10⁻³ | 0.2512 | 0.0 | 0.2140 | 0.0 |
| 6 | 6 | 2.18 × 10⁻³ | 4.91 × 10⁻³ | 1.32 × 10⁻³ | 0.4904 | 0.0 | 0.3243 | 0.0 |
| 8 | 8 | 1.14 × 10⁻³ | 3.35 × 10⁻⁴ | 1.73 × 10⁻³ | 0.5258 | 0.0 | 0.2895 | 0.0 |
| 12 | 12 | 4.47 × 10⁻⁴ | 2.42 × 10⁻³ | 1.01 × 10⁻⁴ | 0.5857 | 0.0 | 0.5643 | 0.0 |
| 16 | 16 | 1.64 × 10⁻⁴ | 5.82 × 10⁻⁴ | 4.68 × 10⁻⁴ | 0.6000 | 0.0 | 0.4142 | 0.0 |
| 24 | 24 | 5.36 × 10⁻⁵ | 3.14 × 10⁻⁴ | 6.57 × 10⁻⁵ | 0.6088 | 8.8 × 10⁻³ | 0.6000 | 0.0 |
| 32 | 32 | 4.48 × 10⁻⁵ | 1.33 × 10⁻⁴ | 2.03 × 10⁻⁶ | 0.6037 | 3.7 × 10⁻³ | 0.6000 | 3.3 × 10⁻¹⁵ |

PWC is omitted from the rate columns because it has no derivative: the quantity its constraint bounds is the jump between successive intervals, a relaxation of |u̇| ≤ R – which is why its cost lies below J_ref at M = 8 with J = 0.1198465, M = 16 with J = 0.1195995, M = 24 with J = 0.1198683, M = 32 with J = 0.1200493. N is the number of decision variables; PWL uses N + 1, one coefficient more at the same order.

**Table 5: P3, Legendre parameterisation: the effect of imposing the rate limit at more nodes. The order M is held fixed and the node count Q is raised sixteenfold.**

| M | Q | Q/N | max u̇ | violation | % of R | J |
|---|---|---|---|---|---|---|
| 24 | 48 | 2 | 0.641106 | 4.11 × 10⁻² | 6.85 | 0.1202124 |
| 24 | 96 | 4 | 0.608794 | 8.79 × 10⁻³ | 1.47 | 0.1202356 |
| 24 | 192 | 8 | 0.602122 | 2.12 × 10⁻³ | 0.35 | 0.1202415 |
| 24 | 384 | 16 | 0.600525 | 5.25 × 10⁻⁴ | 0.09 | 0.1202432 |
| 24 | 768 | 32 | 0.600132 | 1.32 × 10⁻⁴ | 0.02 | 0.1202437 |
| 32 | 64 | 2 | 0.619029 | 1.90 × 10⁻² | 3.17 | 0.1202097 |
| 32 | 128 | 4 | 0.603683 | 3.68 × 10⁻³ | 0.61 | 0.1202268 |
| 32 | 256 | 8 | 0.600745 | 7.45 × 10⁻⁴ | 0.12 | 0.1202282 |
| 32 | 512 | 16 | 0.600184 | 1.84 × 10⁻⁴ | 0.03 | 0.1202288 |
| 32 | 1024 | 32 | 0.600045 | 4.53 × 10⁻⁵ | 0.01 | 0.1202290 |

At M = 16 the control rate reaches the limit but never passes it at any Q, to within round-off; those rows are omitted. The violation falls as Q⁻²·⁰⁶ for M = 24 and Q⁻²·¹⁸ for M = 32, and the attained cost rises monotonically as it does.

