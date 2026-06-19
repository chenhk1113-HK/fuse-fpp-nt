#!/usr/bin/env python3
"""Plot Q vs Paux for the v1.3.0 Q-threshold sweep.

Reads outputs/q_threshold_scan/paux_*MW/ne0_v6d6o_clirefactor_result.json
and produces 4 plots:
  - q_vs_paux.png            (Q vs Paux, with Q=5 and Q=10 reference lines)
  - h98_vs_paux.png          (H98 vs Paux, sanity check)
  - pfus_vs_paux.png         (Pfus vs Paux)
  - q_threshold_summary.png  (4-panel summary)

Usage: python scripts/plot_q_threshold_scan.py outputs/q_threshold_scan/ \\
            --out-dir outputs/q_threshold_scan/
"""
import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_runs(scan_dir: Path):
    """Load all per-run result JSONs from a scan directory.

    Returns list of (paux_MW, result_dict) tuples sorted by Paux ascending.
    """
    runs = []
    for f in sorted(scan_dir.glob("paux_*MW/ne0_v6d6o_clirefactor_result.json")):
        m = re.search(r"paux_(\d+)MW", str(f))
        if not m:
            continue
        paux = int(m.group(1))
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            runs.append((paux, d))
        except Exception as e:
            print(f"WARN: failed to read {f}: {e}", file=sys.stderr)
    runs.sort(key=lambda x: x[0])
    return runs


def extract_metric(d, key, default=None):
    v = d.get(key)
    if v is None:
        return default
    try:
        f = float(v)
        if f != f:  # NaN
            return default
        return f
    except (ValueError, TypeError):
        return default


def plot_q_vs_paux(runs, out_path):
    pauxs = [r[0] for r in runs]
    qs = [extract_metric(d, "Q") for _, d in runs]
    p_abs = [extract_metric(d, "Paux_absorbed_MW") for _, d in runs]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(pauxs, qs, "o-", color="#c53030", linewidth=2, markersize=8,
            label="Q (FUSE)", zorder=3)

    # Reference lines
    ax.axhline(5, color="#3182ce", linestyle="--", linewidth=1, alpha=0.7,
               label="Q=5 (FPP-NT pilot min)")
    ax.axhline(10, color="#dd6b20", linestyle="--", linewidth=1, alpha=0.7,
               label="Q=10 (ITER-class target)")

    # Mark successful Q>10 crossing
    crossing = next(((pauxs[i], qs[i]) for i, q in enumerate(qs) if q and q >= 10), None)
    if crossing:
        ax.annotate(f"Q=10 crossed\nat Paux={crossing[0]:.0f} MW",
                    xy=crossing, xytext=(crossing[0], crossing[1] + 1),
                    fontsize=9, ha="center",
                    arrowprops=dict(arrowstyle="->", color="#dd6b20"))

    # If Q plateaus, annotate
    plateau = qs and all(q is not None and abs(q - qs[0]) < 0.5 for q in qs[1:]) if len(qs) > 3 else False
    if plateau and qs and qs[0] and qs[0] < 6:
        ax.text(0.5, 0.05,
                f"Q plateau ≈ {qs[0]:.2f} — FPP-NT confinement-limited at B=5.5T",
                transform=ax.transAxes, ha="center", fontsize=9,
                bbox=dict(boxstyle="round", facecolor="#fef5e7",
                          edgecolor="#dd6b20", alpha=0.9))

    ax.set_xlabel("P_aux commanded (MW)")
    ax.set_ylabel("Q = P_fus / P_aux_absorbed")
    ax.set_title("v1.3.0 FPP-NT Q-Threshold Sweep at B=5.5T (slcoupled divertor)")
    ax.set_xlim(0, max(pauxs) * 1.05)
    ax.set_ylim(0, max([q for q in qs if q] + [11]) * 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
    print(f"Wrote: {out_path}")


def plot_h98_vs_paux(runs, out_path):
    pauxs = [r[0] for r in runs]
    h98s = [extract_metric(d, "H98") for _, d in runs]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(pauxs, h98s, "s-", color="#2b6cb0", linewidth=2, markersize=8,
            label="H98 (FUSE)", zorder=3)
    ax.axhline(1.0, color="grey", linestyle=":", linewidth=1, alpha=0.5,
               label="H98=1.0 (no confinement enhancement)")
    ax.axhline(1.25, color="#38a169", linestyle="--", linewidth=1, alpha=0.7,
               label="H98=1.25 (Slendebroek 2026 NT target)")

    # Mean line
    valid_h98s = [h for h in h98s if h]
    if valid_h98s:
        mean_h98 = sum(valid_h98s) / len(valid_h98s)
        ax.axhline(mean_h98, color="#c53030", linestyle=":", linewidth=1, alpha=0.7,
                   label=f"Mean H98 = {mean_h98:.4f}")

    ax.set_xlabel("P_aux commanded (MW)")
    ax.set_ylabel("H98 (confinement enhancement)")
    ax.set_title("H98 vs P_aux — Sanity Check (should be flat if confinement-limited)")
    ax.set_xlim(0, max(pauxs) * 1.05)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
    print(f"Wrote: {out_path}")


def plot_pfus_vs_paux(runs, out_path):
    pauxs = [r[0] for r in runs]
    pfuss = [extract_metric(d, "Pfus_MW") for _, d in runs]
    p_abs = [extract_metric(d, "Paux_absorbed_MW") for _, d in runs]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(pauxs, pfuss, "o-", color="#38a169", linewidth=2, markersize=8,
            label="P_fus (MW)", zorder=3)
    ax.plot(pauxs, p_abs, "s--", color="#dd6b20", linewidth=2, markersize=7,
            label="P_aux absorbed (MW)", zorder=3)

    ax.set_xlabel("P_aux commanded (MW)")
    ax.set_ylabel("Power (MW)")
    ax.set_title("P_fus and P_aux_absorbed vs P_aux commanded")
    ax.set_xlim(0, max(pauxs) * 1.05)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
    print(f"Wrote: {out_path}")


def plot_summary(runs, out_path):
    """4-panel summary: H98, Q, W_th, Pfus vs Paux."""
    pauxs = [r[0] for r in runs]
    h98s = [extract_metric(d, "H98") for _, d in runs]
    qs = [extract_metric(d, "Q") for _, d in runs]
    wths = [extract_metric(d, "W_th_MJ") for _, d in runs]
    pfuss = [extract_metric(d, "Pfus_MW") for _, d in runs]
    te0s = [extract_metric(d, "Te0_keV") for _, d in runs]
    fgws = [extract_metric(d, "fGW") for _, d in runs]

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))

    # Panel 1: Q vs Paux
    ax = axes[0, 0]
    ax.plot(pauxs, qs, "o-", color="#c53030", linewidth=2, markersize=7)
    ax.axhline(5, color="#3182ce", linestyle="--", linewidth=1, alpha=0.7, label="Q=5")
    ax.axhline(10, color="#dd6b20", linestyle="--", linewidth=1, alpha=0.7, label="Q=10")
    ax.set_xlabel("P_aux (MW)")
    ax.set_ylabel("Q")
    ax.set_title("Fusion Gain Q vs P_aux")
    ax.grid(True, alpha=0.3)
    ax.legend()

    # Panel 2: H98 vs Paux
    ax = axes[0, 1]
    ax.plot(pauxs, h98s, "s-", color="#2b6cb0", linewidth=2, markersize=7)
    ax.axhline(1.0, color="grey", linestyle=":", linewidth=1, alpha=0.5)
    ax.axhline(1.25, color="#38a169", linestyle="--", linewidth=1, alpha=0.7, label="H98=1.25")
    ax.set_xlabel("P_aux (MW)")
    ax.set_ylabel("H98")
    ax.set_title("Confinement H98 vs P_aux (should be flat)")
    ax.grid(True, alpha=0.3)
    ax.legend()

    # Panel 3: W_th vs Paux
    ax = axes[1, 0]
    ax.plot(pauxs, wths, "^-", color="#805ad5", linewidth=2, markersize=7)
    ax.set_xlabel("P_aux (MW)")
    ax.set_ylabel("W_th (MJ)")
    ax.set_title("Thermal Stored Energy vs P_aux")
    ax.grid(True, alpha=0.3)

    # Panel 4: f_GW vs Paux
    ax = axes[1, 1]
    ax.plot(pauxs, fgws, "d-", color="#dd6b20", linewidth=2, markersize=7)
    ax.axhline(1.0, color="grey", linestyle=":", linewidth=1, alpha=0.5, label="f_GW=1.0 (Greenwald limit)")
    ax.set_xlabel("P_aux (MW)")
    ax.set_ylabel("f_GW (Greenwald fraction)")
    ax.set_title("Density Limit f_GW vs P_aux")
    ax.grid(True, alpha=0.3)
    ax.legend()

    fig.suptitle("v1.3.0 FPP-NT Q-Threshold Sweep Summary (B=5.5T, slcoupled)", fontsize=14, y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Plot Q-threshold scan results")
    parser.add_argument("scan_dir", type=Path, help="Directory with paux_*MW subdirs")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="Output directory for plots (default: scan_dir)")
    args = parser.parse_args()

    if not args.scan_dir.is_dir():
        print(f"ERROR: scan directory does not exist: {args.scan_dir}", file=sys.stderr)
        return 1

    out_dir = args.out_dir or args.scan_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    runs = load_runs(args.scan_dir)
    if not runs:
        print(f"ERROR: no runs found in {args.scan_dir}", file=sys.stderr)
        return 1

    print(f"Loaded {len(runs)} runs from {args.scan_dir}")
    print(f"  Paux range: {runs[0][0]} MW to {runs[-1][0]} MW")

    plot_q_vs_paux(runs, out_dir / "q_vs_paux.png")
    plot_h98_vs_paux(runs, out_dir / "h98_vs_paux.png")
    plot_pfus_vs_paux(runs, out_dir / "pfus_vs_paux.png")
    plot_summary(runs, out_dir / "q_threshold_summary.png")

    return 0


if __name__ == "__main__":
    sys.exit(main())
