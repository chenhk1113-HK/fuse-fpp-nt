"""One-shot Mnemosyne update with Brown 2026 dipole design-point table.

Run from the project root via:
    python scripts/_mnemosyne_update.py

Not part of the recurring realism test suite — this is the
"save dipole paper to long-term memory" task from the 3-place plan.
"""
from mnemosyne import remember as mn_remember

mn_remember(
    "[arxiv 2602.20564v1 read 2026-08-25] Brown et al. (OpenStar, Fusion Eng Design) "
    "'Deuterium-Tritium Levitated Dipole Fusion Power Plants'. Two FOAK DT levitated "
    "dipole reactor designs. See ~/.hermes/skills/research/v6d7-core-transport-spike/SKILL.md "
    "section 'External-reference cross-checks' item 1 for full elaboration.",
    source="arxiv-read", importance=0.55,
)

mn_remember(
    "[arxiv 2602.20564v1 design-point table 2026-08-25] Dipole Reactor A: "
    "P_fus=667 MW, P_aux=44.5 MW, P_net=208 MW, Q_sci=15 (paper target). "
    "Geometry: R_cm=7.1 m (levitated REBCO core magnet), R_fw=20.6 m (first wall), "
    "R_ch=25.9 m (outer chamber). Areas: A_cm=320 m2, A_fw=4020 m2. "
    "Duty cycle f_d=90.1%, plant availability 96% (from sacrificial-REBCO 1-year core-magnet swap). "
    "Wall loading: avg P_fus/A_fw = 0.166 MW/m2 (uniform, dipole signature). "
    "FPP-NT comparison: v1.4.0 winner q_parallel_omp_peak approx 3478 MW/m2 -> "
    "dipole/FPP-NT ratio approx 4.8e-5. Embedded in scripts/diagnostic_factors.py "
    "DIPOLE_REACTORS list (cycle-5 add). "
    "Sanity check: P_fus/P_aux = 14.99 approx published Q_sci=15 within 0.1% "
    "(verified by test_dipole_q_sci_consistency).",
    source="arxiv-read", importance=0.65,
)

mn_remember(
    "[arxiv 2602.20564v1 design-point table 2026-08-25] Dipole Reactor B: "
    "P_aux=15.8 MW, P_net=74.5 MW. Geometry: R_cm=6.1 m, R_fw=16.9 m, R_ch=21.8 m. "
    "Areas: A_cm=221 m2, A_fw=2720 m2. Duty cycle f_d=90.2%. "
    "Note: paper does NOT publish Q_sci or P_fus for Reactor B (derivable from "
    "Eq.19/20 + Table 2 but out of scope). Embedded in scripts/diagnostic_factors.py "
    "DIPOLE_REACTORS as second row; Q_sci_derived and Q_sci_published both None by design.",
    source="arxiv-read", importance=0.55,
)

mn_remember(
    "[arxiv 2602.20564v1 physics assumption 2026-08-25] Paper assumes Bohm-like (alpha=2) "
    "tau_e scaling per Eq.7: tau_e = k_alpha / <Omega_i rho*^alpha>_mid. Explicitly states "
    "that attempting to scale tau_e from existing levitated dipoles would be counterproductive "
    "because the large difference in device scale required for a reactor will lead to "
    "unacceptable errors (paper section 2.1.5). Implication: dipole k_alpha is NOT a "
    "validation channel for FPP-NT - both codes use Bohm assumption, so it cancels in "
    "relative comparison, leaving the absolute-scale gap (which neither paper nor FUSE "
    "can close without FPP-class data). Q_sci=15 is an ENGINEERING CONSTRAINT, not a "
    "derived number from k_alpha.",
    source="arxiv-read", importance=0.70,
)

print("all 4 Brown 2026 dipole memories saved")
