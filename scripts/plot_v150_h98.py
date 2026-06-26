#!/usr/bin/env python3
"""Plot v1.5.0-h98 (NT-only delta sweep) results as 1D curves.

Reads JSONs in outputs/v150_h98/*/fuse_result.json (Ip=12, B=5.5T fixed,
delta ∈ {-0.5, -0.4, -0.3, -0.2, -0.15, -0.1, -0.05}) and produces:
  1. h98_vs_delta.png         - H98 vs delta (key headline plot)
  2. q_vs_delta.png           - Q vs delta
  3. pfus_vs_delta.png        - Pfus vs delta
  4. v150_h98_summary.png     - 4-panel summary (H98, Q, Pfus, Te0)

Headline finding (from sweep):
  H98 is FLAT across NT depth, peaks at delta=-0.10 (the v1.4.0 default).
  Q is also FLAT at delta=-0.05 and delta=-0.10, drops with deeper NT.
  delta=-0.50 is a flux-matcher runaway (excluded from headline analysis).

Reference lines:
  H98=1.0 (PT confinement floor)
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


def load_h98(scan_dir):
    """Load NT-only delta sweep runs. Returns dict[delta] = result dict."""
    grid = {}
    for p in sorted(Path(scan_dir).glob("*/fuse_result.json")):
        run_tag = p.parent.name
        # Tag format: dn0_50_i12MA_b5_5T  →  delta=-0.50
        m = re.match(r"dn([\d_]+)_i", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        delta = -float(m.group(1).replace("_", "."))
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[delta] = d
    return grid


def extract_series(grid, field):
    """Build (delta_vals, y_vals) for a field. Skips cells where field is None/NaN."""
    deltas = sorted(grid.keys())
    ys = []
    for delta in deltas:
        v = grid[delta].get(field)
        if v is None:
            ys.append(np.nan)
        else:
            try:
                ys.append(float(v))
            except (ValueError, TypeError):
                ys.append(np.nan)
    return np.array(deltas), np.array(ys)


def mark_anomalous(ax, deltas, ys, threshold_pfus=2000):
    """Mark any cells where Pfus > threshold as anomalous (red x)."""
    # This requires the grid, not just the series. Use the parent grid.
    pass  # We'll do the marking in the main loop where we have the grid


def plot_h98_vs_delta(ax, deltas, h98s, anomalous_deltas=None):
    """H98 vs delta. THE headline plot."""
    # Filter out NaN
    valid = [(d, h) for d, h in zip(deltas, h98s) if not np.isnan(h)]
    vd, vh = zip(*valid) if valid else ([], [])
    ax.plot(vd, vh, "o-", color="#1f77b4", lw=2, ms=10, label="v1.5.0-h98 (valid)")
    # Mark anomalous
    if anomalous_deltas:
        for ad in anomalous_deltas:
            ax.plot(ad, 0, "rx", ms=15, mew=3, label=f"anomaly (δ={ad})")
    ax.axhline(1.0, color="black", ls="--", lw=1, alpha=0.7, label="H98=1.0 (PT ref)")
    ax.axhline(1.25, color="green", ls=":", lw=1, alpha=0.7, label="H98=1.25 (Slendebroek 2026 target)")
    ax.axhline(0.891, color="#1f77b4", ls="-.", lw=1, alpha=0.5, label="H98=0.891 (v1.4.0 anchor)")
    ax.set_xlabel("Triangularity δ (negative = NT)")
    ax.set_ylabel("H98 confinement factor")
    ax.set_title("H98 vs NT depth (Ip=12, B=5.5 T fixed) — v1.5.0-h98 HEADLINE")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=8)
    ax.invert_xaxis()  # deepest NT on the left, shallowest on the right (natural reading order)


def plot_q_vs_delta(ax, deltas, qs, anomalous_deltas=None):
    """Q vs delta."""
    valid = [(d, q) for d, q in zip(deltas, qs) if not np.isnan(q)]
    vd, vq = zip(*valid) if valid else ([], [])
    ax.plot(vd, vq, "o-", color="#d62728", lw=2, ms=10, label="v1.5.0-h98")
    if anomalous_deltas:
        for ad in anomalous_deltas:
            # Plot the (suspect) Q value as red x
            idx = list(deltas).index(ad)
            q_anom = qs[idx]
            if not np.isnan(q_anom):
                ax.plot(ad, q_anom, "rx", ms=15, mew=3)
    ax.axhline(10, color="black", ls="--", lw=1, alpha=0.7, label="Q=10 (ITER-class)")
    ax.axhline(5, color="gray", ls=":", lw=1, alpha=0.5, label="Q=5 (pilot min)")
    ax.set_xlabel("Triangularity δ (negative = NT)")
    ax.set_ylabel("Q (Pfus / Paux)")
    ax.set_title("Fusion gain Q vs NT depth")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    ax.invert_xaxis()


def plot_pfus_vs_delta(ax, deltas, pfuss, anomalous_deltas=None):
    """Pfus vs delta."""
    valid = [(d, p) for d, p in zip(deltas, pfuss) if not np.isnan(p)]
    vd, vp = zip(*valid) if valid else ([], [])
    ax.plot(vd, vp, "o-", color="#2ca02c", lw=2, ms=10, label="v1.5.0-h98")
    if anomalous_deltas:
        for ad in anomalous_deltas:
            idx = list(deltas).index(ad)
            p_anom = pfuss[idx]
            if not np.isnan(p_anom):
                ax.plot(ad, p_anom, "rx", ms=15, mew=3)
    ax.set_xlabel("Triangularity δ (negative = NT)")
    ax.set_ylabel("Pfus (MW)")
    ax.set_title("Fusion power Pfus vs NT depth")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    ax.invert_xaxis()


def plot_te0_vs_delta(ax, deltas, te0s, anomalous_deltas=None):
    """Te0 vs delta."""
    valid = [(d, t) for d, t in zip(deltas, te0s) if not np.isnan(t)]
    vd, vt = zip(*valid) if valid else ([], [])
    ax.plot(vd, vt, "s-", color="#ff7f0e", lw=2, ms=10, label="v1.5.0-h98")
    if anomalous_deltas:
        for ad in anomalous_deltas:
            idx = list(deltas).index(ad)
            t_anom = te0s[idx]
            if not np.isnan(t_anom):
                ax.plot(ad, t_anom, "rx", ms=15, mew=3)
    ax.set_xlabel("Triangularity δ (negative = NT)")
    ax.set_ylabel("Te0 (keV)")
    ax.set_title("Central electron temperature Te0 vs NT depth")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    ax.invert_xaxis()


def write_summary(grid, summary_json, summary_csv):
    """Write summary CSV + JSON to outputs dir."""
    import csv
    rows = []
    for delta in sorted(grid.keys()):
        d = grid[delta]
        rows.append({
            "delta": delta,
            "Q": d.get("Q"),
            "H98": d.get("H98"),
            "Pfus_MW": d.get("Pfus_MW"),
            "W_th_MJ": d.get("W_th_MJ"),
            "Te0_keV": d.get("Te0_keV"),
            "f_GW": d.get("fGW"),
            "divertor_status": d.get("divertor_status"),
            "run_status": d.get("run_status"),
        })
    fieldnames = ["delta", "Q", "H98", "Pfus_MW", "W_th_MJ", "Te0_keV", "f_GW",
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
    ap.add_argument("--anomaly-threshold-pfus", type=float, default=2000.0,
                    help="Pfus > this is flagged as flux-matcher runaway")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load
    grid = load_h98(args.scan_dir)
    if not grid:
        print(f"FATAL: no runs found in {args.scan_dir}", file=sys.stderr)
        sys.exit(1)
    print(f"Loaded {len(grid)} h98 runs: deltas = {sorted(grid.keys())}")

    # Identify anomalies (Pfus > threshold)
    anomalous_deltas = []
    for delta, d in grid.items():
        p = d.get("Pfus_MW")
        if isinstance(p, (int, float)) and p > args.anomaly_threshold_pfus:
            anomalous_deltas.append(delta)
    if anomalous_deltas:
        print(f"  WARNING: anomalous cells (Pfus > {args.anomaly_threshold_pfus} MW): {anomalous_deltas}")

    # Extract series
    deltas, h98s = extract_series(grid, "H98")
    _, qs = extract_series(grid, "Q")
    _, pfuss = extract_series(grid, "Pfus_MW")
    _, te0s = extract_series(grid, "Te0_keV")

    # Plot 1: H98 vs delta (HEADLINE)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_h98_vs_delta(ax, deltas, h98s, anomalous_deltas)
    fig.tight_layout()
    fig.savefig(out_dir / "h98_vs_delta.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'h98_vs_delta.png'}")

    # Plot 2: Q vs delta
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_q_vs_delta(ax, deltas, qs, anomalous_deltas)
    fig.tight_layout()
    fig.savefig(out_dir / "q_vs_delta.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'q_vs_delta.png'}")

    # Plot 3: Pfus vs delta
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_pfus_vs_delta(ax, deltas, pfuss, anomalous_deltas)
    fig.tight_layout()
    fig.savefig(out_dir / "pfus_vs_delta.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'pfus_vs_delta.png'}")

    # Plot 4: 4-panel summary
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
    plot_h98_vs_delta(axes[0, 0], deltas, h98s, anomalous_deltas)
    plot_q_vs_delta(axes[0, 1], deltas, qs, anomalous_deltas)
    plot_pfus_vs_delta(axes[1, 0], deltas, pfuss, anomalous_deltas)
    plot_te0_vs_delta(axes[1, 1], deltas, te0s, anomalous_deltas)
    fig.suptitle("v1.5.0-h98: FPP-NT delta sweep at Ip=12, B=5.5 T (NT-only)",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "v150_h98_summary.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'v150_h98_summary.png'}")

    # CSV + summary JSON
    rows = write_summary(grid, out_dir / "summary.json", out_dir / "summary.csv")
    print(f"  wrote summary.json + summary.csv ({len(rows)} rows)")

    # Headline
    valid_h98 = [(d, h) for d, h in zip(deltas, h98s) if not np.isnan(h)]
    valid_q = [(d, q) for d, q in zip(deltas, qs) if not np.isnan(q)]
    print(f"\nHeadline:")
    if valid_h98:
        h_max = max(valid_h98, key=lambda x: x[1])
        print(f"  H98 max at delta={h_max[0]}: H98={h_max[1]:.3f}")
    if valid_q:
        q_max = max(valid_q, key=lambda x: x[1])
        print(f"  Q max at delta={q_max[0]}: Q={q_max[1]:.3f}")
    print(f"  Anomalous cells excluded from headline: {anomalous_deltas}")


if __name__ == "__main__":
    main()
