# FPP-NT Paux Scan Report — v1.1.0-dev (v6d.6o-clirefactor)

**Run date:** 2026-06-19 SGT
**Engine:** v6d.6o-clirefactor (commit `b830761`)
**Reference paper:** Slendebroek et al. 2026, "Optimization of negative triangularity
  tokamak designs for fusion energy" (arXiv:2507.19668v2)
**Bundle:** v1.1.0-dev (this report)

## 1. Objective

Establish a Paux (auxiliary heating) operating curve for FPP-NT (B₀=4.7T, Ip=8.0MA,
δ=-0.1, κ=1.85, Ne bulk, Lengyel divertor) showing H98 confinement factor
recovery as a function of heating power. Identify the minimum Paux at which
H98 ≥ 1.25 (the inverted-D design target).

## 2. Scan design

| Parameter | Value |
|---|---|
| Paux values | 60, 73, 86, 100, 113, 127, 140, 153, 167, 180, 193, 200 MW (12 steps) |
| Machine | FPP |
| Ip | 8.0 MA |
| B₀ | 4.7 T |
| κ | 1.85 |
| δ | -0.1 (inverted-D / NT) |
| Bulk impurity | Ne (Kr is over-radiated for Te<25 keV) |
| Divertor model | lengyel |
| Heat spread | 0.05 |
| NT H98 target | 1.25 |
| NT H98 enabled | 1 |
| Fast init | 0 (full actor chain) |

Total expected wall: ~2.5 hours (12 runs × ~12 min each).

## 3. Results (TBD — fill after scan completes)

### 3.1 H98 vs Paux

| Paux (MW) | H98 | Q | W_th (MJ) | f_GW | q_perp (MW/m²) | P/R0 (MW/m) | div_status | run_status |
|---|---:|---:|---:|---:|---:|---:|---|---|
| _TBD_ | | | | | | | | |

### 3.2 Key findings (TBD)

- **H98 = 1.25 operating point:** _TBD_ (expected Paux ~100-130 MW)
- **q_perp at H98=1.25:** _TBD_ MW/m² (Slendebroek limit: 1342 MW/m²)
- **Q at H98=1.25:** _TBD_
- **P/R0 at H98=1.25:** _TBD_ MW/m (Slendebroek engineering limit: 15 MW/m)

## 4. Plots

See `outputs/paux_scan/`:
- `h98_vs_paux.png` — H98 vs Paux with target line
- `q_perp_vs_paux.png` — heat flux vs Paux
- `paux_scan_summary.png` — 4-panel summary

## 5. Regression test

`tests/test_paux_scan_regression.py` verifies:
- All 12 result files exist
- H98 generally increases with Paux (≤1 noise violation allowed)
- q_perp < 1e4 MW/m² (engineering limit)
- All H98 finite
- All P/R0 finite
- max H98 ≥ 1.0 (sanity)
- Paux range spans 60-200 MW

## 6. Physics discussion (TBD)

The FPP-NT machine has a baseline H98 of 1.049 (v6d.6j result at Paux=90MW,
no NT boost). The H98 deficit vs the 1.25 target reflects the well-known NT
confinement penalty — NT plasmas have ~10-20% lower H98 than PT at the same
engineering parameters, due to the absence of a H-mode pedestal and the
higher turbulent transport in the unfavorable curvature region.

The Paux scan answers: at what Paux does the FPP-NT recover to H98=1.25? This
is the operating point that the Slendebroek 2026 paper recommends for an
FPP-scale NT reactor, since H98=1.25 is the boundary at which Q crosses 5
(beyond the ITER Q=10 baseline, the P/R0 limit is what gates the design).

## 7. Files

- `outputs/paux_scan/paux_NNMW/ne0_v6d6o_clirefactor_result.json` — raw results
- `outputs/paux_scan/stangeby_comparison_table.json` — post-Stangeby comparison
- `outputs/paux_scan/h98_vs_paux.png` — plot
- `outputs/paux_scan/paux_scan_summary.png` — 4-panel summary
- `tests/test_paux_scan_regression.py` — regression test

## 8. Reproduction

```bash
# Run the scan
wsl -e bash -lc "bash /home/lamkuenai/run_paux_scan.sh"

# Plot results
python scripts/plot_paux_scan.py outputs/paux_scan/

# Run regression test
python tests/test_paux_scan_regression.py outputs/paux_scan/

# Apply Stangeby correction (Phase 3)
python scripts/apply_stangeby_to_scan.py outputs/paux_scan/
```
