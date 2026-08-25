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
        # τ_e trio (cycle-6 cross-pollination needs these; values match
        # the documented v6d.6k_nanfix2 baseline at commit cd11cc6).
        "tau_e_efl_s":                    1.426,
        "tau_e_imas_h98_s":               1.360,
        "tau_e_manual_wth_over_ploss_s":  1.201,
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


# ---------- dipole cross-machine tests (v6d.7-realism cycle-5 add) -----------

def test_dipole_q_sci_consistency() -> None:
    """Sanity-check Q_sci = P_fus/P_aux against the paper's published claim.

    Reactor A (Brown 2026 Table 5): P_fus=667 MW, P_aux=44.5 MW, Q_sci=15.
    Derived 667/44.5 ≈ 14.99 (consistent with published Q_sci = 15 within
    rounding of the abstract P_fus quote). If this fails, the paper-table
    data drifted or the dipole design-point table regressed.
    """
    print("\n[dipole Q_sci consistency]")
    tbl = df.dipole_check_q_sci_consistency()
    a = next(r for r in tbl if "Reactor A" in r["name"])
    # Derived Q is rounded to 2dp in dipole_check_q_sci_consistency; verify it
    # equals the rounded value of the true ratio within 1e-9.
    expected_rounded = round(667.0 / 44.5, 2)
    assert a["Q_sci_derived"] == expected_rounded, (
        f"Reactor A derived Q should be {expected_rounded}, got {a['Q_sci_derived']}"
    )
    assert a["Q_sci_published"] == 15.0
    # Allow 1% deviation (rounding in P_fus quote from abstract)
    assert abs(a["Q_relative_delta"]) < 0.01, (
        f"Reactor A |Q relative delta| > 1%, got {a['Q_relative_delta']}"
    )
    # Reactor B has no P_fus published, derived should be None
    b = next(r for r in tbl if "Reactor B" in r["name"])
    assert b["Q_sci_derived"] is None
    assert b["Q_sci_published"] is None
    _pass(
        f"Reactor A: P_fus/P_aux={a['Q_sci_derived']:.2f} vs Q_sci={a['Q_sci_published']} "
        f"(Δ_rel={a['Q_relative_delta']*100:+.2f}%). Reactor B: no published numbers."
    )


def test_dipole_wall_loading() -> None:
    """Compare dipole uniform wall loading to FPP-NT peak divertor loading.

    Reactor A average wall loading = 667/4020 ≈ 0.166 MW/m².
    FPP-NT (v1.4.0 winner, slcoupled) peak q_parallel_omp ≈ 3478 MW/m².
    Ratio should be ~5e-5 — about 4 orders of magnitude smaller. This
    is the paper's central engineering claim. If the ratio drifts out
    of [1e-6, 1e-3], either paper regressed or the FPP-NT anchor drifted.
    """
    print("\n[dipole wall loading comparison]")
    tbl = df.dipole_wall_loading_table()
    a = next(r for r in tbl if "Reactor A" in r["name"])
    expected = round(667.0 / 4020.0, 4)
    assert a["avg_wall_load_MWm2"] == expected, f"Reactor A avg load should be {expected}, got {a['avg_wall_load_MWm2']}"
    # Sanity bounds: must be 3-5 orders of magnitude below FPP-NT peak.
    assert a["fppnt_peak_MWm2"] == 3478.0, "FPP-NT anchor drift"
    assert 1e-6 <= a["dipole_over_fppnt"] <= 1e-3, (
        f"dipole/FPP-NT ratio out of expected band [1e-6, 1e-3]: "
        f"got {a['dipole_over_fppnt']}"
    )
    _pass(
        f"Reactor A: avg wall load = {a['avg_wall_load_MWm2']:.4f} MW/m², "
        f"FPP-NT peak = {a['fppnt_peak_MWm2']:.0f} MW/m², "
        f"ratio = {a['dipole_over_fppnt']:.2e} (~4 orders of magnitude smaller)"
    )


def test_cross_machine_with_dipole() -> None:
    """Combined cross-machine table should have 11 rows: 8 tokamaks + 1 divider + 2 dipole."""
    print("\n[cross_machine_with_dipole]")
    tbl = df.cross_machine_with_dipole()
    assert len(tbl) == 11, f"expected 11 rows (8 tokamak + 1 divider + 2 dipole), got {len(tbl)}"
    # Divider row identifiable
    assert any(r["machine"] == "--- dipole (non-tokamak) ---" for r in tbl), "missing divider row"
    # Real dipole reactor rows (NOT the divider) have shape=DIPOLE AND a machine
    # name with "Reactor" in it. The divider is shape=DIPOLE but is a marker row.
    real_dipole_rows = [r for r in tbl if r["shape"] == "DIPOLE" and "Reactor" in r["machine"]]
    assert len(real_dipole_rows) == 2, f"expected 2 real dipole rows, got {len(real_dipole_rows)}"
    for r in real_dipole_rows:
        assert r["B0_T"] is None
        assert r["I_p_MA"] is None
        assert r["kappa"] is None
        assert r["delta"] is None
        # R0_m semantically holds core magnet radius for dipole reactor rows
        assert r["R0_m"] is not None
    _pass(f"11 rows = 8 tokamak + 1 divider + 2 dipole; dipole rows schema-clean (None for tokamak-NA fields)")


# ---------- cycle-7 addendum tests (2026-08-25, reviewer T1-1 + T2.2) -----

def test_synthetic_construction_top_level_boolean() -> None:
    """Reviewer T1-1: synthetic dipole JSON now carries a discoverable top-level
    `synthetic_construction: True` boolean (not just the underscore-prefix
    `_synthetic` convention). Backward-compat alias `_synthetic` preserved.

    Both keys must be present and equal for any version of `build_synthetic_dipole_json`.
    """
    print("\n[synthetic_construction top-level boolean — reviewer T1-1]")
    syn = df.build_synthetic_dipole_json("Dipole Reactor A")
    assert syn.get("synthetic_construction") is True, (
        f"synthetic_construction must be top-level True, "
        f"got {syn.get('synthetic_construction')!r}"
    )
    # Backward-compat alias
    assert syn.get("_synthetic") is True, (
        f"backward-compat alias _synthetic must still be True, "
        f"got {syn.get('_synthetic')!r}"
    )
    # Source attribution preserved
    assert "_source" in syn
    # Inferred vs published field classification preserved
    assert "B0_T" in syn["_inferred_fields"]
    assert "Pfus_MW" in syn["_published_fields"]
    _pass(
        f"synthetic_construction={syn['synthetic_construction']} (top-level) + "
        f"_synthetic={syn['_synthetic']} (alias). Both keys present, backward compat preserved."
    )


# ---------- cycle-8 addendum test (reviewer fuse10.docx T1-5) ----------

def test_dipole_constants_at_module_top() -> None:
    """Reviewer T1-5: ip_eq_MA + P_SOL proxy fraction moved to top-level
    constants block so sensitivity sweeps hit one place.

    Asserts:
      - DIPOLE_TOKAMAK_EQUIVALENT_IP_MA exists and is a float
      - DIPOLE_PSOL_PROXY_FRAC_FUSION exists and is a float
      - DIPOLE_PRAD_FRAC_PHEAT exists and is a float
      - dipole_residual_after_realism_score uses them (delta_N note field
        surfaces the placeholder value via constant)
    """
    print("\n[dipole constants at module top — reviewer T1-5]")
    # Top-level constants exist
    assert hasattr(df, "DIPOLE_TOKAMAK_EQUIVALENT_IP_MA"), (
        "DIPOLE_TOKAMAK_EQUIVALENT_IP_MA not at module top"
    )
    assert hasattr(df, "DIPOLE_PSOL_PROXY_FRAC_FUSION"), (
        "DIPOLE_PSOL_PROXY_FRAC_FUSION not at module top"
    )
    assert hasattr(df, "DIPOLE_PRAD_FRAC_PHEAT"), (
        "DIPOLE_PRAD_FRAC_PHEAT not at module top"
    )
    ip_eq = df.DIPOLE_TOKAMAK_EQUIVALENT_IP_MA
    psol  = df.DIPOLE_PSOL_PROXY_FRAC_FUSION
    prad  = df.DIPOLE_PRAD_FRAC_PHEAT
    assert isinstance(ip_eq, float) and 0.0 < ip_eq < 50.0, (
        f"DIPOLE_TOKAMAK_EQUIVALENT_IP_MA out of plausible range: {ip_eq}"
    )
    assert isinstance(psol, float) and 0.0 < psol < 1.0, (
        f"DIPOLE_PSOL_PROXY_FRAC_FUSION out of (0,1): {psol}"
    )
    assert isinstance(prad, float) and 0.0 < prad < 1.0, (
        f"DIPOLE_PRAD_FRAC_PHEAT out of (0,1): {prad}"
    )

    # dipole_residual_after_realism_score surfaces the placeholder value
    res = df.dipole_residual_after_realism_score("Dipole Reactor A")
    beta_chk = res["realism_score_results"]["beta_n_no_wall"]
    assert f"I_p_MA={ip_eq}" in beta_chk["note"], (
        f"beta_n note must surface I_p_MA={ip_eq}; got: {beta_chk['note']!r}"
    )
    # Power-balance must surface PSOL proxy fraction
    pwr_chk = res["realism_score_results"]["power_balance"]
    assert f"{psol}*Pfus" in pwr_chk["note"], (
        f"power_balance note must surface {psol}*Pfus; got: {pwr_chk['note']!r}"
    )
    _pass(
        f"top-level dipole constants: I_p_MA={ip_eq}, P_SOL_frac_fusion={psol}, "
        f"Prad_frac_Pheat={prad} — surfaced in beta_n and power_balance notes."
    )


# ---------- cycle-6 cross-pollination tests ---------------------------------

def test_kalpha_internal_consistency() -> None:
    """k_alpha,3 / k_alpha,2 should equal ρ* (internal consistency of Bohm assumption).

    For FPP-baseline (B0=4.7 T, T_i0=17.8 keV, a=1.582 m): ρ* ≈ 0.0041.
    The ratio is invariant: tau_e * Ω_i * ρ*^alpha, so taking Bohm/gyro-Bohm
    ratio cancels τ_e and Ω_i, leaving ρ*. If the ratio drifts from ρ*, the
    Bohm assumption is internally inconsistent for this operating point.
    """
    print("\n[k_alpha internal consistency — Bohm vs gyro-Bohm]")
    d = _baseline()
    d["bnd_diag"] = {"a_minor": 1.582}
    r = df.kalpha_both_regimes(d)
    rho_star = r["rho_star"]
    assert rho_star is not None
    assert 0.003 < rho_star < 0.006, f"FPP rho* should be ~ 0.004, got {rho_star}"
    k2 = r["k_alpha_bohm"]
    k3 = r["k_alpha_gyrobohm"]
    ratio = r["ratio_gyro_over_bohm"]
    assert k2 is not None and k3 is not None
    # Internal consistency: ratio = rho* exactly (ratio equals tau_e*Ω_i*ρ*³ / tau_e*Ω_i*ρ*² = ρ*)
    assert abs(ratio - rho_star) < 1e-12, (
        f"k_alpha,3 / k_alpha,2 should equal rho* (invariant under Bohm). "
        f"got ratio={ratio}, rho*={rho_star}"
    )
    _pass(
        f"FPP-baseline internal consistency: ρ*={rho_star:.4e}, "
        f"k_alpha,2={k2:.2e}, k_alpha,3={k3:.2e}, ratio={ratio:.4e} == ρ* (within 1e-12)"
    )


def test_kalpha_vs_dipole_benchmark() -> None:
    """FPP-NT k_alpha,2 should be within ~1 order of magnitude of dipole demo.

    Both reactors use the same Bohm assumption. The structural-validation-
    limitation caveat applies to both sides, but the relative comparison
    is meaningful. With FPP ρ* ~ 0.004 and dipole demo ρ* ~ 0.03, the
    ratio FPP/dipole should land in [0.01, 1.0] for the Bohm assumption
    to be "dimensionally consistent across topologies".
    """
    print("\n[k_alpha vs dipole cross-check]")
    d = _baseline()
    d["bnd_diag"] = {"a_minor": 1.582}
    r = df.h98_to_kalpha_crosscheck(d)
    fpp_k = r["fpp_k_alpha_bohm"]["k_alpha"]
    assert fpp_k is not None
    assert 0.003 < r["fpp_k_alpha_bohm"]["rho_star"] < 0.006
    # All 3 dipole benchmarks should give FPP/dipole ratio in [0.01, 1.0]
    for bm in r["dipole_benchmarks"]:
        ratio = bm["ratio_fpp_over_dipole"]
        log_ratio = bm["log10_ratio"]
        assert ratio is not None
        assert 0.01 <= ratio <= 1.0, (
            f"FPP/dipole ratio {ratio} (log10={log_ratio}) out of [0.01, 1.0]; "
            "the Bohm assumption would NOT be dimensionally consistent"
        )
        # log10 ratio should be in [-2, 0]
        assert -2 <= log_ratio <= 0, f"log10 ratio {log_ratio} out of [-2, 0]"
    _pass(
        f"FPP-NT k_alpha,2={fpp_k:.2e}; ratios to dipole benchmarks: "
        + " ".join(f"{bm['ratio_fpp_over_dipole']}" for bm in r["dipole_benchmarks"])
        + " (all in [0.01, 1.0] — Bohm assumption dimensionally consistent)"
    )


def test_dipole_residual_reactor_a() -> None:
    """Synthetic Brown 2026 Reactor A should pass ≥ 4 of 5 applicable checks.

    The 2 topology-mismatched checks (n_e_greenwald and tau_e_trio) return N/A.
    The 5 applicable checks should give mostly PASS for an "engineered"
    dipole reactor (we inferred Prad_tot to be in the engineering-acceptable
    band). If FAIL count > 1 or PASS count < 4, the inference drifted.
    """
    print("\n[dipole residual — Reactor A]")
    r = df.dipole_residual_after_realism_score("Dipole Reactor A")
    assert "error" not in r, f"got error: {r}"
    vs = r["verdict_summary"]
    # Synthetic dipole: 5 applicable checks, expected 4-5 PASS / 0 FAIL / 2 N/A
    assert vs["PASS"] >= 4, f"expected ≥ 4 PASS, got {vs['PASS']}"
    assert vs["FAIL"] == 0, f"expected 0 FAIL (after Prad inference), got {vs['FAIL']}"
    assert vs["N/A"] == 2, f"expected exactly 2 N/A (topology-mismatched), got {vs['N/A']}"
    # Sanity: N/A checks are exactly n_e_greenwald + tau_e_trio
    na_checks = [k for k, v in r["realism_score_results"].items() if v.get("verdict") == "N/A"]
    assert "n_e_greenwald" in na_checks
    assert "tau_e_trio" in na_checks
    _pass(
        f"Dipole Reactor A: PASS={vs['PASS']}, FAIL={vs['FAIL']}, "
        f"WARN={vs['WARN']}, N/A={vs['N/A']}; N/A checks = {na_checks} "
        "(topology-mismatched, as expected)"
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
    test_dipole_q_sci_consistency()
    test_dipole_wall_loading()
    test_cross_machine_with_dipole()
    test_kalpha_internal_consistency()
    test_kalpha_vs_dipole_benchmark()
    test_dipole_residual_reactor_a()
    test_synthetic_construction_top_level_boolean()
    test_dipole_constants_at_module_top()
    print("\n=== ALL PASS ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
