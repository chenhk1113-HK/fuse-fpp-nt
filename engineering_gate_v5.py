#!/usr/bin/env python3
"""
Engineering gate v5 — P_sol/R scrape-off-layer heat flux + divertor heat flux.

CORRECTED 2026-06-15 per user review (3rd round):
  - Psol sign convention: Prad is NEGATIVE by IMAS physics convention (energy loss).
    So P_sol = P_heat - |P_rad| = P_heat + Prad (Prad is already negative).
  - Divertor heat flux gate: use q_perp_peak (surface-normal) NOT q_par_peak
    (parallel to field line). The ITER tungsten divertor limit is on
    surface heat flux, not parallel.
  - Validity dashboard: Q / H98 / Energy balance / Divertor / Engineering gate.

NEW IN v5 (per user review 2026-06-15, 4th round):
  - H98_achieved = NaN → H98 validity is FAILED (not silently masked)
  - Psol_signed < 0 → "OVER-RADIATED / energy-balance inconsistent" label
    (NOT "fully detached" — that's a misnomer; |Prad|>Pheat is a sign of
    inconsistency, not a clean detached pass)
  - q_perp = 27.08 MW/m² is W_MELT (>20 MW/m² tungsten recrystallization
    threshold), NOT W_GOOD. Previous 1.35 MW/m² result WAS W_GOOD but
    the 27.08 number is preliminary/marginal/FAILING.
  - PT q_perp = 962,182 MW/m² → UNPHYSICAL flag, PT divertor fields
    remain invalid until an impurity-aware model produces sane values
  - Separate confidence levels for Q / divertor / H98 / engineering gate

Divertor limits (per tokamak literature, on q_perp surface heat flux):
  <  5  MW/m²    comfortable (steady-state, actively cooled W)
  5-10 MW/m²    single-null feasible (ITER design point ~10 MW/m²)
  10-20 MW/m²   marginal — needs Super-X or advanced divertor
  > 20 MW/m²    divertor tiles melt (W recrystallization at ~20 MW/m² pulse)
"""
import json
import sys
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

# --- ITER tungsten divertor material limits (q_perp, surface heat flux) ---
ITER_QPERP_COMFORTABLE  = 5.0    # MW/m²
ITER_QPERP_FEASIBLE     = 10.0   # MW/m² — ITER design point
ITER_QPERP_MARGINAL     = 20.0   # MW/m² — W recrystallization onset
ITER_QPERP_UNPHYSICAL   = 1000.0 # MW/m² — if higher, the model is broken

# --- Solenoidal/scrape-off engineering limits (P_sol/R, power per unit R) ---
ITER_PSOLR_COMFORTABLE  = 5.0    # MW/m
ITER_PSOLR_FEASIBLE     = 15.0   # MW/m
ITER_PSOLR_MARGINAL     = 30.0   # MW/m — divertor melt threshold


def safe_num(x, default=None):
    """Return float(x) if x is a finite number, else default."""
    if x is None:
        return default
    try:
        v = float(x)
        if v != v:  # NaN
            return default
        return v
    except (TypeError, ValueError):
        return default


def compute_psol_variants(d):
    """Return all 3 P_sol manual variants + the EFL value, for sign-audit."""
    pheat  = safe_num(d.get("Pheat_MW"))
    prad   = safe_num(d.get("Prad_tot_MW"))
    psol_efl = safe_num(d.get("Psol_EFL_MW"))
    out = {
        "Pheat_MW":             pheat,
        "Prad_tot_MW":          prad,
        "Psol_EFL_MW":          psol_efl,
        "Psol_manual_signed_MW": None,  # CORRECT: Pheat + Prad (Prad is negative)
        "Psol_manual_abs_MW":    None,  # equivalent: Pheat - |Prad|
        "Psol_manual_old_MW":    None,  # BUGGY: Pheat - Prad (kept for traceability)
    }
    if pheat is not None and prad is not None:
        out["Psol_manual_signed_MW"] = pheat + prad           # correct (Prad<0)
        out["Psol_manual_abs_MW"]    = pheat - abs(prad)      # equivalent
        out["Psol_manual_old_MW"]    = pheat - prad           # BUGGY
    return out


def gate_psol_R0(p_sol, R0):
    """Return (verdict, warning) for the P_sol/R0 scrape-off-layer gate.
    Per user review: Psol<0 is labeled as 'over-radiated / energy-balance
    inconsistent', NOT as 'fully detached' or 'clean pass'."""
    if p_sol is None or R0 is None or R0 == 0:
        return "NO_DATA", "P_sol or R0 missing"
    if p_sol < -1e-6:
        return "OVER_RADIATED", (f"P_sol={p_sol:.1f} MW (|Prad| > Pheat — "
                                  f"energy-balance INCONSISTENT, not a clean detached pass)")
    if p_sol < 0.5:
        return "DIVERTER_LOW", f"P_sol={p_sol:.2f} MW — fully detached or near-zero exhaust (P_rad ≈ P_heat)"
    pr0 = p_sol / R0
    if pr0 > ITER_PSOLR_MARGINAL:
        return "DIVERTER_MELT", f"P_sol/R0={pr0:.2f} MW/m > 30 MW/m — divertor tiles melt"
    if pr0 > ITER_PSOLR_FEASIBLE:
        return "DIVERTER_MARGINAL", f"P_sol/R0={pr0:.2f} MW/m > 15 MW/m — needs Super-X or advanced divertor"
    if pr0 > ITER_PSOLR_COMFORTABLE:
        return "DIVERTER_OK", f"P_sol/R0={pr0:.2f} MW/m (single-null feasible)"
    return "DIVERTER_GOOD", f"P_sol/R0={pr0:.2f} MW/m (comfortable)"


def gate_qperp(q_perp_peak):
    """Return (verdict, warning) for the q_perp (surface heat flux) gate.
    THIS IS THE TUNGSTEN MATERIAL-LIMIT GATE. Use q_perp, NOT q_par.
    Per user review: q_perp = 27.08 is W_MELT (not W_GOOD), and values
    > 1000 MW/m² are flagged UNPHYSICAL (model is broken)."""
    if q_perp_peak is None:
        return "NO_DATA", "q_perp_peak missing"
    if q_perp_peak != q_perp_peak:  # NaN
        return "NO_DATA", "q_perp_peak is NaN"
    if q_perp_peak > ITER_QPERP_UNPHYSICAL:
        return "W_UNPHYSICAL", (f"q_perp_peak={q_perp_peak:.0f} MW/m² > 1000 MW/m² — "
                                 f"UNPHYSICAL, divertor model is broken for this case")
    if q_perp_peak > ITER_QPERP_MARGINAL:
        return "W_MELT", (f"q_perp_peak={q_perp_peak:.2f} MW/m² > 20 MW/m² — "
                           f"tungsten recrystallization limit (PRELIMINARY/MARGINAL/FAILING)")
    if q_perp_peak > ITER_QPERP_FEASIBLE:
        return "W_MARGINAL", f"q_perp_peak={q_perp_peak:.2f} MW/m² > 10 MW/m² — beyond ITER design point"
    if q_perp_peak > ITER_QPERP_COMFORTABLE:
        return "W_OK", f"q_perp_peak={q_perp_peak:.2f} MW/m² (single-null feasible)"
    return "W_GOOD", f"q_perp_peak={q_perp_peak:.2f} MW/m² (comfortable, actively cooled W)"


def check_validity(d):
    """Compute the validity dashboard.
    Per user review (4th round): H98_achieved=NaN MUST mark H98 validity as FAILED.
    Each domain has its own confidence level (OK / PRELIMINARY / FAILED)."""
    validity = {}

    # 1. Q validity
    q_valid = d.get("q_valid")
    validity["q_valid"] = "OK" if q_valid else "FAILED"
    if not q_valid:
        if d.get("run_status") != "OK":
            validity["q_detail"] = f"run_status={d.get('run_status')}"
        else:
            why = []
            if not d.get("pfus_valid_for_q"): why.append("pfus_invalid")
            if not d.get("paux_valid_for_q"): why.append("paux_invalid")
            if not d.get("delta_valid_for_q"): why.append("delta_invalid")
            validity["q_detail"] = ", ".join(why) if why else "unknown"

    # 2. H98 validity — per user review, NaN MUST mean FAILED
    h98_t = safe_num(d.get("H98_target"))
    h98_a = safe_num(d.get("H98_achieved"))
    if h98_a is None:
        validity["h98_valid"] = "FAILED"
        validity["h98_detail"] = "H98_achieved is NaN (extraction or transport law failure)"
    elif h98_t is not None:
        diff = abs(h98_a - h98_t) / h98_t
        if diff < 0.20:
            validity["h98_valid"] = "OK"
        else:
            validity["h98_valid"] = "PRELIMINARY"
        validity["h98_detail"] = f"target={h98_t:.3f}, achieved={h98_a:.3f}, diff={diff*100:.1f}%"
    else:
        # No H98 target — only check that achieved is finite
        validity["h98_valid"] = "OK"
        validity["h98_detail"] = f"achieved={h98_a:.3f} (no CLI target set)"

    # 3. Energy balance validity
    eb_status = d.get("energy_balance_status", "UNKNOWN")
    validity["energy_balance_valid"] = eb_status
    # Per user: if Psol_signed < 0, mark as over-radiated (energy-balance inconsistent)
    psol_signed = safe_num(d.get("Psol_manual_signed_MW"))
    if psol_signed is not None and psol_signed < 0:
        validity["energy_balance_detail"] = f"OVER-RADIATED: Psol_signed={psol_signed:.1f} MW, |Prad| > Pheat"

    # 4. Divertor validity
    div_status = d.get("divertor_status", "FIELDS_MISSING")
    validity["divertor_valid"] = "OK" if div_status == "OK" else "FAILED"
    validity["divertor_detail"] = f"divertor_status={div_status}, " + \
                                  f"n_targets={d.get('divertor_n_targets', 0)}, " + \
                                  f"err={d.get('divertor_error_short', '')[:80]}"

    # 5. Engineering gate validity — requires all upstream OK
    if (validity["q_valid"] == "OK" and
        validity["divertor_valid"] == "OK"):
        validity["engineering_gate_valid"] = "OK"
    else:
        validity["engineering_gate_valid"] = "FAILED"

    return validity


def main():
    print("=" * 160)
    print("FPP Engineering Gate v5 — corrected labels per user review 2026-06-15")
    print("=" * 160)
    print()
    print("Key changes from v4:")
    print("  - Psol<0 → 'OVER-RADIATED / energy-balance inconsistent' (not 'fully detached')")
    print("  - q_perp thresholds: W_GOOD<5, W_OK<10, W_MARGINAL<20, W_MELT>20, UNPHYSICAL>1000")
    print("  - H98_achieved=NaN → FAILED (not silently masked)")
    print("  - Separate confidence levels for Q / H98 / energy-balance / divertor / engineering gate")
    print()

    runs = []
    for d in sorted(OUT_BASE.glob("2026*_*")):
        rj = d / "fuse_result.json"
        if not rj.exists():
            continue
        try:
            with open(rj) as f:
                rj_data = json.load(f)
        except Exception as e:
            continue

        psol_v = compute_psol_variants(rj_data)
        p_sol_signed = psol_v["Psol_manual_signed_MW"]
        R0 = safe_num(rj_data.get("R0_m"))
        Q  = safe_num(rj_data.get("Q"))
        Q_launched = safe_num(rj_data.get("Q_launched"))
        Q_absorbed = safe_num(rj_data.get("Q_absorbed"))
        Q_EFL = safe_num(rj_data.get("Q_EFL"))
        h98_t = safe_num(rj_data.get("H98_target"))
        h98_a = safe_num(rj_data.get("H98_achieved"))

        # P_sol/R gate
        psol_vrdict, psol_warn = gate_psol_R0(p_sol_signed, R0)
        # q_perp gate — THE material-limit gate
        q_perp = safe_num(rj_data.get("q_perp_peak_MWm2"))
        q_par  = safe_num(rj_data.get("q_par_peak_MWm2"))
        qp_vrdict, qp_warn = gate_qperp(q_perp)

        # Per-target detail
        div_targets = rj_data.get("divertor_targets", [])
        target_summary = ""
        if div_targets:
            tlines = []
            for t in div_targets:
                if not t.get("target_valid"):
                    continue
                tlines.append(f"  div{t['divertor_index']}/t{t['target_index']}: "
                              f"q_perp={t['q_perp_peak_MWm2']:.2f} MW/m², "
                              f"q_par_est={t['q_parallel_estimated_MWm2']:.1f} MW/m², "
                              f"P_inc={t['power_incident_MW']:.2f} MW, "
                              f"wetted={t['wetted_area_m2']:.4f} m², "
                              f"λ_q={t['lambda_q_mm']:.2f} mm")
            target_summary = "\n".join(tlines)

        validity = check_validity(rj_data)

        runs.append({
            "name": d.name,
            "Q": Q, "Q_launched": Q_launched, "Q_absorbed": Q_absorbed, "Q_EFL": Q_EFL,
            "H98_target": h98_t, "H98_achieved": h98_a,
            "Pheat_MW":  psol_v["Pheat_MW"],
            "Prad_MW":   psol_v["Prad_tot_MW"],
            "P_sol_signed":  psol_v["Psol_manual_signed_MW"],
            "P_sol_abs":     psol_v["Psol_manual_abs_MW"],
            "P_sol_old_BUGGY": psol_v["Psol_manual_old_MW"],
            "P_sol_EFL":     psol_v["Psol_EFL_MW"],
            "R0_m": R0, "P_R0_MWm": (p_sol_signed / R0) if (p_sol_signed is not None and R0) else None,
            "q_perp": q_perp, "q_par_est": q_par,
            "q_rad_MWm2": safe_num(rj_data.get("q_rad_MWm2")),
            "psol_vrdict": psol_vrdict, "psol_warn": psol_warn,
            "qp_vrdict": qp_vrdict, "qp_warn": qp_warn,
            "validity": validity,
            "target_summary": target_summary,
            "div_n_targets": len(div_targets),
            "div_status": rj_data.get("divertor_status", "?"),
            "div_model": rj_data.get("divertor_model_used", "?"),
        })

    if not runs:
        print("  No runs found.")
        return

    # --- Main table ---
    hdr = (f"{'Run':<58} {'Q':>5} {'H98t':>5} {'H98a':>5} {'Pheat':>6} {'Prad':>7} "
           f"{'P_sol':>7} {'q_perp':>9} {'q_par_est':>9} {'q_rad':>8} {'PSOL':<14} {'W_GATE':<14} {'MODEL':<10}")
    print(hdr)
    print("-" * 165)
    for r in runs:
        def f(v, w, fmt="{:6.2f}"):
            if v is None: return "(n/a)".rjust(w)
            return fmt.format(v).rjust(w)
        print(f"{r['name']:<58} "
              f"{f(r['Q'],5,'{:5.2f}')} "
              f"{f(r['H98_target'],5,'{:5.2f}')} {f(r['H98_achieved'],5,'{:5.2f}')} "
              f"{f(r['Pheat_MW'],6,'{:6.1f}')} {f(r['Prad_MW'],7,'{:7.1f}')} "
              f"{f(r['P_sol_signed'],7,'{:7.1f}')} "
              f"{f(r['q_perp'],9,'{:9.2f}')} {f(r['q_par_est'],9,'{:9.1f}')} "
              f"{f(r['q_rad_MWm2'],8,'{:8.2f}')} "
              f"{r['psol_vrdict']:<14} {r['qp_vrdict']:<14} {r['div_model']:<10}")

    print()
    print("=" * 160)
    print("VALIDITY DASHBOARD (per run) — separate confidence levels for Q/H98/EB/Div/Eng")
    print("=" * 160)
    for r in runs:
        v = r["validity"]
        print(f"  {r['name']}")
        print(f"    Q:        {v.get('q_valid','?'):<14} {v.get('q_detail','')}")
        print(f"    H98:      {v.get('h98_valid','?'):<14} {v.get('h98_detail','')}")
        print(f"    E.balance:{v.get('energy_balance_valid','?'):<14} {v.get('energy_balance_detail','')}")
        print(f"    Divertor: {v.get('divertor_valid','?'):<14} {v.get('divertor_detail','')}")
        print(f"    Eng.gate: {v.get('engineering_gate_valid','?'):<14}")
    print()

    # --- Per-target detail ---
    print("=" * 160)
    print("PER-TARGET DIVERTOR EXTRACTION")
    print("=" * 160)
    any_target_data = False
    for r in runs:
        if r["target_summary"]:
            any_target_data = True
            print(f"\n  {r['name']}  (status={r['div_status']}, n_targets={r['div_n_targets']}, model={r['div_model']})")
            print(r["target_summary"])
    if not any_target_data:
        print("  (no per-target divertor data in any run)")
    print()

    # --- Warnings summary ---
    print("=" * 160)
    print("ENGINEERING WARNINGS")
    print("=" * 160)
    any_warn = False
    for r in runs:
        if r["psol_warn"]:
            print(f"  [{r['psol_vrdict']:<14}] {r['name']}: {r['psol_warn']}")
            any_warn = True
        if r["qp_warn"]:
            print(f"  [{r['qp_vrdict']:<14}] {r['name']}: {r['qp_warn']}")
            any_warn = True
    if not any_warn:
        print("  (none)")
    print()


if __name__ == "__main__":
    main()
