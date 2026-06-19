#!/usr/bin/env python3
"""Aggregate FPP-NT result JSONs into a single CSV + markdown table.

Usage:
    python aggregate_runs.py outputs/paux_scan/*.json > paux_scan.csv
    python aggregate_runs.py --md outputs/paux_scan/*.json > paux_scan.md
    python aggregate_runs.py --param paux outputs/*.json    # extract only paux column

Designed for Phase 2 (Paux scan) but generic enough for any parametric study.
Reads the same result JSON format the v6d.6m-jsonsafe engine writes.
"""
import argparse
import json
import re
import sys
from pathlib import Path


# Columns we extract by default (in order)
DEFAULT_COLUMNS = [
    ("machine",          "machine"),
    ("ip_MA",            "ip"),
    ("B0_T",             "B0"),
    ("paux_MW",          "Paux"),
    ("delta",            "delta"),
    ("kappa",            "kappa"),
    ("ne_fraction",      "ne"),
    ("ar_fraction",      "ar"),
    ("bulk_impurity",    "bulk"),
    ("divertor_model",   "div"),
    ("heat_spread",      "spread"),
    ("W_th_MJ",          "W_th"),
    ("Q",                "Q"),
    ("H98",              "H98"),
    ("H98_target",       "H98_tgt"),
    ("fGW",              "fGW"),
    ("q_perp_peak_MWm2", "q_perp"),
    ("q_parallel_target_MWm2", "q_par_tgt"),
    ("P_sol_to_target_MW", "Psol_tgt"),
    ("PB_over_R0",       "P/R0"),
    ("wetted_area_m2",   "A_wet"),
    ("lambda_q_mm",      "λ_q"),
    ("plasma_volume_m3", "V_pl"),
    ("tau_e_efl_s",      "τ_EFL"),
    ("tau_e_imas_h98_s", "τ_h98"),
    ("tau_e_manual_wth_over_ploss_s", "τ_san"),
    ("Pheat_MW",         "P_heat"),
    ("Prad_tot_MW",      "P_rad"),
    ("cz_total",         "cz"),
    ("divertor_status",  "div_stat"),
    ("run_status",       "run_stat"),
    ("engine_tag",       "engine"),
    ("commit_sha",       "sha"),
    ("run_id",           "run_id"),
    ("run_timestamp",    "ts"),
]

# Columns to format with %.4g for legibility
FLOAT4 = {"W_th", "Q", "H98", "fGW", "q_perp", "q_par_tgt", "P/R0", "λ_q",
          "V_pl", "τ_EFL", "τ_h98", "τ_san", "P_heat", "P_rad", "cz",
          "Paux", "B0", "ip", "ne", "ar", "spread"}
FLOAT2 = {"delta", "kappa", "A_wet", "Psol_tgt"}


def format_value(col, val):
    if val is None:
        return ""
    if col in FLOAT4:
        try:
            return f"{float(val):.4g}"
        except (ValueError, TypeError):
            return str(val)
    if col in FLOAT2:
        try:
            return f"{float(val):.2f}"
        except (ValueError, TypeError):
            return str(val)
    if isinstance(val, float):
        return f"{val:.4g}"
    return str(val)


def load_results(paths):
    rows = []
    for p in sorted(paths):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            d["__file__"] = str(p)
            rows.append(d)
        except Exception as e:
            print(f"WARN: {p}: {e}", file=sys.stderr)
    return rows


def extract_row(d, param_name=None):
    """Extract a single row of values from a result dict."""
    row = {}
    for json_key, short in DEFAULT_COLUMNS:
        val = d.get(json_key)
        if val is None:
            # try alternate keys
            if json_key == "PB_over_R0":
                val = d.get("energy_balance_audit", {}).get("PB_over_R0")
            elif json_key == "P_sol_to_target_MW":
                val = d.get("P_sol_to_target_MW")
            elif json_key == "run_id":
                val = d.get("run_id")
            elif json_key == "run_timestamp":
                val = d.get("run_timestamp")
        row[short] = val
    # add a synthetic "paux_MW" column for sorting if available
    if "paux" in d.get("params", {}):
        row["Paux"] = d["params"]["paux"]
    return row


def to_csv(rows, columns=None):
    """Write CSV to stdout."""
    if not rows:
        return
    if columns is None:
        columns = [c[1] for c in DEFAULT_COLUMNS]
    # header
    print(",".join(columns))
    for d in rows:
        row = extract_row(d)
        vals = [format_value(c, row.get(c, "")) for c in columns]
        print(",".join(vals))


def to_markdown(rows, columns=None):
    """Write markdown table to stdout."""
    if not rows:
        return
    if columns is None:
        columns = [c[1] for c in DEFAULT_COLUMNS]
    # header
    print("| " + " | ".join(columns) + " |")
    print("|" + "|".join(["---"] * len(columns)) + "|")
    for d in rows:
        row = extract_row(d)
        vals = [format_value(c, row.get(c, "")) for c in columns]
        print("| " + " | ".join(vals) + " |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", help="Result JSON files")
    ap.add_argument("--md", action="store_true", help="Markdown table output")
    ap.add_argument("--param", help="Sort by a parameter (e.g. paux)")
    ap.add_argument("--columns", help="Comma-separated short column names to include")
    args = ap.parse_args()

    rows = load_results(args.files)
    if args.param:
        key = {"paux": "Paux", "delta": "delta", "ip": "ip", "b0": "B0"}.get(args.param, args.param)
        rows.sort(key=lambda d: d.get("params", {}).get(args.param, 0))

    cols = None
    if args.columns:
        cols = args.columns.split(",")

    if args.md:
        to_markdown(rows, cols)
    else:
        to_csv(rows, cols)


if __name__ == "__main__":
    main()
