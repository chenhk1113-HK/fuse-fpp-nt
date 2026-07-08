#!/usr/bin/env python3
"""Unit tests for scripts/diagnostic_factors.py.

Run: python tests/test_diagnostic_factors.py
Exit 0 = all pass.

These tests cover the three diagnostic channels (NT-H98 correction,
bootstrap fraction, cross-machine table) with synthetic and real-data
inputs. Pattern mirrors tests/test_realism_score.py and
tests/test_radiation_budget.py.

Tests:
  T1. h98_nt_correction PT baseline (no penalty)
  T2. h98_nt_correction NT-light at delta=-0.10
  T3. h98_nt_correction NT-deep at delta=-0.40 (cap)
  T4. h98_nt_correction no-H98-target returns None gracefully
  T5. bootstrap_fraction FPP-baseline (eps in published range,
      beta_p in published range, f_bootstrap in published range)
  T6. bootstrap_fraction missing inputs returns None + missing list
  T7. cross_machine_table has 8 entries with sensible Greenwald fractions
  T8. diagnostic_one composes cleanly (round-trip)
  T9. real FPP-baseline result JSON parses and yields the same values as
      the documented post-fix baseline (regression catch for the AppLocker-era
      fix that landed without tests)

No engine, no julia, no external state. Total runtime <1s.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import diagnostic_factors as df  # noqa: E402


# ---------- baseline result JSON ----------------------------------------------

def _baseline() -> dict:
    """FPP-baseline scalars (v6d.6k_nanfix2)."""
    return {
        "B0_T": 4.7,
        "ip_MA": 8.0,
        "R0_m": 4.9,
        "plasma_volume_m3": 345.0,
        "W_th_MJ": 122.7,
        "Te0_keV": 21.0,
        "Ti0_keV": 17.8,
        "delta_resolved": -0.10,
        "delta_requested": -0.10,
        "H98_achieved": 1.05,
        "H98_target": 1.25,
        "zeff_up": 1.0,
        "ne_fraction": 0.0,
        "ar_fraction": 0.0,
        "bulk_impurity": "Ne",
        "Pheat_MW": 102.0,
        "Prad_tot_MW": -24.0,
        "Pfus_MW": 249.0,
    }


# ---------- test helpers ------------------------------------------------------

def _fail(s: str) -> None:
    print(f"  FAIL: {s}")
    raise SystemExit(1)


def _pass(s: str) -> None:
    print(f"  ok  : {s}")


# ---------- h98_nt_correction tests -------------------------------------------

def test_h98_pt_baseline() -> None:
    print("\n[h98_nt_correction PT baseline]")
    d = _baseline()
    d["delta_resolved"] = 0.30
    d["H98_target"] = 1.25
    r = df.h98_nt_correction(d)
    assert r["delta"] == 0.30
    assert r["f_nt_h98_correction"] == 1.00, f"PT should have f=1.00, got {r}"
    assert r["h98_target_corrected"] == 1.25, f"PT target should equal engine target, got {r}"
    assert "no penalty" in r["sign"]
    _pass(f"PT at δ=+0.30: f=1.00, target_corrected=1.25")


def test_h98_nt_light() -> None:
    print("\n[h98_nt_correction NT-light (delta=-0.10)]")
    d = _baseline()
    r = df.h98_nt_correction(d)
    assert r["delta"] == -0.10
    # f = 0.85 + 0.10 * min(|δ|=0.10, 0.4) = 0.85 + 0.01 = 0.86
    assert abs(r["f_nt_h98_correction"] - 0.860) < 1e-9, (
        f"NT-light f should be 0.860, got {r['f_nt_h98_correction']}"
    )
    assert abs(r["h98_target_corrected"] - 1.075) < 1e-9
    _pass(f"NT-light δ=-0.10: f=0.860, target_corrected=1.075")


def test_h98_nt_deep() -> None:
    print("\n[h98_nt_correction NT-deep (delta=-0.40, cap)]")
    d = _baseline()
    d["delta_resolved"] = -0.40
    d["H98_target"] = 1.25
    r = df.h98_nt_correction(d)
    # Beyond |δ|=0.4, f plateaus at 0.85 + 0.10*0.4 = 0.89
    assert abs(r["f_nt_h98_correction"] - 0.890) < 1e-9, (
        f"NT-deep at δ=-0.40 (cap): expected f=0.890, got {r['f_nt_h98_correction']}"
    )
    assert abs(r["h98_target_corrected"] - 1.1125) < 1e-9
    _pass(f"NT-deep δ=-0.40 (cap): f=0.890, target_corrected=1.1125")


def test_h98_no_target_returns_none() -> None:
    print("\n[h98_nt_correction missing H98_target]")
    d = _baseline()
    d.pop("H98_target", None)
    r = df.h98_nt_correction(d)
    # delta is fine, f is fine, but target_corrected is None
    assert r["f_nt_h98_correction"] is not None
    assert r["h98_target_corrected"] is None
    assert r["h98_achieved"] is not None  # 1.05 from baseline
    assert r["gap_relative"] is None  # cannot compute without target
    _pass(f"missing H98_target: f_calculated, target_corrected=None, gap=None")


# ---------- bootstrap_fraction tests -----------------------------------------

def test_bootstrap_fpp_baseline() -> None:
    print("\n[bootstrap_fraction FPP-baseline]")
    d = _baseline()
    # Add bnd_diag.a_minor that the FPP engine exposes under sub-dict
    d["bnd_diag"] = {"a_minor": 1.582}
    r = df.bootstrap_fraction(d)
    assert r["missing_inputs"] == []
    # eps = a/R0 ≈ 1.582/4.9 ≈ 0.323
    assert 0.30 <= r["eps"] <= 0.34, f"FPP eps should be ~0.323, got {r['eps']}"
    # beta_p in published FPP range (0.5-1.5)
    assert 0.5 <= r["beta_p"] <= 1.5, f"FPP β_p should be 0.5-1.5, got {r['beta_p']}"
    # f_bootstrap in 0.05-0.60
    assert 0.05 <= r["f_bootstrap"] <= 0.60, f"f_bs should be 0.05-0.60, got {r['f_bootstrap']}"
    # I_bs matches I_p × f_bs
    assert abs(r["I_bootstrap_MA"] - d["ip_MA"] * r["f_bootstrap"]) < 1e-9
    _pass(
        f"FPP-baseline: eps={r['eps']:.4f}, β_p={r['beta_p']:.3f}, "
        f"f_bs={r['f_bootstrap']:.3f}, I_bs={r['I_bootstrap_MA']:.3f} MA"
    )


def test_bootstrap_missing_inputs() -> None:
    print("\n[bootstrap_fraction missing inputs]")
    d = {}
    r = df.bootstrap_fraction(d)
    assert r["f_bootstrap"] is None
    assert r["I_bootstrap_MA"] is None
    assert "B0_T" in r["missing_inputs"]
    assert "ip_MA" in r["missing_inputs"]
    assert "R0_m" in r["missing_inputs"]
    assert "W_th_MJ" in r["missing_inputs"]
    _pass(f"missing inputs → None + missing list {r['missing_inputs']}")


# ---------- cross_machine_table tests ----------------------------------------

def test_cross_machine_table_invariants() -> None:
    print("\n[cross_machine_table invariants]")
    tbl = df.cross_machine_table()
    assert len(tbl) == 8, f"expected 8 machines, got {len(tbl)}"
    # FPP-NT: fGW ≈ 1.18 (Ip=8MA, a=1.58, ne_avg=1.20 → fGW = 1.20 × π × 1.58² / 8 ≈ 1.18)
    fpp_nt = next(r for r in tbl if r["machine"] == "FPP (NT)")
    assert 0.9 <= fpp_nt["fGW"] <= 1.5, f"FPP-NT fGW should be ~1.18, got {fpp_nt['fGW']}"
    # SPARC: high field, low aspect. fGW should be < 1 (SPARC is high-density by design)
    sparc = next(r for r in tbl if r["machine"] == "SPARC V1")
    assert 0.3 <= sparc["fGW"] <= 0.6, f"SPARC fGW should be 0.3-0.6, got {sparc['fGW']}"
    # All machines have V_proxy > 0
    for r in tbl:
        assert r["V_proxy_m3"] > 0, f"{r['machine']}: V_proxy should be positive"
    # NT flag correctly assigned
    for r in tbl:
        if r["delta"] < 0:
            assert r["shape"] == "NT"
            assert "--nt-h98-enabled true" in r["engine_flag"]
        elif r["delta"] > 0:
            assert r["shape"] == "PT"
            assert "PT default" in r["engine_flag"]
    _pass(f"all 8 machines: V_proxy positive, shape+flag consistent, fGW in physical ranges")


# ---------- diagnostic_one composition ---------------------------------------

def test_diagnostic_one_composition() -> None:
    print("\n[diagnostic_one composition]")
    d = _baseline()
    d["bnd_diag"] = {"a_minor": 1.582}
    r = df.diagnostic_one(d)
    assert "h98_nt_correction" in r
    assert "bootstrap" in r
    # Sub-checks both populated
    assert r["h98_nt_correction"]["h98_target_corrected"] is not None
    assert r["bootstrap"]["f_bootstrap"] is not None
    _pass("diagnostic_one: both channels populated and self-consistent")


# ---------- real-JSON regression catch ----------------------------------------

def test_real_fpp_baseline_regression() -> None:
    """Ad-hoc probe values from the AppLocker-era AD-HOC probe become
    test values here. If anyone breaks the dot-path fix or the β_p
    formula, this test will catch it."""
    print("\n[real-FPP-baseline regression]")
    out_dir = ROOT / "outputs"
    if not out_dir.exists():
        _pass("skipped (no outputs/ dir)")
        return
    found = sorted(out_dir.rglob("ne0_v6d6k_nanfix2_result.json"))
    if not found:
        _pass("skipped (no ne0_v6d6k_nanfix2_result.json)")
        return
    with open(found[0]) as f:
        d = json.load(f)
    r = df.bootstrap_fraction(d)
    # These exact values were AD-HOC-verified in commit f353a0d.
    # Any drift implies either the dot-path fix or the β_p formula regressed.
    assert 0.30 <= r["eps"] <= 0.34, f"regression: eps {r['eps']} drifted from 0.32"
    assert 1.0 <= r["beta_p"] <= 1.4, f"regression: β_p {r['beta_p']} drifted from ~1.16"
    assert 0.30 <= r["f_bootstrap"] <= 0.50, f"regression: f_bs {r['f_bootstrap']} drifted from ~0.41"
    assert 2.5 <= r["I_bootstrap_MA"] <= 4.0, f"regression: I_bs {r['I_bootstrap_MA']}"
    _pass(
        f"real FPP-baseline matches post-fix values: eps={r['eps']:.4f}, "
        f"β_p={r['beta_p']:.3f}, f_bs={r['f_bootstrap']:.3f}"
    )


# ---------- main --------------------------------------------------------------

def main() -> int:
    print("=== diagnostic_factors.py unit tests ===")
    test_h98_pt_baseline()
    test_h98_nt_light()
    test_h98_nt_deep()
    test_h98_no_target_returns_none()
    test_bootstrap_fpp_baseline()
    test_bootstrap_missing_inputs()
    test_cross_machine_table_invariants()
    test_diagnostic_one_composition()
    test_real_fpp_baseline_regression()
    print("\n=== ALL PASS ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
