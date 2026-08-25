"""Cycle-6 Mnemosyne update: cross-pollination verdicts.

Run from project root:   python scripts/_mnemosyne_update_cycle6.py
"""
from mnemosyne import remember as mn_remember

mn_remember(
    "[cycle-6 cross-pollination 2026-08-25] Three places verdict summary: "
    "Place 1 (H-factor cross-check) - FPP-NT k_alpha_2 = 4.12e3 vs dipole demo 2-8e4, "
    "ratio FPP/dipole in [0.05, 0.21], dimensionally consistent within 1 order of magnitude. "
    "Place 2 (tau_e framework) - FPP-NT k_alpha_2/k_alpha_3 ratio equals rho* to 1e-12 precision, "
    "Bohm/gyro-Bohm scaling form internally consistent for FPP-baseline. "
    "Place 3 (Slendebroek regression) - synthetic Brown 2026 Reactor A gets 5 PASS / 0 FAIL / 2 N/A "
    "out of 7 realism_score checks; the 2 N/A are exactly topology-mismatched checks "
    "(n_e_greenwald needs Ip, tau_e_trio is FUSE-specific). "
    "Single sentence: Bohm/gyro-Bohm assumption is internally consistent for FPP-NT, lands within "
    "~1 order of magnitude of a back-of-envelope dipole benchmark, and the realism-checks framework "
    "naturally produces N/A on topology-specific checks when applied to a synthetic dipole. "
    "This is the cross-machine regression signal, not validation. "
    "Embedded in scripts/diagnostic_factors.py as kalpha_from_tau_e / kalpha_both_regimes / "
    "h98_to_kalpha_crosscheck / build_synthetic_dipole_json / dipole_residual_after_realism_score. "
    "CLI flags: --kalpha-bohm, --kalpha-both, --kalpha-vs-dipole, --dipole-residual. "
    "Tests T13/T14/T15 in tests/test_diagnostic_factors.py.",
    source="cycle6-shipped", importance=0.80,
)

mn_remember(
    "[cycle-6 hard caveat 2026-08-25] All three places are bounded by the "
    "structural validation limitation: FPP-class rho* (0.004) is 3x below the DIII-D "
    "calibration regime (0.005-0.015) per Marinoni 2026. The Bohm/gyro-Bohm scaling is "
    "internally consistent for FPP-NT inputs (k_3/k_2 = rho* to 1e-12) but the ABSOLUTE "
    "k_alpha value has 30%+ intrinsic uncertainty that no simulation can fix without "
    "FPP-class experimental data. Both FPP-NT and dipole fall outside the calibration regime; "
    "the dipole paper itself flags this in section 3.1. The cycle-6 numbers are a "
    "cross-machine sanity-check signal, not validation.",
    source="cycle6-shipped", importance=0.85,
)

mn_remember(
    "[cycle-6 honest non-result 2026-08-25] Dipole benchmarks in "
    "DIPOLE_DEMO_K_ALPHA_2_ESTIMATES are PRIVATE estimates, NOT from the Brown 2026 paper. "
    "The paper does not publish Psi_0 profiles, so its k_alpha is not a published number. "
    "Any reader with different assumption should plug their own values into the constant. "
    "The cross-check framework ships regardless of absolute numbers; what the test "
    "verifies is the FRAMEWORK + CONSISTENCY CHECK, not absolute k_alpha values.",
    source="cycle6-shipped", importance=0.70,
)

mn_remember(
    "[cycle-6 next steps 2026-08-25] What cycle-6 does NOT change: "
    "(a) The FPP-NT H98 prediction is still bounded by 30% intrinsic uncertainty from "
    "structural validation limitation; cycle-6 does not close that gap. "
    "(b) The 5 SOL-coupling spike triggers from the Decision criterion table remain un-fired. "
    "(c) The 8-item realism-track KNOWN limitations backlog in REALISM.md is unchanged; "
    "cycle-6 closes one of them in spirit (the dipole cross-machine item, NOT yet a numbered item). "
    "(d) No FUSE engine runs were re-done; cycle-6 is post-processor only. "
    "Output artifacts: outputs/CYCLE-6-WRITEUP.md (writeup with tables), updated skill, "
    "updated Mnemosyne (cycle-6 verdicts). "
    "If user wants to extend cycle-6, the natural follow-ons are: "
    "(i) cross-machine run on the v150_3d_r2 sweep outputs (27 cells), "
    "(ii) synthetic SPARC/ARC JSON for cycle-3 cross-machine table extension, "
    "(iii) TGLF-grade transport import to actually close the rho* gap.",
    source="cycle6-shipped", importance=0.60,
)

print("all 4 cycle-6 verdict memories saved")
