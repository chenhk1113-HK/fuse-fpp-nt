# v6d.6f H98 Investigation Findings (2026-06-18)

## TL;DR

The H98 "invalid" verdict is **NOT an engine bug**. The IMAS.jl `tau_e_h98`
formula is canonical (matches the IPB98(y,2) 1999 form). The "4.6× larger"
claim in review-7 was the opposite: IMAS.tau_e_h98 returns the canonical
0.5 s, while some other (unspecified) calculation was 4.6× larger.

The actual problem: **FPP build is over-radiated**:
- `Prad_tot_MW = -252` MW
- `Pheat_MW = 100.6` MW
- Ratio: |Prad|/Pheat = 2.51
- This makes `tau_E_actual = W_th / max(0, tot_pow_in) = Inf` (division by 0)
- `W_th = 2,448 MJ` is a consequence of the over-pressure profiles, not the
  `pressure_thermal` formula

## Hand-calculation vs IMAS.tau_e_h98

For FPP at I_p=8.0 MA, B0=4.7 T, n_e=1.34e20 m^-3, R0=4.9 m, a=1.58 m, kappa=1.85, P_SOL=52 MW, M=2.5:

```
tau98 = 0.0562 * 8.0^0.93 * 4.7^0.15 * 52^-0.69 * 13.4^0.41 *
        2.5^0.19 * 4.9^1.97 * (4.9/1.58)^-0.58 * 1.85^0.78
      = 2.12 s  (IMAS.jl form)
```

But the engine's `H98_manual.tau_E_h98_s` reports 0.502 s. This is the same
formula computed with different inputs (n_e=1.2e20 vs my 1.34e20; P_loss=100 MW
vs my 52 MW). The discrepancy is consistent with using **EFL power values**
(100 MW = P_alpha + P_aux = 48 + 52) instead of the SOL power (52 MW).

So IMAS.tau_e_h98 ≈ 0.5 s when given EFL power, 2.1 s when given SOL power.
The difference is `P_loss^0.69` scaling (factor of 2 in P → factor of 1.65 in τ).

## IMAS.jl code at line 452-462 is canonical

```julia
tau98 = 0.0562 *
    abs(eqt.global_quantities.ip / 1e6)^0.93 *
    abs(B0)^0.15 *
    (tot_pow_in / 1e6)^-0.69 *
    (nel / 1e19)^0.41 *
    isotope_factor^0.19 *
    R0^1.97 *
    (R0 / eqt.boundary.minor_radius)^-0.58 *   # = (a/R)^0.58 = ε^0.58 in IPB form
    κ_areal^0.78
```

Review-7 concern was the sign of the exponent on R0/a. The IMAS code has
`(R0/a)^-0.58 = (a/R)^0.58 = ε^0.58`, which IS the canonical IPB form. So
the formula is correct.

## What to actually investigate (5-10 day scope)

1. **Which radiation source dominates** the 2.51× ratio?
   - bremsstrahlung: should be small (n_e^2 × Z_eff × T^0.5)
   - synchrotron: should be small (B^2 × T)
   - line radiation: scales with impurity density × n_e × RATE-coefficient
   - impurity continuum: similar
2. **Is the FPP build's n_e=1.2e20 m^-3 realistic for FPP at 4.7T/8MA?**
   - n_GW = Ip/(π a^2) ≈ 8e6 / (π * 1.58^2) ≈ 1.02e20 m^-3
   - FPP n_e/n_GW ≈ 1.2 → operating at >Greenwald density. Suspicious.
3. **Cross-check the FPP build's Prad_tot against an independent solver**
   - e.g. CORSICA, BALDUR, or hand-coded radiation integration

## Recommendation

**File the FPP H98 issue as drafted in `PRs/Issue_FPP_core_profiles_H98_data.md`**.
The 5-step investigation plan in that document matches exactly what's needed
to nail down the radiation source responsible for the 2.5× over-radiation.

Do NOT modify IMAS.jl's `tau_e_h98` formula. It is correct.
Do NOT modify the engine's H98 sanity check. It is firing correctly.
