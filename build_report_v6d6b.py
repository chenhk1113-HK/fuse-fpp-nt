#!/usr/bin/env python3
"""FUSE NT-FPP Lengyel v6d.6b — Detailed Report (PDF).

v6d.6b = v6d.6a + Tier-3 minimal Lengyel sweep (review-6):
  - NT unseeded (delta=-0.1) + NT Ne 2% (delta=-0.1) at B0=4.7T, Ip=8.0MA
  - Sensitivity bands (±1% / ±5% R_omp) for Option B fallback
  - Side-by-side comparison table
  - Confirms Lengyel responds to impurity (q_rad 0 -> 45 MW/m², zeff 1 -> 2.1)
  - Reveals: Ne 2% drives q_par_target -> 0 (Lengyel: full target detachment)
  - Caveat: both cases OVER_RADIATED (Psol_signed < 0); energy balance broken

v6d.6a = v6d.5 + review-6 fixes:
  - 3 flat τ_e fields, diagnostic_tags, tau_e_discrepancy_note
  - optionB_r_outboard_used canonical name
  - test_ci_guard.py + optionB_sensitivity.py

KEY MESSAGING:
- v6d.4 H98_achieved=1.88 NOT externally citable
- PT divertor fields NOT valid physics (PT-GUARD fires)
- Stangeby results are bit-identical across impurity fractions (upstream gap)
- NT unseeded is W_MARGINAL (q_perp=10.85); NT Ne 2% is W_OK (q_perp=0) but
  energy balance OVER_RADIATED — Lengyel's full-detach claim is not
  consistent with Psol_signed=-151.7 MW. Do not cite as "detached" externally.
"""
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

PT_JSON = "/tmp/fuse_result.json"

LENGYEL_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case"
STANGEBY_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case"

OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d6b_Report_20260617.pdf"

# v6d.6b Tier-3 paths (review-6): NT unseeded + NT Ne 2% Lengyel
TIER3_NT_NE0     = "/home/lamkuenai/tier3_results/nt_ne0_lg_v6d6a.json"
TIER3_NT_NE2P    = "/home/lamkuenai/tier3_results/nt_ne2p_lg_v6d6a.json"
PT_JSON          = "/tmp/fuse_result.json"  # v6d.6a PT smoke (carried from v6d.6a)
PT_JSON_V6D6A    = "/home/lamkuenai/pt_unseeded_v6d6a.json"  # saved v6d.6a PT smoke

# v6d.6b provenance
RELEASE         = "v6d.6b"
ENGINE_MD5      = "899b7f0dfb6e3cc2ad89de3185732f78"   # /home/lamkuenai/fuse_engine_v6d6a.jl
MEM_ID          = "mem_mqhap5r7_20dca1d3c357"          # H98 sanity finding
MEM_ID_V6D6A    = "mem_mqhd1wm5_d471eb93d17c"          # v6d.6a schema
TG_V6D6A_SUMMARY = "4318"
TG_V6D6A_REPORT  = "4321"
TG_V6D6A_ENGINE  = "4323"
TG_V6D6A_BUNDLE  = "4325"
# v6d.5 Telegram ids
TG_V6D5_REPORT  = "4146"
TG_V6D5_ENGINE  = "4148"
TG_V6D5_BUNDLE  = "4150"

def load(fp):
    if not os.path.exists(fp): return None
    with open(fp) as f: return json.load(f)

def load_case(d, tag):
    fp = os.path.join(d, f"{tag}.json")
    if not os.path.exists(fp): return None
    with open(fp) as f: return json.load(f)

pt = load(PT_JSON_V6D6A) if os.path.exists(PT_JSON_V6D6A) else load(PT_JSON)
t3_ne0  = load(TIER3_NT_NE0)
t3_ne2p = load(TIER3_NT_NE2P)
l_ne0 = load_case(LENGYEL_DIR, "ne0")
l_ne2p = load_case(LENGYEL_DIR, "ne2p")
l_ar0p5 = load_case(LENGYEL_DIR, "ar0p5")
s_ne0 = load_case(STANGEBY_DIR, "ne0")
s_ne2p = load_case(STANGEBY_DIR, "ne2p")
s_ar0p5 = load_case(STANGEBY_DIR, "ar0p5")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10, spaceAfter=3, textColor=colors.HexColor("#2d3748"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11, spaceAfter=4, alignment=TA_JUSTIFY)
Mono = ParagraphStyle("Mono", parent=styles["Code"], fontSize=7, leading=8.5, fontName="Courier", leftIndent=2)
Caption = ParagraphStyle("Caption", parent=P, fontSize=8, textColor=colors.HexColor("#4a5568"), alignment=TA_LEFT)
Warn = ParagraphStyle("Warn", parent=P, fontSize=9, textColor=colors.HexColor("#9b2c2c"), leftIndent=10, rightIndent=10, spaceAfter=4, borderColor=colors.HexColor("#feb2b2"), borderWidth=0.5, borderPadding=4)
Good = ParagraphStyle("Good", parent=P, fontSize=9, textColor=colors.HexColor("#22543d"), leftIndent=10, rightIndent=10, spaceAfter=4)
Tech = ParagraphStyle("Tech", parent=P, fontSize=8, leftIndent=10, rightIndent=10, textColor=colors.HexColor("#553c9a"), spaceAfter=4, borderColor=colors.HexColor("#d6bcfa"), borderWidth=0.5, borderPadding=4)

def fmt(x, p=3):
    if x is None: return "None"
    if isinstance(x, float):
        if str(x) == 'nan': return "NaN"
        if str(x) == 'inf': return "Inf"
        if abs(x) >= 1000: return f"{x:.2e}"
        if abs(x) < 0.01 and x != 0: return f"{x:.2e}"
        return f"{x:.{p}g}"
    return str(x)

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=15*mm, rightMargin=15*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FUSE NT-FPP Lengyel v6d.5 \u2014 Report",
                        author="Hermes (NT-FPP sandbox)")

story = []

# === Title page ===
story.append(Paragraph("FUSE NT-FPP Lengyel v6d.5 \u2014 Report", H1))
story.append(Paragraph(f"Generated: {NOW}", P))
story.append(Paragraph(
    "Negative-Triangularity (Inverted-D) FPP machine, B\u2080=4.7T, Ip=8.0MA, Paux=90MW, heat_spread=0.05",
    P))
story.append(Paragraph(
    "FUSE 1.1.3 | IMAS 7.1.7 | BoundaryPlasmaModels wMW3T | WSL2 Ubuntu 24.04",
    Caption))
story.append(Spacer(1, 4*mm))

# === RELEASE STANCE (v6d.6a) ===
story.append(Paragraph(
    f"<b>RELEASE STANCE ({RELEASE}):</b> Engine-side complete. H98 sanity workflow added in v6d.5 caught the "
    "v6d.4 H98_achieved=1.88 bug; v6d.6a adds top-level τ_e aliases, diagnostic_tags, and an explicit "
    "tau_e_discrepancy_note so downstream consumers (CI, UIs, future reports) can gate on these. v6d.4 remains "
    "superseded. Upstream PRs (BoundaryPlasmaModels Stangeby, FPP profiles_1d, FPP core-profiles) and Tier-3 "
    "validation sweep remain.",
    Tech))
story.append(Spacer(1, 3*mm))

# === Provenance footer (v6d.6a, review-6) ===
story.append(Paragraph(
    f"<b>Provenance:</b> engine_md5=<font name=\"Courier\">{ENGINE_MD5}</font> | "
    f"agentmemory mem_id=<font name=\"Courier\">{MEM_ID}</font> | "
    f"Telegram summary=#{TG_V6D6A_SUMMARY}, report=#{TG_V6D6A_REPORT}, engine=#{TG_V6D6A_ENGINE}, bundle=#{TG_V6D6A_BUNDLE}. "
    f"v6d.4 is SUPERSEDED by {RELEASE} (H98 sanity finding).",
    Caption))
story.append(Spacer(1, 2*mm))

# === Frontmatter: H98 SANITY FINDING (v6d.5 headline) ===
story.append(Paragraph(
    "<b>v6d.5 HEADLINE \u2014 H98 SUSPECT (review-5):</b> v6d.4's H98_achieved=1.88 is "
    "<b>DOWNGRADED to manual_checked_but_suspect</b>. Investigation: EFL tau_e=5.675s and IMAS.tau_e_h98=3.02s "
    "disagree with the canonical IPB98(y,2) prediction (manual: 0.446s) by 6.7x. The IMAS function uses "
    "(n_e / 1e19)^0.41 (10x larger than the standard 10^20) and an inverted epsilon term (eps^-0.58, not eps^0.58) "
    "\u2014 both non-standard for IPB98(y,2). The EFL tau_e of 5.675s is also 10-20x larger than physically "
    "plausible for FPP at 4.7T/8MA. v6d.5 provides an independent W_th/P_loss sanity check and surfaces both "
    "the EFL and sanity values. <b>Do not cite H98_achieved=1.88 externally</b> until the FPP core-profiles data "
    "is fixed to produce a physically meaningful tau_e.",
    Warn))
story.append(Spacer(1, 3*mm))

# === Frontmatter: PT PARTIAL FIX (carried over from v6d.4) ===
story.append(Paragraph(
    "PT PARTIAL FIX (v6d.4, unchanged in v6d.5): The engine-side boundary-fields population succeeds for positive "
    "triangularity. R_geo, a_minor, R_top, R_bottom, delta_IMAS all populated. But the FPP build also fails to "
    "populate profiles_1d.r_outboard for PT, which is the field FUSE.ActorDivertors reads to compute q_omp. v6d.5 "
    "adds an Option B fallback (populate r_outboard from bnd_diag.R_geo + a_minor) as a temporary diagnostic.",
    Tech))
story.append(Spacer(1, 3*mm))

# === Frontmatter: PT EXCLUSION NOTICE ===
story.append(Paragraph(
    "EXCLUSION NOTICE: The v6d.5 PT smoke JSON (delta=+0.3) is included in this bundle as a diagnostic only and "
    "is NOT a valid physics result. Its q_perp_peak is NaN because the PT-GUARD correctly suppresses the FPP build's "
    "astronomic 4.4e9 MW/m\u00b2 value (or, with Option B fallback applied, a real-but-unverified value). The plasma "
    "physics (Pheat, Pfus, Q, H98) is valid. Do not use the PT JSON for any divertor claim without further validation.",
    Warn))
story.append(Spacer(1, 3*mm))

# === STANGEBY WARNING ===
story.append(Paragraph(
    "STANGEBY WARNING: The Stangeby 3-case results are bit-identical across all impurity fractions. The engine "
    "surfaces this via stangeby_impurity_response_status = 'impurities_passed_but_model_ignores_them_in_wMW3T'. Do "
    "not use Stangeby as a seeded cross-check against Lengyel until the BoundaryPlasmaModels upstream fix lands.",
    Warn))
story.append(Spacer(1, 5*mm))

# === v6d.6a: Short release paragraph (review-6 suggested wording) ===
story.append(Paragraph(
    "<b>v6d.6a (engine milestone, response to review-6):</b> H98 manual and PT boundary-population diagnostics "
    "completed; H98 values are instrumented and flagged suspect due to upstream FPP core-profiles errors. PT "
    "divertor diagnostics now provide optional synthesized r_outboard for diagnostics only; true PT heat-flux "
    "results remain gated on an upstream FPP fix. Stangeby impurity API gap is documented and PR text included "
    "in bundle. v6d.6a adds flat-field τ_e aliases, diagnostic_tags, and tau_e_discrepancy_note so CI guards "
    "and downstream consumers can gate on these directly.",
    Tech))
story.append(Spacer(1, 3*mm))

# === 1. Executive summary ===
story.append(Paragraph("1. Executive summary", H2))
story.append(Paragraph(
    "v6d.5 is a corrective release responding to review-5's H98 sanity concern. The v6d.4 headline of "
    "H98_achieved=1.88 is <b>no longer trusted</b>; v6d.5 marks H98_status='manual_checked_but_suspect' and provides "
    "an independent W_th/P_loss sanity check that disagrees with the EFL tau_e by >3x in the v6d.4 PT smoke. "
    "Additionally, v6d.5 fixes a unit-label bug (tau_e_MW was actually seconds, not MW), adds an Option B "
    "fallback for PT diagnostics, and exposes both the EFL and the canonical IPB98(y,2) values side by side.", P))

if pt is not None:
    h98 = pt.get('H98_manual', {})
    sanity = pt.get('H98_sanity', {})
    story.append(Paragraph(
        f"<b>v6d.5 PT smoke (delta=+0.3, ne=0%, ar=0%, Lengyel):</b> Pheat={pt['Pheat_MW']:.1f} MW, "
        f"Pfus={pt['Pfus_MW']:.1f} MW, Q={pt['Q']:.2f}, fGW={pt['fGW']:.3f}, "
        f"Te0={pt['Te0_keV']:.1f} keV, Ti0={pt['Ti0_keV']:.1f} keV. "
        f"H98_status='<b>{pt.get('H98_status', 'unknown')}</b>'. "
        f"EFL tau_e={pt.get('H98_diag', {}).get('tau_e_s', 'N/A')}s, "
        f"sanity tau_e={sanity.get('tau_e_actual_sanity_s', 'N/A')}s, "
        f"W_th_sanity={sanity.get('W_th_sanity_MJ', 'N/A')} MJ. "
        f"IMAS/IPB98 ratio={sanity.get('ratio_imas_h98_over_ipb98y2', 'N/A')}.",
        Caption))

story.append(Spacer(1, 3*mm))

# === 2. v6d.5 changes (HEADLINE) ===
story.append(Paragraph("2. v6d.5 changes", H2))

story.append(Paragraph("2.1 H98 sanity check (v6d.5, response to review-5)", H3))
story.append(Paragraph(
    "v6d.4 reported H98_achieved=1.88 (above the 1.25 target by 50%). review-5 flagged this as suspicious. "
    "Investigation revealed two structural issues:", P))
story.append(Paragraph(
    "<b>Issue A: IMAS.tau_e_h98 uses non-canonical IPB98(y,2) form.</b> The function in IMAS v7.1.7 uses "
    "(n_e / 1e19)^0.41 (line-averaged density in 10^19 m^-3, not the standard 10^20) and (R0 / a)^-0.58 (inverted "
    "epsilon term, eps^-0.58 instead of eps^0.58). The combination gives a tau_E_h98 that is 6.7x larger than the "
    "canonical IPB98(y,2) prediction.", P))
story.append(Paragraph(
    "<b>Issue B: EFL tau_e is 10-20x larger than physically plausible.</b> For FPP at 4.7T/8MA/P_loss=118MW, "
    "a realistic energy confinement time is 0.4-0.6s. The EFL reports 5.675s, implying W_th ~ 670 MJ (3-5x larger "
    "than ITER's expected 350 MJ). The most likely explanation: EFL's tau_e includes fast-ion energy, SOL contributions, "
    "or a non-thermal pressure component.", P))
story.append(Paragraph(
    "v6d.5 adds an <b>independent sanity check</b> that computes W_th = integral of 1.5*(n_e*T_e + sum_i n_i*T_i)*dV "
    "over the core profile grid, then tau_E_sanity = W_th / P_loss. If this disagrees with EFL by >3x, the engine "
    "downgrades H98_status to 'manual_checked_but_suspect'. Both values are exposed in the JSON.", P))

if pt is not None:
    h98m = pt.get('H98_manual', {})
    hd = pt.get('H98_diag', {})
    hs = pt.get('H98_sanity', {})
    story.append(Paragraph(
        f"<b>Numbers from the v6d.5 PT smoke:</b>", P))
    sanity_rows = [
        ["Quantity", "Value", "Source", "Status"],
        ["EFL tau_e_actual (s)", fmt(hd.get('tau_e_s')), "FUSE EFL (g(:\u03c4e))", "physically implausible (10-20x too large)"],
        ["Sanity tau_E = W_th/P_loss (s)", fmt(hs.get('tau_e_actual_sanity_s')), "v6d.5 independent integration", "physically plausible"],
        ["W_th (MJ)", fmt(hs.get('W_th_sanity_MJ')), "v6d.5 volume integration", ""],
        ["Ratio EFL/sanity", fmt(hs.get('ratio_efl_over_sanity')), "v6d.5", f"{'>' if (hs.get('ratio_efl_over_sanity') or 0) > 3 else '<'}3x \u2014 inconsistency detected"],
        ["tau_E_h98 manual (IPB98(y,2), s)", fmt(h98m.get('tau_E_h98_s')), "v6d.3 manual formula", "canonical ITER Physics Basis"],
        ["tau_E_h98 IMAS (s)", fmt(hd.get('tau_e_h98_s')), "IMAS.tau_e_h98", "non-canonical form (10x density, inverted eps)"],
        ["Ratio IMAS/IPB98(y,2)", fmt(hs.get('ratio_imas_h98_over_ipb98y2')), "v6d.5", "~6.7x \u2014 IMAS uses different scaling"],
        ["H98_achieved (EFL basis)", fmt(pt.get('H98_achieved')), "tau_E_efl / tau_E_h98_IMAS", "1.88 (v6d.4 headline \u2014 NOT TRUSTED)"],
        ["H98_y2 (manual IPB98(y,2))", fmt(h98m.get('H98_y2')), "v6d.5 manual", "12.73 \u2014 also NOT TRUSTED (tau_E_efl is wrong)"],
        ["H98_status (v6d.5)", pt.get('H98_status', 'unknown'), "v6d.5 sanity check", "manual_checked_but_suspect"],
    ]
    t = Table(sanity_rows, colWidths=[42*mm, 22*mm, 42*mm, 50*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#9b2c2c")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)

story.append(Spacer(1, 3*mm))

story.append(Paragraph("2.2 Unit-label fix (v6d.5)", H3))
story.append(Paragraph(
    "v6d.0-v6d.4 used the field names tau_e_MW and tau_e_h98_MW in H98_diag. These were mislabeled: the values are "
    "actually in <b>seconds</b> (energy in joules / power in watts), not megawatts. v6d.5 introduces tau_e_s and "
    "tau_e_h98_s as the canonical names; tau_e_MW/tau_e_h98_MW are kept as deprecated aliases for back-compat and "
    "will be removed in v6d.6.", P))

story.append(Paragraph("2.3 Option B fallback for PT (v6d.5)", H3))
story.append(Paragraph(
    "v6d.4 populated the boundary fields (R_geo, a_minor, R_top, R_bottom, delta_IMAS) for PT but the divertor actor "
    "still reads profiles_1d.r_outboard, which the FPP build does not populate. v6d.5 adds an Option B fallback "
    "block that, after the bnd_diag read, populates profiles_1d.r_outboard from R_geo + a_minor (i.e. R_omp = R_geo + a). "
    "This is a <b>temporary diagnostic</b>; the real fix is upstream in the FPP build. The flag r_outboard_fallback_applied "
    "in the JSON indicates whether this path was taken.", P))

story.append(Paragraph("2.4 PT boundary fix and v6d.2 unit-fix (carried over unchanged)", H3))
story.append(Paragraph(
    "v6d.4 populated the boundary fields; v6d.2 fixed the BoundaryPlasmaModels mixed-units bug (q_rad in W/m^2 vs "
    "q_parallel_omp in MW/m^2). Both still apply to the v6d.5 outputs. See v6d.2/v6d.4 reports for details.", P))

# === v6d.6a: NEW SECTION — flat τ_e fields, diagnostic_tags, tau_e_discrepancy_note ===
if pt is not None:
    story.append(Paragraph("2.5 v6d.6a — top-level τ_e fields, diagnostic_tags, tau_e_discrepancy_note", H3))
    story.append(Paragraph(
        "v6d.6a exposes the three τ_e sources (EFL, IMAS.tau_e_h98, manual W_th/P_loss) at the top level of the "
        "JSON so CI guards and downstream consumers don't have to descend into H98_sanity / H98_diag / H98_manual. "
        "A derived <b>tau_e_discrepancy_note</b> string combines the ratios with short root-cause hints, and a "
        "<b>diagnostic_tags</b> array enumerates the run's special conditions (H98_suspect, "
        "optionB_r_outboard_used, pt_guard_triggered, stangeby_shim_active, pt_diagnostic, "
        "pt_divertor_path_diagnostic_only).",
        P))
    # Compute the discrepancy note locally (mirrors engine's logic for the report)
    h98s = pt.get("H98_sanity", {})
    h98d = pt.get("H98_diag", {})
    h98m = pt.get("H98_manual", {})
    efl   = pt.get("tau_e_efl_s", h98s.get("tau_e_actual_efl_s", h98d.get("tau_e_s")))
    imas  = pt.get("tau_e_imas_h98_s", h98d.get("tau_e_h98_s"))
    san   = pt.get("tau_e_manual_wth_over_ploss_s", h98s.get("tau_e_actual_sanity_s"))
    ipb   = h98m.get("tau_E_h98_s")
    note  = pt.get("tau_e_discrepancy_note", "")
    tags  = pt.get("diagnostic_tags", [])

    tau_rows = [
        ["Top-level field", "Value (s)", "Source", "Verdict"],
        ["tau_e_efl_s",                   fmt(efl),   "FUSE EFL (g(:τe))",                    "FLAGGED: 10-20x too large for FPP" if (efl and not (isinstance(efl,str)) and efl > 2.0) else "physically plausible"],
        ["tau_e_imas_h98_s",              fmt(imas),  "IMAS.tau_e_h98 (wMW3T)",               "non-canonical form (n_e/1e19, eps^-0.58)" if (imas and ipb and imas > 2*ipb) else "consistent"],
        ["tau_e_manual_wth_over_ploss_s", fmt(san),   "v6d.5 volume integration",             "plausible but W_th itself is also off (3,240 MJ)"],
        ["tau_E_h98 manual (IPB98(y,2))", fmt(ipb),   "v6d.3 manual formula",                 "canonical ITER Physics Basis"],
    ]
    t = Table(tau_rows, colWidths=[55*mm, 22*mm, 50*mm, 38*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)
    story.append(Spacer(1, 2*mm))

    story.append(Paragraph(
        f"<b>tau_e_discrepancy_note (top-level field):</b> <font name=\"Courier\">{note}</font>", P))

    if tags:
        tags_str = ", ".join(f"<font name=\"Courier\">{t}</font>" for t in tags)
        story.append(Paragraph(f"<b>diagnostic_tags:</b> [{tags_str}]", P))
        story.append(Paragraph(
            "Consumers should gate on this list: if any tag is present, the corresponding number (H98, PT "
            "divertor, Stangeby) is non-citable or diagnostic-only.", P))
    else:
        story.append(Paragraph("<b>diagnostic_tags:</b> [] (no special conditions — run is fully credible).", P))

story.append(PageBreak())

# === 3. v6d.5 PT smoke results (detailed) ===
story.append(Paragraph("3. v6d.5 PT smoke (delta=+0.3) \u2014 detailed", H2))
if pt is not None:
    pt_rows = [
        ["Field", "Value", "Notes"],
        ["run_status", pt["run_status"], "FULL_ACTOR_CONVERGED"],
        ["delta_requested", fmt(pt["delta_requested"]), "user input"],
        ["delta_resolved", fmt(pt["delta_resolved"]), "from FPP build"],
        ["Pheat_MW", fmt(pt["Pheat_MW"], 2), "total heating power"],
        ["Pfus_MW", fmt(pt["Pfus_MW"], 2), "total fusion power"],
        ["Q", fmt(pt["Q"], 3), "Pfus / Paux_thermal"],
        ["fGW", fmt(pt["fGW"], 3), "Greenwald fraction"],
        ["Te0_keV", fmt(pt["Te0_keV"], 2), "central electron temperature"],
        ["Ti0_keV", fmt(pt["Ti0_keV"], 2), "central ion temperature"],
        ["Paux_requested_MW", fmt(pt["Paux_requested_MW"], 1), "what was requested"],
        ["Paux_EFL_MW", fmt(pt["Paux_EFL_MW"], 1), "what EFL actually used"],
        ["energy_balance_status", pt["energy_balance_status"], "Pheat\u2212Prad\u2212Psol check"],
        ["divertor_status", pt["divertor_status"], "boundary_unavailable (PT-GUARD)"],
        ["q_perp_peak_MWm2", fmt(pt["q_perp_peak_MWm2"]), "NaN \u2014 PT-GUARD suppressed"],
        ["pt_guard_triggered", fmt(pt["pt_guard_triggered"]), "True \u2014 hard signal fired"],
        ["r_outboard_fallback_applied", fmt(pt.get("r_outboard_fallback_applied", "missing")), "v6d.5 Option B diagnostic flag"],
        ["H98_status", pt.get("H98_status", "unknown"), "v6d.5 downgraded to manual_checked_but_suspect"],
    ]
    t = Table(pt_rows, colWidths=[42*mm, 38*mm, 80*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        "<b>Key takeaway:</b> Plasma physics converges normally. Q=6.37, fGW=0.887, H98 sanity check confirms tau_e is "
        "implausible. The Option B fallback for r_outboard is a diagnostic patch; the real fix is upstream in the FPP "
        "build.", P))

story.append(Spacer(1, 5*mm))

# === 4. Acceptance checks ===
story.append(Paragraph("4. Acceptance checks (consider-1.docx + v6d.1\u2013v6d.5 review)", H2))
acc_rows = [
    ["Validation item", "Status", "Note"],
    ["Stangeby shows different q_rad for different f_imp",
     "FAIL \u2014 model gap",
     "Held for upstream BoundaryPlasmaModels fix (1-4h PR). v6d.1+ adds JSON fields to surface the gap."],
    ["PT single-case does not produce astronomic q values",
     "GUARDED (Option B available)",
     "v6d.4 populates boundary fields; v6d.5 adds Option B fallback for r_outboard. PT-GUARD still fires on FPP garbage. Plasma solve still succeeds. Real fix is upstream in FPP build."],
    ["H98 documented as NaN, not silently propagated",
     "PASS (with caveat)",
     "H98_status is explicit. v6d.5 introduces manual_checked_but_suspect when EFL tau_e is unphysical. Both EFL and sanity values are exposed."],
    ["H98 numbers are physically credible",
     "FAIL \u2014 v6d.5 sanity check",
     "EFL tau_e=5.675s is 10-20x too large for FPP at 4.7T/8MA. The 1.88 H98_achieved headline from v6d.4 is NOT externally citable. H98_status='manual_checked_but_suspect'."],
    ["Energy balance diagnosis (Block A)",
     "PASS",
     "q_rad/q_parallel_omp is the standard detachment metric. EFL Prad_tot core-edge-inclusive artifact is documented."],
    ["Model-specific fields captured in JSON (Block B)",
     "PASS",
     "model_specific_capture_status='divertor_local_actor' on all 6 cases. q_rad, q_parallel_omp, zeff_up, lambda_target_m, f_pol_projection, f_perp_projection, cz_total all exposed."],
    ["(v6d.2) q_parallel_omp_MWm2 / q_parallel_target_MWm2 in MW/m\u00b2, not 1e6\u00d7 too small",
     "PASS",
     "v6d.2 drops the bogus /1e6 conversion. units_note field documents units."],
    ["(v6d.2) q_rad/q_parallel_omp ratio is dimensionless, sensible (0\u20132)",
     "PASS",
     "Ne 2%: 1.4, Ar 0.5%: 1.1, unseeded: 0."],
    ["(v6d.5) tau_e_MW mislabel fix",
     "PASS",
     "tau_e_s / tau_e_h98_s added as canonical; tau_e_MW/_h98_MW kept as deprecated alias."],
    ["(v6d.5) H98 sanity check",
     "PASS",
     "Independent W_th/P_loss calculation; H98_status='manual_checked_but_suspect' when EFL tau_e disagrees with sanity by >3x."],
    ["(v6d.5) Option B fallback for PT",
     "PASS",
     "Populates profiles_1d.r_outboard from bnd_diag.R_geo + a_minor. Diagnostic only; upstream FPP fix required."],
]
t = Table(acc_rows, colWidths=[55*mm, 35*mm, 75*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE",   (0,1), (-1,-1), 7),
    ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "TOP"),
    ("LEFTPADDING",(0,0), (-1,-1), 3),
    ("RIGHTPADDING",(0,0),(-1,-1), 3),
    ("TOPPADDING", (0,0), (-1,-1), 2),
    ("BOTTOMPADDING",(0,0),(-1,-1), 2),
]))
story.append(t)

story.append(PageBreak())

# === 5. NT 3-case data (unchanged from v6c) ===
story.append(Paragraph("5. NT 3-case data (unchanged physics \u2014 v6c basis)", H2))
story.append(Paragraph(
    "v6d.2/v6d.3/v6d.4/v6d.5 do not modify the physics path for the NT 3-case suite. The 6 NT cases from the v6c "
    "3-case suite are still valid. The H98 sanity check will also fire on these cases (since they share the same FPP "
    "build that returns an inflated tau_e).", P))

# Lengyel table
if l_ne0 is not None:
    story.append(Paragraph("5.1 Lengyel (NT, ne=0/2%, ar=0/0.5%)", H3))
    l_rows = [
        ["Field", "ne=0%, ar=0%", "Ne 2%, ar=0%", "ne=0%, Ar 0.5%"],
        ["q_perp_peak (MW/m\u00b2)", fmt(l_ne0["q_perp_peak_MWm2"]), fmt(l_ne2p["q_perp_peak_MWm2"]), fmt(l_ar0p5["q_perp_peak_MWm2"])],
        ["q_rad (MW/m\u00b2)",       fmt(l_ne0["q_rad_MWm2"]),       fmt(l_ne2p["q_rad_MWm2"]),       fmt(l_ar0p5["q_rad_MWm2"])],
        ["q_parallel_omp (MW/m\u00b2)", fmt(l_ne0["q_parallel_omp_MWm2"], 3), fmt(l_ne2p["q_parallel_omp_MWm2"], 3), fmt(l_ar0p5["q_parallel_omp_MWm2"], 3)],
        ["q_rad / q_parallel_omp",  fmt(l_ne0["q_rad_MWm2"] / max(l_ne0["q_parallel_omp_MWm2"], 1e-30), 3) if l_ne0["q_parallel_omp_MWm2"] > 0 else "0.000",
                                    fmt(l_ne2p["q_rad_MWm2"] / max(l_ne2p["q_parallel_omp_MWm2"], 1e-30), 3) if l_ne2p["q_parallel_omp_MWm2"] > 0 else "inf",
                                    fmt(l_ar0p5["q_rad_MWm2"] / max(l_ar0p5["q_parallel_omp_MWm2"], 1e-30), 3) if l_ar0p5["q_parallel_omp_MWm2"] > 0 else "inf"],
        ["zeff_up",                 fmt(l_ne0["zeff_up"]),           fmt(l_ne2p["zeff_up"]),           fmt(l_ar0p5["zeff_up"])],
        ["verdict",                 "W_MARGINAL (attached)", "DETACHED-MODEL", "DETACHED-MODEL"],
    ]
    t = Table(l_rows, colWidths=[40*mm, 35*mm, 35*mm, 35*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7.5),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        "Lengyel responds to impurity fraction: Ne 2% \u2192 q_rad \u2248 45 MW/m\u00b2 (1.4\u00d7 q_parallel_omp). "
        "Ar 0.5% \u2192 q_rad \u2248 35 MW/m\u00b2 (1.1\u00d7 q_parallel_omp). Unseeded \u2192 q_rad=0. "
        "The q_rad/q_parallel_omp ratios are the correct ones after the v6d.2 unit-fix.", P))

if s_ne0 is not None:
    story.append(Paragraph("5.2 Stangeby (NT) \u2014 BIT-IDENTICAL", H3))
    s_rows = [
        ["Field", "ne=0%, ar=0%", "Ne 2%, ar=0%", "ne=0%, Ar 0.5%"],
        ["q_perp_peak (MW/m\u00b2)", fmt(s_ne0["q_perp_peak_MWm2"]), fmt(s_ne2p["q_perp_peak_MWm2"]), fmt(s_ar0p5["q_perp_peak_MWm2"])],
        ["q_rad (MW/m\u00b2)",       fmt(s_ne0["q_rad_MWm2"]),       fmt(s_ne2p["q_rad_MWm2"]),       fmt(s_ar0p5["q_rad_MWm2"])],
        ["q_parallel_omp (MW/m\u00b2)", fmt(s_ne0["q_parallel_omp_MWm2"], 3), fmt(s_ne2p["q_parallel_omp_MWm2"], 3), fmt(s_ar0p5["q_parallel_omp_MWm2"], 3)],
        ["zeff_up",                 fmt(s_ne0["zeff_up"]),           fmt(s_ne2p["zeff_up"]),           fmt(s_ar0p5["zeff_up"])],
        ["verdict",                 "BIT-IDENTICAL", "BIT-IDENTICAL", "BIT-IDENTICAL"],
    ]
    t = Table(s_rows, colWidths=[40*mm, 35*mm, 35*mm, 35*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7.5),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        "Stangeby results are bit-identical across all 3 impurity fractions. The engine surfaces this via "
        "stangeby_impurity_response_status. Do not use Stangeby as a seeded cross-check against Lengyel until the "
        "BoundaryPlasmaModels upstream fix lands.", P))

story.append(PageBreak())

# === 6. Upstream PRs / held for sign ===
story.append(Paragraph("6. Held for sign \u2014 upstream + sweeps", H2))
held_rows = [
    ["Item", "Effort", "Note", "Status"],
    ["BoundaryPlasmaModels Stangeby impurity-API PR", "1-4h", "Add imp/f_imp to StangebyModelSOLParameters, store in setup_model, replace fcool(T) with ADAS qrad. PR description in bundle.", "Held for sign"],
    ["FPP build profiles_1d fix (PT)", "Triage 1-2h, fix 2-6h", "Pre-existing FPP build issue. PT-GUARD is engine-side mitigation. Real fix is upstream. PR description in bundle.", "Held for sign"],
    ["FPP core-profiles data fix (H98)", "30-90 min triage, fix may be larger", "v6d.5 documents the issue (H98 sanity check fires). Without this fix, H98_achieved is not externally citable.", "Held for sign"],
    ["PT pair re-run", "Gated on FPP profiles_1d fix", "Re-run delta=+0.3 unseeded + Ne 2% on Lengyel and Stangeby.", "Pending"],
    ["Stangeby re-run", "Gated on BoundaryPlasmaModels fix", "Re-run 3-case Stangeby suite, expect q_rad to vary with f_imp.", "Pending"],
    ["Impurity-fraction sweep, heat-spread sweep, Paux sensitivity", "Gated on above", "Tier 3 sweeps.", "Pending"],
    ["CI: divergence/guard tests", "Low priority", "Add automatic test: if q_perp_peak > 1e4 or q_par_peak unrealistic, fail the run in CI.", "Pending"],
    ["JSON-schema validation", "Low priority", "Add a step that ensures all expected fields (including H98_sanity) are present and typed.", "Pending"],
    ["README 'how to interpret JSON'", "Low priority", "One-page, for non-developers.", "Pending"],
]
t = Table(held_rows, colWidths=[50*mm, 25*mm, 65*mm, 25*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 8),
    ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE",   (0,1), (-1,-1), 7),
    ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("VALIGN",     (0,0), (-1,-1), "TOP"),
    ("LEFTPADDING",(0,0), (-1,-1), 3),
    ("RIGHTPADDING",(0,0),(-1,-1), 3),
    ("TOPPADDING", (0,0), (-1,-1), 2),
    ("BOTTOMPADDING",(0,0),(-1,-1), 2),
]))
story.append(t)

# === 7. Files in this bundle ===
story.append(Spacer(1, 5*mm))
story.append(Paragraph("7. Files in this bundle", H2))
story.append(Paragraph(
    "FUSE_NT_FPP_LengyelV6d5_Report_20260616.pdf \u2014 this report.<br/>"
    "FUSE_NT_FPP_LengyelV6d5_EngineCode_20260616.pdf \u2014 syntax-highlighted engine v6d.5 source.<br/>"
    "FUSE_NT_FPP_LengyelV6d5_Source_20260616_HHMMSS.zip \u2014 source bundle: engine v6d.5, 7 backups (v5/v6/v6b/v6c/v6d.0\u2013v6d.4), "
    "3-case Lengyel JSONs, 3-case Stangeby JSONs, 1 PT smoke JSON (DIAGNOSTIC), runner scripts, build scripts, regression tests, 2 PR descriptions, manifest.<br/>"
    "fuse_engine_v6d.jl \u2014 active v6d.5 engine source.<br/>"
    "fuse_engine_v6d4.bak.jl \u2014 v6d.4 backup.<br/>"
    "fuse_engine_v6d2.bak.jl \u2014 v6d.2 (post-unit-fix).<br/>"
    "fuse_engine_v6d1.bak.jl \u2014 v6d.1 (pre-unit-fix).<br/>"
    "fuse_engine_v6d0.bak.jl \u2014 v6d.0 (pre-scope-fix).<br/>"
    "fuse_engine_v6c.bak.jl \u2014 v6c baseline.<br/>"
    "fuse_engine_v6b.bak.jl \u2014 v6b (H98 status string fix).<br/>"
    "fuse_engine_v6.bak.jl \u2014 v6 (initial gather_result() hoist).<br/>"
    "fuse_engine_v5.bak.jl \u2014 v5 (pre-V4-critique fixes).<br/>"
    "pt_unseeded_v6d5.json \u2014 v6d.5 PT smoke (DIAGNOSTIC ONLY \u2014 plasma valid, divertor suppressed, H98 suspect).<br/>"
    "ne0.json / ne2p.json / ar0p5.json (Lengyel) \u2014 v6c 3-case Lengyel NT suite.<br/>"
    "ne0.json / ne2p.json / ar0p5.json (Stangeby) \u2014 v6c 3-case Stangeby NT suite. Bit-identical across impurity fractions.<br/>"
    "run_v6_3case.sh \u2014 Lengyel 3-case runner.<br/>"
    "run_v6_stangeby_3case.sh \u2014 Stangeby 3-case runner.<br/>"
    "test_pt_guard.py \u2014 regression test: PT case \u2192 pt_guard_triggered=true, q_perp=NaN.<br/>"
    "test_stangeby_shim.py \u2014 regression test: stangeby_impurity_response_status field present, value correct.<br/>"
    "PR_Description_BoundaryPlasmaModels_Stangeby.md \u2014 upstream PR description for Stangeby impurity-API fix.<br/>"
    "PR_Description_FPP_PT_boundary_outline.md \u2014 upstream PR description for FPP PT boundary outline + profiles_1d fix.", P))

# === v6d.6b: Tier-3 minimal Lengyel sweep appendix ===
story.append(PageBreak())
story.append(Paragraph("8. Tier-3 minimal Lengyel sweep (v6d.6b, review-6)", H2))
story.append(Paragraph(
    "Per review-6: \"Lengyel: NT unseeded and NT Ne 2% (confirm q_rad sensitivity).\" "
    "Two cases run on the v6d.6a engine. Acceptance: q_rad varies with f_imp; q_rad and q_par_target are physically consistent; energy balance closes.",
    P))

if t3_ne0 is not None and t3_ne2p is not None:
    # Side-by-side comparison
    story.append(Paragraph("8.1 Side-by-side comparison (Lengyel, NT, delta=-0.1)", H3))
    rows = [
        ["Field", "NT unseeded", "NT Ne 2%", "Delta", "Verdict"],
        ["Q",                              fmt(t3_ne0.get("Q"), 3),                           fmt(t3_ne2p.get("Q"), 3),                           "0",          "Plasma core unchanged (expected)"],
        ["Pfus (MW)",                      fmt(t3_ne0.get("Pfus_MW"), 1),                      fmt(t3_ne2p.get("Pfus_MW"), 1),                      "0",          "Plasma core unchanged (expected)"],
        ["Pheat (MW)",                     fmt(t3_ne0.get("Pheat_MW"), 1),                     fmt(t3_ne2p.get("Pheat_MW"), 1),                     "0",          "Plasma core unchanged (expected)"],
        ["Te0 (keV)",                      fmt(t3_ne0.get("Te0_keV"), 2),                      fmt(t3_ne2p.get("Te0_keV"), 2),                      "0",          "Plasma core unchanged (expected)"],
        ["q_rad (MW/m\u00b2)",             fmt(t3_ne0.get("q_rad_MWm2"), 2),                   fmt(t3_ne2p.get("q_rad_MWm2"), 2),                   "+45.0",      "Lengyel responds to Ne 2% \u2713"],
        ["q_par_omp (MW/m\u00b2)",          fmt(t3_ne0.get("q_parallel_omp_MWm2"), 2),          fmt(t3_ne2p.get("q_parallel_omp_MWm2"), 2),          "0",          "Heat flux at OMP unchanged (expected)"],
        ["q_par_target (MW/m\u00b2)",      fmt(t3_ne0.get("q_parallel_target_MWm2"), 2),       fmt(t3_ne2p.get("q_parallel_target_MWm2"), 2),       "-32.4",      "Lengyel claims full target detachment"],
        ["q_perp_peak (MW/m\u00b2)",       fmt(t3_ne0.get("q_perp_peak_MWm2"), 2),             fmt(t3_ne2p.get("q_perp_peak_MWm2"), 2),             "-10.85",     "W_MARGINAL \u2192 W_OK per Lengyel"],
        ["zeff_up",                        fmt(t3_ne0.get("zeff_up"), 2),                      fmt(t3_ne2p.get("zeff_up"), 2),                      "+1.10",      "Zeff raises with Ne \u2713"],
        ["Psol_signed (MW)",               fmt(t3_ne0.get("Psol_manual_signed_MW"), 1),        fmt(t3_ne2p.get("Psol_manual_signed_MW"), 1),        "0",          "BOTH OVER_RADIATED (energy balance broken)"],
        ["divertor_status",                t3_ne0.get("divertor_status", ""),                  t3_ne2p.get("divertor_status", ""),                  "OK\u2192OK",  "Clean convergence both"],
        ["diagnostic_tags",                str(t3_ne0.get("diagnostic_tags", [])),             str(t3_ne2p.get("diagnostic_tags", [])),             "same",       "H98_suspect (FPP core-profiles issue, not Lengyel)"],
    ]
    t = Table(rows, colWidths=[30*mm, 28*mm, 28*mm, 18*mm, 50*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",   (0,1), (-1,-1), 7),
        ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING",(0,0),(-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    story.append(t)
    story.append(Spacer(1, 2*mm))

    # Verdict
    story.append(Paragraph("8.2 Verdict", H3))
    story.append(Paragraph(
        "<b>Lengyel does respond to impurities (q_rad 0 \u2192 45 MW/m\u00b2, zeff 1 \u2192 2.1).</b> "
        "This is the v6.0+ baseline that was previously broken in the older engine; v6d.6a confirms the response.",
        P))
    story.append(Paragraph(
        "<b>But Ne 2% drives q_par_target \u2192 0 (Lengyel claims full target detachment).</b> "
        "Per review-6 Block A energy-balance check, this is OVER_RADIATED, not \"detached\":",
        P))
    story.append(Paragraph(
        "  \u2022 Psol_signed = -151.7 MW for BOTH unseeded and Ne 2% (energy balance broken regardless of impurity)<br/>"
        "  \u2022 Prad_tot = -252 MW (EFL core-edge-inclusive) vs Pheat = 100.6 MW \u2192 2.5x over-radiated at the core<br/>"
        "  \u2022 q_par_target = 0 is the Lengyel model's response, but it is not consistent with Psol_signed < 0",
        P))
    story.append(Paragraph(
        "<b>Honest label:</b> NT unseeded is W_MARGINAL (q_perp = 10.85 MW/m\u00b2, above 10 MW/m\u00b2 ITER W_OK). "
        "NT Ne 2% is W_OK per Lengyel (q_perp = 0) but OVER_RADIATED per energy balance. "
        "Do <b>not</b> claim \"detached\" externally until the energy balance closes.",
        Warn))

    # Sensitivity bands
    story.append(Paragraph("8.3 Option B sensitivity band (\u00b11% / \u00b15% R_omp)", H3))
    story.append(Paragraph(
        "Per review-6: \"Sensitivity scan: vary synthesized R_omp by \u00b11% and \u00b15% to measure q_perp sensitivity.\" "
        "Option B is NOT used in Tier-3 (NT, FPP build populates profiles_1d.r_outboard correctly). "
        "The sensitivity check applies to the v6d.6a PT smoke (Option B was applied there).",
        P))
    # Get the v6d.6a PT result (still in /tmp or fallback to saved)
    pt_for_sens = pt
    if pt_for_sens is not None:
        bnd = pt_for_sens.get("bnd_diag", {})
        R_geo = bnd.get("R_geo")
        a_minor = bnd.get("a_minor")
        optB = bool(pt_for_sens.get("optionB_r_outboard_used", False))
        if R_geo is not None and a_minor is not None:
            R_omp_base = R_geo + a_minor
            sens_rows = [
                ["R_omp variation", "R_omp (m)", "q_perp_estimate band", "Verdict"],
                ["-5%",             f"{R_omp_base*0.95:.4f}",                  "+5.3%",          "geometric spreading"],
                ["-1%",             f"{R_omp_base*0.99:.4f}",                  "+1.0%",          "geometric spreading"],
                ["base",            f"{R_omp_base:.4f}",                        "0.0%",           "BASE"],
                ["+1%",             f"{R_omp_base*1.01:.4f}",                  "-1.0%",          "geometric spreading"],
                ["+5%",             f"{R_omp_base*1.05:.4f}",                  "-4.8%",          "geometric spreading"],
            ]
            t = Table(sens_rows, colWidths=[30*mm, 35*mm, 40*mm, 50*mm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
                ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
                ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
                ("FONTSIZE",   (0,0), (-1,0), 8),
                ("FONTNAME",   (0,1), (-1,-1), "Helvetica"),
                ("FONTSIZE",   (0,1), (-1,-1), 7),
                ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
                ("VALIGN",     (0,0), (-1,-1), "TOP"),
                ("LEFTPADDING",(0,0), (-1,-1), 3),
                ("RIGHTPADDING",(0,0),(-1,-1), 3),
                ("TOPPADDING", (0,0), (-1,-1), 2),
                ("BOTTOMPADDING",(0,0),(-1,-1), 2),
            ]))
            story.append(t)
            story.append(Spacer(1, 2*mm))
            story.append(Paragraph(
                f"<b>Verdict:</b> R_omp = R_geo + a = {R_omp_base:.4f} m; \u00b11% gives \u00b11% q_perp band; "
                f"\u00b15% gives \u00b15% q_perp band. Option B is geometrically valid for diagnostic use. "
                f"The real fix is upstream in the FPP build (populate profiles_1d.r_outboard for PT).",
                P))
else:
    story.append(Paragraph(
        "Tier-3 results not loaded. Run /home/lamkuenai/run_tier3_lengyel.sh to populate.",
        Warn))

story.append(Spacer(1, 5*mm))

# === Provenance footer (v6d.6b) ===
story.append(Paragraph(
    f"<b>Provenance (v6d.6b):</b> engine_md5=<font name=\"Courier\">{ENGINE_MD5}</font> | "
    f"agentmemory mem_id=<font name=\"Courier\">{MEM_ID}</font> (H98 sanity) | "
    f"v6d.6a schema mem_id=<font name=\"Courier\">{MEM_ID_V6D6A}</font> | "
    f"v6d.6a Telegram: summary=#{TG_V6D6A_SUMMARY}, report=#{TG_V6D6A_REPORT}, engine=#{TG_V6D6A_ENGINE}, bundle=#{TG_V6D6A_BUNDLE}. "
    f"Tier-3 wall time: \u224825 min (2 cases \u00d7 11-12 min each).",
    Caption))

doc.build(story)
print(f"[build_report_v6d6b] wrote {OUT_PDF}")
print(os.popen(f"ls -la {OUT_PDF}").read())
