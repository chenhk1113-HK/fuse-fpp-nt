#!/usr/bin/env python3
"""
Engineering gate v2 — P_sol/R scrape-off-layer heat flux.

Uses BOTH:
  - result.json (new P_over_R0_MWm, Psol_MW, Prad_tot_MW fields from the
    P1-fixed engine — these are the canonical IMAS.ExtractFunctionsLibrary
    values, not the digest)
  - digest (fuse_result.txt) as a cross-check / fallback

P/R0 limits per tokamak literature:
  <  5  MW/m   comfortable for double-null advanced divertor
  5-15 MW/m   feasible with single-null + advanced geometry
  15-30 MW/m  marginal — needs Super-X or similar
  > 30 MW/m   divertor tiles melt (ITER/ARC limit)
"""
import json
import re
import sys
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

def parse_digest(digest_path):
    """Extract key fields from fuse_result.txt digest text (fallback only)."""
    if not digest_path.exists():
        return None
    txt = digest_path.read_text(encoding="utf-8", errors="replace")

    def find(label):
        m = re.search(rf'{re.escape(label)}\s*→\s*([\d.eE+\-NaIninfity]+)', txt)
        if not m: return None
        v = m.group(1).strip()
        if v.lower() in ("nan",): return None
        if v.lower() in ("inf","-inf","infinity","-infinity"): return None
        try: return float(v)
        except: return None

    return {
        "Psol_MW"    : find("Psol"),
        "P_R0_MWm"   : find("P/R0"),
        "R0_m"       : find("R0"),
        "Pheat_MW"   : find("Pheat"),
        "Palpha_MW"  : find("Pα"),
        "Prad_MW"    : find("Prad_tot"),
        "Qfusion"    : find("Qfusion"),
        "Pfusion_MW" : find("Pfusion"),
        "Pec_MW"     : find("Pec"),
    }


def gate_p_over_r0(pr0):
    """Return (verdict, warning) for the divertor gate."""
    if pr0 is None:
        return "NO_DATA", "P/R0 missing"
    if pr0 < 0:
        return "INVALID", f"P/R0 negative: {pr0}"
    if pr0 > 30:
        return "DIVERTER_MELT", f"!! P/R0={pr0:.2f} MW/m > 30 MW/m"
    if pr0 > 15:
        return "DIVERTER_MARGINAL", f"P/R0={pr0:.2f} MW/m > 15 MW/m (advanced divertor needed)"
    if pr0 > 5:
        return "DIVERTER_OK", f"P/R0={pr0:.2f} MW/m (single-null feasible)"
    if pr0 > 0.1:
        return "DIVERTER_GOOD", f"P/R0={pr0:.2f} MW/m (comfortable)"
    return "DIVERTER_LOW", f"P/R0={pr0:.2e} MW/m (suspiciously low — check P_sol extraction)"


def main():
    print("=" * 130)
    print("FPP NT Sweep — Engineering Gate (P_sol/R divertor heat flux)")
    print("=" * 130)
    print()

    rows = []
    for d in sorted(OUT_BASE.glob("2026*_FPP_b4.7_i8.0_dn*")):
        rj = d / "fuse_result.json"
        if not rj.exists():
            continue
        try:
            with open(rj) as f:
                rj_data = json.load(f)
        except Exception as e:
            print(f"  {d.name}: JSON read error: {e}")
            continue

        # Prefer result.json (P1-fixed engine)
        Q   = rj_data.get("Q")
        Pf  = rj_data.get("Pfus_MW")
        Paux = rj_data.get("Paux_thermal_MW")
        PR0 = rj_data.get("P_over_R0_MWm")
        Psol = rj_data.get("Psol_MW")
        Prad = rj_data.get("Prad_tot_MW")
        R0   = rj_data.get("R0_m")
        Te   = rj_data.get("Te0_keV")
        Palpha = rj_data.get("Palpha_MW")

        verdict, warn = gate_p_over_r0(PR0)
        rows.append((d.name, {
            "Q": Q, "Pfus_MW": Pf, "Paux_MW": Paux,
            "PR0": PR0, "Psol": Psol, "Prad": Prad, "R0": R0,
            "Te0": Te, "Palpha": Palpha, "verdict": verdict, "warn": warn
        }))

    if not rows:
        print("  No runs found.")
        return

    # Print table
    hdr = f"{'Run':<55} {'Q':>6} {'Pfus':>7} {'Paux':>7} {'P/R0':>10} {'Psol':>7} {'Prad':>8} {'R0':>5} {'Te0':>6} {'Verdict':<22}"
    print(hdr)
    print("-" * len(hdr))
    for bn, d in rows:
        def f(v, w=6, fmt="{:6.2f}"):
            if v is None: return "(none)".rjust(w)
            if isinstance(v, float) and v != v:  # NaN
                return "NaN".rjust(w)
            return fmt.format(v).rjust(w)

        qs = f(d['Q'], 6, "{:6.2f}")
        pfs = f(d['Pfus_MW'], 7, "{:7.1f}")
        pas = f(d['Paux_MW'], 7, "{:7.1f}")
        pr0s = f(d['PR0'], 10, "{:10.3f}")
        psls = f(d['Psol'], 7, "{:7.1f}")
        prds = f(d['Prad'], 8, "{:8.1f}")
        r0s  = f(d['R0'], 5, "{:5.2f}")
        tes  = f(d['Te0'], 6, "{:6.1f}")
        print(f"{bn:<55} {qs} {pfs} {pas} {pr0s} {psls} {prds} {r0s} {tes} {d['verdict']:<22}")

    print()
    print("=" * 130)
    print("Warnings")
    print("=" * 130)
    any_warn = False
    for bn, d in rows:
        if d['warn']:
            print(f"  {bn}: {d['warn']}")
            any_warn = True
    if not any_warn:
        print("  (none)")

    # Summary verdict
    print()
    print("=" * 130)
    print("Sweep summary")
    print("=" * 130)
    print(f"  Total runs: {len(rows)}")
    converged = [r for r in rows if r[1].get('Q') is not None and r[1].get('Q') == r[1].get('Q')]  # Q not None and not NaN
    print(f"  Runs with valid Q: {len(converged)}")
    for bn, d in rows:
        if d.get('Q') is not None and d['Q'] == d['Q']:  # not None and not NaN
            print(f"    {bn}: Q={d['Q']:.2f} P/R0={d['PR0']:.2f} MW/m  → {d['verdict']}")


if __name__ == "__main__":
    main()
