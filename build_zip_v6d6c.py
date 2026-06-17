#!/usr/bin/env python3
"""Build source ZIP bundle for the v6d.6c (wrap-up) report delivery.

Uses the on-disk _bundle_v6d6b/ tree (extracted from the v6d.6b bundle, with
v6d.6c additions: Stangeby dormant runner, FPP H98 issue, PRs/README).
"""
import zipfile
import os
import json
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
TS = datetime.now(SGT).strftime("%Y%m%d_%H%M%S")
OUT_DIR = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt"
OUT_ZIP = os.path.join(OUT_DIR, f"FUSE_NT_FPP_LengyelV6d6c_Source_{TS}.zip")

# Source tree: _bundle_v6d6b/ (extracted from v6d.6b bundle, with v6d.6c additions)
BUNDLE = os.path.join(OUT_DIR, "_bundle_v6d6b")

def b(p):
    return os.path.join(BUNDLE, p)

# (archive_name, source_path_relative_to_BUNDLE)
files = [
    # Engine (v6d.6a — same engine for v6d.6a, v6d.6b, v6d.6c)
    ("fuse_engine_v6d6a.jl",                                  b("fuse_engine_v6d6a.jl")),
    # Backups (v6d.5 → v6.b cascade)
    ("backups/fuse_engine_v6d5.jl",                           b("backups/fuse_engine_v6d5.jl")),
    ("backups/fuse_engine_v6d4.bak.jl",                       b("backups/fuse_engine_v6d4.bak.jl")),
    ("backups/fuse_engine_v6d2.bak.jl",                       b("backups/fuse_engine_v6d2.bak.jl")),
    ("backups/fuse_engine_v6d1.bak.jl",                       b("backups/fuse_engine_v6d1.bak.jl")),
    ("backups/fuse_engine_v6d.bak.jl",                        b("backups/fuse_engine_v6d.bak.jl")),
    ("backups/fuse_engine_v6c.bak.jl",                        b("backups/fuse_engine_v6c.bak.jl")),
    ("backups/fuse_engine_v6b.bak.jl",                        b("backups/fuse_engine_v6b.bak.jl")),
    ("backups/fuse_engine_v6.bak.jl",                         b("backups/fuse_engine_v6.bak.jl")),
    ("backups/fuse_engine_v5.bak.jl",                         b("backups/fuse_engine_v5.bak.jl")),
    # PT smoke (v6d.6a PT — diagnostic)
    ("pt_unseeded_v6d6a.json",                                b("pt_unseeded_v6d6a.json")),
    # Tier-3 minimal Lengyel sweep (v6d.6b, review-6)
    ("tier3/nt_ne0_lg_v6d6a.json",                            b("tier3/nt_ne0_lg_v6d6a.json")),
    ("tier3/nt_ne2p_lg_v6d6a.json",                           b("tier3/nt_ne2p_lg_v6d6a.json")),
    ("tier3/run_tier3_lengyel.sh",                            b("tier3/run_tier3_lengyel.sh")),
    # 3-case Lengyel JSONs (v6c, carried for context)
    ("outputs/lengyel/ne0.json",                              b("outputs/lengyel/ne0.json")),
    ("outputs/lengyel/ne2p.json",                             b("outputs/lengyel/ne2p.json")),
    ("outputs/lengyel/ar0p5.json",                            b("outputs/lengyel/ar0p5.json")),
    # 3-case Stangeby JSONs (v6c, carried for context)
    ("outputs/stangeby/ne0.json",                             b("outputs/stangeby/ne0.json")),
    ("outputs/stangeby/ne2p.json",                            b("outputs/stangeby/ne2p.json")),
    ("outputs/stangeby/ar0p5.json",                           b("outputs/stangeby/ar0p5.json")),
    # Runner scripts
    ("scripts/run_v6_3case.sh",                               b("scripts/run_v6_3case.sh")),
    ("scripts/run_v6_stangeby_3case.sh",                      b("scripts/run_v6_stangeby_3case.sh")),
    ("scripts/run_v6d6b_stangeby_3case.sh",                   b("scripts/run_v6d6b_stangeby_3case.sh")),  # NEW in v6d.6c: dormant, gated
    # Build scripts
    ("scripts/build_report_v6d6c.py",                         b("scripts/build_report_v6d6c.py")),
    ("scripts/build_engine_pdf_v6d6c.py",                     b("scripts/build_engine_pdf_v6d6c.py")),
    ("scripts/build_zip_v6d6c.py",                            b("scripts/build_zip_v6d6c.py")),
    # Regression tests
    ("scripts/test_pt_guard.py",                              b("scripts/test_pt_guard.py")),
    ("scripts/test_stangeby_shim.py",                         b("scripts/test_stangeby_shim.py")),
    ("scripts/test_ci_guard.py",                              b("scripts/test_ci_guard.py")),
    ("scripts/optionB_sensitivity.py",                        b("scripts/optionB_sensitivity.py")),
    # Upstream PRs (v6d.6c: now 3 items + README)
    ("PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md",   b("PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md")),
    ("PRs/PR_Description_FPP_PT_boundary_outline.md",         b("PRs/PR_Description_FPP_PT_boundary_outline.md")),
    ("PRs/Issue_FPP_core_profiles_H98_data.md",               b("PRs/Issue_FPP_core_profiles_H98_data.md")),  # NEW in v6d.6c
    ("PRs/README.md",                                         b("PRs/README.md")),                          # NEW in v6d.6c
    # Report PDFs
    ("FUSE_NT_FPP_LengyelV6d6c_Report_20260617.pdf",          b("FUSE_NT_FPP_LengyelV6d6c_Report_20260617.pdf")),
    ("FUSE_NT_FPP_LengyelV6d6c_EngineCode_20260617.pdf",      b("FUSE_NT_FPP_LengyelV6d6c_EngineCode_20260617.pdf")),
    # Manifest (placeholder; written below)
    ("MANIFEST.json",                                         None),
]

manifest = {
    "release": "v6d.6c",
    "generated": TS,
    "headline_changes": [
        "H98 sanity check: independent W_th/P_loss calculation; flags H98_status='manual_checked_but_suspect' if EFL tau_e disagrees by >3x (v6d.5)",
        "Option B fallback: populates profiles_1d.r_outboard from bnd_diag.R_geo + a_minor for PT diagnostics (v6d.5)",
        "v6d.6a (review-6): 3 flat τ_e fields at top level (tau_e_efl_s, tau_e_imas_h98_s, tau_e_manual_wth_over_ploss_s)",
        "v6d.6a: tau_e_discrepancy_note with root-cause hints",
        "v6d.6a: diagnostic_tags array (H98_suspect, optionB_r_outboard_used, pt_guard_triggered, stangeby_shim_active, pt_diagnostic, pt_divertor_path_diagnostic_only)",
        "v6d.6a: optionB_r_outboard_used canonical name",
        "v6d.6a: test_ci_guard.py (fails if q_perp>1e4 AND !pt_guard_triggered)",
        "v6d.6a: optionB_sensitivity.py (±1% / ±5% R_omp bands)",
        "v6d.6b (review-6): Tier-3 minimal Lengyel sweep (NT unseeded + NT Ne 2%)",
        "v6d.6b: confirmed Lengyel responds to impurities (q_rad 0→45 MW/m², zeff 1→2.1)",
        "v6d.6b: identified energy balance issue (Psol_signed=-151.7 MW in BOTH cases; over-radiated)",
        "v6d.6b: Tier-3 results JSON + runner script in bundle",
        "v6d.6c: WRAP-UP RELEASE — same engine as v6d.6a, no new physics runs",
        "v6d.6c: §9 appendix in report — upstream package (2 PRs + 1 issue) index + filing instructions",
        "v6d.6c: dormant Stangeby 3-case runner (scripts/run_v6d6b_stangeby_3case.sh) — gated on BPM PR landing",
        "v6d.6c: FPP core-profiles H98 issue text (PRs/Issue_FPP_core_profiles_H98_data.md, 8.8 KB)",
        "v6d.6c: PRs/README.md — dependency graph + how-to-file instructions",
    ],
    "v6d4_supersession": {
        "reason": "review-5 flagged H98_achieved=1.88 as suspect. v6d.5 downgrades to manual_checked_but_suspect. v6d.6a adds flat-field τ_e aliases and diagnostic_tags. v6d.6b adds Tier-3 sweep with impurity response + energy balance caveat. v6d.6c packages the upstream text.",
        "investigation": "EFL tau_e=5.675s is 10-20x physically implausible for FPP at 4.7T/8MA. IMAS.tau_e_h98 uses non-canonical IPB98(y,2) form. W_th=3240 MJ (3-10x too large).",
        "decision": "v6d.4 H98_achieved=1.88 is NOT externally citable. v6d.6a/v6d.6b H98_achieved=2.76 is also NOT externally citable until FPP core-profiles data is fixed (FPP issue text in PRs/ folder)."
    },
    "v6d6c_provenance": {
        "engine_md5": "899b7f0dfb6e3cc2ad89de3185732f78",
        "agentmemory_mem_ids": ["mem_mqhap5r7_20dca1d3c357", "mem_mqhd1wm5_d471eb93d17c"],
        "telegram_msg_ids": {
            "v6d6a_summary": 4318,
            "v6d6a_report": 4321,
            "v6d6a_engine": 4323,
            "v6d6a_bundle": 4325,
            "v6d6b_summary": 4422,
            "v6d6b_report": 4426,
            "v6d6b_engine": 4428,
            "v6d6b_bundle": 4430,
        },
    },
    "tier3_findings": {
        "cases": ["NT unseeded (delta=-0.1, ne=0%, ar=0%)", "NT Ne 2% (delta=-0.1, ne=2%, ar=0%)"],
        "model": "Lengyel",
        "lengyel_response": "q_rad 0 -> 45 MW/m^2 (confirms impurity response), zeff 1.0 -> 2.1 (confirms Zeff raises with Ne)",
        "lengyel_target_detach": "q_par_target 32.4 -> 0 MW/m^2 at Ne 2% (Lengyel claims full target detachment)",
        "energy_balance": "BOTH cases OVER_RADIATED: Psol_signed = -151.7 MW (Prad > Pheat).",
        "verdict": "NT unseeded is W_MARGINAL (q_perp=10.85). NT Ne 2% is W_OK per Lengyel but OVER_RADIATED per energy balance. Do NOT claim 'detached' externally."
    },
    "upstream_package": {
        "items": [
            {"file": "PRs/PR_Description_BoundaryPlasmaModels_Stangeby.md",
             "target": "ProjectTorreyPines/BoundaryPlasmaModels.jl",
             "type": "PR",
             "summary": "Add imp / f_imp API to StangebyModelSOLParameters; replace fcool(T) with ADAS-driven qrad.",
             "unblocks": "Dormant Stangeby 3-case runner; Lengyel cross-check (review-7)"},
            {"file": "PRs/PR_Description_FPP_PT_boundary_outline.md",
             "target": "ProjectTorreyPines/FUSE.jl (FPP build)",
             "type": "PR",
             "summary": "Populate equilibrium.time_slice[].boundary.outline.{r,z} for PT equilibria.",
             "unblocks": "PT divertor heat-flux path (currently 4.4e9 MW/m^2 garbage)"},
            {"file": "PRs/Issue_FPP_core_profiles_H98_data.md",
             "target": "ProjectTorreyPines/FUSE.jl (FPP build)",
             "type": "Issue",
             "summary": "Flag profiles_1d W_th=3240 MJ (3-10x too large).",
             "unblocks": "All H98 headline numbers (v6d.4..v6d.6b) re-citable after fix"},
            {"file": "PRs/README.md",
             "target": "n/a (index)",
             "type": "Index",
             "summary": "Dependency graph + how-to-file instructions.",
             "unblocks": "n/a"}
        ],
        "filing_status": "USER FILES MANUALLY (no gh CLI on this Windows host; user direction 2026-06-17: no need to upload to github)",
        "priority": [
            "1. FPP core-profiles H98 issue (highest leverage, 5-10 day investigation)",
            "2. BPM Stangeby impurity API PR (< 1 day, unblocks dormant runner)",
            "3. FPP PT profiles_1d PR (< 1 day, re-enables PT divertor)"
        ]
    },
    "pt_partial_fix_caveat": (
        "PT boundary fields ARE populated in v6d.4+/v6d.5/v6d.6a. The Option B fallback (v6d.5+) adds temporary "
        "r_outboard population from bnd_diag, exposed as optionB_r_outboard_used. The real fix is upstream in the "
        "FPP build (populate profiles_1d for PT). PR text in PRs/ folder."
    ),
    "stangeby_caveat": (
        "Stangeby 3-case results are bit-identical across all impurity fractions. Pre-existing BoundaryPlasmaModels "
        "upstream bug; v6d.1+ adds JSON fields to surface the gap. PR description in PRs/ folder."
    ),
    "ci_guard": (
        "scripts/test_ci_guard.py — fails CI if q_perp_peak_MWm2 > 1e4 AND pt_guard_triggered=False. "
        "Add this to the CI pipeline before any external-facing report."
    ),
    "v6d6c_release_stance": (
        "WRAP-UP. Same engine as v6d.6a (md5 899b7f0d). No new physics runs. "
        "Adds: (1) Tier-3 minimal Lengyel sweep results, (2) dormant Stangeby 3-case runner, "
        "(3) copy-paste-ready upstream package (2 PR descriptions + 1 issue + README). "
        "Upstream is the active frontier; engine is stable."
    ),
    "files_in_zip": [arc for arc, _ in files if arc != "MANIFEST.json"],
}

# Write the manifest into the bundle tree first
manifest_path_in_bundle = b("MANIFEST.json")
with open(manifest_path_in_bundle, "w") as f:
    json.dump(manifest, f, indent=2)

# Now point the placeholder to the real file
files[-1] = ("MANIFEST.json", manifest_path_in_bundle)

# Also write a copy in the parent dir for delivery tracking
manifest_path_outside = os.path.join(OUT_DIR, "MANIFEST_v6d6c.json")
with open(manifest_path_outside, "w") as f:
    json.dump(manifest, f, indent=2)

# Build the ZIP
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    n_included = 0
    n_missing = 0
    missing_list = []
    for arcname, src in files:
        if src and os.path.exists(src):
            zf.write(src, arcname)
            n_included += 1
            print(f"  + {arcname:55s} ({os.path.getsize(src):>8,} B)")
        else:
            n_missing += 1
            missing_list.append(arcname)
            print(f"  - {arcname:55s} MISSING (src={src})")
    print()
    print(f"  {n_included} files included, {n_missing} missing")
    if n_missing > 0:
        print(f"  Missing: {missing_list}")
    print(f"  ZIP: {OUT_ZIP}  ({os.path.getsize(OUT_ZIP):,} B)")
