#!/usr/bin/env python3
"""Unit tests for scripts/realism_score.py.

Run: python tests/test_realism_score.py
Exit 0 = all pass, non-zero = one or more failed.

The tests are intentionally synthetic: each test fabricates a tiny
result-JSON in memory and runs the check on it. This locks the
physics formulas and threshold boundaries against regression.

Test categories:
  - Formula correctness (β_t, β_N, P_rad fraction, fGW)
  - NT vs PT branching
  - Threshold FAIL boundary, WARN boundary (within margin), PASS
  - Missing-input WARN path
  - Strictness profile differences

No engine, no julia, no external state. Total runtime <1s.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

# Make the script importable without installing.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import realism_score as rs  # noqa: E402


def _baseline() -> dict:
    """A canonical FPP-like result JSON. FPP-class FPP/Lengyel run."""
    return {
        "B0_T": 4.7,
        "ip_MA": 8.0,
        "W_th_MJ": 123.0,
        "plasma_volume_m3": 345.0,
        "Pheat_MW": 100.0,
        "Prad_tot_MW": -23.0,        # |Prad|/Pheat = 0.23
        "Psol_EFL_MW": 78.0,
        "Psol_manual_signed_MW": 77.0,    # close: ratio 0.01 / 100 = 0.01
        "Psol_EFL_minus_manual": 1.0,
        "tau_e_efl_s": 1.42,
        "tau_e_imas_h98_s": 1.36,
        "tau_e_manual_wth_over_ploss_s": 1.20,
        "q95": 3.0,                   # at threshold
        "H98_achieved": 1.05,
        "H98_target": 1.25,           # → 95% × 1.25 = 1.1875; just below
        "fGW": 0.88,
        "delta_resolved": -0.1,
    }


def _fail(s: str) -> None:
    print(f"  FAIL: {s}")
    raise SystemExit(1)


def _pass(s: str) -> None:
    print(f"  ok  : {s}")


def _assert_status(check_fn, d: dict, prof: dict, expected: str, label: str) -> None:
    status, msg, val = check_fn(d, prof)
    if status == expected:
        _pass(f"{label}: {status} {msg!r}")
    else:
        _fail(f"{label}: expected {expected}, got {status}; msg={msg!r}; val={val}")


def test_p_rad_fraction() -> None:
    print("\n[check_p_rad_fraction]")
    prof = rs.PROFILES["default"]
    d = _baseline()
    _assert_status(rs.check_p_rad_fraction, d, prof, "PASS", "baseline 23%")

    d["Prad_tot_MW"] = -75.0  # 75% > 70% cap
    _assert_status(rs.check_p_rad_fraction, d, prof, "FAIL", "75% overradiation")

    d["Prad_tot_MW"] = None
    _assert_status(rs.check_p_rad_fraction, d, prof, "WARN", "missing input")


def test_greenwald() -> None:
    print("\n[check_greenwald]")
    prof = rs.PROFILES["default"]
    d = _baseline()
    _assert_status(rs.check_greenwald, d, prof, "PASS", "fGW=0.88")

    d["fGW"] = 1.05
    _assert_status(rs.check_greenwald, d, prof, "FAIL", "above Greenwald")

    d.pop("fGW", None)
    _assert_status(rs.check_greenwald, d, prof, "WARN", "missing input")


def test_q95() -> None:
    print("\n[check_q95]")
    prof = rs.PROFILES["default"]
    d = _baseline()
    _assert_status(rs.check_q95, d, prof, "PASS", "q95=3.0 at threshold (boundary: PASS only if strictly >=)")

    d["q95"] = 2.92
    _assert_status(rs.check_q95, d, prof, "FAIL", "just below 3.0")

    # boundary inclusivity: code uses strict <, so 3.0 exactly is PASS
    d["q95"] = 3.0
    _assert_status(rs.check_q95, d, prof, "PASS", "3.0 exactly is PASS")


def test_beta_n() -> None:
    print("\n[check_beta_n]")
    prof = rs.PROFILES["default"]
    d = _baseline()  # NT, β_t ≈ 0.0135, β_N ≈ 0.034
    status, msg, val = rs.check_beta_n(d, prof)
    if status == "PASS" and abs(val - 0.034) < 0.005:
        _pass(f"NT baseline β_N={val:.4f}")
    else:
        _fail(f"NT baseline β_N expected ~0.034; got status={status}, val={val:.4e}")

    # PT case: same physics, positive delta → PT limit (3.5)
    d2 = _baseline()
    d2["delta_resolved"] = 0.3
    _assert_status(rs.check_beta_n, d2, prof, "PASS", "PT case uses PT cap (3.5)")

    # Inflate W_th to push β_N past cap
    d3 = _baseline()
    d3["W_th_MJ"] = 15000.0   # ~17x: β_N ~ 6 → FAIL
    _assert_status(rs.check_beta_n, d3, prof, "FAIL", "β_N > NT cap of 2.5")

    # PT with same number — different cap
    d4 = _baseline()
    d4["W_th_MJ"] = 15000.0
    d4["delta_resolved"] = 0.3  # PT (lower cap, fail sooner)
    _assert_status(rs.check_beta_n, d4, prof, "FAIL", "PT case fails at same W_th")


def test_h98_target() -> None:
    print("\n[check_h98_target]")
    prof = rs.PROFILES["default"]
    d = _baseline()
    _assert_status(rs.check_h98_target, d, prof, "FAIL", "1.05 vs 95% of 1.25 = 1.1875")

    d["H98_achieved"] = 1.20  # above 95% margin
    _assert_status(rs.check_h98_target, d, prof, "PASS", "1.20 above 95% margin")

    d["H98_achieved"] = 1.30  # above target
    _assert_status(rs.check_h98_target, d, prof, "PASS", "above target")

    d["H98_target"] = None
    _assert_status(rs.check_h98_target, d, prof, "WARN", "no target")


def test_power_balance() -> None:
    print("\n[check_power_balance]")
    prof = rs.PROFILES["default"]
    d = _baseline()
    _assert_status(rs.check_power_balance, d, prof, "PASS", "EFL=78, manual=77, diff=1")

    d["Psol_EFL_MW"] = 130.0  # diff=53, ratio=0.53 > 0.20
    _assert_status(rs.check_power_balance, d, prof, "FAIL", "ratio > 20%")


def test_tau_e_trio() -> None:
    print("\n[check_tau_e_trio]")
    prof = rs.PROFILES["default"]
    d = _baseline()  # 1.42, 1.36, 1.20 → spread 1.42/1.20 = 1.18
    _assert_status(rs.check_tau_e_trio, d, prof, "PASS", "spread 1.18 ≤ 2.0")

    d["tau_e_imas_h98_s"] = 3.0  # spread = 3.0/1.20 = 2.5 > 2.0
    _assert_status(rs.check_tau_e_trio, d, prof, "FAIL", "spread > 2.0")

    d["tau_e_efl_s"] = None
    # After this: only t2=3.0 and t3=1.2 are finite; spread=2.5 > 2.0 → FAIL
    _assert_status(rs.check_tau_e_trio, d, prof, "FAIL", "two of three finite, large spread → FAIL")

    # Genuine WARN: only one of three finite
    d2 = _baseline()
    d2["tau_e_efl_s"] = None
    d2["tau_e_imas_h98_s"] = None
    d2["tau_e_manual_wth_over_ploss_s"] = 1.5
    _assert_status(rs.check_tau_e_trio, d2, prof, "WARN", "only one finite")


def test_strictness_levels() -> None:
    print("\n[strictness profiles]")
    # Loose should not FAIL on values that default FAILS
    loose = rs.PROFILES["loose"]
    default = rs.PROFILES["default"]
    strict = rs.PROFILES["strict"]
    assert loose["p_rad_frac_max"] >= default["p_rad_frac_max"] >= strict["p_rad_frac_max"]
    assert loose["fGW_max"] >= default["fGW_max"] >= strict["fGW_max"]
    assert loose["q95_min"] <= default["q95_min"] <= strict["q95_min"]
    assert loose["beta_n_nt_max"] >= default["beta_n_nt_max"] >= strict["beta_n_nt_max"]
    assert loose["h98_margin"] <= default["h98_margin"] <= strict["h98_margin"]
    assert loose["power_balance_tol"] >= default["power_balance_tol"] >= strict["power_balance_tol"]
    _pass("strictness ordering: loose ≥ default ≥ strict")


def test_score_one_composite() -> None:
    print("\n[score_one composite]")
    prof = rs.PROFILES["default"]
    # Per-baseline: q95 FAIL, H98 FAIL → REALISM_FAIL (everything else PASS)
    d = _baseline()
    d["q95"] = 2.92   # FAIL
    res = rs.score_one(d, prof)
    assert res["verdict"] == "REALISM_FAIL"
    assert res["n_fail"] == 2  # q95 + h98
    _pass("composite REALISM_FAIL propagates")

    # All-PASS case
    d2 = _baseline()
    d2["q95"] = 4.0
    d2["H98_achieved"] = 1.30
    d2["Pheat_MW"] = 200.0
    d2["Psol_EFL_MW"] = 100.0
    d2["Psol_manual_signed_MW"] = 100.0
    d2["Psol_EFL_minus_manual"] = 0.0
    d2["Prad_tot_MW"] = -20.0  # 10% rad
    res2 = rs.score_one(d2, prof)
    assert res2["verdict"] == "REALISM_OK"
    _pass("composite REALISM_OK when all PASS")

    # WARN case (missing q95)
    d3 = _baseline()
    d3.pop("q95", None)
    d3["H98_achieved"] = 1.30
    res3 = rs.score_one(d3, prof)
    assert res3["verdict"] == "REALISM_WARN"
    _pass("composite REALISM_WARN when only WARNs (no FAILs)")


# ---------- cycle-8 addendum test (reviewer fuse10.docx T1-4) ----------

def test_beta_n_proxy_warning_detected() -> None:
    """Reviewer T1-4: β_N is thermal-only proxy. Per cycle-8 addendum,
    the result now includes a `proxy_warnings` list (programmatic detection)
    AND the check message contains a 'PROXY:' substring (informational).

    score_one(d) must:
      - include `proxy_warnings` field as a list (possibly empty)
      - when β_N fires, the list contains a dict with check='beta_n_no_wall'
        and marker='PROXY'
      - the message contains 'PROXY:' so downstream parsers can grep it
    """
    print("\n[beta_N proxy warning — reviewer T1-4]")
    prof = rs.PROFILES["default"]
    d = _baseline()  # thermal-only beta_N fires

    # Schema check: proxy_warnings field exists, is a list
    res = rs.score_one(d, prof)
    assert "proxy_warnings" in res, "score_one must include proxy_warnings field"
    assert isinstance(res["proxy_warnings"], list), (
        f"proxy_warnings must be a list, got {type(res['proxy_warnings'])}"
    )

    # beta_n_no_wall fires → proxy_warning entry present
    beta_proxy_entries = [
        w for w in res["proxy_warnings"]
        if w["check"] == "beta_n_no_wall"
    ]
    assert len(beta_proxy_entries) >= 1, (
        f"beta_n_no_wall should produce a proxy_warnings entry, got {res['proxy_warnings']}"
    )
    assert beta_proxy_entries[0]["marker"] == "PROXY"

    # Check the message body contains the substring (informational fallback)
    for c in res["checks"]:
        if c["check"] == "beta_n_no_wall":
            assert "PROXY:" in c["message"], (
                f"β_N message must contain PROXY: substring, got: {c['message']!r}"
            )
            break
    else:
        raise AssertionError("beta_n_no_wall check missing from results")

    _pass(
        f"proxy_warnings schema verified: {len(res['proxy_warnings'])} entry(ies), "
        f"β_N marker='PROXY', informational 'PROXY:' substring in message."
    )


def test_real_result_json_is_readable() -> None:
    """Sanity: an actual result JSON from outputs/ parses without error.
    Skipped if outputs/ doesn't exist (e.g. fresh checkout)."""
    print("\n[real result-JSON parse]")
    out_dir = ROOT / "outputs"
    if not out_dir.exists():
        _pass("skipped (outputs/ missing)")
        return
    found = sorted(out_dir.rglob("fuse_result.json"))
    found += sorted(out_dir.rglob("*_result.json"))
    if not found:
        _pass("skipped (no result JSONs found)")
        return
    # Just verify _read_json works on the first one — don't audit scores here.
    d, err = rs._read_json(found[0])
    if err:
        _fail(f"could not parse {found[0]}: {err}")
    if not isinstance(d, dict) or len(d) == 0:
        _fail(f"{found[0]} parsed but empty")
    _pass(f"parsed {found[0]} ({len(d)} top-level keys)")


def main() -> int:
    print("=== realism_score.py unit tests ===")
    test_p_rad_fraction()
    test_greenwald()
    test_q95()
    test_beta_n()
    test_h98_target()
    test_power_balance()
    test_tau_e_trio()
    test_strictness_levels()
    test_score_one_composite()
    test_beta_n_proxy_warning_detected()
    test_real_result_json_is_readable()
    print("\n=== ALL PASS ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
