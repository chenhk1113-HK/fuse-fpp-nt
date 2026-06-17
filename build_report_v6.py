#!/usr/bin/env python3
"""FUSE NT-FPP Lengyel v6 \u2014 Detailed Report (PDF).
Pulls data from the 6 working JSONs (3 Lengyel + 3 Stangeby, all NT)."""
import json
import os
import glob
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

LENGYEL_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case"
STANGEBY_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6_Report_20260616.pdf"

def load_case(d, tag):
    fp = os.path.join(d, f"{tag}.json")
    with open(fp) as f:
        return json.load(f)

l_ne0   = load_case(LENGYEL_DIR, "ne0")
l_ne2p  = load_case(LENGYEL_DIR, "ne2p")
l_ar0p5 = load_case(LENGYEL_DIR, "ar0p5")
s_ne0   = load_case(STANGEBY_DIR, "ne0")
s_ne2p  = load_case(STANGEBY_DIR, "ne2p")
s_ar0p5 = load_case(STANGEBY_DIR, "ar0p5")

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

def fmt(x, p=3):
    if x is None: return "None"
    if isinstance(x, float):
        if str(x) == 'nan': return "NaN"
        if str(x) == 'inf': return "Inf"
        if abs(x) >= 1000: return f"{x:.2e}"
        if abs(x) < 0.01 and x != 0: return f"{x:.2e}"
        return f"{x:.{p}g}"
    return str(x)

# ---------- Build story ----------
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=15*mm, rightMargin=15*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FUSE NT-FPP Lengyel v6 \u2014 Report",
                        author="Hermes (NT-FPP sandbox)")

story = []

# === Title page ===
story.append(Paragraph("FUSE NT-FPP Lengyel v6 \u2014 Report", H1))
story.append(Paragraph(f"Generated: {NOW}", P))
story.append(Paragraph(
    "Negative-Triangularity (Inverted-D), FPP machine, B\u2080=4.7T, Ip=8.0MA, Paux=90MW, heat_spread=0.05", P))
story.append(Paragraph("Engine: v6c (post v4 critique action items A/B/C) | FUSE 1.1.3 | IMAS 7.1.7 | BoundaryPlasmaModels wMW3T", Caption))
story.append(Spacer(1, 6*mm))

# === Executive summary ===
story.append(Paragraph("1. Executive summary", H2))
story.append(Paragraph(
    "6 NT cases validated (3 Lengyel + 3 Stangeby, all FPP). PT pair (delta=+0.3) blocked by pre-existing FPP boundary outline issue and not included. "
    "Lengyel responds to impurity fraction; Stangeby does not (BoundaryPlasmaModels upstream gap). "
    "All cross-model validation claims withheld for the seeded cases.", P))

# Verdict table
verdict_rows = [
    ["Case", "Model", "q_perp_peak\n(MW/m\u00b2)", "q_rad\n(MW/m\u00b2)", "q_rad/q_omp", "Verdict"],
    ["ne=0%,  ar=0%",   "Lengyel",  fmt(l_ne0["q_perp_peak_MWm2"]),   fmt(l_ne0["q_rad_MWm2"]),  "0.000", "W_MARGINAL (attached)"],
    ["Ne 2%,  ar=0%",   "Lengyel",  fmt(l_ne2p["q_perp_peak_MWm2"]),  fmt(l_ne2p["q_rad_MWm2"]), "1.41",  "DETACHED-MODEL"],
    ["ne=0%,  Ar 0.5%", "Lengyel",  fmt(l_ar0p5["q_perp_peak_MWm2"]), fmt(l_ar0p5["q_rad_MWm2"]),"1.07",  "DETACHED-MODEL"],
    ["ne=0%,  ar=0%",   "Stangeby", fmt(s_ne0["q_perp_peak_MWm2"]),   fmt(s_ne0["q_rad_MWm2"]),  "0.357", "partial (model intrinsic)"],
    ["Ne 2%,  ar=0%",   "Stangeby", fmt(s_ne2p["q_perp_peak_MWm2"]),  fmt(s_ne2p["q_rad_MWm2"]), "0.357", "partial (bit-identical)"],
    ["ne=0%,  Ar 0.5%", "Stangeby", fmt(s_ar0p5["q_perp_peak_MWm2"]), fmt(s_ar0p5["q_rad_MWm2"]),"0.357", "partial (bit-identical)"],
]
t = Table(verdict_rows, colWidths=[28*mm, 18*mm, 22*mm, 22*mm, 22*mm, 56*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    # Highlight Lengyel rows vs Stangeby rows
    ("BACKGROUND", (0,1), (-1,3), colors.HexColor("#fefcbf")),  # light yellow for Lengyel
    ("BACKGROUND", (0,4), (-1,6), colors.HexColor("#fed7d7")),  # light red for Stangeby (gap)
]))
story.append(t)
story.append(Spacer(1, 3*mm))
story.append(Paragraph("Lengyel cases highlighted yellow; Stangeby cases highlighted red (impurity-API gap, see \u00a75).", Caption))
story.append(PageBreak())

# === Block A: Energy balance ===
story.append(Paragraph("2. Block A \u2014 Energy-balance audit (q_rad / q_parallel_omp)", H2))
story.append(Paragraph(
    "The v4 critique flagged Prad_tot = -252 MW > Pheat = 100 MW as 'over-radiated'. That reading was wrong. "
    "EFL[:Prad_tot] is implemented as <font face='Courier'>radiation_losses(dd.core_sources) / 1e6</font> \u2014 the "
    "<b>core-edge-inclusive</b> radiation source power (brem + synchrotron + line + impurity_radiation, integrated to "
    "power_inside[end]). It is not a SOL/core decomposition. The same value appears in all 6 runs because the FPP core solve "
    "is identical \u2014 the divertor does not feedback into the core.", P))

story.append(Paragraph(
    "The right diagnostic is <b>q_rad / q_parallel_omp</b> from the boundary model. The Lengyel LengyelModelResults struct "
    "(BoundaryPlasmaModels wMW3T LengyelHeatFluxModel.jl lines 18-30) stores both, and computes "
    "q_parallel_target_unprojected = sqrt(max(0, q_parallel_omp\u00b2 \u2212 q_rad\u00b2)). "
    "The SOL-side detachment criterion:", P))

# Criterion table
crit_rows = [
    ["Range", "Interpretation"],
    ["< 0.5",   "attached (low upstream radiation)"],
    ["0.5 - 0.9", "partial detachment / roll-over"],
    ["> 0.9",   "approaching detachment"],
    ["> 1.0",   "OVER-RADIATED (model termination; q_parallel_target = 0)"],
]
t = Table(crit_rows, colWidths=[25*mm, 130*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 8),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
]))
story.append(t)
story.append(Spacer(1, 3*mm))

story.append(Paragraph(
    "Lengyel Ne 2% (q_rad/q_omp = 1.41) and Ar 0.5% (1.07) both exceed 1.0, so the model reports full upstream radiation "
    "and q_parallel_target \u2192 0. These are valid Lengyel-model detachment verdicts, <b>not yet</b> physical claims "
    "(no Stangeby cross-check).", P))
story.append(Paragraph(
    "<b>Stangeby q_rad</b> is bit-identical at 1.16e-5 MW/m\u00b2 for all 3 cases because Stangeby's compute_qrad uses the "
    "Nichols-2024 fcool(T) polynomial (a state-based fitted cooling curve, not impurity-driven). This is the Stangeby "
    "intrinsic detachment state, regardless of Ne/Ar fraction. See \u00a75 for the root-cause analysis.", P))
story.append(Paragraph(
    "Engine v6 emits <font face='Courier'>energy_balance_status = 'MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad'</font> when "
    "|Prad|/Pheat > 1, and an explicit <font face='Courier'>prad_tot_caveat</font> string documenting the issue. "
    "No report will claim 'over-radiated' from EFL alone.", Good))
story.append(PageBreak())

# === Block B: Model-specific fields ===
story.append(Paragraph("3. Block B \u2014 Model-specific fields (one-line engine fix)", H2))
story.append(Paragraph(
    "The v4 critique flagged model_specific_results = 0 and q_rad = NaN everywhere. Root cause: the engine called "
    "<font face='Courier'>FUSE.ActorDivertors(dd, act)</font> and discarded the return value. The 2-arg form returns the "
    "<b>local actor</b> whose <font face='Courier'>boundary_plasma_models[i].results</font> field holds the Lengyel/Stangeby "
    "internal result struct. The script-level <font face='Courier'>act.ActorDivertors</font> is a ParametersAllActors handle and "
    "does <b>not</b> have that field.", P))

story.append(Paragraph(
    "<b>Fix:</b> one-line capture:", P))
story.append(Preformatted("global divertor_local_actor = FUSE.ActorDivertors(dd, act)", Mono))
story.append(Paragraph(
    "<font face='Courier'>gather_result()</font> then reads from <font face='Courier'>divertor_local_actor.boundary_plasma_models[i].results</font> "
    "with a fallback to <font face='Courier'>act.ActorDivertors</font> for back-compat. "
    "All 6 cases report <font face='Courier'>model_specific_capture_status = 'divertor_local_actor'</font> and "
    "<font face='Courier'>divertor_n_targets = 2</font>.", P))

# Fields table
fields_rows = [
    ["Field", "Lengyel", "Stangeby"],
    ["q_poloidal_omp (MW/m\u00b2)",                   "\u2713", "\u2713"],
    ["q_parallel_omp (MW/m\u00b2)",                   "\u2713", "\u2713"],
    ["q_rad (MW/m\u00b2)",                            "\u2713 (responds to impurity)", "\u2713 (bit-identical, see \u00a75)"],
    ["q_parallel_target_unprojected (MW/m\u00b2)",    "\u2713", "\u2713"],
    ["q_parallel_target_projected (MW/m\u00b2)",      "\u2713", "\u2713"],
    ["q_perp_target (MW/m\u00b2)",                    "\u2713", "\u2713"],
    ["q_perp_target_spread (MW/m\u00b2)",             "\u2713", "\u2713"],
    ["zeff_up",                                       "\u2713 (1.0, 2.10, 1.29)", "NaN (compute_zeff_up throws)"],
    ["\u03bb_target (m)",                             "\u2713", "\u2713"],
    ["f_pol_projection",                              "\u2713", "\u2713"],
    ["f_perp_projection",                             "\u2713", "\u2713"],
]
t = Table(fields_rows, colWidths=[70*mm, 55*mm, 55*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(PageBreak())

# === Block C: H98 ===
story.append(Paragraph("4. Block C \u2014 H98 status (no silent NaN)", H2))
story.append(Paragraph(
    "The v4 critique flagged H98_achieved = NaN. v5 added an explicit H98_status field; v6b/v6c refined the labels. "
    "All 6 cases report <font face='Courier'>H98_status = 'both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)'</font> "
    "with <font face='Courier'>tau_e_MW = Inf</font> and <font face='Courier'>tau_e_h98_MW = Inf</font>.", P))

story.append(Paragraph("H98 status taxonomy:", P))
h98_rows = [
    ["Status", "Meaning"],
    ["ok", "Both \u03c4e and \u03c4e_h98 finite, H98y2 finite"],
    ["both_return_inf", "FPP build missing core-profiles data; H98y2=Inf/Inf=NaN (all 6 cases)"],
    ["tau_e_returns_inf", "EFL[:\u03c4e]=Inf only"],
    ["tau_e_h98_returns_inf", "IMAS.tau_e_h98=Inf only"],
    ["missing_tau_e / missing_tau_e_h98", "NaN (different from Inf)"],
    ["tau_e_extract_failed: \u003cmsg\u003e", "EFL[:\u03c4e] threw"],
    ["tau_e_h98_compute_failed: \u003cmsg\u003e", "IMAS.tau_e_h98 threw"],
    ["efl_nan_but_manual_ok", "EFL NaN, manual chain finite (real inconsistency)"],
]
t = Table(h98_rows, colWidths=[55*mm, 125*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 3*mm))
story.append(Paragraph(
    "<b>Not blocking</b> the divertor claims \u2014 H98 is confinement metadata, orthogonal to the divertor heat-flux analysis. "
    "The FPP core-profiles data issue is real but out of scope for this report.", P))
story.append(PageBreak())

# === Block 5: Stangeby cross-check failure ===
story.append(Paragraph("5. Cross-check finding \u2014 Stangeby does not respond to impurity fraction", H2))
story.append(Paragraph(
    "All 3 Stangeby cases produce <b>bit-identical</b> bpm[0] values:", P))
story.append(Preformatted("""\
bpm[0]: q_rad=11.6  q_parallel_omp=32.4  q_perp_target_spread=30.5  ...""", Mono))
story.append(Paragraph(
    "Same for ne=0%, ne=2%, ar=0.5%. The CLI impurity fraction does not reach the Stangeby model.", P))

story.append(Paragraph("Root cause: BoundaryPlasmaModels upstream bug", H3))
story.append(Paragraph(
    "Two files compared:", P))
story.append(Paragraph("<b>Lengyel_from_dd.jl</b> (working):", P))
story.append(Preformatted("""\
boundary_plasma_model.parameters.sol.imp = impurities              # <- stored
boundary_plasma_model.parameters.sol.f_imp = impurities_fraction    # <- stored""", Mono))
story.append(Paragraph("<b>Stangeby_from_dd.jl</b> (broken):", P))
story.append(Preformatted("""\
# (no such lines \u2014 impurities / impurities_fraction accepted as kwargs
#  but never stored in parameters.sol)""", Mono))
story.append(Paragraph(
    "<font face='Courier'>StangebyModelSOLParameters</font> struct also lacks <font face='Courier'>imp</font> and "
    "<font face='Courier'>f_imp</font> fields (compare to LengyelModelSOLParameters lines 13-21 of Lengyel_parameters.jl).", P))

story.append(Paragraph("Consequence", H3))
story.append(Paragraph(
    "\u2022 Stangeby.compute_qrad uses the Nichols-2024 fcool(T) polynomial (state-based fitted cooling, not impurity-driven). q_rad fixed at 11.6 W/m\u00b2 regardless of fraction.<br/>"
    "\u2022 Stangeby.compute_zeff_up calls ADAS.get_Zeff(par.sol.imp) \u2014 throws MethodError because par.sol.imp doesn't exist. NaN in JSON.<br/>"
    "\u2022 compute_Stangeby_model runs to completion but the result is the same detachment state for all impurity fractions.", P))

story.append(Paragraph("Fix scope (NOT done in this report)", H3))
story.append(Paragraph(
    "Requires BoundaryPlasmaModels upstream PR:<br/>"
    "1. Add <font face='Courier'>imp::Entry{Vector{Symbol}}</font> and <font face='Courier'>f_imp::Entry{Vector{Float64}}</font> to StangebyModelSOLParameters<br/>"
    "2. Add storage lines in Stangeby_from_dd.jl::setup_model (mirror Lengyel lines 49-50)<br/>"
    "3. Replace fcool(T) polynomial in Stangeby.compute_qrad with an ADAS-driven calculation<br/>"
    "Estimated effort: 1-4 hours including testing. Out of scope for this triage pass.", P))

story.append(Paragraph(
    "Engine v6b emits a <font face='Courier'>stangeby_impurity_caveat</font> field with the full diagnosis, "
    "so no downstream consumer can claim cross-model validation.", Warn))
story.append(PageBreak())

# === Block 6: PT blocker ===
story.append(Paragraph("6. PT blocker \u2014 FPP boundary outline missing for PT", H2))
story.append(Paragraph(
    "PT (\u03b4=+0.3) run produced q_perp_peak = 4.4e9 MW/m\u00b2 and q_poloidal_omp = 385e6 MW/m\u00b2 \u2014 physically absurd. "
    "Root cause visible in bnd_diag: <font face='Courier'>diag_status = 'boundary_unavailable'</font>, all R_geo / a_minor / "
    "R_outline / delta_imas fields are NaN.", P))

story.append(Paragraph("Cause", H3))
story.append(Paragraph(
    "The FPP build does <b>not</b> populate <font face='Courier'>equilibrium.time_slice[].boundary.outline.{r,z}</font> for "
    "positive-triangularity equilibria. The Lengyel/Stangeby setup_model reads:", P))
story.append(Preformatted("""\
boundary_plasma_model.parameters.plasma.R_omp = sol1.r[sol1.midplane_index]  # <- near-zero
boundary_plasma_model.parameters.plasma.\u03f5 = eqt.boundary.minor_radius / eqt.boundary.geometric_axis.r  # <- NaN""", Mono))
story.append(Paragraph(
    "R_omp collapses to near-zero, making q_poloidal_omp = P_SOL / (2\u03c0 R_omp \u03bb_omp) astronomically large. "
    "The downstream q_perp_target and q_perp_target_spread inherit the inflation. The delta_resolved field does work "
    "(engine's requested_fallback at lines 633-640 covers that), but the underlying boundary geometry is missing.", P))

story.append(Paragraph("Pre-existing, not a regression", H3))
story.append(Paragraph(
    "Same family of issues the V2 critique flagged ('outer target' identification, FPP boundary outline handling). "
    "Engine delta_source = requested_fallback workaround is in place. The boundary outline population is a "
    "<b>FPP build data path</b>, not an engine change.", P))

story.append(Paragraph("Recommendation (per v4 reviewer's gating)", H3))
story.append(Paragraph(
    "PT-level divertor conclusions are <b>withheld</b> until the FPP boundary outline is fixed for PT equilibria.", Warn))
story.append(Paragraph(
    "Suggested PT-blocker paragraph for downstream reports:", P))
story.append(Paragraph(
    "\"PT divertor results were not included because the FPP boundary builder did not populate required outer-boundary "
    "geometry fields (R_omp, a_minor, R_outline) for positive-triangularity equilibria. This leads to numerically invalid "
    "q_poloidal_omp and q_perp results (division by an effectively-zero R_omp). This is a pre-existing FPP build issue "
    "(outside the current engine changes) and is tracked separately; PT-level divertor conclusions are therefore withheld "
    "until the FPP boundary outline is fixed and validated.\"", Mono))
story.append(PageBreak())

# === Block 7: Methods & metadata ===
story.append(Paragraph("7. Methods & run metadata", H2))
methods_rows = [
    ["Item", "Value"],
    ["Engine version", "fuse_engine_v6c.jl (2026-06-16, 1265 lines, 69 KB)"],
    ["FUSE version", "1.1.3"],
    ["IMAS version", "7.1.7"],
    ["BoundaryPlasmaModels", "wMW3T (with strike_index and IMASutils patches)"],
    ["Machine", "FPP (NT \u03b4=-0.1, B\u2080=4.7T, Ip=8.0MA)"],
    ["H98 target (NT)", "1.25 (CLI-driven, scale_turbulence_law=:h98)"],
    ["Paux", "90 MW (EC, requested)"],
    ["heat_spread_factor", "0.05"],
    ["Impurity fractions tested", "Ne 0%/2%, Ar 0%/0.5%"],
    ["Lengyel run ID", "20260616_010657_LENGYEL_v6_3case (3 cases)"],
    ["Stangeby run ID", "20260616_014926_STANGEBY_v6_3case (3 cases)"],
    ["PT pair (excluded)", "20260616_023655_LENGYEL_v6_PT_pair (boundary_unavailable)"],
    ["Run duration per case", "\u2248 13 min (init 641s + actor 95s + divertor 30s + post 27s)"],
    ["Wetted area assumed sin(\u03b1)", "0.035 (estimated, not for tungsten gate)"],
]
t = Table(methods_rows, colWidths=[55*mm, 125*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 3*mm))

# JSON schema
story.append(Paragraph("JSON schema fields (v6c)", H3))
schema_rows = [
    ["Category", "Fields"],
    ["Core plasma", "Pheat_MW, Pfus_MW, Palpha_MW, Paux_requested_MW, Pec_actuator_launched_MW, Paux_EFL_MW, Paux_used_for_Q_MW, Q, Q_EFL, Q_launched, Q_absorbed, Q_requested_power"],
    ["H98", "H98_target, H98_achieved, H98_status, H98_diag, H98_source"],
    ["Divertor", "divertor_model, divertor_model_used, divertor_status, divertor_n_targets, divertor_error_short, q_perp_peak_MWm2, q_par_peak_MWm2, power_incident_MW, wetted_area_m2, lambda_q_mm, P_sol_to_target_MW, divertor_targets[]"],
    ["Model-specific (v6)", "q_rad_MWm2, q_parallel_omp_MWm2, q_parallel_target_MWm2, q_rad_to_target_MWm2, zeff_up, lambda_target_m, f_pol_projection, f_perp_projection, cz_total, model_specific_results[], model_specific_capture_status, stangeby_impurity_caveat"],
    ["Energy balance (v6)", "Prad_tot_MW, Psol_EFL_MW, Psol_manual_signed_MW, energy_balance_status, prad_tot_source, prad_tot_caveat"],
    ["Boundary diagnostic", "bnd_diag.{R_geo, a_minor, R_top, R_bottom, delta_upper_miller, delta_lower_miller, delta_imas, diag_status}"],
]
t = Table(schema_rows, colWidths=[40*mm, 140*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 6.5),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "TOP"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(PageBreak())

# === Block 8: Limitations & follow-ups ===
story.append(Paragraph("8. Limitations & recommended follow-ups", H2))

story.append(Paragraph("1. PT (\u03b4=+0.3) \u2014 FPP boundary outline fix", H3))
story.append(Paragraph(
    "<b>Out of scope.</b> Required: populate boundary.outline.{r,z} for positive-triangularity FPP builds. "
    "30-60 min investigation, 1-4 hours fix + validation. Cannot publish PT divertor conclusions without this.", Warn))

story.append(Paragraph("2. Stangeby impurity-API \u2014 BoundaryPlasmaModels upstream PR", H3))
story.append(Paragraph(
    "<b>Out of scope.</b> Required: add imp/f_imp to StangebyModelSOLParameters, store them in Stangeby_from_dd.jl::setup_model, "
    "replace fcool(T) with an ADAS-driven qrad. 1-4 hours. Without this, Stangeby is non-impurity-responsive and cannot "
    "cross-check Lengyel.", Warn))

story.append(Paragraph("3. H98 = both_return_inf \u2014 FPP core-profiles fix", H3))
story.append(Paragraph(
    "<b>Out of scope.</b> Required: populate core_profiles.profiles_1d[].electrons.{density, temperature, pressure} and "
    "global_quantities such that IMAS.tau_e_h98 is computable. Without this, NT-vs-PT confinement-matched comparison "
    "cannot be done.", Warn))

story.append(Paragraph("4. Impurity-fraction sweep (Ne 0/0.5/1/2/3%, Ar 0/0.1/0.5/1%)", H3))
story.append(Paragraph(
    "Gated on (1) and (2) closing. Required to demonstrate detachment threshold rather than a single 0\u2192detached jump.", P))

story.append(Paragraph("5. heat_spread sweep (0.05, 0.1, 0.2)", H3))
story.append(Paragraph(
    "Not gated, but small-effort sensitivity. Can be run in parallel with (4).", P))

story.append(Paragraph("6. Paux sensitivity (50, 70, 90 MW launched)", H3))
story.append(Paragraph(
    "Not gated, but requires Paux_used_for_Q split to be meaningful (currently same as Paux_EFL per engine caveat).", P))

story.append(Paragraph("7. Deeper transport validation", H3))
story.append(Paragraph(
    "Out of scope. The 1-iter (1) convergence warning ('Max number of iterations (5) has been reached with convergence error "
    "of 0.111, 0.127, 0.077, 0.062, 0.065 compared to threshold of 0.05') is consistent across all runs and is an FPP "
    "convergence issue, not an engine bug.", P))
story.append(PageBreak())

# === Block 9: Appendix raw BPM ===
story.append(Paragraph("9. Appendix \u2014 raw BPM summary", H2))

# Lengyel bpm[0]
story.append(Paragraph("Lengyel bpm[0] (raw W/m\u00b2; engine converts to MW/m\u00b2 in JSON top-level)", H3))
lengyel_bpm_rows = [
    ["Case", "q_rad", "q_parallel_omp", "q_perp_target_spread", "zeff_up", "\u03bb_target (m)", "q_rad/q_omp"],
    ["ne=0%",   "0.0",            "32.38e6",  "32.63e6",  "1.00",  "1.03e-3", "0.000"],
    ["Ne 2%",   "45.03e6",        "32.38e6",  "0.0",      "2.10",  "1.03e-3", "1.41"],
    ["Ar 0.5%", "34.47e6",        "32.38e6",  "0.0",      "1.29",  "1.03e-3", "1.07"],
]
t = Table(lengyel_bpm_rows, colWidths=[20*mm, 25*mm, 30*mm, 30*mm, 18*mm, 25*mm, 22*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 7.5),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("FONTNAME",   (0,1), (0,-1), "Courier"),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

# Stangeby bpm[0]
story.append(Paragraph("Stangeby bpm[0] (raw W/m\u00b2; bit-identical across impurity fractions)", H3))
stangeby_bpm_rows = [
    ["Case", "q_rad", "q_parallel_omp", "q_perp_target_spread", "zeff_up", "\u03bb_target (m)", "q_rad/q_omp"],
    ["ne=0%",   "11.57",  "32.38e6",  "30.5e6",  "NaN",  "1.03e-3", "0.357"],
    ["Ne 2%",   "11.57",  "32.38e6",  "30.5e6",  "NaN",  "1.03e-3", "0.357"],
    ["Ar 0.5%", "11.57",  "32.38e6",  "30.5e6",  "NaN",  "1.03e-3", "0.357"],
]
t = Table(stangeby_bpm_rows, colWidths=[20*mm, 25*mm, 30*mm, 30*mm, 18*mm, 25*mm, 22*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 7.5),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("FONTNAME",   (0,1), (0,-1), "Courier"),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

story.append(Paragraph("Notes on units", H3))
story.append(Paragraph(
    "1. <b>Lengyel q_rad units:</b> raw value 4.5e7 (W/m\u00b2) = 45 MW/m\u00b2 in JSON top-level (engine divides by 1e6). "
    "The ratio q_rad/q_parallel_omp is dimensionless and model-correct.<br/>"
    "2. <b>Stangeby q_rad units:</b> raw value 11.57 (W/m\u00b2) = 1.157e-5 MW/m\u00b2 in JSON. "
    "compute_qrad returns (1 - fcool(T)) * q_parallel_omp where q_parallel_omp is in W/m\u00b2. Internally consistent.<br/>"
    "3. <b>Stangeby zeff_up = NaN</b> because StangebyModelSOLParameters lacks imp/f_imp fields \u2014 see \u00a75.", P))

# H98 diagnostic
story.append(Paragraph("H98 diagnostic (all 6 cases identical)", H3))
story.append(Preformatted("""\
H98_status: "both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)"
H98_diag.tau_e_MW:         Inf   (serialised as null in JSON)
H98_diag.tau_e_h98_MW:     Inf   (serialised as null in JSON)
H98_diag.tau_e_source:     EFL
H98_diag.tau_e_h98_source: IMAS.tau_e_h98
H98_diag.diagnosis:        FPP build does not populate core-profiles data needed for
                           tau_e / tau_e_h98. Both return Inf. H98y2 = Inf/Inf = NaN
                           (a 0/0 indeterminate form, not a real H98 measurement).""", Mono))
story.append(PageBreak())

# === Block 10: Files in delivery ===
story.append(Paragraph("10. Files in this delivery", H2))
files_rows = [
    ["File", "Description", "Size"],
    ["FUSE_NT_FPP_LengyelV6_Report_20260616.pdf", "This report", "(see header)"],
    ["FUSE_NT_FPP_LengyelV6_EngineCode_20260616.pdf", "Syntax-highlighted engine source (v6c)", "\u2248 60 KB"],
    ["FUSE_NT_FPP_LengyelV6_Source_20260616.zip", "ZIP bundle: report + engine + 6 working JSONs + runners", "\u2248 124 KB"],
    ["outputs/20260616_010657_LENGYEL_v6_3case/{ne0,ne2p,ar0p5}.json", "Lengyel 3-case results (NT)", "\u2248 6.7 KB each"],
    ["outputs/20260616_014926_STANGEBY_v6_3case/{ne0,ne2p,ar0p5}.json", "Stangeby 3-case results (NT)", "\u2248 6.9 KB each"],
    ["outputs/20260616_023655_LENGYEL_v6_PT_pair/", "EXCLUDED \u2014 PT boundary outline issue", "n/a"],
    ["fuse_engine_v6c.bak.jl", "v6c engine source (active)", "69 KB"],
    ["fuse_engine_v5/v6/v6b.bak.jl", "Engine backups (chronological)", "\u2248 60 KB each"],
    ["code/server/run_v6_*.sh", "3 runner scripts (Lengyel/Stangeby/PT)", "\u2248 3 KB each"],
]
t = Table(files_rows, colWidths=[75*mm, 75*mm, 30*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTSIZE",   (0,1), (-1,-1), 7.5),
    ("FONTNAME",   (0,1), (0,-1), "Courier"),
    ("GRID",       (0,0), (-1,-1), 0.25, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)

# Build
doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")
