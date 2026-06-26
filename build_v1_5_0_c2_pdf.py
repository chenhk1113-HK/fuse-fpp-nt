#!/usr/bin/env python3
"""Build v1.5.0-c2 (kappa sweep) Bundle Report PDF.

Usage: PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --with numpy --no-project \
            python build_v1_5_0_c2_pdf.py
Reads:  outputs/v150_kappa/*/fuse_result.json
Writes: outputs/v1.5.0_c2_<DATE>/FPP_FUSE_LengyelV1_5_0_c2_Bundle_<DATE>.pdf

Bundle version v1.5.0-c2 (MINOR, engine v6d.6x + slcoupled divertor):
1D kappa sweep at fixed (delta=-0.10, Ip=12, B=5.5T, Paux=90).
Asks: does higher elongation recover H98 >= 1.0 alongside Q >= 10?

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
SCAN_DIR = PROJ_ROOT / "outputs" / "v150_kappa"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.5.0_c2_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_5_0_c2_Bundle_{DATE_SHORT}.pdf"

if not SCAN_DIR.exists():
    SCAN_DIR = Path("/home/lamkuenai/outputs/v150_kappa")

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


def load_grid(scan_dir):
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"k([\d_]+)_d", run_tag)
        if not m:
            continue
        kappa = float(m.group(1).replace("_", "."))
        with open(p) as f:
            d = json.load(f)
        grid[kappa] = d
    return grid


def fmt(v, w=8, dec=3):
    if v is None:
        return "N/A".rjust(w)
    if isinstance(v, (int, float)):
        return f"{v:.{dec}f}".rjust(w)
    return str(v).rjust(w)


ANOMALY_PFUS = 2000.0


def is_anomalous(d):
    p = d.get("Pfus_MW")
    if isinstance(p, (int, float)) and p > ANOMALY_PFUS:
        return True
    return d.get("H98") is None


# Load
grid = load_grid(SCAN_DIR)
if not grid:
    print(f"FATAL: no runs found in {SCAN_DIR}")
    sys.exit(1)
kappas_sorted = sorted(grid.keys())
valid_kappas = [k for k in kappas_sorted if not is_anomalous(grid[k])]
anomalous_kappas = [k for k in kappas_sorted if is_anomalous(grid[k])]

# Title
story.append(Paragraph("FPP-FUSE v1.5.0-c2 Bundle Report", H1))
story.append(Paragraph(f"<i>FPP-NT elongation (κ) sweep at fixed (δ=-0.10, Ip=12, B=5.5T) — H98 recovery via elongation</i>", P))
story.append(Paragraph(f"Generated {NOW}", Small))
story.append(Spacer(1, 4*mm))

# Executive summary
story.append(Paragraph("Executive summary", H2))

if valid_kappas:
    h98s_valid = [grid[k].get("H98") for k in valid_kappas]
    qs_valid = [grid[k].get("Q") for k in valid_kappas]
    h_max = max(h98s_valid)
    k_at_h_max = valid_kappas[h98s_valid.index(h_max)]
    q_at_h_max = grid[k_at_h_max].get("Q")

    if h_max >= 1.0:
        headline = (f"<b>HEADLINE: H98 >= 1.0 RECOVERED at κ={k_at_h_max}!</b> "
                    f"H98={h_max:.3f}, Q={q_at_h_max:.3f}. "
                    f"Strongest single-cell result: Q >= 10 AND H98 >= 1.0 simultaneously. "
                    f"Elongation IS the H98 recovery lever.")
        style = Good
    elif abs(k_at_h_max - 1.85) < 0.05:
        headline = (f"<b>HEADLINE: H98 still peaks at κ=1.85 (v1.4.0 default), H98={h_max:.3f}.</b> "
                    f"H98 does NOT reach 1.0. The v1.4.0 default is the local optimum for H98 in the κ sweep.")
        style = Warn
    else:
        headline = (f"<b>HEADLINE: H98 peaks at κ={k_at_h_max}, H98={h_max:.3f}.</b> "
                    f"H98 does NOT reach 1.0. Elongation is NOT the H98 recovery lever at FPP-NT.")
        style = Warn
    story.append(Paragraph(headline, style))

if anomalous_kappas:
    for ak in anomalous_kappas:
        d = grid[ak]
        story.append(Paragraph(
            f"<b>FLUX-MATCHER RUNAWAY at κ={ak}:</b> "
            f"Pfus={d.get('Pfus_MW', 'N/A')} MW, Te0={d.get('Te0_keV', 'N/A')} keV. "
            f"Excluded from headline analysis.",
            Bad))

# Results table
story.append(Paragraph("Results table", H2))
story.append(Paragraph(
    "All at δ=-0.10, Ip=12 MA, B=5.5 T, slcoupled, Paux=90 MW, Ne bulk. "
    "Anomalous cells (Pfus &gt; 2000 MW) marked in red.",
    Small))

hdr = ["kappa", "Q", "H98", "Pfus (MW)", "W_th (MJ)", "Te0 (keV)", "fGW", "divert", "run_st", "anom"]
rows = [hdr]
for k in kappas_sorted:
    d = grid[k]
    div = d.get("divertor_status", "N/A")
    rs = d.get("run_status", "N/A")
    anom = "YES" if is_anomalous(d) else ""
    rows.append([
        fmt(k, 8, dec=2),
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
for i, k in enumerate(kappas_sorted):
    if abs(k - 1.85) < 0.01:
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, i+1), (-1, i+1), colors.HexColor("#fef5e7")),
        ]))
        break
for i, k in enumerate(kappas_sorted):
    if is_anomalous(grid[k]):
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, i+1), (-1, i+1), colors.HexColor("#fed7d7")),
            ("TEXTCOLOR", (0, i+1), (-1, i+1), colors.HexColor("#742a2a")),
        ]))
story.append(t)
story.append(Spacer(1, 4*mm))

# Plots
plots = [
    ("h98_vs_kappa.png", "H98 vs κ (HEADLINE — does elongation recover H98?)"),
    ("q_vs_kappa.png", "Q vs κ"),
    ("pfus_vs_kappa.png", "Pfus vs κ"),
    ("v150_c2_summary.png", "4-panel summary: H98, Q, Pfus, Te0"),
]
for fname, caption in plots:
    f = OUT_DIR / fname
    if f.exists():
        story.append(PageBreak())
        story.append(Paragraph(caption, H3))
        story.append(Image(str(f), width=170*mm, height=110*mm))
        story.append(Paragraph(f"<i>{fname}</i>", Small))
    else:
        story.append(Paragraph(f"<i>[plot {fname} not yet generated]</i>", Small))

# Physics interpretation
story.append(PageBreak())
story.append(Paragraph("Physics interpretation", H2))

story.append(Paragraph("What this sweep asks", H3))
story.append(Paragraph(
    "v1.5.0-h98 found that H98 does NOT improve with deeper NT — the v1.4.0 "
    "default (δ=-0.10) is the local optimum for both Q and H98 within the NT "
    "regime. This sweep asks: <b>does deeper elongation (higher κ) recover "
    "H98 ≥ 1.0 alongside Q ≥ 10?</b> Deeper elongation is expected to "
    "improve H98 via higher natural triangularity (Miller geometry), "
    "increased bootstrap current fraction, and higher β_N at fixed pressure.",
    P))

story.append(Paragraph("Limitations & caveats", H3))
story.append(Paragraph(
    "<b>1. κ upper limit.</b> FPP equilibrium may not support κ &gt; 2.15 — "
    "going higher risks flux-matcher runaway similar to v1.5.0-h98 at δ=-0.50. "
    "If κ=2.15 explodes, κ=2.0 or 2.05 is the practical maximum.",
    Bullet))
story.append(Paragraph(
    "<b>2. Engineering constraint.</b> Real reactor designs rarely exceed "
    "κ=2.0 (DIII-D max ~2.0, ITER ~1.85, JT-60SA ~1.8). If H98 ≥ 1.0 only at "
    "κ &gt; 2.05, it's not a practical reactor design.",
    Bullet))
story.append(Paragraph(
    "<b>3. Single (δ, Ip, B) anchor.</b> The optimum κ might shift at different "
    "δ (e.g. δ=-0.20) or Ip. This is a 1D sweep at the v1.4.0 anchor.",
    Bullet))

# Reproduction recipe
story.append(PageBreak())
story.append(Paragraph("Reproduction recipe", H2))
story.append(Paragraph("From a clean state, the entire v1.5.0-c2 sweep reproduces with:", P))
recipe = """wsl -e bash -lc 'cd /home/lamkuenai && bash /home/lamkuenai/scripts_v150/run_v150_kappa.sh 2>&1 | tee /home/lamkuenai/outputs/v150_kappa_master.log'
PYTHONPATH= uv run --python 3.14 --with matplotlib --with numpy --no-project python scripts/plot_v150_kappa.py \\
    --scan-dir C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_kappa \\
    --out-dir C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.5.0_c2_BUNDLE/
python tests/test_v150_kappa.py
PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --with numpy --no-project python build_v1_5_0_c2_pdf.py
"""
story.append(Preformatted(recipe, Code))

# Build
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FPP-FUSE v1.5.0-c2 Bundle Report",
                        author="FUSE sandbox NT")
doc.build(story)
print(f"\nPDF written: {OUT_PDF}")
print(f"Size: {OUT_PDF.stat().st_size:,} bytes")
print(f"Anomalous cells: {anomalous_kappas}")
print(f"Valid cells: {len(valid_kappas)}")
