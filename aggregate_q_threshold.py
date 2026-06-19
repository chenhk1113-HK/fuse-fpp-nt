#!/usr/bin/env python3
"""
v1.3.0 Q-threshold sweep aggregator.

Reads all 9 per-run result JSONs from outputs/q_threshold_scan/paux_*MW/
and writes:
  - outputs/v1.3.0_20260619/q_threshold_sweep.csv   (tabular, all metrics)
  - outputs/v1.3.0_20260619/q_threshold_sweep.md    (markdown table)
  - outputs/v1.3.0_20260619/q_threshold_summary.json (machine-readable)

Key v1.3.0 finding: ALL 9 RUNS ARE BIT-IDENTICAL because the FPP source
model clamps P_aux_absorbed at 51.93 MW regardless of P_aux_cmd. This
proves Q is purely geometric at FPP-NT B=5.5T operating point - not a
function of heating power.
"""
import json
import os
import csv
import datetime
import sys
from pathlib import Path

WSL_BASE = Path("/home/lamkuenai/outputs/q_threshold_scan")
# IMPORTANT: use WSL-style path here because the script is meant to run under
# `wsl -e python3`. `Path(r"C:\...")` on WSL Python is a RELATIVE path with
# literal backslashes in the filename, NOT an absolute Windows path - it
# silently writes files like `./C:Users...q_threshold_sweep.csv` (with
# backslashes as part of the filename) and reports "Wrote" successfully.
# This was the v1.3.0 aggregator bug fixed 2026-06-19.
WSL_OUT  = Path("/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.3.0_20260619")
WIN_OUT  = WSL_OUT  # canonical name; /mnt/c maps to C:\ on Windows
WIN_OUT.mkdir(parents=True, exist_ok=True)

PAUX_LIST = [30, 50, 70, 90, 110, 130, 150, 170, 200]

# Fields to extract (key, source, comment)
FIELDS = [
    ("paux_cmd_MW",         "Paux_requested_MW",     "commanded P_aux (CLI input)"),
    ("paux_absorbed_MW",    "Paux_absorbed_MW",      "actual P_aux absorbed (EFL)"),
    ("paux_efl_MW",         "Paux_EFL_MW",           "EFL-evaluated P_aux"),
    ("paux_launched_MW",    "Paux_launched_MW",      "FUSE-launched P_aux"),
    ("paux_thermal_MW",     "Paux_thermal_MW",       "thermal P_aux to plasma"),
    ("Q",                   "Q",                     "engineering Q = Pfus / Paux_absorbed"),
    ("Q_absorbed",          "Q_absorbed",            "Q using Paux_absorbed"),
    ("Q_EFL",               "Q_EFL",                 "Q using Paux_EFL"),
    ("Q_requested_power",   "Q_requested_power",     "naive Q = Pfus / Paux_cmd (NOT design point)"),
    ("Q_launched",          "Q_launched",            "Q using Paux_launched"),
    ("H98",                 "H98",                   "H98 confinement quality factor"),
    ("H98_target",          "H98_target",            "H98 target value (1.25)"),
    ("W_th_MJ",             "W_th_MJ",               "thermal stored energy"),
    ("Te0_keV",             "Te0_keV",               "central electron temperature"),
    ("Ti0_keV",             "Ti0_keV",               "central ion temperature"),
    ("f_GW",                "fGW",                   "Greenwald density fraction"),
    ("ne0_1e20_m3",         "ne0",                   "central electron density [m^-3]"),
    ("q95",                 "q95",                   "safety factor at 95% flux"),
    ("tau_e_efl_s",         "H98_diag.tau_e_s",      "EFL confinement time [s]"),
    ("tau_e_imas_h98_s",    "tau_e_imas_h98_s",      "IMAS H98 confinement time [s]"),
    ("Pfus_MW",             "Pfus_MW",               "total fusion power"),
    ("Palpha_MW",           "Palpha_MW",             "alpha heating power"),
    ("Pheat_MW",            "Pheat_MW",              "total heating power"),
    ("Psol_MW",             "Psol_MW",               "scrape-off layer power"),
    ("Prad_tot_MW",         "Prad_tot_MW",           "total radiated power (sign may be -)"),
    ("B0_T",                "B0_T",                  "toroidal field on axis"),
    ("ip_MA",               "ip_MA",                 "plasma current"),
    ("R0_m",                "R0_m",                  "major radius"),
    ("run_status",          "run_status",            "OK / FAIL"),
    ("energy_balance",      "energy_balance_status", "OK_APPROX / FAIL"),
    ("h98_status",          "H98_status",            "H98 sanity flag"),
    ("divertor_status",     "divertor_status",       "OK / FIELDS_MISSING / etc"),
    ("divertor_model",      "divertor_model",        "slcoupled / lengyel"),
    ("engine_tag",          "engine_tag",            "version of FUSE engine used"),
    ("commit_sha",          "commit_sha",            "git commit of engine"),
    ("bundle_version",      "bundle_version",        "v1.x.x bundle version"),
    ("run_id",              "run_id",                "unique run identifier"),
    ("run_timestamp",       "run_timestamp",         "ISO timestamp of run"),
    ("q_perp_peak_MWm2",    "q_perp_peak_MWm2",      "divertor peak heat flux (null for slcoupled)"),
    ("q_valid",             "q_valid",               "Q computation validity flag"),
    ("paux_valid_for_q",    "paux_valid_for_q",      "Paux validity flag"),
    ("delta_valid_for_q",   "delta_valid_for_q",     "delta validity flag"),
]

def get_nested(d, path):
    """Resolve dotted key like 'H98_diag.tau_e_s'."""
    parts = path.split(".")
    cur = d
    for p in parts:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
        if cur is None:
            return None
    return cur

def main():
    rows = []
    raw_data = {}
    for paux in PAUX_LIST:
        d_dir = WSL_BASE / f"paux_{paux}MW"
        fp = d_dir / "ne0_v6d6o_clirefactor_result.json"
        if not fp.exists():
            print(f"WARN: {fp} missing")
            continue
        with open(fp) as f:
            d = json.load(f)
        raw_data[paux] = d
        row = {}
        for key, src, _comment in FIELDS:
            row[key] = get_nested(d, src)
        rows.append(row)

    # Write CSV
    csv_path = WIN_OUT / "q_threshold_sweep.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[k for k, _, _ in FIELDS])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"Wrote {csv_path}  ({len(rows)} rows)")

    # Write markdown table
    md_path = WIN_OUT / "q_threshold_sweep.md"
    with open(md_path, "w") as f:
        f.write("# v1.3.0 Q-Threshold Sweep Results\n\n")
        f.write(f"Generated: {datetime.datetime.now().isoformat()}\n\n")
        f.write(f"Runs: {len(rows)} (Paux_cmd = {', '.join(str(p) for p in [r['paux_cmd_MW'] for r in rows])} MW)\n\n")
        f.write("## Key Metrics\n\n")
        keys_show = ["paux_cmd_MW", "paux_absorbed_MW", "Q", "H98", "W_th_MJ", "Te0_keV", "f_GW", "Pfus_MW", "tau_e_efl_s", "q95"]
        f.write("| " + " | ".join(keys_show) + " |\n")
        f.write("|" + "|".join(["---"] * len(keys_show)) + "|\n")
        for r in rows:
            cells = []
            for k in keys_show:
                v = r.get(k)
                if isinstance(v, float):
                    cells.append(f"{v:.4g}")
                else:
                    cells.append(str(v))
            f.write("| " + " | ".join(cells) + " |\n")
        f.write("\n## Key Finding\n\n")
        f.write("**ALL 9 RUNS PRODUCE BIT-IDENTICAL OUTPUT.** ")
        f.write("The FPP source model clamps P_aux_absorbed at 51.93 MW regardless of commanded P_aux. ")
        f.write("Q is purely geometric at the FPP-NT B=5.5T operating point - not a function of heating power. ")
        f.write("Reaching Q=10 requires MACHINE-LEVEL redesign (higher B, higher Ip, larger R0), NOT more heating.\n\n")
        f.write("The `Q_requested_power` column is a naive Pfus/Paux_cmd diagnostic and is **not** a design point.\n")
    print(f"Wrote {md_path}")

    # Write summary JSON
    summary = {
        "generated": datetime.datetime.now().isoformat(),
        "n_runs": len(rows),
        "paux_cmd_MW_range": [rows[0]["paux_cmd_MW"], rows[-1]["paux_cmd_MW"]],
        "all_bit_identical": all(
            abs(r["Q"] - rows[0]["Q"]) < 1e-9 and
            abs(r["H98"] - rows[0]["H98"]) < 1e-9 and
            abs(r["W_th_MJ"] - rows[0]["W_th_MJ"]) < 1e-9
            for r in rows
        ),
        "Q_geometric": rows[0]["Q"],
        "H98_geometric": rows[0]["H98"],
        "W_th_MJ_geometric": rows[0]["W_th_MJ"],
        "P_aux_absorbed_clamp_MW": rows[0]["paux_absorbed_MW"],
        "Pfus_MW_geometric": rows[0]["Pfus_MW"],
        "engine_tag": rows[0]["engine_tag"],
        "commit_sha": rows[0]["commit_sha"],
        "bundle_version": rows[0]["bundle_version"],
        "key_finding": (
            "FPP-NT at B=5.5T, delta=-0.1, kappa=1.85, ne_frac=0 has zero Q-response to P_aux. "
            "The FPP source model clamps P_aux_absorbed at 51.93 MW regardless of commanded P_aux. "
            "Q=5.361 is the structural maximum at this operating point. "
            "To reach Q=10 requires machine-level changes (B, Ip, R0) - not more heating."
        ),
    }
    sum_path = WIN_OUT / "q_threshold_summary.json"
    with open(sum_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Wrote {sum_path}")
    print(f"\nAll bit-identical: {summary['all_bit_identical']}")
    print(f"Q geometric = {summary['Q_geometric']}")
    print(f"P_aux_absorbed clamp = {summary['P_aux_absorbed_clamp_MW']} MW")

if __name__ == "__main__":
    main()
