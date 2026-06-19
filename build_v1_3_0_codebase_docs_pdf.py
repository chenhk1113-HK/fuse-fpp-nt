#!/usr/bin/env python3
"""Build v1.3.0 Codebase+Docs PDF.

Bundles all active v1.3.0 source files (engine, scripts, tests, build,
aggregator, plot, README, CHANGELOG, the v1.3.0 report, prior v1.2.0 and
v1.1.0 reports) into a single PDF, formatted with syntax highlighting
and a table of contents.

Usage (Windows, with reportlab installed):
  cd C:\\Users\\lamkuenai\\projects\\fuse-sandbox-nt
  unset PYTHONPATH
  /c/Python314/python.exe build_v1_3_0_codebase_docs_pdf.py

Output:
  outputs/v1.3.0_20260619/FPP_FUSE_LengyelV1_3_0_Codebase_Docs_20260619.pdf
"""
import os
import hashlib
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Preformatted,
    Table, TableStyle,
)

ROOT = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt"
OUT_PDF = os.path.join(
    ROOT, "outputs", "v1.3.0_20260619",
    "FPP_FUSE_LengyelV1_3_0_Codebase_Docs_20260619.pdf",
)

# (relative_path, category, description)
# Categories: 0 = engine, 1 = scripts (shell), 2 = scripts (python), 3 = tests,
#             4 = build/aggregator, 5 = docs (markdown)
FILES = [
    # --- ENGINE ---
    ("code/server/fuse_engine.jl",                                  0, "Active FUSE engine v6d.6u-qthreshold (115KB)"),
    ("code/server/json_safe.jl",                                    0, "_json_safe helper (writes to engine _safe_result)"),

    # --- SCRIPTS (shell) ---
    ("scripts/run_q_threshold_scan.sh",                             1, "Q-threshold scan driver (9 Paux values)"),
    ("scripts/q_threshold_wrapper.sh",                              1, "Single-run wrapper (setsid-based daemonization)"),
    ("scripts/plot_q_threshold_scan.py",                            1, "Q-threshold scan plotter (4 plots)"),
    ("scripts/run_b0_scan.sh",                                      1, "B-field scan driver (v1.2.0, 7 B values)"),
    ("scripts/plot_b0_scan.py",                                     1, "B-field scan plotter (v1.2.0)"),
    ("scripts/run_paux_scan.sh",                                    1, "Paux scan driver (v1.1.0, 12 Paux values)"),
    ("scripts/plot_paux_scan.py",                                   1, "Paux scan plotter (v1.1.0)"),
    ("scripts/aggregate_runs.py",                                   1, "Multi-run aggregator (used by v1.1.0/v1.2.0)"),
    ("scripts/apply_stangeby_to_scan.py",                           1, "Stangeby post-processor (v1.1.0, Reimold 2017)"),
    ("code/stangeby_postprocess.py",                                1, "Stangeby impurity-response standalone post-processor"),

    # --- TESTS ---
    ("tests/test_q_threshold_regression.py",                        3, "v1.3.0 Q-threshold regression test (53/53 PASS)"),
    ("tests/test_b0_scan_regression.py",                            3, "v1.2.0 B-field scan regression test (18/18 PASS)"),
    ("tests/test_paux_scan_regression.py",                          3, "v1.1.0 Paux scan regression test (18/18 PASS)"),
    ("tests/test_stangeby_postprocess.py",                          3, "Stangeby post-processor unit tests (14/14 PASS)"),
    ("tests/test_json_safe.jl",                                     3, "_json_safe helper unit tests (14/14 PASS)"),
    ("tests/test_cli_args.jl",                                      3, "CLI parser hand-rolled queue tests (44/44 PASS)"),

    # --- BUILD / AGGREGATOR ---
    ("build_v1_3_0_q_threshold_pdf.py",                             4, "v1.3.0 bundle PDF builder"),
    ("build_v1_2_0_b0_scan_pdf.py",                                4, "v1.2.0 bundle PDF builder"),
    ("build_v1_1_0_paux_scan_pdf.py",                               4, "v1.1.0 bundle PDF builder"),
    ("aggregate_q_threshold.py",                                    4, "v1.3.0 CSV/MD/JSON aggregator"),
    ("build_v1_3_0_codebase_docs_pdf.py",                           4, "THIS script"),

    # --- DOCS (markdown) ---
    ("CHANGELOG.md",                                                5, "Project changelog (v1.0.0 → v1.3.0)"),
    ("README.md",                                                   5, "Project README"),
    ("outputs/v1.3.0_20260619/README.md",                           5, "v1.3.0 bundle README"),
    ("outputs/v1.2.0_20260619/README.md",                           5, "v1.2.0 bundle README (B-field sweep)"),
    ("outputs/v1.1.0_20260619/README.md",                           5, "v1.1.0 bundle README (Paux scan)"),
    ("reports/b0_scan_v1_2_0_report.md",                            5, "v1.2.0 B-field scan narrative report"),
    ("reports/paux_scan_v1_1_0_report.md",                          5, "v1.1.0 Paux scan narrative report"),
]

TITLE = "FUSE NT-FPP Lengyel v1.3.0 — Codebase + Docs"
SUBTITLE = (
    "All active v1.3.0 source files (engine, scripts, tests, build, aggregator), "
    "v1.3.0 + v1.2.0 + v1.1.0 scripts, project changelog, READMEs, and scan reports. "
    "Engine v6d.6u-qthreshold (a284c83). Companion to the v1.3.0 Q-Threshold Sweep Bundle."
)
GENERATED = datetime.now().strftime("%Y-%m-%d %H:%M SGT")
COMMIT = "a284c83 on wip/v6d.6f-unitsfix"
TAG = "v6d.6u-qthreshold"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, spaceAfter=10, textColor=colors.HexColor("#1a365d"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=6, textColor=colors.HexColor("#2c5282"), spaceBefore=8)
H3 = ParagraphStyle("H3", parent=styles["Heading3"], fontSize=10, spaceAfter=4, textColor=colors.HexColor("#2b6cb0"), spaceBefore=4)
P  = ParagraphStyle("P",  parent=styles["BodyText"], fontSize=9, leading=12)
META = ParagraphStyle("Meta", parent=P, fontSize=8, textColor=colors.HexColor("#555555"))
SMALL = ParagraphStyle("Small", parent=P, fontSize=7.5, leading=9.5, textColor=colors.HexColor("#666666"))
CODE = ParagraphStyle("Code", parent=styles["Code"], fontSize=6.5, leading=8.5, fontName="Courier", leftIndent=2)
TOC  = ParagraphStyle("TOC", parent=P, fontSize=8.5, leading=11)


def escape_for_pdf(text):
    """Escape XML/HTML special chars for reportlab Paragraph rendering."""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("&lt;br/&gt;", "<br/>"))


def file_flowable(rel_path, category, description):
    """Render a single file as a section: title, meta, code/markdown body."""
    fp = os.path.join(ROOT, rel_path)
    if not os.path.exists(fp):
        return [Paragraph(f"<b>{rel_path}</b> — MISSING ({description})", H2)]
    with open(fp, encoding="utf-8", errors="replace") as f:
        content = f.read()
    n_bytes = len(content)
    n_lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
    md5 = hashlib.md5(content.encode("utf-8", errors="replace")).hexdigest()[:12]

    cat_names = {0: "ENGINE", 1: "SCRIPT", 2: "SCRIPT (PY)", 3: "TEST",
                 4: "BUILD/AGGREGATOR", 5: "DOC"}
    cat = cat_names.get(category, "?")

    flow = []
    flow.append(Paragraph(f"[{cat}] {rel_path}", H2))
    flow.append(Paragraph(
        f"<b>{description}</b><br/>"
        f"<font size=7 color='#666666'>{n_bytes} bytes, {n_lines} lines, MD5 {md5}</font>",
        P
    ))
    flow.append(Spacer(1, 2))

    # For .md files, render as Paragraph (preserves line breaks)
    if rel_path.endswith(".md"):
        # Split into paragraphs and render
        for para in content.split("\n\n"):
            para = para.strip()
            if not para:
                continue
            if para.startswith("# "):
                flow.append(Paragraph(escape_for_pdf(para[2:]), H3))
            elif para.startswith("## "):
                flow.append(Paragraph(escape_for_pdf(para[3:]), H3))
            elif para.startswith("### "):
                flow.append(Paragraph(escape_for_pdf(para[4:]), H3))
            elif para.startswith("|") or para.startswith("```") or para.startswith("    "):
                # Code block / table — render as Preformatted
                flow.append(Preformatted(para, CODE))
            elif para.startswith("- ") or para.startswith("* "):
                # Bullet list
                for line in para.split("\n"):
                    line = line.strip()
                    if line.startswith("- ") or line.startswith("* "):
                        flow.append(Paragraph(f"• {escape_for_pdf(line[2:])}", SMALL))
                    else:
                        flow.append(Paragraph(escape_for_pdf(line), SMALL))
                flow.append(Spacer(1, 2))
            else:
                flow.append(Paragraph(escape_for_pdf(para), SMALL))
            flow.append(Spacer(1, 1))
    else:
        # Code files — render as monospaced preformatted text
        # For very long files (>5000 lines), truncate with a note
        if n_lines > 5000:
            lines = content.splitlines()
            truncated = "\n".join(lines[:3000])
            truncated += f"\n\n... [TRUNCATED: showing 3000 of {n_lines} lines; full file at {rel_path}] ...\n\n"
            truncated += "\n".join(lines[-1500:])
            flow.append(Preformatted(truncated, CODE))
        else:
            flow.append(Preformatted(content, CODE))

    flow.append(Spacer(1, 4))
    return flow


def build_toc():
    """Build a table-of-contents listing all included files."""
    flow = [Paragraph("Table of Contents", H2)]
    rows = [["#", "Category", "File", "Description"]]
    for i, (rel, cat, desc) in enumerate(FILES, 1):
        cat_names = {0: "ENGINE", 1: "SCRIPT", 2: "SCRIPT (PY)", 3: "TEST",
                     4: "BUILD/AGGREGATOR", 5: "DOC"}
        rows.append([str(i), cat_names.get(cat, "?"), rel, desc])
    t = Table(rows, colWidths=[10*mm, 32*mm, 78*mm, 60*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    flow.append(t)
    return flow


def build():
    # Make sure output dir exists
    os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)

    doc = SimpleDocTemplate(
        OUT_PDF, pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=15*mm, bottomMargin=15*mm,
        title=TITLE,
        author="K Lam",
    )
    story = []

    # Cover
    story.append(Paragraph(TITLE, H1))
    story.append(Paragraph(SUBTITLE, P))
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph(f"<b>Generated:</b> {GENERATED}", META))
    story.append(Paragraph(f"<b>Commit:</b> {COMMIT}", META))
    story.append(Paragraph(f"<b>Tag:</b> {TAG}", META))
    story.append(Paragraph(f"<b>Files included:</b> {len(FILES)}", META))
    story.append(Spacer(1, 4*mm))

    # TOC
    story.extend(build_toc())
    story.append(PageBreak())

    # Files
    for i, (rel, cat, desc) in enumerate(FILES, 1):
        story.extend(file_flowable(rel, cat, desc))
        if i < len(FILES):
            story.append(PageBreak())

    doc.build(story)
    print(f"Wrote: {OUT_PDF}")
    print(f"Size: {os.path.getsize(OUT_PDF)} bytes ({os.path.getsize(OUT_PDF)/1024:.1f} KB)")
    print(f"Files: {len(FILES)}")


if __name__ == "__main__":
    build()
