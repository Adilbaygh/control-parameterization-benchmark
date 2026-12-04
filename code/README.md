# code/

Every number in the paper comes from this folder. Nothing is typed by hand.

| file | what it does |
|---|---|
| `problems.py` | The three benchmark problems — P1 scalar LQR with a closed-form solution, P2 minimum-time double integrator with a bang-bang optimum, P3 delayed integrator under a rate limit — and the analytic solutions used as references. Every constant is declared here and listed in `../PARAMETERS.md`. |
| `schemes.py` | The three parameterizations — `SLCP` (shifted Legendre), `PWC` (piecewise constant), `PWL` (piecewise linear) — and the transcription they share: normalised time, RK4, the delay by the method of steps, the linear constraint blocks, and SLSQP. |
| `run_experiments.py` | Four self-tests, then every experiment. Fills `../results/`. Writes nothing if a self-test fails. |
| `make_figures.py` | `../results/` → `../figures/`. No value is typed in; the figure geometry follows the journal's column widths. |
| `test_schemes.py` | 18 unit tests: `python -m pytest -q` |
| `build_tables.py` | `../results/` → `../tables.md`, the four tables of the paper. |
| `compare_runs.py` | Compares two runs and writes `../results/reproducibility.md`. It also computes how far the agreement in cost constrains the agreement in the solution itself. |
| `check_environment.py` | This interpreter against the one recorded in `../results/environment.json`. |
| `check_formulas.py` | The 27 equations of `../EQUATIONS.md` against the code. The reference side is written independently: Legendre values from `scipy.special`, the derivative from the identity `(1 − z²)P′ₖ(z) = k(P_{k−1}(z) − zPₖ(z))`, and the Runge–Kutta step of (26) spelt out in this file. An equation with no check fails the run. |
| `check_manuscript_numbers.py` | The 35 numbers the paper quotes, against the result files, in the rounding the paper uses. Wall-clock claims are reported but do not fail the run unless `--strict-timing` is given. |
| `check_tables_unchanged.py` | Rebuilds the tables and compares them with `../tables.md`. Line endings are ignored; a changed cell restores the old file and prints the diff. |
| `diff_results.py` | Two result folders, value by value. Writes nothing. |
| `requirements.txt` | NumPy, SciPy, matplotlib, pytest. |

## Running

From the repository root:

```powershell
.\verify.ps1          # the checks, about a minute
.\reproduce.ps1       # the full recomputation, 20-30 minutes, then the checks
```

```bash
bash verify.sh
bash reproduce.sh
```

Or one at a time:

```bash
python -m pytest -q                       # from this folder
python check_formulas.py
python check_manuscript_numbers.py
python run_experiments.py                 # ~20 minutes
python make_figures.py
```

No network, no data file and no random seed is needed.

## Determinism

There is no randomness anywhere, so no seed is set. Initial guesses are
`c = 0` for all three parameterizations. Two runs on one machine produce
bit-identical files. Across machines, costs and horizons agree to at least
10.5 significant digits; `../results/reproducibility.md` has the comparison.

**Wall-clock columns belong to the machine that produced them** and are the
only values expected to change on yours.

## A note on speed

The control does not depend on the state, so every value the RK4 stages need
is known before the integration starts. `_propagate` therefore evaluates the
control once per objective call, vectorised over all stage times, instead of
`4·n_s` times inside the loop. SLSQP takes the objective gradient by finite
differences, so this is what makes thirty-three decision variables affordable;
it does not change any result.
