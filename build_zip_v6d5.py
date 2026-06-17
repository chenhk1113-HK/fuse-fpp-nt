#!/usr/bin/env python3
"""Build source ZIP bundle for the v6d.5 report delivery."""
import zipfile
import os
import json
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
TS = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
OUT_ZIP = f"/home/lamkuenai/FUSE_NT_FPP_LengyelV6d5_Source_{TS}.zip"

files = [
    # Engine (v6d.5)
    ("fuse_engine_v6d5.jl",                                  "/home/lamkuenai/fuse_engine_v6d5.jl"),
    # Backups
    ("backups/fuse_engine_v6d4.bak.jl",                     "/home/lamkuenai/fuse_engine_v6d4.bak.jl"),
    ("backups/fuse_engine_v6d2.bak.jl",                     "/home/lamkuenai/fuse_engine_v6d2.bak.jl"),
    ("backups/fuse_engine_v6d1.bak.jl",                     "/home/lamkuenai/fuse_engine_v6d1.bak.jl"),
    ("backups/fuse_engine_v6d.bak.jl",                      "/home/lamkuenai/fuse_engine_v6d0.bak.jl"),
    ("backups/fuse_engine_v6c.bak.jl",                      "/home/lamkuenai/fuse_engine_v6c.bak.jl"),
    ("backups/fuse_engine_v6b.bak.jl",                      "/home/lamkuenai/fuse_engine_v6b.bak.jl"),
    ("backups/fuse_engine_v6.bak.jl",                       "/home/lamkuenai/fuse_engine_v6.bak.jl"),
    ("backups/fuse_engine_v5.bak.jl",                       "/home/lamkuenai/fuse_engine_v5.bak.jl"),
    # PT smoke (DIAGNOSTIC)
    ("pt_unseeded_v6d5.json",                               "/home/lamkuenai/pt_unseeded_v6d5.json"),
    # 3-case Lengyel JSONs
    ("outputs/lengyel/ne0.json",                            "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne0.json"),
    ("outputs/lengyel/ne2p.json",                           "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne2p.json"),
    ("outputs/lengyel/ar0p5.json",                          "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ar0p5.json"),
    # 3-case Stangeby JSONs
    ("outputs/stangeby/ne0.json",                           "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne0.json"),
    ("outputs/stangeby/ne2p.json",                          "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne2p.json"),
    ("outputs/stangeby/ar0p5.json",                         "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ar0p5.json"),
    # Runner scripts
    ("scripts/run_v6_3case.sh",                             "/home/lamkuenai/run_v6_3case.sh"),
    ("scripts/run_v6_stangeby_3case.sh",                    "/home/lamkuenai/run_v6_stangeby_3case.sh"),
    # Build scripts
    ("scripts/build_report_v6d5.py",                        "/home/lamkuenai/build_report_v6d5.py"),
    ("scripts/build_engine_pdf_v6d5.py",                    "/home/lamkuenai/build_engine_pdf_v6d5.py"),
    ("scripts/build_zip_v6d5.py",                           "/home/lamkuenai/build_zip_v6d5.py"),
    # Regression tests
    ("scripts/test_pt_guard.py",                            "/home/lamkuenai/test_pt_guard.py"),
    ("scripts/test_stangeby_shim.py",                       "/home/lamkuenai/test_stangeby_shim.py"),
    # Upstream PRs
    ("PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md", "/home/lamkuenai/PR_Description_BoundaryPlasmaModels_Stangeby.md"),
    ("PRs/PR_Description_FPP_PT_boundary_outline.md",       "/home/lamkuenai/PR_Description_FPP_PT_boundary_outline.md"),
    # Report PDFs
    ("FUSE_NT_FPP_LengyelV6d5_Report_20260616.pdf",         "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d5_Report_20260616.pdf"),
    ("FUSE_NT_FPP_LengyelV6d5_EngineCode_20260616.pdf",     "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d5_EngineCode_20260616.pdf"),
    # Manifest
    ("MANIFEST.json",                                       None),
]

manifest = {
    "release": "v6d.5",
    "generated": TS,
    "headline_changes": [
        "H98 sanity check: independent W_th/P_loss calculation; flags H98_status='manual_checked_but_suspect' if EFL tau_e disagrees by >3x",
        "tau_e_MW mislabel fix: renamed to tau_e_s; tau_e_MW kept as deprecated alias",
        "Option B fallback: populates profiles_1d.r_outboard from bnd_diag.R_geo + a_minor for PT diagnostics",
    ],
    "v6d4_supersession": {
        "reason": "review-5 flagged H98_achieved=1.88 as suspect. v6d.5 downgrades to manual_checked_but_suspect.",
        "investigation": "EFL tau_e=5.675s is 10-20x physically implausible for FPP at 4.7T/8MA. IMAS.tau_e_h98 uses non-canonical IPB98(y,2) form (10x density, inverted eps), giving 6.7x larger tau_E_h98 than the canonical manual calculation.",
        "decision": "v6d.4 H98_achieved=1.88 is NOT externally citable until FPP core-profiles data is fixed."
    },
    "pt_partial_fix_caveat": (
        "PT boundary fields ARE populated in v6d.4/v6d.5. The v6d.5 Option B fallback adds temporary r_outboard "
        "population from bnd_diag. The real fix is upstream in the FPP build (populate profiles_1d for PT)."
    ),
    "stangeby_caveat": (
        "Stangeby 3-case results are bit-identical across all impurity fractions. Pre-existing BoundaryPlasmaModels "
        "upstream bug; v6d.1+ adds JSON fields to surface the gap."
    ),
    "files_in_zip": [arc for arc, _ in files if arc != "MANIFEST.json"],
}

with open("/home/lamkuenai/MANIFEST_v6d5.json", "w") as f:
    json.dump(manifest, f, indent=2)
files[-1] = ("MANIFEST.json", "/home/lamkuenai/MANIFEST_v6d5.json")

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
