# Upstream issue: FPP build — PT boundary outline

**Repo:** internal FPP build (file against the FPP maintainer / IMAS FPP build pipeline)

**Title:** Populate `equilibrium.time_slice[].boundary.outline.{r,z}` for positive-triangularity equilibria

**Labels:** `bug`, `equilibrium`, `FPP`, `PT`, `boundary-outline`

**Severity:** High — produces 4.4e9 MW/m² garbage in downstream divertor heat-flux calculations, blocks any positive-triangularity study.

---

## Problem

The FPP build does not populate `equilibrium.time_slice[].boundary.outline.{r,z}` for positive-triangularity (PT) equilibria (`δ > 0`). Downstream actors (e.g. `ActorDivertors`) that consume `boundary.outline.r`, `boundary.outline.z`, `boundary.geometric_axis.r`, `boundary.minor_radius` then fail or produce garbage.

**Symptoms (verified 2026-06-16, FPP build, delta=+0.3, B0=4.7T, Ip=8.0MA, Paux=90MW):**

| Field | Value |
|---|---|
| `bnd_diag.R_geo` | 4.9016 m (valid) |
| `bnd_diag.a_minor` | NaN |
| `bnd_diag.R_top` | NaN |
| `bnd_diag.R_bottom` | NaN |
| `bnd_diag.delta_upper_miller` | NaN |
| `bnd_diag.diag_status` | `"boundary_unavailable"` |
| FUSE `q_poloidal_omp` | 385e6 MW/m² (garbage — should be 10-50) |
| FUSE `q_perp_peak` | 4.4e9 MW/m² (garbage) |

**Workaround in FUSE engine (v6d.1+, 2026-06-16):** the `ActorDivertors` post-processing reads `q_perp_peak` and overrides with `NaN` if it exceeds 1e4 MW/m², setting `divertor_status='boundary_unavailable'`. This prevents publishing garbage in the report, but it also means no PT divertor results are available.

**Why this matters:** the Inverted-D (NT, δ<0) is the focus of our current study, but PT is the conventional configuration and any side-by-side comparison needs PT divertor results too.

---

## Triage (30-60 min)

Re-run the failing PT case with verbose printing of boundary fields immediately after FPP build and before any downstream consumer uses them:

```bash
julia> using FUSE, IMAS
julia> ini, act = FUSE.case_parameters(:FPP)
julia> ini.equilibrium.δ = +0.3
julia> dd = FUSE.init(ini, act)
julia> bnd = dd.equilibrium.time_slice[1].boundary
julia> @show bnd.outline.r bnd.outline.z bnd.minor_radius bnd.geometric_axis.r bnd.triangularity
```

Expected: `outline.r` and `outline.z` are empty arrays or NaN. The FPP build populates these for NT (verified) but not PT.

Grep the FPP build code to find where outline should be set:

```bash
grep -Rni "boundary.outline" .
grep -Rni "time_slice" .
grep -Rni "outline" FPP*
```

---

## Likely causes

1. **PT path selection for outline indices picks the wrong index** for positive triangularity. The Miller-equilibrium fit may index into the wrong array slice for the upper vs lower triangularity.
2. **A conditional populates outline only for NT or uses `r_max`** which is missing for PT. The FPP build may have an `if delta < 0` branch that skips the outline population for PT.
3. **Coordinate-transform bug for upper/lower triangularity.** The PT-equilibrium fit may have a sign-flip somewhere in the Z-coordinate transform.

---

## Proposed fix (1-4 hours, depending on cause)

### Option A: ensure outline is always populated (preferred)

Find the outline-population code in the FPP build and remove the `delta < 0` (or equivalent) guard. The outline should be populated for all δ in `[-0.5, +0.5]` (or whatever the FPP-supported range is).

```julia
# In FPP build, find:
if ini.equilibrium.δ < 0
    populate_outline!(eqt, ...)  # only does it for NT
end
# Replace with:
populate_outline!(eqt, ...)  # always, for any δ
```

### Option B: populate a fail-safe fallback (if outline genuinely can't be computed for PT)

If the underlying Miller fit genuinely can't produce an outline for PT (e.g. some constraint), populate `bnd_diag.fail_safe` with a conservative fallback:

```julia
# If outline not available, compute R_omp from R0 + a_minor (which IS available)
bnd_diag["R_omp_fallback"] = bnd.geometric_axis.r + bnd.minor_radius
bnd_diag["R_omp_fallback_source"] = "R0 + a_minor (no outline available)"
```

This is less accurate than a real outline but at least gives the divertor actor something to work with.

### Tests

Add a unit test in the FPP build to assert `outline` is present for a small set of PT examples:

```julia
@testset "FPP PT boundary outline" begin
    for δ in (-0.4, -0.1, 0.0, +0.1, +0.3)
        ini.equilibrium.δ = δ
        dd = FUSE.init(ini, act)
        bnd = dd.equilibrium.time_slice[1].boundary
        @test !isempty(bnd.outline.r) "outline.r empty for δ=$δ"
        @test !isempty(bnd.outline.z) "outline.z empty for δ=$δ"
        @test !isnan(bnd.minor_radius) "minor_radius NaN for δ=$δ"
    end
end
```

---

## Verification (FUSE side, after fix lands)

Re-run FPP at delta=+0.3 and check:

- `bnd_diag.diag_status == 'ok'` (currently `'boundary_unavailable'`)
- `bnd_diag.R_geo, a_minor, R_top, R_bottom` all finite and > 0
- Re-run the FUSE engine on the resulting `dd` and check:
  - `q_perp_peak_MWm2` is finite and < 1e3 (currently NaN due to PT-GUARD; should be 10-50)
  - `q_poloidal_omp` is finite and < 1e3
  - `pt_guard_triggered == false` (currently true)

---

## Effort estimate

- Triage: 30-60 min
- Fix + validation: 1-4 hours (depending on cause)
- **Total: 1-4 hours** (matches the estimate in `consider-1.docx`)
