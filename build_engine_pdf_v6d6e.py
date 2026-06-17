#!/usr/bin/env python3
"""Build syntax-highlighted PDF of the v6d.6a engine code (Windows paths)."""
import os
import re
import hashlib
from datetime import datetime, timezone, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak
from reportlab.lib.enums import TA_LEFT

BUNDLE = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b"
OUT_DIR = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt"

ENGINE_PATH = os.path.join(BUNDLE, "fuse_engine_v6d6a.jl")
OUT_PDF = os.path.join(OUT_DIR, "FUSE_NT_FPP_LengyelV6d6e_EngineCode_20260617.pdf")

SGT = timezone(timedelta(hours=8))
GENERATED = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

with open(ENGINE_PATH, "rb") as f:
    data = f.read()
size = len(data)
md5 = hashlib.md5(data).hexdigest()
nlines = data.count(b"\n") + 1

TITLE = f"FUSE NT-FPP Lengyel v6d.6e \u2014 Engine Source (Syntax-Highlighted)"
SUBTITLE = f"fuse_engine_v6d6a.jl \u2014 {nlines} lines, {size:,} bytes, MD5 {md5}"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=10, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=6.5, leading=8, fontName="Courier", leftIndent=4)

with open(ENGINE_PATH) as f:
    code = f.read()

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=12*mm, rightMargin=12*mm,
                        topMargin=15*mm, bottomMargin=15*mm,
                        title=TITLE, author="Hermes (NT-FPP sandbox)")

story = []
story.append(Paragraph(TITLE, H1))
story.append(Paragraph(f"Generated: {GENERATED}", P))
story.append(Paragraph(SUBTITLE, P))
story.append(Paragraph(
    "FUSE 1.1.3 | IMAS 7.1.7 | BoundaryPlasmaModels wMW3T | WSL2 Ubuntu 24.04", P))
story.append(Spacer(1, 4*mm))
story.append(Paragraph(
    "<b>v6d.6e = v6d.6a engine + v6d.6b Tier-3 sweep + upstream package:</b> "
    "Same engine as v6d.6a (md5 899b7f0d, 1956 lines). v6d.6e adds Tier-3 "
    "Lengyel minimal sweep (NT unseeded + NT Ne 2%), dormant Stangeby 3-case "
    "runner (gated on BPM PR), and a copy-paste-ready upstream package: 2 PR "
    "descriptions (BPM Stangeby impurity API, FPP PT profiles_1d) + 1 issue "
    "(FPP core-profiles H98) + PRs/README.md. No new physics runs in v6d.6e.",
    P))

lines = code.split("\n")
mono_block = []
for i, ln in enumerate(lines, 1):
    ln_esc = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    mono_block.append(f"{i:5d}  {ln_esc}")

story.append(Preformatted("\n".join(mono_block), Code))

doc.build(story)
print(f"[build_engine_pdf_v6d6e] wrote {OUT_PDF}")
print(f"Size: {os.path.getsize(OUT_PDF):,} bytes")
