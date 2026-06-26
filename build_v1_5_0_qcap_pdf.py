#!/usr/bin/env python3
"""Build v1.5.0-qcap Bundle Report PDF.

Usage: PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --no-project \
            python build_v1_5_0_qcap_pdf.py
Reads:  outputs/v150_qcap/*/fuse_result.json
        outputs/v140_design_matrix/i12MA_b5_5T/fuse_result.json  (anchor)
Writes: outputs/v1.5.0_qcap_<DATE>/FPP_FUSE_LengyelV1_5_0_qcap_Bundle_<DATE>.pdf

Bundle version v1.5.0-qcap (MINOR, engine v6d.6x + slcoupled divertor):
1D Ip extension at B=5.5T, holding all other v1.3.0 sweet-spot settings.
Asks: does Q plateau or continue rising at Ip > 12 MA?

PYTHONPATH must be unset because the hermes-agent venv has a stale PIL
that breaks reportlab's image import.
"""
import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    Image, Preformatted,
)
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY

import numpy as np

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

PROJ_ROOT = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt")
SCAN_DIR = PROJ_ROOT / "outputs" / "v150_qcap"
SCAN_DIR_V140 = PROJ_ROOT / "outputs" / "v140_design_matrix"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.5.0_qcap_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_5_0_qcap_Bundle_{DATE_SHORT}.pdf"

# Fallback for WSL-side python
if not SCAN_DIR.exists():
    SCAN_DIR = Path("/home/lamkuenai/outputs/v150_qcap")
if not SCAN_DIR_V140.exists():
    SCAN_DIR_V140 = Path("/home/lamkuenai/outputs/v140_design_matrix")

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

story = []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_grid(scan_dir, b0_filter=None):
    """Load runs from a scan dir. Optionally filter by B0."""
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"i(\d+)_?(\d*)MA_b(\d+)_?(\d*)T", run_tag)
        if not m:
            continue
        ip = float(f"{m.group(1)}.{m.group(2) or '0'}")
        b0 = float(f"{m.group(3)}.{m.group(4) or '0'}")
        if b0_filter is not None and b0 != b0_filter:
            continue
        with open(p) as f:
            d = json.load(f)
        grid[ip] = d
    return grid


def fmt(v, w=8, dec=3):
    if v is None:
        return "N/A".rjust(w)
    if isinstance(v, (int, float)):
        return f"{v:.{dec}f}".rjust(w)
    return str(v).rjust(w)


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
grid_qcap = load_grid(SCAN_DIR, b0_filter=5.5)
grid_v140 = load_grid(SCAN_DIR_V140, b0_filter=5.5)

if not grid_qcap:
    print(f"FATAL: no runs found in {SCAN_DIR}")
    sys.exit(1)

# Combined view (v1.4.0 anchor + v1.5.0-qcap) sorted by Ip
combined = {}
combined.update(grid_v140)  # v1.4.0 anchor at Ip=12
combined.update(grid_qcap)  # v1.5.0-qcap at Ip=13/14/15
ips_sorted = sorted(combined.keys())

# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
story.append(Paragraph("FPP-FUSE v1.5.0-qcap Bundle Report", H1))
story.append(Paragraph(f"<i>FPP-NT Ip extension at B=5.5 T (Q-cap exploration beyond v1.4.0)</i>", P))
story.append(Paragraph(f"Generated {NOW}", Small))
story.append(Spacer(1, 4*mm))


# ---------------------------------------------------------------------------
# Executive summary
# ---------------------------------------------------------------------------
story.append(Paragraph("Executive summary", H2))

qs = [combined[ip].get("Q") for ip in ips_sorted]
pfuss = [combined[ip].get("Pfus_MW") for ip in ips_sorted]
h98s = [combined[ip].get("H98") for ip in ips_sorted]

if all(q is not None for q in qs):
    q_min, q_max = min(qs), max(qs)
    q_anchor = combined[12.0]["Q"] if 12.0 in combined else None
    q_at_max_ip = combined[max(ips_sorted)]["Q"]
    if q_anchor is not None and q_at_max_ip is not None:
        delta = q_at_max_ip - q_anchor
        if delta < -0.5:
            headline = f"<b>Q COLLAPSES at Ip &gt; 12:</b> Q={q_anchor:.2f} (v1.4.0) → Q={q_at_max_ip:.2f} (Ip={max(ips_sorted)} MA). Possible flux-matcher divergence or H98 drop below operating threshold."
            style = Warn
        elif delta < 0.5:
            headline = f"<b>Q PLATEAUS at Ip &gt; 12:</b> Q={q_anchor:.2f} (v1.4.0) → Q={q_at_max_ip:.2f} (Ip={max(ips_sorted)} MA). ΔQ = {delta:+.2f} (within noise)."
            style = Good
        else:
            headline = f"<b>Q CONTINUES RISING at Ip &gt; 12:</b> Q={q_anchor:.2f} (v1.4.0) → Q={q_at_max_ip:.2f} (Ip={max(ips_sorted)} MA). ΔQ = {delta:+.2f} over {max(ips_sorted)-12} MA."
            style = Good
        story.append(Paragraph(headline, style))

# Power law fit
if len(ips_sorted) >= 3:
    valid = [(ip, combined[ip]["Q"]) for ip in ips_sorted
             if combined[ip].get("Q") is not None]
    if len(valid) >= 3:
        vi, vq = zip(*valid)
        log_i = [__import__('math').log(i) for i in vi]
        log_q = [__import__('math').log(q) for q in vq]
        n, lnA = np.polyfit(log_i, log_q, 1)
        A = __import__('math').exp(lnA)
        story.append(Paragraph(
            f"Power-law fit: <b>Q ≈ {A:.3f} × Ip<sup>{n:.2f}</sup></b> (R² from log-log linear). "
            f"For reference: n=2 means Q ∝ Ip² (Pfus ∝ Ip² with Paux fixed). "
            f"Current fit exponent: <b>n = {n:.2f}</b>.",
            P))

story.append(Spacer(1, 3*mm))


# ---------------------------------------------------------------------------
# Results table
# ---------------------------------------------------------------------------
story.append(Paragraph("Results table", H2))
story.append(Paragraph(
    "Combined v1.4.0 anchor (Ip=12) + v1.5.0-qcap (Ip ∈ {13, 14, 15}). "
    "All at B=5.5 T, slcoupled, NT δ=-0.1, κ=1.85, Paux=90 MW, Ne bulk.",
    Small))

hdr = ["Ip (MA)", "Q", "H98", "Pfus (MW)", "W_th (MJ)", "Te0 (keV)", "fGW", "divert", "run_st"]
rows = [hdr]
for ip in ips_sorted:
    d = combined[ip]
    div = d.get("divertor_status", "N/A")
    rs = d.get("run_status", "N/A")
    rows.append([
        fmt(ip, 8, dec=1),
        fmt(d.get("Q"), 8, dec=3),
        fmt(d.get("H98"), 9, dec=3),
        fmt(d.get("Pfus_MW"), 10, dec=1),
        fmt(d.get("W_th_MJ"), 10, dec=3),
        fmt(d.get("Te0_keV"), 10, dec=3),
        fmt(d.get("fGW"), 8, dec=3),
        div.rjust(8),
        rs.rjust(8),
    ])

t = Table(rows, colWidths=[20*mm, 16*mm, 18*mm, 22*mm, 22*mm, 22*mm, 18*mm, 20*mm, 20*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
    ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
    # Highlight v1.4.0 anchor row (find Ip=12)
]))
# find anchor row
for i, ip in enumerate(ips_sorted):
    if ip == 12.0:
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, i+1), (-1, i+1), colors.HexColor("#fef5e7")),  # light orange = anchor
        ]))
        break
story.append(t)
story.append(Spacer(1, 4*mm))


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------
plots = [
    ("q_vs_ip.png", "Fusion gain Q vs Ip (with power-law fit Q ≈ A · Ip^n)"),
    ("h98_vs_ip.png", "Confinement factor H98 vs Ip (ref lines: H98=1.0 PT, H98=1.25 NT target)"),
    ("pfus_vs_ip.png", "Fusion power Pfus vs Ip (with power-law fit)"),
    ("v150_qcap_summary.png", "4-panel summary: Q, H98, Pfus, W_th"),
]
for fname, caption in plots:
    f = OUT_DIR / fname
    if f.exists():
        story.append(PageBreak())
        story.append(Paragraph(caption, H3))
        story.append(Image(str(f), width=170*mm, height=110*mm))
        story.append(Paragraph(f"<i>{fname}</i>", Small))
    else:
        story.append(Paragraph(f"<i>[plot {fname} not yet generated — run plot_v150_qcap.py]</i>", Small))


# ---------------------------------------------------------------------------
# Physics interpretation
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Physics interpretation", H2))

story.append(Paragraph("What this sweep asks", H3))
story.append(Paragraph(
    "v1.4.0 found that Q crosses 10 (ITER-class) at the entire Ip=12 MA row "
    "of the (Ip × B) design matrix, with the headline cell at (Ip=12, B=5.5 T) "
    "producing Q=11.71, Pfus=608 MW, H98=0.891. The natural next question is: "
    "<b>does Q continue rising, plateau, or collapse at Ip &gt; 12 MA?</b>",
    P))

story.append(Paragraph("Scaling expectations", H3))
story.append(Paragraph(
    "For a fusion reactor with Paux fixed, Q ∝ Pfus / Paux ∝ Pfus. The dominant "
    "Ip scaling of Pfus is <b>Pfus ∝ n² · &lt;σv&gt; · V</b>, where n ∝ Ip/q·a²·B, "
    "so Pfus ∝ Ip² · (q·a²·B)⁻² · &lt;σv&gt;(T) · V. The Ip² prefactor wins at "
    "high current, giving roughly <b>Q ∝ Ip²</b> in the limit where H98 is constant. "
    "v1.4.0 showed H98 <i>decreases</i> with Ip (1.150 at Ip=8 → 0.891 at Ip=12, "
    "B=5.5 T), so the effective exponent n_Q should be &lt; 2.",
    P))

story.append(Paragraph("What the data shows", H3))
if all(q is not None for q in qs):
    # Find max Q and at which Ip
    q_max_idx = qs.index(max(qs))
    ip_at_max = ips_sorted[q_max_idx]
    q_max = max(qs)
    pfus_at_max_ip = combined[ip_at_max].get("Pfus_MW")
    h98_at_max_ip = combined[ip_at_max].get("H98")
    story.append(Paragraph(
        f"<b>Q-max cell: Ip = {ip_at_max} MA, Q = {q_max:.3f}, "
        f"Pfus = {pfus_at_max_ip:.1f} MW, H98 = {h98_at_max_ip:.3f}</b>.",
        P))

story.append(Paragraph("Limitations & caveats", H3))
story.append(Paragraph(
    "<b>1. H98 trend matters.</b> If Q continues rising while H98 drops below "
    "0.7, the design point becomes a high-power but low-confinement operating "
    "regime — engineering feasible but with reduced margin. The real \"best\" "
    "design point would recover H98 ≥ 1.0 while keeping Q ≥ 10; that's what "
    "v1.5.0-h98 (next sweep) will explore.",
    Bullet))
story.append(Paragraph(
    "<b>2. BPM.jl heat-flux gap.</b> As in v1.4.0, all cells at Ip=12+ populate "
    "the divertor heat-flux fields via slcoupled. The 3 cells at Ip=8 (v1.4.0 "
    "row) are FIELDS_MISSING. Documented as upstream BPM.jl issue. Not blocking.",
    Bullet))
story.append(Paragraph(
    "<b>3. Single B value.</b> B=5.5 T was the v1.4.0 winner. The Ip extension at "
    "B=4.7 T or B=6.5 T might show different scaling — left for v1.5.0-3d.",
    Bullet))


# ---------------------------------------------------------------------------
# Reproduction recipe
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Reproduction recipe", H2))
story.append(Paragraph(
    "From a clean state, the entire v1.5.0-qcap sweep reproduces with:",
    P))
recipe = """# 1. Sync engine to WSL
wsl -e bash -lc 'cp /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl /home/lamkuenai/fuse_engine.jl'

# 2. Sync driver to WSL
wsl -e bash -lc 'mkdir -p /home/lamkuenai/scripts_v150'
# (then copy scripts/run_v150_qcap.sh to WSL)

# 3. Launch sweep (~40-50 min wall)
wsl -e bash -lc 'cd /home/lamkuenai && bash /home/lamkuenai/scripts_v150/run_v150_qcap.sh 2>&1 | tee /home/lamkuenai/outputs/v150_qcap_master.log'

# 4. Plot + CSV + summary
uv run --python 3.14 --with matplotlib --with numpy --no-project \\
    python scripts/plot_v150_qcap.py \\
    --scan-dir /home/lamkuenai/outputs/v150_qcap \\
    --v140-baseline /home/lamkuenai/outputs/v140_design_matrix \\
    --out-dir outputs/v1.5.0_qcap_BUNDLE/

# 5. Regression test
python tests/test_v150_qcap.py

# 6. Build PDF
PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --no-project \\
    python build_v1_5_0_qcap_pdf.py
"""
story.append(Preformatted(recipe, Code))


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FPP-FUSE v1.5.0-qcap Bundle Report",
                        author="FUSE sandbox NT")
doc.build(story)
print(f"\nPDF written: {OUT_PDF}")
print(f"Size: {OUT_PDF.stat().st_size:,} bytes")
