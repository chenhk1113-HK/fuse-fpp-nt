#!/usr/bin/env python3
"""Build the v6d.2 bundle ZIP — 2026-06-16.

v6d.2 = v6d.1 + BoundaryPlasmaModels unit-fix.

Contains:
  - FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf (the report)
  - FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf (syntax-highlighted source)
  - fuse_engine_v6d.jl (active engine)
  - fuse_engine_v6d2.bak.jl (post-unit-fix backup, this is the canonical v6d.2)
  - fuse_engine_v6d1.bak.jl (= v6d.0, pre-scope-fix, had UndefVarError on R_geo_v)
  - fuse_engine_v6d0.bak.jl (= v6d.0, same)
  - fuse_engine_v6c.bak.jl (v6c baseline)
  - fuse_engine_v6b.bak.jl (v6b)
  - fuse_engine_v6.bak.jl  (v6)
  - fuse_engine_v5.bak.jl  (v5)
  - 3-case Lengyel JSONs (v6c, still valid for per-bpm fields; top-level q_*_MWm2 differ by 1e6 in v6d.2 unit-fix)
  - 3-case Stangeby JSONs (v6c, still valid; Stangeby doesn't respond to f_imp)
  - PT smoke JSON (pt_unseeded_v6d1.json, DIAGNOSTIC ONLY)
  - run_v6_3case.sh, run_v6_stangeby_3case.sh (runners, updated to v6d)
  - test_pt_guard.py, test_stangeby_shim.py (regression tests)
  - PR_Description_BoundaryPlasmaModels_Stangeby.md (upstream PR)
  - PR_Description_FPP_PT_boundary_outline.md (upstream issue)
  - build_report_v6d.py, build_engine_v6d_pdf.py (builder scripts)
"""
import os
import zipfile
import json
import hashlib
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
NOW = datetime.now(SGT).strftime("%Y-%m-%d %H:%M SGT")

# Source paths (WSL style for the Python interpreter)
ENGINE_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server"
LENGYEL_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case"
STANGEBY_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case"
PT_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_052606_LENGYEL_v6d_pt_smoke"
WSL_DIR = "/home/lamkuenai"
SCRIPTS_DIR = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt"

# Output
TS = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
OUT_ZIP = f"/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/FUSE_NT_FPP_LengyelV6d_bundle_{TS}.zip"

manifest = []
def add(local_path, arcname, *, desc=""):
    if not os.path.exists(local_path):
        print(f"  SKIP (missing): {local_path}")
        return False
    manifest.append({
        "arcname": arcname,
        "local_path": local_path,
        "size": os.path.getsize(local_path),
        "md5": hashlib.md5(open(local_path, "rb").read()).hexdigest(),
        "desc": desc,
    })
    return True

# PDFs (built above)
print("Adding PDFs...")
add(f"{WSL_DIR}/FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf",
    "FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf",
    desc="Detailed report (16 KB). Documents v6d.2 changes (Stangeby shim, PT guard, BPM unit-fix) and acceptance checks.")
add(f"{WSL_DIR}/FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf",
    "FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf",
    desc="Syntax-highlighted engine source (68 KB). fuse_engine_v6d.jl (the canonical v6d.2).")

# Engine + backups
print("Adding engine source + backups...")
add(f"{ENGINE_DIR}/fuse_engine.jl",
    "fuse_engine_v6d.jl",
    desc="Active v6d.2 engine source. v6c + Stangeby shim + PT guard + BPM unit-fix. See report section 3.")
add(f"{ENGINE_DIR}/fuse_engine_v6d2.bak.jl",
    "fuse_engine_v6d2.bak.jl",
    desc="v6d.2 canonical backup (post-unit-fix). Identical to fuse_engine_v6d.jl.")
add(f"{ENGINE_DIR}/fuse_engine_v6d1.bak.jl",
    "fuse_engine_v6d1.bak.jl",
    desc="v6d.1 (pre-unit-fix, post-scope-fix). q_parallel_omp_MWm2 was 1e6× too small. Now superseded by v6d.2.")
add(f"{ENGINE_DIR}/fuse_engine_v6d0.bak.jl",
    "fuse_engine_v6d0.bak.jl",
    desc="v6d.0 (pre-scope-fix). Had UndefVarError: R_geo_v not defined in Main. Replaced by v6d.1.")
add(f"{ENGINE_DIR}/fuse_engine_v6c.bak.jl",
    "fuse_engine_v6c.bak.jl",
    desc="v6c baseline (pre-consider-1.docx, post V4 critique fixes).")
add(f"{ENGINE_DIR}/fuse_engine_v6b.bak.jl",
    "fuse_engine_v6b.bak.jl",
    desc="v6b (H98 status string fix).")
add(f"{ENGINE_DIR}/fuse_engine_v6.bak.jl",
    "fuse_engine_v6.bak.jl",
    desc="v6 (initial gather_result() hoist).")
add(f"{ENGINE_DIR}/fuse_engine_v5.bak.jl",
    "fuse_engine_v5.bak.jl",
    desc="v5 (pre-V4-critique fixes).")

# v6c 3-case JSONs (still valid; v6d.2 doesn't change physics, only the top-level q_*_MWm2 unit fields)
print("Adding v6c 3-case JSONs (Lengyel + Stangeby)...")
for tag in ["ne0", "ne2p", "ar0p5"]:
    add(f"{LENGYEL_DIR}/{tag}.json", f"outputs/LENGYEL_v6_3case/{tag}.json",
        desc=f"Lengyel NT {tag}: per-bpm fields bit-identical to v6d.2. Top-level q_*_MWm2 fields differ by 1e6 (the v6d.2 BPM unit-fix).")
    add(f"{STANGEBY_DIR}/{tag}.json", f"outputs/STANGEBY_v6_3case/{tag}.json",
        desc=f"Stangeby NT {tag}: bit-identical across impurity fractions. Stangeby doesn't respond to f_imp in BoundaryPlasmaModels wMW3T (upstream fix needed).")

# v6d.1 PT smoke JSON
print("Adding v6d.1 PT smoke JSON (DIAGNOSTIC ONLY)...")
add(f"{PT_DIR}/pt_unseeded_v6d1.json",
    "outputs/LENGYEL_v6d_pt_smoke/pt_unseeded_v6d1.json",
    desc="DIAGNOSTIC ONLY — DO NOT USE FOR PHYSICS CLAIMS. PT smoke (delta=+0.3, ne=0%, ar=0%, Lengyel). q_perp_peak=NaN, pt_guard_triggered=true. PT-GUARD suppressed the FPP build's 4.4e9 MW/m² garbage. Plasma still solves: Pheat=118 MW, Q=6.37. See report front-matter 'EXCLUSION NOTICE'.")

# Runners
print("Adding runner scripts...")
add("/home/lamkuenai/run_v6_3case.sh", "scripts/run_v6_3case.sh",
    desc="Lengyel 3-case runner. Now points at fuse_engine_v6d.jl (was v6c).")
add("/home/lamkuenai/run_v6_stangeby_3case.sh", "scripts/run_v6_stangeby_3case.sh",
    desc="Stangeby 3-case runner. Now points at fuse_engine_v6d.jl (was v6c).")

# Regression tests
print("Adding regression tests...")
add(f"{SCRIPTS_DIR}/test_pt_guard.py", "scripts/test_pt_guard.py",
    desc="Regression test: PT-GUARD behavior on NT vs PT. Asserts NT case has pt_guard_triggered=false and q_perp_peak finite; PT case has pt_guard_triggered=true and q_perp_peak=NaN.")
add(f"{SCRIPTS_DIR}/test_stangeby_shim.py", "scripts/test_stangeby_shim.py",
    desc="Regression test: Stangeby shim fields present and correct. Asserts divertor_actor_impurities, divertor_actor_impurities_fraction, stangeby_impurity_response_status, units_note fields exist with correct values per divertor_model.")

# Upstream PR descriptions
print("Adding upstream PR descriptions...")
add(f"{SCRIPTS_DIR}/PR_Description_BoundaryPlasmaModels_Stangeby.md",
    "PR_Description_BoundaryPlasmaModels_Stangeby.md",
    desc="Full upstream PR description for the BoundaryPlasmaModels Stangeby impurity-API fix. 1-4h effort. See report section 7.1.")
add(f"{SCRIPTS_DIR}/PR_Description_FPP_PT_boundary_outline.md",
    "PR_Description_FPP_PT_boundary_outline.md",
    desc="Full upstream issue description for the FPP PT boundary outline fix. 30-60min triage + 1-4h fix. See report section 7.2.")

# Builders
add(f"{SCRIPTS_DIR}/build_report_v6d.py",
    "scripts/build_report_v6d.py",
    desc="Script that built FUSE_NT_FPP_LengyelV6d_Report_20260616.pdf from the JSONs.")
add(f"{SCRIPTS_DIR}/build_engine_v6d_pdf.py",
    "scripts/build_engine_v6d_pdf.py",
    desc="Script that built FUSE_NT_FPP_LengyelV6d_EngineCode_20260616.pdf (syntax-highlighted source).")

# Write ZIP
print(f"\nBuilding ZIP: {OUT_ZIP}")
with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for m in manifest:
        zf.write(m["local_path"], m["arcname"])
        print(f"  + {m['arcname']:60s} {m['size']:>8d} bytes  md5={m['md5']}")

# Write manifest JSON
manifest_path = OUT_ZIP.replace(".zip", "_manifest.json")
with open(manifest_path, "w") as f:
    json.dump({
        "generated": NOW,
        "zip_path": OUT_ZIP,
        "zip_size_bytes": os.path.getsize(OUT_ZIP),
        "files": manifest,
    }, f, indent=2)

print(f"\nZIP size: {os.path.getsize(OUT_ZIP)} bytes")
print(f"Manifest: {manifest_path}")
print(f"Files in bundle: {len(manifest)}")
