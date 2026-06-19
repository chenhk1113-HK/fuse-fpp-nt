#!/usr/bin/env python3
"""Build Engine Code PDF for v1.1.0 bundle.

Reads code/server/fuse_engine.jl and renders as a formatted PDF with line numbers.
"""
from datetime import datetime, timezone, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Preformatted,
)
from reportlab.lib.enums import TA_LEFT

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")
DATE_SHORT = datetime.now(SGT).strftime("%Y%m%d")

PROJ_ROOT = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt")
ENGINE_FILE = PROJ_ROOT / "code" / "server" / "fuse_engine.jl"
JSON_SAFE_FILE = PROJ_ROOT / "code" / "server" / "json_safe.jl"
STANGEBY_FILE = PROJ_ROOT / "code" / "stangeby_postprocess.py"
OUT_DIR = PROJ_ROOT / "outputs" / f"v1.1.0_{DATE_SHORT}"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = OUT_DIR / f"FPP_FUSE_LengyelV1_1_0_EngineCode_{DATE_SHORT}.pdf"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=8, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=6, textColor=colors.HexColor("#2c5282"))
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=11)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=7, leading=9, fontName="Courier")
Small = ParagraphStyle("Small", parent=P, fontSize=8, leading=10)

story = []

story.append(Paragraph("FPP/FUSE Lengyel Engine Code — v1.1.0 (v6d.6o-clirefactor)", H1))
story.append(Paragraph(f"Generated: {NOW}", Small))
story.append(Paragraph(f"Engine: code/server/fuse_engine.jl ({ENGINE_FILE.stat().st_size:,} bytes)", Small))
story.append(Paragraph(f"JSON-safe helper: code/server/json_safe.jl ({JSON_SAFE_FILE.stat().st_size:,} bytes)", Small))
story.append(Paragraph(f"Phase 3 Stangeby post-processor: code/stangeby_postprocess.py ({STANGEBY_FILE.stat().st_size:,} bytes)", Small))
story.append(Spacer(1, 4*mm))


def render_source(path: Path, title: str, language: str = "julia"):
    """Render a source file as a single Preformatted block with line numbers."""
    story.append(Paragraph(title, H2))
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    # Pre-formatted with line numbers as a 6-char prefix
    body = "\n".join(f"{i+1:5d}  {ln}" for i, ln in enumerate(lines))
    story.append(Preformatted(body, Code))
    story.append(PageBreak())


render_source(ENGINE_FILE, "code/server/fuse_engine.jl (115 KB, 2143 lines)")
render_source(JSON_SAFE_FILE, "code/server/json_safe.jl (1.7 KB)")
render_source(STANGEBY_FILE, "code/stangeby_postprocess.py (11 KB, Reimold 2017 Stangeby post-processor)")

doc = SimpleDocTemplate(
    str(OUT_PDF), pagesize=A4,
    leftMargin=12*mm, rightMargin=12*mm,
    topMargin=12*mm, bottomMargin=12*mm,
    title="FPP/FUSE Lengyel Engine Code v1.1.0",
    author="K Lam",
)
doc.build(story)
print(f"Wrote: {OUT_PDF}")
print(f"Size: {OUT_PDF.stat().st_size} bytes")