#!/usr/bin/env python3
"""Convert reviewer-deliverable markdown files to PDF."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.lib import colors

SRC_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt"
OUT_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/reviewer_deliverables"
os.makedirs(OUT_DIR, exist_ok=True)

FILES = [
    ("PRs/Issue_FPP_core_profiles_H98_data.md", "Issue — FPP core_profiles grid.volume convention (V_enclosed(ρ) vs dV)"),
    ("RELEASE_NOTES.md",                        "Release Notes — engine milestone, upstream fixes pending"),
]

styles = getSampleStyleSheet()
H1 = styles["Heading1"]
H2 = styles["Heading2"]
H3 = styles["Heading3"]
N  = ParagraphStyle("body", parent=styles["BodyText"], fontSize=8, leading=10)
CODE = ParagraphStyle("code", parent=N, fontName="Courier", fontSize=6.5, leading=8, leftIndent=10, backColor=colors.HexColor("#f0f0f0"))


def render(src_path, out_pdf, title):
    with open(src_path, encoding="utf-8") as f:
        lines = f.readlines()

    doc = SimpleDocTemplate(
        out_pdf, pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=12*mm, bottomMargin=12*mm,
        title=title, author="Hermes v6d.6k-nanfix2",
    )

    story = [Paragraph(title, H1), Spacer(1, 6)]

    in_code = False
    in_table = False
    table_rows = []
    for line in lines:
        raw = line.rstrip("\n")
        if raw.lstrip().startswith("|") and raw.rstrip().endswith("|"):
            cells = [c.strip() for c in raw.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells if c):
                continue
            row = [Paragraph(c.replace("`", ""), N) for c in cells]
            if not in_table:
                in_table = True
                table_rows = [row]
            else:
                table_rows.append(row)
            continue
        else:
            if in_table:
                if table_rows:
                    n_cols = max(len(r) for r in table_rows)
                    for r in table_rows:
                        while len(r) < n_cols:
                            r.append(Paragraph("", N))
                    t = Table(table_rows, colWidths=[(175 / n_cols) * mm] * n_cols)
                    t.setStyle(TableStyle([
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0e0e0")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 7),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]))
                    story.append(t)
                    story.append(Spacer(1, 4))
                table_rows = []
                in_table = False
        if raw.lstrip().startswith("```"):
            in_code = not in_code
            story.append(Spacer(1, 2))
            continue
        if in_code:
            esc = raw.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(esc or "&nbsp;", CODE))
            continue
        if raw.startswith("# "):
            story.append(Paragraph(raw[2:], H1)); story.append(Spacer(1, 4)); continue
        if raw.startswith("## "):
            story.append(Paragraph(raw[3:], H2)); story.append(Spacer(1, 3)); continue
        if raw.startswith("### "):
            story.append(Paragraph(raw[4:], H3)); story.append(Spacer(1, 2)); continue
        if raw.startswith("> "):
            esc = raw[2:].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(f"<i>{esc}</i>", N)); continue
        if raw.startswith("- "):
            esc = raw[2:].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(f"&bull; {esc}", N)); continue
        if raw.strip():
            esc = raw.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(esc, N))
        else:
            story.append(Spacer(1, 2))

    doc.build(story)
    print(f"Wrote: {out_pdf}  ({os.path.getsize(out_pdf):,} B)")


for rel, title in FILES:
    src = os.path.join(SRC_DIR, rel)
    out = os.path.join(OUT_DIR, os.path.basename(rel).replace(".md", ".pdf"))
    if not os.path.isfile(src):
        print(f"SKIP (missing): {src}")
        continue
    render(src, out, title)
