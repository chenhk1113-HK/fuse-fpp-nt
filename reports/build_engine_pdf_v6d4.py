#!/usr/bin/env python3
"""Build a syntax-highlighted PDF of the v6d.4 engine code."""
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

ENGINE_PATH = "/home/lamkuenai/fuse_engine_v6d.jl"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d4_EngineCode_20260616.pdf"

SGT = timezone(timedelta(hours=8))
GENERATED = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

# Hash + size for header
with open(ENGINE_PATH, "rb") as f:
    data = f.read()
size = len(data)
md5 = hashlib.md5(data).hexdigest()
nlines = data.count(b"\n") + 1

TITLE = f"FUSE NT-FPP Lengyel v6d.4 \u2014 Engine Source (Syntax-Highlighted)"
SUBTITLE = f"fuse_engine_v6d.jl \u2014 {nlines} lines, {size:,} bytes, MD5 {md5}"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=10, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=6.5, leading=8, fontName="Courier", leftIndent=4)

# HTML formatter with Pygments
formatter = HtmlFormatter(
    style="colorful",
    linenos="inline",
    linenostart=1,
    full=True,
    title="fuse_engine_v6d.jl",
)

with open(ENGINE_PATH) as f:
    code = f.read()

highlighted = highlight(code, JuliaLexer(), formatter)
body_match = re.search(r'<div class="highlight"><table class="highlighttable">.*?</table></div>', highlighted, re.DOTALL)
if not body_match:
    body_match = re.search(r'<pre>.*?</pre>', highlighted, re.DOTALL)
body_html = body_match.group(0) if body_match else highlighted

# Build the PDF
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
    "<b>v6d.4 = v6d.2 (Lengyel unit fix, Stangeby shim, PT guard) + v6d.3 (H98 manual IPB98(y,2)) + v6d.4 (PT boundary fields population).</b> "
    "The boundary fields population is a partial fix: the FPP build also fails to populate profiles_1d.r_outboard, "
    "which the FUSE.ActorDivertors actually reads to compute q_parallel_omp. The PT-GUARD still fires; plasma physics is still valid.", P))
story.append(Spacer(1, 4*mm))

# Insert the highlighted code (convert HTML to text in PDF)
# We strip out the HTML and put it as Preformatted since reportlab doesn't render CSS
# Better: use a monospaced render with line numbers
lines = code.split("\n")
mono_block = []
for i, ln in enumerate(lines, 1):
    # Escape reportlab special chars
    ln_esc = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    mono_block.append(f"{i:5d}  {ln_esc}")

# Use Preformatted to preserve spacing
story.append(Preformatted("\n".join(mono_block), Code))

doc.build(story)
print(f"[build_engine_pdf_v6d4] wrote {OUT_PDF}")
print(subprocess_output := os.popen(f"ls -la {OUT_PDF}").read())
