# Disclaimer — AI-Assisted Provenance

**Date:** 2026-08-25
**Repository:** [`chenhk1113-HK/fuse-fpp-nt`](https://github.com/chenhk1113-HK/fuse-fpp-nt)

---

## Read this before citing, forking, or relying on this work

This repository was produced **out of personal curiosity** by an operator with no formal training in plasma physics, fusion engineering, or numerical simulation. **Every line of code, every comment, every value in every test, and every word in every doc in this repo was generated, reviewed, and iterated by AI systems**, not by a human domain expert.

This is unusual enough to be worth stating upfront.

## What "AI-assisted" means here in practice

Across the project's lifetime (June 2026 — August 2026), the following roles were filled by AI systems:

| Role | System | Scope |
|---|---|---|
| **Primary coder** | **Hermes Agent** running **MiniMax M3** (model version: MiniMax-M3, developed by MiniMax, see [model card](https://www.minimaxi.com)) | All Python post-processors (`scripts/realism_score.py`, `scripts/radiation_budget.py`, `scripts/diagnostic_factors.py`, `scripts/_common.py`, `scripts/_kalpha_prototype.py`, `scripts/_mnemosyne_update*.py`); all unit tests (`tests/test_*.py`); the regression-gate shell script (`scripts/run_all_realism_tests.sh`); all Markdown documentation; the cycle-by-cycle audit summaries; the Telegram-shipped review bundles; the reviewer-audit follow-ups. |
| **Code reviewers / critics** | Other AI systems (rotating, not consistently named in session) | The `fuse10.docx` post-ship audit (Tier-1/2/3/4 reviewer recommendations), the tier-ranked reviewer pattern that drove cycle-7 + cycle-8 work. |
| **Domain knowledge sources** | Web search, arXiv retrieval, Wikipedia, FUSE.jl upstream docs | The reference physics papers (Marinoni 2021 + 2026, ITER 1999 physics basis, Brown et al. 2026 levitated-dipole, Alb 2010 synchrotron) were retrieved and digested by the AI, not provided by the operator. |
| **Operator (human)** | **K Lam** | Stated the goal (build a FPP-NT realism-iteration sandbox), asked for cycle-6 ship, asked for cycle-7 addendum, asked for cycle-8 push, asked for the GitHub push, deleted artifacts. Did not write or review any code, doc, or test. Did not verify any physics claim against the literature. |

The operator is **not a co-author of the physics work** in any meaningful sense. The operator is the **principal of the project** in the sense of having decided to do it, but the **technical content was generated entirely by AI**.

## What this means for downstream readers

1. **No claim of expert authorship.** Every physics justification in this repo — Bohm vs gyro-Bohm scaling, the ρ* structural-validation limitation, the 30% absolute k_α uncertainty, the dipole cross-pollination sanity checks — comes from the AI's interpretation of upstream references, not from a human physicist's independent analysis. **Independent verification by a qualified reviewer is required before any of this is cited in a paper, a design document, or any context where physics correctness matters.**

2. **No warranty of correctness.** The code may have bugs. The tests may have bugs. The numbers may be wrong by orders of magnitude in ways the tests don't catch (the FUSE-side numerics, the L-line interpolation table for line radiation, the 0.25 edge-volume fraction heuristic — all are areas where a domain expert would scrutinize first).

3. **The AI's "honesty" surface is not the same as a human's.** When this code says "structural-validation caveat" or "30% intrinsic uncertainty," those phrases come from the AI's understanding of the upstream paper, which may itself be a misreading. The AI does not have access to independent physics intuition to double-check its own interpretation.

4. **Reproducibility is good, but reproducibility ≠ validity.** Every result in this repo is reproducible from the cited inputs (a FUSE v1.1.3 result JSON, the Brown 2026 Table 5, the Marinoni 2026 calibration regime). But reproducible ≠ correct. A reproducible mistake is still a mistake.

## What's NOT in the disclaimer

- This disclaimer does **not** say the project is worthless or that the AI work is bad. Many useful scientific and engineering tools are produced under less-than-ideal provenance. The point is to be clear about the provenance so that downstream readers can calibrate their trust appropriately.
- This disclaimer does **not** say the AI should not have been used. Curiosity-driven exploration is a legitimate use of AI tools, and the post-processor framework here is genuinely useful as a sanity-check harness even if individual numbers turn out to be wrong.
- This disclaimer does **not** disclaim the engineering discipline. The repo has 40 unit tests, a single regression gate, a formal CHANGELOG (Keep a Changelog 1.1.0), and a semver-tagged history. Those are good engineering hygiene regardless of who wrote them.

## What readers should do

- **Before citing**: have a qualified fusion/plasma-physics reviewer independently verify any number you intend to cite.
- **Before forking**: check the test count (currently 40/40 GREEN) and run the regression gate (`./scripts/run_all_realism_tests.sh`). If your fork's test count is lower, something broke.
- **Before deploying**: do not deploy any of this in a code path that affects real hardware or real scientific conclusions. This is sandbox code.

## Provenance notes for archival / audit

If a downstream auditor wants to reconstruct what was AI-generated vs not:

- **All commit messages in this repo** were drafted by the AI and edited by the operator. The operator rarely changed substantive content.
- **All `git log --author` queries** against the project will show the AI system's name (e.g. `hermes`) as the author. The noreply email pattern `chenhk1113-HK@users.noreply.github.com` is used for commits because the operator's primary email is not verified on GitHub.
- **The `fuse10.docx` review document** was uploaded by the operator and analyzed by the AI per the `reviewer-audit` skill (file at `~/.hermes/skills/reviewer-audit/SKILL.md`). The audit conclusions (`fuse10_audit.md`, now deleted from local Temp after public push) were all AI-generated.
- **Mnemosyne** (the AI's persistent memory store) contains the cycle-by-cycle decision history. Anyone with access to the operator's Mnemosyne database can reconstruct the full reasoning chain.

## See also

- **[ABSTRACT.md](ABSTRACT.md)** — summary of key findings, with appropriate uncertainty framing.
- **[README-cycle6.md](README-cycle6.md)** §"What this README does NOT promise" — a shorter version of the same caveat, in the context of the active development line.
- **[REALISM.md](REALISM.md)** §"Known limitations" — the 8-item backlog of unresolved issues, each a candidate area where the AI's interpretation could be wrong.
- **[CHANGELOG.md](CHANGELOG.md)** — per-version change log; cycle-5 through cycle-8 entries make the AI-driven evolution explicit.
