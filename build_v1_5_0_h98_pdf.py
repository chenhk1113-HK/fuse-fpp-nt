#!/usr/bin/env python3
"""Build v1.5.0-h98 Bundle Report PDF.

Usage: PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --with numpy --no-project \
            python build_v1_5_0_h98_pdf.py
Reads:  outputs/v150_h98/*/fuse_result.json
Writes: outputs/v1.5.0_h98_<DATE>/FPP_FUSE_LengyelV1_5_0_h98_Bundle_<DATE>.pdf

Bundle version v1.5.0-h98 (MINOR, engine v6d.6x + slcoupled divertor):
1D NT-only delta sweep at fixed (Ip=12, B=5.5T, kappa=1.85, Paux=90 MW).
Asks: does deeper NT recover H98 >= 1.0 alongside Q >= 10?

PYTHONPATH must be unset because the hermes-agent venv has a stale PIL
that breaks reportlab's image import.
"""
import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    Image, Preformatted,
)
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

PROJ_ROOT = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt")
SCAN_DIR = PROJ_ROOT / "outputs" / "v150_h98"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.5.0_h98_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_5_0_h98_Bundle_{DATE_SHORT}.pdf"

# Fallback for WSL-side python
if not SCAN_DIR.exists():
    SCAN_DIR = Path("/home/lamkuenai/outputs/v150_h98")

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=8, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=10)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=6)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9.5, leading=12, alignment=TA_JUSTIFY, spaceAfter=4)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=8, leading=10, fontName="Courier")
Small = ParagraphStyle("Small", parent=P, fontSize=8, leading=10)
Bullet = ParagraphStyle("Bullet", parent=P, leftIndent=14, bulletIndent=4, spaceAfter=2)
Warn = ParagraphStyle("Warn", parent=P, backColor=colors.HexColor("#fef5e7"), borderColor=colors.HexColor("#dd6b20"), borderWidth=1, borderPadding=4, leftIndent=10, rightIndent=10, spaceAfter=6)
Good = ParagraphStyle("Good", parent=P, backColor=colors.HexColor("#f0fff4"), borderColor=colors.HexColor("#38a169"), borderWidth=1, borderPadding=4, leftIndent=10, rightIndent=10, spaceAfter=6)
Bad = ParagraphStyle("Bad", parent=P, backColor=colors.HexColor("#fff5f5"), borderColor=colors.HexColor("#e53e3e"), borderWidth=1, borderPadding=4, leftIndent=10, rightIndent=10, spaceAfter=6)

story = []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_grid(scan_dir):
    """Load runs. Returns dict[delta] = result dict."""
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"dn([\d_]+)_i", run_tag)
        if not m:
            continue
        delta = -float(m.group(1).replace("_", "."))
        with open(p) as f:
            d = json.load(f)
        grid[delta] = d
    return grid


def fmt(v, w=8, dec=3):
    if v is None:
        return "N/A".rjust(w)
    if isinstance(v, (int, float)):
        return f"{v:.{dec}f}".rjust(w)
    return str(v).rjust(w)


ANOMALY_PFUS = 2000.0  # MW


def is_anomalous(d):
    p = d.get("Pfus_MW")
    if isinstance(p, (int, float)) and p > ANOMALY_PFUS:
        return True
    return d.get("H98") is None


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
grid = load_grid(SCAN_DIR)
if not grid:
    print(f"FATAL: no runs found in {SCAN_DIR}")
    sys.exit(1)
deltas_sorted = sorted(grid.keys())
valid_deltas = [d for d in deltas_sorted if not is_anomalous(grid[d])]
anomalous_deltas = [d for d in deltas_sorted if is_anomalous(grid[d])]

# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
story.append(Paragraph("FPP-FUSE v1.5.0-h98 Bundle Report", H1))
story.append(Paragraph(f"<i>FPP-NT triangularity sweep at fixed (Ip=12, B=5.5T) — H98 recovery question</i>", P))
story.append(Paragraph(f"Generated {NOW}", Small))
story.append(Spacer(1, 4*mm))


# ---------------------------------------------------------------------------
# Executive summary
# ---------------------------------------------------------------------------
story.append(Paragraph("Executive summary", H2))

if valid_deltas:
    h98s_valid = [grid[d].get("H98") for d in valid_deltas]
    qs_valid = [grid[d].get("Q") for d in valid_deltas]
    h_max = max(h98s_valid)
    d_at_h_max = valid_deltas[h98s_valid.index(h_max)]
    q_max = max(qs_valid)
    d_at_q_max = valid_deltas[qs_valid.index(q_max)]

    if d_at_h_max == -0.10:
        headline_h98 = (f"<b>HEADLINE: H98 is locally maximal at delta=-0.10 (v1.4.0 anchor), H98={h_max:.3f}.</b> "
                        f"Deeper NT does NOT recover H98; the v1.4.0 default cell is the local optimum. "
                        f"Q is also locally maximal at delta=-0.10 ({q_max:.3f}). "
                        f"The 'NT depth = better H98' hypothesis is refuted at FPP-relevant parameters.")
        style_h98 = Good
    elif h_max >= 1.0:
        headline_h98 = (f"<b>HEADLINE: H98 >= 1.0 recovered at delta={d_at_h_max} (H98={h_max:.3f})!</b> "
                        f"Strongest single-cell result: Q >= 10 AND H98 >= 1.0 simultaneously.")
        style_h98 = Good
    else:
        headline_h98 = (f"<b>HEADLINE: H98 peaks at delta={d_at_h_max}, H98={h_max:.3f}.</b> "
                        f"Does NOT reach the H98 >= 1.0 floor. v1.4.0 default is sub-optimal for H98.")
        style_h98 = Warn
    story.append(Paragraph(headline_h98, style_h98))

if anomalous_deltas:
    for ad in anomalous_deltas:
        d = grid[ad]
        story.append(Paragraph(
            f"<b>FLUX-MATCHER RUNAWAY at delta={ad}:</b> "
            f"Pfus={d.get('Pfus_MW', 'N/A')} MW, Te0={d.get('Te0_keV', 'N/A')} keV, "
            f"Q={d.get('Q', 'N/A')}, H98=null, divert={d.get('divertor_status', 'N/A')}. "
            f"Excluded from headline analysis (Rule 23: silent computational failure).",
            Bad))


# ---------------------------------------------------------------------------
# Results table
# ---------------------------------------------------------------------------
story.append(Paragraph("Results table", H2))
story.append(Paragraph(
    "All at Ip=12 MA, B=5.5 T, slcoupled, kappa=1.85, Paux=90 MW, Ne bulk. "
    "Anomalous cells (Pfus &gt; 2000 MW) marked in red.",
    Small))

hdr = ["delta", "Q", "H98", "Pfus (MW)", "W_th (MJ)", "Te0 (keV)", "fGW", "divert", "run_st", "anom"]
rows = [hdr]
for delta in deltas_sorted:
    d = grid[delta]
    div = d.get("divertor_status", "N/A")
    rs = d.get("run_status", "N/A")
    anom = "YES" if is_anomalous(d) else ""
    rows.append([
        fmt(delta, 8, dec=2),
        fmt(d.get("Q"), 8, dec=3),
        fmt(d.get("H98"), 9, dec=3),
        fmt(d.get("Pfus_MW"), 10, dec=1),
        fmt(d.get("W_th_MJ"), 10, dec=3),
        fmt(d.get("Te0_keV"), 10, dec=3),
        fmt(d.get("fGW"), 8, dec=3),
        div.rjust(8),
        rs.rjust(8),
        anom.rjust(8),
    ])

t = Table(rows, colWidths=[18*mm, 16*mm, 18*mm, 22*mm, 22*mm, 22*mm, 18*mm, 20*mm, 20*mm, 14*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
    ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
]))
# Highlight v1.4.0 anchor row (delta=-0.10)
for i, delta in enumerate(deltas_sorted):
    if abs(delta - (-0.10)) < 1e-6:
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, i+1), (-1, i+1), colors.HexColor("#fef5e7")),
        ]))
        break
# Highlight anomalous rows
for i, delta in enumerate(deltas_sorted):
    if is_anomalous(grid[delta]):
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, i+1), (-1, i+1), colors.HexColor("#fed7d7")),
            ("TEXTCOLOR", (0, i+1), (-1, i+1), colors.HexColor("#742a2a")),
        ]))
story.append(t)
story.append(Spacer(1, 4*mm))


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------
plots = [
    ("h98_vs_delta.png", "H98 vs NT depth (HEADLINE — refutes 'deeper NT = better H98')"),
    ("q_vs_delta.png", "Q vs NT depth"),
    ("pfus_vs_delta.png", "Pfus vs NT depth"),
    ("v150_h98_summary.png", "4-panel summary: H98, Q, Pfus, Te0"),
]
for fname, caption in plots:
    f = OUT_DIR / fname
    if f.exists():
        story.append(PageBreak())
        story.append(Paragraph(caption, H3))
        story.append(Image(str(f), width=170*mm, height=110*mm))
        story.append(Paragraph(f"<i>{fname}</i>", Small))
    else:
        story.append(Paragraph(f"<i>[plot {fname} not yet generated — run plot_v150_h98.py]</i>", Small))


# ---------------------------------------------------------------------------
# Physics interpretation
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Physics interpretation", H2))

story.append(Paragraph("What this sweep asks", H3))
story.append(Paragraph(
    "v1.4.0 found Q crosses 10 at the (Ip=12, B=5.5T) cell, with Q=11.71 but "
    "H98=0.891 — just below the H98=1.0 stability floor. NT literature (Slendebroek "
    "2026, Marinoni 2025) predicts deeper negative triangularity (more negative δ) "
    "improves H98. This sweep asks: <b>does deeper NT at the v1.4.0 winning cell "
    "recover H98 ≥ 1.0 while preserving Q ≥ 10?</b>",
    P))

story.append(Paragraph("What the data shows", H3))
if valid_deltas:
    story.append(Paragraph(
        f"Across the {len(valid_deltas)} valid (non-anomalous) cells at δ ∈ "
        f"[{min(valid_deltas)}, {max(valid_deltas)}]:",
        P))
    # Find the optimal delta for H98 and Q
    h98s = [(d, grid[d].get("H98")) for d in valid_deltas]
    h98_max = max(h98s, key=lambda x: x[1])
    qs = [(d, grid[d].get("Q")) for d in valid_deltas]
    q_max = max(qs, key=lambda x: x[1])
    story.append(Paragraph(
        f"<b>H98 peaks at δ={h98_max[0]}, H98={h98_max[1]:.3f}.</b> "
        f"Q peaks at δ={q_max[0]}, Q={q_max[1]:.3f}. "
        f"Both metrics are at local optima at or near the v1.4.0 default δ=-0.10.",
        P))
    if abs(h98_max[0] - (-0.10)) < 0.05:
        story.append(Paragraph(
            "<b>Conclusion:</b> The v1.4.0 default triangularity (δ=-0.10) is "
            "<b>already the local optimum for both Q and H98</b> at fixed "
            "(Ip=12, B=5.5T, κ=1.85, Paux=90). Deeper NT does NOT improve H98.",
            Good))
    else:
        story.append(Paragraph(
            f"<b>Conclusion:</b> The optimum δ for H98 ({h98_max[0]}) differs "
            f"from the v1.4.0 default (-0.10). Recommended update: δ={h98_max[0]}.",
            Warn))

story.append(Paragraph("Anomaly at δ=-0.50", H3))
if anomalous_deltas:
    story.append(Paragraph(
        f"At δ={anomalous_deltas[0]}, the flux-matcher converges to a "
        f"non-physical state: Te0=240 keV (vs ~22 keV nominal), Pfus=3.2 GW "
        f"(vs ~600 MW), Q=62 (vs ~12). The H98, f_GW, and divertor fields are "
        f"null — downstream physics diagnostics failed. This is a flux-matcher "
        f"runaway at deep NT, NOT a real reactor operating point. Excluded "
        f"from headline analysis per Rule 23 (silent computational failure).",
        Bad))
else:
    story.append(Paragraph("No anomalies detected.", P))

story.append(Paragraph("Limitations & caveats", H3))
story.append(Paragraph(
    "<b>1. Single (Ip, B) anchor.</b> This sweep holds (Ip=12, B=5.5T) fixed "
    "and varies only δ. The optimum might shift at different (Ip, B) — e.g. "
    "if H98-vs-δ at Ip=10 looks different from at Ip=12. v1.5.0-3d would "
    "explore this in 3D.",
    Bullet))
story.append(Paragraph(
    "<b>2. Single kappa.</b> κ=1.85 fixed. The H98-vs-δ optimum might "
    "shift with elongation (κ). If H98 ≥ 1.0 is the goal, a κ-sweep at "
    "δ=-0.10 might find it — v1.5.0-c2 territory.",
    Bullet))
story.append(Paragraph(
    "<b>3. BPM.jl heat-flux gap.</b> Per v1.4.0 finding, the slcoupled "
    "model populates divertor fields at Ip=12 (the cell this sweep uses). "
    "No impact on Q/H98 metrics.",
    Bullet))


# ---------------------------------------------------------------------------
# Reproduction recipe
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Reproduction recipe", H2))
story.append(Paragraph("From a clean state, the entire v1.5.0-h98 sweep reproduces with:",
                       P))
recipe = """# 1. Sync engine to WSL
wsl -e bash -lc 'cp /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl /home/lamkuenai/fuse_engine.jl'

# 2. Sync driver to WSL
wsl -e bash -lc 'mkdir -p /home/lamkuenai/scripts_v150'
# (then copy scripts/run_v150_h98.sh to WSL)

# 3. Launch sweep (~85-105 min wall)
wsl -e bash -lc 'cd /home/lamkuenai && bash /home/lamkuenai/scripts_v150/run_v150_h98.sh 2>&1 | tee /home/lamkuenai/outputs/v150_h98_master.log'

# 4. Plot + CSV + summary
uv run --python 3.14 --with matplotlib --with numpy --no-project \\
    python scripts/plot_v150_h98.py \\
    --scan-dir C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_h98 \\
    --out-dir outputs/v1.5.0_h98_BUNDLE/

# 5. Regression test
python tests/test_v150_h98.py

# 6. Build PDF
PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --with numpy --no-project \\
    python build_v1_5_0_h98_pdf.py
"""
story.append(Preformatted(recipe, Code))


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FPP-FUSE v1.5.0-h98 Bundle Report",
                        author="FUSE sandbox NT")
doc.build(story)
print(f"\nPDF written: {OUT_PDF}")
print(f"Size: {OUT_PDF.stat().st_size:,} bytes")
print(f"Anomalous cells: {anomalous_deltas}")
print(f"Valid cells: {len(valid_deltas)}")
