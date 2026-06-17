#!/usr/bin/env python3
"""Build source ZIP bundle for the v6d.4 report delivery."""
import zipfile
import os
import json
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
TS = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
OUT_ZIP = f"/home/lamkuenai/FUSE_NT_FPP_LengyelV6d4_Source_{TS}.zip"

# Files to include (arcname, source path)
files = [
    # Engine
    ("fuse_engine_v6d.jl",                                   "/home/lamkuenai/fuse_engine_v6d.jl"),
    # Backups (v5, v6, v6b, v6c, v6d.0, v6d.1, v6d.2)
    ("backups/fuse_engine_v6d2.bak.jl",                      "/home/lamkuenai/fuse_engine_v6d2.bak.jl"),
    ("backups/fuse_engine_v6d1.bak.jl",                      "/home/lamkuenai/fuse_engine_v6d1.bak.jl"),
    ("backups/fuse_engine_v6d.bak.jl",                       "/home/lamkuenai/fuse_engine_v6d0.bak.jl"),
    ("backups/fuse_engine_v6c.bak.jl",                       "/home/lamkuenai/fuse_engine_v6c.bak.jl"),
    ("backups/fuse_engine_v6b.bak.jl",                       "/home/lamkuenai/fuse_engine_v6b.bak.jl"),
    ("backups/fuse_engine_v6.bak.jl",                        "/home/lamkuenai/fuse_engine_v6.bak.jl"),
    ("backups/fuse_engine_v5.bak.jl",                        "/home/lamkuenai/fuse_engine_v5.bak.jl"),
    # PT smoke (DIAGNOSTIC)
    ("pt_unseeded_v6d4.json",                                "/home/lamkuenai/pt_unseeded_v6d4.json"),
    # 3-case Lengyel JSONs (from v6c)
    ("outputs/lengyel/ne0.json",                             "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne0.json"),
    ("outputs/lengyel/ne2p.json",                            "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne2p.json"),
    ("outputs/lengyel/ar0p5.json",                           "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ar0p5.json"),
    # 3-case Stangeby JSONs
    ("outputs/stangeby/ne0.json",                            "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne0.json"),
    ("outputs/stangeby/ne2p.json",                           "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne2p.json"),
    ("outputs/stangeby/ar0p5.json",                          "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ar0p5.json"),
    # Runner scripts
    ("scripts/run_v6_3case.sh",                              "/home/lamkuenai/run_v6_3case.sh"),
    ("scripts/run_v6_stangeby_3case.sh",                     "/home/lamkuenai/run_v6_stangeby_3case.sh"),
    # Build scripts
    ("scripts/build_report_v6d4.py",                         "/home/lamkuenai/build_report_v6d4.py"),
    ("scripts/build_engine_pdf_v6d4.py",                     "/home/lamkuenai/build_engine_pdf_v6d4.py"),
    ("scripts/build_zip_v6d4.py",                            "/home/lamkuenai/build_zip_v6d4.py"),
    # Regression tests
    ("scripts/test_pt_guard.py",                             "/home/lamkuenai/test_pt_guard.py"),
    ("scripts/test_stangeby_shim.py",                        "/home/lamkuenai/test_stangeby_shim.py"),
    # Upstream PRs
    ("PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md",  "/home/lamkuenai/PR_Description_BoundaryPlasmaModels_Stangeby.md"),
    ("PRs/PR_Description_FPP_PT_boundary_outline.md",        "/home/lamkuenai/PR_Description_FPP_PT_boundary_outline.md"),
    # Report PDFs
    ("FUSE_NT_FPP_LengyelV6d4_Report_20260616.pdf",          "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d4_Report_20260616.pdf"),
    ("FUSE_NT_FPP_LengyelV6d4_EngineCode_20260616.pdf",      "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d4_EngineCode_20260616.pdf"),
    # Manifest
    ("MANIFEST.json",                                        None),  # built last
]

# Build the manifest
manifest = {
    "release": "v6d.4",
    "generated": TS,
    "headline_wins": [
        "H98 manual IPB98(y,2) calculation verified: H98_achieved=1.88, tau_E_h98=0.446s, status='ok'",
        "PT boundary fields (R_geo, a_minor, R_top, R_bottom, delta) populated for positive-triangularity equilibria",
        "Lengyel unit fix (v6d.2): q_rad / q_parallel_omp ratio is now correctly computed",
        "Plasma physics is valid for PT: Pheat=118 MW, Pfus=331 MW, Q=6.37, fGW=0.887, H98=1.88",
    ],
    "pt_partial_fix_caveat": (
        "The PT boundary fields ARE populated in v6d.4. However, the FUSE.ActorDivertors reads q_omp from "
        "profiles_1d.r_outboard, which the FPP build also fails to populate for PT. As a result, q_omp = 1.17e9 MW/m\u00b2 "
        "(division by near-zero) and the PT-GUARD fires. This is the end of the engine-side mitigation chain; "
        "the fix is upstream in the FPP build. Plasma physics remains valid; only divertor heat-flux is suppressed."
    ),
    "stangeby_caveat": (
        "Stangeby 3-case results are bit-identical across all impurity fractions. This is a pre-existing "
        "BoundaryPlasmaModels upstream bug; v6d.1+ adds JSON fields to surface the gap (stangeby_impurity_response_status)."
    ),
    "files_in_zip": [arc for arc, _ in files if arc != "MANIFEST.json"],
}

with open("/home/lamkuenai/MANIFEST_v6d4.json", "w") as f:
    json.dump(manifest, f, indent=2)
files[-1] = ("MANIFEST.json", "/home/lamkuenai/MANIFEST_v6d4.json")

# Build the ZIP
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    n_included = 0
    n_missing = 0
    for arcname, src in files:
        if src and os.path.exists(src):
            zf.write(src, arcname)
            n_included += 1
            print(f"  + {arcname:55s} ({os.path.getsize(src):>8,} B)")
        else:
            n_missing += 1
            print(f"  - {arcname:55s} MISSING")
    print()
    print(f"  {n_included} files included, {n_missing} missing")
    print(f"  ZIP: {OUT_ZIP}  ({os.path.getsize(OUT_ZIP):,} B)")
