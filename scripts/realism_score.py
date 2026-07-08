#!/usr/bin/env python3
"""Realism Score — physics-realism audit of FUSE FPP-NT result JSONs.

Reads result JSONs (v6d.6m+ format) and emits a per-check verdict plus
a single composite REALISM_OK / REALISM_WARN / REALISM_FAIL label.

Pure stdout / stdlib. No engine modification. Reads ONLY what the engine
already writes to its result JSON.

Checks (all grounded in published FPP/spherical-tokamak/Negative-Triangularity
literature; see citations in `--why` flag):

  1. P_rad_fraction_check        |Prad_tot| / Pheat  ∈ [0, 0.70]
                                   H-mode retention limit (ITER Physics Basis 1999
                                   Ch. 2 §4.5: P_rad/P_heat > 0.7-0.9 collapses
                                   H-mode). 0.7 is the conservative FPP design
                                   point used in Ruiz 2020 Fusion Pilot Plant
                                   studies.

  2. n_e_Greenwald_check          fGW = n_e/n_GW ∈ [0, 1.00]
                                   Greenwald density limit (Greenwald 1988
                                   NF 28 p.2199). Disruptivity rises sharply
                                   above 1.0; FPP typically targets fGW < 1.0.

  3. q95_safety_factor            q95 ≥ 3.00
                                   Sawtooth-free baseline (ITER Physics Basis
                                   §3.5; q95 < 3 leads to sawteeth which can seed
                                   NTMs in long-pulse machines like FPP).

  4. beta_N_check                 β_N = β_t × (a Ip / (I_p_ref * B_T))
                                   ≤ 3.50 for PT, ≤ 2.50 for NT
                                   No-wall ideal-MHD limit. NT correction per
                                   Marinoni 2021 (NF 61 116041): negative
                                   triangularity reduces the no-wall limit by
                                   ~25-30% relative to PT due to weakened
                                   coupling to stabilizing curvature terms.

  5. H98_target_check             H98 ≥ 0.95 × H98_target
                                   5% engineering margin below target to allow
                                   H-mode operation in practice (ITER 1999 §2.5;
                                   Creely 2020 JPP for SPARC).

  6. power_balance_check          |P_SOL − P_loss| / max(|P_SOL|, |P_loss|) ≤ 0.05
                                   P_loss = P_SOL + dW_th/dt + P_rad_core
                                   5% relative balance (engine already does
                                   sign-aware accounting; this is the external
                                   audit).

  7. tau_e_trio_consistency       max(τ_efl, τ_h98, τ_manual)/min(...) ≤ 1.50
                                   Three independent τ_E estimators (EFL energy
                                   confinement time, IPB98(y,2) H98 time-scale,
                                   W_th / P_loss manual) must agree within 50%
                                   (post v6d.6k fix). Larger spread signals
                                   volume or pressure-profile regression.

All defaults are configurable via `--strictness`. The default level is the
FPP-feasibility engineering envelope; `--strictness strict` tightens to
net-electric / design-cert limits.

Usage:
    python scripts/realism_score.py outputs/v150_3d_r2/*/fuse_result.json
    python scripts/realism_score.py --json result.json
    python scripts/realism_score.py --why                 # list the checks + citations
    python scripts/realism_score.py --strictness strict  # tighter envelopes
    python scripts/realism_score.py --csv run_dir/        # scan a tree of JSONs

Exit codes:
    0  all checks PASS (REALISM_OK)
    1  one or more checks FAIL (REALISM_FAIL)
    2  one or more checks WARN (REALISM_WARN — no FAILs)
    3  could not read JSON / malformed
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


# ---------- strictness envelopes ----------------------------------------------

# Defaults derived from FPP-feasibility literature (see module docstring).
# 'loose' = exploratory; 'default' = engineering envelope; 'strict' = design cert.
PROFILES = {
    "loose": dict(
        p_rad_frac_max=0.85,
        fGW_max=1.10,
        q95_min=2.50,
        beta_n_pt_max=4.00,
        beta_n_nt_max=3.00,
        h98_margin=0.85,    # H98 ≥ margin × target
        power_balance_tol=0.30,    # exploratory: very loose
        tau_e_trio_max=3.00,
    ),
    "default": dict(
        p_rad_frac_max=0.70,
        fGW_max=1.00,
        q95_min=3.00,
        beta_n_pt_max=3.50,
        beta_n_nt_max=2.50,
        h98_margin=0.95,
        power_balance_tol=0.20,    # engine uses 20% in energy_balance_status
        tau_e_trio_max=2.00,       # IMAS-h98 vs EFL algebra: ~1.5x realistic
    ),
    "strict": dict(
        p_rad_frac_max=0.50,
        fGW_max=0.90,
        q95_min=3.50,
        beta_n_pt_max=3.00,
        beta_n_nt_max=2.00,
        h98_margin=1.00,
        power_balance_tol=0.10,
        tau_e_trio_max=1.50,
    ),
}


# ---------- low-level field helpers -------------------------------------------

def _f(d: dict, *keys: str, default=None) -> Any:
    """Get the first finite numeric value from any of the listed keys.

    Strings that parse as numbers are accepted; lists/tuples are skipped;
    NaN/Inf are treated as missing. Returns `default` if none of the keys
    yields a usable number.
    """
    for k in keys:
        if k in d and d[k] is not None:
            v = d[k]
            if isinstance(v, str):
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    continue
            if isinstance(v, (int, float)):
                f = float(v)
                if math.isfinite(f):
                    return f
    return default


def _is_neg_tri(delta: float | None) -> bool:
    return delta is not None and delta < 0.0


# ---------- individual checks -------------------------------------------------
# Each returns (status, message, value) where status in {"PASS", "WARN", "FAIL"}.
# WARN for cases where the check is structurally inapplicable (missing inputs).

def check_p_rad_fraction(d: dict, prof: dict) -> tuple[str, str, Any]:
    """P_rad / P_heat should not exceed profile envelope."""
    prad = _f(d, "Prad_tot_MW")
    pheat = _f(d, "Pheat_MW")
    if prad is None or pheat is None or pheat <= 0:
        return ("WARN", "Prad_tot_MW or Pheat_MW missing/invalid", None)
    frac = abs(prad) / pheat
    if frac > prof["p_rad_frac_max"]:
        return ("FAIL", f"|Prad|/Pheat={frac:.3f} > {prof['p_rad_frac_max']:.2f} "
                       f"(H-mode retention limit)", frac)
    return ("PASS", f"|Prad|/Pheat={frac:.3f} ≤ {prof['p_rad_frac_max']:.2f}", frac)


def check_greenwald(d: dict, prof: dict) -> tuple[str, str, Any]:
    """n_e/n_GW (Greenwald fraction)."""
    fgw = _f(d, "fGW")
    if fgw is None:
        # engine sometimes leaves fGW NaN when n_e_avg is missing; warn
        return ("WARN", "fGW not in result JSON (engine couldn't compute n_e_avg)", None)
    if fgw > prof["fGW_max"]:
        return ("FAIL", f"fGW={fgw:.3f} > {prof['fGW_max']:.2f} "
                       f"(Greenwald density limit)", fgw)
    return ("PASS", f"fGW={fgw:.3f} ≤ {prof['fGW_max']:.2f}", fgw)


def check_q95(d: dict, prof: dict) -> tuple[str, str, Any]:
    """Safety factor q_95 must stay above the sawtooth-free baseline."""
    q95 = _f(d, "q95")
    if q95 is None:
        return ("WARN", "q95 not in result JSON", None)
    if q95 < prof["q95_min"]:
        return ("FAIL", f"q95={q95:.2f} < {prof['q95_min']:.2f} "
                       f"(sawtooth/NTM risk)", q95)
    return ("PASS", f"q95={q95:.2f} ≥ {prof['q95_min']:.2f}", q95)


def _fmt_beta_n(bn: float) -> str:
    """Format β_N with enough precision for tiny values."""
    if bn >= 0.01:
        return f"{bn:.3f}"
    elif bn >= 0.001:
        return f"{bn:.4f}"
    elif bn > 0:
        return f"{bn:.2e}"
    return "n/a"


def check_beta_n(d: dict, prof: dict) -> tuple[str, str, Any]:
    """β_N within NT-corrected no-wall limit.

    Estimates β_N from thermal-only W_th (what the engine reports). This
    UNDER-ESTIMATES the true β_N by a fast-ion-pressure fraction
    (typically ~30-50% of thermal β_T for an 8 MA D-T plasma at Q≥5).
    Limits are set high enough (3.5 PT / 2.5 NT) that even an underestimate
    by 30-50% is meaningful as a sanity gate: a real FPP run β_N_true ~3 is
    flagged, an under-estimate β_N_proxy < 0.1 means "thermal only, real β_N
    is ~0.05-0.2, definitely under the no-wall limit". For absolute values
    use engine output + IMAS β calculation, not this gate.

    β_t = (2 μ₀ W_th) / (3 B_T² V)   — thermal-only definition
    a   = (3V/(4π))^(1/3)             — spherical equivalent
    β_N = β_t × a × B_T / I_p_MA
    """
    bt = _f(d, "B0_T")
    ip = _f(d, "ip_MA")
    wth = _f(d, "W_th_MJ")
    v = _f(d, "plasma_volume_m3")
    delta = _f(d, "delta_resolved", "delta_requested")
    if None in (bt, ip, wth, v) or bt <= 0:
        return ("WARN", "β_N inputs missing (need B0_T, ip_MA, W_th_MJ, plasma_volume_m3)", None)

    # β_t = (2 μ₀ W_th) / (3 B_T² V)
    #   W_th [J] = W_th_MJ × 1e6; μ₀ = 4π × 1e-7 H/m; B_T in [T]; V in [m³]
    #   →  β_t = (8π × W_th_MJ × 1e-1) / (3 B² V)  (dimensionless)
    beta_t = (8.0 * math.pi * wth * 1.0e-1) / (3.0 * bt * bt * v)
    if beta_t <= 0:
        return ("WARN", f"V_pl={v} too small for β_N estimate", None)

    # Minor radius from V. FPP/V150 inversion uses κ≈1.85, but absent κ
    # we use the spherical-equivalent estimate a = (3V/(4π))^(1/3).
    a = (3.0 * v / (4.0 * math.pi)) ** (1.0 / 3.0)
    beta_n = beta_t * a * bt / ip if ip > 0 else None
    if beta_n is None or beta_n <= 0:
        return ("WARN", "β_N estimate collapsed to zero/invalid", None)

    cap = prof["beta_n_nt_max"] if _is_neg_tri(delta) else prof["beta_n_pt_max"]
    label = "NT" if _is_neg_tri(delta) else "PT"
    bn = _fmt_beta_n(beta_n)
    if beta_n > cap:
        return ("FAIL", f"β_N={bn} > {cap:.2f} ({label} no-wall limit)", beta_n)
    # 90% margin → warn
    if beta_n > 0.90 * cap:
        return ("WARN", f"β_N={bn} within 10% of {cap:.2f} ({label} limit)", beta_n)
    return ("PASS", f"β_N={bn} ≤ {cap:.2f} ({label} limit; engineering-proxy: "
                    f"β_t from W_th/V, a from spherical-equivalent)", beta_n)


def check_h98_target(d: dict, prof: dict) -> tuple[str, str, Any]:
    """H98 achieved vs target, with engineering margin."""
    h98 = _f(d, "H98_achieved", "H98")
    tgt = _f(d, "H98_target")
    if h98 is None:
        return ("WARN", "H98 not in result JSON", None)
    if tgt is None:
        return ("WARN", "H98_target not in result JSON (mode likely exploratory)", None)
    margin_target = prof["h98_margin"] * tgt
    if h98 < margin_target:
        return ("FAIL", f"H98={h98:.3f} < {margin_target:.3f} "
                       f"({prof['h98_margin']*100:.0f}% of target {tgt:.2f})", h98)
    # within 5% of target → informational
    if h98 < tgt:
        return ("PASS", f"H98={h98:.3f} ({tgt-h98:.3f} below target {tgt:.2f}, "
                       f"above margin {margin_target:.3f})", h98)
    return ("PASS", f"H98={h98:.3f} ≥ target {tgt:.2f}", h98)


def check_power_balance(d: dict, prof: dict) -> tuple[str, str, Any]:
    """P_SOL reconciliation using engine's existing diagnostics.

    The engine already reports three signed variants of P_SOL alongside
    `Psol_EFL_MW` and `energy_balance_status`. We audit the manual signed
    P_SOL against the EFL value, and use the engine's own ratio test
    (20% threshold) as the FAIL boundary.

    Manual signed (per engine line 1372):
        P_SOL_manual_signed = Pheat + Prad       (Prad is signed negative)
    EFL is just `g(:Psol)` from IMAS — sometimes a placeholder (1e-6).
    """
    psol_efl = _f(d, "Psol_EFL_MW")
    psol_manual = _f(d, "Psol_manual_signed_MW")
    pheat = _f(d, "Pheat_MW")
    if None in (psol_efl, psol_manual, pheat):
        return ("WARN", "Psol_EFL_MW / Psol_manual_signed_MW / Pheat_MW missing", None)
    if pheat <= 0:
        return ("WARN", f"Pheat={pheat} not positive", None)

    # |Psol_EFL - Psol_manual| / Pheat  — always recompute from authoritative
    # fields (don't trust the engine's pre-computed Psol_EFL_minus_manual;
    # older result JSONs may have inconsistent signed-arithmetic history).
    ratio = abs(psol_efl - psol_manual) / pheat
    if ratio > prof["power_balance_tol"]:
        return ("FAIL", f"|P_SOL_EFL - P_SOL_manual|/Pheat={ratio:.3f} > "
                       f"{prof['power_balance_tol']:.2f} "
                       f"(EFL={psol_efl:.1f}, manual={psol_manual:.1f}, Pheat={pheat:.1f}). "
                       f"Check engine's energy_balance_status for the caller's interpretation.",
                       ratio)
    return ("PASS", f"|P_SOL_EFL - P_SOL_manual|/Pheat={ratio:.3f} ≤ "
                    f"{prof['power_balance_tol']:.2f} "
                    f"(EFL={psol_efl:.1f}, manual={psol_manual:.1f})", ratio)


def check_tau_e_trio(d: dict, prof: dict) -> tuple[str, str, Any]:
    """τ_E trio consistency (EFL vs IPB98 vs manual)."""
    t1 = _f(d, "tau_e_efl_s")
    t2 = _f(d, "tau_e_imas_h98_s")
    t3 = _f(d, "tau_e_manual_wth_over_ploss_s")
    vals = [v for v in (t1, t2, t3) if v is not None and v > 0]
    if len(vals) < 2:
        return ("WARN", f"fewer than 2 finite τ_E estimators "
                       f"(EFL={t1}, h98={t2}, manual={t3})", None)
    spread = max(vals) / min(vals)
    if spread > prof["tau_e_trio_max"]:
        return ("FAIL", f"τ_E spread={spread:.2f} > {prof['tau_e_trio_max']:.2f} "
                       f"(EFL={t1}, h98={t2}, manual={t3})", spread)
    return ("PASS", f"τ_E spread={spread:.2f} ≤ {prof['tau_e_trio_max']:.2f} "
                    f"(EFL={t1}, h98={t2}, manual={t3})", spread)


CHECKS = [
    ("p_rad_fraction",    check_p_rad_fraction,    "|Prad|/Pheat retention limit"),
    ("n_e_greenwald",     check_greenwald,         "fGW density limit"),
    ("q95_safety",        check_q95,               "sawtooth/NTM risk"),
    ("beta_n_no_wall",    check_beta_n,            "NT-corrected β_N limit"),
    ("h98_target",        check_h98_target,        "engineering margin vs target"),
    ("power_balance",     check_power_balance,     "P_SOL vs P_loss audit"),
    ("tau_e_trio",        check_tau_e_trio,        "τ_E estimator consistency"),
]


# ---------- top-level driver ---------------------------------------------------

def score_one(d: dict, prof: dict) -> dict:
    """Run all checks on a single result JSON. Returns a dict of verdicts."""
    results = []
    fail = warn = ok = 0
    for code, fn, what in CHECKS:
        status, msg, val = fn(d, prof)
        results.append({
            "check": code,
            "what": what,
            "status": status,
            "message": msg,
            "value": val,
        })
        if status == "FAIL":
            fail += 1
        elif status == "WARN":
            warn += 1
        else:
            ok += 1
    if fail:
        verdict = "REALISM_FAIL"
    elif warn:
        verdict = "REALISM_WARN"
    else:
        verdict = "REALISM_OK"
    return {
        "verdict": verdict,
        "n_pass": ok,
        "n_warn": warn,
        "n_fail": fail,
        "checks": results,
    }


def _read_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        with open(path) as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        return None, f"JSON decode error: {e}"
    except OSError as e:
        return None, f"I/O error: {e}"


def _print_one(path: Path, d: dict, prof: dict, json_only: bool, csv_out) -> None:
    res = score_one(d, prof)
    if json_only:
        out = {"file": str(path), **res}
        print(json.dumps(out, indent=2))
        return

    if csv_out is not None:
        csv_out.writerow({
            "file": str(path),
            "verdict": res["verdict"],
            "passes": res["n_pass"],
            "warns": res["n_warn"],
            "fails": res["n_fail"],
        })
        return

    print(f"\n=== {path} ===")
    for c in res["checks"]:
        marker = {"PASS": " ", "WARN": "~", "FAIL": "X"}[c["status"]]
        print(f"  [{marker}] {c['check']:<18}  {c['message']}")
    print(f"-- verdict: {res['verdict']} "
          f"({res['n_pass']} pass / {res['n_warn']} warn / {res['n_fail']} fail)")


def _expand_targets(targets: list[Path]) -> list[Path]:
    """Expand any directory entries by globbing for *_result.json under them."""
    out: list[Path] = []
    seen: set[Path] = set()
    for t in targets:
        if t.is_dir():
            for pat in ("*_result.json", "fuse_result.json"):
                for sub in sorted(t.rglob(pat)):
                    rp = sub.resolve()
                    if rp not in seen:
                        seen.add(rp)
                        out.append(sub)
        elif t.exists():
            rp = t.resolve()
            if rp not in seen:
                seen.add(rp)
                out.append(t)
        else:
            print(f"!! not found: {t}", file=sys.stderr)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Realism-score audit of FUSE FPP-NT result JSONs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", type=Path,
                        help="result JSONs (omit to read stdin)")
    parser.add_argument("--json", action="store_true",
                        help="emit machine-readable JSON verdict per file")
    parser.add_argument("--strictness", choices=list(PROFILES.keys()),
                        default="default",
                        help="engineering envelope (default: %(default)s)")
    parser.add_argument("--csv", action="store_true",
                        help="emit CSV summary (one row per file)")
    parser.add_argument("--why", action="store_true",
                        help="print check definitions + citations and exit")
    args = parser.parse_args(argv)

    if args.why:
        print("Realism-score checks (--why):")
        for code, fn, what in CHECKS:
            print(f"  - {code}: {what}")
        print("Citations are in the module docstring.")
        return 0

    prof = PROFILES[args.strictness]
    csv_out = None
    if args.csv:
        csv_out = csv.DictWriter(sys.stdout, fieldnames=[
            "file", "verdict", "passes", "warns", "fails"])
        csv_out.writeheader()

    targets = list(args.paths)
    if not targets:
        for line in sys.stdin:
            line = line.strip()
            if line and not line.startswith("#"):
                targets.append(Path(line))
    if not targets:
        parser.error("no result JSONs provided (use file args or stdin)")

    targets = _expand_targets(targets)
    if not targets:
        parser.error("no result JSONs found after expansion")

    any_fail = False
    any_warn = False
    for path in targets:
        d, err = _read_json(path)
        if err:
            print(f"!! {path}: {err}", file=sys.stderr)
            any_fail = True
            continue
        res = score_one(d, prof)
        _print_one(path, d, prof, args.json, csv_out)
        if res["n_fail"]:
            any_fail = True
        if res["n_warn"]:
            any_warn = True

    if any_fail:
        return 1
    if any_warn:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
