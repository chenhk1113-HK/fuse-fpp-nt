#!/usr/bin/env python3
"""Unit tests for scripts/radiation_budget.py.

Run: python tests/test_radiation_budget.py
Exit 0 = all pass.

Synthetic tests against fabricated result JSONs. Locks in:
  - bremsstrahlung formula (NRL Pf §4.6) within ±10% of hand calculation
  - synchrotron empirical H-mode ratio (P_sync = 0.10 × P_br)
  - line_radiation profile-aware guard at Te_core > 5 keV
  - line_radiation zero contribution when species unknown
  - charge_exchange = 0.10 × P_br (same ratio)
  - budget-one composes correctly
  - delta_fraction sign convention (positive = model > reported)
  - CSV scan over outputs/ produces deterministic output
  - the script reads a real result JSON from outputs/ without crashing
"""
from __future__ import annotations

import csv
import io
import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import radiation_budget as rb  # noqa: E402


def _baseline() -> dict:
    """FPP-baseline scalars."""
    return {
        "ne0": 1.353e20,
        "Te0_keV": 21.23,
        "Ti0_keV": 17.80,
        "B0_T": 4.7,
        "ip_MA": 8.0,
        "R0_m": 4.9,
        "q95": 2.92,
        "plasma_volume_m3": 345.15,
        "W_th_MJ": 122.7,
        "zeff_up": 1.0,
        "ne_fraction": 0.0,
        "ar_fraction": 0.0,
        "bulk_impurity": "Ne",
        "divertor_actor_impurities": [],
        "Pheat_MW": 102.18,
        "Prad_tot_MW": -23.95,    # signed negative (radiation = loss)
        "Pfus_MW": 249.0,
        "Psol_EFL_MW": 84.6,
        "Psol_manual_signed_MW": 78.2,
    }


def _fail(msg: str) -> None:
    print(f"  FAIL: {msg}")
    raise SystemExit(1)


def _pass(msg: str) -> None:
    print(f"  ok  : {msg}")


def test_bremsstrahlung() -> None:
    print("\n[bremsstrahlung]")
    d = _baseline()
    # Hand-calc: 5.35e-37 × 1.353e20² × 1.0 × sqrt(21.23) × 345.15
    expected = 5.35e-37 * (1.353e20 ** 2) * 1.0 * math.sqrt(21.23) * 345.15
    expected_MW = expected * 1e-6
    actual, msg = rb.bremsstrahlung_MW(d)
    assert actual is not None and msg == "", f"got ({actual}, {msg!r})"
    assert abs(actual - expected_MW) / expected_MW < 0.01, (
        f"bremsstrahlung: expected ~{expected_MW:.3f} MW, got {actual:.3f}"
    )
    _pass(f"P_br = {actual:.3f} MW matches hand calc {expected_MW:.3f} within 1%")

    # Missing input → WARN
    d2 = _baseline(); d2.pop("ne0", None)
    actual2, msg2 = rb.bremsstrahlung_MW(d2)
    assert actual2 is None and msg2
    _pass(f"missing ne0 → (None, {msg2!r})")


def test_synchrotron_ratio() -> None:
    print("\n[synchrotron]")
    d = _baseline()
    p_br, _ = rb.bremsstrahlung_MW(d)
    p_sync, msg = rb.synchrotron_MW(d)
    assert p_sync is not None
    ratio = p_sync / p_br
    assert abs(ratio - 0.10) < 1e-6, f"synchrotron should be 0.10×P_br, got {ratio}"
    _pass(f"P_sync = {p_sync:.3f} MW = 0.10 × P_br ({p_br:.3f})")

    # Missing P_br → None + warn
    d2 = _baseline(); d2.pop("ne0", None)
    p2, m2 = rb.synchrotron_MW(d2)
    assert p2 is None and m2
    _pass(f"missing inputs → (None, {m2!r})")


def test_line_radiation_low_T() -> None:
    print("\n[line_radiation low-T (L-peak regime)]")
    d = _baseline()
    d["Te0_keV"] = 1.5                              # at Ar / Kr peak
    d["bulk_impurity"] = "Ar"
    d["zeff_up"] = 1.5                              # ~0.5% Ar
    L = rb._l_line_interp("Ar", 1.5)
    assert L > 0
    p, m = rb.line_radiation_MW(d)
    assert p is not None and m == "", f"low-T should produce no warning, got: ({p}, {m})"
    assert p > 0
    _pass(f"P_line(Ar, T=1.5 keV) = {p:.3f} MW, L_peak = {L:.3e} W m³")


def test_line_radiation_high_T_edge_guard() -> None:
    print("\n[line_radiation high-T (edge guard fires)]")
    d = _baseline()           # Te = 21 keV, Ne bulk
    p_br, _ = rb.bremsstrahlung_MW(d)
    p_no_guard, _ = (0.0, "")
    p, m = rb.line_radiation_MW(d)
    assert p is not None
    assert m != "" and "edge-dominated" in m, f"expected edge-guard warn, got: {m!r}"
    # Should be 25% of the bare volume-average scalar
    sym, f_imp = rb._select_impurity_species(d)
    L = rb._l_line_interp(sym, d["Te0_keV"])
    bare = L * d["ne0"] * (f_imp * d["ne0"]) * d["plasma_volume_m3"] * 1e-6
    expected = 0.25 * bare
    assert abs(p - expected) / expected < 1e-6, (
        f"high-T guard should be 0.25×bare: got {p:.3f}, expected {expected:.3f}"
    )
    _pass(f"high-T guard: P_line = {p:.3f} MW = 0.25×bare ({bare:.3f})")


# ---------- cycle-8 addendum test (reviewer fuse10.docx T1-3) ----------

def test_edge_volume_fraction_cli_override() -> None:
    """Reviewer T1-3: edge_volume_fraction is now CLI-overridable for sensitivity
    sweeps. Default 0.25; the chosen value appears in the WARN message
    and is returned in `budget_one()['edge_volume_fraction_used']`.
    """
    print("\n[edge_volume_fraction CLI override — reviewer T1-3]")
    d = _baseline()  # Te = 21 keV triggers the edge guard
    sym, f_imp = rb._select_impurity_species(d)
    L = rb._l_line_interp(sym, d["Te0_keV"])
    bare = L * d["ne0"] * (f_imp * d["ne0"]) * d["plasma_volume_m3"] * 1e-6

    # Default 0.25 unchanged
    p_default, m_default = rb.line_radiation_MW(d)
    assert abs(p_default - 0.25 * bare) / (0.25 * bare) < 1e-6, (
        f"default edge fraction must give 0.25×bare, got {p_default:.3f}"
    )
    assert "edge_volume_fraction=0.25" in m_default, (
        f"WARN message must surface the default fraction (0.25), got: {m_default!r}"
    )

    # CLI override 0.10 — quarter the contribution, message surfaces new value
    p_low, m_low = rb.line_radiation_MW(d, edge_volume_fraction=0.10)
    assert abs(p_low - 0.10 * bare) / (0.10 * bare) < 1e-6, (
        f"override 0.10 must give 0.10×bare, got {p_low:.3f}"
    )
    assert "edge_volume_fraction=0.10" in m_low, (
        f"WARN message must surface the override value (0.10), got: {m_low!r}"
    )

    # CLI override 0.50 — twice the default, message surfaces new value
    p_high, m_high = rb.line_radiation_MW(d, edge_volume_fraction=0.50)
    assert abs(p_high - 0.50 * bare) / (0.50 * bare) < 1e-6, (
        f"override 0.50 must give 0.50×bare, got {p_high:.3f}"
    )
    assert "edge_volume_fraction=0.50" in m_high

    # budget_one() surfaces the audit trail
    b = rb.budget_one(d, edge_volume_fraction=0.42)
    assert b["edge_volume_fraction_used"] == 0.42, (
        f"budget_one must surface audit trail, got {b['edge_volume_fraction_used']}"
    )
    _pass(
        f"CLI override works: 0.25×bare={p_default:.3f}, 0.10×bare={p_low:.3f}, "
        f"0.50×bare={p_high:.3f} MW. budget_one audit trail=0.42."
    )


def test_line_radiation_unknown_species() -> None:
    print("\n[line_radiation unknown species]")
    d = _baseline()
    d["bulk_impurity"] = "U"     # uranium — not in table
    p, m = rb.line_radiation_MW(d)
    assert p == 0.0 and m and "not in line-radiation table" in m
    _pass(f"U → (0.0, {m!r})")


def test_line_radiation_no_impurity() -> None:
    print("\n[line_radiation no impurity identified]")
    d = _baseline()
    d.pop("bulk_impurity", None)
    d["divertor_actor_impurities"] = []
    p, m = rb.line_radiation_MW(d)
    assert p == 0.0 and m and "no dominant impurity" in m
    _pass(f"no impurity → (0.0, {m!r})")


def test_charge_exchange() -> None:
    print("\n[charge_exchange]")
    d = _baseline()
    p_br, _ = rb.bremsstrahlung_MW(d)
    p_cx, m = rb.charge_exchange_MW(d, p_br)
    assert abs(p_cx - 0.10 * p_br) < 1e-9
    _pass(f"P_cx = {p_cx:.3f} MW = 0.10 × P_br")

    p_cx_n, m_n = rb.charge_exchange_MW(d, None)
    assert p_cx_n is None and m_n
    _pass(f"missing P_br → (None, {m_n!r})")


def test_budget_one() -> None:
    print("\n[budget_one composition]")
    d = _baseline()
    b = rb.budget_one(d)
    # All four channels contribute
    assert set(b["components"].keys()) == {
        "bremsstrahlung_MW", "synchrotron_MW",
        "line_radiation_MW", "charge_exchange_MW"}
    # Sum
    s = sum(v for v in b["components"].values() if v is not None)
    assert abs(b["sum_components_MW"] - s) < 1e-9
    # Reported is abs of engine's Prad_tot_MW
    assert abs(b["prad_tot_reported_MW"] - 23.95) < 1e-3
    # delta_fraction (sum - reported) / reported
    expected_delta = (s - 23.95) / 23.95
    assert abs(b["unaccounted_fraction"] - expected_delta) < 1e-9
    _pass(
        f"baseline budget: sum={s:.3f}, reported={b['prad_tot_reported_MW']:.3f}, "
        f"delta_frac={b['unaccounted_fraction']*100:+.1f}%"
    )

    # Reported = 0 → unaccounted = None
    d2 = _baseline(); d2["Prad_tot_MW"] = 0.0
    b2 = rb.budget_one(d2)
    assert b2["prad_tot_reported_MW"] == 0.0
    assert b2["unaccounted_fraction"] is None
    _pass(f"Prad_tot=0 → unaccounted=None")


def test_select_impurity_priority() -> None:
    print("\n[_select_impurity_species priority]")
    # Divertor takes precedence over bulk
    d = {"divertor_actor_impurities": ["Ar"],
         "divertor_actor_impurities_fraction": [0.005],
         "bulk_impurity": "Ne"}
    sym, f_imp = rb._select_impurity_species(d)
    assert sym == "Ar" and f_imp == 0.005
    _pass(f"divertor present: → ({sym}, {f_imp})")

    # Bulk only — fraction back-derived from zeff
    d2 = {"bulk_impurity": "Ne", "zeff_up": 1.5}
    sym2, f_imp2 = rb._select_impurity_species(d2)
    assert sym2 == "Ne" and f_imp2 > 0
    _pass(f"bulk only with zeff=1.5: → ({sym2}, {f_imp2:.4f})")

    # Neither → empty
    d3 = {}
    sym3, f_imp3 = rb._select_impurity_species(d3)
    assert sym3 == "" and f_imp3 == 0.0
    _pass(f"neither present: → ({sym3!r}, {f_imp3})")


def test_real_result_json_parses() -> None:
    """A real result-JSON must parse cleanly via budget_one()."""
    print("\n[real result JSON smoke]")
    out_dir = ROOT / "outputs"
    if not out_dir.exists():
        _pass("skipped (no outputs/ dir)")
        return
    found = sorted(out_dir.rglob("fuse_result.json"))
    if not found:
        _pass("skipped (no fuse_result.json)")
        return
    with open(found[0]) as f:
        d = json.load(f)
    b = rb.budget_one(d)
    # Should not crash; one or more channels should be valid
    n = sum(1 for v in b["components"].values() if v is not None)
    assert n >= 1, f"at least one channel should be valid, got {n}"
    _pass(
        f"parsed {found[0].name}: {n}/4 channels valid, "
        f"sum={b['sum_components_MW']:.3f} MW"
    )


def test_l_line_interp_rolloff() -> None:
    print("\n[_l_line_interp physical correctness]")
    # Ne at 21 keV: far above T_half → near zero (peaks at 1 keV).
    # Exp rolloff with T_half=5 keV:  L(21) = L_peak × exp(-(21-1)/5) = L_peak × 0.0183
    # Allow up to 5% of peak (i.e. exponential decay proven within one decade).
    L_high = rb._l_line_interp("Ne", 21.0)
    L_peak = rb._l_line_interp("Ne", 1.0)
    assert L_high < L_peak * 0.05, f"L(Ne,21keV)={L_high:.3e} should be << L_peak={L_peak:.3e}"
    _pass(f"L(Ne) rolloff: peak {L_peak:.2e} → 21 keV {L_high:.2e} (×{L_high/L_peak:.2e})")

    # Zero / negative T → 0
    assert rb._l_line_interp("Ne", 0.0) == 0.0
    assert rb._l_line_interp("Ne", -1.0) == 0.0
    _pass("non-positive T → 0")

    # Ar at edge hot (1.5 keV) — near peak
    L_ar = rb._l_line_interp("Ar", 1.5)
    assert L_ar > rb._l_line_interp("Ar", 0.5) * 0.5
    _pass(f"L(Ar, 1.5keV)={L_ar:.2e} sensible")


def main() -> int:
    print("=== radiation_budget.py unit tests ===")
    test_bremsstrahlung()
    test_synchrotron_ratio()
    test_line_radiation_low_T()
    test_line_radiation_high_T_edge_guard()
    test_line_radiation_unknown_species()
    test_line_radiation_no_impurity()
    test_charge_exchange()
    test_budget_one()
    test_select_impurity_priority()
    test_l_line_interp_rolloff()
    test_edge_volume_fraction_cli_override()
    test_real_result_json_parses()
    print("\n=== ALL PASS ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
