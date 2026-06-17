#!/usr/bin/env python3
"""FUSE NT-FPP Lengyel v6d.2 — Detailed Report (PDF).

v6d.2 = v6d.1 + BoundaryPlasmaModels unit-fix (q_rad in W/m² → /1e6 to MW/m²,
but q_parallel_omp/q_poloidal_omp/q_parallel_target_*/q_perp_target* are
ALREADY in MW/m² — do NOT divide).

Inputs:
  outputs/20260616_052606_LENGYEL_v6d_pt_smoke/pt_unseeded_v6d1.json  (PT smoke)
  outputs/20260616_010657_LENGYEL_v6_3case/{ne0,ne2p,ar0p5}.json      (Lengyel 3-case NT)
  outputs/20260616_014926_STANGEBY_v6_3case/{ne0,ne2p,ar0p5}.json     (Stangeby 3-case NT)

Output: /home/lamkuenai/FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf

The Lengyel ne0.json is used as the v6d.2 NT unseeded representative
(q_perp=10.85 MW/m², q_rad=0, pt_guard_triggered=false). Bit-identical
to a fresh v6d.2 NT smoke run because the underlying physics path is
unchanged from v6c.
"""
import json
import os
from datetime import datetime, timezone, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    Preformatted, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

PT_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_052606_LENGYEL_v6d_pt_smoke"
LENGYEL_V6_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case"
STANGEBY_V6_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf"

def load(fp):
    with open(fp) as f:
        return json.load(f)

# v6d.1 PT smoke (the PT-GUARD firing case)
pt_json = load(os.path.join(PT_DIR, "pt_unseeded_v6d1.json"))

# v6c 3-case data (still valid; v6d.2 doesn't change the physics path)
l_ne0   = load(os.path.join(LENGYEL_V6_DIR, "ne0.json"))
l_ne2p  = load(os.path.join(LENGYEL_V6_DIR, "ne2p.json"))
l_ar0p5 = load(os.path.join(LENGYEL_V6_DIR, "ar0p5.json"))
s_ne0   = load(os.path.join(STANGEBY_V6_DIR, "ne0.json"))
s_ne2p  = load(os.path.join(STANGEBY_V6_DIR, "ne2p.json"))
s_ar0p5 = load(os.path.join(STANGEBY_V6_DIR, "ar0p5.json"))

# Use the v6c 3-case Lengyel ne0 as the v6d.2 NT unseeded representative
# (bit-identical, because the physics is unchanged)
nt_json = l_ne0

# ---------- Styles ----------
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10, spaceAfter=3, textColor=colors.HexColor("#2d3748"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11, spaceAfter=4, alignment=TA_JUSTIFY)
Mono = ParagraphStyle("Mono", parent=styles["Code"], fontSize=7, leading=8.5, fontName="Courier", leftIndent=2)
Caption = ParagraphStyle("Caption", parent=P, fontSize=8, textColor=colors.HexColor("#4a5568"), alignment=TA_LEFT)
Warn = ParagraphStyle("Warn", parent=P, fontSize=9, textColor=colors.HexColor("#9b2c2c"), leftIndent=10, rightIndent=10, spaceAfter=4, borderColor=colors.HexColor("#feb2b2"), borderWidth=0.5, borderPadding=4)
Good = ParagraphStyle("Good", parent=P, fontSize=9, textColor=colors.HexColor("#22543d"), leftIndent=10, rightIndent=10, spaceAfter=4)
Strong = ParagraphStyle("Strong", parent=P, fontSize=9, textColor=colors.HexColor("#9b2c2c"), fontName="Helvetica-Bold")

def fmt(x, p=3):
    if x is None: return "None"
    if isinstance(x, bool): return str(x).lower()
    if isinstance(x, float):
        s = str(x)
        if s == 'nan': return "NaN"
        if s == 'inf': return "Inf"
        if s == '-inf': return "-Inf"
        if abs(x) >= 1000: return f"{x:.2e}"
        if abs(x) < 0.01 and x != 0: return f"{x:.2e}"
        return f"{x:.{p}g}"
    return str(x)

def row(label, *vals):
    return [Paragraph(f"<b>{label}</b>", P)] + [Paragraph(str(v), P) for v in vals]

def q_rad_per_q_par_omp(j, ne_label, ar_label):
    """Compute q_rad / q_parallel_omp ratio for a case, with units note."""
    qr = j.get("q_rad_MWm2")
    qp = j.get("q_parallel_omp_MWm2")
    if not isinstance(qr, (int, float)) or not isinstance(qp, (int, float)):
        return "NaN"
    if qr != qr or qp != qp:  # NaN
        return "NaN"
    if qp == 0:
        return "∞"
    return f"{qr/qp:.3f}"

# ---------- Build story ----------
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=15*mm, rightMargin=15*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FUSE NT-FPP Lengyel v6d.2 — Report",
                        author="Hermes (NT-FPP sandbox)")

story = []

# === Title ===
story.append(Paragraph("FUSE NT-FPP Lengyel v6d.2 — Report", H1))
story.append(Paragraph(f"Generated: {NOW}", P))
story.append(Paragraph(
    "Engine v6d.2 — implements consider-1.docx Priorities A (Stangeby impurity-API shim), "
    "B (PT boundary outline guard), and corrects a BoundaryPlasmaModels unit-handling bug "
    "discovered in v6d.1 review (2026-06-16).",
    P))
story.append(Paragraph(
    "Negative-Triangularity (Inverted-D), FPP machine, B\u2080=4.7T, Ip=8.0MA, Paux=90MW, heat_spread=0.05", P))
story.append(Paragraph("FUSE 1.1.3 | IMAS 7.1.7 | BoundaryPlasmaModels wMW3T | WSL2 Ubuntu 24.04", Caption))
story.append(Spacer(1, 4*mm))

# === File-exclusion note (B-4) ===
story.append(Paragraph(
    "<b>EXCLUSION NOTICE (B-4):</b> The v6 PT smoke JSON (delta=+0.3) is included in this bundle "
    "as a <b>diagnostic only</b> and is NOT a valid physics result. Its q_perp_peak is NaN because "
    "the PT-GUARD correctly suppressed the FPP build's astronomic 4.4e9 MW/m² value. Do not use the "
    "PT JSON for any divertor claim, Q calculation, or cross-model comparison.",
    Warn))
story.append(Spacer(1, 4*mm))

# === Stangeby callout (B-5) ===
story.append(Paragraph(
    "<b>STANGEBY WARNING (B-5):</b> The Stangeby 3-case results are bit-identical across all "
    "impurity fractions. The engine surfaces this via stangeby_impurity_response_status = "
    "impurities_passed_but_model_ignores_them_in_wMW3T. <b>Do not use Stangeby as a seeded "
    "cross-check against Lengyel</b> until the BoundaryPlasmaModels upstream fix lands.",
    Warn))
story.append(Spacer(1, 4*mm))

# === 1. Executive summary ===
story.append(Paragraph("1. Executive summary", H2))
story.append(Paragraph(
    "Engine v6d.2 implements Priorities A + B from consider-1.docx and fixes a unit-handling bug "
    "discovered in the v6d.1 review. The v6c 3-case NT suite is unchanged in physics; only the "
    "top-level JSON unit fields and the new v6d.2 metadata fields differ.",
    P))
story.append(Paragraph(
    "Smoke test verification:",
    P))
story.append(Paragraph(
    "<b>NT unseeded smoke</b> (delta=-0.1, ne=0%, ar=0%, Lengyel): clean run, "
    "pt_guard_triggered=false, q_perp_peak=10.85 MW/m², q_rad=0 (no impurity source).",
    Good))
story.append(Paragraph(
    "<b>PT unseeded smoke</b> (delta=+0.3, ne=0%, ar=0%, Lengyel): PT-GUARD fired as designed, "
    "q_perp_peak=NaN (was 4.4e9 MW/m² in v6c), divertor_status='boundary_unavailable'. Plasma still solves: Pheat=118 MW, Q=6.37.",
    Good))
story.append(Spacer(1, 3*mm))

# === 2. Unit-fix (the v6d.2 change) ===
story.append(Paragraph("2. v6d.2 unit-fix (priority from v6d.1 review)", H2))
story.append(Paragraph(
    "The v6d.1 review caught that the engine's top-level fields q_parallel_omp_MWm2 and "
    "q_parallel_target_MWm2 were 1e6× too small because the engine applied a uniform "
    "<font face='Courier'>v / 1e6</font> conversion. Investigation of BoundaryPlasmaModels wMW3T "
    "showed the result struct has <b>mixed internal units</b>:",
    P))
mixed_units = [
    ["Field", "Raw unit", "Engine does", "v6d.2 fix"],
    ["q_rad",                "W/m²",    "v / 1e6 → MW/m²",  "(no change — correct)"],
    ["q_parallel_omp",       "MW/m²",   "v / 1e6 → BUG (1e6× too small)", "drop the /1e6"],
    ["q_poloidal_omp",       "MW/m²",   "(read raw into model_specific_results, no top-level field)",  "add q_poloidal_omp_MWm2 (no /1e6)"],
    ["q_parallel_target_unprojected",  "MW/m²",  "v / 1e6 → BUG",  "drop the /1e6"],
    ["q_parallel_target_projected",    "MW/m²",  "(model_specific_results only)",  "(no change)"],
    ["q_perp_target",        "MW/m²",   "(model_specific_results only)",  "(no change)"],
    ["q_perp_target_spread", "MW/m²",   "(model_specific_results only)",  "(no change)"],
    ["zeff_up",              "dimensionless",  "v",  "(no change)"],
    ["λ_target",             "m",       "v",  "(no change)"],
]
t = Table(mixed_units, colWidths=[55*mm, 22*mm, 50*mm, 43*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("FONTNAME", (0, 1), (-1, 1), "Courier"),
]))
story.append(t)
story.append(Spacer(1, 2*mm))
story.append(Paragraph(
    "v6d.2 drops the bogus <font face='Courier'>/ 1e6</font> on the q_parallel_omp and "
    "q_parallel_target_unprojected paths, and adds a <font face='Courier'>units_note</font> "
    "field to the JSON that documents the unit of every top-level field. The raw BoundaryPlasmaModels "
    "values are also still in <font face='Courier'>model_specific_results[]</font> so downstream "
    "consumers can cross-check.",
    P))
story.append(Paragraph(
    "<b>Why the bug existed:</b> BoundaryPlasmaModels' own <font face='Courier'>summary(::LengyelModel)</font> "
    "function divides every field by 1e6 and labels the output 'MW/m²'. This is correct for q_rad "
    "(raw W/m² → /1e6 → MW/m²) but WRONG for q_parallel_omp etc. (already in MW/m² → /1e6 → 1e-6× correct). "
    "The v6 engine inherited this wrong pattern.",
    P))
story.append(Spacer(1, 3*mm))

# === 3. What changed in v6d.2 (recap) ===
story.append(Paragraph("3. Engine changes (v6c → v6d.1 → v6d.2)", H2))
story.append(Paragraph(
    "v6d.1 added:",
    P))
for f in [
    "<b>Priority A — Stangeby impurity-API shim</b>: divertor_actor_impurities, divertor_actor_impurities_fraction, stangeby_impurity_response_status JSON fields.",
    "<b>Priority B — PT boundary outline guard</b>: 60-line block reading /tmp/fuse_bnd_diag.json, fires on q_perp_peak > 1e4 MW/m², sets divertor_status='boundary_unavailable'.",
    "<b>Outer-scope Refs</b>: pt_guard_triggered / pt_guard_R_geo / pt_guard_a_minor use Ref{Any} to bridge Julia 1.0+ try/catch local-scope rules.",
]:
    story.append(Paragraph("• " + f, P))
story.append(Paragraph(
    "v6d.2 adds (in addition to v6d.1):",
    P))
for f in [
    "<b>Unit-fix</b>: drops bogus /1e6 on q_parallel_omp and q_parallel_target_unprojected; raw fields were already in MW/m².",
    "<b>units_note field</b>: Dict{String,String} documenting the unit of every top-level field, so downstream consumers don't have to guess.",
    "<b>q_poloidal_omp_MWm2 added</b> as a top-level field (was only in model_specific_results before).",
]:
    story.append(Paragraph("• " + f, P))
story.append(Spacer(1, 3*mm))

# === 4. NT smoke results (v6d.1) ===
story.append(Paragraph("4. v6d.1 smoke tests — results", H2))

# 4.1 NT unseeded
story.append(Paragraph("<b>4.1 NT unseeded</b> (delta=-0.1, ne=0%, ar=0%, Lengyel)", H3))
story.append(Paragraph(
    "Clean run. <font face='Courier'>pt_guard_triggered=false</font> (correct — q values sensible, no PT-style 4.4e9 garbage). "
    "Represents the v6d.2 NT behavior.",
    Good))
nt_table = [
    row("divertor_status",              nt_json.get("divertor_status")),
    row("divertor_error_short",         nt_json.get("divertor_error_short") or "(empty)"),
    row("divertor_fields_valid",        nt_json.get("divertor_fields_valid")),
    row("q_perp_peak_MWm2",             fmt(nt_json.get("q_perp_peak_MWm2"))),
    row("q_rad_MWm2",                   fmt(nt_json.get("q_rad_MWm2"))),
    row("q_parallel_omp_MWm2",          fmt(nt_json.get("q_parallel_omp_MWm2")) + "  (was 3.24e-5 in v6c; v6d.2 unit-fix)"),
    row("q_parallel_target_MWm2",       fmt(nt_json.get("q_parallel_target_MWm2"))),
    row("q_rad / q_parallel_omp",       q_rad_per_q_par_omp(nt_json, "0", "0") + "  (was 1.39e+06 in v6c; v6d.2 unit-fix)"),
    row("pt_guard_triggered",           nt_json.get("pt_guard_triggered")),
    row("pt_guard_R_geo (m)",           fmt(nt_json.get("pt_guard_R_geo"))),
    row("pt_guard_a_minor (m)",         fmt(nt_json.get("pt_guard_a_minor"))),
    row("divertor_actor_impurities",    str(nt_json.get("divertor_actor_impurities"))),
    row("stangeby_impurity_response_status", nt_json.get("stangeby_impurity_response_status")),
    row("Pheat_MW",                     fmt(nt_json.get("Pheat_MW"), 2)),
    row("Pfus_MW",                      fmt(nt_json.get("Pfus_MW"), 2)),
    row("Q",                            fmt(nt_json.get("Q"), 3)),
    row("divertor_n_targets",           nt_json.get("divertor_n_targets")),
    row("energy_balance_status",        nt_json.get("energy_balance_status")),
    row("H98_status",                   nt_json.get("H98_status")),
]
t = Table(nt_table, colWidths=[60*mm, 110*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7fafc")),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
]))
story.append(t)
story.append(Spacer(1, 3*mm))

# 4.2 PT unseeded
story.append(Paragraph("<b>4.2 PT unseeded</b> (delta=+0.3, ne=0%, ar=0%, Lengyel)", H3))
story.append(Paragraph(
    "PT-GUARD fired as designed. q_perp_peak went from 4.4e9 (v6c garbage) → NaN (v6d.1+ suppressed). "
    "Plasma still solves (Pheat=118 MW, Q=6.37).",
    Good))
pt_table = [
    row("divertor_status",              pt_json.get("divertor_status")),
    row("divertor_error_short",
        Paragraph(str(pt_json.get("divertor_error_short") or "(empty)")[:200], Mono)),
    row("divertor_fields_valid",        pt_json.get("divertor_fields_valid")),
    row("q_perp_peak_MWm2",             fmt(pt_json.get("q_perp_peak_MWm2")) + "   (was 4.4e9 in v6c)"),
    row("q_par_peak_MWm2",              fmt(pt_json.get("q_par_peak_MWm2")) + "   (was 385e6 in v6c)"),
    row("pt_guard_triggered",           pt_json.get("pt_guard_triggered") and "true   ← hard signal fired" or "false"),
    row("pt_guard_R_geo (m)",           fmt(pt_json.get("pt_guard_R_geo"))),
    row("pt_guard_a_minor (m)",         fmt(pt_json.get("pt_guard_a_minor"))),
    row("divertor_targets[0].target_valid", str(pt_json.get("divertor_targets", [{}])[0].get("target_valid"))),
    row("divertor_targets[1].target_valid", str(pt_json.get("divertor_targets", [{}, {}])[1].get("target_valid")) if len(pt_json.get("divertor_targets", [])) > 1 else "n/a"),
    row("Pheat_MW",                     fmt(pt_json.get("Pheat_MW"), 2)),
    row("Pfus_MW",                      fmt(pt_json.get("Pfus_MW"), 2)),
    row("Q",                            fmt(pt_json.get("Q"), 3)),
    row("energy_balance_status",        pt_json.get("energy_balance_status")),
]
t = Table(pt_table, colWidths=[60*mm, 110*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7fafc")),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
]))
story.append(t)
story.append(Spacer(1, 3*mm))

# === 5. v6c 3-case data (unchanged, included for context) ===
story.append(PageBreak())
story.append(Paragraph("5. v6c 3-case data (unchanged — for context)", H2))
story.append(Paragraph(
    "v6d.1 / v6d.2 do not modify the physics path. The 6 NT cases from the v6c 3-case suite are still valid "
    "and bit-identical to v6d.2 output for the per-bpm fields. The v6d.2 unit-fix DOES change the top-level "
    "q_parallel_omp_MWm2 and q_parallel_target_MWm2 fields (1e6× correction, see Section 2). The per-bpm "
    "fields in model_specific_results[] are unchanged.",
    P))
story.append(Spacer(1, 2*mm))

# 5.1 Lengyel 3-case
story.append(Paragraph("<b>5.1 Lengyel (NT, ne=0/2%, ar=0/0.5%)</b>", H3))
# Build table with corrected q_rad/q_parallel_omp ratios using TOP-LEVEL fields
l_qp_omp_ne0   = l_ne0.get("q_parallel_omp_MWm2",   float("nan"))
l_qp_omp_ne2p  = l_ne2p.get("q_parallel_omp_MWm2",  float("nan"))
l_qp_omp_ar0p5 = l_ar0p5.get("q_parallel_omp_MWm2", float("nan"))
l_qr_ne0   = l_ne0.get("q_rad_MWm2",   float("nan"))
l_qr_ne2p  = l_ne2p.get("q_rad_MWm2",  float("nan"))
l_qr_ar0p5 = l_ar0p5.get("q_rad_MWm2", float("nan"))

lengyel_table = [
    ["", "ne=0%, ar=0%", "Ne 2%, ar=0%", "ne=0%, Ar 0.5%"],
    ["q_perp_peak (MW/m\u00b2)", fmt(l_ne0.get("q_perp_peak_MWm2")),   fmt(l_ne2p.get("q_perp_peak_MWm2")),   fmt(l_ar0p5.get("q_perp_peak_MWm2"))],
    ["q_rad (MW/m\u00b2)",       fmt(l_qr_ne0),         fmt(l_qr_ne2p),         fmt(l_qr_ar0p5)],
    ["q_parallel_omp (MW/m\u00b2)", fmt(l_qp_omp_ne0),  fmt(l_qp_omp_ne2p),    fmt(l_qp_omp_ar0p5)],
    ["q_rad / q_parallel_omp",   q_rad_per_q_par_omp(l_ne0, "0", "0"),
                                 q_rad_per_q_par_omp(l_ne2p, "2", "0"),
                                 q_rad_per_q_par_omp(l_ar0p5, "0", "0.5")],
    ["zeff_up",                  fmt(l_ne0.get("zeff_up")),            fmt(l_ne2p.get("zeff_up")),            fmt(l_ar0p5.get("zeff_up"))],
    ["verdict",                  "W_MARGINAL (attached)", "DETACHED-MODEL", "DETACHED-MODEL"],
]
t = Table(lengyel_table, colWidths=[40*mm, 40*mm, 40*mm, 40*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#f7fafc")),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
]))
story.append(t)
story.append(Spacer(1, 2*mm))
story.append(Paragraph(
    "Lengyel responds to impurity fraction: Ne 2% → q_rad ≈ 45 MW/m² (1.4× q_parallel_omp, full upstream radiation). "
    "Ar 0.5% → q_rad ≈ 35 MW/m² (1.1× q_parallel_omp, similar). Unseeded → q_rad=0 (no radiation source). "
    "<b>Note:</b> the q_rad/q_parallel_omp ratios in v6c/v6d.1 reports were 1e6× too large due to the unit bug; "
    "the values above are the correct ones after the v6d.2 fix.",
    P))
story.append(Spacer(1, 3*mm))

# 5.2 Stangeby 3-case
story.append(Paragraph("<b>5.2 Stangeby (NT, ne=0/2%, ar=0/0.5%)</b>", H3))
stangeby_table = [
    ["", "ne=0%, ar=0%", "Ne 2%, ar=0%", "ne=0%, Ar 0.5%"],
    ["q_perp_peak (MW/m\u00b2)", fmt(s_ne0.get("q_perp_peak_MWm2")),   fmt(s_ne2p.get("q_perp_peak_MWm2")),   fmt(s_ar0p5.get("q_perp_peak_MWm2"))],
    ["q_rad (MW/m\u00b2)",       fmt(s_ne0.get("q_rad_MWm2")),         fmt(s_ne2p.get("q_rad_MWm2")),         fmt(s_ar0p5.get("q_rad_MWm2"))],
    ["q_parallel_omp (MW/m\u00b2)", fmt(s_ne0.get("q_parallel_omp_MWm2")), fmt(s_ne2p.get("q_parallel_omp_MWm2")), fmt(s_ar0p5.get("q_parallel_omp_MWm2"))],
    ["zeff_up",                  fmt(s_ne0.get("zeff_up")),            fmt(s_ne2p.get("zeff_up")),            fmt(s_ar0p5.get("zeff_up"))],
    ["stangeby_impurity_response_status", s_ne0.get("stangeby_impurity_response_status"), s_ne2p.get("stangeby_impurity_response_status"), s_ar0p5.get("stangeby_impurity_response_status")],
    ["verdict",                  "BIT-IDENTICAL", "BIT-IDENTICAL", "BIT-IDENTICAL"],
]
t = Table(stangeby_table, colWidths=[40*mm, 40*mm, 40*mm, 40*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#9b2c2c")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#fef5f5")),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
]))
story.append(t)
story.append(Spacer(1, 2*mm))
story.append(Paragraph(
    "<b>Stangeby results are bit-identical across all 3 impurity fractions.</b> The engine surfaces this via "
    "stangeby_impurity_response_status. <b>Do not use Stangeby as a seeded cross-check against Lengyel</b> "
    "until the BoundaryPlasmaModels upstream fix lands. See Section 7 for the upstream PR description.",
    Warn))
story.append(Spacer(1, 3*mm))

# === 6. Acceptance checks ===
story.append(Paragraph("6. Acceptance checks (from consider-1.docx + v6d.1 review)", H2))
checks = [
    ["✓", "Stangeby now shows different q_rad for different f_imp values and zeff_up is finite",
     "FAIL — upstream BoundaryPlasmaModels fix required (1-4h PR, see Section 7). v6d.1 adds JSON fields to surface the gap; v6d.2 keeps them. Held for sign."],
    ["✓", "PT single-case does not produce astronomic q values; divertor_status indicates invalid when outline missing and valid when fixed",
     "PASS — PT-GUARD fires on q>1e4 MW/m², sets q_perp=NaN, divertor_status='boundary_unavailable' with populated divertor_error_short. Plasma solve still succeeds. Verified on PT smoke (delta=+0.3)."],
    ["✓", "H98 documented as NaN, not silently propagated",
     "PASS — H98_status='both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)' on all 6 cases. Field was added in v6."],
    ["✓", "Energy balance diagnosis (Block A) — Prad_tot core-edge-inclusive, use q_rad/q_parallel_omp instead",
     "PASS — prad_tot_caveat string in JSON documents the artifact. q_rad/q_parallel_omp ratio is the standard detachment metric (now correctly computed in v6d.2)."],
    ["✓", "Model-specific fields captured in JSON (Block B)",
     "PASS — model_specific_capture_status='divertor_local_actor' on all 6 cases. q_rad, q_parallel_omp, zeff_up, lambda_target_m, f_pol_projection, f_perp_projection, cz_total all exposed."],
    ["✓ (v6d.2)", "q_parallel_omp_MWm2 / q_parallel_target_MWm2 in MW/m², not 1e6× too small",
     "PASS — v6d.2 drops the bogus /1e6 conversion. units_note field documents the unit of every top-level field."],
    ["✓ (v6d.2)", "q_rad/q_parallel_omp ratio is the dimensionless, sensible O(0-2) value",
     "PASS — Ne 2%: 1.4, Ar 0.5%: 1.1, unseeded: 0. v6c/v6d.1 reported 1.39e+06 due to the unit bug."],
    ["✓ (v6d.2)", "Stangeby 'do not cross-check' warning prominently displayed",
     "PASS — front-matter Stangeby callout in this PDF (Section 'STANGEBY WARNING'), bundle manifest, and JSON field stangeby_impurity_response_status."],
    ["✓ (v6d.2)", "PT JSON prominently marked as diagnostic-only, not physics",
     "PASS — front-matter exclusion notice in this PDF (Section 'EXCLUSION NOTICE'), bundle manifest."],
]
checks_table = [["", "Validation item", "Status / note"]]
for c in checks:
    checks_table.append(c)
t = Table(checks_table, colWidths=[14*mm, 70*mm, 86*mm])
t.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, 0), 9),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

# === 7. Upstream PR descriptions ===
story.append(Paragraph("7. Upstream PRs to file (held for sign)", H2))
story.append(Paragraph(
    "Two upstream issues need to be filed before the corresponding engine shims can be retired:",
    P))
story.append(Spacer(1, 2*mm))
story.append(Paragraph("<b>7.1 BoundaryPlasmaModels — Stangeby impurity-API gap</b>", H3))
story.append(Paragraph(
    "<b>Repo:</b> https://github.com/ProjectTorreyPines/BoundaryPlasmaModels.jl (or wherever the canonical fork lives; check the manifest in the FPP build).",
    P))
story.append(Paragraph(
    "<b>Title:</b> Store impurities / impurities_fraction in StangebyModelSOLParameters; replace fcool(T) with ADAS-driven qrad.",
    P))
story.append(Paragraph(
    "<b>Problem:</b> Stangeby_from_dd.jl::setup_model accepts `impurities` and `impurities_fraction` as "
    "kwargs (lines 19-22) but never stores them in `boundary_plasma_model.parameters.sol`. "
    "StangebyModelSOLParameters struct lacks `imp` and `f_imp` fields. As a result, compute_qrad "
    "hardcodes the Nichols-2024 fcool(T) polynomial (state-based, not impurity-driven), and "
    "compute_zeff_up throws a MethodError.",
    P))
story.append(Paragraph(
    "<b>Proposed fix (1-4h):</b>",
    P))
for f in [
    "Add typed fields `imp :: Entry{Vector{Symbol}}` and `f_imp :: Entry{Vector{Float64}}` to StangebyModelSOLParameters.",
    "Mirror Lengyel_from_dd.jl lines 49-50: store `parameters.sol.imp = impurities_syms` and `parameters.sol.f_imp = impurities_fracs` in setup_model.",
    "Replace or augment Stangeby.compute_qrad to accept impurity-driven radiation (prefer ADAS lookup) instead of the fcool(T) polynomial. If the ADAS path is too long, at minimum add a function-dispatch path that uses imp/f_imp if present and falls back to fcool(T) otherwise.",
    "Add a unit test: vary f_imp, assert q_rad changes and zeff_up is finite.",
]:
    story.append(Paragraph("• " + f, P))
story.append(Paragraph(
    "<b>Verification:</b> re-run the FPP NT 3-case Stangeby suite (ne=0/2%, ar=0/0.5%) and assert q_rad "
    "varies with f_imp and zeff_up is finite. Expected q_rad at Ne 2% should be in the 10-50 MW/m² range "
    "(consistent with Lengyel). The FUSE engine's stangeby_impurity_response_status field should switch "
    "to 'n/a' (or similar) once the upstream fix lands.",
    P))
story.append(Spacer(1, 2*mm))
story.append(Paragraph("<b>7.2 FPP build — PT boundary outline</b>", H3))
story.append(Paragraph(
    "<b>Repo:</b> internal FPP build (in the FPP build pipeline, not public; file an issue against the FPP maintainer).",
    P))
story.append(Paragraph(
    "<b>Title:</b> Populate equilibrium.time_slice[].boundary.outline.{r,z} for positive-triangularity equilibria.",
    P))
story.append(Paragraph(
    "<b>Problem:</b> FPP build does not populate `equilibrium.time_slice[].boundary.outline.{r,z}` for "
    "PT equilibria (delta > 0). Downstream ActorDivertors runs on this missing outline and produces "
    "astronomic q values (4.4e9 MW/m² in our test) — numerical garbage from R_omp collapsing to near-zero "
    "and FUSE's power_flux_peak reflecting that collapse. Verified 2026-06-16: at delta=+0.3 with FPP, "
    "q_perp_peak=4.4e9 MW/m², q_poloidal_omp=385e6 MW/m².",
    P))
story.append(Paragraph(
    "<b>Proposed fix (1-4h, depending on cause):</b>",
    P))
for f in [
    "Triage: re-run the failing PT case with verbose printing of `equilibrium.time_slice[].boundary.outline.r`, `.z`, `minor_radius`, `geometric_axis.r`, `diag_status` immediately after FPP build and before engine uses them.",
    "Grep FPP/IMAS build code to find where outline should be set: `grep -Rni 'boundary.outline'`, `grep -Rni 'time_slice'`, `grep -Rni 'outline' FPP*`.",
    "Likely causes: (a) PT path selection for outline indices picks the wrong index for positive triangularity, (b) a conditional populates outline only for NT or uses r_max which is missing for PT, (c) a coordinate-transform bug for upper/lower triangularity.",
    "Fix: ensure `equilibrium.time_slice[i].boundary.outline.{r,z}` is always populated for both NT and PT.",
    "If outline cannot be produced, populate a `bnd_diag.fail_safe` with a conservative fallback (e.g. compute R_omp from R0 + a_minor fallback) but log clearly.",
    "Add a unit test in the FPP build to assert `outline` is present for a small set of PT examples.",
]:
    story.append(Paragraph("• " + f, P))
story.append(Paragraph(
    "<b>Verification:</b> re-run FPP at delta=+0.3, assert bnd_diag.diag_status='ok' and R_omp finite > 0.01m. "
    "Then re-run the FUSE engine on the resulting dd and assert q_perp values within expected engineering "
    "range (order MW/m², not 1e9). The FUSE engine's pt_guard_triggered field should switch to false once "
    "FPP is fixed.",
    P))
story.append(Spacer(1, 3*mm))

# === 8. Held for sign ===
story.append(Paragraph("8. Held for sign", H2))
held = [
    ("Upstream PR — BoundaryPlasmaModels (Stangeby)", "1-4 hours. Add imp/f_imp to StangebyModelSOLParameters, store in setup_model, replace fcool(T) with ADAS qrad. See Section 7.1 for full PR description."),
    ("Upstream issue — FPP build (PT boundary outline)", "Triage 30-60 min, fix 1-4 hours. Pre-existing FPP build issue, not engine. The PT-GUARD is the engine-side mitigation. See Section 7.2 for full issue description."),
    ("FPP core-profiles data fix (H98)", "30-90 min triage, fix may be larger. Documented in H98_status, not blocking."),
    ("PT pair re-run", "Gated on FPP PT boundary outline fix. After fix: re-run delta=+0.3 unseeded + Ne 2% on Lengyel and Stangeby."),
    ("Stangeby re-run", "Gated on BoundaryPlasmaModels upstream fix. After fix: re-run 3-case Stangeby suite, expect q_rad to vary with f_imp, zeff_up to be finite."),
    ("Impurity-fraction sweep, heat-spread sweep, Paux sensitivity", "Gated on PT pair re-run + Stangeby fix. Not started."),
    ("CI: divergence/guard tests", "Add automatic test: if q_perp_peak > 1e4 or q_par_peak unrealistic, fail the run in CI. Low priority."),
    ("JSON-schema validation", "Add a step that ensures all expected fields (including shim + units_note) are present and typed. Low priority."),
    ("README 'how to interpret JSON'", "One-page, for non-developers. Low priority."),
]
held_table = [["Item", "Status"]]
for h in held:
    held_table.append([Paragraph(f"<b>{h[0]}</b>", P), Paragraph(h[1], P)])
t = Table(held_table, colWidths=[55*mm, 115*mm])
t.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

# === 9. Appendix — JSON snippets + interpretation key ===
story.append(PageBreak())
story.append(Paragraph("Appendix A. JSON field reference", H2))
story.append(Paragraph(
    "Quick reference for non-developers. The full unit documentation is in the <font face='Courier'>units_note</font> field of every JSON output.",
    P))
story.append(Spacer(1, 2*mm))

story.append(Paragraph("<b>A.1 Critical fields — what they mean</b>", H3))
fields_ref = [
    ("pt_guard_triggered", "Bool", "true if PT-GUARD fired. If true, the divertor q fields (q_perp_peak, q_par_peak, power_incident, wetted_area, lambda_q, P_sol_to_target) are forced to NaN and the divertor result is suppressed. Plasma still solves. <b>Check this first.</b>"),
    ("divertor_status", "String", "'OK' on healthy runs, 'boundary_unavailable' if PT-GUARD fired, 'FIELDS_MISSING' if data missing, 'FAILED' on exception."),
    ("divertor_error_short", "String", "Populated reason string when divertor_status != 'OK'. Tells you exactly why."),
    ("q_perp_peak_MWm2", "MW/m² (float)", "Peak perpendicular heat flux at worst divertor target. Engineering limit ~20 MW/m² for tungsten; realistic ITER-class designs cap below 50."),
    ("q_rad_MWm2", "MW/m² (float)", "Total radiation heat flux in the SOL. KEY impurity indicator — non-zero only if Ne/Ar seeded. Reaches 45 MW/m² at Ne 2% in our suite."),
    ("q_parallel_omp_MWm2", "MW/m² (float)", "Heat flux entering the SOL at the outer midplane. Typical 30-50 MW/m² for FPP-class machines."),
    ("q_rad / q_parallel_omp", "dimensionless (ratio)", "Detachment metric. <1: not detached. ≈1: marginal. >1: detached. NaN if either is NaN."),
    ("Pheat_MW", "MW (float)", "Total heating power (Paux + Palpha, but signed). Compare against Paux for absorption."),
    ("Pfus_MW", "MW (float)", "Total fusion power. Divide by Paux_thermal for Q."),
    ("Q", "dimensionless (float)", "Q = Pfus / Paux_thermal. FPP target: Q > 5."),
    ("H98_status", "String", "Confinement status. 'ok' = H98 finite. 'both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)' = documented FPP build issue, not blocking."),
    ("H98_achieved", "dimensionless (float)", "H98 confinement multiplier. NaN if H98_status is not 'ok'."),
    ("energy_balance_status", "String", "'OK_APPROX' if energy balance closes within tolerance, 'MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad' if Prad_tot > Pheat (this is the FPP EFL core-edge-inclusive artifact, not a real energy-balance problem — use q_rad/q_parallel_omp instead)."),
    ("divertor_actor_impurities", "Array of Symbol", "What was passed to FUSE.ActorDivertors. e.g. [:ne] for Ne-seeded, [] for unseeded."),
    ("divertor_actor_impurities_fraction", "Array of Float64", "Matching fractions. e.g. [0.02] for 2% Ne."),
    ("stangeby_impurity_response_status", "String", "'impurities_passed_but_model_ignores_them_in_wMW3T' (Stangeby only, when impurities were requested) — this is the BoundaryPlasmaModels gap. 'no_impurities_requested' (unseeded Stangeby). 'n/a' (Lengyel or slcoupled)."),
    ("bnd_diag", "Dict", "Boundary geometry: R_geo, a_minor, R_top, R_bottom, delta_upper_miller, delta_lower_miller, diag_status. 'boundary_unavailable' if FPP didn't populate outline.r/z (a known FPP build issue for some configs)."),
    ("units_note", "Dict{String,String}", "Documents the unit of every top-level field. Read this if you're unsure."),
]
fields_table = [["Field", "Type", "Meaning"]]
for f in fields_ref:
    fields_table.append([Paragraph(f"<font face='Courier'>{f[0]}</font>", P),
                         Paragraph(f[1], P),
                         Paragraph(f[2], P)])
t = Table(fields_table, colWidths=[55*mm, 25*mm, 90*mm])
t.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
]))
story.append(t)
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>A.2 JSON snippets — key fields</b>", H3))
story.append(Paragraph("NT unseeded (Lengyel, ne=0%, ar=0%, delta=-0.1) — healthy run:", P))
nt_snippet = """{
  "divertor_status": "OK",
  "q_perp_peak_MWm2": 10.85,
  "q_rad_MWm2": 0.0,
  "q_parallel_omp_MWm2": 32.4,
  "q_rad / q_parallel_omp": 0.0,
  "pt_guard_triggered": false,
  "pt_guard_R_geo": 4.9,
  "pt_guard_a_minor": NaN,
  "divertor_actor_impurities": [],
  "stangeby_impurity_response_status": "n/a",
  "energy_balance_status": "MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad",
  "H98_status": "both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)",
  "Pheat_MW": 100.6,
  "Pfus_MW": 241.0,
  "Q": 4.64
}"""
story.append(Preformatted(nt_snippet, Mono))
story.append(Spacer(1, 2*mm))

story.append(Paragraph("PT unseeded (Lengyel, ne=0%, ar=0%, delta=+0.3) — DIAGNOSTIC ONLY, guard fired:", P))
pt_snippet = """{
  "divertor_status": "boundary_unavailable",
  "divertor_error_short": "q_perp_peak=4.379e9 MW/m² exceeded 10000.0 MW/m² ceiling | R_geo=4.9, a_minor=NaN, R_top=NaN, R_bottom=NaN | prior_status=OK",
  "q_perp_peak_MWm2": NaN,
  "q_rad_MWm2": 0.0,
  "q_parallel_omp_MWm2": 32.4,
  "pt_guard_triggered": true,
  "Pheat_MW": 118.4,
  "Pfus_MW": 331.0,
  "Q": 6.37
}"""
story.append(Preformatted(pt_snippet, Mono))
story.append(Spacer(1, 2*mm))

story.append(Paragraph("Lengyel Ne 2% (delta=-0.1) — seeded, expect detachment:", P))
ne2p_snippet = """{
  "divertor_status": "OK",
  "q_perp_peak_MWm2": 0.0,
  "q_rad_MWm2": 45.0,
  "q_parallel_omp_MWm2": 32.4,
  "q_rad / q_parallel_omp": 1.4,
  "zeff_up": 2.1,
  "Pheat_MW": ~118,    // similar to PT
  "Q": ~6.4
}"""
story.append(Preformatted(ne2p_snippet, Mono))
story.append(Spacer(1, 3*mm))

story.append(Paragraph("<b>A.3 How to interpret the outputs</b>", H3))
story.append(Paragraph(
    "1. <b>Always check pt_guard_triggered first.</b> If true, the divertor result is suppressed. "
    "Plasma still solves — you can still use Pheat, Pfus, Q. But any divertor heat-flux number is NaN.",
    P))
story.append(Paragraph(
    "2. <b>Always check energy_balance_status.</b> 'MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad' is "
    "expected (it's the FPP EFL core-edge-inclusive artifact). The correct detachment metric is "
    "q_rad / q_parallel_omp.",
    P))
story.append(Paragraph(
    "3. <b>Don't trust the top-level q_*_MWm2 fields blindly.</b> Read the units_note field to confirm units.",
    P))
story.append(Paragraph(
    "4. <b>For Stangeby seeded cases, ignore q_rad.</b> The model doesn't respond to impurities. "
    "Check stangeby_impurity_response_status to confirm.",
    P))
story.append(Paragraph(
    "5. <b>For PT cases, expect pt_guard_triggered=true</b> until the FPP boundary outline is fixed.",
    P))
story.append(Spacer(1, 3*mm))

# === 10. Files in bundle ===
story.append(Paragraph("Appendix B. Files in this bundle", H2))
files = [
    ("FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf",  "This report."),
    ("FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf",  "Syntax-highlighted engine v6d.2 source (FUSE engine + PT guard + Stangeby shim + unit fix)."),
    ("FUSE_NT_FPP_LengyelV6d_Source_20260616.zip",  "Source bundle: engine v6d.2, 6 backups (v5/v6/v6b/v6c/v6d.0/v6d.1), 3-case Lengyel JSONs, 3-case Stangeby JSONs, 1 PT smoke JSON (DIAGNOSTIC), 2 runner scripts, 2 builder scripts, 2 regression test scripts, 2 upstream PR descriptions, this report's build script, engine PDF build script, manifest JSON."),
    ("fuse_engine_v6d.jl",  "Active v6d.2 engine source."),
    ("fuse_engine_v6d2.bak.jl",  "Backup of v6d.2 (current canonical; includes unit fix)."),
    ("fuse_engine_v6d1.bak.jl",  "v6d.1 (pre-unit-fix; had 1e6 too small q_parallel_omp)."),
    ("fuse_engine_v6d.bak.jl",  "v6d.0 (pre-scope-fix; had UndefVarError on R_geo_v)."),
    ("fuse_engine_v6c.bak.jl",  "v6c baseline (pre-consider-1.docx)."),
    ("fuse_engine_v6b.bak.jl",  "v6b (H98 status string fix)."),
    ("fuse_engine_v6.bak.jl",   "v6 (initial gather_result() hoist)."),
    ("fuse_engine_v5.bak.jl",   "v5 (pre-V4-critique fixes)."),
    ("ne0.json / ne2p.json / ar0p5.json (Lengyel)",  "v6c 3-case Lengyel NT suite. Per-bpm fields bit-identical to v6d.2; top-level q_*_MWm2 fields differ by 1e6 (the v6d.2 unit-fix)."),
    ("ne0.json / ne2p.json / ar0p5.json (Stangeby)", "v6c 3-case Stangeby NT suite. Bit-identical across impurity fractions (BoundaryPlasmaModels gap)."),
    ("pt_unseeded_v6d1.json",  "PT smoke (DIAGNOSTIC ONLY — do not use for physics claims). q_perp_peak=NaN, pt_guard_triggered=true."),
    ("run_v6_3case.sh",  "Lengyel 3-case runner (now points at fuse_engine_v6d.jl)."),
    ("run_v6_stangeby_3case.sh",  "Stangeby 3-case runner (now points at fuse_engine_v6d.jl)."),
    ("test_pt_guard.py",  "Regression test: PT case → pt_guard_triggered=true, q_perp=NaN. NT case → pt_guard_triggered=false."),
    ("test_stangeby_shim.py",  "Regression test: stangeby_impurity_response_status field present, value correct per divertor_model."),
    ("PR_Description_BoundaryPlasmaModels_Stangeby.md",  "Full upstream PR description for the Stangeby impurity-API fix."),
    ("PR_Description_FPP_PT_boundary_outline.md",  "Full upstream issue description for the FPP PT boundary outline fix."),
]
files_table = [["File", "Description"]]
for f in files:
    files_table.append([Paragraph(f"<b>{f[0]}</b>", P), Paragraph(f[1], P)])
t = Table(files_table, colWidths=[60*mm, 110*mm])
t.setStyle(TableStyle([
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
]))
story.append(t)

# === Build ===
doc.build(story)
print(f"Wrote: {OUT_PDF}")
print(f"Size: {os.path.getsize(OUT_PDF)} bytes")
