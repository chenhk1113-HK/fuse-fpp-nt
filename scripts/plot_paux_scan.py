#!/usr/bin/env python3
"""Plot Paux scan results: H98, Q, q_perp, P/R0 vs Paux.

Reads JSONs in outputs/paux_scan/*/ne0_v6d6o_clirefactor_result.json and produces
2 plots:
  1. h98_vs_paux.png — H98 vs Paux with horizontal line at 1.25 (target)
  2. q_perp_vs_paux.png — q_perp vs Paux with horizontal line at 15 MW/m
                          (Slendebroek 2026 engineering limit)
"""
import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # non-interactive
import matplotlib.pyplot as plt


def load_paux_scan(scan_dir):
    rows = []
    for p in sorted(Path(scan_dir).glob("*/ne0_v6d6o_clirefactor_result.json")):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        # Paux is in the file path
        m = re.search(r"paux_(\d+)MW", str(p))
        if m:
            paux = float(m.group(1))
        else:
            paux = d.get("params", {}).get("paux")
        if paux is None:
            print(f"WARN: no Paux in {p}", file=sys.stderr)
            continue
        rows.append({
            "paux_MW": paux,
            "W_th_MJ": d.get("W_th_MJ"),
            "Q": d.get("Q"),
            "H98": d.get("H98"),
            "fGW": d.get("fGW"),
            "q_perp_MWm2": d.get("q_perp_peak_MWm2"),
            "P_R0_MWm": d.get("PB_over_R0"),
            "lambda_q_mm": d.get("lambda_q_mm"),
            "wetted_area_m2": d.get("wetted_area_m2"),
            "Pheat_MW": d.get("Pheat_MW"),
            "Prad_MW": d.get("Prad_tot_MW"),
            "cz_total": d.get("cz_total"),
            "divertor_status": d.get("divertor_status"),
            "run_status": d.get("run_status"),
        })
    return rows


def plot_h98_vs_paux(rows, out_path):
    paux = [r["paux_MW"] for r in rows if r["H98"] is not None]
    h98 = [r["H98"] for r in rows if r["H98"] is not None]
    plt.figure(figsize=(10, 6))
    plt.plot(paux, h98, "o-", linewidth=2, markersize=8, color="steelblue")
    plt.axhline(y=1.25, color="red", linestyle="--", linewidth=1.5, label="H98 target = 1.25 (NT design point)")
    plt.axhline(y=1.0, color="gray", linestyle=":", linewidth=1, label="H98 = 1.0 (reference)")
    plt.xlabel("Paux (MW)", fontsize=12)
    plt.ylabel("H98 confinement factor", fontsize=12)
    plt.title("FPP-NT: H98 vs Auxiliary Heating Power (Lengyel divertor, Ne bulk, κ=1.85, δ=-0.1)\nv6d.6o-clirefactor / bundle v1.1.0-dev", fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="lower right", fontsize=10)
    # Annotate crossover point
    for i, (x, y) in enumerate(zip(paux, h98)):
        if y >= 1.25:
            plt.annotate(f"  H98=1.25 at Paux≈{x:.0f} MW", xy=(x, y), xytext=(x+5, y-0.05),
                         fontsize=9, color="red", arrowprops=dict(arrowstyle="->", color="red", alpha=0.6))
            break
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def plot_q_perp_vs_paux(rows, out_path):
    paux = [r["paux_MW"] for r in rows if r["q_perp_MWm2"] is not None]
    q_perp = [r["q_perp_MWm2"] for r in rows if r["q_perp_MWm2"] is not None]
    p_r0 = [r["P_R0_MWm"] for r in rows if r["P_R0_MWm"] is not None]
    plt.figure(figsize=(10, 6))
    ax1 = plt.gca()
    l1 = ax1.plot(paux, [q/1e3 for q in q_perp], "o-", linewidth=2, markersize=8, color="darkorange", label="q_perp_peak (GW/m²)")
    ax1.set_xlabel("Paux (MW)", fontsize=12)
    ax1.set_ylabel("q_perp peak heat flux (GW/m²)", fontsize=12, color="darkorange")
    ax1.tick_params(axis="y", labelcolor="darkorange")
    ax1.grid(True, alpha=0.3)
    ax2 = ax1.twinx()
    l2 = ax2.plot(paux, p_r0, "s-", linewidth=2, markersize=8, color="purple", label="P/R0 (MW/m)")
    ax2.set_ylabel("P/R0 engineering limit proxy (MW/m)", fontsize=12, color="purple")
    ax2.tick_params(axis="y", labelcolor="purple")
    # Slendebroek 2026 P_sol/R = 15 MW/m limit
    ax2.axhline(y=15, color="red", linestyle="--", linewidth=1.5, alpha=0.7)
    ax2.text(paux[-1], 16, "Slendebroek 2026\nP_sol/R = 15 MW/m", color="red", fontsize=9, ha="right")
    plt.title("FPP-NT: Divertor Heat Load vs Paux\nv6d.6o-clirefactor / bundle v1.1.0-dev", fontsize=11)
    # Combined legend
    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper left", fontsize=10)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def plot_multi(rows, out_path):
    """4-panel summary plot."""
    paux = [r["paux_MW"] for r in rows]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    # H98
    ax = axes[0, 0]
    h98 = [r["H98"] for r in rows]
    ax.plot(paux, h98, "o-", color="steelblue", linewidth=2, markersize=8)
    ax.axhline(y=1.25, color="red", linestyle="--", linewidth=1.5, label="target=1.25")
    ax.axhline(y=1.0, color="gray", linestyle=":", linewidth=1)
    ax.set_xlabel("Paux (MW)"); ax.set_ylabel("H98")
    ax.set_title("Confinement factor H98")
    ax.grid(True, alpha=0.3); ax.legend()
    # Q
    ax = axes[0, 1]
    q = [r["Q"] for r in rows]
    ax.plot(paux, q, "o-", color="green", linewidth=2, markersize=8)
    ax.axhline(y=10, color="red", linestyle="--", linewidth=1.5, label="Q=10 (ignition-class)")
    ax.set_xlabel("Paux (MW)"); ax.set_ylabel("Q = P_fus / P_aux")
    ax.set_title("Fusion gain Q")
    ax.grid(True, alpha=0.3); ax.legend()
    # W_th
    ax = axes[1, 0]
    wth = [r["W_th_MJ"] for r in rows]
    ax.plot(paux, wth, "o-", color="darkred", linewidth=2, markersize=8)
    ax.set_xlabel("Paux (MW)"); ax.set_ylabel("W_th (MJ)")
    ax.set_title("Thermal stored energy")
    ax.grid(True, alpha=0.3)
    # fGW
    ax = axes[1, 1]
    fgw = [r["fGW"] for r in rows]
    ax.plot(paux, fgw, "o-", color="purple", linewidth=2, markersize=8)
    ax.axhline(y=1.0, color="red", linestyle="--", linewidth=1.5, label="Greenwald limit")
    ax.set_xlabel("Paux (MW)"); ax.set_ylabel("f_GW (Greenwald fraction)")
    ax.set_title("Density limit proxy")
    ax.grid(True, alpha=0.3); ax.legend()
    fig.suptitle("FPP-NT Paux scan: 4-panel summary (v6d.6o, Lengyel, Ne bulk, κ=1.85, δ=-0.1)", fontsize=13)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir", help="Path to paux_scan/ directory")
    ap.add_argument("--out-dir", default=".", help="Output directory for PNGs")
    args = ap.parse_args()

    print(f"Loading results from {args.scan_dir}...")
    rows = load_paux_scan(args.scan_dir)
    if not rows:
        print("ERROR: no results found", file=sys.stderr)
        sys.exit(1)
    rows.sort(key=lambda r: r["paux_MW"])
    print(f"  loaded {len(rows)} runs")
    print(f"  Paux range: {rows[0]['paux_MW']:.0f} - {rows[-1]['paux_MW']:.0f} MW")
    print(f"  H98 range: {min(r['H98'] for r in rows if r['H98'] is not None):.3f} - {max(r['H98'] for r in rows if r['H98'] is not None):.3f}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_h98_vs_paux(rows, out_dir / "h98_vs_paux.png")
    plot_q_perp_vs_paux(rows, out_dir / "q_perp_vs_paux.png")
    plot_multi(rows, out_dir / "paux_scan_summary.png")


if __name__ == "__main__":
    main()
