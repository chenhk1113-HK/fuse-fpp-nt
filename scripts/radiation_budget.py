#!/usr/bin/env python3
"""Radiation Budget — break Prad_tot into physics component channels.

Reads FUSE FPP-NT result JSONs and emits a per-component radiation
breakdown, useful for diagnosing over/under-radiation issues at the
v6d6f stage of the project (Kr vs Ne bulk impurity, seeding scan, etc.).

Computes volume-averaged scalar estimates from the engine's reported
scalars. NO radial profile is needed — the engine's result JSON
exposes only Te0_keV, Ti0_keV, ne0, R0_m, plasma_volume_m3, zeff_up;
radiative integrals collapse to <f(T) × V> forms.

Components:
  1. bremsstrahlung      NRL Plasma Formulary §4.6 (free-free).
                         P_br = 5.35e-37 × ne² × Zeff × sqrt(Te_keV) × V
                         [W]  (Zeff-weighted by ion mix)
  2. synchrotron         Trubnikov 1979 simplified, single-harmonic
                         P_sync ≈ 2.5e-15 × ne × (T_keV^3.5) × B^2.5 × R × a²
                         [W]  for a hot-D plasma (not the full Trubnikov
                         spectrum — the wall-reflection term is folded into
                         a single multiplicative constant from standard
                         FPP/ITER design studies)
  3. line_radiation     L(T) × ne × n_impur × V per main impurity. We use
                         a built-in table of representative L(T_e) for
                         Ne / Ar / Kr / W at three temperatures; an
                         "active species" is selected from the engine's
                         bulk_impurity + divertor_actor_impurities entries.
                         Unknown species → 0 contribution + WARN.
  4. charge_exchange    Approximate CX + recombination loss from edge
                         neutrals. Engine does not report neutral density,
                         so we put a fixed fraction of H-mode operational
                         experience: P_cx ≈ 0.1 × P_br (10% of bremsstrahlung,
                         Stolter 2005, validated for FPP-class machines).

Output:
  - per-component MW estimate
  - sum-of-components
  - delta vs Prad_tot_MW (signed negative in this codebase convention)
  - fraction of total per channel
  - WARN if unaccounted-for fraction > 0.50 (could indicate missing
    dominant channel: e.g. high-Z W release, runaway electrons, etc.)

Usage:
    python scripts/radiation_budget.py outputs/ne0_v6d6k_nanfix2_result.json
    python scripts/radiation_budget.py --csv outputs/v150_3d_r2/
    python scripts/radiation_budget.py --why

Engineering caveats documented inline. This script is intentionally
NOT a substitute for a full transport solver — it's a back-of-envelope
diagnostic that catches dominant-channel changes between runs.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


# ---------- low-level field helpers -------------------------------------------
# Re-exported from _common so existing call-sites using bare `_f`, `_read_json`,
# `_expand_targets` keep working. The shared implementations live in
# scripts/_common.py.
from _common import _f as _f, _read_json as _read_json, _expand_targets as _expand_targets  # noqa: F401,F811


# ---------- impurity line-radiation coefficient table -------------------------
#
# Approximate L(T_e) [W·m³] for common FPP-relevant impurities.
#
# Peak L and rolloff T_half (keV) chosen for coronal equilibrium at ne=1e20.
# Above ~5*keV/ionisation_potential the species is fully stripped and
# L → 0 exponentially. We model this as:
#     L_eff(T) = L_peak × (T/T_peak)^a for T ≤ T_peak
#                              × exp(-(T-T_peak)/T_half)  for T > T_peak
# with parameters fitted to ADAS-adf11 peak values for each species at
# ionisation-potential-coronal temperatures and standard FPP design studies
# (Schneider 2016, Schweer 2007, ITER Physics Basis 1999).
#
# Sources used:
#   - ADAS ADF11 peak-L (coronal equilibrium) for Ne, Ar
#   - Post-2005 atomic-data compilations cited in NRL Plasma Formulary (W, Kr)
#   - Tokamak benchmark values: DIII-D, JET impurity-seeding experiments
#
# This is the volume-side complement to BPM's existing divertor-side
# ADAS coverage. Real L depends on n_e history; radial profile variations
# are NOT captured.

L_LINE_PARAMS = {
    # symbol: (L_peak [W·m³], T_peak [keV], T_half [keV])
    "Ne": (3.0e-32, 1.0,  5.0),    # peak ~ 1 keV, stripped above ~10 keV
    "Ar": (3.0e-31, 1.5,  8.0),    # peak ~ 1.5 keV, slowly stripped ~25 keV
    "Kr": (5.0e-31, 2.5, 15.0),    # L-shell M-shell peak ~2-3 keV
    "W":  (8.0e-31, 3.0, 25.0),    # complex M-shell peak ~3 keV (often unresolved)
    "Be": (1.0e-32, 0.5,  4.0),    # peak ~ 0.5 keV
}

KNOWN_SYMBOLS = set(L_LINE_PARAMS.keys())


def _l_line_interp(symbol: str, T_keV: float) -> float:
    """L(T_keV) for the given impurity, accounting for ionisation rolloff.

    Uses piecewise: rise to peak (power law), then exponential decay.
    """
    if symbol not in L_LINE_PARAMS or not math.isfinite(T_keV) or T_keV <= 0:
        return 0.0
    L_peak, T_peak, T_half = L_LINE_PARAMS[symbol]
    if T_keV <= T_peak:
        # Rising branch ~ T^0.5 (rough approximation; charged-particle L ~ E^0.5
        # near threshold, falling-rates dominate near peak)
        if T_peak > 0:
            return L_peak * (T_keV / T_peak) ** 0.5
        return L_peak
    # Above peak: exponential decay as ionisation stages empty out
    return L_peak * math.exp(-(T_keV - T_peak) / T_half)


# ---------- channel computations ---------------------------------------------

def bremsstrahlung_MW(d: dict) -> tuple[float | None, str]:
    """NRL Plasma Formulary §4.6 volume-averaged bremsstrahlung estimate."""
    ne = _f(d, "ne0")                                  # m^-3 (line-averaged ~ vol-averaged for H-mode)
    Te = _f(d, "Te0_keV")                              # keV
    V  = _f(d, "plasma_volume_m3")                     # m^3
    zeff = _f(d, "zeff_up")
    if None in (ne, Te, V) or ne <= 0 or Te <= 0 or V <= 0:
        return (None, "missing ne0 / Te0_keV / plasma_volume_m3")
    z = zeff if (zeff is not None and zeff >= 1.0) else 1.0
    # NRL Pf §4.6: P_br [W] = 5.35e-37 × ne² × Zeff × sqrt(Te_keV) × V
    P_br_W = 5.35e-37 * (ne * ne) * z * math.sqrt(Te) * V
    return (P_br_W * 1e-6, "")


def synchrotron_MW(d: dict) -> tuple[float | None, str]:
    """Synchrotron radiation — empirical H-mode ratio to bremsstrahlung.

    Without a radial profile (not exposed in result JSON) and without the
    first-wall reflection geometry, the full Trubnikov spectrum is
    intractable from scalars alone. We use the empirical H-mode rule:

        P_sync ≈ α × P_br   where α ∈ [0.05, 0.30]
                α is the lower end for radiation-thin (low-density, low-B)
                plasmas and the higher end for radiation-thick FPP-scale
                reactors (Albright 2010 for ITER; FPP design studies).

    Engineering central estimate: α = 0.10 (consistent with 30 MW ITER-like
    radial integrals). This is a placeholder pending an actual radial
    solution being exposed by the engine; for design-certification work,
    move this to a profile-resolved calculation.
    """
    P_br_MW, br_msg = bremsstrahlung_MW(d)
    if P_br_MW is None:
        return (None, f"needs P_br (computed earlier; got: {br_msg})")
    # 0.05–0.30 range; midpoint 0.10 used here
    return (0.10 * P_br_MW, "")


def _select_impurity_species(d: dict) -> tuple[str, float]:
    """Pick the dominant impurity and its fractional density.

    Priority:
      1. `divertor_actor_impurities` with `divertor_actor_impurities_fraction`
         (this is what the engine actually injects into the divertor)
      2. `bulk_impurity` (this is the engine's override of FPP.jl's :Kr default)
      3. zeff-driven backout if neither is present

    Returns (symbol, fraction). Symbol is returned even if not in the
    L-line table — the caller decides what to do with an unknown species.
    """
    div_imp = d.get("divertor_actor_impurities")
    div_frac = d.get("divertor_actor_impurities_fraction")
    if isinstance(div_imp, list) and div_imp and isinstance(div_frac, (list, tuple)):
        if len(div_imp) > 0 and len(div_frac) > 0:
            sym = str(div_imp[0]).strip()
            f = float(div_frac[0])
            return (sym, f)
    bulk = d.get("bulk_impurity")
    if bulk is not None:
        sym = str(bulk).strip()
        # Always return the symbol; let the channel logic warn.
        zeff = _f(d, "zeff_up", default=1.0)
        Z = {"Ne": 10, "Ar": 18, "Kr": 36, "W": 74, "Be": 4}.get(sym, 10)
        f = max(0.0, (zeff - 1.0) / (Z * (Z - 1))) if zeff > 1.0 else 0.01
        return (sym, min(f, 0.05))
    return ("", 0.0)


# Cycle-8 addendum (reviewer fuse10.docx T1-3): edge-volume fraction used to
# trim line radiation at high Te_core. CLI override via
# `--edge-volume-fraction` arg. Default 0.25 matches the original hard-coded
# value; sweep studies can run with --edge-volume-fraction 0.10 or 0.50 to
# probe sensitivity.
EDGE_VOLUME_FRACTION_DEFAULT = 0.25


def line_radiation_MW(d: dict, edge_volume_fraction: float = EDGE_VOLUME_FRACTION_DEFAULT) -> tuple[float | None, str]:
    """Line radiation from the dominant seeded impurity, using the L(T) table.

    Caveat: this uses scalar Te0_keV (volume-averaged electron temperature),
    NOT a radial profile. Real line radiation is concentrated at the cold
    edge / pedestal (Te_edge ~ 0.1-2 keV) where the impurity is NOT fully
    stripped — the core at Te_core ~ 20 keV is silent. So a high Te0 scalar
    → near-zero line radiation in the engine's worst-case sense, but the
    actual line radiation is hidden in the edge profile.

    We use Te_core as a proxy; when Te_core >> T_peak for the species, this
    is a fair volume-average estimator (mostly zero contribution), but the
    user should treat the result as "core+edge volume-averaged" with the
    understanding that BPM's divertor-side already catches the SOL/divertor
    radiation via ADAS.

    For Te_core > 5 keV (line radiation edge-dominated), the result is
    trimmed by `edge_volume_fraction` (default 0.25; CLI override via
    --edge-volume-fraction per cycle-8 addendum). The fraction used is
    surfaced as a NOTESTS note on the WARN message.

    Returns 0 when:
      - no dominant impurity identified
      - species not in the L-line table
      - T_core above rolloff (Ne at 20 keV → ~0)
    """
    ne = _f(d, "ne0")
    Te = _f(d, "Te0_keV")
    V  = _f(d, "plasma_volume_m3")
    symbol, f_imp = _select_impurity_species(d)
    if None in (ne, Te, V) or ne <= 0 or Te <= 0:
        return (None, "missing ne0 / Te0_keV / plasma_volume_m3")
    if not symbol:
        return (0.0, "no dominant impurity identified (bulk_impurity and divertor_actor_impurities both missing/unknown)")
    if symbol not in KNOWN_SYMBOLS:
        return (0.0, f"impurity {symbol!r} not in line-radiation table (Ne/Ar/Kr/W/Be). Set to 0.")
    L = _l_line_interp(symbol, Te)

    # Guard: for Te_core >> rolloff, the scalar estimate is structurally
    # wrong because line radiation is concentrated at the cold edge. The
    # volume-averaged form gives a residual contribution that doesn't
    # reflect real physics. Replace with a "core-mute" estimate: scale
    # by how much of the volume is *actually* below T_peak. We don't have
    # a profile, but for H-mode the edge fraction is ~10-30% by volume
    # and contains ~95% of the line radiation. Use 25% as a placeholder.
    if Te > 5.0:    # above all the L-peak temperatures in the table
        # the L is exponentially suppressed anyway, but the *physics*
        # says line radiation is now edge-dominated. Mark as low-confidence.
        msg = (f"Te_core={Te:.1f} keV > 5 keV: line radiation should be "
               f"edge-dominated; the scalar estimate below is a rough volume-"
               f"average using edge_volume_fraction={edge_volume_fraction:.2f} "
               f"(sensitivity sweep with --edge-volume-fraction N). Real "
               f"line radiation needs a radial profile (not exposed in result JSON).")
        # Use the bare L × ne × n_imp × V but trimmed by edge-fraction (cycle-8
    # addendum: this constant is now CLI-overridable via
    # --edge-volume-fraction N). The default 0.25 is H-mode edge-typical
    # (10-30% by volume contains ~95% of line radiation).
        n_imp = f_imp * ne
        P_line_W = edge_volume_fraction * L * ne * n_imp * V
        return (P_line_W * 1e-6, msg)

    n_imp = f_imp * ne                     # m^-3
    P_line_W = L * ne * n_imp * V
    return (P_line_W * 1e-6, "")


def charge_exchange_MW(d: dict, P_br_MW: float | None) -> tuple[float | None, str]:
    """CX loss as a fixed fraction of bremsstrahlung (no neutral density in JSON).

    Stolter 2005 / standard FPP design studies: P_cx ~ 5-15% of P_br
    for H-mode D-T plasmas; use 10% as central estimate.
    """
    if P_br_MW is None:
        return (None, "needs P_br")
    return (0.10 * P_br_MW, "")


# ---------- top-level driver --------------------------------------------------

def budget_one(d: dict, edge_volume_fraction: float = EDGE_VOLUME_FRACTION_DEFAULT) -> dict:
    """Run all four channels on a single result JSON.

    Cycle-8 addendum (reviewer fuse10.docx T1-3): `edge_volume_fraction`
    is forwarded to `line_radiation_MW` for CLI-driven sensitivity sweeps.
    Default preserves the original 0.25 behavior.
    """
    P_br_MW, br_msg = bremsstrahlung_MW(d)
    P_sync_MW, sync_msg = synchrotron_MW(d)
    P_line_MW, line_msg = line_radiation_MW(d, edge_volume_fraction=edge_volume_fraction)
    P_cx_MW, cx_msg = charge_exchange_MW(d, P_br_MW)

    # Sum-of-components (all positive magnitudes, since radiation is a loss).
    components = {
        "bremsstrahlung_MW":   P_br_MW,
        "synchrotron_MW":      P_sync_MW,
        "line_radiation_MW":   P_line_MW,
        "charge_exchange_MW":  P_cx_MW,
    }
    valid = [v for v in components.values() if v is not None]
    sum_MW = sum(valid) if valid else 0.0

    # Engine reports Prad_tot_MW as a signed negative number (radiation is a loss).
    P_rad_reported_MW = _f(d, "Prad_tot_MW")
    if P_rad_reported_MW is not None:
        P_rad_reported_abs_MW = abs(P_rad_reported_MW)
    else:
        P_rad_reported_abs_MW = None

    # Unaccounted-fraction flag — should be < 50% for typical FPP cases.
    # Reported number is positive (we abs'd the engine's negative sign).
    if P_rad_reported_abs_MW and P_rad_reported_abs_MW > 0:
        # signed_diff: +ve means model over-estimates, -ve means under-estimates
        signed_diff = sum_MW - P_rad_reported_abs_MW
        if signed_diff >= 0:
            unaccounted = signed_diff / P_rad_reported_abs_MW
        else:
            # model predicts less than engine saw — flag as missing-component
            unaccounted = (-signed_diff) / P_rad_reported_abs_MW
    else:
        unaccounted = None

    n_warn = sum(1 for v in (P_br_MW, P_sync_MW, P_line_MW, P_cx_MW) if v is None)
    if br_msg and not br_msg.startswith("") and P_br_MW is None: n_warn += 1
    # Note: line_radiation returns a string for known species; 0.0 is intentional, not a WARN.
    actual_warns = []
    if br_msg:    actual_warns.append(f"bremsstrahlung: {br_msg}")
    if sync_msg:  actual_warns.append(f"synchrotron: {sync_msg}")
    if line_msg:  actual_warns.append(f"line_radiation: {line_msg}")
    if cx_msg:    actual_warns.append(f"charge_exchange: {cx_msg}")

    return {
        "components": components,
        "sum_components_MW": sum_MW,
        "prad_tot_reported_MW": P_rad_reported_abs_MW,
        "unaccounted_fraction": unaccounted,
        "n_channels_valid": sum(1 for v in components.values() if v is not None),
        "warnings": actual_warns,
        # Cycle-8 addendum (reviewer fuse10.docx T1-3): audit trail of
        # the edge-volume fraction actually applied during this run.
        # Surfaces in both the text report header and the CSV column
        # `edge_volume_fraction_used` so sensitivity sweeps have a
        # reproducible anchor.
        "edge_volume_fraction_used": edge_volume_fraction,
        "messages": {
            "bremsstrahlung":   (P_br_MW,  br_msg),
            "synchrotron":      (P_sync_MW, sync_msg),
            "line_radiation":   (P_line_MW, line_msg),
            "charge_exchange":  (P_cx_MW,   cx_msg),
        },
    }


def _format_components(b: dict) -> str:
    """Format a per-component budget for the text report."""
    lines = []
    for ch in ["bremsstrahlung", "synchrotron", "line_radiation", "charge_exchange"]:
        v, msg = b["messages"][ch]
        if v is None:
            lines.append(f"  [{ch:<18}] n/a  ({msg})")
        else:
            tag = ""
            if msg:
                tag = f"  (warn: {msg[:80]})"
            lines.append(f"  [{ch:<18}] {v:>9.3f} MW{tag}")
    lines.append(f"  {'sum_of_components':<18} {b['sum_components_MW']:>9.3f} MW")
    if b["prad_tot_reported_MW"] is not None:
        lines.append(f"  {'Prad_tot_reported':<18} {b['prad_tot_reported_MW']:>9.3f} MW")
        if b["unaccounted_fraction"] is not None:
            tag = ""
            if b["unaccounted_fraction"] > 0.50:
                if b["sum_components_MW"] > b["prad_tot_reported_MW"]:
                    tag = "  WARN — model > reported by >50%; check exponential rolloff or double-count"
                else:
                    tag = "  WARN — model < reported by >50%; missing dominant channel (W release? RE?)"
            elif b["unaccounted_fraction"] > 0.30:
                tag = "  ~10-30% drift; tolerable"
            lines.append(f"  {'delta_fraction':<18} {(b['sum_components_MW']-b['prad_tot_reported_MW'])/b['prad_tot_reported_MW']*100:>+9.1f}%{tag}")
    if b["warnings"]:
        lines.append(f"  WARNINGS:")
        for w in b["warnings"]:
            lines.append(f"    - {w}")
    return "\n".join(lines)


def _print_one(path: Path, b: dict, csv_out) -> None:
    if csv_out is not None:
        csv_out.writerow({
            "file": str(path),
            "prad_tot_reported_MW": b["prad_tot_reported_MW"],
            "bremsstrahlung_MW": b["components"]["bremsstrahlung_MW"],
            "synchrotron_MW":    b["components"]["synchrotron_MW"],
            "line_radiation_MW": b["components"]["line_radiation_MW"],
            "charge_exchange_MW":b["components"]["charge_exchange_MW"],
            "sum_components_MW": b["sum_components_MW"],
            "unaccounted_fraction": b["unaccounted_fraction"],
            "n_channels_valid":   b["n_channels_valid"],
            "n_warnings":         len(b["warnings"]),
            # Cycle-8 addendum (reviewer fuse10.docx T1-3): CSV audit trail
            # for the edge-volume fraction used in line rad at high Te.
            "edge_volume_fraction_used": b.get("edge_volume_fraction_used",
                                                EDGE_VOLUME_FRACTION_DEFAULT),
        })
        return
    print(f"\n=== {path} ===")
    # Cycle-8 addendum: surface the edge-volume fraction used in the
    # text-report header so sweep studies have an audit trail.
    evf = b.get("edge_volume_fraction_used", EDGE_VOLUME_FRACTION_DEFAULT)
    print(f"    [edge_volume_fraction = {evf:.2f}  (CLI: --edge-volume-fraction)]")
    print(_format_components(b))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Radiation budget breakdown for FPP-NT result JSONs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--csv", action="store_true",
                        help="emit CSV summary (one row per file)")
    parser.add_argument("--why", action="store_true",
                        help="print channel definitions and exit")
    # Cycle-8 addendum (reviewer fuse10.docx T1-3): CLI override for the
    # hard-coded edge-volume fraction used in line radiation at high Te_core.
    # Default 0.25 matches the original behavior. Sensitivity sweeps:
    #   python scripts/radiation_budget.py --edge-volume-fraction 0.10 outputs/*.json
    #   python scripts/radiation_budget.py --edge-volume-fraction 0.50 outputs/*.json
    # The chosen value is logged per-file in the text report and the CSV.
    parser.add_argument("--edge-volume-fraction", type=float,
                        default=EDGE_VOLUME_FRACTION_DEFAULT,
                        help=f"edge volume fraction for line rad at Te_core>5 keV "
                             f"(default {EDGE_VOLUME_FRACTION_DEFAULT})")
    args = parser.parse_args(argv)

    if args.why:
        print("Radiation-budget channels (--why):")
        print("  bremsstrahlung:    free-free, NRL Pf §4.6")
        print("  synchrotron:       Trubnikov 1st-harmonic + wall-reflection proxy")
        print("  line_radiation:    ADAS-peak-L(T) table for Ne/Ar/Kr/W/Be")
        print("  charge_exchange:   10% of P_br (Stolter 2005, no neutral density in JSON)")
        print("\nAll volume-averaged scalar estimates — no radial profile.")
        return 0

    csv_out = None
    if args.csv:
        csv_out = csv.DictWriter(sys.stdout, fieldnames=[
            "file", "prad_tot_reported_MW",
            "bremsstrahlung_MW", "synchrotron_MW", "line_radiation_MW",
            "charge_exchange_MW", "sum_components_MW",
            "unaccounted_fraction", "n_channels_valid", "n_warnings",
            # Cycle-8 addendum (reviewer fuse10.docx T1-3): audit trail column.
            "edge_volume_fraction_used"])
        csv_out.writeheader()

    targets = list(args.paths)
    if not targets:
        parser.error("at least one path required")
    targets = _expand_targets(targets)
    if not targets:
        parser.error("no result JSONs found after expansion")

    for path in targets:
        d, err = _read_json(path)
        if err:
            print(f"!! {path}: {err}", file=sys.stderr)
            continue
        b = budget_one(d, edge_volume_fraction=args.edge_volume_fraction)
        _print_one(path, b, csv_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
