# Result tables

Built by `code/build_tables.py` from `results/`. No cell is typed
by hand.

Timings belong to Windows-10-10.0.19045-SP0, Python 3.13.5, NumPy 2.5.3, SciPy 1.18.1.

---

**Table 1: P1, scalar linear-quadratic regulator. Cost error ΔJ = |J − J*| against the closed-form optimum J* = ½ tanh 1, and solver time. The control bound is inactive. N is the number of decision variables; PWL uses N + 1.**

| M | N | ΔJ SLCP | ΔJ PWC | ΔJ PWL | t SLCP | t PWC | t PWL |
|---|---|---|---|---|---|---|---|
| 2 | 2 | 8.67 × 10⁻⁵ | 6.20 × 10⁻³ | 8.10 × 10⁻⁶ | 1.1 | 0.7 | 1.3 |
| 4 | 4 | 2.34 × 10⁻⁹ | 1.54 × 10⁻³ | 4.77 × 10⁻⁷ | 2.1 | 0.9 | 3.2 |
| 6 | 6 | 1.05 × 10⁻¹¹ | 6.84 × 10⁻⁴ | 9.29 × 10⁻⁸ | 2.8 | 1.7 | 5.8 |
| 8 | 8 | 1.13 × 10⁻¹¹ | 3.85 × 10⁻⁴ | 2.93 × 10⁻⁸ | 3.7 | 2.4 | 8.3 |
| 12 | 12 | 1.07 × 10⁻¹¹ | 1.71 × 10⁻⁴ | 6.43 × 10⁻⁹ | 5.3 | 3.5 | 8.2 |
| 16 | 16 | 1.06 × 10⁻¹¹ | 9.61 × 10⁻⁵ | 2.24 × 10⁻⁹ | 7.1 | 4.5 | 15.7 |
| 24 | 24 | 1.07 × 10⁻¹¹ | 4.27 × 10⁻⁵ | 8.73 × 10⁻¹⁰ | 10.8 | 6.7 | 25.5 |
| 32 | 32 | 1.11 × 10⁻¹¹ | 2.40 × 10⁻⁵ | 9.18 × 10⁻¹⁰ | 15.3 | 10.5 | 25.2 |

The Legendre error stops improving at M = 6: 1.05 × 10⁻¹¹ is the fixed-step RK4 floor, not a property of the parameterisation. SLSQP takes 15 iterations for SLCP at every M ≥ 4; PWL needs 22 to 37.

**Table 2: P2, minimum-time double integrator. Errors ΔT = |T − T*| and Δt_s = |t_s − t_s*| against T* = 2 and t_s* = 1. The control bound is active throughout and the optimal control is discontinuous. N counts a free horizon; PWL uses N + 1.**

| M | N | ΔT SLCP | ΔT PWC | ΔT PWL | Δt_s SLCP | Δt_s PWC | Δt_s PWL |
|---|---|---|---|---|---|---|---|
| 2 | 3 | 4.49 × 10⁻¹ | 8.33 × 10⁻⁴ | 4.49 × 10⁻¹ | 2.25 × 10⁻¹ | 1.67 × 10⁻⁴ | 2.25 × 10⁻¹ |
| 4 | 5 | 1.54 × 10⁻¹ | 4.15 × 10⁻⁴ | 8.89 × 10⁻² | 7.70 × 10⁻² | 4.19 × 10⁻⁵ | 4.45 × 10⁻² |
| 6 | 7 | 9.21 × 10⁻² | 2.78 × 10⁻⁴ | 3.81 × 10⁻² | 4.60 × 10⁻² | 1.10 × 10⁻⁴ | 1.90 × 10⁻² |
| 8 | 9 | 5.59 × 10⁻² | 2.07 × 10⁻⁴ | 2.12 × 10⁻² | 2.79 × 10⁻² | 1.46 × 10⁻⁴ | 1.06 × 10⁻² |
| 12 | 13 | 2.94 × 10⁻² | 1.38 × 10⁻⁴ | 9.32 × 10⁻³ | 1.47 × 10⁻² | 1.80 × 10⁻⁴ | 4.66 × 10⁻³ |
| 16 | 17 | 1.83 × 10⁻² | 1.03 × 10⁻⁴ | 5.23 × 10⁻³ | 9.14 × 10⁻³ | 1.97 × 10⁻⁴ | 2.61 × 10⁻³ |
| 24 | 25 | 8.83 × 10⁻³ | 6.94 × 10⁻⁵ | 2.32 × 10⁻³ | 4.42 × 10⁻³ | 2.13 × 10⁻⁴ | 1.16 × 10⁻³ |
| 32 | 33 | 5.30 × 10⁻³ | 5.00 × 10⁻⁵ | 1.30 × 10⁻³ | 2.65 × 10⁻³ | 2.22 × 10⁻⁴ | 6.51 × 10⁻⁴ |

Terminal constraints are met to at most 2 × 10⁻¹¹ in every row. The switching-time error does not fall below about 2 × 10⁻⁴ for PWC: it is read from a sign change of a piecewise-constant control.

**Table 3: P3, delayed integrator with a rate limit R = 0.6. Cost error against the reference J_ref = 0.120256686 (uncertainty 2.22 × 10⁻⁵), the largest control rate attained, and its violation of the limit — both measured on a grid of 4001 points, not at the constraint nodes.**

| M | N | ΔJ SLCP | ΔJ PWC | ΔJ PWL | max u̇ SLCP | viol SLCP | max u̇ PWL | viol PWL |
|---|---|---|---|---|---|---|---|---|
| 2 | 2 | 2.17 × 10⁻² | 2.17 × 10⁻² | 1.05 × 10⁻² | 0.0041 | 0.0 | 0.0495 | 0.0 |
| 4 | 4 | 4.82 × 10⁻³ | 1.28 × 10⁻² | 2.19 × 10⁻³ | 0.2517 | 0.0 | 0.2139 | 0.0 |
| 6 | 6 | 2.20 × 10⁻³ | 4.79 × 10⁻³ | 1.33 × 10⁻³ | 0.4937 | 0.0 | 0.3243 | 0.0 |
| 8 | 8 | 1.17 × 10⁻³ | 2.62 × 10⁻⁴ | 1.74 × 10⁻³ | 0.4949 | 0.0 | 0.2895 | 0.0 |
| 12 | 12 | 4.42 × 10⁻⁴ | 2.35 × 10⁻³ | 1.15 × 10⁻⁴ | 0.6000 | 7.1 × 10⁻¹⁴ | 0.5643 | 0.0 |
| 16 | 16 | 1.76 × 10⁻⁴ | 4.93 × 10⁻⁴ | 4.82 × 10⁻⁴ | 0.5929 | 0.0 | 0.4139 | 0.0 |
| 24 | 24 | 5.43 × 10⁻⁵ | 2.50 × 10⁻⁴ | 7.66 × 10⁻⁵ | 0.6088 | 8.8 × 10⁻³ | 0.6000 | 1.1 × 10⁻¹⁶ |
| 32 | 32 | 4.50 × 10⁻⁵ | 8.40 × 10⁻⁵ | 1.05 × 10⁻⁵ | 0.6037 | 3.7 × 10⁻³ | 0.6000 | 0.0 |

PWC is omitted from the rate columns because it has no derivative: the quantity its constraint bounds is the jump between successive intervals, a relaxation of |u̇| ≤ R — which is why its cost lies below J_ref for M = 16, 24 and 32 (0.1197634, 0.1200063, 0.1201727). N is the number of decision variables; PWL uses N + 1.

**Table 4: P3, Legendre parameterisation: the effect of imposing the rate limit at more nodes. The order M is held fixed and the node count Q is raised sixteenfold.**

| M | Q | Q/N | max u̇ | violation | % of R | J |
|---|---|---|---|---|---|---|
| 24 | 48 | 2 | 0.641211 | 4.12 × 10⁻² | 6.87 | 0.1202879 |
| 24 | 96 | 4 | 0.608815 | 8.81 × 10⁻³ | 1.47 | 0.1203110 |
| 24 | 192 | 8 | 0.602127 | 2.13 × 10⁻³ | 0.35 | 0.1203169 |
| 24 | 384 | 16 | 0.600527 | 5.27 × 10⁻⁴ | 0.09 | 0.1203185 |
| 24 | 768 | 32 | 0.600132 | 1.32 × 10⁻⁴ | 0.02 | 0.1203190 |
| 32 | 64 | 2 | 0.619245 | 1.92 × 10⁻² | 3.21 | 0.1202843 |
| 32 | 128 | 4 | 0.603749 | 3.75 × 10⁻³ | 0.62 | 0.1203017 |
| 32 | 256 | 8 | 0.600758 | 7.58 × 10⁻⁴ | 0.13 | 0.1203032 |
| 32 | 512 | 16 | 0.600188 | 1.88 × 10⁻⁴ | 0.03 | 0.1203038 |
| 32 | 1024 | 32 | 0.600046 | 4.62 × 10⁻⁵ | 0.01 | 0.1203040 |

At M = 16 the limit is not active (max u̇ = 0.5929) and no violation occurs at any Q; those rows are omitted. The violation falls as Q⁻²·⁰⁶ (M = 24) and Q⁻²·¹⁷ (M = 32) and the attained cost rises monotonically as it does.

