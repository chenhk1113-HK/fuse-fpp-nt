#!/usr/bin/env python3
"""
Engineering gate v3 — P_sol/R scrape-off-layer heat flux.

Computes P_sol manually as P_heat - P_rad (since FUSE.power_sol() returns
1e-06 for these configs, the canonical EFL path is broken for this case).

P_sol = P_heat - P_rad_tot
where P_rad_tot is negative (energy loss, per IMAS convention)
so P_sol > P_heat.

Divertor limits (per tokamak literature):
  <  5  MW/m   comfortable
  5-15 MW/m   single-null feasible
  15-30 MW/m  marginal — needs Super-X or similar
  > 30 MW/m   divertor tiles melt (ITER/ARC limit)
"""
import json
import re
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

def compute_psol_from_balance(d):
    """P_sol = P_heat - P_rad (P_rad is negative by convention)."""
    Phe = d.get("Pheat_MW")
    Prad = d.get("Prad_tot_MW")
    if Phe is None or Prad is None:
        return None
    if Phe != Phe or Prad != Prad:  # NaN
        return None
    return Phe - Prad  # -Prad_subtraction_gives_P_sol

def gate(p_sol, R0):
    """Return (verdict, warning) for the divertor gate."""
    if p_sol is None or R0 is None or R0 == 0:
        return "NO_DATA", "P_sol or R0 missing"
    if p_sol < 0:
        return "INVALID", f"P_sol negative: {p_sol:.1f} MW (P_rad > P_heat — net power into plasma from rad?)"
    pr0 = p_sol / R0
    if pr0 > 30:
        return "DIVERTER_MELT", f"!! P_sol/R0={pr0:.2f} MW/m > 30 MW/m — divertor tiles melt"
    if pr0 > 15:
        return "DIVERTER_MARGINAL", f"P_sol/R0={pr0:.2f} MW/m > 15 MW/m — needs Super-X or advanced divertor"
    if pr0 > 5:
        return "DIVERTER_OK", f"P_sol/R0={pr0:.2f} MW/m (single-null feasible)"
    if pr0 > 0.1:
        return "DIVERTER_GOOD", f"P_sol/R0={pr0:.2f} MW/m (comfortable)"
    return "DIVERTER_LOW", f"P_sol/R0={pr0:.2e} MW/m (suspicious — check P_rad extraction)"


def main():
    print("=" * 140)
    print("FPP NT Sweep — Engineering Gate v3 (P_sol/R divertor heat flux)")
    print("=" * 140)
    print()
    print("P_sol computed as P_heat - P_rad (P_rad is negative by IMAS physics convention).")
    print("Divertor melt threshold: P/R0 > 30 MW/m.  Comfortable: < 5 MW/m.")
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
            continue

        Q   = rj_data.get("Q")
        Pf  = rj_data.get("Pfus_MW")
        Paux = rj_data.get("Paux_thermal_MW")
        Phe  = rj_data.get("Pheat_MW")
        Prad = rj_data.get("Prad_tot_MW")
        Palpha = rj_data.get("Palpha_MW")
        R0   = rj_data.get("R0_m")
        Te   = rj_data.get("Te0_keV")

        # Compute P_sol from power balance
        p_sol_computed = compute_psol_from_balance(rj_data)
        pr0_computed = (p_sol_computed / R0) if (p_sol_computed is not None and R0) else None
        verdict, warn = gate(p_sol_computed, R0)

        rows.append((d.name, {
            "Q": Q, "Pfus_MW": Pf, "Paux_MW": Paux, "Pheat_MW": Phe,
            "Prad_MW": Prad, "Palpha_MW": Palpha, "R0_m": R0, "Te0": Te,
            "P_sol_MW": p_sol_computed, "P_R0_MWm": pr0_computed,
            "verdict": verdict, "warn": warn
        }))

    if not rows:
        print("  No runs found.")
        return

    # Print table
    hdr = (f"{'Run':<58} {'Q':>6} {'Pfus':>7} {'Pheat':>7} {'Prad':>8} "
           f"{'P_sol':>7} {'R0':>5} {'P/R0':>8} {'Verdict':<22}")
    print(hdr)
    print("-" * len(hdr))
    for bn, d in rows:
        def f(v, w=6, fmt="{:6.2f}"):
            if v is None: return "(none)".rjust(w)
            if isinstance(v, float) and v != v:
                return "NaN".rjust(w)
            return fmt.format(v).rjust(w)

        qs   = f(d['Q'], 6, "{:6.2f}")
        pfs  = f(d['Pfus_MW'], 7, "{:7.1f}")
        phes = f(d['Pheat_MW'], 7, "{:7.1f}")
        prds = f(d['Prad_MW'], 8, "{:8.1f}")
        psol = f(d['P_sol_MW'], 7, "{:7.1f}")
        r0s  = f(d['R0_m'], 5, "{:5.2f}")
        pr0  = f(d['P_R0_MWm'], 8, "{:8.2f}")
        print(f"{bn:<58} {qs} {pfs} {phes} {prds} {psol} {r0s} {pr0} {d['verdict']:<22}")

    print()
    print("=" * 140)
    print("Engineering warnings")
    print("=" * 140)
    any_warn = False
    for bn, d in rows:
        if d['warn']:
            print(f"  {bn}: {d['warn']}")
            any_warn = True
    if not any_warn:
        print("  (none)")

    print()
    print("=" * 140)
    print("Convergence + Q summary")
    print("=" * 140)
    valid = [r for r in rows if r[1].get('Q') is not None and r[1]['Q'] == r[1]['Q']]
    print(f"  Runs with valid Q: {len(valid)} / {len(rows)}")
    for bn, d in rows:
        if d.get('Q') is not None and d['Q'] == d['Q']:
            marker = "  ✓" if d['P_R0_MWm'] is not None and d['P_R0_MWm'] < 30 else "  ✗"
            print(f"{marker} {bn}: Q={d['Q']:.2f}  P/R0={d['P_R0_MWm']:.2f} MW/m  → {d['verdict']}")


if __name__ == "__main__":
    main()
