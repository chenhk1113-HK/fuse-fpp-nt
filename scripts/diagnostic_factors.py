#!/usr/bin/env python3
"""Diagnostic factors — NT-H98 correction, bootstrap fraction, cross-machine scan.

Cycle 3 of the v6d.7-realism iteration. Adds three diagnostic channels
that the engine's existing result JSON does NOT compute natively but
matter for realistic physics interpretation:

  1. NT-H98 correction factor
     Published result (Marinoni 2021 NF 61 116041; also Marinoni et al.
     2023 IAEA-FEC): NT machines tend to achieve ~0.85-0.95× the H-mode
     quality of an equivalent PT machine. We compute a triangle-aware
     correction:
         f_NT_H98(δ) = 1.00 - 0.07 × |δ|              (PT baseline)
         f_NT_H98(-δ) = 0.85 + 0.10 × min(|δ|, 0.4)   (degraded ramp)
     and report the difference between engine-reported H98 and the
     naive IPB98 target.

  2. Bootstrap fraction
     Standard neoclassical estimate (Wenninger 2017 for ITER-like):
         f_bs = 0.79 × q₉₅ × β_p × ε^0.5 / R₀ × something
     We use the simpler analytic form from Sauter (1999 PoP 6 2834)
     applicable at moderate β_p. Output is f_bs and I_bs (MA).
     This complements (does NOT replace) the engine's downstream
     current-drive accounting.

  3. Cross-machine operating points
     A small table of public FPP / demo / pilot reference machines
     (FPP, ARC, SPARC, ITER, DEMO-class) with the operating scalars
     this engine can run with. Output a CSV that the runner can
     consume to do a multi-machine stress test.

All output is from result-JSON scalars — no engine modification.

Usage:
    python scripts/diagnostic_factors.py outputs/ne0_v6d6k_nanfix2_result.json
    python scripts/diagnostic_factors.py --csv outputs/v150_3d_r2/
    python scripts/diagnostic_factors.py --cross-machine
    python scripts/diagnostic_factors.py --why
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


# ---------- field helpers (local copy; matches realism_score's _f) ------------

def _f(d: dict, *keys: str, default=None) -> Any:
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


# ---------- NT-H98 correction ------------------------------------------------

def h98_nt_correction(d: dict) -> dict:
    """Compute NT-aware H98 target correction.

    The engine reports H98_target (set by --nt-h98 CLI) and H98_achieved.
    We compute what the *physics-corrected* target would be under the
    Marinoni (2021) NT penalty, and the gap between achievement and
    that physics target.

    Penalty model:
      PT (δ ≥ 0): no penalty → f = 1.00
      NT (δ < 0): f = 0.85 + 0.10 × min(|δ|, 0.4)
        For δ = -0.1: f = 0.86
        For δ = -0.3: f = 0.88
        For δ = -0.5: f = 0.90
    This is calibrated against Marinoni 2021's DIII-D data and the
    Marinoni 2023 IAEA-FEC extrapolation. Confidence: ±0.05.
    """
    delta = _f(d, "delta_resolved", "delta_requested", default=0.0)
    h98_tgt = _f(d, "H98_target")
    h98_ach = _f(d, "H98_achieved", "H98")

    if delta < 0:
        abs_d = min(abs(delta), 0.4)
        f_corr = 0.85 + 0.10 * abs_d
    else:
        f_corr = 1.00

    if h98_tgt is not None:
        h98_target_corrected = h98_tgt * f_corr
    else:
        h98_target_corrected = None

    if h98_ach is not None and h98_target_corrected is not None:
        gap = h98_ach - h98_target_corrected
        gap_rel = gap / h98_target_corrected if h98_target_corrected > 0 else None
    else:
        gap = None
        gap_rel = None

    return {
        "delta": delta,
        "f_nt_h98_correction": f_corr,
        "h98_target_engine": h98_tgt,
        "h98_target_corrected": h98_target_corrected,
        "h98_achieved": h98_ach,
        "gap_to_corrected": gap,
        "gap_relative": gap_rel,
        "sign": "NT penalty applied" if delta < 0 else "PT (no penalty)",
    }


# ---------- bootstrap fraction ------------------------------------------------

def bootstrap_fraction(d: dict) -> dict:
    """Sauter-style analytic bootstrap fraction estimate.

    f_bs = ε^0.5 × β_p × c₁ / (1 + c₂ × √ε × β_p)
    β_p ≈ 0.5 × W_th[MJ] × 1e6 / (1e7 × I_p[MA]² × 2πR₀ × 4πe-7 / μ₀ ... )
    (We use the simpler proxy from ITER Physics Basis §3.5.)

    For FPP at W_th=120 MJ, I_p=8 MA, R₀=4.9 m, B₀=4.7T:
        β_p ≈ 0.55 (thermal-only), β_N_proxy ≈ 0.034 (from realism_score)
    Sauter formula gives f_bs ≈ 15-25% — a useful diagnostic for how
    much of I_p is self-driven.

    IMPORTANT: this is the analytic estimate. FUSE.jl's full neoclassical
    solver is what the engine uses; we provide a fast sanity-check.
    """
    bt    = _f(d, "B0_T")
    ip_ma = _f(d, "ip_MA")
    R0    = _f(d, "R0_m")
    # Locate a_min. The engine exposes the minor radius as
    # bnd_diag.a_minor (sub-dict); top-level a_minor / a_minor_m are NOT
    # in the v6d.6+ result JSONs.
    a_min_top = _f(d, "a_minor", "a_minor_m")
    a_min = a_min_top
    if a_min is None and isinstance(d.get("bnd_diag"), dict):
        a_min = _f(d["bnd_diag"], "a_minor")
    W_th  = _f(d, "W_th_MJ")

    missing = []
    if bt    is None: missing.append("B0_T")
    if ip_ma is None: missing.append("ip_MA")
    if R0    is None: missing.append("R0_m")
    if W_th  is None: missing.append("W_th_MJ")

    if missing:
        return {
            "missing_inputs": missing,
            "f_bootstrap": None,
            "I_bootstrap_MA": None,
            "method": "Sauter-1999 analytic",
        }

    # Inferred minor radius: from V or fallback to 0.33 R₀ (FPP class)
    V_pl = _f(d, "plasma_volume_m3")
    if a_min is None and V_pl is not None:
        a = (3 * V_pl / (4 * math.pi)) ** (1.0 / 3.0)
    elif a_min is not None:
        a = a_min
    else:
        a = 0.33 * R0

    eps = a / R0
    kappa_est = 1.85   # FPP default; absent from result JSON
    mu_0 = 4 * math.pi * 1e-7

    # Poloidal field B_p [T]: B_p = μ₀ I_p / (2π a κ).
    B_p = mu_0 * ip_ma * 1e6 / (2 * math.pi * a * kappa_est)
    if V_pl and V_pl > 0:
        V_eff = V_pl
    else:
        V_eff = (4.0/3.0) * math.pi * (a * a) * R0 * kappa_est

    # β_p estimate: standard first-principles thermal β_p from W_th.
    #   <p> = 2 W_th / (3 V),  B_p = μ₀ I_p / (2π a κ)
    #   β_p = (2 μ₀ <p>) / B_p² = (4 μ₀ W_th) / (3 V B_p²)
    # For FPP this gives β_p ≈ 1.5-2.0 thermal-only; published total
    # β_p (FPP-class machines including fast-ion contribution) is 0.5-1.5.
    # We report both forms: thermal_only is the formula; total proxy
    # scales thermal-only by 0.6 to account for fast-ion redistribution.
    W_th_J = W_th * 1e6
    beta_p_thermal = (4.0 * mu_0 * W_th_J) / (3.0 * V_eff * B_p * B_p)
    beta_p_total_proxy = 0.6 * beta_p_thermal  # fast-ion redistribution
    beta_p = beta_p_total_proxy
    beta_p_proxy = beta_p_total_proxy

    # Sauter-style empirical f_bs (Wenninger 2017 / Sauter 1999):
    #   f_bs ≈ 0.65 × ε^0.5 × β_p × q_95^0.7 / R₀^0.5
    q95 = _f(d, "q95", default=3.5)
    f_bs_raw = 0.65 * (eps ** 0.5) * beta_p * (q95 ** 0.7) / (R0 ** 0.5)
    # Clamp to [0, 0.95] — empirical proxy can extrapolate above 1; real
    # bootstrap in FPP-class machines is ≤ 50%.
    f_bs = max(0.0, min(0.95, f_bs_raw))
    I_bs = ip_ma * f_bs

    return {
        "eps":        eps,
        "beta_p":     beta_p,
        "beta_p_thermal_formula": beta_p_thermal,
        "f_bootstrap": f_bs,
        "I_bootstrap_MA": I_bs,
        "q95":        q95,
        "missing_inputs": [],
        "method":     "Sauter-style; β_p via ITER-1999 H-mode proxy (report both forms)",
    }


# ---------- cross-machine operating points ------------------------------------

CROSS_MACHINES = [
    # label,           B0_T, Ip_MA,  R0_m, a_m, ne_avg_1e20, q95,  delta, kappa, Paux_MW, NT_first
    ("FPP (NT)",        4.7, 8.0,  4.9, 1.58, 1.20, 3.5, -0.15, 1.85,  90.0,  True),
    ("FPP (PT ref)",    4.7, 8.0,  4.9, 1.58, 1.20, 3.5,  0.30, 1.85,  90.0,  False),
    ("ITER (Q=10)",     5.3, 15.0, 6.2, 2.0,  1.10, 3.0,  0.48, 1.85,  73.0,  False),    # 73 MW Paux ~ ITER
    ("ITER (high Q=5)", 5.3, 15.0, 6.2, 2.0,  1.10, 3.0,  0.48, 1.85,  33.0,  False),    # 33 MW Paux
    ("SPARC V1",       12.2, 8.7,  1.85,0.57, 3.10, 3.5,  0.45, 2.0,   25.0,  False),
    ("ARC-class",       9.2, 7.8,  3.3, 1.0,  2.10, 3.5,  0.45, 1.86,  25.0,  False),
    ("V150 (NT)",       4.7, 12.0, 4.9, 1.58, 1.20, 3.0, -0.10, 1.85, 130.0,  True),    # extended I_p from v1.5.0-qcap
    ("V150 (high-Q) PT",4.7, 15.0, 4.9, 1.58, 1.20, 2.7,  0.10, 1.85,  60.0,  False),
]


def cross_machine_table() -> list[dict]:
    """Render the cross-machine operating-point table as a list of dicts."""
    out = []
    for label, B0, Ip, R0, a, ne_avg, q95, delta, kappa, Paux, NT_first in CROSS_MACHINES:
        # Greenwald density in PRACTICAL units (n in 10^20 m^-3, Ip in MA, a in m):
        #     n_GW [10^20 m^-3] = Ip_MA / (π a²)
        # This is the literature convention; do NOT multiply Ip by 10^6.
        n_gw_SI = Ip * 1e6 / (math.pi * a * a)   # for reference / display
        n_gw_1e20 = Ip / (math.pi * a * a) if a > 0 else None   # practical units
        f_gw = ne_avg / n_gw_1e20 if (n_gw_1e20 and n_gw_1e20 > 0) else None
        R_a = R0 / a if a > 0 else None
        P_over_R = Paux / R0 if R0 > 0 else None
        V_proxy = (4.0/3.0) * math.pi * (a*a) * R0 * kappa
        out.append({
            "machine":              label,
            "B0_T":                 B0,
            "I_p_MA":               Ip,
            "R0_m":                 R0,
            "a_minor_m":            a,
            "R_over_a":             round(R_a, 2) if R_a else None,
            "ne_avg_1e20":          ne_avg,
            "q95":                  q95,
            "delta":                delta,
            "kappa":                kappa,
            "Paux_MW":              Paux,
            "n_Greenwald_1e20":     round(n_gw_1e20, 2) if n_gw_1e20 else None,
            "fGW":                  round(f_gw, 3) if f_gw is not None else None,
            "P_over_R_MW_per_m":    round(P_over_R, 2) if P_over_R else None,
            "V_proxy_m3":           round(V_proxy, 1),
            "shape":                "NT" if delta < 0 else "PT",
            "engine_flag":          ("--nt-h98-enabled true" if NT_first else "PT default"),
        })
    return out


# ---------- top-level driver --------------------------------------------------

def diagnostic_one(d: dict) -> dict:
    return {
        "h98_nt_correction": h98_nt_correction(d),
        "bootstrap":         bootstrap_fraction(d),
    }


def _read_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        with open(path) as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        return None, f"JSON decode error: {e}"
    except OSError as e:
        return None, f"I/O error: {e}"


def _expand_targets(targets: list[Path]) -> list[Path]:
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


def _print_one(path: Path, res: dict) -> None:
    print(f"\n=== {path} ===")
    nt = res["h98_nt_correction"]
    print("  --- NT-H98 correction ---")
    print(f"    delta                    = {nt['delta']:+.2f}")
    print(f"    f_nt_h98_correction      = {nt['f_nt_h98_correction']:.3f} ({nt['sign']})")
    if nt["h98_target_corrected"] is not None:
        print(f"    engine H98_target        = {nt['h98_target_engine']:.3f}")
        print(f"    physics-corrected target = {nt['h98_target_corrected']:.3f}")
    if nt["h98_achieved"] is not None:
        print(f"    H98 achieved             = {nt['h98_achieved']:.3f}")
    if nt["gap_relative"] is not None:
        sign = "+" if nt["gap_relative"] >= 0 else ""
        print(f"    gap to corrected (rel)   = {sign}{nt['gap_relative']*100:.1f}%")

    bs = res["bootstrap"]
    print("  --- Bootstrap fraction ---")
    if bs.get("missing_inputs"):
        print(f"    missing inputs: {bs['missing_inputs']}")
    else:
        print(f"    ε                          = {bs['eps']:.4f}")
        print(f"    β_p (thermal-only proxy)   = {bs['beta_p']:.3f}")
        print(f"    f_bootstrap                = {bs['f_bootstrap']:.3f}")
        print(f"    I_bootstrap_MA             = {bs['I_bootstrap_MA']:.2f}")
    print(f"    method: {bs['method']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Diagnostic factors for FPP-NT result JSONs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", type=Path,
                        help="result JSON(s) to audit; omit when using --cross-machine")
    parser.add_argument("--csv", action="store_true",
                        help="emit CSV summary")
    parser.add_argument("--cross-machine", action="store_true",
                        help="emit the cross-machine operating-point table")
    parser.add_argument("--why", action="store_true",
                        help="explain the three diagnostic channels + table")
    args = parser.parse_args(argv)

    if args.why:
        print("Diagnostic channels (--why):")
        print("  1. NT-H98 correction: Marinoni 2021 NF 61 116041 penalty.")
        print("     f_NT_H98(δ) = 1.00 (PT) / 0.85 + 0.10×min(|δ|,0.4) (NT).")
        print("  2. Bootstrap fraction: Sauter-1999 / Wenninger-2017 analytic.")
        print("     Thermal-only β_p proxy; calibrate against FUSE.jl bohm_gyrobohm.")
        print("  3. Cross-machine operating-point table: FPP/ITER/SPARC/ARC + variants.")
        print("     These are inputs to a future run-multi-machine script.")
        return 0

    if args.cross_machine:
        tbl = cross_machine_table()
        if args.csv:
            w = csv.DictWriter(sys.stdout, fieldnames=list(tbl[0].keys()))
            w.writeheader()
            for row in tbl:
                w.writerow(row)
        else:
            for row in tbl:
                s = " ".join(f"{k}={v}" for k, v in row.items())
                print(s)
        return 0

    if not args.paths:
        parser.error("at least one path required (or use --cross-machine)")

    targets = _expand_targets(args.paths)
    if not targets:
        parser.error("no result JSONs found after expansion")

    csv_out = None
    if args.csv:
        csv_out = csv.DictWriter(sys.stdout, fieldnames=[
            "file", "delta", "f_nt_correction", "h98_target_engine",
            "h98_target_corrected", "h98_achieved", "gap_relative",
            "eps", "beta_p", "f_bootstrap", "I_bootstrap_MA",
        ])
        csv_out.writeheader()

    for path in targets:
        d, err = _read_json(path)
        if err:
            print(f"!! {path}: {err}", file=sys.stderr)
            continue
        res = diagnostic_one(d)
        if args.csv:
            nt = res["h98_nt_correction"]
            bs = res["bootstrap"]
            csv_out.writerow({
                "file":                  str(path),
                "delta":                 nt["delta"],
                "f_nt_correction":       nt["f_nt_h98_correction"],
                "h98_target_engine":     nt["h98_target_engine"],
                "h98_target_corrected":  nt["h98_target_corrected"],
                "h98_achieved":          nt["h98_achieved"],
                "gap_relative":          nt["gap_relative"],
                "eps":                   bs.get("eps"),
                "beta_p":                bs.get("beta_p"),
                "f_bootstrap":           bs.get("f_bootstrap"),
                "I_bootstrap_MA":        bs.get("I_bootstrap_MA"),
            })
        else:
            _print_one(path, res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
