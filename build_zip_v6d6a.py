#!/usr/bin/env python3
"""Build source ZIP bundle for the v6d.5 report delivery."""
import zipfile
import os
import json
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
TS = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
OUT_ZIP = f"/home/lamkuenai/FUSE_NT_FPP_LengyelV6d6a_Source_{TS}.zip"

files = [
    # Engine (v6d.6a)
    ("fuse_engine_v6d6a.jl",                                  "/home/lamkuenai/fuse_engine_v6d6a.jl"),
    # Backups (v6d.5 → v6d.0 cascade)
    ("backups/fuse_engine_v6d5.jl",                           "/home/lamkuenai/fuse_engine_v6d5.jl.bak"),
    ("backups/fuse_engine_v6d4.bak.jl",                       "/home/lamkuenai/fuse_engine_v6d4.bak.jl"),
    ("backups/fuse_engine_v6d2.bak.jl",                       "/home/lamkuenai/fuse_engine_v6d2.bak.jl"),
    ("backups/fuse_engine_v6d1.bak.jl",                       "/home/lamkuenai/fuse_engine_v6d1.bak.jl"),
    ("backups/fuse_engine_v6d.bak.jl",                        "/home/lamkuenai/fuse_engine_v6d0.bak.jl"),
    ("backups/fuse_engine_v6c.bak.jl",                        "/home/lamkuenai/fuse_engine_v6c.bak.jl"),
    ("backups/fuse_engine_v6b.bak.jl",                        "/home/lamkuenai/fuse_engine_v6b.bak.jl"),
    ("backups/fuse_engine_v6.bak.jl",                         "/home/lamkuenai/fuse_engine_v6.bak.jl"),
    ("backups/fuse_engine_v5.bak.jl",                         "/home/lamkuenai/fuse_engine_v5.bak.jl"),
    # PT smoke (DIAGNOSTIC)
    ("pt_unseeded_v6d6a.json",                                "/home/lamkuenai/pt_unseeded_v6d6a.json"),
    # 3-case Lengyel JSONs
    ("outputs/lengyel/ne0.json",                              "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne0.json"),
    ("outputs/lengyel/ne2p.json",                             "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ne2p.json"),
    ("outputs/lengyel/ar0p5.json",                            "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_010657_LENGYEL_v6_3case/ar0p5.json"),
    # 3-case Stangeby JSONs
    ("outputs/stangeby/ne0.json",                             "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne0.json"),
    ("outputs/stangeby/ne2p.json",                            "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ne2p.json"),
    ("outputs/stangeby/ar0p5.json",                           "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260616_014926_STANGEBY_v6_3case/ar0p5.json"),
    # Runner scripts
    ("scripts/run_v6_3case.sh",                               "/home/lamkuenai/run_v6_3case.sh"),
    ("scripts/run_v6_stangeby_3case.sh",                      "/home/lamkuenai/run_v6_stangeby_3case.sh"),
    # Build scripts
    ("scripts/build_report_v6d6a.py",                         "/home/lamkuenai/build_report_v6d6a.py"),
    ("scripts/build_engine_pdf_v6d6a.py",                     "/home/lamkuenai/build_engine_pdf_v6d6a.py"),
    ("scripts/build_zip_v6d6a.py",                            "/home/lamkuenai/build_zip_v6d6a.py"),
    # Regression tests
    ("scripts/test_pt_guard.py",                              "/home/lamkuenai/test_pt_guard.py"),
    ("scripts/test_stangeby_shim.py",                         "/home/lamkuenai/test_stangeby_shim.py"),
    ("scripts/test_ci_guard.py",                              "/home/lamkuenai/test_ci_guard.py"),
    ("scripts/optionB_sensitivity.py",                        "/home/lamkuenai/optionB_sensitivity.py"),
    # Upstream PRs
    ("PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md",   "/home/lamkuenai/PR_Description_BoundaryPlasmaModels_Stangeby.md"),
    ("PRs/PR_Description_FPP_PT_boundary_outline.md",         "/home/lamkuenai/PR_Description_FPP_PT_boundary_outline.md"),
    # Report PDFs
    ("FUSE_NT_FPP_LengyelV6d6a_Report_20260617.pdf",          "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d6a_Report_20260617.pdf"),
    ("FUSE_NT_FPP_LengyelV6d6a_EngineCode_20260617.pdf",      "/home/lamkuenai/FUSE_NT_FPP_LengyelV6d6a_EngineCode_20260617.pdf"),
    # Manifest
    ("MANIFEST.json",                                         None),
]

manifest = {
    "release": "v6d.6a",
    "generated": TS,
    "headline_changes": [
        "H98 sanity check: independent W_th/P_loss calculation; flags H98_status='manual_checked_but_suspect' if EFL tau_e disagrees by >3x (v6d.5)",
        "tau_e_MW mislabel fix: renamed to tau_e_s; tau_e_MW kept as deprecated alias (v6d.5)",
        "Option B fallback: populates profiles_1d.r_outboard from bnd_diag.R_geo + a_minor for PT diagnostics (v6d.5)",
        "v6d.6a (review-6): 3 flat τ_e fields at top level (tau_e_efl_s, tau_e_imas_h98_s, tau_e_manual_wth_over_ploss_s)",
        "v6d.6a: tau_e_discrepancy_note with root-cause hints",
        "v6d.6a: diagnostic_tags array (H98_suspect, optionB_r_outboard_used, pt_guard_triggered, stangeby_shim_active, pt_diagnostic, pt_divertor_path_diagnostic_only)",
        "v6d.6a: optionB_r_outboard_used canonical name (r_outboard_fallback_applied kept as alias)",
        "v6d.6a: mem id + Telegram message ids surfaced in front-matter",
    ],
    "v6d4_supersession": {
        "reason": "review-5 flagged H98_achieved=1.88 as suspect. v6d.5 downgrades to manual_checked_but_suspect. v6d.6a adds flat-field τ_e aliases and diagnostic_tags so consumers can gate on these.",
        "investigation": "EFL tau_e=5.675s is 10-20x physically implausible for FPP at 4.7T/8MA. IMAS.tau_e_h98 uses non-canonical IPB98(y,2) form (10x density, inverted eps), giving 6.7x larger tau_E_h98 than the canonical manual calculation.",
        "decision": "v6d.4 H98_achieved=1.88 is NOT externally citable until FPP core-profiles data is fixed."
    },
    "v6d6a_provenance": {
        "engine_md5": "3f8684ff4fb050c96acb6a8101d07d86",
        "agentmemory_mem_id": "mem_mqhap5r7_20dca1d3c357",
        "telegram_msg_summary": 4144,
        "telegram_msg_report": 4146,
        "telegram_msg_engine": 4148,
        "telegram_msg_bundle": 4150,
    },
    "pt_partial_fix_caveat": (
        "PT boundary fields ARE populated in v6d.4+/v6d.5/v6d.6a. The Option B fallback (v6d.5+) adds temporary "
        "r_outboard population from bnd_diag, exposed as optionB_r_outboard_used. The real fix is upstream in the "
        "FPP build (populate profiles_1d for PT)."
    ),
    "stangeby_caveat": (
        "Stangeby 3-case results are bit-identical across all impurity fractions. Pre-existing BoundaryPlasmaModels "
        "upstream bug; v6d.1+ adds JSON fields to surface the gap. PR description in bundle."
    ),
    "ci_guard": (
        "scripts/test_ci_guard.py — fails CI if q_perp_peak_MWm2 > 1e4 AND pt_guard_triggered=False. "
        "Add this to the CI pipeline before any external-facing report."
    ),
    "files_in_zip": [arc for arc, _ in files if arc != "MANIFEST.json"],
}

with open("/home/lamkuenai/MANIFEST_v6d6a.json", "w") as f:
    json.dump(manifest, f, indent=2)
files[-1] = ("MANIFEST.json", "/home/lamkuenai/MANIFEST_v6d6a.json")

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
