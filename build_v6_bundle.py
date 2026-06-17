"""Build a clean v6 delivery ZIP — report + engine + 6 working JSONs only.
Excludes the broken PT pair directory and the v3/v4 historical reports.
"""
import os, zipfile, shutil
from datetime import datetime

ROOT = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt"
OUT_DIR = os.path.join(ROOT, "outputs")
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
ZIP_PATH = os.path.join(OUT_DIR, f"FUSE_NT_FPP_LengyelV6_bundle_{TS}.zip")

# Files to include (relative paths)
include = [
    # Reports (PDF primary, MD reference)
    "outputs/FUSE_NT_FPP_LengyelV6_Report_20260616.pdf",
    "FUSE_NT_FPP_LengyelV6_Report_20260616.md",  # reference copy
    # Engine source PDF (syntax-highlighted)
    "outputs/FUSE_NT_FPP_LengyelV6_EngineCode_20260616.pdf",
    # Engine
    "code/server/fuse_engine_v6c.bak.jl",   # snapshot of v6c engine
    "code/server/fuse_engine.jl",            # current active engine
    # Engine backups (chronological)
    "code/server/fuse_engine_v5.bak.jl",
    "code/server/fuse_engine_v6.bak.jl",
    "code/server/fuse_engine_v6b.bak.jl",
    # Report/code builders
    "build_report_v6.py",
    "build_engine_v6_pdf.py",
    # Runners
    "code/server/run_v6_3case.sh",
    "code/server/run_v6_stangeby_3case.sh",
    "code/server/run_v6_pt_pair.sh",
    # 6 working JSONs only
    "outputs/20260616_010657_LENGYEL_v6_3case/ne0.json",
    "outputs/20260616_010657_LENGYEL_v6_3case/ne2p.json",
    "outputs/20260616_010657_LENGYEL_v6_3case/ar0p5.json",
    "outputs/20260616_014926_STANGEBY_v6_3case/ne0.json",
    "outputs/20260616_014926_STANGEBY_v6_3case/ne2p.json",
    "outputs/20260616_014926_STANGEBY_v6_3case/ar0p5.json",
]

# Verify all files exist
missing = []
for rel in include:
    fp = os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        missing.append(rel)
    else:
        print(f"  ✓ {rel}  ({os.path.getsize(fp)} bytes)")

if missing:
    print(f"\nMISSING FILES: {missing}")
    print("ZIP will not be created.")
    raise SystemExit(1)

print(f"\nBuilding ZIP: {ZIP_PATH}")
with zipfile.ZipFile(ZIP_PATH, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for rel in include:
        fp = os.path.join(ROOT, rel)
        zf.write(fp, arcname=os.path.join("FUSE_NT_FPP_LengyelV6_20260616", rel))
        print(f"  added: {rel}")

print(f"\nZIP size: {os.path.getsize(ZIP_PATH)} bytes")
print(f"ZIP path: {ZIP_PATH}")
