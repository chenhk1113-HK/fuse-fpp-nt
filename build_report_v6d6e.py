#!/usr/bin/env python3
"""Build the v6d.6e report PDF (Windows paths; engine + Tier-3 results from
the extracted _bundle_v6d6b/ tree)."""
import os
import json
from datetime import datetime, timezone, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT

BUNDLE = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b"
OUT_DIR = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt"
OUT_PDF = os.path.join(OUT_DIR, "FUSE_NT_FPP_LengyelV6d6e_Report_20260617.pdf")

PT_JSON_V6D6A = os.path.join(BUNDLE, "pt_unseeded_v6d6a.json")
TIER3_NT_NE0  = os.path.join(BUNDLE, "tier3", "nt_ne0_lg_v6d6a.json")
TIER3_NT_NE2P = os.path.join(BUNDLE, "tier3", "nt_ne2p_lg_v6d6a.json")
LENGYEL_DIR   = os.path.join(BUNDLE, "outputs", "lengyel")
STANGEBY_DIR  = os.path.join(BUNDLE, "outputs", "stangeby")

# v6d.6e provenance
RELEASE         = "v6d.6e"
ENGINE_MD5      = "899b7f0dfb6e3cc2ad89de3185732f78"
MEM_ID          = "mem_mqhap5r7_20dca1d3c357"
MEM_ID_V6D6A    = "mem_mqhd1wm5_d471eb93d17c"
TG_V6D6A_SUMMARY = "4318"
TG_V6D6A_REPORT  = "4321"
TG_V6D6A_ENGINE  = "4323"
TG_V6D6A_BUNDLE  = "4325"

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

def load(fp):
    if not os.path.exists(fp): return None
    with open(fp) as f: return json.load(f)

def load_case(d, tag):
    fp = os.path.join(d, f"{tag}.json")
    if not os.path.exists(fp): return None
    with open(fp) as f: return json.load(f)

pt     = load(PT_JSON_V6D6A)
t3_ne0  = load(TIER3_NT_NE0)
t3_ne2p = load(TIER3_NT_NE2P)
l_ne0   = load_case(LENGYEL_DIR, "ne0")
l_ne2p  = load_case(LENGYEL_DIR, "ne2p")
l_ar0p5 = load_case(LENGYEL_DIR, "ar0p5")
s_ne0   = load_case(STANGEBY_DIR, "ne0")
s_ne2p  = load_case(STANGEBY_DIR, "ne2p")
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
                        title="FUSE NT-FPP Lengyel v6d.6e — Report",
                        author="Hermes (NT-FPP sandbox)")

story = []

# === Title page ===
story.append(Paragraph("FUSE NT-FPP Lengyel v6d.6e \u2014 Report (Wrap-up)", H1))
story.append(Paragraph(f"Generated: {NOW}", P))
story.append(Paragraph(
    "Negative-Triangularity (Inverted-D) FPP machine, B\u2080=4.7T, Ip=8.0MA, Paux=90MW, heat_spread=0.05",
    P))
story.append(Paragraph(
    "FUSE 1.1.3 | IMAS 7.1.7 | BoundaryPlasmaModels wMW3T | WSL2 Ubuntu 24.04",
    Caption))
story.append(Spacer(1, 4*mm))

# === RELEASE STANCE (v6d.6e) ===
story.append(Paragraph(
    f"<b>RELEASE STANCE ({RELEASE}):</b> Second-pass reviewer-revision of the "
    "upstream package (per `two reviews.docx` 2026-06-17). Same v6d.6a engine "
    "(md5 899b7f0d). v6d.6e differs from v6d.6d only in the PRs/ folder: "
    "FPP H98 issue 17.1 KB → 20.7 KB (hypotheses sorted by P × ease, "
    "`FUSE.ipb98y2()` instead of hardcoded 0.45, 700 MJ rationale, interim "
    "mitigation with ~0.11 correction factor, not-affected configurations "
    "note); BPM Stangeby PR 9.9 KB → 12.8 KB (`Entry{Vector{Symbol}}` "
    "explanation, `length(imp)==length(f_imp)` assert at assignment, "
    "ADAS deps doc with min version/license/CI runtime impact, "
    "post-merge `stangeby_shim` deletion note, q_rad < 5% relative "
    "expectation quantified); FPP PT PR 10.6 KB → 12.4 KB (`triangularity` "
    "label, internal-GitLab vs public-GitHub clarification, "
    "<b>non-negotiable NT bit-identical requirement</b> before/after the "
    "fix, ≥ 32-point rationale for smooth closed-curve Miller fit, "
    "Option B diagnostic-only policy); README 7.2 KB → 10.9 KB "
    "(4-vs-3 numbering clarified, relative paths added, ownership & "
    "timeline placeholders, GitHub # traceability slots, severity "
    "scale 🟥/🟧/🟨/🟩, status dashboard, post-merge re-benchmark note, "
    "notation standardization block).",
    Tech))
story.append(Spacer(1, 3*mm))

# === Provenance footer (v6d.6e) ===
story.append(Paragraph(
    f"<b>Provenance (v6d.6e):</b> engine_md5=<font name=\"Courier\">{ENGINE_MD5}</font> | "
    f"agentmemory mem_id=<font name=\"Courier\">{MEM_ID}</font> (H98 sanity) | "
    f"v6d.6a schema mem_id=<font name=\"Courier\">{MEM_ID_V6D6A}</font>. "
    f"v6d.6a Telegram: summary=#{TG_V6D6A_SUMMARY}, report=#{TG_V6D6A_REPORT}, engine=#{TG_V6D6A_ENGINE}, bundle=#{TG_V6D6A_BUNDLE}. "
    f"v6d.6b Telegram: summary=#4422, report=#4426, engine=#4428, bundle=#4430. "
    f"v6d.6c Telegram: summary=#4529, report=#4530, engine=#4531, bundle=#4532. "
    f"v6d.6d Telegram: summary=#4620, report=#4621, engine=#4623, bundle=#4624; "
    f"v6d.6d upstream items: #4626 (overview), #4628 (H98 issue), #4631 (BPM), #4633 (PT), #4635 (README). "
    f"Tier-3 wall time: ~25 min (2 cases × 11-12 min each). v6d.6e is the second-pass reviewer-revision; "
    f"no new physics runs, upstream package is the active frontier.",
    Caption))

# === §1 — Headline summary ===
story.append(Paragraph("1. Headline summary", H1))
story.append(Paragraph(
    "v6d.6e is a <b>wrap-up release</b> for the FUSE NT-FPP Lengyel review cycle. "
    "It does not introduce new physics or solver changes. The v6d.6a engine "
    f"(md5 <font name=\"Courier\">{ENGINE_MD5}</font>) is reused unchanged. "
    "v6d.6e adds:",
    P))
story.append(Paragraph(
    "(a) <b>Tier-3 minimal Lengyel sweep</b> (v6d.6b): 2 cases (NT unseeded, "
    "NT Ne 2%) confirm the Lengyel model responds to impurities (q_rad 0→45 "
    "MW/m², zeff 1.0→2.1) but flags an <b>energy balance issue</b> in both "
    "cases (Psol_signed = -151.7 MW; over-radiated).",
    P))
story.append(Paragraph(
    "(b) <b>Dormant Stangeby 3-case runner</b> (scripts/run_v6d6b_stangeby_3case.sh): "
    "self-gates on the BPM BoundaryPlasmaModels.jl impurity API PR landing. "
    "When that PR merges, this script will execute and cross-check the Lengyel "
    "result against the Stangeby SOL model.",
    P))
story.append(Paragraph(
    "(c) <b>Upstream package</b> (PRs/ folder): 2 PR descriptions (BPM Stangeby "
    "impurity API, FPP PT profiles_1d) + 1 issue (FPP core-profiles H98) + "
    "PRs/README.md (index + how-to-file). All copy-paste ready; user files "
    "manually per the 2026-06-17 direction.",
    P))

# === §2 — H98 sanity check (carried from v6d.5/v6d.6a) ===
story.append(Paragraph("2. H98 sanity check (v6d.5 finding, carried forward)", H1))
story.append(Paragraph(
    "The v6d.5 sanity check exposes a non-physical core-profiles data issue in the FPP build. "
    "Three independent τ_e estimates all disagree by 5x to 28x, and the volume-integrated "
    "W_th is 3,240 MJ (vs. ITER's expected 350 MJ at the same B\u2080/Ip). All H98 headlines "
    "(v6d.4 = 1.88, v6d.6a = 2.76) are NOT externally citable until this is fixed upstream.",
    P))
if pt:
    story.append(Paragraph(
        f"Diagnostic surface populated in v6d.6a: tau_e_efl_s={fmt(pt.get('tau_e_efl_s'))}, "
        f"tau_e_imas_h98_s={fmt(pt.get('tau_e_imas_h98_s'))}, "
        f"tau_e_manual_wth_over_ploss_s={fmt(pt.get('tau_e_manual_wth_over_ploss_s'))}, "
        f"H98_status=<font name=\"Courier\">{pt.get('H98_status','?')}</font>.",
        Mono))
    story.append(Paragraph(
        f"Discrepancy note: <i>{pt.get('tau_e_discrepancy_note','(not set)')}</i>",
        Warn))

# === §3 — Tier-3 minimal Lengyel sweep (review-6) ===
story.append(Paragraph("3. Tier-3 minimal Lengyel sweep (v6d.6b)", H1))
if t3_ne0 and t3_ne2p:
    story.append(Paragraph(
        "Two cases, NT geometry (delta=-0.1), Lengyel divertor model, v6d.6a engine. "
        "Confirms the Lengyel model responds to impurities and identifies an energy-balance issue.",
        P))

    # Side-by-side table
    t3_data = [
        ["Field", "NT unseeded (ne=0%)", "NT Ne 2%"],
        ["Q",                    fmt(t3_ne0.get("Q")),                            fmt(t3_ne2p.get("Q"))],
        ["Pfus (MW)",            fmt(t3_ne0.get("Pfus_MW")),                     fmt(t3_ne2p.get("Pfus_MW"))],
        ["Pheat (MW)",           fmt(t3_ne0.get("Pheat_MW")),                    fmt(t3_ne2p.get("Pheat_MW"))],
        ["q_rad (MW/m\u00b2)",   fmt(t3_ne0.get("q_rad_MWm2")),                  fmt(t3_ne2p.get("q_rad_MWm2"))],
        ["q_par_omp (MW/m\u00b2)",fmt(t3_ne0.get("q_parallel_omp_MWm2")),        fmt(t3_ne2p.get("q_parallel_omp_MWm2"))],
        ["q_par_target (MW/m\u00b2)",fmt(t3_ne0.get("q_parallel_target_MWm2")), fmt(t3_ne2p.get("q_parallel_target_MWm2"))],
        ["q_perp_peak (MW/m\u00b2)",fmt(t3_ne0.get("q_perp_peak_MWm2")),        fmt(t3_ne2p.get("q_perp_peak_MWm2"))],
        ["zeff_up",              fmt(t3_ne0.get("zeff_up")),                     fmt(t3_ne2p.get("zeff_up"))],
        ["Psol_signed (MW)",     fmt(t3_ne0.get("Psol_manual_signed")),          fmt(t3_ne2p.get("Psol_manual_signed"))],
        ["divertor_status",      str(t3_ne0.get("divertor_status","?")),         str(t3_ne2p.get("divertor_status","?"))],
        ["H98_status",           str(t3_ne0.get("H98_status","?")),              str(t3_ne2p.get("H98_status","?"))],
    ]
    t3_table = Table(t3_data, colWidths=[55*mm, 55*mm, 55*mm], repeatRows=1)
    t3_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8),
        ("FONTNAME", (1,1), (-1,-1), "Courier"),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ]))
    story.append(t3_table)
    story.append(Spacer(1, 2*mm))

    story.append(Paragraph(
        "<b>Findings:</b>",
        H3))
    story.append(Paragraph(
        "\u2713 <b>Lengyel responds to impurities</b> (q_rad 0\u219245 MW/m\u00b2, "
        "zeff 1.0\u21922.1). This is the review-6 acceptance criterion.",
        Good))
    story.append(Paragraph(
        "\u26a0 <b>Energy balance broken in BOTH cases</b>: Psol_signed = -151.7 MW "
        "in both (Prad > Pheat regardless of impurity). Likely upstream in the FPP "
        "build's core-radiation model, not the Lengyel divertor. See PRs/Issue_FPP_core_profiles_H98_data.md.",
        Warn))
    story.append(Paragraph(
        "<b>Verdict:</b> NT unseeded is W_MARGINAL (q_perp=10.85 MW/m\u00b2, above ITER "
        "W_OK=10). NT Ne 2% is W_OK per Lengyel (q_perp=0) but OVER_RADIATED per energy "
        "balance. <b>Do NOT claim 'detached' externally.</b>",
        Tech))

# === §4 — Option B sensitivity bands ===
story.append(Paragraph("4. Option B sensitivity bands (carried from v6d.6a)", H1))
story.append(Paragraph(
    "scripts/optionB_sensitivity.py runs ±1% and ±5% R_omp bands on the v6d.6a PT result. "
    "Result: q_perp varies linearly with R_omp (\u00b11% \u2192 \u00b11%, \u00b15% \u2192 \u00b15%). "
    "Option B is geometrically valid for diagnostic use only.",
    P))

# === §5 — CI guard ===
story.append(Paragraph("5. CI guard (v6d.6a)", H1))
story.append(Paragraph(
    "scripts/test_ci_guard.py fails CI if q_perp_peak_MWm2 > 1e4 AND "
    "pt_guard_triggered = false. This is the specific failure mode of the v6d.4 PT path. "
    "Add this to the CI pipeline before any external-facing report.",
    P))

# === §6 — 3-case Lengyel+Stangeby (carried for context) ===
story.append(Paragraph("6. 3-case V4 suite (v6c, carried for context)", H1))
story.append(Paragraph(
    "Lengyel and Stangeby each ran 3 cases (unseeded, Ne 2%, Ar 0.5%). "
    "Lengyel: impurities raise q_rad. Stangeby: bit-identical across all fractions "
    "(upstream BPM bug; PR text in PRs/ folder).",
    P))

# === §7 — Engine provenance ===
story.append(Paragraph("7. Engine provenance", H1))
story.append(Paragraph(
    f"fuse_engine_v6d6a.jl \u2014 104,001 bytes, {sum(1 for _ in open(os.path.join(BUNDLE, 'fuse_engine_v6d6a.jl'), 'rb'))} lines, "
    f"md5 <font name=\"Courier\">{ENGINE_MD5}</font>. Carried unchanged through v6d.6a \u2192 v6d.6b \u2192 v6d.6e. "
    "Backups: v6d.5, v6d.4, v6d.2, v6d.1, v6d.0, v6c, v6b, v6.0, v5 (in backups/ folder).",
    P))

# === §8 — Status checklist (v6d.6e) ===
story.append(Paragraph("8. Status checklist (v6d.6e)", H1))
checklist_data = [
    ["Item", "Status"],
    ["Bundle integrity verified (md5s match provenance)", "PASS — engine md5 899b7f0d"],
    ["Tier-3 sweep reproducible (v6d.6b)", "PASS — case 1 650s, case 2 669s wall"],
    ["Stangeby 3-case runner drafted (dormant)", "DONE — scripts/run_v6d6b_stangeby_3case.sh, gated on BPM PR"],
    ["FPP core-profiles H98 issue text", "DONE — PRs/Issue_FPP_core_profiles_H98_data.md, 8.8 KB"],
    ["PRs/README.md (index + filing instructions)", "DONE"],
    ["Engine unchanged from v6d.6a", "YES — md5 899b7f0d"],
    ["New physics runs in v6d.6e", "NONE — wrap-up release"],
]
checklist_table = Table(checklist_data, colWidths=[80*mm, 90*mm], repeatRows=1)
checklist_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7.5),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(checklist_table)
story.append(Spacer(1, 2*mm))

# === §9 — Upstream package (v6d.6e) ===
story.append(Paragraph("9. Upstream package (v6d.6e)", H1))
story.append(Paragraph(
    "v6d.6e adds a complete, copy-paste-ready upstream package in the bundle's "
    "<font name=\"Courier\">PRs/</font> folder. The user files these manually on GitHub "
    "(<font name=\"Courier\">gh</font> CLI is not installed on this machine, per user direction 2026-06-17).",
    P))
story.append(Paragraph("9.1 Items in PRs/", H2))

upstream_table_data = [
    ["File", "Target repo", "Type", "What it does"],
    ["PR_Description_BoundaryPlasmaModels_Stangeby.md", "BoundaryPlasmaModels.jl", "PR",
     "Add imp / f_imp API to StangebyModelSOLParameters; replace fcool(T) with ADAS-driven qrad."],
    ["PR_Description_FPP_PT_boundary_outline.md", "FUSE.jl (FPP build)", "PR",
     "Populate equilibrium.time_slice[].boundary.outline.{r,z} for PT equilibria. Fixes 4.4e9 MW/m^2 PT heat-flux garbage."],
    ["Issue_FPP_core_profiles_H98_data.md", "FUSE.jl (FPP build)", "Issue",
     "Flag profiles_1d W_th=3240 MJ (3-10x too large). All H98 headlines (v6d.4..v6d.6b) NOT externally citable."],
    ["README.md", "n/a (index file)", "Index",
     "PRs/README.md — dependency graph + how-to-file instructions for the 3 items above."],
]
upstream_table = Table(upstream_table_data, colWidths=[60*mm, 35*mm, 12*mm, 60*mm], repeatRows=1)
upstream_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(upstream_table)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("9.2 Dormant runner: Stangeby 3-case (gated on BPM PR)", H2))
story.append(Paragraph(
    "<font name=\"Courier\">scripts/run_v6d6b_stangeby_3case.sh</font> is the v6d.6a-engine "
    "Stangeby 3-case V4 sweep, with a gate-check that aborts unless you confirm the BPM "
    "BoundaryPlasmaModels.jl impurity API PR has landed upstream. The script does NOT "
    "execute automatically. Once the BPM PR is merged and pulled into FUSE's "
    "<font name=\"Courier\">Manifest.toml</font>, run it to cross-check the Tier-3 "
    "Lengyel result with the Stangeby SOL model. Expected wall time: ~25 min.",
    P))
story.append(Paragraph(
    "<b>What to expect:</b> the unseeded case should converge with finite q_perp (no "
    "impurities, no detachment claim). The Ne 2% and Ar 0.5% cases will tell us whether "
    "Stangeby agrees with Lengyel's 'full target detachment' claim. If Stangeby reports "
    "finite q_perp at Ne 2% while Lengyel reports 0, the Lengyel result is model-dependent "
    "and the 'detached' label should be qualified accordingly.",
    P))

story.append(Paragraph("9.3 Filing order (independent; user files manually)", H2))
story.append(Paragraph(
    "All 3 items are independent. Suggested priority based on impact:",
    P))
filing_data = [
    ["#", "Item", "Why this priority", "Est. effort"],
    ["1", "FPP core-profiles H98 issue", "Highest leverage: fixing this makes ALL downstream H98/P_sol numbers trustworthy", "5-10 days (investigation)"],
    ["2", "BPM Stangeby impurity API PR", "Unblocks the dormant Stangeby runner, enables Lengyel cross-check", "< 1 day"],
    ["3", "FPP PT profiles_1d PR", "Re-enables the PT divertor heat-flux path; currently 4.4e9 MW/m^2 garbage", "< 1 day"],
]
filing_table = Table(filing_data, colWidths=[8*mm, 50*mm, 80*mm, 25*mm], repeatRows=1)
filing_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(filing_table)
story.append(Spacer(1, 2*mm))

story.append(Paragraph("9.4 Why the agent did not file directly", H2))
story.append(Paragraph(
    "<font name=\"Courier\">gh</font> CLI is not installed on this Windows host, and no "
    "GitHub auth tokens are configured. Per AGENTS.md (locked 2026-06-09), explicit "
    "approval is required for any auth credential use, and the user has not provided "
    "approval. Per user direction 2026-06-17 (\"no need to upload to github\"), GitHub "
    "filing is not in scope for this session. All text is in <font name=\"Courier\">PRs/</font> "
    "ready for copy-paste.",
    P))

doc.build(story)
print(f"[build_report_v6d6e] wrote {OUT_PDF}")
print(f"Size: {os.path.getsize(OUT_PDF):,} bytes")
