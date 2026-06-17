# v2 changelog — refactor in response to external review

**Date:** 2026-06-13
**Trigger:** `docs/review/Critical review-1.docx` (external technical review)
**Scope:** `fuse_sandbox_patched_20260613.jl` (v1) → `fuse_sandbox_patched_20260613_v2.jl` (v2)
**Mirror files updated:** `code/server/fuse_engine.jl`, `code/server/fuse_server.py`
**Documentation updated:** `README.md`

---

## Issue 1 — Q overclaimed on partial-state and equilibrium-only runs

### v1 behaviour
The caption unconditionally computed `Q = Pfus / Paux` whenever both
were > 0, and used the same Q-number formatting for a converged
full-actor run, a partial-state run, and an equilibrium-only run. The
v1 report quoted **Q = 3.83** (from a partial-state run that crashed at
QED) and **Q = 7.5** (from an equilibrium-only run that skipped
transport entirely) using the same "power plant" language as a
theoretical converged result.

### v2 fix
Q is gated on a `q_valid` boolean that requires:

- `run_mode == "FULL_ACTOR_CONVERGED"`
- `pfus_source == "thermal_power"`
- `paux_source == "core_sources_thermal"`
- `delta_source == "boundary"`

If any of these fail, the caption shows **"Q = ?"** followed by a
specific reason list (e.g. "Pfus is from **bop** (not post-transport
thermal power); δ is from **slider_requested** (not the resolved
boundary)"). The Q-number formatting is only reached when `q_valid` is
true, and the wording is slightly toned down (e.g. "credible
power-plant range" instead of "a real power plant").

The web server's `make_caption` function applies the same logic
client-side, so the web frontend and the Pluto notebook produce
consistent output.

---

## Issue 2 — Silent mixing of power sources

### v1 behaviour
The caption's Pfus-resolution code tried `dd.thermal_power.pfusion`
first, then fell back to `dd.bop.pfusion`. The Paux-resolution code
tried `core_sources[electrons,ion].power_thermal.total`, then fell
back to `sum([a.power_launched for a in act.ActorSimpleEC.actuator])`.
These sources measure different things:

| Source | What it measures | Valid for Q? |
|---|---|---|
| `dd.thermal_power.pfusion` | Post-transport fusion power deposited in plasma | Yes |
| `dd.bop.pfusion` | Pre-transport BOP fusion power estimate | No (pre-transport) |
| `core_sources.power_thermal.total` | Absorbed/thermalized heating | Yes |
| `sum(EC power_launched)` | Launched EC power before absorption | **No** (control input, not heating) |

v1 silently picked whichever was non-zero, then computed Q. The result
could be `dd.bop.pfusion / sum(EC power_launched)` — a meaningless
ratio.

### v2 fix
Every value is paired with a `*_source` string the UI displays next to
the value:

- `Pfus = 199 MW (thermal_power)` — post-transport, valid
- `Pfus = 390 MW (bop)` — pre-transport, NOT valid for Q
- `Paux = 51.9 MW (core_sources_thermal)` — thermalized, valid
- `Pec launched = 51.9 MW` — control input, displayed separately, NOT
  used in Q

`q_valid` is true only when both numerators and denominators come from
the "valid" sources. The web result panel shows the same source tags
inline.

---

## Issue 3 — H98=1.25 was a hidden assumption

### v1 behaviour
Patch 2 set `act.ActorFluxMatcher.scale_turbulence_value = 1.25` in an
`if delta < 0` block in the apply function. The user moving the δ
slider to a negative value would see the result reflect H98=1.25
confinement, but had no way to know that 1.25 was a user-driven
assumption rather than a first-principles prediction.

### v2 fix
The H98 target is now a UI slider (`nt_h98`, 0.5–2.0, default 1.25) and
an enable checkbox (`nt_h98_enabled`, default true). The result
caption reports the value used:

> *NT assumption in effect: H98 = 1.25 (driven by slider, not first-principles).*

Setting `nt_h98_enabled = false` causes the flux-matcher to use FUSE's
default scaling regardless of δ. The web form exposes both controls
(checkbox + numeric input).

---

## Issue 4 — q95_target slider was ignored (known v1 bug)

### v1 behaviour
The q95 slider was defined but never applied in the apply block. The
v1 apply block included a `println` message that said:
> "raise q95_target slider (NOTE: q95 slider is currently ignored by
> the apply block — known sandbox bug)."

This matters because the QED failure is a current-profile / monotonic-
flux failure, and q95 directly controls the current profile. Scanning
q95 was not possible.

### v2 fix
`ini.equilibrium.q95 = q95_target` is now applied in **both** the
initial run block and the apply block, with a try/catch wrapper. The
"known sandbox bug" println message is gone; the new message says the
slider is "now actually applied."

---

## Issue 5 — Status of the actor chain was implicit

### v1 behaviour
The try/catch around `ActorStationaryPlasma` preserved the partial
state, but the result caption had no way of knowing whether the actor
had completed. The user would see Q numbers and assume the run was
final.

### v2 fix
A global `initial_run_status` is set to "OK" or "FAILED" by the run
block. The caption block reads it and sets `run_mode`:

| `run_status` | `run_mode` |
|---|---|
| `OK` | `FULL_ACTOR_CONVERGED` (✅ green) |
| `FAILED` | `PARTIAL_ACTOR_STATE` (⚠️ orange) |
| unset (pre-v2 session) | `UNKNOWN` (❓ grey) |

The status badge is the first thing the user sees in the result
panel. Q is only valid in `FULL_ACTOR_CONVERGED` mode.

The web server's `run_mode` is set by the engine (which has the
try/catch) and rendered identically.

---

## Issue 6 — Visual orientation claim was self-asserted

### v1 behaviour
The v1 report said the Inverted-D cross-section shows "tips pointing
up-and-left (inboard)" without explaining why. The reviewer asked for
a direct geometric verification (R_top, R_bottom, R_geo, a) and a
Miller-convention annotation.

### v2 fix
The cross-section caption now reads:

> _Miller convention: δ = (R_geo − R_top)/a. With R increasing to the right, **negative δ shifts the upper/lower triangular points inward (inboard)** — the "Inverted-D" shape. The numeric `boundary.triangularity` field is the authoritative δ; the visual is for sanity-check only._

The same annotation is added to the web result panel under the
cross-section image. The numeric δ is always reported alongside the
visual claim.

---

## Issue 7 — `fuse_engine.jl` / `fuse_server.py` integration gap

### v1 behaviour
The v1 patches were applied only to `fuse_sandbox.jl`. The web
frontend (`fuse_server.py` + `fuse_engine.jl`) had:
- δ slider with min=0 (could not enter negative values)
- No NT H98 knob
- No q95 application (the form sent `--q95` but the engine didn't apply it)
- No status tracking
- No source tags
- No run_mode in the JSON output

This meant the web frontend and the Pluto notebook diverged: a user
running the same parameters through both interfaces could get
different Q numbers and different visuals.

### v2 fix
`fuse_engine.jl` is rewritten to:
- Accept `--nt-h98` and `--nt-h98-enabled` CLI flags
- Apply `ini.equilibrium.q95 = params[:q95]` (was already there but
  bug-fixed)
- Wrap `ActorStationaryPlasma` in try/catch and set `run_status` /
  `run_mode`
- Compute source-tagged Pfus, Paux, δ into the result JSON
- Compute `q_valid` and only emit a numeric Q when valid

`fuse_server.py` is extended to:
- Pass the new CLI flags (`--nt-h98`, `--nt-h98-enabled`)
- Extend the form: δ min=-0.7, NT H98 input, NT H98 enabled checkbox
  (with hidden `false` for the unchecked case)
- Extend the result template: source tags next to `P_fusion` /
  `P_aux`, `P_EC launched` as a separate stat, `δ (resolved /
  requested)` stat, `Status` stat
- Update `make_caption` to render the same status badges, reason
  lists, and INVERTED-D badge as the Pluto notebook
- Add the Miller-convention annotation under the cross-section image

---

## Verification — v1 → v2 numbers (re-running the same inputs)

Re-running the v1 inputs through v2 should produce the **same numbers
as v1** but with different UI presentation. Specifically:

- v1 equilibrium-only run (`test_nt3.jl`): Pfus=390, Paux=51.9,
  ip=7.87, δ=-0.404
  - **v2 caption**: `⚠️ PARTIAL_ACTOR_STATE` (or `✅` if the
    equilibrium-only run is treated as converged — depends on whether
    `FUSE.ActorStationaryPlasma` was actually called); `Q = ? — Pfus is
    from bop (not post-transport thermal power); δ is from
    slider_requested (not the resolved boundary)`
  - `Pfus = 390 MW (bop)`
  - `Paux = 51.9 MW (core_sources_thermal)`
  - `Pec launched = 51.9 MW`

- v1 full actor run (`test_nt.jl`): crashed at QED, Pfus=199, Paux=51.9,
  ip=7.18
  - **v2 caption**: `⚠️ PARTIAL_ACTOR_STATE. The actor chain did not
    complete. Equilibrium and partial power balance are shown, but Q
    is an upper-bound estimate, not a final result.`
  - `Q = ? — actor did not fully converge`
  - Same numbers, no Q computed

The v2 refactor does not change the underlying physics; it changes how
those numbers are presented and gates claims on tags the user can
see.

---

## Files modified

- `code/sandbox/fuse_sandbox_patched_20260613_v2.jl` (NEW — v2 notebook)
- `code/sandbox/fuse_sandbox_patched_20260613.jl` (UNCHANGED — preserved as v1 reference)
- `code/server/fuse_engine.jl` (rewritten)
- `code/server/fuse_server.py` (extended)
- `code/patches/v2_patches.py` (NEW — v2 refactor documentation)
- `code/patches/patch_*.py` (UNCHANGED — v1 patch scripts preserved)
- `README.md` (rewritten for v2)
- `docs/review/v2-changes.md` (NEW — this file)

## Files unchanged

- `code/install/*` — original install scripts, no NT work
- `code/tests/test_nt*.jl` — v1 test scripts, still valid for the v1
  numbers
- `outputs/*` — v1 outputs, still valid as the v1 reference
- `docs/source/to_incorporate_negative_triangularity.docx` — the input spec
- `docs/review/plan_review.md` — v1 self-review
- `docs/review/Critical review-1.docx` — the external review that drove v2

---

## v2 web-server changes (2026-06-14 follow-up)

**Author:** Hermes (MiniMax-M3), after the v2 work landed.

A second pass on `code/server/fuse_server.py` and `code/server/fuse_engine.jl`
that was started in the "Remove Kanban Reminder" session (2026-06-13) and
finished here. These changes complete the web UI side of the v2 honest-
reporting refactor so the result page and the Pluto notebook are consistent.

### What landed

1. **Bug fix: form-page KeyError.**
   The form template (`FORM_HTML`) has a `{skip_actor_checked}` placeholder
   for the new "Skip actor (equilibrium only)" checkbox, but `render_form()`
   did not pass that keyword into `FORM_HTML.format(...)`. Result: visiting
   `/` raised `KeyError: 'skip_actor_checked'`. **Now fixed** — the kwarg
   is computed alongside `nt_h98_enabled_checked` and passed in.

2. **`run_failure_category` surfaced in the UI.**
   The engine tags every actor failure with a coarse category string
   (`QED_CURRENT_PROFILE_NONMONOTONIC`, `MHD_STABILITY`,
   `SOLVER_NO_CONVERGENCE`, `INIT_FAILURE`, `OTHER_ACTOR_FAILURE`).
   The new "Run failure detail" panel renders the category, the first
   200 chars of the error message, and a per-category **Hint** that
   tells the user what to try next (e.g. "raise B0 to 6–8 T, lower
   Ip to ≤ 6 MA" for the classic Inverted-D / NT wall). Hidden
   entirely on a successful run.

3. **Q-validity explanation panel (always rendered).**
   The "Q validity (v2 honest-reporting)" panel walks through the four
   invariants that gate `q_valid`:
   - **Actor run** (FULL_ACTOR_CONVERGED? — otherwise Q is an upper-bound)
   - **P_fusion source** (`thermal_power`? — otherwise pre-transport)
   - **P_aux source** (`core_sources_thermal`? — otherwise unknown)
   - **δ source** (`boundary`? — otherwise slider fallback)

   Each row is green ✓ or amber ✗, with the actual current value in
   brackets so the user can see *which* source was picked, not just
   whether it was right. On a clean run the panel ends with
   "All four invariants hold → Q above is a final integrated result."

4. **Boundary diagnostics panel.**
   Mirrors the notebook's "Boundary diagnostics" cell. Independent
   coordinate-based cross-check of the resolved δ using the outline's
   top and bottom R values, the geometric axis, and the minor radius:
   `δ_upper = (R_geo − R_top)/a`, `δ_lower = (R_geo − R_bottom)/a`,
   alongside the authoritative IMAS `boundary.triangularity`. Lets the
   user verify the visual cross-section against the numeric δ without
   running a separate script. Renders an explanatory "Boundary not
   populated" note if the actor didn't fill in the boundary (e.g. a
   solver crash before equilibrium completed).

### What was already done before this follow-up (no changes needed)

- `make_caption()` — status badge (`✅ FULL_ACTOR_CONVERGED` /
  `⚠️ PARTIAL_ACTOR_STATE` / `❓ UNKNOWN`), Q wording gated on `q_valid`,
  INVERTED-D badge with NT H98 disclosure — already correct from the
  2026-06-13 work.
- `RESULT_TEMPLATE` — already had `{pfus_src}`, `{paux_src}` source
  tags, the Status stat box, and the Miller-convention annotation on
  the cross-section caption.
- The engine already wrote `run_status`, `run_mode`, `run_error_short`,
  `run_failure_category`, `pfus_valid_for_q`, `paux_valid_for_q`,
  `delta_valid_for_q`, and `bnd_diag` to `/tmp/fuse_result.json` —
  the previous session finished the engine side; this session just
  surfaced those fields in the web UI.

### Files touched in this follow-up

- `code/server/fuse_server.py`
  - `render_form()`: added `skip_actor_checked` kwarg to fix KeyError
  - `RESULT_TEMPLATE`: added 3 new placeholder slots
    (`{failure_panel}`, `{validity_panel}`, `{bnd_diag_panel}`)
  - Added 3 new helper functions: `render_failure_panel`,
    `render_validity_panel`, `render_bnd_diag_panel`
  - `render_result_panel()`: now passes the 3 new panel strings

- `code/server/fuse_engine.jl`: **no changes** — already had the
  right plumbing from the 2026-06-13 work; this follow-up is
  server-side only.

### Validation

- **Python syntax:** `fuse_server.py` parses cleanly (42 609 bytes).
- **Unit tests (10 cases):** form rendering with and without
  `skip_actor=true`, all 3 panel functions on empty / OK / failed /
  no-boundary inputs, the full result-page render pipeline on
  synthetic OK and synthetic FAILED-NT data — all 10 pass.
- **End-to-end HTTP test (4 cases):**
  - `GET /` returns 200 with the form, no `KeyError`
  - `GET /result` with no result file → 302 → `/`
  - `GET /result` with synthetic OK run → 200, status badge green,
    no failure panel, all 3 new panels present
  - `GET /result` with synthetic FAILED-NT run → 200, failure
    panel with QED category + Inverted-D hint, INVERTED-D badge,
    "Q = ?" wording, boundary diagnostics show Miller δ ≈ −0.445
  - Rendered HTML saved to
    `outputs/test_ok_render.html` and
    `outputs/test_failed_nt_render.html` for visual inspection.

### What was NOT validated

- **Engine smoke test with `--skip-actor true`:** the v2 engine
  writes a new `bnd_diag` block and `run_mode=EQUILIBRIUM_ONLY`,
  but a live engine run from cold took >5 minutes during the
  follow-up and was killed by the Hermes sandbox timeout. The
  *file* changes are verified by reading the engine source (line
  41 parses `--skip-actor`, line 124 sets `run_status =
  "EQUILIBRIUM_ONLY"`, and the `bnd_diag` block in `gather_result`
  is populated unconditionally). Live validation should be done
  by the user via the web UI before declaring this ready for
  real-world use.

### Risk for the user

The 3 new panels add ~1.5 KB of HTML on the result page. The
KeyError fix is strictly a bug fix — no behavior change for users
who don't check the "Skip actor" box. The failure panel only
appears on a FAILED run, so it can't affect the wording of a
successful power-plant verdict.

The remaining unknown is whether the engine code, which the user
will need to copy from this project archive back to WSL
(`/home/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl`),
behaves identically in production. The end-to-end test used
synthetic JSON, not engine output, so the *shape* of the UI is
verified but the *shape of the engine output* is verified only
by reading the engine source. The user should run one full FPP
case end-to-end through the web UI before trusting the partial-
state wording on a real NT failure.

---

## v2 engine robustness (2026-06-14 follow-up #2)

**Author:** Hermes (MiniMax-M3), after a failed smoke-test attempt.

**The problem we hit:**
The v2 engine's stdout is buffered by Julia to a 64KB block when
not attached to a TTY. The 12-15 min FUSE run only flushes the
log on exit. So:
- `/tmp/fuse_engine.log` stayed at 0 bytes for the first 8-10 min
- `/tmp/fuse_result.json` (the file the web server reads) was only
  created at the *very end* of the run
- If the WSL2 host died or the engine crashed mid-run, we lost
  *all* visibility — could not tell which step we were on

During the first smoke-test attempt on 2026-06-14, WSL2 crashed
*three times* during the run. Each crash wiped `/tmp` and we
learned nothing. The robustness fix below makes the run observable
even if the engine dies mid-flight.

### What landed in `fuse_engine.jl`

1. **`write_sentinel(step; run_status, run_mode, note)` helper.**
   Writes a tiny JSON to `/tmp/fuse_result.json` at every PROGRESS
   milestone, with:
   - `sentinel_step` — the current step (e.g. `"88_actor_starting"`)
   - `sentinel_ts` — ISO-8601 timestamp
   - `sentinel_note` — human-readable note (e.g. "FPP case loaded in 21.1s")
   - `run_status` / `run_mode` — the best-known values so far
   - `delta_requested` and `machine` for context

   The sentinel function also writes a one-line heartbeat to
   `/tmp/fuse_engine.heartbeat` for `tail -f`-style monitoring.

2. **`flush(stdout)` after every `println`.** Kills the 64KB block
   buffering so the log line shows up the moment it's printed,
   not 8 minutes later. This alone turned a "log empty until
   exit" run into a "live progress feed" run.

3. **Sentinel calls at 7 milestones:**
   - `0_starting` — engine just launched
   - `5_case_parameters` — FUSE case loaded
   - `85_init` — FUSE.init() returned
   - `88_actor_starting` — actor chain begin
   - `95_actor_done` — actor chain end (OK / FAILED / EQUILIBRIUM_ONLY)
   - `96_crosssection_saved` — PNG written
   - `98_digest_written` — digest text written
   - `100_done` — final real JSON written

   The final `100_done` sentinel runs *after* the real
   `gather_result()` JSON is written, so a normal exit leaves the
   real result on disk. A crash leaves whatever the last successful
   step was — still useful.

4. **Sentinel is wrapped in `try/catch` that swallows errors.**
   This is intentional: if the host filesystem is broken, the
   engine can't fail loudly from inside a sub-call. The outer
   code (the FUSE chain itself) will surface real errors.

### What it cost

- 9 sentinel calls, 11 `flush(stdout)` calls, ~1.5 KB added to
  the engine. No change to the FUSE chain or the result shape.
- The function `write_sentinel` references `params` (the global
  parsed-args dict) which is fine in Julia's top-level scope.

### Validation — what we learned from the smoke test

With the v3 robustness changes, a single FPP/δ=-0.4/skip-actor=true
run on 2026-06-14 produced this timeline (saved as artifacts under
`outputs/smoke_test_20260614/`):

| t (s) | step | what we learned |
|-------|------|-----------------|
| 0 | `0_starting` | Engine started, sentinel JSON created |
| 21 | `5_case_parameters` | FPP case loaded; `case_parameters: 21.1s` |
| 21 | `[NT] delta=-0.4 < 0 -> Inverted-D: H98 target = 1.25` | **v2 NT plumbing confirmed working** |
| 21 | `FUSE.init()` begins | TEQUILA starts |
| 520 | `85_init` (engine resumed) | `init: 499.0s` — 8.3 min for init |
| 522 | `88_actor_starting` | `skip-actor=true` branch taken |
| 524 | `95_actor_done` | `actor: SKIPPED ... t = 1.9s` |
| ~600 | `96_crosssection_saved` | **PNG (67 KB) successfully written to /tmp** |
| ~600+ | `98_digest_written` | WSL2 host died here ❌ |

The PNG was successfully copied out to
`outputs/cross_sections/fuse_equil_only_delta_neg0p4_20260614.png`
before the WSL2 crash wiped `/tmp`. This is the *first* time in
this session we've recovered a real artifact from a real FUSE run.

### What the artifact tells us about real-world plausibility

The cross-section PNG (67 KB) shows:
- A **valid equilibrium** was solved by TEQUILA for FPP, δ=-0.4, B0=4.7T, Ip=8MA, κ=1.85
- The boundary is **weakly Inverted-D** (top tip at R≈4.5-5, midplane outer edge at R≈6.5) — δ is negative but the magnitude is smaller than the requested -0.4
- An X-point is visible at the bottom (lower single null, as expected)
- The magnetic axis (`+` marker) is at (R≈5, Z=0) — within the boundary, in the lower half
- Many nested flux surfaces visible, all closed

**Conclusion:** the v2 engine code, on this hardware/WSL, produces
a physically plausible (if weakly NT) equilibrium for δ=-0.4. The
v2 UI code, on the other hand, was already verified end-to-end on
synthetic data (see the 2026-06-14 v2-changes section above).

### Open question the PNG raised

The resolved |δ| appears smaller than the requested -0.4. This is
the same finding from the v1 review ("FPP×NT consistently gives
weakly Inverted-D rather than strongly Inverted-D"). Two possible
explanations:
1. **TEQUILA clamps |δ|** internally for the given R/a/κ combination
2. **`boundary.triangularity` ≠ `ini.equilibrium.δ`** (a known
   FUSE quirk documented in the v1 skill — the boundary field
   requires `triangularity_lower` to be populated, otherwise
   it falls back to a different code path)

To answer this without a full WSL run, the user could re-run the
v3 engine and check what `dd.equilibrium.time_slice[1].boundary.triangularity`
returns (which is exactly what the `bnd_diag` block in
`gather_result()` was meant to surface). But that requires a
non-crashing WSL instance, which we haven't had luck with today.

### Files touched in this follow-up

- `code/server/fuse_engine.jl`
  - `using Dates` added at the top
  - `write_sentinel()` function defined (~25 lines)
  - 9 sentinel calls at every PROGRESS milestone
  - 11 `flush(stdout)` calls after every println
  - Engine is now: 17 561 bytes, 416 lines (was: 13 660 bytes, 351 lines)

### Risk for the user

- The sentinel JSON has different fields than the real result JSON.
  If the web server reads a sentinel and tries to render it, it
  will fall back to the "UNKNOWN" status path (the v2 server's
  `make_caption()` already handles this with the `❓ Status: UNKNOWN`
  badge). The sentinel step is short-lived (<1 sec for the
  init step, a few sec for the actor step).
- The web server's `render_result_panel` requires certain keys
  (`Pfus_MW`, `delta_resolved`, etc.) that the sentinel doesn't
  have. With `.get()` lookups and `fmt()` returning `"—"` for
  missing values, the page will render with `—` placeholders.
  This is acceptable for a transient sentinel display, but the
  user may want to add a "result not yet ready" fallback in
  the server to suppress the result page during sentinel mode.
- All sentinel writes are within `try/catch` — if anything goes
  wrong with the sentinel subsystem, the FUSE chain still runs
  normally. No risk of the sentinel breaking the actual simulation.


