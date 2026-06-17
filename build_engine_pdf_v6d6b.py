#!/usr/bin/env python3
"""Build a syntax-highlighted PDF of the v6d.5 engine code."""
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

from pygments import highlight
from pygments.lexers import JuliaLexer
from pygments.formatters import HtmlFormatter

ENGINE_PATH = "/home/lamkuenai/fuse_engine_v6d6a.jl"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d6b_EngineCode_20260617.pdf"

SGT = timezone(timedelta(hours=8))
GENERATED = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

with open(ENGINE_PATH, "rb") as f:
    data = f.read()
size = len(data)
md5 = hashlib.md5(data).hexdigest()
nlines = data.count(b"\n") + 1

TITLE = f"FUSE NT-FPP Lengyel v6d.5 \u2014 Engine Source (Syntax-Highlighted)"
SUBTITLE = f"fuse_engine_v6d5.jl \u2014 {nlines} lines, {size:,} bytes, MD5 {md5}"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=10, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=6.5, leading=8, fontName="Courier", leftIndent=4)

formatter = HtmlFormatter(style="colorful", linenos="inline", linenostart=1, full=True, title="fuse_engine_v6d5.jl")

with open(ENGINE_PATH) as f:
    code = f.read()

highlighted = highlight(code, JuliaLexer(), formatter)
body_match = re.search(r'<div class="highlight"><table class="highlighttable">.*?</table></div>', highlighted, re.DOTALL)
if not body_match:
    body_match = re.search(r'<pre>.*?</pre>', highlighted, re.DOTALL)
body_html = body_match.group(0) if body_match else highlighted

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
    "<b>v6d.5 = v6d.4 (PT partial fix, H98 manual) + v6d.5 changes:</b> "
    "(1) H98 sanity check \u2014 independent W_th/P_loss calculation, flags H98_status='manual_checked_but_suspect' if EFL tau_e disagrees by >3x. "
    "(2) tau_e_MW mislabel fix \u2014 renamed to tau_e_s, tau_e_MW kept as deprecated alias. "
    "(3) Option B fallback \u2014 populates profiles_1d.r_outboard from bnd_diag.R_geo + a_minor for PT diagnostics.", P))
story.append(Spacer(1, 4*mm))

lines = code.split("\n")
mono_block = []
for i, ln in enumerate(lines, 1):
    ln_esc = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    mono_block.append(f"{i:5d}  {ln_esc}")

story.append(Preformatted("\n".join(mono_block), Code))

doc.build(story)
print(f"[build_engine_pdf_v6d5] wrote {OUT_PDF}")
print(os.popen(f"ls -la {OUT_PDF}").read())
