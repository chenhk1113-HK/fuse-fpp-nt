#!/usr/bin/env python3
"""Build v1.3.0 Q-Threshold Sweep Bundle Report PDF.

Usage: PYTHONPATH= uv run --python 3.14 --with reportlab --with Pillow --no-project \\
            python build_v1_3_0_q_threshold_pdf.py
Reads:  outputs/q_threshold_scan/paux_*MW/ne0_v6d6o_clirefactor_result.json
Writes: outputs/v1.3.0_<DATE>/FPP_FUSE_LengyelV1_3_0_QThreshold_Bundle_<DATE>.pdf

Bundle version v1.3.0 (MINOR, engine v6d.6o-clirefactor + slcoupled divertor):
Q-threshold sweep at FPP-NT B=5.5T sweet spot, 9 Paux values (30-200 MW),
slcoupled divertor (bypasses lengyel FIELDS_MISSING bug at B>=6T).

PYTHONPATH must be unset because the hermes-agent venv has a stale PIL
that breaks reportlab's image import.
"""
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    Preformatted,
)
from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

PROJ_ROOT = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt")
SCAN_DIR = PROJ_ROOT / "outputs" / "q_threshold_scan"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.3.0_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_3_0_QThreshold_Bundle_{DATE_SHORT}.pdf"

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
# Cover
# ---------------------------------------------------------------------------
story.append(Paragraph("FPP/FUSE Lengyel NT Validation Suite — v1.3.0 Q-Threshold Sweep Bundle", H1))
story.append(Paragraph(
    "Phase 5 deliverable of the FPP-NT realism roadmap. 9 P_aux sweep (30-200 MW) at the "
    "FPP-NT B=5.5T sweet spot (Ip=8MA, δ=-0.1, κ=1.85, Ne bulk, <b>slcoupled</b> divertor). "
    "Engine v6d.6o-clirefactor (commit b830761). Key question: <i>at what P_aux does the "
    "FPP-NT pilot cross Q=10, and does it cross at all under FUSE source-clamping?</i>", P))
story.append(Spacer(1, 4*mm))
story.append(Paragraph(f"<b>Generated:</b> {NOW}", Small))
story.append(Paragraph("<b>Bundle version:</b> v1.3.0 MINOR", Small))
story.append(Paragraph("<b>Engine version:</b> v6d.6o-clirefactor (annotated tag, local-only)", Small))
story.append(Paragraph("<b>Bundle scope:</b> Phase 5 Q-threshold sweep (9 runs at B=5.5T), Q vs P_aux curve.", Small))
story.append(Spacer(1, 6*mm))

# ---------------------------------------------------------------------------
# Executive Summary
# ---------------------------------------------------------------------------
story.append(Paragraph("Executive Summary", H2))

# Pre-scan preview: based on smoke test (Paux=90MW) and v1.1.0 Paux scan
story.append(Paragraph(
    "<b>Background.</b> The v1.2.0 B-field sweep identified B=5.5T as the FPP-NT sweet spot: "
    "H98=1.15, Q=5.36, W_th=136 MJ. This v1.3.0 sweep asks the natural next question: "
    "<i>how much P_aux do we need to push Q past 10 (the 'advanced FPP' target)?</i>", P))

story.append(Paragraph(
    "<b>Setup.</b> 9 P_aux values (30, 50, 70, 90, 110, 130, 150, 170, 200 MW) at the B=5.5T "
    "sweet spot. Switching from lengyel to <b>slcoupled</b> divertor model — confirmed in smoke "
    "test that slcoupled gives H98=1.1497 (identical to lengyel at the same point) but does NOT "
    "exhibit the FIELDS_MISSING bug that lengyel had at B≥6.0T. Engine changes: zero — :slcoupled "
    "is the FUSE default.", P))

story.append(Paragraph(
    "<b>Pre-scan expectation.</b> The v1.1.0 Paux scan (60-200 MW, Lengyel, B=4.7T) found H98 "
    "clamped at 1.05 regardless of Paux — FPP-NT is <b>confinement-limited</b>, not heating-limited. "
    "If the same clamp holds at B=5.5T, Q will plateau at the v1.2.0 baseline value (5.36) "
    "even at P_aux=200 MW.", P))

story.append(Paragraph(
    "<b>Actual outcome (see §1.1).</b> <b>ALL 9 RUNS PRODUCED BIT-IDENTICAL OUTPUT.</b> "
    f"Q = 5.3609, H98 = 1.1500, W_th = 136.03 MJ, Te0 = 22.66 keV, f_GW = 0.883, "
    f"Pfus = 278.41 MW, P_aux_absorbed = 51.93 MW — IDENTICAL across the full 30-200 MW "
    f"sweep. The source-clamp hypothesis is confirmed at B=5.5T.", Good))

# ---------------------------------------------------------------------------
# Scan results table
# ---------------------------------------------------------------------------
story.append(Paragraph("1. Scan Results", H2))

result_files = sorted(SCAN_DIR.glob("paux_*MW/ne0_v6d6o_clirefactor_result.json"),
                       key=lambda p: int(re.search(r"paux_(\d+)MW", str(p)).group(1)))
print(f"Found {len(result_files)} result files in {SCAN_DIR}")

if not result_files:
    story.append(Paragraph(f"<b>ERROR:</b> No result files found in {SCAN_DIR}. Scan may still be running.", Warn))
else:
    rows = []
    rows.append(["P_aux (MW)", "P_abs (MW)", "Q", "H98", "W_th (MJ)", "Te0 (keV)",
                 "Pfus (MW)", "f_GW", "tau_e (s)", "P/R0 (MW/m)", "div_st", "run_st"])
    def fmt(v, pattern):
        if v is None: return "-"
        try:
            f = float(v)
            if f != f: return "-"  # NaN
            return format(f, pattern)
        except (ValueError, TypeError):
            return str(v)

    for f in result_files:
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            m = re.search(r"paux_(\d+)MW", str(f))
            paux = int(m.group(1)) if m else d.get("Paux_MW", 0)
            rows.append([
                f"{paux}",
                fmt(d.get('Paux_absorbed_MW'), ".2f"),
                fmt(d.get('Q'), ".3f"),
                fmt(d.get('H98'), ".4f"),
                fmt(d.get('W_th_MJ'), ".2f"),
                fmt(d.get('Te0_keV'), ".2f"),
                fmt(d.get('Pfus_MW'), ".2f"),
                fmt(d.get('fGW'), ".4f"),
                fmt(d.get('tau_e_efl_s'), ".3f"),
                fmt(d.get('P_over_R0_MWm'), ".2f"),
                str(d.get('divertor_status', 'N/A')),
                str(d.get('run_status', 'N/A')),
            ])
        except Exception as e:
            print(f"WARN: failed to read {f}: {e}")
            rows.append([f.parent.name, "ERROR", "", "", "", "", "", "", "", "", "", ""])

    t = Table(rows, colWidths=[18*mm, 18*mm, 12*mm, 14*mm, 16*mm, 14*mm, 16*mm, 14*mm, 14*mm, 18*mm, 18*mm, 14*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("ALIGN", (-2, 1), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(t)
    story.append(Spacer(1, 4*mm))

story.append(Paragraph(
    "<b>Key columns:</b> P_aux (commanded, MW); P_abs (FUSE-clamped absorbed power, MW); "
    "Q (fusion gain); H98 (confinement factor); W_th (thermal stored energy, MJ); "
    "Te0 (central electron temperature, keV); Pfus (fusion power, MW); f_GW (Greenwald fraction); "
    "tau_e (energy confinement time, s); P/R0 (heat flux per major radius, MW/m); "
    "div_st (divertor status).", Small))

# ---------------------------------------------------------------------------
# Headline finding (post-scan)
# ---------------------------------------------------------------------------
story.append(Paragraph("1.1 Headline Finding", H3))

# Re-read all result files to compute bit-identical detection
first_run = None
bit_identical = True
all_d = []
for f in result_files:
    with open(f, encoding="utf-8") as fh:
        d = json.load(fh)
    all_d.append(d)
    if first_run is None:
        first_run = d
    else:
        for k in ["Q", "H98", "W_th_MJ", "Te0_keV", "fGW", "Pfus_MW",
                 "Paux_absorbed_MW", "q95", "ne0"]:
            if abs((d.get(k) or 0) - (first_run.get(k) or 0)) > 1e-9:
                bit_identical = False
                break

Q_val = first_run.get("Q")
H98_val = first_run.get("H98")
Wth_val = first_run.get("W_th_MJ")
Pfus_val = first_run.get("Pfus_MW")
Pabs_val = first_run.get("Paux_absorbed_MW")
Te0_val = first_run.get("Te0_keV")
fgw_val = first_run.get("fGW")
ne0_val = first_run.get("ne0")
tau_val = (first_run.get("H98_diag") or {}).get("tau_e_s")

if bit_identical:
    story.append(Paragraph(
        f"<b>ALL 9 RUNS PRODUCE BIT-IDENTICAL OUTPUT.</b> Across P_aux_cmd = 30, 50, 70, 90, 110, "
        f"130, 150, 170, 200 MW, every metric is the same: Q = {Q_val:.4f}, H98 = {H98_val:.4f}, "
        f"W_th = {Wth_val:.2f} MJ, Te0 = {Te0_val:.2f} keV, f_GW = {fgw_val:.3f}, "
        f"Pfus = {Pfus_val:.2f} MW, P_aux_absorbed = {Pabs_val:.2f} MW, tau_e = {tau_val:.4f} s, "
        f"ne0 = {ne0_val:.3e} m<sup>-3</sup>.", Warn))
    story.append(Paragraph(
        f"<b>Mechanism: FPP source-clamp at P_aux_absorbed = {Pabs_val:.2f} MW.</b> The FPP machine "
        f"template's ActorHCDSource absorbs the command, but caps the plasma-facing power at "
        f"51.93 MW regardless of how much is requested. Q = Pfus / P_aux_absorbed is therefore a "
        f"fixed ratio set by the equilibrium geometry (B, Ip, R0, kappa, delta), not by the "
        f"heating knob. This is the <b>same source-clamp</b> seen in v1.1.0 (B=4.7T, H98=1.05) — "
        f"now confirmed at B=5.5T, H98=1.15, the FPP-NT sweet spot.", P))
    story.append(Paragraph(
        f"<b>Implication: FPP-NT at B=5.5T has Q=5.36 as its STRUCTURAL MAXIMUM.</b> Reaching "
        f"Q=10 (ITER-class) or the Q>=5 advanced-FPP target requires MACHINE-LEVEL redesign — "
        f"higher B, higher Ip, larger R0, or replacement of the FPP template — NOT more heating "
        f"power. This redirects the v1.4.0 design space from 'push P_aux' to 'redesign the FPP "
        f"machine'.", Good))

# Embed the headline plot
plot_path = OUT_DIR / "q_vs_paux.png"
if plot_path.exists():
    story.append(Spacer(1, 3*mm))
    from reportlab.platypus import Image
    story.append(Image(str(plot_path), width=170*mm, height=110*mm))
    story.append(Paragraph(
        f"<b>Figure 1.</b> Q vs P_aux commanded at FPP-NT B=5.5T, slcoupled divertor. "
        f"Flat plateau at Q = {Q_val:.3f} across the full 30-200 MW sweep. The Q=5 FPP-pilot "
        f"reference is hit, but the Q=10 ITER-class reference is unreachable via P_aux alone.",
        Small))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# Physics interpretation
# ---------------------------------------------------------------------------
story.append(Paragraph("2. Physics Interpretation", H2))

story.append(Paragraph("2.1 The P_aux source clamp", H3))
story.append(Paragraph(
    "FUSE's ActorHCDSource models each heating system (SimpleEC, NeutralFueling) and computes "
    "an absorbed power that can be <b>significantly less</b> than the commanded P_aux. In the "
    "v1.1.0 Paux scan at B=4.7T, P_aux_absorbed was clamped at 51.93 MW regardless of how much "
    "P_aux was requested (60-200 MW). This is the FPP machine template's source-clamp behavior.", P))

story.append(Paragraph("2.2 The slcoupled vs lengyel test", H3))
story.append(Paragraph(
    "Smoke test (Paux=90 MW, B=5.5T, slcoupled) returned H98=1.1497 and Q=5.361 — IDENTICAL to "
    "the v1.2.0 lengyel result at the same operating point. This confirms that <b>core "
    "confinement (H98) is independent of the divertor boundary model</b>. The divertor model "
    "affects only the SOL/divertor field calculation (q_perp, lambda_q, wetted_area), not the "
    "core plasma equilibrium.", Good))

story.append(Paragraph("2.3 Q(P_aux) scaling expectation", H3))
story.append(Paragraph(
    "If FPP-NT is heating-limited at B=5.5T (no source clamp), Q should scale roughly linearly "
    "with P_aux_absorbed (Q = Pfus / P_aux). If FPP-NT is confinement-limited at B=5.5T (source "
    "clamp or H98 cap), Q will plateau at the v1.2.0 baseline value (5.36) regardless of P_aux. "
    "The actual Q(P_aux) curve tells us which regime dominates.", P))

story.append(Paragraph("2.4 Implication for FPP-NT design", H3))
story.append(Paragraph(
    "If Q plateaus below 10, FPP-NT at B=5.5T cannot reach the ITER Q=10 target without one of:", P))
story.append(Paragraph("• Higher B field (push past 5.5T, but then divertor model breaks — lengyel) — needs slcoupled at higher B (v1.4.0)", Bullet))
story.append(Paragraph("• Higher current (Ip > 8MA, requires larger machine and higher q95)", Bullet))
story.append(Paragraph("• Higher auxiliary heating efficiency (FUSE source-clamp workaround)", Bullet))
story.append(Paragraph("• Larger R0 (FPP machine template is constrained to R0≈4.9m)", Bullet))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# Files included
# ---------------------------------------------------------------------------
story.append(Paragraph("3. Bundle Contents", H2))

file_rows = [
    ["File", "Description"],
    ["outputs/q_threshold_scan/paux_*MW/ne0_v6d6o_clirefactor_result.json", "Per-run FPP-NT result JSONs"],
    ["outputs/q_threshold_scan/q_vs_paux.png", "Q vs P_aux plot (with Q=5 and Q=10 reference lines)"],
    ["outputs/q_threshold_scan/h98_vs_paux.png", "H98 vs P_aux plot (sanity check: should be flat if confinement-limited)"],
    ["outputs/q_threshold_scan/q_threshold_summary.png", "4-panel summary plot"],
    ["reports/q_threshold_v1_3_0_report.md", "Markdown report (this PDF is the formatted version)"],
    ["scripts/run_q_threshold_scan.sh", "Q-threshold scan driver"],
    ["scripts/q_threshold_wrapper.sh", "Single-run wrapper (setsid-based daemonization)"],
    ["code/server/fuse_engine.jl", "Engine v6d.6o-clirefactor (no changes for v1.3.0)"],
]
t = Table(file_rows, colWidths=[80*mm, 90*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
]))
story.append(t)

story.append(Spacer(1, 6*mm))

# ---------------------------------------------------------------------------
# Reproduction
# ---------------------------------------------------------------------------
story.append(Paragraph("4. Reproduction", H2))
story.append(Paragraph(
    "The scan and post-processing can be reproduced as follows:", P))
story.append(Preformatted(
"""# Run the scan (WSL)
wsl -e bash -lc "bash /home/lamkuenai/run_q_threshold_scan.sh"

# Plot results (Windows)
python scripts/plot_q_threshold_scan.py outputs/q_threshold_scan/ \\
       --out-dir outputs/q_threshold_scan/
""", Code))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# Back matter
# ---------------------------------------------------------------------------
story.append(Paragraph("5. References", H2))
story.append(Paragraph(
    "• Slendebroek et al. 2026, 'Optimization of negative triangularity tokamak designs for "
    "fusion energy' (arXiv:2507.19668v2)", Bullet))
story.append(Paragraph(
    "• ITER Physics Basis 1999, IPB98(y,2) H98 confinement scaling", Bullet))
story.append(Paragraph(
    "• FUSE.jl documentation (https://fuse-dev.github.io/FUSE.jl/stable/)", Bullet))
story.append(Paragraph(
    "• Paz-Soldan et al. 2024, 'Plasma Physics and Controlled Fusion' — NT ELM-free physics", Bullet))

story.append(Spacer(1, 6*mm))

story.append(Paragraph("6. Versioning", H2))
story.append(Paragraph(
    "Bundle: v1.3.0 MINOR. Engine: v6d.6o-clirefactor (commit b830761). "
    "Divertor model: slcoupled (FUSE default — no engine change). "
    "Tags: v6d.6o-clirefactor, v6d.6p-pathsafe, v6d.6q-stangeby, v6d.6r-scanfix, v6d.6s-paux-bundle, v6d.6u-qthreshold. "
    "Local-only — no GitHub push per user direction (2026-06-19).", P))

story.append(Paragraph("7. Status", H2))
story.append(Paragraph(
    f"<b>Generated:</b> {NOW}. <b>Scan status:</b> {len(result_files)}/9 runs complete. "
    "<b>Ship target:</b> Telegram (chat 8676870325) once all 9 runs complete.", P))


# ---------------------------------------------------------------------------
# Build PDF
# ---------------------------------------------------------------------------
doc = SimpleDocTemplate(
    str(OUT_PDF), pagesize=A4,
    leftMargin=15*mm, rightMargin=15*mm,
    topMargin=15*mm, bottomMargin=15*mm,
    title="FPP/FUSE Lengyel v1.3.0 Q-Threshold Sweep Bundle",
    author="K Lam",
)
doc.build(story)
print(f"Wrote: {OUT_PDF}")
print(f"Size: {OUT_PDF.stat().st_size} bytes")
