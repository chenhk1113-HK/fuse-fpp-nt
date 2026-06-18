#!/usr/bin/env python3
"""Build a PDF that mirrors the v1.0.0_bundle.zip structure.

Reads the zip directly so the listing matches what's inside byte-for-byte.
"""
import os
import zipfile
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

# --- inputs ---------------------------------------------------------------
ZIP_PATH = "/home/lamkuenai/v1.0.0_bundle.zip"  # local copy for reading
OUT_PDF = "/home/lamkuenai/v1_0_0_bundle_zip_contents.pdf"

# Per-file purpose annotations (matches the bundle's README / RELEASE_NOTES)
PURPOSES = {
    # root
    "README.md":                            "Bundle entry-point (5.5 KB)",
    "VERSION.md":                           "Version scheme + bump rules (2.3 KB)",
    "CHANGELOG.md":                         "Per-release change history, v1.0.0 entry (4.7 KB)",
    "RELEASE_NOTES.md":                     "Full release notes + caveats + deliverable list (7.7 KB)",
    "FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf": "Release PDF (25 KB, 9 sections, telegram-attached)",
    # code/
    "code/fuse_engine.jl":                  "v6d.6i engine — F1 units + F5 IDS /1e6 + Step 6 bulk-impurity CLI (102 KB, 1956 lines)",
    "code/fuse_server.py":                  "TCP server 127.0.0.1:8080 (46 KB)",
    "code/run_lengyel_nt_3case.sh":         "Canonical 3-case Lengyel/NT runner with --bulk-impurity Ne (4.5 KB)",
    "code/launch_fuse_server.sh":           "Server launcher (130 B)",
    "code/restart_server.sh":               "Server restart helper (350 B)",
    # scripts/
    "scripts/run_v4_parallel.sh":           "Parallel 2-of-3 launcher, ~17 min wall (1.6 KB)",
    # docs/
    "docs/README.md":                       "Project root README, VC-improved (5.4 KB)",
    "docs/CHANGELOG.md":                    "Project root CHANGELOG, engine tag history v0.6.0..v0.6.5 (9.4 KB)",
    "docs/CONTRIBUTING.md":                 "Dev workflow (6.5 KB)",
    "docs/PROGRESS.md":                     "Session-by-session engineering log (10.4 KB)",
    "docs/v6d6g_ne0_first_success.md":      "First ne0 success report (4.9 KB)",
    "docs/v6d6h_run_report.md":             "Step 5 IDS units fix report (5.5 KB)",
    "docs/v6d6i_bulk_impurity_run_report.md": "Step 6 bulk-impurity fix report (8.2 KB) — the bug v1.0.0 fixes",
    # outputs/
    "outputs/ne0_v4_Ne_bulk_result.json":   "ne0 case — unseeded, Ne bulk — divertor_status=OK, Q=4.80, H98=1.05 (7776 B)",
    "outputs/ne0_v4_Ne_bulk.log":           "ne0 case log, ~17 min wall, 632.8s total runtime (5174 B)",
    "outputs/ne2p_v4_Ne_bulk_result.json":  "ne2p case — Ne 2% divertor seeding, Ne bulk — q_rad=44.74 MW/m² (7873 B)",
    "outputs/ne2p_v4_Ne_bulk.log":          "ne2p case log (5383 B)",
    "outputs/ar0p5_v4_Ne_bulk_result.json": "ar0p5 case — Ar 0.5% divertor seeding, Ne bulk — q_rad=34.24 MW/m² (7880 B)",
    "outputs/ar0p5_v4_Ne_bulk.log":         "ar0p5 case log (5343 B)",
    "outputs/ne0_v3_result.json":           "ne0 v3 (Kr bulk) for delta comparison — Prad=-252 MW, H98=NaN (7793 B)",
    "outputs/ne0_v3.log":                   "ne0 v3 log (5081 B)",
    "outputs/ne2p_v3_result.json":          "ne2p v3 (Kr bulk) for delta comparison (7899 B)",
    "outputs/ne2p_v3.log":                  "ne2p v3 log (5249 B)",
    "outputs/ar0p5_v3_result.json":         "ar0p5 v3 (Kr bulk) for delta comparison (7902 B)",
    "outputs/ar0p5_v3.log":                 "ar0p5 v3 log (5291 B)",
    # tests/
    "tests/README.md":                      "Test suite index (1.6 KB)",
    "tests/run_all_tests.sh":               "Full test runner (2.7 KB)",
    "tests/run_all_full.sh":                "Full integration test runner (2.0 KB)",
    "tests/run_all_quick.sh":               "Quick smoke-test runner (3.4 KB)",
    "tests/run_all_verification.jl":        "Julia verification runner (6.3 KB)",
    "tests/test_units_f1_standalone.jl":    "F1 standalone units verification (5.8 KB)",
    "tests/test_units_f1_quantitative.jl":  "F1 quantitative with synthetic BPM values 50–2000 MW/m² (4.6 KB)",
    "tests/test_psol_f2_math.jl":           "F2 P_SOL fallback math (7.0 KB)",
    "tests/test_h98_canonical.jl":          "H98 = IPB98(y,2) bit-exact equivalence (4.9 KB)",
    "tests/test_ipb98y2_canonical.py":      "Python equivalent of H98 IPB98(y,2) test (4.8 KB)",
    "tests/test_f3_static_analysis.jl":     "F3 redundancy check (REDUNDANT, REVERTED) (4.0 KB)",
    "tests/test_overradiation_diagnostic.jl": "Kr over-radiation diagnostic (5.4 KB)",
    "tests/test_pt_guard.sh":               "PT-GUARD behaviour tests (482 B)",
    "tests/test_engine_parses.sh":          "Engine parse-check (1.7 KB)",
    "tests/test_stangeby_shim.sh":          "Stangeby shim (legacy, abandoned) (550 B)",
    "tests/test_ci_guard.sh":               "CI guard — fails if q_perp>1e4 AND !pt_guard_triggered (613 B)",
    "tests/test_boundary_closed_curve.py":  "Boundary curve closure test (3.0 KB)",
    "tests/test_nt_bit_identical.py":       "NT shape reproduction test (3.9 KB)",
    "tests/test_qrad_regression.py":        "q_rad regression suite (2.5 KB)",
}

# --- styles ---------------------------------------------------------------
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=8, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=10)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=11, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=6)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9.5, leading=12, alignment=TA_JUSTIFY, spaceAfter=4)
Small = ParagraphStyle("Small", parent=P, fontSize=8, leading=10)
Bullet = ParagraphStyle("Bullet", parent=P, leftIndent=14, bulletIndent=4, spaceAfter=2)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=7.5, leading=9, fontName="Courier", leftIndent=10, backColor=colors.HexColor("#f7fafc"))

story = []

# --- cover ----------------------------------------------------------------
story.append(Paragraph("v1.0.0 Bundle — Zip Contents Index", H1))
story.append(Paragraph(
    "Complete listing of every file in <i>outputs/v1.0.0_bundle.zip</i>, with original size, "
    "compressed size, and purpose. Generated directly from the zip so the index matches the "
    "archive byte-for-byte.", P))
story.append(Spacer(1, 4*mm))
story.append(Paragraph(f"<b>Generated:</b> {NOW}", Small))
story.append(Paragraph("<b>Source:</b> outputs/v1.0.0_bundle.zip", Small))
story.append(Paragraph("<b>Bundle version:</b> v1.0.0 (semver) &nbsp;·&nbsp; <b>Engine:</b> v6d.6i &nbsp;·&nbsp; <b>Branch:</b> wip/v6d.6f-unitsfix @ 6411c37", Small))
story.append(Spacer(1, 6*mm))

# --- summary table --------------------------------------------------------
# Read zip first to compute stats
if not os.path.exists(ZIP_PATH):
    # fall back to /mnt/c/ path
    ZIP_PATH = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.0.0_bundle.zip"

with zipfile.ZipFile(ZIP_PATH) as z:
    infos = z.infolist()
    # filter out directory entries
    file_infos = [i for i in infos if not i.is_dir()]
    total_files = len(file_infos)
    total_uncomp = sum(i.file_size for i in file_infos)
    total_comp = sum(i.compress_size for i in file_infos)
    zip_disk = os.path.getsize(ZIP_PATH)

# Group by top-level
groups = {}
for i in file_infos:
    rel = i.filename
    if rel.startswith('v1.0.0/'):
        rel = rel[7:]
    if '/' in rel:
        top = rel.split('/')[0]
    else:
        top = '(root)'
    groups.setdefault(top, []).append((rel, i.file_size, i.compress_size))

story.append(Paragraph("Summary", H2))
sum_rows = [
    ["Metric", "Value"],
    ["Total entries in zip",  f"{len(infos)} ({total_files} files + {len(infos)-total_files} dir entries)"],
    ["Files by group",
        ", ".join(f"{g} ({len(f)})" for g, f in sorted(groups.items()))],
    ["Total uncompressed",    f"{total_uncomp:,} bytes ({total_uncomp/1024:.1f} KB)"],
    ["Total in zip (compressed)", f"{total_comp:,} bytes ({total_comp/1024:.1f} KB)"],
    ["Zip on disk",           f"{zip_disk:,} bytes ({zip_disk/1024:.1f} KB)"],
    ["Compression ratio",     f"{total_comp/total_uncomp*100:.1f}% (engine .jl compresses best, ~28%)"],
]
t = Table(sum_rows, colWidths=[55*mm, 110*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a365d")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

story.append(PageBreak())

# --- per-group listings ---------------------------------------------------
ORDER = [
    ('(root)',     "Top-level files (5) — entry points"),
    ('code',       "code/ (5 files) — production engine + runner + server"),
    ('scripts',    "scripts/ (1 file) — parallel launcher"),
    ('docs',       "docs/ (7 files) — engineering reports + project metadata"),
    ('outputs',    "outputs/ (12 files) — 3-case validation artifacts (v3 Kr + v4 Ne)"),
    ('tests',      "tests/ (19 files) — full test suite + verification runners"),
]

for top, label in ORDER:
    if top not in groups:
        continue
    files = sorted(groups[top])
    story.append(Paragraph(label, H2))

    hdr = ["#", "Path", "Original", "Zip", "Purpose"]
    rows_data = []
    for idx, (rel, us, cs) in enumerate(files, 1):
        purpose = PURPOSES.get(rel, "")
        # Wrap path in a paragraph so it stays in the cell
        path_para = Paragraph(f"<font face='Courier' size='7.5'>{rel}</font>", Small)
        purpose_para = Paragraph(purpose, Small)
        rows_data.append([
            str(idx),
            path_para,
            f"{us:>7,} B",
            f"{cs:>7,} B",
            purpose_para,
        ])

    t = Table([hdr] + rows_data, colWidths=[10*mm, 60*mm, 22*mm, 22*mm, 51*mm], repeatRows=1)
    style = [
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,0), 9),
        ("FONTSIZE",   (0,1), (-1,-1), 7.5),
        ("ALIGN",      (0,1), (0,-1), "CENTER"),
        ("ALIGN",      (2,1), (3,-1), "RIGHT"),
        ("VALIGN",     (0,0), (-1,-1), "TOP"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,1), (-1,-1), 3),
        ("BOTTOMPADDING", (0,1), (-1,-1), 3),
    ]
    # Highlight v4 result JSONs (the validated output)
    for ri, (rel, us, cs) in enumerate(files, 1):
        if '_v4_Ne_bulk_result.json' in rel:
            style.append(("BACKGROUND", (0,ri), (-1,ri), colors.HexColor("#f0fff4")))
        elif '_v3_result.json' in rel:
            style.append(("BACKGROUND", (0,ri), (-1,ri), colors.HexColor("#fef5e7")))
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 3*mm))

    # Sub-summary for this group
    grp_size = sum(us for _, us, _ in files)
    grp_comp = sum(cs for _, cs, _ in files)
    story.append(Paragraph(
        f"<b>{top}/ subtotal:</b> {len(files)} files, {grp_size:,} B uncompressed, "
        f"{grp_comp:,} B in zip ({grp_comp/grp_size*100:.0f}% of original)",
        Small))
    story.append(Spacer(1, 3*mm))
    story.append(PageBreak())

# --- legend ---------------------------------------------------------------
story.append(Paragraph("Legend & Highlights", H2))

legend_rows = [
    ["Colour", "Meaning"],
    ["Green row", "v4 (Ne bulk) result JSONs — the validated output this bundle ships"],
    ["Amber row", "v3 (Kr bulk) result JSONs — pre-fix baseline, preserved for delta comparison"],
    ["White row", "Source / docs / tests / scripts"],
]
t = Table(legend_rows, colWidths=[30*mm, 135*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (0,1), (-1,1), colors.HexColor("#f0fff4")),
    ("BACKGROUND", (0,2), (-1,2), colors.HexColor("#fef5e7")),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

# --- how to use ----------------------------------------------------------
story.append(Paragraph("How to Use This Bundle", H2))
story.append(Paragraph(
    "<b>1. Extract the zip</b> to any directory. It contains a single <i>v1.0.0/</i> subdirectory.",
    P))
story.append(Preformatted(
    "unzip v1.0.0_bundle.zip\n"
    "# creates: v1.0.0/\n"
    "#          v1.0.0/README.md\n"
    "#          v1.0.0/code/fuse_engine.jl\n"
    "#          v1.0.0/tests/test_*.jl\n"
    "#          ... 49 entries total\n",
    Code))

story.append(Paragraph(
    "<b>2. Read these first</b> (in order):",
    P))
for s in [
    "<b>v1.0.0/README.md</b> — bundle entry-point, headline numbers, quickstart",
    "<b>v1.0.0/RELEASE_NOTES.md</b> — TL;DR + 3-case comparison + caveats + v1.1.0 plan",
    "<b>v1.0.0/docs/v6d6i_bulk_impurity_run_report.md</b> — full Step 6 validation report (the bug v1.0.0 fixes)",
    "<b>v1.0.0/FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf</b> — single-PDF view of the release (also attached separately to the Telegram message)",
]:
    story.append(Paragraph(s, Bullet, bulletText="•"))

story.append(Paragraph(
    "<b>3. Run the validation</b> (requires WSL Ubuntu + Julia 1.12.6 + FUSE stack):",
    P))
story.append(Preformatted(
    "# copy engine + runner to project tree (if extracting outside the project)\n"
    "cp v1.0.0/code/fuse_engine.jl       <project>/code/server/\n"
    "cp v1.0.0/code/run_lengyel_nt_3case.sh <project>/code/server/\n"
    "\n"
    "# run 3-case suite (~30 min serial, ~17 min parallel)\n"
    "wsl -d Ubuntu bash -c \"cd <project> && bash outputs/v1.0.0/code/run_lengyel_nt_3case.sh\"\n"
    "\n"
    "# or run parallel\n"
    "wsl -d Ubuntu bash -c \"bash <project>/outputs/v1.0.0/scripts/run_v4_parallel.sh\"\n"
    "\n"
    "# run test suite\n"
    "wsl -d Ubuntu bash -c \"cd <project> && bash outputs/v1.0.0/tests/run_all_quick.sh\"\n",
    Code))

story.append(Paragraph(
    "<b>4. Verify reproducibility</b>: the result JSONs in <i>outputs/</i> are deterministic for "
    "this engine version + input. Re-running the suite yields byte-identical (or near-identical, "
    "< 0.1% drift) divertor fields. The qualitative result — divertor_status=OK, H98 finite, "
    "Prad physical — is reproducible.", P))

story.append(Spacer(1, 6*mm))

# --- footer --------------------------------------------------------------
story.append(Paragraph("— End of zip contents index —", Small))
story.append(Spacer(1, 2*mm))
story.append(Paragraph(
    f"Generated by Hermes from <i>{os.path.basename(ZIP_PATH)}</i> at {NOW}.", Small))

# --- build ---------------------------------------------------------------
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title="v1.0.0 Bundle — Zip Contents Index",
                        author="Hermes")

doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")
print(f"Total pages used: estimated {len(groups)+2} (per-group + cover + legend)")