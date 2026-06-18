#!/usr/bin/env python3
"""Generate the bundle_zip_contents.pdf — mechanical index of v1.0.0_bundle.zip."""
import os, zipfile
from datetime import datetime, timezone, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

zip_path = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.0.0_bundle.zip"
out_pdf  = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v1.0.0/v1_0_0_bundle_zip_contents.pdf"

with zipfile.ZipFile(zip_path) as z:
    infos = z.infolist()
    total_u = sum(i.file_size for i in infos)
    total_c = sum(i.compress_size for i in infos)
    n = len(infos)

infos.sort(key=lambda i: i.filename)

doc = SimpleDocTemplate(
    out_pdf, pagesize=A4,
    leftMargin=15*mm, rightMargin=15*mm,
    topMargin=12*mm, bottomMargin=12*mm,
    title="v1.0.0 Bundle — Zip Contents", author="Hermes v1.0.0 bundle",
)
styles = getSampleStyleSheet()
N = styles["BodyText"]; N.fontSize = 8; N.leading = 10

story = [
    Paragraph("v1.0.0 Bundle — Zip Contents Index", styles["Heading1"]),
    Paragraph(
        f"Every file in <i>outputs/v1.0.0_bundle.zip</i> as of {NOW}. "
        f"{n} files, {total_u:,} bytes uncompressed, "
        f"{total_c:,} bytes compressed ({total_c/total_u*100:.1f}%). "
        "Engine: v6d.6k-nanfix2 (commit cd11cc6, tag v6d.6k-nanfix2 on wip/v6d.6f-unitsfix). "
        "W_th + plasma_volume both physically correct. 4/4 tests green.",
        N,
    ),
    Spacer(1, 6),
]

data = [["Path (in zip)", "Size (B)", "Compressed (B)"]]
for i in infos:
    rel = i.filename
    if rel.startswith("v1.0.0/"):
        rel = rel[len("v1.0.0/"):]
    data.append([rel, f"{i.file_size:,}", f"{i.compress_size:,}"])
data.append(["TOTAL", f"{total_u:,}", f"{total_c:,}"])

t = Table(data, colWidths=[130*mm, 22*mm, 22*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7),
    ("ALIGN", (1,1), (-1,-1), "RIGHT"),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("GRID", (0,0), (-1,-1), 0.25, colors.grey),
    ("BACKGROUND", (0,-1), (-1,-1), colors.lightgrey),
    ("FONTNAME", (0,-1), (-1,-1), "Helvetica-Bold"),
]))
story.append(t)

doc.build(story)
print(f"Wrote: {out_pdf}  ({os.path.getsize(out_pdf):,} B)")
print(f"Bundle: {n} files, {total_u:,} B uncompressed, {total_c:,} B compressed")
