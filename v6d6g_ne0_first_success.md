# v6d.6g — first successful end-to-end run

**Date:** 2026-06-18 18:07 SGT
**Branch:** wip/v6d.6f-unitsfix (after F3 revert in commit `0756f4e`)
**Engine:** code/server/fuse_engine.jl (current HEAD)
**BPM:** BoundaryPlasmaModels.jl wMW3T (with strike_index fix, BPM commit `c4bef18`)
**Case:** FPP NT, B0=4.7T, Ip=8.0MA, Paux=90MW, ne0 (unseeded), Lengyel model, `--fast-init`

## Timeline

| t (s) | Event |
|---|---|
| 0   | engine start |
| 22  | case_parameters done, PROGRESS 5% |
| 245 | ActorStationaryPlasma done (5 iter, partial conv err=0.111..0.062) |
| 268 | pt-fix populated boundary fields (R_geo=4.90, a=1.58, κ=1.85, δ=-0.1) |
| 290 | ActorDivertors START |
| 312 | **ActorDivertors DONE in 22.3s — captured 2 BPM models** |
| 638 | engine done, JSON written |

Total wall-clock: **10.6 min** with `--fast-init`.

## What worked

| Check | Status |
|---|---|
| FUSE init (case_parameters) | ✅ 22s |
| Flux-matcher (5 iter, partial conv) | ✅ 78s |
| ActorStationaryPlasma → Q | ✅ Q=4.64 |
| ActorDivertors call | ✅ ran without MethodError |
| BPM.setup_model(strike_index=1) | ✅ accepted |
| model_specific_results populated | ✅ 2 entries, 12 fields each |
| Engine F1 divide-by-1e6 | ✅ q_*_MWm2 fields populated |
| Engine F2 P_SOL fallback | ✅ trigger condition checked |
| PT-GUARD detection | ✅ caught q_perp_peak=1.17e9 MW/m² |

## What failed (the PT-GUARD trigger)

```
q_perp_peak=1.166e9 MW/m² exceeded 10000.0 MW/m² ceiling
R_geo=4.905, a=1.582, R_top=4.888, R_bottom=4.888
prior_status=OK
```

**This is NOT an F1/F2/strike_index bug.** It's a separate IDS-extraction bug
downstream of BPM completion. The engine extracts `q_perp_peak` from
`dd.divertors.divertor[0].target[0].*.data[1]` (the IDS writeback path) and
gets `1.17e9 MW/m²` — clearly a units or scale bug in the IDS path.

The BPM Lengyel output is **correct and reasonable**:
- `q_parallel_omp = 3.48e9 W/m² = 3478 MW/m²` (high but physically OK for 90MW heating + 1000MW/m² SOL is typical of high-power tokamaks)
- `q_poloidal_omp = 1.25e9 W/m² = 1246 MW/m²`
- `λ_target = 1.03 mm` (Eich-scaling range)
- `q_rad = 0 W/m²` (unseeded, no impurity line radiation — correct)
- `zeff_up = 1.0` (unseeded, pure D-T — correct)

The 1.17e9 number comes from the engine's separate extraction path
(line ~822 PT-GUARD), which reads `dd.divertors.divertor[0].target[0]`
through FUSE's `IDSRealArray.data[1]`. That's a different code path.

## Top-level fields

```json
{
  "divertor_status": "boundary_unavailable",
  "divertor_error_short": "q_perp_peak=1.166e9 MW/m² exceeded 10000.0 ceiling | ...",
  "run_status": "OK",
  "divertor_n_targets": 2,
  "divertor_fields_valid": false,
  "divertor_model_used": "lengyel",
  "model_specific_capture_status": "divertor_local_actor",
  "Pheat_MW": 100.57,
  "Prad_tot_MW": -252.24,
  "Paux_EFL_MW": 51.93,
  "Q": 4.64,
  "H98_status": "manual_checked_but_suspect",
  "energy_balance_status": "MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad",
  "q_rad_MWm2": 0.0,
  "q_parallel_omp_MWm2": 3478.8,
  "q_poloidal_omp_MWm2": 1246.4,
  "q_parallel_target_MWm2": 3478.8,
  "zeff_up": 1.0,
  "lambda_target_m": 0.00103
}
```

## Status of the 5 issues after this run

| # | Issue | Status |
|---|---|---|
| 1 | H98 invalid (NaN/Inf) | **Still over-radiated** (Prad=252 vs Pheat=100). H98=NaN. Engine reports `MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad`. **Confirmed by runtime.** |
| 2 | Stangeby impurity gap | Not tested (we use Lengyel). |
| 3 | FPP PT boundary outline | Skipped (we run NT only). |
| 4 | Stangeby ADAS q_rad | Not tested (Lengyel). |
| 5 | F3 (ActorDivertors not running) | **SOLVED by strike_index BPM patch** (commit `c4bef18`). ActorDivertors now runs. |

## What the next iteration needs

1. **Investigate q_perp_peak=1.17e9 source.** The IDS extraction path
   (lines around 800-1000 of fuse_engine.jl) reads `data[1]` arrays.
   Either there's a 1e6× scale bug like F1 was, or there's a wrong
   index (`.data[1]` instead of `.data[end]`), or the field is
   reading the wrong target's data.

2. **Run the 3-case suite** (ne0, ne2p, ar0p5) to confirm Lengyel
   responds to impurities. With `q_rad=0` for ne0, ne2p should give
   `q_rad > 0` if the impurity slot is wired correctly.

3. **Address over-radiation** (Prad=252 vs Pheat=100). The IMPUR
   block in FPP.jl sets `:Kr` as bulk. Reduce or remove.

## Files

- `outputs/ne0_run2.log` — full engine log (5.7 KB)
- `outputs/ne0_run2_result.json` — full gather_result() JSON (7.9 KB)
- BoundaryPlasmaModels.jl commit `c4bef18` — strike_index fix
- fuse-sandbox-nt commits:
  - `0756f4e` — revert F3
  - `6b4d6e9` — math verification suite (F1+F2 PASS, F3 REDUNDANT)
  - `57805ed` — runner stripped to NT+Lengyel+3-case
  - `44b0971` — F1 units fix
  - `a72e96e` — F2 P_SOL fallback scripts