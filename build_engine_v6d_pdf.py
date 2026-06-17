#!/usr/bin/env python3
"""Build a syntax-highlighted PDF of the v6d.1 engine code."""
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

ENGINE_PATH = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine_v6d2.bak.jl"
OUT_PDF = "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf"
TITLE = "FUSE NT-FPP Lengyel v6d.1 \u2014 Engine Source (Syntax-Highlighted)"

with open(ENGINE_PATH, "rb") as f:
    raw = f.read()
md5 = hashlib.md5(raw).hexdigest()
code = raw.decode("utf-8", errors="replace")
n_lines = code.count("\n") + 1
size_bytes = len(raw)
SUBTITLE = f"fuse_engine_v6d2.bak.jl \u2014 {n_lines} lines, {size_bytes} bytes, MD5 {md5}"
GENERATED = "2026-06-16 13:30 SGT"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#1a365d"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)

formatter = HtmlFormatter(style="colorful", linenos="inline", linenostart=1, full=True, title="fuse_engine_v6d2.bak.jl")
highlighted = highlight(code, JuliaLexer(), formatter)

import re
def html_to_pre(html_str):
    html_str = re.sub(r'^<div class="highlight"><pre>', '', html_str)
    html_str = re.sub(r'</pre></div>$', '', html_str)
    return html_str

doc = SimpleDocTemplate(OUT_PDF, pagesize=A4,
                        leftMargin=10*mm, rightMargin=10*mm,
                        topMargin=12*mm, bottomMargin=12*mm,
                        title=TITLE, author="Hermes (NT-FPP sandbox)")

story = []
story.append(Paragraph(TITLE, H1))
story.append(Paragraph(f"Generated: {GENERATED}", P))
story.append(Paragraph(SUBTITLE, P))
story.append(Paragraph(
    "This is the v6d.1 engine source. It is the v6c engine with two surgical additions: "
    "(1) Priority A Stangeby impurity-API shim (3 new JSON fields in gather_result), "
    "(2) Priority B PT boundary outline guard (60-line block that reads /tmp/fuse_bnd_diag.json "
    "and overrides q_perp_peak when it exceeds 1e4 MW/m\u00b2).",
    P))
story.append(Spacer(1, 4*mm))

inner = html_to_pre(highlighted)
para = Preformatted(inner, P)
story.append(para)
doc.build(story)
print(f"Wrote: {OUT_PDF}")
print(f"Size: {os.path.getsize(OUT_PDF)} bytes")
