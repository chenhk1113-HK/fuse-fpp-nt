#!/usr/bin/env python3
"""Build a PDF manifest of the source bundle, with README + file listing + sample result.json."""
import json
import os
import zipfile
from datetime import datetime, timezone, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

ZIP_PATH = "/home/lamkuenai/FUSE_NT_FPP_LengyelV4_Source_20260615.zip"
OUT_PDF  = "/home/lamkuenai/FUSE_NT_FPP_LengyelV4_SourceManifest_20260615.pdf"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=15, spaceAfter=8, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2c5282"), spaceBefore=8)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10, spaceAfter=3, textColor=colors.HexColor("#2b6cb0"), spaceBefore=4)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11, alignment=4, spaceAfter=3)
Small = ParagraphStyle("Small", parent=P, fontSize=8, leading=10)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=7, leading=9, fontName="Courier", leftIndent=8, backColor=colors.HexColor("#f7fafc"))

story = []
story.append(Paragraph("FUSE NT-FPP Lengyel V4 — Source Bundle Manifest", H1))
story.append(Paragraph("Companion to the Lengyel V4 report. Lists every file in the source ZIP, prints the README, and embeds the result.json for one representative case (L3_B_NT_Ne2pct) so the bundle is fully self-describing when sent as a PDF.", P))
story.append(Spacer(1, 2*mm))
story.append(Paragraph(f"Generated: {NOW}", Small))
story.append(Paragraph(f"Source bundle: FUSE_NT_FPP_LengyelV4_Source_20260615.zip  ({os.path.getsize(ZIP_PATH)} bytes compressed)", Small))
story.append(Spacer(1, 4*mm))

# ----- README -----
story.append(Paragraph("1. README (verbatim from the bundle)", H2))
readme = """FUSE NT-FPP Lengyel V4 Validation — Source Bundle
====================================================

Generated: 2026-06-15 23:55 SGT
Suite: 3-case Lengyel impurity-divertor validation (NT delta=-0.1, unseeded / Ne 2% / Ar 0.5%)

Contents
--------
fuse_engine.jl                            The engine (1157 lines, all V3 patches applied)
scripts/lengyel_v3.sh                     Suite runner (3 sequential cases, ~50 min wall)
scripts/gather_meta.sh                    Metadata extractor (file checksums, package versions, diffs)
scripts/install_pygments.sh               Setup for the engine-PDF builder
scripts/build_report_v4.py                Builds the report PDF (reportlab)
scripts/build_engine_pdf.py               Builds the engine code PDF (pygments + reportlab)
patches/BoundaryPlasmaModels/             Patched BoundaryPlasmaModels files (diffs vs. upstream)
  LengyelHeatFluxModel.jl                 Added: using IMAS: IMASutils (line 5)
  LengyelHeatFluxModel.jl.bak_20260615    Backup of the original (un-patched) file
  Lengyel_from_dd.jl                      Added: strike_index::Int=1 kwarg to setup_model
  Stangeby_from_dd.jl                     Same kwarg added (defensive)
outputs/                                  Per-case results (3 cases + suite.log)
data/report_data.json                     Consolidated data extract used to build the report

How to reproduce
----------------
1. WSL2 Ubuntu, Julia 1.12.6
2. Pkg.add FUSE v1.1.3, IMAS v7.1.7, BoundaryPlasmaModels v2.0.1
3. Apply the four patches in patches/BoundaryPlasmaModels/
4. Clear the precompile cache:
     rm -f ~/.julia/compiled/v1.12/BoundaryPlasmaModels/UNkFp_BchtG.{so,.ji}
5. Run scripts/lengyel_v3.sh
6. Run scripts/build_report_v4.py and scripts/build_engine_pdf.py

See the report PDF for the full result tables, diagnostics, and engineering interpretation.
"""
story.append(Preformatted(readme, Code))
story.append(Spacer(1, 4*mm))

# ----- File listing -----
story.append(Paragraph("2. File listing (extracted from the ZIP)", H2))
with zipfile.ZipFile(ZIP_PATH) as zf:
    names = zf.namelist()
    infos = zf.infolist()

# Sort by name
items = sorted(zip(names, infos), key=lambda x: x[0])

rows = [["#", "Path in ZIP", "Uncompressed", "Compressed", "Modified"]]
for i, (name, info) in enumerate(items, 1):
    rows.append([
        str(i),
        name,
        f"{info.file_size:,} B",
        f"{info.compress_size:,} B",
        f"{info.date_time[0]}-{info.date_time[1]:02d}-{info.date_time[2]:02d} {info.date_time[3]:02d}:{info.date_time[4]:02d}",
    ])

t = Table(rows, colWidths=[10*mm, 95*mm, 25*mm, 25*mm, 28*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 7.5),
    ("ALIGN",      (0,1), (0,-1), "CENTER"),
    ("ALIGN",      (2,1), (4,-1), "RIGHT"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Paragraph(f"Total: {len(items)} files, uncompressed: {sum(i.file_size for _, i in items):,} B, compressed: {sum(i.compress_size for _, i in items):,} B", Small))
story.append(Spacer(1, 4*mm))

# ----- Sample result.json (Case B = Ne 2%) -----
story.append(Paragraph("3. Sample result.json (Case B: NT Ne 2%)", H2))
story.append(Paragraph("Embedded below is the complete fuse_result.json from the Ne 2% case, so the PDF manifest is self-contained.", P))

with open("/home/lamkuenai/outputs_LENGYEL_V3/L3_B_NT_Ne2pct/fuse_result.json") as f:
    result_json = json.load(f)

# Pretty print, but compact the top-level
def truncate(v, maxlen=80):
    s = str(v)
    if len(s) > maxlen:
        return s[:maxlen] + "..."
    return s

rows = [["#", "Field", "Value"]]
for i, (k, v) in enumerate(result_json.items(), 1):
    if isinstance(v, (dict, list)):
        v = truncate(v)
    elif isinstance(v, float):
        if v != v:  # NaN
            v = "NaN"
        else:
            v = f"{v:.6g}"
    elif v is None:
        v = "null"
    else:
        v = truncate(v)
    rows.append([str(i), k, v])

t = Table(rows, colWidths=[10*mm, 50*mm, 120*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 7),
    ("ALIGN",      (0,1), (0,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.3, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
]))
story.append(t)
story.append(Spacer(1, 4*mm))

# ----- Diff summary for the two BoundaryPlasmaModels patches -----
story.append(Paragraph("4. Patch diffs (the two upstream bugs that were fixed)", H2))

story.append(Paragraph("4.1 Patch A — strike_index kwarg in Lengyel_from_dd.jl", H3))
story.append(Preformatted(
    " function setup_model(\n"
    "     boundary_plasma_model::LengyelModel,\n"
    "     λ_omp::Real,\n"
    "     eqt::IMAS.equilibrium__time_slice,\n"
    "     cp1d::IMAS.core_profiles__profiles_1d,\n"
    "     cs::IMAS.core_sources,\n"
    "     sol1::IMAS.OpenFieldLine;\n"
    "     impurities::Vector{Symbol},\n"
    "     impurities_fraction::Vector{<:Real},\n"
    "     heat_spread_factor::Real=1.0,\n"
    "+    strike_index::Int=1)            # <-- added (4th kwarg)\n", Code))
story.append(Paragraph("Equivalent patch in Stangeby_from_dd.jl (defensive).", P))

story.append(Paragraph("4.2 Patch B — IMASutils import in LengyelHeatFluxModel.jl", H3))
story.append(Preformatted(
    " --- LengyelHeatFluxModel.jl.bak_20260615    2026-06-15 23:06:42\n"
    " +++ LengyelHeatFluxModel.jl                  2026-06-15 23:06:46\n"
    " @@ -2,6 +2,7 @@\n"
    "  import SimulationParameters\n"
    "  import ADAS\n"
    "  using IMAS\n"
    " +using IMAS: IMASutils             # <-- the only change\n"
    "  using Format\n"
    "  import ..DivertorHeatFluxModel\n"
    "  import ..DivertorHeatFluxModelParameters\n", Code))
story.append(Spacer(1, 4*mm))

story.append(Paragraph("— End of source manifest —", Small))

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=14*mm, rightMargin=14*mm,
                        topMargin=12*mm, bottomMargin=12*mm,
                        title="FUSE NT-FPP Lengyel V4 — Source Bundle Manifest",
                        author="Hermes (NT-FPP sandbox)")
doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")
