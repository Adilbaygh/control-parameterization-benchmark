# Control parameterization benchmark for constrained optimal control

Reproducibility package for the paper

> A Direct Computational Scheme for Constrained Optimal Control Problems:
> Python Implementation and Benchmark Study.
> *Proceedings of the International Conference on Applied Innovations in IT
> (ICAIIT)*, vol. 14, no. 5, 2026.

Three control parameterizations – a shifted-Legendre expansion (SLCP), a
piecewise-constant mesh (PWC) and a piecewise-linear mesh (PWL) – are compared
under an identical Runge–Kutta integrator, an identical SQP solver and an
identical set of constraint nodes, on three benchmark problems:

| | problem | optimal control | active constraint |
|---|---|---|---|
| P1 | scalar linear-quadratic regulator | smooth, closed form | none |
| P2 | minimum-time double integrator | bang-bang, discontinuous | magnitude |
| P3 | delayed integrator under a rate limit | continuous, no closed form | rate |

The question the package answers is not only how accurate each basis is, but
what each basis can and cannot enforce *between* the nodes at which a path
constraint is imposed. Every number, table and figure of the paper is produced
by the scripts here; nothing is typed by hand.

No field data is used anywhere. P3 has the structure of an integrator-delay
model, but every constant in it is a declared synthetic value, listed in
[`PARAMETERS.md`](PARAMETERS.md).

## Quick start

Check the package without recomputing anything – about one minute:

```powershell
git clone https://github.com/Adilbaygh/control-parameterization-benchmark.git
cd control-parameterization-benchmark
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r code\requirements.txt
python main.py
```

On Linux or macOS:

```bash
git clone https://github.com/Adilbaygh/control-parameterization-benchmark.git
cd control-parameterization-benchmark
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r code/requirements.txt
python main.py
```

`python main.py` runs five checks against the result files shipped in
`results/` and recomputes nothing:

1. **environment** – this interpreter against the one that produced `results/`;
2. **unit tests** – the parameterizations, the transcription and the
   analytic solutions;
3. **27 equations against the code** – each displayed equation of the paper is
   evaluated twice, once by `code/schemes.py` and once by a reference written
   independently in `code/check_formulas.py` (Legendre values from
   `scipy.special`, the Legendre derivative from the identity
   `(1 - z²) P'ₖ(z) = k (P_{k-1}(z) - z Pₖ(z))`, the Runge–Kutta step spelt out
   in full). An equation with no check fails the run;
4. **the numbers the paper quotes, against the result files** – every one of
   them, in the rounding the paper uses;
5. **the five tables** – rebuilt from `results/` and compared with
   [`tables.md`](tables.md).

## Reproducing the computation from scratch

```
python main.py reproduce
```

This runs `code/run_experiments.py` and `code/make_figures.py`, puts the new
run in `rerun/`, restores the published `results/` and `figures/` so the
repository is left exactly as it was, compares the two value by value, and
runs the five checks again.

`run_experiments.py` performs five self-tests before it writes anything, and
writes nothing if any of them fails:

| self-test | what it establishes | result |
|---|---|---|
| grid independence, P1 | halving the RK4 step moves a fixed control's cost by less than 10⁻¹² | 9.10 × 10⁻¹⁵ |
| P1 analytic cost | the computed optimum matches ½ tanh 1 | 3.17 × 10⁻¹⁰ |
| P2 terminal state | the minimum-time solution reaches the origin | 0 |
| P3 zero demand | the optimum vanishes when the disturbance is switched off | 0 |
| grid independence, P3 | a fixed control's cost does not move with n_s on the problem whose integrand jumps | 1.75 × 10⁻⁹ |

The last one is the one that matters. Runge–Kutta of any order loses that
order across a discontinuity, and a stage that lands exactly on one leaves an
error of `h·Δu/6` that no refinement removes, so `schemes.py` cuts [0, 1] at
every breakpoint of the control, of the exogenous demand and of their delayed
images before it steps. `python main.py breakpoints` measures what that is
worth: on a single uniform grid the same fixed control's cost on P3 moves by
1.12 × 10⁻², and the exact bang-bang control of P2 misses the origin by
1.67 × 10⁻³ instead of 7.8 × 10⁻¹⁷. On P1, where nothing jumps, the two grids
agree to 2.2 × 10⁻¹⁶.

**What should and should not change.** The package is deterministic: there is
no randomness anywhere and no seed is set, because none is needed. Two runs on
one machine give bit-identical files. The comparison against a second
environment is written out, file by file and column by column, in
[`results/reproducibility.md`](results/reproducibility.md), and in machine
readable form in `results/reproducibility.json`; the run it compares against
is archived under `results/reference_runs/`. `code/compare_runs.py` rebuilds
both from any two result folders, and states in its own words what differed
between the two environments and what did not.

Three groups of numbers behave differently when you re-run on your own
machine, and `code/diff_results.py` reports them separately:

- **wall-clock columns** belong to the machine that produced them and always
  differ;
- **trajectory-error norms and iteration counts** – `err_u_L2`, `err_x_L2`,
  `nit` and the like – move by whole percent. The cost is quadratic in the
  solution near an optimum, so a cost that agrees in the eleventh digit pins
  the solution itself down only to about 10⁻⁶. The paper quotes these to one
  or two significant figures for exactly that reason;
- **everything the paper quotes** – costs, horizons, switch times, the errors
  against them, the attained rate and its violation – must agree, and
  `diff_results.py` says so in one line.

Quantities sitting at the integrator's floor, about 10⁻¹¹, or at machine
precision can move in their last digit between machines; that is the floor
itself moving, not the scheme.

## Everything `main.py` can do

```
python main.py                 the checks, about a minute
python main.py reproduce       recompute everything, 20-30 minutes
python main.py env             what interpreter and libraries are in use
python main.py experiments     only code/run_experiments.py
python main.py figures         only code/make_figures.py
python main.py tables          rebuild tables.md from results/
python main.py breakpoints     what the breakpoint splitting is worth
```

It returns 0 when every step passes and 1 otherwise, so it can be used in a
continuous-integration job as it stands. `verify.ps1`, `verify.sh`,
`reproduce.ps1` and `reproduce.sh` are one-line wrappers around it for people
who prefer a shell script.

## What is here

```
EQUATIONS.md          the 27 equations of the paper, as check_formulas.py reads them
PARAMETERS.md         every declared constant, with its source
MAPPING.md            which file and column each published number comes from
tables.md             Tables 1-5 of the paper, rebuilt by code/build_tables.py
main.py               the one entry point: verify, reproduce, env, figures,
                      experiments, tables
verify.ps1 / .sh      thin wrappers for `python main.py verify`
reproduce.ps1 / .sh   thin wrappers for `python main.py reproduce`

code/
  problems.py                 the three benchmark problems and their analytic solutions
  schemes.py                  SLCP, PWC, PWL and the shared transcription
  run_experiments.py          four self-tests, then every experiment -> results/
  make_figures.py             results/ -> figures/
  test_schemes.py             the unit tests
  build_tables.py             results/ -> tables.md
  compare_runs.py             two runs -> results/reproducibility.md
  check_environment.py        this interpreter vs the recorded one
  check_formulas.py           the 27 equations vs the code
  check_manuscript_numbers.py the numbers the paper quotes vs results/
  check_tables_unchanged.py   rebuilds the tables and diffs them
  diff_results.py             two result folders, value by value
  breakpoint_study.py         what the breakpoint splitting is worth

results/              CSV and JSON written by run_experiments.py
  reproducibility.md  the cross-environment comparison quoted in the paper
  reproducibility.json  the same, machine-readable
  reference_runs/     the archived run used in that comparison
figures/              the figures of the paper, drawn from results/
```

`code/make_figures.py` draws five figures; the paper uses four. `fig1` is not
used, on merit rather than for space: at the order shown, all four curves lie
on top of one another.

## Scope and limits

Three problems, one solver, one integrator, dynamics linear in the state, and
a mesh that is uniform and fixed. Nothing here bears on what adaptive mesh
refinement would achieve – that is what one does *after* choosing a
parameterization, and this study is about the choice.

## License and citation

Code is released under the MIT license; see [`LICENSE`](LICENSE). The result
files and figures may be reused under CC BY 4.0 with attribution to the paper.

If you use this package, please cite the paper and, if you refer to the
software itself, the archived release – see [`CITATION.cff`](CITATION.cff).
The archive is on Zenodo at
[https://doi.org/10.5281/zenodo.24854235](https://doi.org/10.5281/zenodo.24854235).
