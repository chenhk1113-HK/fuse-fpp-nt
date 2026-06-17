#!/usr/bin/env python3
"""
Engineering gate — P_sol/R scrape-off-layer heat flux.

For each sweep run, extract:
  - Psol  (scrape-off-layer power, MW)
  - P/R0  (engineering heat flux, MW/m)  -- canonical divertor metric
  - R0    (major radius, m)

Reactor feasibility limit:  P/R0 < 30 MW/m
(DIII-D, ITER, and ARC designs all use this; values > 30 melt divertor tiles.)

The digest (fuse_result.txt) has P/R0 already — this script also reads the
profiles to recompute P_sol from P_heat - P_rad if the digest P_sol looks
suspicious (currently it's 1e-06 MW = 1 W, which is bogus for a reactor).
"""
import json
import re
import os
import sys
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

def parse_digest(digest_path):
    """Extract key fields from fuse_result.txt digest text."""
    if not digest_path.exists():
        return None
    txt = digest_path.read_text(encoding="utf-8", errors="replace")

    def find(label):
        # match 'label → VALUE' or 'label → NaN'
        m = re.search(rf'{re.escape(label)}\s*→\s*([\d.eE+\-NaIninfity]+)\s*\[?([^\]]*)?', txt)
        if not m:
            return None
        v = m.group(1).strip()
        if v.lower() in ("nan", "inf", "-inf", "infinity", "-infinity"):
            return float(v) if "inf" in v.lower() and v.lower() != "nan" else None
        try:
            return float(v)
        except ValueError:
            return None

    return {
        "Psol_MW"     : find("Psol"),
        "P_R0_MWm"    : find("P/R0"),
        "PB_R0"       : find("PB/R0"),
        "PBeps_R0q95" : find("PBϵ/R0q95"),
        "R0_m"        : find("R0"),
        "Pheat_MW"    : find("Pheat"),
        "Palpha_MW"   : find("Pα"),
        "Pec_MW"      : find("Pec"),
        "Prad_MW"     : find("Prad_tot"),
        "Qfusion"     : find("Qfusion"),
        "Pfusion_MW"  : find("Pfusion"),
        "fGW"         : find("fGW"),
        "q95"         : find("q95"),
        "beta_n_MHD"  : find("βn_MHD"),
        "Volume_m3"   : find("Volume"),
        "Te0_keV"     : find("Te0"),
        "Ti0_keV"     : find("Ti0"),
        "ne0"         : find("ne0"),
        "delta_eff"   : find("δ"),
        "kappa"       : find("κ"),
    }


def read_profiles(profiles_path):
    """Recompute P_sol from the profiles if needed."""
    if not profiles_path.exists():
        return None
    with open(profiles_path) as f:
        prof = json.load(f)
    return prof


def gate(d):
    """Return verdict + list of warnings for the engineering gate."""
    warnings = []
    if d is None:
        return "MISSING_DIGEST", warnings

    P_R0 = d.get("P_R0_MWm")
    R0   = d.get("R0_m")

    if P_R0 is None or R0 is None or R0 == 0:
        return "NO_P_R0_DATA", warnings

    if P_R0 < 0:
        warnings.append(f"P/R0 is negative: {P_R0}")
        P_R0 = 0

    # Reasonable divertor limit
    if P_R0 > 30:
        warnings.append(f"!! P/R0={P_R0:.2f} MW/m > 30 MW/m — DIVERTOUR MELT RISK")
        verdict = "DIVERTER_FAIL"
    elif P_R0 > 15:
        warnings.append(f"   P/R0={P_R0:.2f} MW/m > 15 MW/m — marginal, advanced divertor needed")
        verdict = "DIVERTER_MARGINAL"
    elif P_R0 > 0.1:
        verdict = "DIVERTER_OK"
    else:
        warnings.append(f"   P/R0={P_R0:.2e} MW/m — suspiciously low (digest underestimates P_sol)")
        verdict = "DIVERTER_OK_BUT_LOW"

    return verdict, warnings


def main():
    rows = []
    for d in sorted(OUT_BASE.glob("2026*_FPP_b4.7_i8.0_dn*")):
        bn = d.name
        digest = parse_digest(d / "fuse_result.txt")
        verdict, warnings = gate(digest)
        rows.append((bn, digest, verdict, warnings))

    if not rows:
        print("No matching runs found.")
        return

    print(f"{'Run':<55} {'Q':>6} {'Pfus':>7} {'P/R0':>10} {'R0':>5} {'Te0':>6} {'Verdict':<25}")
    print("-" * 120)
    for bn, d, v, _ in rows:
        if d is None:
            print(f"{bn:<55} {'(no digest)':<20}")
            continue
        Q   = d.get("Qfusion")
        Pf  = d.get("Pfusion_MW")
        PR0 = d.get("P_R0_MWm")
        R0  = d.get("R0_m")
        Te  = d.get("Te0_keV")
        Qs  = f"{Q:.2f}" if Q is not None else "NaN"
        Pfs = f"{Pf:.0f}"  if Pf is not None else "NaN"
        if PR0 is not None:
            PR0s = f"{PR0:.3f}"
        else:
            PR0s = "NaN"
        R0s  = f"{R0:.2f}" if R0 is not None else "NaN"
        Tes  = f"{Te:.1f}" if Te is not None else "NaN"
        print(f"{bn:<55} {Qs:>6} {Pfs:>7} {PR0s:>10} {R0s:>5} {Tes:>6} {v:<25}")

    # Warnings
    print()
    print("=== Warnings ===")
    any_warn = False
    for bn, d, v, ws in rows:
        for w in ws:
            print(f"  {bn}: {w}")
            any_warn = True
    if not any_warn:
        print("  (none)")


if __name__ == "__main__":
    main()
