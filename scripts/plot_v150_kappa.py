#!/usr/bin/env python3
"""Plot v1.5.0-c2 (kappa sweep at delta=-0.10, Ip=12, B=5.5T) results.

Reads JSONs in outputs/v150_kappa/*/fuse_result.json and produces:
  1. h98_vs_kappa.png     - H98 vs kappa (key headline plot)
  2. q_vs_kappa.png       - Q vs kappa
  3. pfus_vs_kappa.png    - Pfus vs kappa
  4. v150_c2_summary.png  - 4-panel summary (H98, Q, Pfus, Te0)

Reference lines:
  H98=1.0 (PT confinement floor — what we want to recover)
  H98=1.25 (Slendebroek 2026 NT target)
  Q=10 (ITER-class threshold)
"""
import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load_kappa(scan_dir):
    """Load kappa sweep runs. Returns dict[kappa] = result dict."""
    grid = {}
    for p in sorted(Path(scan_dir).glob("*/fuse_result.json")):
        run_tag = p.parent.name
        # Tag format: k1_65_d-0_10_i12MA_b5_5T  →  kappa=1.65
        m = re.match(r"k([\d_]+)_d", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        kappa = float(m.group(1).replace("_", "."))
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[kappa] = d
    return grid


def extract_series(grid, field):
    kappas = sorted(grid.keys())
    ys = []
    for k in kappas:
        v = grid[k].get(field)
        if v is None:
            ys.append(np.nan)
        else:
            try:
                ys.append(float(v))
            except (ValueError, TypeError):
                ys.append(np.nan)
    return np.array(kappas), np.array(ys)


def plot_h98_vs_kappa(ax, kappas, h98s, anomalous_kappas=None):
    valid = [(k, h) for k, h in zip(kappas, h98s) if not np.isnan(h)]
    vk, vh = zip(*valid) if valid else ([], [])
    ax.plot(vk, vh, "o-", color="#1f77b4", lw=2, ms=10, label="v1.5.0-c2 (valid)")
    if anomalous_kappas:
        for ak in anomalous_kappas:
            ax.plot(ak, 0, "rx", ms=15, mew=3, label=f"anomaly (κ={ak})")
    ax.axhline(1.0, color="black", ls="--", lw=1, alpha=0.7, label="H98=1.0 (target)")
    ax.axhline(1.25, color="green", ls=":", lw=1, alpha=0.7, label="H98=1.25 (Slendebroek 2026)")
    ax.axhline(0.891, color="#1f77b4", ls="-.", lw=1, alpha=0.5, label="H98=0.891 (v1.4.0 anchor)")
    ax.set_xlabel("Elongation κ")
    ax.set_ylabel("H98 confinement factor")
    ax.set_title("H98 vs κ (delta=-0.10, Ip=12, B=5.5 T fixed) — v1.5.0-c2 HEADLINE")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)


def plot_q_vs_kappa(ax, kappas, qs, anomalous_kappas=None):
    valid = [(k, q) for k, q in zip(kappas, qs) if not np.isnan(q)]
    vk, vq = zip(*valid) if valid else ([], [])
    ax.plot(vk, vq, "o-", color="#d62728", lw=2, ms=10, label="v1.5.0-c2")
    if anomalous_kappas:
        for ak in anomalous_kappas:
            idx = list(kappas).index(ak)
            if idx >= 0:
                q_anom = qs[idx]
                if not np.isnan(q_anom):
                    ax.plot(ak, q_anom, "rx", ms=15, mew=3)
    ax.axhline(10, color="black", ls="--", lw=1, alpha=0.7, label="Q=10 (ITER-class)")
    ax.axhline(5, color="gray", ls=":", lw=1, alpha=0.5, label="Q=5 (pilot min)")
    ax.set_xlabel("Elongation κ")
    ax.set_ylabel("Q (Pfus / Paux)")
    ax.set_title("Fusion gain Q vs κ")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)


def plot_pfus_vs_kappa(ax, kappas, pfuss, anomalous_kappas=None):
    valid = [(k, p) for k, p in zip(kappas, pfuss) if not np.isnan(p)]
    vk, vp = zip(*valid) if valid else ([], [])
    ax.plot(vk, vp, "o-", color="#2ca02c", lw=2, ms=10, label="v1.5.0-c2")
    if anomalous_kappas:
        for ak in anomalous_kappas:
            idx = list(kappas).index(ak)
            if idx >= 0:
                p_anom = pfuss[idx]
                if not np.isnan(p_anom):
                    ax.plot(ak, p_anom, "rx", ms=15, mew=3)
    ax.set_xlabel("Elongation κ")
    ax.set_ylabel("Pfus (MW)")
    ax.set_title("Fusion power Pfus vs κ")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)


def plot_te0_vs_kappa(ax, kappas, te0s, anomalous_kappas=None):
    valid = [(k, t) for k, t in zip(kappas, te0s) if not np.isnan(t)]
    vk, vt = zip(*valid) if valid else ([], [])
    ax.plot(vk, vt, "s-", color="#ff7f0e", lw=2, ms=10, label="v1.5.0-c2")
    if anomalous_kappas:
        for ak in anomalous_kappas:
            idx = list(kappas).index(ak)
            if idx >= 0:
                t_anom = te0s[idx]
                if not np.isnan(t_anom):
                    ax.plot(ak, t_anom, "rx", ms=15, mew=3)
    ax.set_xlabel("Elongation κ")
    ax.set_ylabel("Te0 (keV)")
    ax.set_title("Central electron temperature Te0 vs κ")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)


def write_summary(grid, summary_json, summary_csv):
    import csv
    rows = []
    for k in sorted(grid.keys()):
        d = grid[k]
        rows.append({
            "kappa": k,
            "Q": d.get("Q"),
            "H98": d.get("H98"),
            "Pfus_MW": d.get("Pfus_MW"),
            "W_th_MJ": d.get("W_th_MJ"),
            "Te0_keV": d.get("Te0_keV"),
            "f_GW": d.get("fGW"),
            "divertor_status": d.get("divertor_status"),
            "run_status": d.get("run_status"),
        })
    fieldnames = ["kappa", "Q", "H98", "Pfus_MW", "W_th_MJ", "Te0_keV", "f_GW",
                  "divertor_status", "run_status"]
    with open(summary_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    with open(summary_json, "w", encoding="utf-8") as f:
        json.dump({"n_runs": len(rows), "runs": rows}, f, indent=2)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scan-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--anomaly-threshold-pfus", type=float, default=2000.0)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = load_kappa(args.scan_dir)
    if not grid:
        print(f"FATAL: no runs found in {args.scan_dir}", file=sys.stderr)
        sys.exit(1)
    print(f"Loaded {len(grid)} c2 runs: kappas = {sorted(grid.keys())}")

    anomalous_kappas = []
    for k, d in grid.items():
        p = d.get("Pfus_MW")
        if isinstance(p, (int, float)) and p > args.anomaly_threshold_pfus:
            anomalous_kappas.append(k)
    if anomalous_kappas:
        print(f"  WARNING: anomalous cells (Pfus > {args.anomaly_threshold_pfus} MW): {anomalous_kappas}")

    kappas, h98s = extract_series(grid, "H98")
    _, qs = extract_series(grid, "Q")
    _, pfuss = extract_series(grid, "Pfus_MW")
    _, te0s = extract_series(grid, "Te0_keV")

    # Plot 1: H98 vs kappa (HEADLINE)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_h98_vs_kappa(ax, kappas, h98s, anomalous_kappas)
    fig.tight_layout()
    fig.savefig(out_dir / "h98_vs_kappa.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'h98_vs_kappa.png'}")

    # Plot 2: Q vs kappa
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_q_vs_kappa(ax, kappas, qs, anomalous_kappas)
    fig.tight_layout()
    fig.savefig(out_dir / "q_vs_kappa.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'q_vs_kappa.png'}")

    # Plot 3: Pfus vs kappa
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_pfus_vs_kappa(ax, kappas, pfuss, anomalous_kappas)
    fig.tight_layout()
    fig.savefig(out_dir / "pfus_vs_kappa.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'pfus_vs_kappa.png'}")

    # Plot 4: 4-panel summary
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
    plot_h98_vs_kappa(axes[0, 0], kappas, h98s, anomalous_kappas)
    plot_q_vs_kappa(axes[0, 1], kappas, qs, anomalous_kappas)
    plot_pfus_vs_kappa(axes[1, 0], kappas, pfuss, anomalous_kappas)
    plot_te0_vs_kappa(axes[1, 1], kappas, te0s, anomalous_kappas)
    fig.suptitle("v1.5.0-c2: FPP-NT κ sweep at (δ=-0.10, Ip=12, B=5.5 T)",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "v150_c2_summary.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'v150_c2_summary.png'}")

    # CSV + summary JSON
    rows = write_summary(grid, out_dir / "summary.json", out_dir / "summary.csv")
    print(f"  wrote summary.json + summary.csv ({len(rows)} rows)")

    # Headline
    valid_h98 = [(k, h) for k, h in zip(kappas, h98s) if not np.isnan(h)]
    valid_q = [(k, q) for k, q in zip(kappas, qs) if not np.isnan(q)]
    print(f"\nHeadline:")
    if valid_h98:
        h_max = max(valid_h98, key=lambda x: x[1])
        print(f"  H98 max at kappa={h_max[0]}: H98={h_max[1]:.3f}")
    if valid_q:
        q_max = max(valid_q, key=lambda x: x[1])
        print(f"  Q max at kappa={q_max[0]}: Q={q_max[1]:.3f}")
    print(f"  Anomalous cells excluded: {anomalous_kappas}")


if __name__ == "__main__":
    main()
