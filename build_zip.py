#!/usr/bin/env python3
"""Build source ZIP bundle for the V4 report delivery."""
import zipfile
import os
import json

OUT_ZIP = "/home/lamkuenai/FUSE_NT_FPP_LengyelV4_Source_20260615.zip"

# Files to include (paths inside the ZIP, source paths)
# Layout: keep them at the top of the ZIP for easy extraction
files = [
    # Engine (the main artifact)
    ("fuse_engine.jl",                                   "/home/lamkuenai/fuse_engine.jl"),
    # Suite runner + supporting scripts
    ("scripts/lengyel_v3.sh",                            "/home/lamkuenai/lengyel_v3.sh"),
    ("scripts/gather_meta.sh",                           "/home/lamkuenai/gather_meta.sh"),
    ("scripts/install_pygments.sh",                      "/home/lamkuenai/install_pygments.sh"),
    ("scripts/build_report_v4.py",                       "/home/lamkuenai/build_report_v4.py"),
    ("scripts/build_engine_pdf.py",                      "/home/lamkuenai/build_engine_pdf.py"),
    # Patched BoundaryPlasmaModels files
    ("patches/BoundaryPlasmaModels/LengyelHeatFluxModel.jl",
        "/home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl"),
    ("patches/BoundaryPlasmaModels/LengyelHeatFluxModel.jl.bak_20260615",
        "/home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl.bak_20260615"),
    ("patches/BoundaryPlasmaModels/Lengyel_from_dd.jl",
        "/home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/Lengyel_from_dd.jl"),
    ("patches/BoundaryPlasmaModels/Stangeby_from_dd.jl",
        "/home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/StangebyModel/Stangeby_from_dd.jl"),
    # Per-case outputs (full result.json + digest + log)
    ("outputs/L3_A_NT_unseeded/fuse_result.json",        "/home/lamkuenai/outputs_LENGYEL_V3/L3_A_NT_unseeded/fuse_result.json"),
    ("outputs/L3_A_NT_unseeded/fuse_result.txt",         "/home/lamkuenai/outputs_LENGYEL_V3/L3_A_NT_unseeded/fuse_result.txt"),
    ("outputs/L3_A_NT_unseeded/launcher.log",            "/home/lamkuenai/outputs_LENGYEL_V3/L3_A_NT_unseeded/launcher.log"),
    ("outputs/L3_B_NT_Ne2pct/fuse_result.json",          "/home/lamkuenai/outputs_LENGYEL_V3/L3_B_NT_Ne2pct/fuse_result.json"),
    ("outputs/L3_B_NT_Ne2pct/fuse_result.txt",           "/home/lamkuenai/outputs_LENGYEL_V3/L3_B_NT_Ne2pct/fuse_result.txt"),
    ("outputs/L3_B_NT_Ne2pct/launcher.log",              "/home/lamkuenai/outputs_LENGYEL_V3/L3_B_NT_Ne2pct/launcher.log"),
    ("outputs/L3_C_NT_Ar0p5pct/fuse_result.json",        "/home/lamkuenai/outputs_LENGYEL_V3/L3_C_NT_Ar0p5pct/fuse_result.json"),
    ("outputs/L3_C_NT_Ar0p5pct/fuse_result.txt",         "/home/lamkuenai/outputs_LENGYEL_V3/L3_C_NT_Ar0p5pct/fuse_result.txt"),
    ("outputs/L3_C_NT_Ar0p5pct/launcher.log",            "/home/lamkuenai/outputs_LENGYEL_V3/L3_C_NT_Ar0p5pct/launcher.log"),
    ("outputs/suite.log",                                "/home/lamkuenai/outputs_LENGYEL_V3/suite.log"),
    ("outputs/V4_suite.log",                             "/home/lamkuenai/outputs_LENGYEL_V3_V4/suite.log"),
    # Consolidated data extract
    ("data/report_data.json",                            "/tmp/report_data.json"),
]

# Build the ZIP
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for arcname, src in files:
        if os.path.exists(src):
            zf.write(src, arcname)
            print(f"  + {arcname}  ({os.path.getsize(src)} B)")
        else:
            print(f"  - MISSING: {arcname}  <-  {src}")

    # Add a README at the top
    readme = """FUSE NT-FPP Lengyel V4 Validation — Source Bundle
====================================================

Generated: 2026-06-15 23:55 SGT
Suite: 3-case Lengyel impurity-divertor validation (NT δ=−0.1, unseeded / Ne 2% / Ar 0.5%)

Contents
--------
fuse_engine.jl                            The engine (1157 lines, all V3 patches applied)
scripts/lengyel_v3.sh                     Suite runner (3 sequential cases, ~50 min wall)
scripts/gather_meta.sh                    Metadata extractor (file checksums, package versions, diffs)
scripts/install_pygments.sh               Setup for the engine-PDF builder
scripts/build_report_v4.py                Builds the report PDF (reportlab)
scripts/build_engine_pdf.py               Builds the engine code PDF (pygments + reportlab)
patches/BoundaryPlasmaModels/             Patched BoundaryPlasmaModels files (diffs vs. upstream)
  LengyelHeatFluxModel.jl                 Added: using IMAS: IMASutils (line 5)
  LengyelHeatFluxModel.jl.bak_20260615    Backup of the original (un-patched) file
  Lengyel_from_dd.jl                      Added: strike_index::Int=1 kwarg to setup_model
  Stangeby_from_dd.jl                     Same kwarg added (defensive)
outputs/                                  Per-case results (3 cases + suite.log)
data/report_data.json                     Consolidated data extract used to build the report

How to reproduce
----------------
1. WSL2 Ubuntu, Julia 1.12.6
2. Pkg.add FUSE v1.1.3, IMAS v7.1.7, BoundaryPlasmaModels v2.0.1
3. Apply the four patches in patches/BoundaryPlasmaModels/
4. Clear the precompile cache:
     rm -f ~/.julia/compiled/v1.12/BoundaryPlasmaModels/UNkFp_BchtG.{so,.ji}
5. Run scripts/lengyel_v3.sh
6. Run scripts/build_report_v4.py and scripts/build_engine_pdf.py

See the report PDF for the full result tables, diagnostics, and engineering interpretation.
"""
    zf.writestr("README.txt", readme)

print(f"\nWrote: {OUT_ZIP}  ({os.path.getsize(OUT_ZIP)} bytes)")
print(f"Total files: {len(files) + 1} (with README)")
