"""Build a syntax-highlighted PDF of the engine source code."""
import re
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Preformatted, Table, TableStyle
from reportlab.lib.enums import TA_LEFT

# Simple Julia syntax highlighter — colorizes comments, strings, keywords
JULIA_KEYWORDS = {
    'function', 'end', 'if', 'elseif', 'else', 'for', 'while', 'do', 'try', 'catch',
    'finally', 'return', 'using', 'import', 'const', 'let', 'local', 'global',
    'true', 'false', 'nothing', 'NaN', 'Inf',
    'struct', 'mutable', 'abstract', 'type', 'module', 'begin',
}
JULIA_BUILTINS = {
    'println', 'print', 'push!', 'append!', 'length', 'size', 'println', 'round',
    'isempty', 'getproperty', 'setproperty!', 'parse', 'Symbol', 'Float64', 'Int',
    'Float32', 'Int64', 'String', 'Vector', 'Matrix', 'Dict', 'Tuple', 'Pair',
    'Bool', 'Nothing', 'Any', 'Number', 'Real', 'AbstractFloat', 'Integer',
    'maximum', 'minimum', 'sum', 'prod', 'sqrt', 'abs', 'sin', 'cos', 'exp',
    'typeof', 'isa', 'in', 'isa', 'collect', 'enumerate', 'zip', 'map', 'filter',
    'getfield', 'setfield!', 'read', 'write', 'open', 'close', 'isfile', 'joinpath',
    'split', 'strip', 'replace', 'match', 'startswith', 'endswith', 'occursin',
    'fieldnames', 'hasfield', 'hasproperty', 'getindex', 'setindex!', 'get',
    'haskey', 'keys', 'values', 'pairs', 'merge', 'copy', 'deepcopy',
    'range', 'linspace', 'eachindex', 'first', 'last', 'eltype', 'ndims',
    'resize!', 'sizehint!', 'empty!', 'zero', 'one', 'eps', 'isnan', 'isinf',
    'time', 'now', 'Dates', 'JSON', 'JSON3', 'FUSE', 'IMAS',
    'tryparse', 'Meta', 'include', 'eval', 'exec',
    'log', 'log10', 'log2', 'exp', 'sqrt', 'cbrt', 'floor', 'ceil', 'round',
    'error', 'warn', 'info', 'debug',
    'time_ns', 'elapsed', 'Dates', 'DateTime', 'Date', 'Time', 'format',
    'show', 'display', 'repr', 'string', '@show', '@info', '@warn', '@error',
    '@assert', '@inbounds', '@simd', '@spawn', '@async', '@sync', '@macro',
    '@ddtime', '@kwdef', '@doc', '@time', '@timeit', '@sprintf', '@printf',
}

def highlight_julia(line: str) -> str:
    """Return HTML with syntax highlighting for a single line of Julia."""
    # Escape HTML
    line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    # Comments first
    if '#' in line:
        idx = line.find('#')
        before = line[:idx]
        after = line[idx:]
        return highlight_julia(before) + f'<font color="#888888"><i>{after}</i></font>'

    # Strings (very basic)
    def colorize_string(match):
        return f'<font color="#a31515">{match.group(0)}</font>'

    line = re.sub(r'"[^"]*"', colorize_string, line)
    line = re.sub(r"'[^']*'", colorize_string, line)

    # Numbers
    line = re.sub(r'\b(\d+\.?\d*([eE][-+]?\d+)?)\b', r'<font color="#098658">\1</font>', line)

    # Keywords and builtins (very simple — word boundary)
    def colorize_word(match):
        word = match.group(0)
        if word in JULIA_KEYWORDS:
            return f'<font color="#0000ff"><b>{word}</b></font>'
        elif word in JULIA_BUILTINS:
            return f'<font color="#a52a2a">{word}</font>'
        return word

    # This is approximate — Julia identifiers can have !, ?, etc.
    line = re.sub(r'\b[A-Za-z_][A-Za-z0-9_!\?]*\b', colorize_word, line)

    return line

# Load source
SRC = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\code\server\fuse_engine.jl")
OUT_PDF = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_Engine_Code_20260615.pdf")

src_lines = SRC.read_text(encoding='utf-8', errors='replace').splitlines()
print(f"Loaded {len(src_lines)} lines from {SRC.name}")

# Build PDF
doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4,
                        leftMargin=1.5*cm, rightMargin=1.5*cm,
                        topMargin=1.5*cm, bottomMargin=1.5*cm,
                        title="FUSE NT FPP Engine Source Code",
                        author="K Lam / Hermes")

styles = getSampleStyleSheet()
CODE = ParagraphStyle('Code', parent=styles['Code'], fontName='Courier', fontSize=7, leading=9,
                      leftIndent=4, rightIndent=4, backColor=colors.HexColor('#fafafa'),
                      borderColor=colors.HexColor('#ddd'), borderWidth=0.4, borderPadding=4)
H1 = ParagraphStyle('H1', parent=styles['Heading1'], fontSize=14, textColor=colors.HexColor('#1a3a5c'))

story = []
story.append(Paragraph("FUSE Engine Source Code", H1))
story.append(Paragraph(f"<i>{SRC.name} — {len(src_lines)} lines, {SRC.stat().st_size:,} bytes</i>", styles['BodyText']))
story.append(Spacer(1, 0.3*cm))

# Group lines into blocks of 50 with line numbers
LINE_BLOCK = 50
for block_start in range(0, len(src_lines), LINE_BLOCK):
    block = src_lines[block_start:block_start + LINE_BLOCK]
    block_html = ""
    for i, line in enumerate(block, start=block_start + 1):
        # Highlight and add line number
        highlighted = highlight_julia(line) if line.strip() else "&nbsp;"
        block_html += f'<font color="#999999">{i:4d}</font>  {highlighted}<br/>'
    # Use a single Paragraph to keep it tidy
    story.append(Paragraph(block_html, CODE))
    story.append(Spacer(1, 0.15*cm))

doc.build(story)
print(f"PDF written: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
