#!/usr/bin/env python3
"""Build a syntax-highlighted PDF of the v6c engine code."""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
from reportlab.lib.enums import TA_LEFT

from pygments import highlight
from pygments.lexers import JuliaLexer
from pygments.formatters import HtmlFormatter

import os
import hashlib

ENGINE_PATH = "/home/lamkuenai/fuse_engine_v6c.jl"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6_EngineCode_20260616.pdf"
TITLE = "FUSE NT-FPP Lengyel v6 \u2014 Engine Source (Syntax-Highlighted)"

with open(ENGINE_PATH, "rb") as f:
    raw = f.read()
md5 = hashlib.md5(raw).hexdigest()
code = raw.decode("utf-8", errors="replace")
n_lines = code.count("\n") + 1
size_bytes = len(raw)
SUBTITLE = f"fuse_engine_v6c.jl \u2014 {n_lines} lines, {size_bytes} bytes, MD5 {md5}"
GENERATED = "2026-06-16 11:08 SGT"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)

formatter = HtmlFormatter(style="colorful", linenos="inline", linenostart=1, full=True, title="fuse_engine_v6c.jl")
highlighted = highlight(code, JuliaLexer(), formatter)

import re
def html_to_pre(html_str):
    html_str = re.sub(r'^<div class="highlight"><pre>', '', html_str)
    html_str = re.sub(r'</pre></div>$', '', html_str)
    def span_repl(m):
        color = m.group(1)
        text = m.group(2)
        return f'<font color="{color}">{text}</font>'
    html_str = re.sub(r'<span style="color: #([0-9a-fA-F]+)">(.*?)</span>', span_repl, html_str, flags=re.DOTALL)
    html_str = re.sub(r'<span style="color: #888888">(\s*\d+\s*)</span>', r'<font color="#888888">\1</font>', html_str)
    return html_str

body_html = re.search(r'<div class="highlight">.*</div>', highlighted, re.DOTALL)
if body_html:
    inner = body_html.group(0)
    pre_content = html_to_pre(inner)
else:
    pre_content = code

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=12*mm, rightMargin=12*mm,
                        topMargin=12*mm, bottomMargin=12*mm,
                        title="FUSE NT-FPP Lengyel v6 \u2014 Engine Source",
                        author="Hermes (NT-FPP sandbox)")

story = []
story.append(Paragraph(TITLE, H1))
story.append(Paragraph(SUBTITLE, P))
story.append(Paragraph(f"Generated: {GENERATED}", P))
story.append(Spacer(1, 4*mm))

pre_style = ParagraphStyle("Pre", parent=styles["Code"], fontSize=6, leading=7.5, fontName="Courier")
story.append(Preformatted(pre_content, pre_style))

doc.build(story)
print(f"Wrote: {OUT_PDF}  ({os.path.getsize(OUT_PDF)} bytes)")
