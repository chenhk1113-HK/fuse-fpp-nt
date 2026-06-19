#!/usr/bin/env python3
"""Bundle the 3 reviewer deliverables into one PDF."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
)
from reportlab.lib import colors

SRC_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt"
OUT_DIR = os.path.join(SRC_DIR, "outputs", "reviewer_deliverables")
os.makedirs(OUT_DIR, exist_ok=True)
OUT_PDF = os.path.join(OUT_DIR, "reviewer_comment_19_6_responses.pdf")

styles = getSampleStyleSheet()
H1 = styles["Heading1"]
H2 = styles["Heading2"]
H3 = styles["Heading3"]
N  = ParagraphStyle("body", parent=styles["BodyText"], fontSize=8, leading=10)
CODE = ParagraphStyle("code", parent=N, fontName="Courier", fontSize=6, leading=7.5, leftIndent=10, backColor=colors.HexColor("#f5f5f5"))
NOTE = ParagraphStyle("note", parent=N, fontSize=7, leading=9, leftIndent=8, rightIndent=8, backColor=colors.HexColor("#fff8e0"))


def render_md_to_story(path):
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    story = []
    in_code = False
    for line in lines:
        raw = line.rstrip("\n")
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
    return story


doc = SimpleDocTemplate(
    OUT_PDF, pagesize=A4,
    leftMargin=15*mm, rightMargin=15*mm,
    topMargin=12*mm, bottomMargin=12*mm,
    title="Reviewer comment 19-6 - responses (3 deliverables)",
    author="Hermes v6d.6k-nanfix2",
)

story = []
story.append(Paragraph("Reviewer comment 19-6 - responses", H1))
story.append(Paragraph(
    "Three deliverables the reviewer asked for. All committed at <font face='Courier'>4d4aaa4</font> "
    "on <font face='Courier'>wip/v6d.6f-unitsfix</font>. Engine: <b>v6d.6k-nanfix2</b>.",
    N,
))
story.append(Spacer(1, 6))
story.append(Paragraph(
    "Cross-check: the actual values (W_th=122.70 MJ, plasma_volume=345.15 m^3, "
    "tau_e_manual=1.20 s, H98=1.049) cited in the issue body match the verified "
    "result. Running the new diagnostic and CI test against "
    "<font face='Courier'>outputs/ne0_v6d6k_nanfix2_result.json</font> gives 5/5 GREEN.",
    NOTE,
))
story.append(Spacer(1, 8))

story.append(Paragraph("DELIVERABLE 1 - GitHub Issue (PRs/Issue_FPP_core_profiles_H98_data.md)", H2))
story.append(Spacer(1, 3))
story.extend(render_md_to_story(os.path.join(SRC_DIR, "PRs", "Issue_FPP_core_profiles_H98_data.md")))

story.append(PageBreak())
story.append(Paragraph("DELIVERABLE 2a - Julia Diagnostic (tests/diagnose_engine.jl)", H2))
story.append(Paragraph(
    "Prints the three tau_e methods, W_th, plasma_volume, and a verdict, in one screen.",
    N,
))
story.append(Spacer(1, 3))
story.extend(render_md_to_story(os.path.join(SRC_DIR, "tests", "diagnose_engine.jl")))

story.append(PageBreak())
story.append(Paragraph("DELIVERABLE 2b - CI Test (tests/test_diagnostic_consistency.jl)", H2))
story.append(Paragraph(
    "Walks a directory and checks every v6d.6* result JSON against the reviewer spec: "
    "W_th < 700 MJ, q_perp_peak < 1e4 MW/m^2, all tau_e pairwise ratios < 3.0x.",
    N,
))
story.append(Spacer(1, 3))
story.extend(render_md_to_story(os.path.join(SRC_DIR, "tests", "test_diagnostic_consistency.jl")))

story.append(PageBreak())
story.append(Paragraph("DELIVERABLE 3 - Release Notes (RELEASE_NOTES.md)", H2))
story.append(Paragraph(
    "The 'engine milestone - upstream fixes pending' paragraph the reviewer requested.",
    N,
))
story.append(Spacer(1, 3))
story.extend(render_md_to_story(os.path.join(SRC_DIR, "RELEASE_NOTES.md")))

doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF):,} B)")
