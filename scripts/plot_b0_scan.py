#!/usr/bin/env python3
"""Plot B-field scan results: H98, Q, W_th, q_perp vs B0.

Reads JSONs in outputs/b0_scan/*/ne0_v6d6o_clirefactor_result.json and produces:
  1. h98_vs_b0.png - H98 vs B0 with IPB98(y,2) B^0.15 reference line
  2. q_vs_b0.png - Q vs B0
  3. multi panel summary
"""
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_b0_scan(scan_dir):
    rows = []
    for p in sorted(Path(scan_dir).glob("*/ne0_v6d6o_clirefactor_result.json")):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        m = re.search(r"b0_(\d+)_(\d+)T", str(p))
        if m:
            b0 = float(f"{m.group(1)}.{m.group(2)}")
        else:
            b0 = d.get("B0_T")
        if b0 is None:
            print(f"WARN: no B0 in {p}", file=sys.stderr)
            continue
        rows.append({
            "B0_T": b0,
            "W_th_MJ": d.get("W_th_MJ"),
            "Q": d.get("Q"),
            "H98": d.get("H98"),
            "fGW": d.get("fGW"),
            "Te0_keV": d.get("Te0_keV"),
            "Ti0_keV": d.get("Ti0_keV"),
            "q_perp_MWm2": d.get("q_perp_peak_MWm2"),
            "P_R0_MWm": d.get("P_over_R0_MWm"),
            "lambda_q_mm": d.get("lambda_q_mm"),
            "wetted_area_m2": d.get("wetted_area_m2"),
            "Pheat_MW": d.get("Pheat_MW"),
            "Prad_MW": d.get("Prad_tot_MW"),
            "Pfus_MW": d.get("Pfus_MW"),
            "ne0_1e20": d.get("ne0_1e20"),
            "cz_total": d.get("cz_total"),
            "divertor_status": d.get("divertor_status"),
            "run_status": d.get("run_status"),
        })
    return rows


def plot_h98_vs_b0(rows, out_path):
    b0 = [r["B0_T"] for r in rows if r["H98"] is not None]
    h98 = [r["H98"] for r in rows if r["H98"] is not None]
    plt.figure(figsize=(10, 6))
    plt.plot(b0, h98, "o-", linewidth=2, markersize=10, color="steelblue", label="FPP-NT (achieved H98)")
    # IPB98(y,2) B^0.15 reference line (normalized to baseline H98 at 4.7T)
    if b0 and h98:
        h98_baseline = h98[0]  # H98 at 4.7T
        b0_baseline = b0[0]
        ipb_ref = [h98_baseline * (b / b0_baseline) ** 0.15 for b in b0]
        plt.plot(b0, ipb_ref, "--", linewidth=1.5, color="gray", alpha=0.7,
                 label=f"IPB98(y,2) B^0.15 scaling (from baseline H98={h98_baseline:.3f})")
    plt.axhline(y=1.25, color="red", linestyle="--", linewidth=1.5, label="H98 target = 1.25 (Slendebroek 2026)")
    plt.axhline(y=1.0, color="gray", linestyle=":", linewidth=1, alpha=0.5, label="H98 = 1.0 (PT reference)")
    plt.xlabel("Toroidal field B0 (T)", fontsize=12)
    plt.ylabel("H98 confinement factor", fontsize=12)
    plt.title("FPP-NT: H98 vs B0 (Ip=8MA, Paux=90MW, Lengyel, Ne bulk, κ=1.85, δ=-0.1)\nv1.2.0-dev / bundle v1.2.0", fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="lower right", fontsize=9)
    # Annotate crossover point
    for x, y in zip(b0, h98):
        if y >= 1.25:
            plt.annotate(f"  H98=1.25 at B0≈{x:.1f}T", xy=(x, y), xytext=(x+0.1, y-0.05),
                         fontsize=10, color="red", arrowprops=dict(arrowstyle="->", color="red", alpha=0.6))
            break
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def plot_q_vs_b0(rows, out_path):
    b0 = [r["B0_T"] for r in rows if r["Q"] is not None]
    q = [r["Q"] for r in rows if r["Q"] is not None]
    plt.figure(figsize=(10, 6))
    plt.plot(b0, q, "s-", linewidth=2, markersize=10, color="green")
    plt.axhline(y=10, color="red", linestyle="--", linewidth=1.5, label="Q=10 (ignition-class)")
    plt.axhline(y=5, color="orange", linestyle=":", linewidth=1, alpha=0.7, label="Q=5 (gains-class)")
    plt.xlabel("Toroidal field B0 (T)", fontsize=12)
    plt.ylabel("Fusion gain Q = P_fus / P_aux", fontsize=12)
    plt.title("FPP-NT: Q vs B0 (fixed Paux=90MW)\nv1.2.0-dev / bundle v1.2.0", fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="upper left", fontsize=10)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def plot_multi(rows, out_path):
    """4-panel summary plot."""
    b0 = [r["B0_T"] for r in rows]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    # H98
    ax = axes[0, 0]
    h98 = [r["H98"] for r in rows]
    ax.plot(b0, h98, "o-", color="steelblue", linewidth=2, markersize=8)
    ax.axhline(y=1.25, color="red", linestyle="--", linewidth=1.5, label="target=1.25")
    ax.axhline(y=1.0, color="gray", linestyle=":", linewidth=1)
    ax.set_xlabel("B0 (T)"); ax.set_ylabel("H98")
    ax.set_title("Confinement factor H98")
    ax.grid(True, alpha=0.3); ax.legend()
    # Q
    ax = axes[0, 1]
    q = [r["Q"] for r in rows]
    ax.plot(b0, q, "o-", color="green", linewidth=2, markersize=8)
    ax.axhline(y=10, color="red", linestyle="--", linewidth=1.5, label="Q=10")
    ax.set_xlabel("B0 (T)"); ax.set_ylabel("Q = P_fus / P_aux")
    ax.set_title("Fusion gain Q")
    ax.grid(True, alpha=0.3); ax.legend()
    # W_th
    ax = axes[1, 0]
    wth = [r["W_th_MJ"] for r in rows]
    ax.plot(b0, wth, "o-", color="darkred", linewidth=2, markersize=8)
    ax.set_xlabel("B0 (T)"); ax.set_ylabel("W_th (MJ)")
    ax.set_title("Thermal stored energy")
    ax.grid(True, alpha=0.3)
    # q_perp_peak
    ax = axes[1, 1]
    qp = [r["q_perp_MWm2"] for r in rows]
    qp_valid = [q/1e3 if q is not None else None for q in qp]
    # Filter out None values for plotting
    b0_valid = [b for b, q in zip(b0, qp_valid) if q is not None]
    qp_valid_filtered = [q for q in qp_valid if q is not None]
    ax.plot(b0_valid, qp_valid_filtered, "o-", color="darkorange", linewidth=2, markersize=8)
    ax.set_xlabel("B0 (T)"); ax.set_ylabel("q_perp peak (GW/m²)")
    ax.set_title("Divertor peak heat flux")
    ax.grid(True, alpha=0.3)
    fig.suptitle("FPP-NT B0 sweep: 4-panel summary (v6d.6s, Lengyel, Ne bulk, Paux=90MW)", fontsize=13)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    print(f"  wrote {out_path}")


def main():
    ap_args = sys.argv[1:]
    if not ap_args:
        print("Usage: python plot_b0_scan.py <b0_scan_dir> [--out-dir DIR]")
        sys.exit(2)
    scan_dir = ap_args[0]
    out_dir = "."
    if "--out-dir" in ap_args:
        i = ap_args.index("--out-dir")
        out_dir = ap_args[i + 1]

    print(f"Loading results from {scan_dir}...")
    rows = load_b0_scan(scan_dir)
    if not rows:
        print("ERROR: no results found", file=sys.stderr)
        sys.exit(1)
    rows.sort(key=lambda r: r["B0_T"])
    print(f"  loaded {len(rows)} runs")
    print(f"  B0 range: {rows[0]['B0_T']:.1f} - {rows[-1]['B0_T']:.1f} T")
    valid_h98 = [r["H98"] for r in rows if r["H98"] is not None]
    if valid_h98:
        print(f"  H98 range: {min(valid_h98):.3f} - {max(valid_h98):.3f}")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    plot_h98_vs_b0(rows, out / "h98_vs_b0.png")
    plot_q_vs_b0(rows, out / "q_vs_b0.png")
    plot_multi(rows, out / "b0_scan_summary.png")


if __name__ == "__main__":
    main()