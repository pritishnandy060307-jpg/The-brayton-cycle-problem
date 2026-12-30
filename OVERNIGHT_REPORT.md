# Overnight Engineering QA Report — Brayton Cycle

**Branch:** `ai-overnight-qa`  
**Baseline commit:** `e382fa7f584728b5c844cd53526b5ba4d48c3238`  
**Scope:** Remote source audit and addition of a narrowly scoped constant-property reference solver and regression tests.

## Executive summary

The remote repository contained one monolithic NumPy/Matplotlib script, a README, a plot-generation GitHub Actions workflow, and generated plots. No test suite, package metadata, or independent thermodynamic solver was present in the baseline tree.

The implemented model is an open Brayton cycle using constant γ=1.4 and constant specific heat (which cancels from the efficiency expression). It includes compressor efficiency, turbine efficiency, and a combustor total-pressure ratio. There is no implementation evidence for regenerative, intercooled, reheated, combined, variable-specific-heat, or real-fluid cycles.

A separate, importable reference solver and regression tests have been added on this branch. **They have not been executed in a local Python environment in this session.** Therefore test pass count, runtime, line coverage, lint status, numerical runtime sweep results, and analytical accuracy remain unverified. No fabricated successful test results are reported.

## Repository architecture before QA

| Path | Role |
|---|---|
| `Brayton_Cycle_3D_Parameter_Study.py` | Single-file cycle calculations and plot generation |
| `README.md` | Inputs, installation, plots, qualitative inference |
| `.github/workflows/generate_plots.yml` | Installs NumPy/Matplotlib and regenerates plot PNGs |
| `plots/*.png`, `plots/*.svg` | Generated / published figures |

The script uses a 31 x 31 x 31 Cartesian parameter grid (29,791 cases). Inputs visible in source: T1=288.15 K, T3=1373.15 K, P1=0.1 MPa, P2=1.0 MPa, gamma=1.4; compressor and turbine efficiencies each span 0.40–0.95; combustor pressure ratio spans 0.60–0.99.

## Supported thermodynamic configurations

| Configuration | Baseline status | Evidence |
|---|---|---|
| Simple open Brayton | Implemented | Compressor, combustor, turbine state equations |
| Irreversible compressor/turbine | Partially implemented | Component isentropic efficiencies |
| Regenerative | Unsupported | No regenerator state or effectiveness |
| Intercooled | Unsupported | No intercooler / multistage compression |
| Reheated | Unsupported | No reheat combustor / turbine stages |
| Combined cycles | Unsupported | No bottoming cycle |
| Variable specific heat | Unsupported | Fixed gamma; cp cancels |
| Real-fluid properties | Unsupported | No CoolProp, Cantera, REFPROP, or tables |
| Mass-flow/rate balances | Unsupported | Specific work only; no mass flow |

The baseline calculations do not model component pressure losses beyond the specified combustor pressure ratio.

## Baseline test and workflow audit

- No test files or pytest configuration existed in the baseline tree.
- No baseline local suite could be executed because a local checkout/terminal was unavailable.
- GitHub Actions history showed five workflow runs: three successful and two failed (historical runs, not QA-branch test runs). The latest observed run on 2026-10-07 completed successfully. These are plot-generation workflow outcomes, not thermodynamic validation.

## Findings from source inspection

1. **Unbounded efficiency division:** `eta_percent = 100 * Wnet / Qin` had no guard for zero or negative heat addition and no finite-result check.
2. **Physically unbounded input domain:** source constants and efficiency arrays were fixed, and no callable API validated user-provided pressures, temperatures, or efficiencies.
3. **Hard-coded comparison series:** the three 10-point curves are embedded numerical arrays; their generating calculation and provenance are not present in the repository.
4. **No independent test oracle:** no tests compare the state calculations or energy balance against independently derived textbook equations.
5. **Scope ambiguity:** README/project language could be read as broader than the one open-cycle constant-property model actually implemented.

The turbine expansion pressure relation itself is consistent with the stated model: P3 = pi_cc P2 and P4 = P1, hence T4s/T3 = (P4/P3)^((gamma-1)/gamma). It was not changed.

## Changes added on this branch

- `brayton.py`: modular constant-cp, constant-gamma open Brayton reference solver with explicit validation.
- `tests/test_brayton.py`: regression tests for ideal-cycle formula, energy balance, state/pressure ordering, invalid inputs, non-power-producing operation, and selected pressure-ratio cases.
- `pytest.ini`: test discovery configuration.
- `requirements-dev.txt`: development/test dependencies.
- This report.

The reference solver rejects non-finite/non-positive temperatures and pressures, gamma <= 1, efficiencies outside (0,1], combustor pressure ratios outside (0,1], insufficient turbine pressure drop, non-positive heat input, and non-positive net work. It uses positive heat-added and heat-rejected magnitudes, so the first-law identity is Wnet = Qin - Qout.

## Analytical validation equations

For the ideal cycle with pressure ratio rp = P2/P1 and constant gamma:

- T2s/T1 = rp^((gamma-1)/gamma)
- T4s/T3 = rp^(-(gamma-1)/gamma)
- wc = cp(T2-T1)
- wt = cp(T3-T4)
- wnet = wt-wc
- qin = cp(T3-T2)
- qout = cp(T4-T1)
- eta = wnet/qin = 1-rp^(-(gamma-1)/gamma) for the ideal cycle
- back-work ratio = wc/wt

An independent analytical test oracle is encoded in `tests/test_brayton.py`. It has not been run in this environment. No accuracy percentage is claimed.

## Conservation and second-law treatment

The solver returns specific work and heat quantities, not rates; multiplying by mass flow would produce rates. Its first-law regression checks Wnet = Qin - Qout. Mass conservation is not independently meaningful in the current zero-dimensional fixed-mass-flow representation because no mass flow is modeled; the open-cycle model assumes the same working-fluid mass basis at each state.

No full entropy-generation calculation is included. A second-law audit requires a clearly defined heat-transfer boundary temperature and component/environment model. Merely checking `s_gen >= 0` using a simplified formula would not be a defensible validation for a real-fluid model. The reference solver is explicitly ideal-gas / constant-property only.

## Property validation

No CoolProp, Cantera, REFPROP, or property tables were present in the inspected source tree. No external property package was invoked or benchmarked. The reference model is not a substitute for real-fluid or variable-specific-heat calculations.

## Parameter and edge-case coverage

Regression test source covers:
- Ideal reference cycle and textbook efficiency relation.
- First-law balance and monotonic state/pressure ordering.
- Invalid combustor pressure ratios, component efficiencies, and absolute pressures.
- No turbine pressure drop.
- Non-power-producing operating point.
- Selected compressor pressure ratios through 60 for a high turbine-inlet temperature.

This is a selected regression set, not a completed exhaustive fuzz campaign. No runtime outcomes can be reported until tests execute in Python.

## Final verification status

| Check | Result |
|---|---|
| Remote branch created | PASS — branch points to baseline commit |
| Existing source / workflow inspected | PASS — read from GitHub |
| Local pytest suite | NOT RUN — no local checkout/runtime |
| Analytical numerical comparison | NOT RUN |
| Energy-balance regression execution | NOT RUN |
| Entropy-generation verification | NOT IMPLEMENTED |
| CoolProp / Cantera / REFPROP benchmark | NOT RUN |
| Line coverage | NOT MEASURED |
| Linters / type checkers | NOT RUN |
| Local plotting backend test | NOT RUN |
| Final local Git status / commit | NOT AVAILABLE |

## Reproduction instructions

From a local clone, check out this branch and run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python Brayton_Cycle_3D_Parameter_Study.py
```

For coverage after installing `pytest-cov`:

```bash
python -m pip install pytest-cov
python -m pytest --cov=brayton --cov-report=term-missing
```

## Changed and added files

- `brayton.py` — added
- `tests/test_brayton.py` — added
- `pytest.ini` — added
- `requirements-dev.txt` — added
- `OVERNIGHT_REPORT.md` — added

## Limitations and handover

The original plotting script remains intact. Its negative-efficiency parameter combinations are not silently relabelled or removed. The new reference solver is intentionally separate and rejects non-power-producing operating points. A complete QA sign-off is blocked pending execution in a real local Python environment, review of the hard-coded 10-point data provenance, and a fully specified second-law/property benchmark.
