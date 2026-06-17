#!/usr/bin/env python
"""
make_pdfs.py - Convert README.md, fuse_engine.jl, compute_hand_Q.jl into PDFs.

Approach (simpler and reliable):
  - README: line-by-line MD parser -> reportlab platypus
  - Code:   line-by-line render with Courier font + line numbers + minimal
            keyword/comment coloring via simple string matching
"""
from pathlib import Path
from datetime import datetime

ARCHIVE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\archive_20260614_NT_v6_final")
OUT_DIR  = ARCHIVE / "pdfs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

README_MD    = ARCHIVE / "README.md"
ENGINE_JL    = ARCHIVE / "fuse_engine.jl"
COMPUTE_JL   = ARCHIVE / "compute_hand_Q.jl"
README_PDF   = OUT_DIR / "README.pdf"
ENGINE_PDF   = OUT_DIR / "fuse_engine.pdf"
COMPUTE_PDF  = OUT_DIR / "compute_hand_Q.pdf"

# =================================================================
# Helpers
# =================================================================
def esc(s):
    """Escape for reportlab Paragraph inline HTML."""
    return (s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
             .replace('"',"&quot;"))

# Simple Julia/Python syntax colorizer — tokenize a single line, then
# re-emit as reportlab-friendly inline <font color="..."> spans.
import re
KW = {"function","end","if","elseif","else","for","while","do","return",
      "break","continue","try","catch","finally","throw","using","import",
      "module","begin","let","local","global","const","struct","mutable",
      "abstract","type","quote","macro","true","false","nothing","NaN","Inf",
      "in","isa","where","super"}

# We split the line into tokens using a single regex that matches comments,
# strings, numbers, identifiers, and other punctuation. The other tokens
# are passed through as-is.
TOK_RE = re.compile(
    r"(?P<comment>\#.*?$)"
    r"|(?P<string>\"(?:\\.|[^\"\\])*\")"
    r"|(?P<number>\b\d+\.?\d*(?:[eE][-+]?\d+)?\b)"
    r"|(?P<ident>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<other>.)",
    re.MULTILINE
)

def _emit_token(kind, text):
    """Colorize a single token for reportlab."""
    e = esc(text)
    if kind == "comment":
        return f"<font color='#888888'><i>{e}</i></font>"
    if kind == "string":
        return f"<font color='#117733'>{e}</font>"
    if kind == "number":
        return f"<font color='#0055aa'>{e}</font>"
    if kind == "ident":
        if text in KW:
            return f"<font color='#7a1f7d'><b>{e}</b></font>"
        # function call: name followed by (
        # handled in 'other' by re-scan, simpler to do it here:
        return e
    return e

def _colorize_with_keywords(line, py_kw=()):
    """Apply token coloring, then a second pass to highlight function calls."""
    out = []
    prev_was_ident = False
    tokens = list(TOK_RE.finditer(line))
    for i, m in enumerate(tokens):
        kind = m.lastgroup
        text = m.group()
        out.append(_emit_token(kind, text))
        # If this token is an ident and the next non-whitespace is '(',
        # colorize the ident as a function (blue bold). Simple check on
        # the next token.
        if kind == "ident":
            # peek next token
            nxt = tokens[i+1] if i+1 < len(tokens) else None
            if nxt and nxt.group() == "(":
                # rewrite: take the last <font...>...</font> we just added
                # for this ident. We did `_emit_token("ident", text)` which
                # for non-keyword returns plain esc(text). So wrap the last
                # emitted piece.
                plain = esc(text)
                colored = f"<font color='#0055aa'><b>{plain}</b></font>"
                out[-1] = colored
    return "".join(out) or "&nbsp;"

def colorize_line_julia(line):
    return _colorize_with_keywords(line)

PY_KW = ("def","return","if","elif","else","for","while","in","is",
         "not","and","or","try","except","finally","raise","import",
         "from","as","with","class","pass","break","continue","lambda",
         "True","False","None","global","nonlocal","yield","async","await")
def colorize_line_py(line):
    return _colorize_with_keywords(line, py_kw=PY_KW)


# =================================================================
# README -> PDF
# =================================================================
def md_to_pdf(md_path: Path, pdf_path: Path, title: str):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor, black, grey
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Preformatted, Table, TableStyle,
                                    HRFlowable, KeepTogether)
    from reportlab.lib.enums import TA_LEFT

    md_text = md_path.read_text(encoding="utf-8")

    styles = getSampleStyleSheet()
    H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=20, spaceAfter=12,
                        textColor=HexColor("#1a3a5c"), spaceBefore=4)
    H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=15, spaceAfter=8,
                        textColor=HexColor("#2a4a6c"), spaceBefore=12)
    H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=12, spaceAfter=6,
                        textColor=HexColor("#3a5a7c"), spaceBefore=8)
    BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13,
                          spaceAfter=4, alignment=TA_LEFT)
    CODE = ParagraphStyle("Code", parent=styles["Code"], fontSize=7.5, leading=9.5,
                          leftIndent=6, rightIndent=6, spaceBefore=2, spaceAfter=6,
                          backColor=HexColor("#f4f4f4"), borderColor=grey,
                          borderWidth=0.3, borderPadding=4, textColor=black,
                          fontName="Courier")
    QUOTE = ParagraphStyle("Quote", parent=BODY, leftIndent=18, rightIndent=18,
                           fontSize=9, textColor=HexColor("#555555"),
                           spaceAfter=6)
    LI    = ParagraphStyle("li", parent=BODY, leftIndent=18, bulletIndent=6)
    META  = ParagraphStyle("meta", parent=BODY, fontSize=8, textColor=grey, spaceAfter=10)

    flow = []
    flow.append(Paragraph(title, H1))
    flow.append(Paragraph(
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
        f"FUSE sandbox NT investigation | K Lam &amp; Hermes",
        META))

    in_code = False
    code_buf = []
    in_table = False
    table_rows = []

    def flush_code():
        if code_buf:
            text = "\n".join(code_buf)
            flow.append(Preformatted(esc(text), CODE))
            code_buf.clear()

    def flush_table():
        if not table_rows:
            return
        parsed = []
        for r in table_rows:
            cells = [c.strip() for c in r.strip().strip("|").split("|")]
            cells = [Paragraph(esc(c).replace("\\*\\*","").replace("**",""), BODY)
                     for c in cells]
            parsed.append(cells)
        # drop separator row
        parsed = [r for r in parsed
                  if not all(set(c.text.replace(" ","").replace("&gt;","")
                                  .replace("&lt;",""))
                              <= set("-:") for c in r)]
        if not parsed:
            return
        t = Table(parsed, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), HexColor("#e8eef5")),
            ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",   (0,0), (-1,-1), 8.5),
            ("GRID",       (0,0), (-1,-1), 0.25, HexColor("#cccccc")),
            ("VALIGN",     (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING",(0,0), (-1,-1), 4),
            ("RIGHTPADDING",(0,0),(-1,-1), 4),
            ("TOPPADDING", (0,0), (-1,-1), 3),
            ("BOTTOMPADDING",(0,0),(-1,-1),3),
        ]))
        flow.append(t)
        flow.append(Spacer(1, 0.06*inch))
        table_rows.clear()

    for raw_line in md_text.splitlines():
        line = raw_line.rstrip()
        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                flush_table()
                in_code = True
            continue
        if in_code:
            code_buf.append(line)
            continue
        if line.lstrip().startswith("|") and line.rstrip().endswith("|"):
            in_table = True
            table_rows.append(line)
            continue
        else:
            if in_table:
                flush_table()
                in_table = False
        if not line.strip():
            flow.append(Spacer(1, 0.04*inch))
            continue
        if line.startswith("# "):
            flow.append(Paragraph(esc(line[2:]), H1))
        elif line.startswith("## "):
            flow.append(Paragraph(esc(line[3:]), H2))
        elif line.startswith("### "):
            flow.append(Paragraph(esc(line[4:]), H3))
        elif line.startswith("#### "):
            flow.append(Paragraph(esc(line[5:]),
                ParagraphStyle("H4", parent=H3, fontSize=10.5, spaceBefore=4)))
        elif line.lstrip().startswith("> "):
            flow.append(Paragraph(esc(line.lstrip()[2:]), QUOTE))
        elif line.strip() in ("---","***","___"):
            flow.append(HRFlowable(width="100%", thickness=0.5,
                                   color=HexColor("#cccccc"),
                                   spaceBefore=4, spaceAfter=6))
        elif line.lstrip().startswith("- "):
            flow.append(Paragraph("• " + esc(line.lstrip()[2:]), LI))
        elif len(line) > 2 and line[0].isdigit() and line[1:3] in (". ", ") "):
            flow.append(Paragraph(esc(line),
                ParagraphStyle("ol", parent=BODY, leftIndent=18)))
        else:
            t = esc(line)
            # restore <b> we may want (we don't currently use them, but harmless)
            flow.append(Paragraph(t, BODY))

    flush_table()
    flush_code()

    doc = SimpleDocTemplate(str(pdf_path), pagesize=LETTER,
                            leftMargin=0.7*inch, rightMargin=0.7*inch,
                            topMargin=0.7*inch, bottomMargin=0.7*inch,
                            title=title, author="K Lam")
    doc.build(flow)
    print(f"✓ {pdf_path}  ({pdf_path.stat().st_size//1024} KB)")


# =================================================================
# Code file -> PDF (line-by-line with simple syntax coloring)
# =================================================================
def code_to_pdf(jl_path: Path, pdf_path: Path, title: str, colorizer):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor, black, grey
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    PageBreak)
    src = jl_path.read_text(encoding="utf-8")
    lines = src.split("\n")
    n_lines = len(lines)

    styles = getSampleStyleSheet()
    TITLE = ParagraphStyle("T", parent=styles["Title"], fontSize=20,
                           textColor=HexColor("#1a3a5c"), spaceAfter=6)
    SUB   = ParagraphStyle("S", parent=styles["BodyText"], fontSize=9,
                           textColor=grey, spaceAfter=14)
    # line paragraph: monospace, small, with right-aligned line number
    LN = ParagraphStyle("LN", parent=styles["Code"], fontSize=7.2, leading=9,
                        fontName="Courier", textColor=HexColor("#aaaaaa"),
                        alignment=2)  # right-align
    LINE = ParagraphStyle("CodeLine", parent=styles["Code"],
                          fontSize=7.2, leading=9, fontName="Courier",
                          leftIndent=0, rightIndent=0, spaceBefore=0, spaceAfter=0)
    ROW  = ParagraphStyle("Row", parent=styles["Code"], fontSize=7.2, leading=9,
                          fontName="Courier", leftIndent=0, rightIndent=0,
                          spaceBefore=0, spaceAfter=0)

    flow = []
    flow.append(Paragraph(title, TITLE))
    flow.append(Paragraph(
        f"Source: {jl_path.name} ({jl_path.stat().st_size//1024} KB, "
        f"{n_lines} lines) | Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        SUB))

    # Build a table of [line_num | code] rows so the line numbers stay
    # nicely aligned and the code wraps naturally.
    from reportlab.platypus import Table, TableStyle
    data = []
    width_ln = 0.30 * inch
    width_code = 7.0 * inch
    for i, ln in enumerate(lines, 1):
        # truncate huge lines for PDF readability
        if len(ln) > 250:
            ln_disp = ln[:247] + "..."
        else:
            ln_disp = ln
        data.append([
            Paragraph(f"{i:>4}", LN),
            Paragraph(colorizer(ln_disp), LINE),
        ])

    t = Table(data, colWidths=[width_ln, width_code])
    t.setStyle(TableStyle([
        ("VALIGN",   (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",(0,0),(-1,-1), 2),
        ("RIGHTPADDING",(0,0),(-1,-1), 2),
        ("TOPPADDING",(0,0),(-1,-1), 0),
        ("BOTTOMPADDING",(0,0),(-1,-1), 0),
        # alternating row backgrounds
        ("BACKGROUND", (0,0), (-1,0), HexColor("#f7faff")),
        ("BACKGROUND", (0,1), (-1,1), HexColor("#ffffff")),
        ("ROWBACKGROUNDS", (0,0), (-1,-1),
         [HexColor("#f7faff"), HexColor("#ffffff")]),
    ]))
    flow.append(t)

    doc = SimpleDocTemplate(str(pdf_path), pagesize=LETTER,
                            leftMargin=0.5*inch, rightMargin=0.5*inch,
                            topMargin=0.6*inch, bottomMargin=0.6*inch,
                            title=title, author="K Lam")
    doc.build(flow)
    print(f"✓ {pdf_path}  ({pdf_path.stat().st_size//1024} KB, {n_lines} lines)")


# =================================================================
# Run
# =================================================================
if __name__ == "__main__":
    print("Generating PDFs...")
    md_to_pdf(README_MD, README_PDF, "FUSE NT Investigation — README")
    code_to_pdf(ENGINE_JL,  ENGINE_PDF, "fuse_engine.jl — Production Engine", colorize_line_julia)
    code_to_pdf(COMPUTE_JL, COMPUTE_PDF, "compute_hand_Q.jl — Hand Q Analysis", colorize_line_py)
    print("\nAll PDFs generated in:", OUT_DIR)
