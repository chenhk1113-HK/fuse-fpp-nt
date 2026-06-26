#!/usr/bin/env python3
"""Plot v1.4.0 Design Matrix (Ip × B) results as 4 heatmaps.

Reads JSONs in outputs/v140_design_matrix/*/fuse_result.json and produces:
  1. q_heatmap.png         - Q (fusion gain) over Ip × B
  2. h98_heatmap.png       - H98 confinement factor over Ip × B
  3. pfus_heatmap.png      - Pfus (MW) over Ip × B
  4. design_matrix_summary.png - 4-panel summary (Q, H98, Pfus, W_th)

Each heatmap shows:
  - The 3×3 grid of (Ip, B) values with cell value labeled
  - Reference lines: Q=5 (FPP-NT pilot minimum), Q=10 (ITER-class),
                      H98=1.0 (PT reference), H98=1.25 (Slendebroek 2026 target)

The "heat-load" column is intentionally absent — for slcoupled divertor the
q_perp_peak_MWm2 is null across all 9 cells. See PRs/Issue_BPM_slcoupled_heat_flux_fields.md.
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


def load_design_matrix(scan_dir):
    """Load all 9 (Ip × B) runs. Returns dict[ip][b] = result dict."""
    grid = {}
    for p in sorted(Path(scan_dir).glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"i(\d+)_?(\d*)MA_b(\d+)_?(\d*)T", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        ip = float(f"{m.group(1)}.{m.group(2) or '0'}")
        b0 = float(f"{m.group(3)}.{m.group(4) or '0'}")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if ip not in grid:
            grid[ip] = {}
        grid[ip][b0] = d
    return grid


def grid_arrays(grid, field):
    """Build aligned 1-D arrays (ip_vals, b_vals, matrix) for a field."""
    ip_vals = sorted(grid.keys())
    b_vals = sorted(set(b for row in grid.values() for b in row.keys()))
    matrix = np.full((len(ip_vals), len(b_vals)), np.nan)
    for i, ip in enumerate(ip_vals):
        for j, b in enumerate(b_vals):
            if b in grid[ip] and grid[ip][b].get(field) is not None:
                try:
                    matrix[i, j] = float(grid[ip][b][field])
                except (ValueError, TypeError):
                    pass
    return ip_vals, b_vals, matrix


def annotate_heatmap(ax, matrix, ip_vals, b_vals, fmt="{:.2f}", fontsize=11):
    for i in range(len(ip_vals)):
        for j in range(len(b_vals)):
            v = matrix[i, j]
            if not np.isnan(v):
                color = "white" if abs(v) > (np.nanmax(np.abs(matrix)) * 0.6) else "black"
                ax.text(j, i, fmt.format(v), ha="center", va="center",
                        color=color, fontsize=fontsize, fontweight="bold")


def plot_heatmap(grid, field, out_path, title, cmap, vmin=None, vmax=None,
                 fmt="{:.2f}", ref_lines=None):
    ip_vals, b_vals, matrix = grid_arrays(grid, field)
    if np.all(np.isnan(matrix)):
        print(f"WARN: {field} is all-NaN, skipping {out_path}", file=sys.stderr)
        return False
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(matrix, cmap=cmap, aspect="auto", vmin=vmin, vmax=vmax)
    ax.set_xticks(range(len(b_vals)))
    ax.set_xticklabels([f"{b:.1f}" for b in b_vals])
    ax.set_yticks(range(len(ip_vals)))
    ax.set_yticklabels([f"{ip:.0f}" for ip in ip_vals])
    ax.set_xlabel("Toroidal field B0 (T)", fontsize=12)
    ax.set_ylabel("Plasma current Ip (MA)", fontsize=12)
    ax.set_title(title, fontsize=11)
    annotate_heatmap(ax, matrix, ip_vals, b_vals, fmt=fmt)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    if ref_lines:
        for v, label, color in ref_lines:
            ax.axhline(y=v - 0.5, color=color, linestyle="--", linewidth=1, alpha=0.5) if False else None
            # We don't have a clean way to draw reference lines on imshow
            # without coordinate transforms; just add a text annotation
            ax.text(0.02, 0.98, f"Reference: {', '.join(f'{l}={val}' for val, l, _ in ref_lines)}",
                    transform=ax.transAxes, fontsize=9, verticalalignment="top",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.7))
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  wrote {out_path}")
    return True


def plot_summary(grid, out_path):
    """4-panel summary: Q, H98, Pfus, W_th."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fields = [
        ("Q",            "Q (fusion gain)",         "viridis", "{:.2f}",  [(5.0, "Q=5 (FPP pilot min)", "red"), (10.0, "Q=10 (ITER-class)", "darkred")]),
        ("H98",          "H98 confinement factor",  "plasma",   "{:.3f}",  [(1.0, "H98=1.0 (PT ref)", "gray"), (1.25, "H98=1.25 (Slendebroek 2026)", "red")]),
        ("Pfus_MW",      "Pfus (MW)",               "magma",    "{:.0f}",  None),
        ("W_th_MJ",      "W_th (MJ)",               "cividis",  "{:.0f}",  None),
    ]
    for ax, (field, title, cmap, fmt, refs) in zip(axes.flat, fields):
        ip_vals, b_vals, matrix = grid_arrays(grid, field)
        if np.all(np.isnan(matrix)):
            ax.text(0.5, 0.5, f"{field}: all NaN", ha="center", va="center", transform=ax.transAxes)
            ax.set_title(title)
            continue
        im = ax.imshow(matrix, cmap=cmap, aspect="auto")
        ax.set_xticks(range(len(b_vals)))
        ax.set_xticklabels([f"{b:.1f}" for b in b_vals])
        ax.set_yticks(range(len(ip_vals)))
        ax.set_yticklabels([f"{ip:.0f}" for ip in ip_vals])
        ax.set_xlabel("B0 (T)")
        ax.set_ylabel("Ip (MA)")
        ax.set_title(title)
        annotate_heatmap(ax, matrix, ip_vals, b_vals, fmt=fmt)
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle("v1.4.0 Design Matrix — FPP-NT, slcoupled, NT δ=-0.1, Paux=90MW, κ=1.85, Ne bulk\n3×3 sweep: Ip × B, ~9-12 min/run, ~90-110 min wall", fontsize=12)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  wrote {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir", help="Path to v140_design_matrix/ output dir")
    ap.add_argument("--out-dir", default=None, help="Output dir (default: same as scan_dir)")
    args = ap.parse_args()

    scan_dir = Path(args.scan_dir)
    out_dir = Path(args.out_dir) if args.out_dir else scan_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading v1.4.0 design matrix from {scan_dir}...")
    grid = load_design_matrix(scan_dir)
    n_runs = sum(len(row) for row in grid.values())
    print(f"  loaded {n_runs} runs across {len(grid)} Ip values")
    if n_runs != 9:
        print(f"  WARNING: expected 9 runs (3 Ip × 3 B), got {n_runs}")

    print("\nGenerating heatmaps...")
    plot_heatmap(grid, "Q",            out_dir / "q_heatmap.png",
                 "Q (fusion gain) — FPP-NT Ip × B sweep", "viridis",
                 fmt="{:.2f}",
                 ref_lines=[(5.0, "Q=5 (FPP pilot min)", "red"),
                            (10.0, "Q=10 (ITER-class)", "darkred")])
    plot_heatmap(grid, "H98",          out_dir / "h98_heatmap.png",
                 "H98 confinement factor — FPP-NT Ip × B sweep", "plasma",
                 fmt="{:.3f}",
                 ref_lines=[(1.0, "H98=1.0 (PT ref)", "gray"),
                            (1.25, "H98=1.25 (Slendebroek 2026 target)", "red")])
    plot_heatmap(grid, "Pfus_MW",      out_dir / "pfus_heatmap.png",
                 "Pfus (MW) — FPP-NT Ip × B sweep", "magma", fmt="{:.0f}")
    plot_heatmap(grid, "W_th_MJ",      out_dir / "wth_heatmap.png",
                 "W_th (MJ) — FPP-NT Ip × B sweep", "cividis", fmt="{:.0f}")

    print("\nGenerating 4-panel summary...")
    plot_summary(grid, out_dir / "design_matrix_summary.png")

    # Also dump a CSV
    csv_path = out_dir / "v140_design_matrix.csv"
    with open(csv_path, "w") as f:
        ip_vals = sorted(grid.keys())
        b_vals = sorted(set(b for row in grid.values() for b in row.keys()))
        f.write("Ip_MA,B0_T,Q,H98,W_th_MJ,Te0_keV,Ti0_keV,fGW,ne0,Pfus_MW,tau_e_efl_s,divertor_status,run_status,engine_tag,commit_sha,run_id,run_timestamp\n")
        for ip in ip_vals:
            for b in b_vals:
                d = grid[ip].get(b, {})
                row = [
                    f"{ip:.1f}", f"{b:.1f}",
                    f"{d.get('Q') or ''}", f"{d.get('H98') or ''}",
                    f"{d.get('W_th_MJ') or ''}", f"{d.get('Te0_keV') or ''}",
                    f"{d.get('Ti0_keV') or ''}", f"{d.get('fGW') or ''}",
                    f"{d.get('ne0') or ''}", f"{d.get('Pfus_MW') or ''}",
                    f"{d.get('tau_e_efl_s') or ''}",
                    d.get('divertor_status') or '', d.get('run_status') or '',
                    d.get('engine_tag') or '', d.get('commit_sha') or '',
                    d.get('run_id') or '', d.get('run_timestamp') or '',
                ]
                f.write(",".join(row) + "\n")
    print(f"  wrote {csv_path}")

    # Summary JSON
    summary = {
        "n_runs": n_runs,
        "ip_values": sorted(grid.keys()),
        "b_values": sorted(set(b for row in grid.values() for b in row.keys())),
        "q_range": [None, None],
        "h98_range": [None, None],
    }
    q_min, q_max = float('inf'), float('-inf')
    h98_min, h98_max = float('inf'), float('-inf')
    for ip_row in grid.values():
        for d in ip_row.values():
            q = d.get("Q")
            h98 = d.get("H98")
            if q is not None:
                q_min, q_max = min(q_min, q), max(q_max, q)
            if h98 is not None:
                h98_min, h98_max = min(h98_min, h98), max(h98_max, h98)
    if q_min != float('inf'):
        summary["q_range"] = [q_min, q_max]
    if h98_min != float('inf'):
        summary["h98_range"] = [h98_min, h98_max]
    summary["q_crosses_5"] = q_max >= 5.0
    summary["q_crosses_10"] = q_max >= 10.0
    summary["h98_reaches_1_25"] = h98_max >= 1.25
    summary_path = out_dir / "v140_design_matrix_summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"  wrote {summary_path}")
    print(f"\n=== Summary ===")
    print(f"  Q range: {summary['q_range'][0]:.3f} -> {summary['q_range'][1]:.3f}")
    print(f"  H98 range: {summary['h98_range'][0]:.4f} -> {summary['h98_range'][1]:.4f}")
    print(f"  Q crosses 5: {summary['q_crosses_5']}")
    print(f"  Q crosses 10: {summary['q_crosses_10']}")
    print(f"  H98 reaches 1.25: {summary['h98_reaches_1_25']}")


if __name__ == "__main__":
    main()
