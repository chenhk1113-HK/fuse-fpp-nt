#!/usr/bin/env python3
"""Plot v1.5.0-qcap (Ip extension beyond v1.4.0) results as 1D curves.

Reads JSONs in outputs/v150_qcap/*/fuse_result.json (B=5.5T fixed,
Ip ∈ {13, 14, 15} MA) plus the v1.4.0 baseline (Ip=12, B=5.5T) for
continuity, and produces:
  1. q_vs_ip.png             - Q vs Ip (with v1.4.0 anchor at Ip=12)
  2. h98_vs_ip.png           - H98 vs Ip (with v1.4.0 anchor)
  3. pfus_vs_ip.png          - Pfus vs Ip (with v1.4.0 anchor)
  4. v150_qcap_summary.png   - 4-panel summary (Q, H98, Pfus, W_th)

Each panel shows:
  - v1.5.0-qcap points (Ip=13, 14, 15) as solid circles
  - v1.4.0 baseline (Ip=12) as hollow circle for continuity
  - Reference lines: Q=10 (ITER-class), H98=1.0 (PT reference)
  - Best-fit scaling: Q ~ Ip^n where n is fit and reported on plot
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


def load_qcap(scan_dir):
    """Load Ip-extension runs. Returns dict[ip] = result dict (sorted by Ip)."""
    grid = {}
    for p in sorted(Path(scan_dir).glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"i(\d+)_?(\d*)MA_b(\d+)_?(\d*)T", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        ip = float(f"{m.group(1)}.{m.group(2) or '0'}")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[ip] = d
    return grid


def extract_series(grid, field):
    """Build (ip_vals, y_vals) for a field. Skips cells where field is None/NaN."""
    ips = sorted(grid.keys())
    ys = []
    for ip in ips:
        v = grid[ip].get(field)
        if v is None:
            ys.append(np.nan)
        else:
            try:
                ys.append(float(v))
            except (ValueError, TypeError):
                ys.append(np.nan)
    return np.array(ips), np.array(ys)


def plot_q_vs_ip(ax, ips_qcap, qs_qcap, ips_v140, qs_v140):
    """Q vs Ip. Fit power law Q ~ Ip^n. Show n on plot."""
    ax.plot(ips_qcap, qs_qcap, "o-", color="#d62728", lw=2, ms=10, label="v1.5.0-qcap")
    if len(ips_v140):
        ax.plot(ips_v140, qs_v140, "o", color="#d62728", mfc="none", ms=12, mew=2,
                label="v1.4.0 baseline (Ip=12)")
    ax.axhline(10, color="black", ls="--", lw=1, alpha=0.7, label="Q=10 (ITER-class)")
    ax.axhline(5, color="gray", ls=":", lw=1, alpha=0.5, label="Q=5 (pilot min)")
    ax.set_xlabel("Plasma current Ip (MA)")
    ax.set_ylabel("Q (Pfus / Paux)")
    ax.set_title("Fusion gain Q vs Ip (B=5.5 T fixed)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    # Fit power law if we have >= 3 points
    all_ips = list(ips_v140) + list(ips_qcap)
    all_qs = list(qs_v140) + list(qs_qcap)
    valid = [(i, q) for i, q in zip(all_ips, all_qs) if not np.isnan(q)]
    if len(valid) >= 3:
        vi, vq = zip(*valid)
        log_i = np.log(np.array(vi))
        log_q = np.log(np.array(vq))
        n, lnA = np.polyfit(log_i, log_q, 1)
        A = np.exp(lnA)
        i_fit = np.linspace(min(vi) * 0.95, max(vi) * 1.05, 50)
        q_fit = A * i_fit ** n
        ax.plot(i_fit, q_fit, "--", color="#d62728", alpha=0.5, lw=1)
        ax.text(0.97, 0.05, f"Q ≈ {A:.3f} · Ip^{n:.2f}\n(n=2 means Q∝Ip²)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
                bbox=dict(facecolor="white", alpha=0.85, edgecolor="gray"))


def plot_h98_vs_ip(ax, ips_qcap, h98_qcap, ips_v140, h98_v140):
    """H98 vs Ip."""
    ax.plot(ips_qcap, h98_qcap, "o-", color="#1f77b4", lw=2, ms=10, label="v1.5.0-qcap")
    if len(ips_v140):
        ax.plot(ips_v140, h98_v140, "o", color="#1f77b4", mfc="none", ms=12, mew=2,
                label="v1.4.0 baseline (Ip=12)")
    ax.axhline(1.0, color="black", ls="--", lw=1, alpha=0.7, label="H98=1.0 (PT ref)")
    ax.axhline(1.25, color="green", ls=":", lw=1, alpha=0.7, label="H98=1.25 (Slendebroek 2026 target)")
    ax.set_xlabel("Plasma current Ip (MA)")
    ax.set_ylabel("H98 confinement factor")
    ax.set_title("Confinement H98 vs Ip (B=5.5 T fixed)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", fontsize=9)


def plot_pfus_vs_ip(ax, ips_qcap, pfus_qcap, ips_v140, pfus_v140):
    """Pfus vs Ip. Power law fit."""
    ax.plot(ips_qcap, pfus_qcap, "o-", color="#2ca02c", lw=2, ms=10, label="v1.5.0-qcap")
    if len(ips_v140):
        ax.plot(ips_v140, pfus_v140, "o", color="#2ca02c", mfc="none", ms=12, mew=2,
                label="v1.4.0 baseline (Ip=12)")
    ax.set_xlabel("Plasma current Ip (MA)")
    ax.set_ylabel("Pfus (MW)")
    ax.set_title("Fusion power Pfus vs Ip (B=5.5 T fixed)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    all_ips = list(ips_v140) + list(ips_qcap)
    all_p = list(pfus_v140) + list(pfus_qcap)
    valid = [(i, p) for i, p in zip(all_ips, all_p) if not np.isnan(p)]
    if len(valid) >= 3:
        vi, vp = zip(*valid)
        log_i = np.log(np.array(vi))
        log_p = np.log(np.array(vp))
        n, lnA = np.polyfit(log_i, log_p, 1)
        A = np.exp(lnA)
        i_fit = np.linspace(min(vi) * 0.95, max(vi) * 1.05, 50)
        p_fit = A * i_fit ** n
        ax.plot(i_fit, p_fit, "--", color="#2ca02c", alpha=0.5, lw=1)
        ax.text(0.97, 0.05, f"Pfus ≈ {A:.2f} · Ip^{n:.2f}\n(n=2 means Pfus∝Ip²)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
                bbox=dict(facecolor="white", alpha=0.85, edgecolor="gray"))


def plot_wth_vs_ip(ax, ips_qcap, wth_qcap, ips_v140, wth_v140):
    """W_th vs Ip."""
    ax.plot(ips_qcap, wth_qcap, "s-", color="#ff7f0e", lw=2, ms=10, label="v1.5.0-qcap")
    if len(ips_v140):
        ax.plot(ips_v140, wth_v140, "s", color="#ff7f0e", mfc="none", ms=12, mew=2,
                label="v1.4.0 baseline (Ip=12)")
    ax.set_xlabel("Plasma current Ip (MA)")
    ax.set_ylabel("W_th (MJ)")
    ax.set_title("Stored thermal energy W_th vs Ip (B=5.5 T fixed)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)


def write_summary(grid, summary_json, summary_csv):
    """Write summary CSV + JSON to outputs dir."""
    import csv
    rows = []
    for ip in sorted(grid.keys()):
        d = grid[ip]
        rows.append({
            "ip_MA": ip,
            "Q": d.get("Q"),
            "H98": d.get("H98"),
            "Pfus_MW": d.get("Pfus_MW"),
            "W_th_MJ": d.get("W_th_MJ"),
            "Te0_keV": d.get("Te0_keV"),
            "f_GW": d.get("fGW"),
            "divertor_status": d.get("divertor_status"),
            "run_status": d.get("run_status"),
        })
    fieldnames = ["ip_MA", "Q", "H98", "Pfus_MW", "W_th_MJ", "Te0_keV", "f_GW",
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
    ap.add_argument("--scan-dir", required=True, help="WSL scan dir (e.g. /home/lamkuenai/outputs/v150_qcap)")
    ap.add_argument("--v140-baseline", help="v1.4.0 baseline cell dir (Ip=12, B=5.5T)")
    ap.add_argument("--out-dir", required=True, help="Windows out dir (e.g. outputs/v150_qcap_bundle)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load v1.5.0-qcap
    grid = load_qcap(args.scan_dir)
    if not grid:
        print(f"FATAL: no runs found in {args.scan_dir}", file=sys.stderr)
        sys.exit(1)
    print(f"Loaded {len(grid)} qcap runs: Ips = {sorted(grid.keys())}")

    # Load v1.4.0 baseline (Ip=12, B=5.5T) for continuity
    v140_grid = {}
    if args.v140_baseline:
        v140_grid = load_qcap(args.v140_baseline)
        print(f"Loaded v1.4.0 baseline: {len(v140_grid)} cells (typically just Ip=12, B=5.5)")

    # Extract series
    ips_qcap, qs_qcap = extract_series(grid, "Q")
    _, h98_qcap = extract_series(grid, "H98")
    _, pfus_qcap = extract_series(grid, "Pfus_MW")
    _, wth_qcap = extract_series(grid, "W_th_MJ")

    ips_v140, qs_v140 = extract_series(v140_grid, "Q")
    _, h98_v140 = extract_series(v140_grid, "H98")
    _, pfus_v140 = extract_series(v140_grid, "Pfus_MW")
    _, wth_v140 = extract_series(v140_grid, "W_th_MJ")

    # Plot 1: Q vs Ip
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_q_vs_ip(ax, ips_qcap, qs_qcap, ips_v140, qs_v140)
    fig.tight_layout()
    fig.savefig(out_dir / "q_vs_ip.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'q_vs_ip.png'}")

    # Plot 2: H98 vs Ip
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_h98_vs_ip(ax, ips_qcap, h98_qcap, ips_v140, h98_v140)
    fig.tight_layout()
    fig.savefig(out_dir / "h98_vs_ip.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'h98_vs_ip.png'}")

    # Plot 3: Pfus vs Ip
    fig, ax = plt.subplots(figsize=(8, 5.5))
    plot_pfus_vs_ip(ax, ips_qcap, pfus_qcap, ips_v140, pfus_v140)
    fig.tight_layout()
    fig.savefig(out_dir / "pfus_vs_ip.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'pfus_vs_ip.png'}")

    # Plot 4: 4-panel summary
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
    plot_q_vs_ip(axes[0, 0], ips_qcap, qs_qcap, ips_v140, qs_v140)
    plot_h98_vs_ip(axes[0, 1], ips_qcap, h98_qcap, ips_v140, h98_v140)
    plot_pfus_vs_ip(axes[1, 0], ips_qcap, pfus_qcap, ips_v140, pfus_v140)
    plot_wth_vs_ip(axes[1, 1], ips_qcap, wth_qcap, ips_v140, wth_v140)
    fig.suptitle("v1.5.0-qcap: FPP-NT Ip extension at B=5.5 T (v1.4.0 baseline shown)",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "v150_qcap_summary.png", dpi=140)
    plt.close(fig)
    print(f"  wrote {out_dir / 'v150_qcap_summary.png'}")

    # CSV + summary JSON
    rows = write_summary(grid, out_dir / "summary.json", out_dir / "summary.csv")
    print(f"  wrote summary.json + summary.csv ({len(rows)} rows)")

    # Headline
    qs = [r["Q"] for r in rows if r["Q"] is not None]
    h98s = [r["H98"] for r in rows if r["H98"] is not None]
    pfuss = [r["Pfus_MW"] for r in rows if r["Pfus_MW"] is not None]
    print(f"\nHeadline:")
    print(f"  Ip range: {min(r['ip_MA'] for r in rows)} - {max(r['ip_MA'] for r in rows)} MA")
    print(f"  Q range: {min(qs):.3f} - {max(qs):.3f} (delta {max(qs)-min(qs):.3f})")
    print(f"  H98 range: {min(h98s):.3f} - {max(h98s):.3f}")
    print(f"  Pfus range: {min(pfuss):.1f} - {max(pfuss):.1f} MW")


if __name__ == "__main__":
    main()
