#!/usr/bin/env python3
"""Build a syntax-highlighted PDF of the engine code."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak
from reportlab.lib.enums import TA_LEFT

from pygments import highlight
from pygments.lexers import JuliaLexer, BashLexer, PythonLexer
from pygments.formatters import HtmlFormatter

import os

ENGINE_PATH = "/home/lamkuenai/fuse_engine.jl"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV4_EngineCode_20260615.pdf"
TITLE = "FUSE NT-FPP Lengyel V4 — Engine Source (Syntax-Highlighted)"
SUBTITLE = "fuse_engine.jl — 1157 lines, 59220 bytes, MD5 4a9b10d7af65bf08496dda90f7a7844e"
GENERATED = "2026-06-15 23:55 SGT"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=10, spaceAfter=4, textColor=colors.HexColor("#2c5282"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=6.5, leading=8, fontName="Courier", leftIndent=4)
Toc  = ParagraphStyle("Toc",  parent=P, fontSize=8, leading=10, leftIndent=10)

# HTML formatter with Pygments
formatter = HtmlFormatter(
    style="colorful",
    linenos="inline",
    linenostart=1,
    full=True,
    title="fuse_engine.jl",
)

with open(ENGINE_PATH) as f:
    code = f.read()

highlighted = highlight(code, JuliaLexer(), formatter)
# Strip out the HTML wrapper to get just the body
import re
body_match = re.search(r'<div class="highlight"><table class="highlighttable">.*?</table></div>', highlighted, re.DOTALL)
if not body_match:
    # alternative pattern
    body_match = re.search(r'<pre>.*?</pre>', highlighted, re.DOTALL)
body_html = body_match.group(0) if body_match else highlighted

# Build the PDF
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=12*mm, rightMargin=12*mm,
                        topMargin=12*mm, bottomMargin=12*mm,
                        title="FUSE NT-FPP Lengyel V4 — Engine Source",
                        author="Hermes (NT-FPP sandbox)")

story = []
story.append(Paragraph(TITLE, H1))
story.append(Paragraph(SUBTITLE, P))
story.append(Paragraph(f"Generated: {GENERATED}", P))
story.append(Spacer(1, 4*mm))

# We can render the highlighted HTML by converting to Preformatted with the HTML inside.
# ReportLab supports <font> tags and <span> tags with color.
# We'll do a simpler approach: use the HTML's <span style="color: #xxxx"> directly
# Convert the Pygments HTML to a Preformatted-friendly string.

def html_to_pre(html_str):
    """Convert Pygments HTML to a string that ReportLab's <pre> can render.
    The spans have inline color styles which we keep."""
    # Remove the wrapping <div><pre>...</pre></div>
    html_str = re.sub(r'^<div class="highlight"><pre>', '', html_str)
    html_str = re.sub(r'</pre></div>$', '', html_str)
    # Replace <span style="color: #XXXXXX">...</span> with <font color="#XXXXXX">...</font>
    def span_repl(m):
        color = m.group(1)
        text = m.group(2)
        return f'<font color="{color}">{text}</font>'
    html_str = re.sub(r'<span style="color: #([0-9a-fA-F]+)">(.*?)</span>', span_repl, html_str, flags=re.DOTALL)
    # Replace the line-number cells (gutter) with non-color
    html_str = re.sub(r'<span style="color: #888888">(\s*\d+\s*)</span>', r'<font color="#888888">\1</font>', html_str)
    return html_str

# Get the body of the HTML
body_html = re.search(r'<div class="highlight">.*</div>', highlighted, re.DOTALL)
if body_html:
    inner = body_html.group(0)
    pre_content = html_to_pre(inner)
else:
    pre_content = code

# Wrap in a Paragraph with monospace font
mono = ParagraphStyle("Mono", parent=styles["Code"], fontSize=6, leading=7.5, fontName="Courier")

# Split by lines for proper Paragraph rendering
# ReportLab Paragraph handles a single line better than a huge block.
# We'll embed as Preformatted which handles long content.
pre_style = ParagraphStyle("Pre", parent=styles["Code"], fontSize=6, leading=7.5, fontName="Courier")
story.append(Preformatted(pre_content, pre_style))

doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")
