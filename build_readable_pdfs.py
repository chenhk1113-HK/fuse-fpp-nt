#!/usr/bin/env python3
"""Convert every file in v1.0.0_bundle.zip into readable PDFs.

Generates TWO outputs:
  1. Per-file PDFs in /home/lamkuenai/readable_pdfs/<safe_name>.pdf  (49 files)
  2. ONE mega-PDF /home/lamkuenai/v1_0_0_full_readable.pdf with everything

Renderers by category:
  - markdown:  converted to reportlab Paragraphs (headers, bold, italic, code, lists, tables)
  - code (.jl/.py/.sh): monospace Courier, line numbers, full source
  - json: pretty-printed, syntax-coloured (keys blue, strings green, numbers black)
  - log: monospace, timestamp-prefixed lines, raw as-is
  - pdf-binary: metadata page only (size, page count of original, note about content)
  - zip-binary: metadata page only
"""
import os
import io
import re
import json
import zipfile
from datetime import datetime, timezone, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    Preformatted, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

ZIP_PATH = "/home/lamkuenai/v1.0.0_bundle.zip"
PER_FILE_DIR = "/home/lamkuenai/readable_pdfs"
MEGA_PDF = "/home/lamkuenai/v1_0_0_full_readable.pdf"

# ---------------------------------------------------------------------------
# Read all files from zip into memory
# ---------------------------------------------------------------------------
with zipfile.ZipFile(ZIP_PATH) as z:
    file_entries = []
    for info in z.infolist():
        if info.is_dir():
            continue
        raw = z.read(info)
        rel = info.filename
        # Keep the v1.0.0/ prefix so combine_pdfs.py can group by directory:
        # v1.0.0__code__fuse_engine.jl.pdf → parts = [v1.0.0, code, fuse_engine.jl.pdf]
        # Without prefix: code__fuse_engine.jl.pdf → parts = [code, fuse_engine.jl.pdf] (no v1.0.0)
        # The skip list below handles the self-referencing PDF stubs.
        file_entries.append({
            'rel': rel,
            'raw': raw,
            'size': info.file_size,
            'compressed': info.compress_size,
        })

file_entries.sort(key=lambda x: x['rel'])

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
styles = getSampleStyleSheet()

# Common
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, spaceAfter=10, textColor=colors.HexColor("#1a365d"), spaceBefore=4)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=12)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=8)
H4 = ParagraphStyle("H4", parent=styles["Heading4"], fontSize=10.5, spaceAfter=3, textColor=colors.HexColor("#2b6cb0"), spaceBefore=6)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9.5, leading=12.5, alignment=TA_JUSTIFY, spaceAfter=4)
Small = ParagraphStyle("Small", parent=P, fontSize=8.5, leading=11)
Tiny = ParagraphStyle("Tiny", parent=P, fontSize=7.5, leading=9)
Bullet = ParagraphStyle("Bullet", parent=P, leftIndent=14, bulletIndent=4, spaceAfter=2)

# Code blocks (inline and block)
Code = ParagraphStyle("Code", parent=styles["Code"], fontSize=7.5, leading=9.5, fontName="Courier",
                       leftIndent=8, backColor=colors.HexColor("#f7fafc"), borderColor=colors.HexColor("#cbd5e0"),
                       borderWidth=0.5, borderPadding=4, spaceAfter=4)
InlineCode = ParagraphStyle("InlineCode", parent=P, fontName="Courier", fontSize=8.5,
                             backColor=colors.HexColor("#edf2f7"), leading=11)

# Markdown-specific
H_MD = {
    1: ParagraphStyle("MD1", parent=styles["Heading1"], fontSize=18, spaceAfter=8, textColor=colors.HexColor("#1a365d"), spaceBefore=14),
    2: ParagraphStyle("MD2", parent=styles["Heading2"], fontSize=14, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=12),
    3: ParagraphStyle("MD3", parent=styles["Heading3"], fontSize=12, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=10),
    4: ParagraphStyle("MD4", parent=styles["Heading4"], fontSize=10.5, spaceAfter=3, textColor=colors.HexColor("#2b6cb0"), spaceBefore=8),
}

# JSON-coloured styles
JSON_KEY = ParagraphStyle("JK", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#2b6cb0"))
JSON_STR = ParagraphStyle("JS", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#22863a"))
JSON_NUM = ParagraphStyle("JN", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#6f42c1"))
JSON_BOOL= ParagraphStyle("JB", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#d73a49"))
JSON_NULL= ParagraphStyle("JL", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#6a737d"))
JSON_PUNC= ParagraphStyle("JP", fontName="Courier", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#24292e"))

# Log line (monospace)
LOG_LINE = ParagraphStyle("LogLine", fontName="Courier", fontSize=7, leading=8.5, leftIndent=0)

# Source code with line numbers
def make_code_paragraph(text, lang_label=""):
    """Render source code with line numbers in a preformatted block."""
    lines = text.split('\n')
    if len(lines) > 3000:
        # truncate huge files with note
        truncated = '\n'.join(lines[:3000]) + f"\n\n... [truncated, total {len(lines)} lines] ..."
        lines = truncated.split('\n')

    line_num_width = max(3, len(str(len(lines))))
    formatted_lines = []
    for i, line in enumerate(lines, 1):
        ln = str(i).rjust(line_num_width)
        # escape XML-special chars in the source
        line_safe = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        formatted_lines.append(f"<font color='#a0aec0'>{ln}</font>  <font color='#24292e'>{line_safe if line_safe else '&nbsp;'}</font>")

    body = '\n'.join(formatted_lines)
    return Preformatted(body, ParagraphStyle(
        "SrcLine", fontName="Courier", fontSize=6.5, leading=8,
        backColor=colors.HexColor("#f7fafc"), borderColor=colors.HexColor("#cbd5e0"),
        borderWidth=0.5, borderPadding=4, leftIndent=2, rightIndent=2))

# ---------------------------------------------------------------------------
# Markdown → flowables
# ---------------------------------------------------------------------------
def md_inline_to_html(text):
    """Convert inline markdown to reportlab Paragraph HTML.

    Strategy: do all transforms in a single left-to-right scan, so tags
    generated by one rule can't be re-matched by a later rule.
    """
    s = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    out = []
    i = 0
    n = len(s)
    while i < n:
        # 1. Code span `xxx` — content is taken literally, no further transforms
        if s[i] == '`':
            j = s.find('`', i + 1)
            if j != -1:
                code = s[i+1:j]
                # Escape any remaining backticks inside (shouldn't happen)
                code = code.replace('"', '&quot;')
                out.append(f'<font face="Courier" backColor="#edf2f7">{code}</font>')
                i = j + 1
                continue
        # 2. Bold **xxx** — non-greedy, must have closing **
        if s[i:i+2] == '**':
            j = s.find('**', i + 2)
            if j != -1 and j > i + 2:
                inner = md_inline_to_html(s[i+2:j])  # recurse for nested italics etc.
                out.append(f'<b>{inner}</b>')
                i = j + 2
                continue
        # 3. Italic *xxx* — single asterisks, not adjacent to another *
        if s[i] == '*' and (i == 0 or s[i-1] != '*') and (i + 1 < n and s[i+1] != '*'):
            j = i + 1
            while j < n and s[j] != '*':
                if s[j] == '`':
                    # skip code span
                    k = s.find('`', j + 1)
                    if k != -1:
                        j = k + 1
                        continue
                    break
                j += 1
            if j < n and s[j] == '*' and (j + 1 == n or s[j+1] != '*'):
                inner = md_inline_to_html(s[i+1:j])
                out.append(f'<i>{inner}</i>')
                i = j + 1
                continue
        # 4. Italic _xxx_ — single underscores, no adjacent _
        if s[i] == '_' and (i == 0 or s[i-1] != '_') and (i + 1 < n and s[i+1] != '_'):
            j = i + 1
            while j < n and s[j] != '_':
                if s[j] == '`':
                    k = s.find('`', j + 1)
                    if k != -1:
                        j = k + 1
                        continue
                    break
                # Skip words with internal underscores like "run_lengyel_nt_3case"
                # only treat as italic if no underscore in the rest of the line and
                # word boundaries are clean
                j += 1
            # Only accept as italic if the closing _ is at end-of-word boundary
            # (avoid matching inside identifiers like foo_bar_baz)
            if j < n and s[j] == '_' and (j + 1 == n or not s[j+1].isalnum()) and not s[i+1].isdigit():
                # additional check: no underscore between i+1 and j (already true since loop breaks)
                # and the previous char (s[i-1] if exists) is not alphanumeric
                prev_ok = (i == 0) or (not s[i-1].isalnum())
                if prev_ok:
                    inner = md_inline_to_html(s[i+1:j])
                    out.append(f'<i>{inner}</i>')
                    i = j + 1
                    continue
        # 5. Link [text](url)
        if s[i] == '[':
            close_bracket = s.find(']', i + 1)
            if close_bracket != -1 and close_bracket + 1 < n and s[close_bracket + 1] == '(':
                close_paren = s.find(')', close_bracket + 2)
                if close_paren != -1:
                    label = s[i+1:close_bracket]
                    url = s[close_bracket+2:close_paren]
                    out.append(f'<font color="#2b6cb0"><u>{label}</u></font>')
                    i = close_paren + 1
                    continue
        # default: pass through
        out.append(s[i])
        i += 1
    return ''.join(out)

def render_markdown(text):
    """Convert a markdown string into a list of reportlab flowables."""
    flowables = []
    lines = text.split('\n')
    i = 0
    in_code = False
    code_buf = []
    code_lang = ""

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Fenced code block
        if stripped.startswith('```'):
            if not in_code:
                in_code = True
                code_lang = stripped[3:].strip()
                code_buf = []
            else:
                in_code = False
                flowables.append(Preformatted(
                    '\n'.join(code_buf),
                    ParagraphStyle("CB", fontName="Courier", fontSize=7.5, leading=9.5,
                                   backColor=colors.HexColor("#1a202c"),
                                   textColor=colors.HexColor("#e2e8f0"),
                                   borderColor=colors.HexColor("#2d3748"),
                                   borderWidth=0.5, borderPadding=6,
                                   leftIndent=4, rightIndent=4)))
                if code_lang:
                    flowables.append(Paragraph(f"<font color='#718096' size='7'><i>{code_lang}</i></font>", Tiny))
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        # Headers
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            content = md_inline_to_html(m.group(2))
            flowables.append(Paragraph(content, H_MD.get(level, H4)))
            i += 1
            continue

        # Horizontal rule
        if stripped in ('---', '***', '___'):
            flowables.append(Spacer(1, 2*mm))
            flowables.append(Paragraph("<hr/>", P))
            flowables.append(Spacer(1, 2*mm))
            i += 1
            continue

        # Table (markdown pipe-table)
        if '|' in line and i + 1 < len(lines) and re.match(r'^\s*\|?[\s\-:|]+\|[\s\-:|]+\s*\|?\s*$', lines[i+1]):
            # Parse table
            header_cells = [c.strip() for c in stripped.strip('|').split('|')]
            i += 2  # skip header and separator
            rows = [header_cells]
            while i < len(lines) and '|' in lines[i] and lines[i].strip():
                row_cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                rows.append(row_cells)
                i += 1
            # Build reportlab table
            cell_style = ParagraphStyle("Cell", parent=P, fontSize=8, leading=10, alignment=TA_LEFT, spaceAfter=0)
            table_data = [[Paragraph(md_inline_to_html(c), cell_style) for c in row] for row in rows]
            col_w = 165*mm / max(len(header_cells), 1)
            t = Table(table_data, colWidths=[col_w]*len(header_cells), repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
                ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
                ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
                ("FONTSIZE",   (0,0), (-1,0), 9),
                ("VALIGN",     (0,0), (-1,-1), "TOP"),
                ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
                ("LEFTPADDING", (0,0), (-1,-1), 4),
                ("RIGHTPADDING", (0,0), (-1,-1), 4),
                ("TOPPADDING", (0,0), (-1,-1), 3),
                ("BOTTOMPADDING", (0,0), (-1,-1), 3),
            ]))
            flowables.append(t)
            flowables.append(Spacer(1, 2*mm))
            continue

        # Unordered list
        if re.match(r'^[\s]*[-*+]\s+', line):
            indent = len(line) - len(line.lstrip())
            content = re.sub(r'^[\s]*[-*+]\s+', '', line)
            content = md_inline_to_html(content)
            style = ParagraphStyle("List", parent=P, leftIndent=14+indent, bulletIndent=4+indent, spaceAfter=2, fontSize=9, leading=12)
            flowables.append(Paragraph(content, style, bulletText="•"))
            i += 1
            continue

        # Ordered list
        if re.match(r'^[\s]*\d+\.\s+', line):
            indent = len(line) - len(line.lstrip())
            content = re.sub(r'^[\s]*\d+\.\s+', '', line)
            content = md_inline_to_html(content)
            n = re.match(r'^[\s]*(\d+)\.', line).group(1)
            style = ParagraphStyle("OList", parent=P, leftIndent=14+indent, bulletIndent=4+indent, spaceAfter=2, fontSize=9, leading=12)
            flowables.append(Paragraph(content, style, bulletText=f"{n}."))
            i += 1
            continue

        # Blockquote
        if line.startswith('>'):
            content = md_inline_to_html(line.lstrip('> '))
            flowables.append(Paragraph(f"<i>{content}</i>",
                ParagraphStyle("Quote", parent=P, leftIndent=20, borderColor=colors.HexColor("#cbd5e0"),
                               borderWidth=0, leftBorderWidth=3, borderPadding=4, backColor=colors.HexColor("#f7fafc"))))
            i += 1
            continue

        # Empty line → spacer
        if not stripped:
            flowables.append(Spacer(1, 1.5*mm))
            i += 1
            continue

        # Regular paragraph — collect contiguous non-empty lines
        para_lines = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,6}\s|```|>\s|[\s]*[-*+]\s|[\s]*\d+\.\s|---$|\*\*\*$|___$)', lines[i]):
            para_lines.append(lines[i])
            i += 1
        para_text = ' '.join(para_lines)
        flowables.append(Paragraph(md_inline_to_html(para_text), P))

    return flowables

# ---------------------------------------------------------------------------
# JSON rendering with syntax colouring
# ---------------------------------------------------------------------------
def render_json(text):
    """Parse JSON, render as colour-coded line-by-line paragraphs."""
    flowables = []
    try:
        parsed = json.loads(text)
        pretty = json.dumps(parsed, indent=2, sort_keys=False, ensure_ascii=False)
    except json.JSONDecodeError as e:
        flowables.append(Paragraph(f"<b>JSON parse error:</b> {e}", P))
        flowables.append(Preformatted(text, Code))
        return flowables

    # Token-by-token colourisation
    TOKEN_RE = re.compile(
        r'("(?:[^"\\]|\\.)*")'            # string (key or value)
        r'|(-?\d+\.?\d*(?:[eE][+-]?\d+)?)' # number
        r'|(true|false|null)'              # bool / null
        r'|([{}\[\],:])'                   # punctuation
    )

    def tokenize(s):
        out = []
        pos = 0
        for m in TOKEN_RE.finditer(s):
            if m.start() > pos:
                # whitespace
                ws = s[pos:m.start()]
                out.append(('WS', ws))
            if m.group(1):
                out.append(('STR', m.group(1)))
            elif m.group(2):
                out.append(('NUM', m.group(2)))
            elif m.group(3):
                out.append(('BOOL', m.group(3)))
            elif m.group(4):
                out.append(('PUNC', m.group(4)))
            pos = m.end()
        return out

    STYLE_MAP = {
        'STR': JSON_STR, 'NUM': JSON_NUM, 'BOOL': JSON_BOOL, 'PUNC': JSON_PUNC, 'WS': JSON_PUNC,
    }
    COLOR_MAP = {
        'STR': '#22863a', 'NUM': '#6f42c1', 'BOOL': '#d73a49', 'PUNC': '#24292e', 'WS': '#24292e',
    }

    # Heuristic: a string followed by `:` is a key → colour blue
    tokens = tokenize(pretty)
    styled_lines = [[]]
    for i, (kind, txt) in enumerate(tokens):
        # Look ahead: if next non-WS is `:` then this STR is a key
        if kind == 'STR':
            for j in range(i+1, len(tokens)):
                if tokens[j][0] == 'WS':
                    continue
                if tokens[j][0] == 'PUNC' and tokens[j][1] == ':':
                    color = '#2b6cb0'
                    break
                color = '#22863a'
                break
            else:
                color = '#22863a'
            # XML-escape
            tx = txt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            styled_lines[-1].append(f'<font color="{color}">{tx}</font>')
        else:
            tx = txt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            styled_lines[-1].append(f'<font color="{COLOR_MAP[kind]}">{tx}</font>')

        # Newline → new line
        if '\n' in txt:
            parts = txt.split('\n')
            styled_lines[-1] = [''.join(styled_lines[-1])]
            for p in parts[1:]:
                styled_lines.append([f'<font color="{COLOR_MAP["WS"]}">{p}</font>'])
            # prepend remainder of current token (without the newline) to next line
            if parts[-1]:
                styled_lines[-1].append(f'<font color="{COLOR_MAP[kind]}">{parts[-1]}</font>')

    line_para_style = ParagraphStyle("JLine", fontName="Courier", fontSize=7.5, leading=9.5, leftIndent=0)
    for line_parts in styled_lines:
        content = ''.join(line_parts) if line_parts else '&nbsp;'
        # Wrap in a paragraph
        flowables.append(Paragraph(content, line_para_style))

    return flowables

# ---------------------------------------------------------------------------
# Log rendering
# ---------------------------------------------------------------------------
def render_log(text):
    flowables = []
    style = ParagraphStyle("Log", fontName="Courier", fontSize=7, leading=8.5)
    for line in text.split('\n'):
        line_safe = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        # Highlight timestamps
        line_safe = re.sub(r'(\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\])', r'<font color="#2b6cb0"><b>\1</b></font>', line_safe)
        line_safe = re.sub(r'(\bPROGRESS:\s*\d+%)', r'<font color="#22863a"><b>\1</b></font>', line_safe)
        line_safe = re.sub(r'(\bERROR\b|\bFAIL\b|\bDONE\b)', r'<font color="#d73a49"><b>\1</b></font>', line_safe)
        line_safe = re.sub(r'(\bOK\b|\bsaved\b|\bOK_APPROX\b)', r'<font color="#22863a"><b>\1</b></font>', line_safe)
        line_safe = re.sub(r'(PROGRESS\s*\d+%|PROGRESS\s*100%)', r'<font color="#22863a"><b>\1</b></font>', line_safe)
        if not line_safe:
            line_safe = '&nbsp;'
        flowables.append(Paragraph(line_safe, style))
    return flowables

# ---------------------------------------------------------------------------
# Per-file metadata header
# ---------------------------------------------------------------------------
def file_metadata_para(entry):
    rel = entry['rel']
    size = entry['size']
    compressed = entry['compressed']
    cat = categorize(rel)
    ratio = compressed/size*100 if size else 0
    n_lines = entry['raw'].count(b'\n') + (0 if entry['raw'].endswith(b'\n') else 1)

    rows = [
        ["Path",          rel],
        ["Category",      cat],
        ["Size (orig.)",  f"{size:,} bytes"],
        ["Size (zip)",    f"{compressed:,} bytes ({ratio:.0f}% of original)"],
        ["Lines",         str(n_lines)],
        ["Rendered at",   NOW],
    ]
    t = Table(rows, colWidths=[35*mm, 130*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#edf2f7")),
        ("FONTNAME",   (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 9),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
        ("LEFTPADDING", (0,0), (-1,-1), 5),
        ("RIGHTPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    return t

def categorize(fn):
    ext = os.path.splitext(fn)[1].lower()
    if ext in {'.md', '.markdown'}: return 'Markdown documentation'
    if ext == '.jl':                 return 'Julia source'
    if ext == '.py':                 return 'Python source'
    if ext in {'.sh', '.bash'}:      return 'Shell script'
    if ext == '.json':               return 'JSON data'
    if ext == '.log':                return 'Log file'
    if ext == '.txt':                return 'Plain text'
    if ext == '.pdf':                return 'PDF (binary, metadata only)'
    return 'Other'

# ---------------------------------------------------------------------------
# Per-file PDF builder
# ---------------------------------------------------------------------------
def build_per_file_pdf(entry, out_path):
    rel = entry['rel']
    cat = categorize(rel)

    # Filename safe for filesystem (replace path separators with double-underscore
    # since backslashes get mangled when copying WSL → Windows)
    safe_name = rel.replace('/', '__').replace('\\', '__').replace(chr(0xF05C), '__').replace(' ', '_')
    out_path = os.path.join(PER_FILE_DIR, f"{safe_name}.pdf")

    doc = SimpleDocTemplate(out_path, pagesize=A4,
                            leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=12*mm, bottomMargin=12*mm,
                            title=rel, author="Hermes v1.0.0 bundle")

    story = []
    story.append(Paragraph(f"<b>{rel}</b>", H1))
    story.append(Paragraph(f"<font color='#718096'><i>{cat}</i></font>", P))
    story.append(Spacer(1, 2*mm))
    story.append(file_metadata_para(entry))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph("<b>Content</b>", H3))
    story.append(Spacer(1, 1*mm))

    try:
        text = entry['raw'].decode('utf-8', errors='replace')
    except Exception as e:
        text = f"[decode error: {e}]"

    if cat == 'Markdown documentation':
        story.extend(render_markdown(text))
    elif cat == 'Julia source':
        story.append(make_code_paragraph(text, 'julia'))
    elif cat == 'Python source':
        story.append(make_code_paragraph(text, 'python'))
    elif cat == 'Shell script':
        story.append(make_code_paragraph(text, 'bash'))
    elif cat == 'JSON data':
        # Summary stats then pretty-printed
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                story.append(Paragraph(f"<b>{len(parsed)} keys</b>", P))
                key_list = list(parsed.keys())
                if key_list:
                    sample = ', '.join(f"<code>{k}</code>" for k in key_list[:8])
                    if len(key_list) > 8:
                        sample += f" <i>(+{len(key_list)-8} more)</i>"
                    story.append(Paragraph(f"<b>Top-level keys:</b> {sample}", P))
        except Exception:
            pass
        story.append(Spacer(1, 2*mm))
        story.extend(render_json(text))
    elif cat == 'Log file':
        story.extend(render_log(text))
    elif cat == 'PDF (binary, metadata only)':
        # Show first few bytes + page count if possible
        head = entry['raw'][:200]
        story.append(Paragraph("<b>Binary content — first 200 bytes (hex view):</b>", P))
        hex_str = ' '.join(f'{b:02x}' for b in head)
        story.append(Preformatted(hex_str, Code))
        # Count pages by grep
        n_pages = entry['raw'].count(b'/Type /Page') - entry['raw'].count(b'/Type /Pages')
        story.append(Paragraph(f"<b>Page count:</b> {n_pages}", P))
        story.append(Paragraph(f"<b>Full size:</b> {len(entry['raw']):,} bytes", P))
        story.append(Paragraph(
            "<i>This file is already a PDF; the original is preserved in the zip for archival. "
            "Open it directly for the formatted version.</i>", Small))
    else:
        # Fallback: preformatted text
        if len(text) > 50000:
            text = text[:50000] + "\n\n... [truncated, full file is in zip]"
        story.append(Preformatted(text, Code))

    doc.build(story)
    return out_path

# ---------------------------------------------------------------------------
# Mega-PDF builder
# ---------------------------------------------------------------------------
def build_mega_pdf(out_path):
    doc = SimpleDocTemplate(out_path, pagesize=A4,
                            leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=12*mm, bottomMargin=12*mm,
                            title="v1.0.0 Bundle — Full Readable (every file)",
                            author="Hermes v1.0.0 bundle")

    story = []

    # Cover
    story.append(Paragraph("v1.0.0 Bundle — Full Readable", H1))
    story.append(Paragraph(
        "Every file in <i>outputs/v1.0.0_bundle.zip</i>, rendered as readable PDF. "
        f"{len(file_entries)} files, {sum(e['size'] for e in file_entries):,} bytes total "
        f"({sum(e['size'] for e in file_entries)/1024:.1f} KB). Generated at {NOW}.",
        P))
    story.append(Spacer(1, 4*mm))

    # TOC
    story.append(Paragraph("Contents", H2))
    cat_counts = {}
    for e in file_entries:
        c = categorize(e['rel'])
        cat_counts[c] = cat_counts.get(c, 0) + 1
    summary_rows = [["Category", "Files"]]
    for cat, n in sorted(cat_counts.items()):
        summary_rows.append([cat, str(n)])
    summary_rows.append(["TOTAL", str(len(file_entries))])
    t = Table(summary_rows, colWidths=[80*mm, 40*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 9),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0aec0")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f7fafc")]),
        ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#e2e8f0")),
        ("FONTNAME",   (0,-1), (-1,-1), "Helvetica-Bold"),
    ]))
    story.append(t)
    story.append(Spacer(1, 4*mm))

    story.append(Paragraph("Files in order", H3))
    for i, e in enumerate(file_entries, 1):
        cat = categorize(e['rel'])
        story.append(Paragraph(f"<b>{i:>2}.</b> <font face='Courier' size='8.5'>{e['rel']}</font>  <font color='#718096' size='8'>— {cat} ({e['size']:,} B)</font>", Small))
    story.append(Spacer(1, 6*mm))
    story.append(PageBreak())

    # Per-file sections
    for i, entry in enumerate(file_entries, 1):
        rel = entry['rel']
        cat = categorize(rel)
        # Section header
        story.append(Paragraph(f"File {i} of {len(file_entries)}", Small))
        story.append(Paragraph(f"<b>{rel}</b>", H1))
        story.append(Paragraph(f"<font color='#718096'><i>{cat}</i></font>", P))
        story.append(Spacer(1, 2*mm))
        story.append(file_metadata_para(entry))
        story.append(Spacer(1, 3*mm))

        try:
            text = entry['raw'].decode('utf-8', errors='replace')
        except Exception as e:
            text = f"[decode error: {e}]"

        if cat == 'Markdown documentation':
            story.extend(render_markdown(text))
        elif cat == 'Julia source':
            story.append(make_code_paragraph(text, 'julia'))
        elif cat == 'Python source':
            story.append(make_code_paragraph(text, 'python'))
        elif cat == 'Shell script':
            story.append(make_code_paragraph(text, 'bash'))
        elif cat == 'JSON data':
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    story.append(Paragraph(f"<b>{len(parsed)} keys</b>", P))
                    key_list = list(parsed.keys())
                    if key_list:
                        sample = ', '.join(f"<code>{k}</code>" for k in key_list[:8])
                        if len(key_list) > 8:
                            sample += f" <i>(+{len(key_list)-8} more)</i>"
                        story.append(Paragraph(f"<b>Top-level keys:</b> {sample}", P))
            except Exception:
                pass
            story.append(Spacer(1, 2*mm))
            story.extend(render_json(text))
        elif cat == 'Log file':
            story.extend(render_log(text))
        elif cat == 'PDF (binary, metadata only)':
            head = entry['raw'][:200]
            story.append(Paragraph("<b>Binary content — first 200 bytes (hex view):</b>", P))
            hex_str = ' '.join(f'{b:02x}' for b in head)
            story.append(Preformatted(hex_str, Code))
            n_pages = entry['raw'].count(b'/Type /Page') - entry['raw'].count(b'/Type /Pages')
            story.append(Paragraph(f"<b>Page count:</b> {n_pages}", P))
            story.append(Paragraph(f"<b>Full size:</b> {len(entry['raw']):,} bytes", P))
        else:
            if len(text) > 50000:
                text = text[:50000] + "\n\n... [truncated, full file is in zip]"
            story.append(Preformatted(text, Code))

        if i < len(file_entries):
            story.append(PageBreak())

    doc.build(story)
    return out_path

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
os.makedirs(PER_FILE_DIR, exist_ok=True)

print(f"Building {len(file_entries)} per-file PDFs in {PER_FILE_DIR}/")
for i, entry in enumerate(file_entries, 1):
    try:
        p = build_per_file_pdf(entry, None)
        print(f"  [{i:>2}/{len(file_entries)}] {os.path.basename(p):<60s} {os.path.getsize(p):>8,} B")
    except Exception as e:
        print(f"  [{i:>2}/{len(file_entries)}] FAILED on {entry['rel']}: {e}")

print()
print(f"Building mega-PDF → {MEGA_PDF}")
mega = build_mega_pdf(MEGA_PDF)
print(f"  Wrote: {mega}  ({os.path.getsize(mega):,} B)")