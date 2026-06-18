#!/usr/bin/env python3
"""Combine all v1.0.0 PDFs into a single master PDF.

Sources (in order):
  - v1.0.0/FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf  (release summary, 9 pages)
  - v1.0.0/v1_0_0_bundle_zip_contents.pdf               (zip index, 4 pages)
  - v1.0.0/readable_pdfs/*.pdf                          (49 per-file PDFs, all but the duplicate release)

Skips:
  - v1.0.0/v1_0_0_full_readable.pdf  (147-page mega — would duplicate the per-file content)
  - readable_pdfs/v1.0.0__FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf.pdf  (just a metadata page about the release PDF)

Output:
  - v1.0.0/v1_0_0_combined.pdf  (single PDF with cover + TOC + all content)
"""
import os
import glob
from datetime import datetime, timezone, timedelta

import pypdf
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

WSL_BASE = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.0.0"
OUT_PDF = f"{WSL_BASE}/v1_0_0_combined.pdf"

# --- collect PDFs in order ------------------------------------------------
SECTIONS = []  # list of (category, label, pdf_path, page_count)

# 1. Release summary
release_pdf = f"{WSL_BASE}/FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf"
SECTIONS.append((
    "Release Summary",
    "Release summary — TL;DR, headline numbers, validation tables, versioning, reproducibility",
    release_pdf,
    len(PdfReader(release_pdf).pages),
))

# 2. Zip contents index
zip_index_pdf = f"{WSL_BASE}/v1_0_0_bundle_zip_contents.pdf"
SECTIONS.append((
    "Zip Contents Index",
    "Mechanical index — every file in v1.0.0_bundle.zip with original size, compressed size, and purpose",
    zip_index_pdf,
    len(PdfReader(zip_index_pdf).pages),
))

# 3. Per-file PDFs grouped by directory
PER_FILE_DIR = f"{WSL_BASE}/readable_pdfs"
per_file_pdfs = sorted(glob.glob(f"{PER_FILE_DIR}/*.pdf"))

# Skip the duplicate "metadata about the release PDF" entry — it's a stub
SKIP_NAMES = {
    "v1.0.0__FPP_FUSE_LengyelV1_0_0_Bundle_20260618.pdf.pdf",
}

# Group by directory prefix
GROUPS = {"(root)": [], "code": [], "scripts": [], "docs": [], "outputs": [], "tests": []}
for p in per_file_pdfs:
    fname = os.path.basename(p)
    if fname in SKIP_NAMES:
        continue
    # Extract logical path from name like "v1.0.0__code__fuse_engine.jl.pdf"
    # = v1.0.0 / <group> / <name>.pdf  OR  v1.0.0 / <name>.pdf (root)
    name_no_pdf = fname[:-4]  # strip .pdf
    parts = name_no_pdf.split('__')
    # parts[0] = "v1.0.0"
    if len(parts) >= 3:
        group = parts[1]
        rest = '__'.join(parts[2:])
        logical = f"{group}/{rest}"
    else:
        group = "(root)"
        logical = '__'.join(parts[1:])
    if group in GROUPS:
        GROUPS[group].append((logical, p, len(PdfReader(p).pages)))

# Sort each group and add to SECTIONS
GROUP_LABELS = {
    "(root)": "Top-level files",
    "code":   "code/ — engine + runner + server",
    "scripts":"scripts/ — parallel launcher",
    "docs":   "docs/ — engineering reports + project metadata",
    "outputs":"outputs/ — 3-case validation artifacts (v3 Kr + v4 Ne)",
    "tests":  "tests/ — full test suite + verification runners",
}
for group in ["(root)", "code", "scripts", "docs", "outputs", "tests"]:
    items = sorted(GROUPS[group])
    for logical, p, pages in items:
        SECTIONS.append((group, logical, p, pages))

# --- build cover + TOC ----------------------------------------------------
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=22, spaceAfter=10, textColor=colors.HexColor("#1a365d"), alignment=TA_CENTER)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#2c5282"))
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=10, leading=13, alignment=TA_JUSTIFY, spaceAfter=4)
Small = ParagraphStyle("Small", parent=P, fontSize=9, leading=11)
Bullet = ParagraphStyle("Bullet", parent=P, leftIndent=14, bulletIndent=4, spaceAfter=2)
Cover = ParagraphStyle("Cover", parent=P, fontSize=11, leading=15, alignment=TA_CENTER, spaceAfter=4)

# Build a scratch PDF for the cover/TOC, then merge with content PDFs
import io
scratch_buffer = io.BytesIO()
doc = SimpleDocTemplate(scratch_buffer, pagesize=A4,
                        leftMargin=18*mm, rightMargin=18*mm,
                        topMargin=20*mm, bottomMargin=20*mm,
                        title="v1.0.0 Bundle — Combined PDF",
                        author="Hermes v1.0.0 bundle")

cover_story = []

# ---- Cover page ----
cover_story.append(Spacer(1, 40*mm))
cover_story.append(Paragraph("v1.0.0 Bundle — Combined PDF", H1))
cover_story.append(Paragraph("<i>FPP/FUSE Lengyel NT Validation Suite</i>", Cover))
cover_story.append(Spacer(1, 15*mm))

cover_story.append(Paragraph(f"<b>Generated:</b> {NOW}", Cover))
cover_story.append(Paragraph("<b>Bundle version:</b> v1.0.0 (semver)", Cover))
cover_story.append(Paragraph("<b>Engine version:</b> v6d.6i (annotated tag, local-only)", Cover))
cover_story.append(Paragraph("<b>Branch:</b> wip/v6d.6f-unitsfix @ b1f2b6b", Cover))
cover_story.append(Paragraph("<b>Workspace:</b> C:\\Users\\lamkuenai\\projects\\fuse-sandbox-nt\\outputs\\v1.0.0\\", Cover))
cover_story.append(Spacer(1, 8*mm))

# Stats
total_pages = sum(p for _, _, _, p in SECTIONS)
total_size = sum(os.path.getsize(p) for _, _, p, _ in SECTIONS)
n_files = len(SECTIONS)
cover_story.append(Paragraph(
    f"<b>This PDF:</b> {n_files} source PDFs concatenated, "
    f"{total_pages:,} pages total, "
    f"source files {total_size:,} bytes ({total_size/1024:.1f} KB)",
    Cover))
cover_story.append(Spacer(1, 8*mm))

cover_story.append(Paragraph(
    "<b>What's inside (in order):</b><br/>"
    "&nbsp;&nbsp;• Release summary (9 pages)<br/>"
    "&nbsp;&nbsp;• Zip contents index (4 pages)<br/>"
    "&nbsp;&nbsp;• All per-file PDFs (~130 pages)<br/>"
    "&nbsp;&nbsp;<i>Skipped:</i> the 147-page mega-PDF (v1_0_0_full_readable.pdf) "
    "since per-file content is already included above; also skipped the metadata-stub "
    "PDF about the release PDF (it just says 'see the release PDF').",
    P))
cover_story.append(PageBreak())

# ---- TOC page ----
cover_story.append(Paragraph("Table of Contents", H2))
cover_story.append(Spacer(1, 4*mm))

toc_rows = [["#", "Section", "Source PDF", "Pages"]]
running_page = 1  # cover takes 1
for i, (cat, label, path, pages) in enumerate(SECTIONS, 1):
    toc_rows.append([str(i), f"<b>{cat}</b>: {label}", os.path.basename(path), str(pages)])
    running_page += pages
toc_rows.append(["", "<b>TOTAL</b>", f"<b>{n_files} PDFs</b>", f"<b>{total_pages:,}</b>"])

t = Table(toc_rows, colWidths=[12*mm, 90*mm, 50*mm, 18*mm], repeatRows=1)
style = [
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,0), 9),
    ("FONTSIZE",   (0,1), (-1,-1), 8.5),
    ("ALIGN",      (0,1), (0,-1), "CENTER"),
    ("ALIGN",      (3,1), (3,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "TOP"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-2), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#e2e8f0")),
    ("FONTNAME",   (0,-1), (-1,-1), "Helvetica-Bold"),
    ("LEFTPADDING", (0,0), (-1,-1), 4),
    ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING", (0,0), (-1,-1), 3),
    ("BOTTOMPADDING", (0,0), (-1,-1), 3),
]
t.setStyle(TableStyle(style))
cover_story.append(t)
cover_story.append(Spacer(1, 8*mm))

# Stats summary
cover_story.append(Paragraph("Per-section summary", H3))
section_rows = []
current_cat = None
for cat, label, path, pages in SECTIONS:
    if cat != current_cat:
        section_rows.append([cat, "", "", ""])
        current_cat = cat
    section_rows.append(["", f"&nbsp;&nbsp;{label}", os.path.basename(path), str(pages)])

# Subtotal per category
cat_totals = {}
for cat, _, _, pages in SECTIONS:
    cat_totals[cat] = cat_totals.get(cat, 0) + pages
section_rows.append(["", "", "", ""])
section_rows.append(["<b>Total</b>", "", "", f"<b>{total_pages:,}</b>"])

t = Table(section_rows, colWidths=[20*mm, 105*mm, 35*mm, 15*mm], repeatRows=0)
t.setStyle(TableStyle([
    ("FONTSIZE",   (0,0), (-1,-1), 8.5),
    ("VALIGN",     (0,0), (-1,-1), "TOP"),
    ("ALIGN",      (3,1), (3,-1), "CENTER"),
    ("LEFTPADDING", (0,0), (-1,-1), 4),
    ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING", (0,0), (-1,-1), 2),
    ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME",   (0,-1), (-1,-1), "Helvetica-Bold"),
]))
cover_story.append(t)

# Subtotals table
cover_story.append(Spacer(1, 4*mm))
sub_rows = [["Category", "PDFs", "Pages"]]
for cat in ["Release Summary", "Zip Contents Index", "(root)", "code", "scripts", "docs", "outputs", "tests"]:
    n = sum(1 for c, _, _, _ in SECTIONS if c == cat)
    p = cat_totals.get(cat, 0)
    if n > 0:
        sub_rows.append([cat, str(n), str(p)])
sub_rows.append(["TOTAL", str(len(SECTIONS)), str(total_pages)])
t = Table(sub_rows, colWidths=[80*mm, 30*mm, 30*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
    ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
    ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE",   (0,0), (-1,-1), 9),
    ("ALIGN",      (1,1), (-1,-1), "CENTER"),
    ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
    ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
    ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#e2e8f0")),
    ("FONTNAME",   (0,-1), (-1,-1), "Helvetica-Bold"),
]))
cover_story.append(t)

doc.build(cover_story)
scratch_buffer.seek(0)

# --- merge ---------------------------------------------------------------
writer = PdfWriter()

# Add cover/TOC pages
cover_pdf = PdfReader(scratch_buffer)
for page in cover_pdf.pages:
    writer.add_page(page)

# Add each section's PDF
for cat, label, path, pages in SECTIONS:
    print(f"  adding: {cat:20s}  {os.path.basename(path):60s}  {pages} pages")
    reader = PdfReader(path)
    for page in reader.pages:
        writer.add_page(page)

# Set PDF metadata
writer.add_metadata({
    "/Title": "v1.0.0 Bundle — Combined PDF",
    "/Author": "Hermes v1.0.0 bundle",
    "/Subject": f"FPP/FUSE Lengyel NT Validation Suite — {len(SECTIONS)} PDFs, {total_pages:,} pages",
    "/Keywords": "FPP FUSE Lengyel NT validation v1.0.0 v6d.6i",
    "/Creator": "pypdf 6.13.3 + reportlab (combine_pdfs.py)",
    "/Producer": "Hermes v1.0.0 delivery",
    "/CreationDate": NOW,
})

with open(OUT_PDF, "wb") as f:
    writer.write(f)

print()
print(f"Wrote: {OUT_PDF}")
print(f"  Size: {os.path.getsize(OUT_PDF):,} bytes ({os.path.getsize(OUT_PDF)/1024:.1f} KB)")
print(f"  Pages: {total_pages + 2} (cover + TOC + {total_pages} content)")