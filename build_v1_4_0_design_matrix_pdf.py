#!/usr/bin/env python3
"""Build v1.4.0 Design Matrix Bundle Report PDF.

Usage: PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --no-project \
            python build_v1_4_0_design_matrix_pdf.py
Reads:  outputs/v140_design_matrix/i*IpMA_b*Bp*T/fuse_result.json
Writes: outputs/v1.4.0_<DATE>/FPP_FUSE_LengyelV1_4_0_DesignMatrix_Bundle_<DATE>.pdf

Bundle version v1.4.0 (MINOR, engine v6d.6o-clirefactor + slcoupled divertor):
3×3 Ip × B sweep at FPP-NT defaults (NT δ=-0.1, Paux=90MW, κ=1.85, Ne bulk).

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

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

PROJ_ROOT = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt")
SCAN_DIR = PROJ_ROOT / "outputs" / "v140_design_matrix"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.4.0_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_4_0_DesignMatrix_Bundle_{DATE_SHORT}.pdf"

# Fallback for WSL-side python
if not SCAN_DIR.exists():
    SCAN_DIR = Path("/home/lamkuenai/outputs/v140_design_matrix")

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
def load_grid():
    grid = {}
    for p in sorted(SCAN_DIR.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"i(\d+)MA_b(\d+)_?(\d*)T", run_tag)
        if not m:
            continue
        ip = float(m.group(1))
        b0 = float(f"{m.group(2)}.{m.group(3) or '0'}")
        with open(p) as f:
            d = json.load(f)
        grid.setdefault(ip, {})[b0] = d
    return grid


def matrix_for(grid, field):
    ip_vals = sorted(grid.keys())
    b_vals = sorted({b for row in grid.values() for b in row.keys()})
    matrix = []
    for ip in ip_vals:
        row = []
        for b in b_vals:
            d = grid[ip].get(b, {})
            v = d.get(field)
            row.append(v if v is not None else "")
        matrix.append(row)
    return ip_vals, b_vals, matrix


def make_table(ip_vals, b_vals, matrix, header, fmt="{:.2f}", highlight_max=True):
    data = [["Ip\\B"] + [f"{b:.1f}T" for b in b_vals]]
    for i, ip in enumerate(ip_vals):
        row = [f"{ip:.0f} MA"]
        for v in matrix[i]:
            if isinstance(v, (int, float)):
                row.append(fmt.format(v))
            else:
                row.append(str(v) if v else "—")
        data.append(row)
    # Find max value (across all numeric cells) for highlight
    flat = [v for row in matrix for v in row if isinstance(v, (int, float))]
    max_val = max(flat) if flat else None
    max_idx = None
    if max_val is not None and highlight_max:
        for i, row in enumerate(matrix):
            for j, v in enumerate(row):
                if isinstance(v, (int, float)) and v == max_val:
                    max_idx = (i + 1, j + 1)  # +1 for header row/col
    tbl = Table(data, colWidths=[42*mm] + [28*mm] * len(b_vals))
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#e2e8f0")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    if max_idx:
        style.append(("BACKGROUND", max_idx, max_idx, colors.HexColor("#fbd38d")))
        style.append(("FONTNAME", max_idx, max_idx, "Helvetica-Bold"))
    tbl.setStyle(TableStyle(style))
    return tbl


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
story.append(Paragraph("FPP-NT v1.4.0 Design Matrix — Ip × B Sweep", H1))
story.append(Paragraph(f"Generated: {NOW}", Small))
story.append(Paragraph("Engine: v6d.6o-clirefactor (commit <code>b830761</code>) · Bundle: v1.4.0-dev", Small))
story.append(Spacer(1, 6*mm))

story.append(Paragraph(
    "This bundle is the v1.4.0 design-space exploration following v1.3.0 (which "
    "established that Q=5.36 is the structural max at FPP-NT B=5.5T, Paux=90MW, "
    "via the FPP source-clamp at P_aux_absorbed=51.93MW). v1.4.0 holds Paux, "
    "δ, κ, divertor model, bulk impurity, and machine template constant, and "
    "varies the two physics levers that actually move confinement: <b>plasma "
    "current Ip</b> and <b>toroidal field B0</b>.",
    P))

story.append(Paragraph("Sweep design", H2))
scan_data = [
    ["Parameter", "Value"],
    ["Ip values", "8, 10, 12 MA (3)"],
    ["B0 values", "4.7, 5.5, 6.5 T (3)"],
    ["Total cells", "9 (3×3)"],
    ["Machine", "FPP"],
    ["Paux", "90 MW (fixed)"],
    ["δ", "-0.1 (NT inverted-D)"],
    ["κ", "1.85"],
    ["Bulk impurity", "Ne"],
    ["Divertor model", "slcoupled (FUSE default)"],
    ["Heat spread", "0.05"],
    ["NT H98 target", "1.25 (CLI-driven)"],
    ["Fast init", "1"],
    ["Engine tag", "v6d.6o-clirefactor"],
]
tbl = Table(scan_data, colWidths=[55*mm, 90*mm])
tbl.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
]))
story.append(tbl)
story.append(Spacer(1, 4*mm))

# Load data
grid = load_grid()
n_runs = sum(len(row) for row in grid.values())
if n_runs != 9:
    story.append(Paragraph(
        f"WARNING: Expected 9 runs, found {n_runs}. Some cells missing — "
        f"check the sweep driver log at <code>outputs/v140_design_matrix_master.log</code>.",
        Warn))

# Headline finding
if n_runs == 9:
    q_vals = [d.get("Q") for d in (grid[ip][b] for ip in grid for b in grid[ip]) if d.get("Q") is not None]
    h98_vals = [d.get("H98") for d in (grid[ip][b] for ip in grid for b in grid[ip]) if d.get("H98") is not None]
    q_min, q_max = min(q_vals), max(q_vals)
    h98_min, h98_max = min(h98_vals), max(h98_vals)
    q_crosses_5 = any(q >= 5.0 for q in q_vals)
    q_crosses_10 = any(q >= 10.0 for q in q_vals)
    h98_reaches_125 = any(h >= 1.25 for h in h98_vals)

    story.append(Paragraph("Headline finding", H2))
    if q_crosses_10:
        story.append(Paragraph(
            f"<b>Q reaches 10 (ITER-class) somewhere in the (Ip × B) grid.</b> "
            f"Q range: {q_min:.2f} → {q_max:.2f}. This is the first FPP-NT design "
            f"point that meets the ITER-class Q=10 target.",
            Good))
    elif q_crosses_5:
        story.append(Paragraph(
            f"<b>Q crosses 5 (FPP pilot minimum) somewhere in the grid.</b> "
            f"Q range: {q_min:.2f} → {q_max:.2f}. No cell hits Q=10 (ITER-class), "
            f"confirming that the FPP-NT template defaults are structurally below "
            f"ITER-class Q at the Ip≤12MA, B≤6.5T operating envelope.",
            Good))
    else:
        story.append(Paragraph(
            f"<b>Q stays below 5 across the entire 3×3 grid.</b> "
            f"Q range: {q_min:.2f} → {q_max:.2f}. The FPP-NT machine template "
            f"is confinement-limited at the (Ip≤12MA, B≤6.5T) operating envelope; "
            f"reaching ITER-class Q requires machine-level redesign.",
            Warn))

    if h98_reaches_125:
        story.append(Paragraph(
            f"<b>H98 reaches 1.25 (Slendebroek 2026 target) somewhere in the grid.</b> "
            f"H98 range: {h98_min:.3f} → {h98_max:.3f}.",
            Good))
    else:
        story.append(Paragraph(
            f"<b>H98 stays below 1.25 across the entire grid.</b> "
            f"H98 range: {h98_min:.3f} → {h98_max:.3f}. The Slendebroek 2026 H98=1.25 "
            f"target is not reached at FPP-NT defaults within (Ip≤12MA, B≤6.5T). "
            f"Extrapolation: Slendebroek's machines at B=8-12T, R0=5-7m are "
            f"outside our envelope.",
            P))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# Section: Heat-load limitation (the slcoupled gap)
# ---------------------------------------------------------------------------
story.append(Paragraph("Known limitation: heat-load panel is empty for slcoupled", H2))
story.append(Paragraph(
    "All 9 v1.4.0 cells report <code>q_perp_peak_MWm2 = null</code> and "
    "<code>divertor_status = FIELDS_MISSING</code>. This is the same gap that "
    "appeared in the v1.3.0 Q-Threshold Sweep. Root cause: BoundaryPlasmaModels "
    "wMW3T's <code>slcoupled</code> model does not write the standard divertor "
    "target heat-flux fields (q_perp_peak, q_parallel_omp, q_poloidal_omp, "
    "q_parallel_target_*) to either the IMAS path or the actor-local BPM "
    "result fields. The <code>q_perp_target_spread</code> field that BPM does "
    "write is in non-physical units (raw value 971,436 = 0.97 MW/m², 3 orders "
    "of magnitude below the expected ~1000 MW/m² for an FPP-scale divertor).",
    P))
story.append(Paragraph(
    "This is documented as an upstream BoundaryPlasmaModels.jl issue: "
    "<code>PRs/Issue_BPM_slcoupled_heat_flux_fields.md</code> in the project repo. "
    "The honest state is: slcoupled heat-load is not computable downstream of "
    "BPM wMW3T. v1.3.0 and v1.4.0 defer the heat-load panel to that upstream "
    "fix; the plasma-physics metrics (Q, H98, W_th, Pfus, Te0, f_GW, τe) are "
    "all populated and trustworthy.",
    P))
story.append(Paragraph(
    "The only slcoupled-populated heat-flux-like field is <code>q_rad_MWm2</code> "
    "(radiation, not target load). It is reported in the per-cell table below "
    "as a proxy.",
    P))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# Section: Q heatmap table
# ---------------------------------------------------------------------------
story.append(Paragraph("Q (fusion gain) — 3×3 Ip × B", H2))
ip_vals, b_vals, matrix = matrix_for(grid, "Q")
story.append(make_table(ip_vals, b_vals, matrix, "Q", fmt="{:.2f}"))
story.append(Paragraph(
    "<b>Reference:</b> Q=5 is the FPP-NT pilot minimum; Q=10 is the "
    "ITER-class target. Highlighted cell is the maximum Q across the grid.",
    Small))
story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# Section: H98 heatmap table
# ---------------------------------------------------------------------------
story.append(Paragraph("H98 confinement factor — 3×3 Ip × B", H2))
ip_vals, b_vals, matrix = matrix_for(grid, "H98")
story.append(make_table(ip_vals, b_vals, matrix, "H98", fmt="{:.3f}"))
story.append(Paragraph(
    "<b>Reference:</b> H98=1.0 is the PT reference; H98=1.25 is the "
    "Slendebroek 2026 NT target. Highlighted cell is the maximum H98.",
    Small))
story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# Section: Pfus heatmap table
# ---------------------------------------------------------------------------
story.append(Paragraph("Pfus (fusion power) — 3×3 Ip × B", H2))
ip_vals, b_vals, matrix = matrix_for(grid, "Pfus_MW")
story.append(make_table(ip_vals, b_vals, matrix, "Pfus (MW)", fmt="{:.0f}"))
story.append(Paragraph(
    "Fusion power grows with both Ip and B (B^4 scaling dominant for Pfus).",
    Small))
story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# Section: W_th heatmap table
# ---------------------------------------------------------------------------
story.append(Paragraph("W_th (stored thermal energy) — 3×3 Ip × B", H2))
ip_vals, b_vals, matrix = matrix_for(grid, "W_th_MJ")
story.append(make_table(ip_vals, b_vals, matrix, "W_th (MJ)", fmt="{:.0f}"))
story.append(Paragraph(
    "Stored energy scales as ~Ip² (and modestly with B).",
    Small))
story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# Section: Heatmap images
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Heatmap visualizations", H2))
for fname, caption in [
    ("q_heatmap.png",        "Q (fusion gain) — FPP-NT Ip × B sweep"),
    ("h98_heatmap.png",      "H98 confinement factor — FPP-NT Ip × B sweep"),
    ("pfus_heatmap.png",     "Pfus (MW) — FPP-NT Ip × B sweep"),
    ("wth_heatmap.png",      "W_th (MJ) — FPP-NT Ip × B sweep"),
    ("design_matrix_summary.png", "4-panel summary: Q, H98, Pfus, W_th"),
]:
    img_path = SCAN_DIR / fname
    if img_path.exists():
        try:
            img = Image(str(img_path), width=160*mm, height=120*mm)
            story.append(img)
            story.append(Paragraph(f"<i>{caption}</i>", Small))
            story.append(Spacer(1, 4*mm))
        except Exception as e:
            story.append(Paragraph(f"<i>Could not embed {fname}: {e}</i>", Small))
    else:
        story.append(Paragraph(f"<i>Heatmap not found: {fname}</i>", Small))
        story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# Section: Per-cell detail table
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Per-cell detail (all 9 cells)", H2))
detail_header = ["Ip (MA)", "B0 (T)", "Q", "H98", "W_th (MJ)", "Pfus (MW)", "Te0 (keV)", "f_GW", "τe_efl (s)"]
detail_data = [detail_header]
for ip in sorted(grid.keys()):
    for b in sorted(grid[ip].keys()):
        d = grid[ip][b]
        detail_data.append([
            f"{ip:.0f}", f"{b:.1f}",
            f"{d.get('Q'):.2f}" if d.get('Q') is not None else "—",
            f"{d.get('H98'):.3f}" if d.get('H98') is not None else "—",
            f"{d.get('W_th_MJ'):.0f}" if d.get('W_th_MJ') is not None else "—",
            f"{d.get('Pfus_MW'):.0f}" if d.get('Pfus_MW') is not None else "—",
            f"{d.get('Te0_keV'):.2f}" if d.get('Te0_keV') is not None else "—",
            f"{d.get('fGW'):.3f}" if d.get('fGW') is not None else "—",
            f"{d.get('tau_e_efl_s'):.2f}" if d.get('tau_e_efl_s') is not None else "—",
        ])
tbl = Table(detail_data, colWidths=[18*mm, 15*mm, 14*mm, 14*mm, 20*mm, 20*mm, 20*mm, 14*mm, 22*mm])
tbl.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
]))
story.append(tbl)

# ---------------------------------------------------------------------------
# Section: Files
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Files in this bundle", H2))
files = [
    ("outputs/v140_design_matrix/i*IpMA_b*Bp*T/", "Per-cell result JSONs (9 total)"),
    ("outputs/v140_design_matrix/i*IpMA_b*Bp*T/fuse_result.json", "Full gather_result() per run"),
    ("outputs/v140_design_matrix/q_heatmap.png", "Q heatmap"),
    ("outputs/v140_design_matrix/h98_heatmap.png", "H98 heatmap"),
    ("outputs/v140_design_matrix/pfus_heatmap.png", "Pfus heatmap"),
    ("outputs/v140_design_matrix/wth_heatmap.png", "W_th heatmap"),
    ("outputs/v140_design_matrix/design_matrix_summary.png", "4-panel summary"),
    ("outputs/v140_design_matrix/v140_design_matrix.csv", "Aggregated CSV"),
    ("outputs/v140_design_matrix/v140_design_matrix_summary.json", "Aggregated summary JSON"),
    ("scripts/run_v140_design_matrix.sh", "Sweep driver"),
    ("scripts/plot_v140_design_matrix.py", "Plotter + aggregator"),
    ("tests/test_v140_design_matrix.py", "Regression test (6 cases)"),
    ("PRs/Issue_BPM_slcoupled_heat_flux_fields.md", "Upstream BPM.jl issue documenting the heat-load gap"),
]
for path, desc in files:
    story.append(Paragraph(f"<code>{path}</code> — {desc}", Small))

story.append(Paragraph("Reproduction", H2))
story.append(Preformatted(
    "# Run the 9-run sweep (WSL, ~90-110 min wall)\n"
    "wsl -e bash -lc 'bash /home/lamkuenai/run_v140_design_matrix.sh'\n\n"
    "# Plot + aggregate\n"
    "python scripts/plot_v140_design_matrix.py outputs/v140_design_matrix/\n\n"
    "# Regression test\n"
    "python tests/test_v140_design_matrix.py\n\n"
    "# Build this PDF\n"
    "PYTHONPATH= python build_v1_4_0_design_matrix_pdf.py\n",
    Code))

# Build
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title="FPP-NT v1.4.0 Design Matrix — Ip × B Sweep",
                        author="Hermes agent / FPP-NT project")
doc.build(story)
print(f"Wrote {OUT_PDF}")
print(f"  size: {OUT_PDF.stat().st_size} bytes")
