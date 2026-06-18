# Tests

This directory is the canonical test suite for the FUSE NT FPP Lengyel sandbox.
Older tests live under `code/tests/` and `code/server/*_test*.sh`; those are
the originals and remain the source of truth for test logic. The scripts
in **this** directory are wrappers + the new P2 tests from review-7.

## Quick reference

| Test | When to run | What it checks |
|---|---|---|
| `test_engine_parses.sh` | After every .jl edit | Julia parse (engine + BPM) |
| `test_ci_guard.sh` | After every engine change | Catches 4.4×10⁴ MW/m² PT garbage regression |
| `test_pt_guard.sh` | After PT/equilibrium changes | NT/PT bit-identical + PT-GUARD on PT |
| `test_stangeby_shim.sh` | After BPM changes | Stangeby shim fields present and correct |
| `test_ipb98y2_canonical.py` | After H98/tau_e changes | FUSE τ_e_h98 vs IPB98(y,2) canonical |
| `test_qrad_regression.py` | After BPM PR A lands | Stangeby q_rad change < 5% under commit A |
| `test_boundary_closed_curve.py` | After PT/boundary changes | FPP PT outline is a closed polygon (>=32 points) |
| `test_nt_bit_identical.sh` | Before tagging | NT 3-case results bit-identical to previous version |

## Usage

```bash
# Run all tests that don't require a julia runtime
bash tests/run_all_quick.sh

# Run the full suite (requires julia + WSL)
bash tests/run_all_full.sh
```

## Adding a new test

1. Create the test file at `tests/test_<name>.<ext>` (use `.sh` for shell, `.py` for Python, `.jl` for Julia)
2. Add the test to the appropriate `run_all_*.sh` aggregator
3. Update `CONTRIBUTING.md` testing table
4. Add an `[Unreleased]` CHANGELOG entry describing the test
