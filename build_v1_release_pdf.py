#!/usr/bin/env python3
"""FPP/FUSE Lengyel NT Validation Suite — v1.0.0 Bundle Release Report."""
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
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

OUT_PDF = f"/home/lamkuenai/FPP_FUSE_LengyelV1_0_0_Bundle_{DATE_SHORT}.pdf"

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
styles = getSampleStyleSheet()

H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=8, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=10)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=6)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9.5, leading=12, alignment=TA_JUSTIFY, spaceAfter=4)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=8, leading=10, fontName="Courier", leftIndent=10, backColor=colors.HexColor("#f7fafc"))
Small = ParagraphStyle("Small", parent=P, fontSize=8, leading=10)
Bullet = ParagraphStyle("Bullet", parent=P, leftIndent=14, bulletIndent=4, spaceAfter=2)

story = []

# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
story.append(Paragraph("FPP/FUSE Lengyel NT Validation Suite — v1.0.0 Bundle Release", H1))
story.append(Paragraph(
    "First complete, externally-shippable release of the FPP-class Negative-Triangularity "
    "Lengyel divertor-heat-flux validation suite. Engine v6d.6i, validated across 3 cases "
    "(unseeded, Ne 2% divertor, Ar 0.5% divertor). 47 files, 472 KB. Bundle shipped locally "
    "(no GitHub push per user direction 2026-06-18).", P))
story.append(Spacer(1, 4*mm))
story.append(Paragraph(f"<b>Generated:</b> {NOW}", Small))
story.append(Paragraph("<b>Bundle version:</b> v1.0.0 (semver)", Small))
story.append(Paragraph("<b>Engine version:</b> v6d.6i (annotated tag, local-only)", Small))
story.append(Paragraph("<b>Branch:</b> wip/v6d.6f-unitsfix at commit 2a64aa9", Small))
story.append(Paragraph("<b>Platform:</b> WSL2 Ubuntu, Julia 1.12.6, FUSE v1.1.3, IMAS v7.1.7, BoundaryPlasmaModels v2.0.1 (F2 + strike_index patched)", Small))
story.append(Spacer(1, 6*mm))

# ---------------------------------------------------------------------------
# TL;DR
# ---------------------------------------------------------------------------
story.append(Paragraph("TL;DR — What v1.0.0 Fixes", H2))
story.append(Paragraph(
    "FPP.jl hardcodes <i>:Kr</i> (Z=36) as bulk impurity. At FPP-relevant Te (~21 keV), Kr is "
    "partially stripped and produces dominant line radiation, causing <b>core Prad &gt; Pheat</b> "
    "(factor 2.51) and tripping the EFL sanity check (H98 = NaN). v1.0.0 adds a "
    "<b>--bulk-impurity &lt;Symbol&gt;</b> CLI flag that overrides ini.core_profiles.impurity "
    "after FPP loads. Using :Ne (fully stripped at Te&gt;3 keV) recovers physically meaningful "
    "Prad, H98, Q across all 3 cases. The seeded-divertor physics (q_rad responds to "
    "--ne-fraction / --ar-fraction) is preserved, validating the Lengyel + ADAS chain end-to-end.",
    P))

# Headline table
hdr = ["metric", "v0.x (Kr)", "v1.0.0 (Ne)", "Δ"]
rows = [
    ["Prad_tot_MW",           "−252",     "−23.95",  "−90.5% ✅"],
    ["H98",                   "NaN",      "1.049",   "finite ✅"],
    ["energy_balance",        "MISMATCH", "OK_APPROX","closed ✅"],
    ["Q",                     "4.64",     "4.80",    "+3.3%"],
    ["Pfus_MW",               "241",      "249",     "+3.4%"],
    ["Psol_EFL_MW",           "1e-6",     "84.57",   "physical ✅"],
    ["P_sol_target_MW",       "5e-7",     "42.29",   "physical ✅"],
    ["divertor_status",       "OK",       "OK",      "unchanged"],
]
t = Table([hdr] + rows, colWidths=[55*mm, 32*mm, 32*mm, 38*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("ALIGN",      (1,1), (-1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (3,1), (3,2), colors.HexColor("#c6f6d5")),
    ("BACKGROUND", (3,3), (3,3), colors.HexColor("#c6f6d5")),
    ("BACKGROUND", (3,5), (3,7), colors.HexColor("#c6f6d5")),
]))
story.append(t)
story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 1. Root Cause
# ---------------------------------------------------------------------------
story.append(Paragraph("1. Root Cause: FPP/EFL Kr Over-Radiation", H2))
story.append(Paragraph(
    "FPP.jl:73 sets <i>ini.core_profiles.impurity = :Kr</i> (Z=36, krypton). At FPP-relevant "
    "core electron temperature (Te₀ ≈ 21 keV for this run), Kr is in the partially-stripped "
    "regime where strong line radiation dominates. The resulting <i>core-side</i> total "
    "radiated power is 252 MW, which exceeds the heating power input (Pheat = 100.6 MW) by "
    "2.51×. The EFL module flags this as unphysical:", P))
story.append(Preformatted(
    "Prad_tot_MW           = -252.24\n"
    "Pheat_MW              =  100.57\n"
    "|Prad_tot| / Pheat    =   2.508     <-- over-radiated\n"
    "energy_balance_status = 'MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad'\n"
    "H98                   =  NaN\n"
    "H98_status            = 'manual_checked_but_suspect'\n",
    Code))
story.append(Paragraph(
    "Critically, <i>the divertor physics is unaffected</i> — the Lengyel solve runs, returns "
    "real heat-flux numbers, and q_rad responds to --ne-fraction / --ar-fraction seeding. "
    "The artifact is purely on the <i>core</i> side: FPP's choice of bulk impurity.", P))
story.append(Paragraph(
    "Engine's --ne-fraction / --ar-fraction flags only set "
    "<i>act.ActorDivertors.impurities</i> (divertor-side), <b>not</b> "
    "<i>ini.core_profiles.impurity</i> (core source profile). So no amount of CLI seeding "
    "on the existing args fixes the bulk over-radiation. The fix must override the bulk "
    "directly.", P))

# Impurity choices table
story.append(Paragraph("1.1 Realistic Bulk-Impurity Choices", H3))
imp_rows = [
    ["Symbol", "Z", "Behaviour at Te > 10 keV", "Typical use"],
    [":Ne",    "10", "Fully stripped (Te>3 keV); mostly bremsstrahlung only",
              "ITER, SPARC, DTT, ARC baseline (default for v1.0.0)"],
    [":Ar",    "18", "Mostly stripped; moderate line radiation, good radiator at low fraction",
              "ARC, KDEMO, FIRST"],
    [":Be",    "4",  "Always stripped; very low line radiation, but high dilution (Zeff↑)",
              "NSTX, D3D (low-Z wall era)"],
    [":W",     "74", "Mostly ionised; very strong line + recombination radiation",
              "Wall-sputtered trace only — not realistic as bulk"],
    [":Kr",    "36", "Partially stripped at Te<25 keV → very strong line radiation",
              "FPP default — over-radiates at FPP-relevant Te"],
]
t = Table(imp_rows, colWidths=[18*mm, 8*mm, 65*mm, 65*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("ALIGN",      (0,1), (1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (0,1), (-1,1), colors.HexColor("#f0fff4")),  # Ne row, v1.0.0 default
    ("BACKGROUND", (0,6), (-1,6), colors.HexColor("#fed7d7")),  # Kr row, the bug
]))
story.append(t)
story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 2. The Fix
# ---------------------------------------------------------------------------
story.append(Paragraph("2. The Fix: --bulk-impurity CLI Override", H2))

story.append(Paragraph("2.1 Engine change (+18 LOC in fuse_engine.jl)", H3))
story.append(Preformatted(
    "# parse_args() defaults\n"
    ":bulk_impurity  => missing,  # override FPP default :Kr (:Ne/:Ar/:W/:Be)\n"
    "                          # missing = use FPP default\n"
    "\n"
    "# parse_args() CLI flag\n"
    "elseif a == \"--bulk-impurity\";\n"
    "    out[:bulk_impurity] = Symbol(args[i+1]); i += 1\n"
    "\n"
    "# Override block (after FPP loads)\n"
    "if !ismissing(params[:bulk_impurity])\n"
    "    old_imp = ini.core_profiles.impurity\n"
    "    ini.core_profiles.impurity = params[:bulk_impurity]\n"
    "    println(\"[engine] [bulk-impurity] override: \"\n"
    "            \"$(old_imp) → $(params[:bulk_impurity])\"\n"
    "            \" (FPP default $(old_imp) is over-radiated for Te<25 keV)\")\n"
    "end\n"
    "\n"
    "# gather_result() — document override per-run\n"
    "\"bulk_impurity\" => ismissing(params[:bulk_impurity]) ?\n"
    "    \"(FPP default :Kr)\" : string(params[:bulk_impurity]),\n",
    Code))

story.append(Paragraph("2.2 Runner change (run_lengyel_nt_3case.sh)", H3))
story.append(Preformatted(
    "run_case() {\n"
    "    local TAG=$1; local NE_FRAC=$2; local AR_FRAC=$3; local BULK_IMP=$4\n"
    "    /home/lamkuenai/julia_bin \"$ENGINE\" \\\n"
    "        --b0 4.7 --ip 8.0 --delta -0.1 \\\n"
    "        --paux 90.0 --ne-fraction \"${NE_FRAC}\" --ar-fraction \"${AR_FRAC}\" \\\n"
    "        --bulk-impurity \"${BULK_IMP}\" \\\n"
    "        --divertor-model lengyel --heat-spread 0.05 \\\n"
    "        --nt-h98 1.25 --nt-h98-enabled true \\\n"
    "        --output-dir \"${OUT_DIR}\" > \"$LOG\" 2>&1\n"
    "}\n"
    "\n"
    "run_case ne0   0.0  0.0  Ne\n"
    "run_case ne2p  0.02 0.0  Ne\n"
    "run_case ar0p5 0.0  0.005 Ne\n",
    Code))

story.append(Paragraph("2.3 Design notes", H3))
notes = [
    "<b>Default = missing (no override)</b> — preserves byte-identical FPP behaviour for parity comparisons. The override is opt-in.",
    "<b>Override applies after FPP loads</b> — FPP's init code runs first (sets geometry, profiles, equilibrium, etc.); only then is the impurity swapped. This minimises side-effects on FPP internals.",
    "<b>Logging is explicit</b> — every run with --bulk-impurity prints the override, and the chosen symbol is recorded in result JSON for traceability.",
    "<b>Bulk fix is independent of divertor seeding</b> — --ne-fraction / --ar-fraction control divertor-side impurities (act.ActorDivertors.impurities). --bulk-impurity controls core-side (ini.core_profiles.impurity). The two are orthogonal.",
    "<b>Why :Ne default</b> — ITER/SPARC/DTT/ARC baseline. Fully stripped at Te > 3 keV → mostly bremsstrahlung only, no line radiation. Realistic and validated.",
]
for n in notes:
    story.append(Paragraph(n, Bullet, bulletText="•"))
story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 3. Validation: 3 cases
# ---------------------------------------------------------------------------
story.append(Paragraph("3. Validation: 3-Case Suite (ne0 / ne2p / ar0p5)", H2))
story.append(Paragraph(
    "All 3 cases run with <b>--bulk-impurity Ne</b>. Common settings: FPP machine, "
    "B₀ = 4.7 T, Ip = 8.0 MA, κ = 1.85, δ = −0.1 (negative-triangularity), "
    "Paux = 90 MW requested (51.93 MW absorbed), NT-H98 = 1.25, "
    "divertor model = Lengyel, heat-spread = 0.05. Divertor seeding: "
    "ne0 = none, ne2p = Ne 2%, ar0p5 = Ar 0.5%.", P))

# Core (identical for all 3)
story.append(Paragraph("3.1 Core plasma (identical across all 3 cases)", H3))
core_rows = [
    ["Field", "Value", "Notes"],
    ["R0_m",            "4.90",     "geometric axis"],
    ["B0_T",            "4.70",     "toroidal field on axis"],
    ["ip_MA",           "8.13",     "achieved plasma current"],
    ["delta_resolved",  "−0.1",     "negative-triangularity"],
    ["ne0",             "1.35 × 10²⁰ m⁻³", "central electron density"],
    ["Te0_keV",         "21.23",    "central electron temperature"],
    ["Ti0_keV",         "17.80",    "central ion temperature"],
    ["fGW",             "0.888",    "Greenwald fraction"],
    ["Pheat_MW",        "102.18",   "Pα + Paux,abs + Pohm"],
    ["Pfus_MW",         "249.08",   "DT fusion power"],
    ["Q",               "4.796",    "Pfus / Paux,abs"],
    ["H98",             "1.049",    "vs target 1.25 (under-target by 16%)"],
    ["energy_balance",  "OK_APPROX","was MISMATCH"],
    ["run_mode",        "FULL_ACTOR_CONVERGED", "FUSE converged all 5 plasma iterations"],
]
t = Table(core_rows, colWidths=[40*mm, 45*mm, 85*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("ALIGN",      (1,1), (1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

# Divertor (diverges)
story.append(Paragraph("3.2 Divertor response (diverges by case — bulk is now identical)", H3))
div_rows = [
    ["Field", "ne0", "ne2p (Ne 2%)", "ar0p5 (Ar 0.5%)", "Note"],
    ["divertor_status",      "OK",      "OK",      "OK",      "all 3 pass"],
    ["divertor_n_targets",   "2",       "2",       "2",       "FUSE outer+inner"],
    ["q_perp_peak_MWm2",     "1341.89", "1341.89", "1341.89", "re-derived from real Psol"],
    ["q_rad_MWm2",           "0.00",    "44.74",   "34.24",   "divertor seeding response"],
    ["q_parallel_omp_MWm2",  "3945.33", "3945.33", "3945.33", "geometry-driven"],
    ["lambda_q_mm",          "0.756",   "0.756",   "0.756",   "geometry-driven"],
    ["wetted_area_m2",       "0.0207",  "0.0207",  "0.0207",  "geometry-driven"],
    ["Psol_EFL_MW",          "84.57",   "84.57",   "84.57",   "now physical (was 1e-6)"],
    ["P_sol_target_MW",      "42.29",   "42.29",   "42.29",   "now physical (was 5e-7)"],
    ["zeff_up",              "1.000",   "2.095",   "1.288",   "responds to divertor seeding"],
    ["bulk_impurity",        "Ne",      "Ne",      "Ne",      "documented in result JSON"],
    ["pt_guard_triggered",   "False",   "False",   "False",   "IDS units fixed (F5)"],
]
t = Table(div_rows, colWidths=[40*mm, 22*mm, 28*mm, 28*mm, 52*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("ALIGN",      (1,1), (-1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (1,4), (-1,4), colors.HexColor("#f0fff4")),  # q_rad row, seeded cases
]))
story.append(t)
story.append(Paragraph(
    "<b>Key validation:</b> q_rad = 0 / 44.74 / 34.24 MW/m² and zeff_up = 1.000 / 2.095 / 1.288 "
    "show the Lengyel model responds correctly to --ne-fraction / --ar-fraction divertor seeding. "
    "The bulk-Prad fix (Step 6) does not interfere with divertor physics — the two are orthogonal.",
    Small))
story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 4. Per-case deltas
# ---------------------------------------------------------------------------
story.append(Paragraph("4. v3 (Kr) → v4 (Ne) Per-Case Deltas", H2))
story.append(Paragraph(
    "Side-by-side comparison of each case before (v3, Kr bulk) and after (v4, Ne bulk) "
    "the Step 6 fix. Bulk-Prad fix is the dominant effect; divertor fields change only "
    "via the corrected Psol feed-back.", P))

# Per-case delta tables (3 of them)
cases_data = [
    ("ne0 (no divertor seeding)", [
        ("Prad_tot_MW",      "−252.24",  "−23.95",   "−90.5% ✅"),
        ("H98",              "NaN",      "1.049",    "finite ✅"),
        ("energy_balance",   "MISMATCH", "OK_APPROX","closed ✅"),
        ("Q",                "4.641",    "4.796",    "+3.3%"),
        ("Pfus_MW",          "241.0",    "249.1",    "+3.4%"),
        ("Psol_EFL_MW",      "1e-6",     "84.57",    "physical ✅"),
        ("q_rad_MWm2",       "0.0",      "0.0",      "(no seeding → unchanged)"),
        ("zeff_up",          "1.000",    "1.000",    "(no impurity)"),
        ("q_perp_peak_MWm2", "1166",     "1342",     "(re-derived from real Psol)"),
    ]),
    ("ne2p (Ne 2% divertor)", [
        ("Prad_tot_MW",      "−252.24",  "−23.95",   "−90.5% ✅"),
        ("H98",              "NaN",      "1.049",    "finite ✅"),
        ("energy_balance",   "MISMATCH", "OK_APPROX","closed ✅"),
        ("Q",                "4.641",    "4.796",    "+3.3%"),
        ("Pfus_MW",          "241.0",    "249.1",    "+3.4%"),
        ("Psol_EFL_MW",      "1e-6",     "84.57",    "physical ✅"),
        ("q_rad_MWm2",       "45.03",    "44.74",    "−0.6% (divertor)"),
        ("zeff_up",          "2.095",    "2.095",    "unchanged"),
        ("q_perp_peak_MWm2", "1166",     "1342",     "(re-derived from real Psol)"),
    ]),
    ("ar0p5 (Ar 0.5% divertor)", [
        ("Prad_tot_MW",      "−252.24",  "−23.95",   "−90.5% ✅"),
        ("H98",              "NaN",      "1.049",    "finite ✅"),
        ("energy_balance",   "MISMATCH", "OK_APPROX","closed ✅"),
        ("Q",                "4.641",    "4.796",    "+3.3%"),
        ("Pfus_MW",          "241.0",    "249.1",    "+3.4%"),
        ("Psol_EFL_MW",      "1e-6",     "84.57",    "physical ✅"),
        ("q_rad_MWm2",       "34.47",    "34.24",    "−0.7% (divertor)"),
        ("zeff_up",          "1.288",    "1.288",    "unchanged"),
        ("q_perp_peak_MWm2", "1166",     "1342",     "(re-derived from real Psol)"),
    ]),
]

for case_label, rows in cases_data:
    story.append(Paragraph(f"4.{['ne0','ne2p','ar0p5'].index(case_label.split(' ')[0])+1} {case_label}", H3))
    hdr = ["Field", "v3 (Kr)", "v4 (Ne)", "Δ"]
    t = Table([hdr] + rows, colWidths=[42*mm, 32*mm, 32*mm, 64*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 8.5),
        ("ALIGN",      (1,1), (-1,-1), "CENTER"),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 3*mm))

story.append(PageBreak())

# ---------------------------------------------------------------------------
# 5. Versioning
# ---------------------------------------------------------------------------
story.append(Paragraph("5. Versioning", H2))

story.append(Paragraph("5.1 Bundle version (semver)", H3))
v_rows = [
    ["Bump", "When"],
    ["MAJOR (v2.0.0)", "Breaking change — e.g. FUSE/IMAS API upgrade, BPM upstream merge requiring re-derivation, switch to positive-triangularity-only mode"],
    ["MINOR (v1.1.0)",  "New feature — Paux scan, additional bulk-impurity default, cz_total fix, H98_status retune, parametric study, longer 5+3+5 case suite"],
    ["PATCH (v1.0.1)",  "Bug fix, doc update, test addition, no behaviour change"],
]
t = Table(v_rows, colWidths=[35*mm, 130*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("5.2 Engine version (internal v6d.MAJOR.MINOR)", H3))
e_rows = [
    ["Tag", "Description", "Bundle"],
    ["v6d.6e",  "Initial FPP/FUSE attempts (pre-fix baseline)", "(legacy)"],
    ["v6d.6f",  "F1 (units) + F3 (SOL box) — F3 reverted", "(legacy)"],
    ["v6d.6g",  "First successful end-to-end ne0 NT run", "(legacy)"],
    ["v6d.6h",  "F5 (IDS /1e6 conversion) — q_perp_peak fixed", "(legacy)"],
    ["v6d.6i",  "Step 6 (--bulk-impurity CLI) — Prad physical", "v1.0.0"],
]
t = Table(e_rows, colWidths=[25*mm, 95*mm, 45*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("ALIGN",      (0,1), (0,-1), "CENTER"),
    ("ALIGN",      (2,1), (2,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (0,5), (-1,5), colors.HexColor("#f0fff4")),
]))
story.append(t)
story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 6. Bundle contents
# ---------------------------------------------------------------------------
story.append(Paragraph("6. Bundle Contents (47 files, 472 KB)", H2))

story.append(Paragraph("6.1 Top-level", H3))
top_rows = [
    ["File", "Size", "Purpose"],
    ["README.md",           "5.5 KB", "Bundle entry-point"],
    ["VERSION.md",          "2.3 KB", "Version scheme + bump rules"],
    ["CHANGELOG.md",        "4.7 KB", "Per-release change history (v1.0.0 entry)"],
    ["RELEASE_NOTES.md",    "7.1 KB", "Full release notes + caveats"],
]
t = Table(top_rows, colWidths=[40*mm, 25*mm, 100*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("6.2 code/ (5 files, ~155 KB) — production engine + runner + server", H3))
for fname, size, purpose in [
    ("fuse_engine.jl",          "102 KB", "v6d.6i — F1 units + F5 IDS /1e6 + Step 6 bulk-impurity CLI"),
    ("fuse_server.py",          " 46 KB", "TCP server 127.0.0.1:8080"),
    ("run_lengyel_nt_3case.sh", "4.5 KB", "Canonical 3-case Lengyel/NT runner"),
    ("launch_fuse_server.sh",   " 130 B", "Server launcher"),
    ("restart_server.sh",       " 350 B", "Server restart helper"),
]:
    story.append(Paragraph(f"<b>{fname}</b> ({size}) — {purpose}", P))

story.append(Paragraph("6.3 tests/ (18 files) — full test suite + verification runner", H3))
tests_summary = [
    "test_units_f1_standalone.jl — F1 standalone units verification",
    "test_units_f1_quantitative.jl — F1 with synthetic BPM values (50–2000 MW/m² range)",
    "test_psol_f2_math.jl — F2 P_SOL fallback math",
    "test_h98_canonical.jl — H98 = IPB98(y,2) bit-exact",
    "test_ipb98y2_canonical.py — Python equivalent",
    "test_f3_static_analysis.jl — F3 redundancy check (REVERTED)",
    "test_overradiation_diagnostic.jl — Kr over-radiation diagnostic",
    "test_pt_guard.sh — PT-GUARD behaviour tests",
    "test_engine_parses.sh — engine parse-check",
    "test_stangeby_shim.sh — Stangeby shim (legacy, abandoned)",
    "test_boundary_closed_curve.py — boundary curve closure",
    "test_nt_bit_identical.py — NT shape reproduction",
    "test_qrad_regression.py — q_rad regression suite",
    "+ README.md + 4 runner scripts",
]
for t in tests_summary:
    story.append(Paragraph(t, Bullet, bulletText="•"))

story.append(Paragraph("6.4 outputs/ (12 files) — 3-case validation artifacts", H3))
out_rows = [
    ["File", "v3 (Kr) for delta", "v4 (Ne)"],
    ["ne0",   "ne0_v3.{log,result.json}", "ne0_v4_Ne_bulk.{log,result.json}  (7776 B JSON)"],
    ["ne2p",  "ne2p_v3.{log,result.json}", "ne2p_v4_Ne_bulk.{log,result.json} (7873 B JSON)"],
    ["ar0p5", "ar0p5_v3.{log,result.json}", "ar0p5_v4_Ne_bulk.{log,result.json} (7880 B JSON)"],
]
t = Table(out_rows, colWidths=[25*mm, 55*mm, 85*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)

story.append(Paragraph("6.5 docs/ (8 files, ~50 KB)", H3))
doc_rows = [
    ["File", "Purpose"],
    ["README.md (project root)",             "VC-improved top-level README"],
    ["CHANGELOG.md (project root)",          "Engine tag history v0.6.0..v0.6.5"],
    ["CONTRIBUTING.md",                      "Dev workflow"],
    ["PROGRESS.md",                          "Session-by-session engineering log (10.4 KB)"],
    ["v6d6g_ne0_first_success.md",           "First ne0 success report"],
    ["v6d6h_run_report.md",                  "Step 5 IDS units fix report"],
    ["v6d6i_bulk_impurity_run_report.md",    "Step 6 bulk-impurity fix report (8.2 KB)"],
]
t = Table(doc_rows, colWidths=[60*mm, 105*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("6.6 scripts/ (1 file) — parallel launcher", H3))
story.append(Paragraph(
    "<b>run_v4_parallel.sh</b> (1.6 KB) — launches ne2p and ar0p5 in parallel as detached "
    "background processes. ~17 min wall vs ~30 min serial. Used to validate v1.0.0.",
    P))

story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 7. Reproducibility
# ---------------------------------------------------------------------------
story.append(Paragraph("7. Reproducibility", H2))

story.append(Paragraph("7.1 Software versions", H3))
ver_rows = [
    ["Component", "Version", "Path / UUID"],
    ["Julia",                          "1.12.6",        "/home/lamkuenai/.juliaup/bin/julia"],
    ["FUSE",                           "v1.1.3",        "uuid: e64856f0-2200-4ec5-8838-1763bf78e587"],
    ["IMAS",                           "v7.1.7 (GNA9N)","uuid: 13ead8c1-b7d1-41bb-a6d0-5b8b65ed587a"],
    ["BoundaryPlasmaModels (patched)", "v2.0.1 (wMW3T)","uuid: 2da5b0d0-c5e5-4f14-9caf-62d0020df410 — F2 p_sol fallback + strike_index kwarg"],
    ["ADAS",                           "v2.1.0 (h4iWR)","uuid: f4a0d185-1024-41e7-8ef7-3196bb2f6549"],
    ["SimulationParameters",           "v3.x",          "(transitive)"],
]
t = Table(ver_rows, colWidths=[55*mm, 40*mm, 70*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("ALIGN",      (1,1), (1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("7.2 Commits in v1.0.0", H3))
commit_rows = [
    ["SHA", "Description"],
    ["2a64aa9", "docs(progress): Step 5 + Step 6 complete; v6d.6i tagged"],
    ["a1c0db1", "fix(engine): v6d.6i — bulk-impurity CLI override fixes FPP Kr over-radiation"],
    ["bc025bf", "fix(engine): v6d.6h — IDS units bug in divertor heat-flux extraction (line 832-837)"],
]
t = Table(commit_rows, colWidths=[25*mm, 140*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("7.3 Quickstart", H3))
story.append(Preformatted(
    "# Run 3-case validation (~30 min serial, ~17 min parallel)\n"
    "wsl -d Ubuntu bash -c \"\n"
    "  cd /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt && \\\n"
    "  bash outputs/v1.0.0/code/run_lengyel_nt_3case.sh\"\n"
    "\n"
    "# Or run parallel\n"
    "wsl -d Ubuntu bash -c \"\n"
    "  bash /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.0.0/scripts/run_v4_parallel.sh\"\n"
    "\n"
    "# Run test suite (all should pass)\n"
    "wsl -d Ubuntu bash -c \"\n"
    "  cd /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt && \\\n"
    "  bash outputs/v1.0.0/tests/run_all_quick.sh\"\n",
    Code))

story.append(Spacer(1, 4*mm))
story.append(PageBreak())

# ---------------------------------------------------------------------------
# 8. Known issues + plan for v1.1.0
# ---------------------------------------------------------------------------
story.append(Paragraph("8. Known Issues & v1.1.0 Plan", H2))

story.append(Paragraph("8.1 Known issues (not blockers, deferred)", H3))
iss_rows = [
    ["#", "Issue", "Severity", "Plan"],
    ["1", "cz_total = NaN in result JSON",
           "Cosmetic",
           "v1.1.0 — bop_fusion_power source path doesn't expose cumulative impurity count"],
    ["2", "H98_status = 'manual_checked_but_suspect' (stale heuristic; H98 is now finite)",
           "Cosmetic",
           "v1.1.0 — retune the heuristic to recognise OK_APPROX + H98 finite as OK"],
    ["3", "H98 = 1.049 < target 1.25 (real NT under-target)",
           "Real",
           "v1.1.0 — recoverable via Paux scan (60 → 120 MW)"],
    ["4", "Local-only, no GitHub push",
           "Process",
           "User-gated"],
]
t = Table(iss_rows, colWidths=[8*mm, 65*mm, 25*mm, 67*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("ALIGN",      (0,1), (0,-1), "CENTER"),
    ("ALIGN",      (2,1), (2,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("8.2 v1.1.0 roadmap", H3))
roadmap = [
    "Paux scan for H98=1.25 recovery (60/80/100/120 MW)",
    "Parametric :Ar bulk study for richer comparison vs :Ne default",
    "Fix cz_total = NaN (bop_fusion_power path)",
    "Retune H98_status heuristic",
    "GitHub push (when user authorises)",
]
for r in roadmap:
    story.append(Paragraph(r, Bullet, bulletText="•"))
story.append(Spacer(1, 4*mm))

# ---------------------------------------------------------------------------
# 9. Provenance
# ---------------------------------------------------------------------------
story.append(Paragraph("9. Provenance", H2))

prov_rows = [
    ["Field", "Value"],
    ["Author",      "K. Lam (lamkuenai) + Hermes AI assistant"],
    ["Date",        "2026-06-18, Singapore Time"],
    ["Workspace",   "C:\\Users\\lamkuenai\\projects\\fuse-sandbox-nt\\ (Windows) + WSL2 Ubuntu (Linux)"],
    ["Compute",     "62 GB RAM system, parallel runs use ~5% mem each"],
    ["Wall time",   "17 min for parallel 3-case validation"],
    ["Reproducibility", "Deterministic with seeded engine (TEQUILA + EFL + BPM with ADAS data)"],
    ["License / use", "Research/engineering snapshot, local-only per user instruction 2026-06-18"],
    ["Git tags",    "v0.6.0..v0.6.5 + v6d.6i (annotated, local-only, no remote)"],
]
t = Table(prov_rows, colWidths=[35*mm, 130*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)

story.append(Spacer(1, 6*mm))
story.append(Paragraph("— End of report —", Small))
story.append(Spacer(1, 2*mm))
story.append(Paragraph(
    f"<b>Bundle location:</b> C:\\Users\\lamkuenai\\projects\\fuse-sandbox-nt\\outputs\\v1.0.0\\ "
    f"(472 KB, 47 files) + v1.0.0_bundle.zip (138 KB portable)",
    Small))
story.append(Paragraph(
    f"<b>Engine git tag:</b> v6d.6i (annotated, local-only, points to commit a1c0db1)",
    Small))
story.append(Paragraph(
    f"<b>Lesson recorded:</b> agentmemory mem_mqjihrry_accabd35e3bd (PDF generation via WSL reportlab)",
    Small))

# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="FPP/FUSE Lengyel NT Validation Suite v1.0.0 Bundle Release",
                        author="K. Lam + Hermes")

doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")