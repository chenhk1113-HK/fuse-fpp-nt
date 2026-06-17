"""v2 patches (refactor in light of external review).

This file documents the differences between v1 and v2 of the FUSE sandbox
negative-triangularity integration. It does NOT auto-apply anything; the
notebook and server are the source of truth. The purpose is to make the
v1 -> v2 changes auditable and reproducible.

The v2 changes are not simple search-and-replace patches (the v1 patches
were). They involve:

  1. Status tracking: a global `initial_run_status` ("OK" / "FAILED") set
     by the run blocks, read by the caption block. Drives the run_mode
     flag ("FULL_ACTOR_CONVERGED" / "PARTIAL_ACTOR_STATE" / "UNKNOWN").

  2. Source-tagged Pfus / Paux / delta: every value paired with a
     `_source` string the UI displays. Replaces the v1 silent fallbacks
     (which mixed `dd.bop.pfusion` with `core_sources_thermal` and
     with `EC power_launched`).

  3. Q is gated on q_valid, which requires:
       run_mode == "FULL_ACTOR_CONVERGED"
       pfus_source == "thermal_power"
       paux_source == "core_sources_thermal"
       delta_source == "boundary"
     If any one fails, Q is shown as "?" with the specific reason(s)
     listed. No more "Q = 3.83" on a partial-state run.

  4. q95_target is now applied in BOTH the initial run and the apply
     block (was a known v1 bug, see fuse_sandbox_patched_20260613.jl
     line 267's own "known sandbox bug" note).

  5. H98 assumption is UI-driven:
       nt_h98 slider       (default 1.25, range 0.5-2.0)
       nt_h98_enabled checkbox (default true)
     Replaces v1's hardcoded `if delta < 0 then H98=1.25`. The user
     can now see and dial the assumption.

  6. Miller-convention annotation added to the cross-section caption
     so the negative-delta geometry is self-documenting (negative
     delta = inboard triangular points = Inverted-D under Miller).

  7. Mirror of (1)-(6) added to fuse_engine.jl and fuse_server.py so
     the web frontend and the Pluto notebook produce consistent
     status-aware output. The web form now exposes nt_h98 and
     nt_h98_enabled; the result panel shows source tags and a
     Status stat box.

Files modified (relative to v1 archive dated 2026-06-13):
  - code/sandbox/fuse_sandbox_patched_20260613_v2.jl   (NEW — was v1)
  - code/server/fuse_engine.jl                          (rewritten)
  - code/server/fuse_server.py                          (extended)

What v1 patches became (v1 -> v2 mapping):
  patch_slider.py          (kept; no change)
  patch_caption.py         (kept for reference; v2 subsumes)
  patch_delta_fallback.py  (kept for reference; v2 subsumes)
  patch_resilience.py      (kept for reference; v2 subsumes)
  patch_apply.py           (kept; v2 adds the q95 and status lines
                            around the original apply logic)

The v1 patches as standalone files are still useful as a minimal
"what changed" diff. The v2 notebook is the canonical implementation.

To re-derive v2 from v1 (manual steps, since v2 is not a single
search-and-replace):

  1. Copy v1 notebook to v2 path.
  2. In the run block, wrap ActorStationaryPlasma in try/catch and
     set initial_run_status to "OK" or "FAILED".
  3. Add the apply-q95 line in BOTH the initial run and the apply
     block.
  4. Add nt_h98 and nt_h98_enabled sliders/checkbox below the
     existing slider block.
  5. Replace the H98 hardcode in the apply block with the
     UI-driven version (delta<0 && nt_h98_enabled).
  6. Replace the caption block (results section) with the v2
     source-tagged version.
  7. Add the Miller-convention annotation to the cross-section
     md cell.
  8. Mirror 1-7 in fuse_engine.jl and fuse_server.py.

Verification: visual inspection of the diff (this file) plus the
"occurrences" check that each new token is present.
"""
print("v2-patches: documentation file. No code changes.")
