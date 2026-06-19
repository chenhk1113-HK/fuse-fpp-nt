#!/usr/bin/env python3
"""Build v1.3.0 self-contained bundle ZIP.

Includes:
  - outputs/v1.3.0_20260619/        (PDF + plots + CSV + MD + JSON + README)
  - outputs/v1.3.0_20260619/FPP_FUSE_LengyelV1_3_0_Codebase_Docs_20260619.pdf
                                  (the codebase+docs PDF)
  - code/                            (active engine + scripts)
  - tests/                           (active test files)
  - scripts/                         (active shell/python scripts)
  - CHANGELOG.md, README.md         (project root)
  - reports/                         (scan reports)

Excludes: archive_*, *.bak, build_*.py, intermediate scripts.
"""
import os
import zipfile
import fnmatch
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt")
OUT_DIR = ROOT / "outputs" / "v1.3.0_20260619"
OUT_ZIP = OUT_DIR / "FPP_FUSE_LengyelV1_3_0_Bundle.zip"

# Files/paths to include (relative to ROOT, or absolute under OUT_DIR)
INCLUDES_FROM_ROOT = [
    # Top-level docs
    "CHANGELOG.md",
    "README.md",
    "PROGRESS.md",
    "RELEASE_NOTES.md",
    # Engine
    "code/server/fuse_engine.jl",
    "code/server/json_safe.jl",
    # Scripts
    "code/stangeby_postprocess.py",
    "scripts/run_q_threshold_scan.sh",
    "scripts/q_threshold_wrapper.sh",
    "scripts/plot_q_threshold_scan.py",
    "scripts/run_b0_scan.sh",
    "scripts/plot_b0_scan.py",
    "scripts/run_paux_scan.sh",
    "scripts/plot_paux_scan.py",
    "scripts/aggregate_runs.py",
    "scripts/apply_stangeby_to_scan.py",
    # Tests
    "tests/test_q_threshold_regression.py",
    "tests/test_paux_scan_regression.py",
    "tests/test_stangeby_postprocess.py",
    "tests/test_json_safe.jl",
    "tests/test_cli_args.jl",
    "tests/README.md",
    # Build / aggregator (this v1.3.0 release's tooling)
    "build_v1_3_0_q_threshold_pdf.py",
    "build_v1_3_0_codebase_docs_pdf.py",
    "build_v1_3_0_bundle_zip.py",
    "aggregate_q_threshold.py",
    # Reports
    "reports/b0_scan_v1_2_0_report.md",
    "reports/paux_scan_v1_1_0_report.md",
    "outputs/v1.3.0_20260619/review_critique_20260619.md",
]

# Patterns to ALWAYS exclude (safety)
EXCLUDE_PATTERNS = [
    "*.bak",
    "*.bak.jl",
    "archive_*",
    "__pycache__",
    "*.pyc",
    ".git/*",
    "outputs/v1.0.0_*",
    "outputs/v1.0.1_*",
    "outputs/v1.0.2_*",
    "outputs/v1.1.0_*",  # keep only v1.3.0 + v1.2.0
    "outputs/_*",
    "outputs/*_Paux*",  # exclude intermediate per-Paux outputs
    "outputs/test_*",
    "outputs/dev_*",
    "outputs/smoke_*",
    "outputs/sweep_*",
    "outputs/quick_*",
    "outputs/probe_*",
    "outputs/repro_*",
    "outputs/build_*",
    "outputs/paux_*",  # per-Paux intermediate
    "outputs/paux_scan",
    "outputs/b0_scan",
    "outputs/q_threshold_scan",
    "build_v1_0_*",
    "build_v1_1_*_bundle_pdf.py",
    "build_v1_2_*",
    "compute_hand_Q.jl",
    "check_fpp.jl",
    "probe_vol.jl",
    "parse_check*.jl",
    "parse_only.jl",
    "parse_v2.jl",
    "tabulate_results.jl",
    "probe_divertor.jl",
    "fuse_engine_v6d*.jl",  # exclude intermediate engine versions
    "fuse_engine_2026*.jl",
    "fuse_engine_v6d5.jl",
    "fuse_engine_v6d6*.jl",  # exclude v6d6f, v6d6h, v6d6i, v6d6j, v6d6k, v6d6l, v6d6m, v6d6o
    "code/sandbox/*",
    "code/install/*",
    "code/tests/*",
    "PRs/*",
    "docs/review/*",
    "*.png",  # exclude PNGs from root (they go in bundle folder already)
    ".hermes",
    "*.log",
]


def is_excluded(rel_path: str) -> bool:
    """Check if a relative path matches any exclude pattern."""
    parts = Path(rel_path).parts
    for pat in EXCLUDE_PATTERNS:
        if fnmatch.fnmatch(rel_path, pat):
            return True
        for part in parts:
            if fnmatch.fnmatch(part, pat):
                return True
    return False


def add_to_zip(zf: zipfile.ZipFile, abs_path: Path, arcname: str):
    """Add a file to the ZIP, preserving arcname."""
    if not abs_path.exists():
        print(f"  SKIP (missing): {arcname}")
        return
    zf.write(abs_path, arcname)
    print(f"  ADD: {arcname}  ({abs_path.stat().st_size} B)")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    files_added = 0
    bytes_total = 0

    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        # 1) ALL files from outputs/v1.3.0_20260619/ (PDFs, plots, CSV, MD, JSON, README)
        print("=== Bundle folder ===")
        for p in sorted(OUT_DIR.iterdir()):
            if p.name.endswith(".zip"):
                continue  # don't include the zip inside itself
            if p.is_file():
                arc = f"v1.3.0_bundle/{p.name}"
                add_to_zip(zf, p, arc)
                files_added += 1
                bytes_total += p.stat().st_size

        # 2) Source files from project root
        print("\n=== Source files ===")
        for rel in INCLUDES_FROM_ROOT:
            abs_p = ROOT / rel
            if is_excluded(rel):
                print(f"  SKIP (excluded): {rel}")
                continue
            arc = f"source/{rel}"
            add_to_zip(zf, abs_p, arc)
            files_added += 1
            bytes_total += abs_p.stat().st_size if abs_p.exists() else 0

    zip_size = OUT_ZIP.stat().st_size
    print(f"\n=== DONE ===")
    print(f"Files added: {files_added}")
    print(f"Uncompressed: {bytes_total} bytes ({bytes_total/1024:.1f} KB)")
    print(f"ZIP: {OUT_ZIP}  ({zip_size} bytes, {zip_size/1024:.1f} KB)")
    print(f"Compression ratio: {zip_size/bytes_total*100:.1f}%")


if __name__ == "__main__":
    main()
