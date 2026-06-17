"""Render the 4 v6d.6e PR/issue/README markdown files as PDFs.

Each PDF: A4 page, 11pt, monospace body, syntax-highlighted code blocks.
Uses reportlab.platypus with simple markdown-ish conversion (text + code blocks).
Code blocks are detected by '```' fences; everything else flows as prose.
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, darkblue, darkred
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak
)
from reportlab.lib.enums import TA_LEFT
import sys
import re

# markdown code-fence splitter
FENCE_RE = re.compile(r'^```([a-zA-Z0-9_+-]*)\s*$', re.MULTILINE)

# Pages content
PAGES = [
    {
        'md': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b\PRs\Issue_FPP_core_profiles_H98_data.md',
        'pdf': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_LengyelV6d6e_Issue_FPP_H98_20260617.pdf',
        'title': 'FPP core-profiles W_th issue (v6d.6e)',
    },
    {
        'md': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b\PRs\PR_Description_BoundaryPlasmaModels_Stangeby.md',
        'pdf': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_LengyelV6d6e_PR_BPM_Stangeby_20260617.pdf',
        'title': 'BPM Stangeby PR (v6d.6e)',
    },
    {
        'md': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b\PRs\PR_Description_FPP_PT_boundary_outline.md',
        'pdf': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_LengyelV6d6e_PR_FPP_PT_20260617.pdf',
        'title': 'FPP PT PR (v6d.6e)',
    },
    {
        'md': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\_bundle_v6d6b\PRs\README.md',
        'pdf': r'C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_LengyelV6d6e_PRs_README_20260617.pdf',
        'title': 'PRs/ index README (v6d.6e)',
    },
]

BASE = Path(r'C:\Users\lamkuenai\projects\fuse-sandbox-nt')
PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
BODY_W = PAGE_W - 2 * MARGIN


def make_styles():
    ss = getSampleStyleSheet()
    body = ParagraphStyle(
        'body', parent=ss['BodyText'],
        fontName='Helvetica', fontSize=8.5, leading=11.5,
        spaceAfter=2, alignment=TA_LEFT,
    )
    h1 = ParagraphStyle(
        'h1', parent=ss['Heading1'],
        fontName='Helvetica-Bold', fontSize=15, leading=18,
        spaceBefore=10, spaceAfter=6, textColor=darkblue,
    )
    h2 = ParagraphStyle(
        'h2', parent=ss['Heading2'],
        fontName='Helvetica-Bold', fontSize=12, leading=15,
        spaceBefore=8, spaceAfter=4, textColor=darkblue,
    )
    h3 = ParagraphStyle(
        'h3', parent=ss['Heading3'],
        fontName='Helvetica-Bold', fontSize=10.5, leading=13,
        spaceBefore=6, spaceAfter=3, textColor=darkred,
    )
    code = ParagraphStyle(
        'code', fontName='Courier', fontSize=7, leading=8.5,
        leftIndent=4, rightIndent=4, spaceAfter=4, textColor=black,
    )
    return body, h1, h2, h3, code


def md_to_flowables(md_text, styles):
    body, h1, h2, h3, code = styles
    flow = []
    lines = md_text.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.rstrip()

        # Code block
        if stripped.startswith('```'):
            lang = stripped[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].rstrip().startswith('```'):
                buf.append(lines[i])
                i += 1
            i += 1  # skip closing fence
            code_text = '\n'.join(buf)
            flow.append(Spacer(1, 1.5 * mm))
            flow.append(Preformatted(code_text, code))
            flow.append(Spacer(1, 1.5 * mm))
            continue

        # Heading
        if stripped.startswith('# '):
            flow.append(Paragraph(self_escape(stripped[2:]), h1))
            i += 1
            continue
        if stripped.startswith('## '):
            flow.append(Paragraph(self_escape(stripped[3:]), h2))
            i += 1
            continue
        if stripped.startswith('### '):
            flow.append(Paragraph(self_escape(stripped[4:]), h3))
            i += 1
            continue

        # Blank line
        if not stripped:
            flow.append(Spacer(1, 1 * mm))
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^-{3,}$', stripped):
            flow.append(Spacer(1, 1.5 * mm))
            i += 1
            continue

        # Blockquote
        if stripped.startswith('> '):
            buf = []
            while i < n and (lines[i].startswith('> ') or lines[i].startswith('>')):
                buf.append(lines[i].lstrip('> ').rstrip())
                i += 1
            quote_text = ' '.join(b for b in buf if b)
            if quote_text:
                qstyle = ParagraphStyle(
                    'quote', parent=body,
                    leftIndent=8, rightIndent=4,
                    textColor=HexColor('#444444'),
                )
                flow.append(Paragraph(self_escape(quote_text), qstyle))
            continue

        # Bullet list
        if stripped.startswith('- ') or stripped.startswith('* '):
            buf = []
            while i < n and (lines[i].lstrip().startswith('- ') or lines[i].lstrip().startswith('* ')):
                indent = len(lines[i]) - len(lines[i].lstrip())
                marker = lines[i].lstrip()[:2]
                rest = lines[i].lstrip()[2:].rstrip()
                buf.append((' ' * (indent // 2)) + '• ' + rest)
                i += 1
            for b in buf:
                flow.append(Paragraph(self_escape(b), body))
            flow.append(Spacer(1, 0.5 * mm))
            continue

        # Table-ish lines (lines with leading |) — render as preformatted for simplicity
        if stripped.startswith('|'):
            buf = []
            while i < n and lines[i].lstrip().startswith('|'):
                buf.append(lines[i].rstrip())
                i += 1
            tstyle = ParagraphStyle(
                'tbl', fontName='Courier', fontSize=7, leading=8.5,
                leftIndent=2, rightIndent=2, spaceAfter=2,
            )
            flow.append(Preformatted('\n'.join(buf), tstyle))
            flow.append(Spacer(1, 1 * mm))
            continue

        # Plain paragraph (collect contiguous non-empty lines)
        buf = []
        while i < n and lines[i].rstrip() and not is_block_start(lines[i].rstrip()):
            buf.append(lines[i].rstrip())
            i += 1
        if buf:
            text = ' '.join(buf)
            text = inline_md(text)
            flow.append(Paragraph(self_escape(text), body))

    return flow


def is_block_start(s):
    if s.startswith('# '): return True
    if s.startswith('## '): return True
    if s.startswith('### '): return True
    if s.startswith('```'): return True
    if s.startswith('> '): return True
    if s.startswith('- ') or s.startswith('* '): return True
    if s.startswith('|'): return True
    if re.match(r'^-{3,}$', s): return True
    return False


def inline_md(text):
    # bold/italic markers; minimal: keep them visually but escape-safe via Paragraph
    return text


def self_escape(s):
    # reportlab Paragraph needs & < > escaped
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def build_one(md_path, pdf_path, title, styles):
    md = Path(md_path).read_text(encoding='utf-8')
    flow = md_to_flowables(md, styles)
    doc = SimpleDocTemplate(
        pdf_path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=MARGIN,
        title=title,
    )
    doc.build(flow)
    return Path(pdf_path).stat().st_size


def main():
    styles = make_styles()
    sizes = []
    for p in PAGES:
        sz = build_one(p['md'], p['pdf'], p['title'], styles)
        print(f"BUILT  {p['pdf']}  ({sz:,} B)")
        sizes.append(sz)
    total = sum(sizes)
    print(f"\nTotal: {total:,} B across {len(sizes)} PDFs")


if __name__ == '__main__':
    main()
