# Contributing to FUSE NT FPP Lengyel Sandbox

This is the **sandbox** for the FUSE/FPP/Lengyel diagnostic surface. It is a working environment,
not a published library. Contributions follow the rules below.

## Quick reference

| Need to... | Command |
|---|---|
| Create a new engine version | Branch off `master`, edit `code/server/fuse_engine.jl`, run pre-commit hook, build a v0.6.X tag |
| Re-run the Tier-3 Lengyel sweep | `./code/server/run_tier3_lengyel.sh` (gated on julia + WSL environment) |
| Build a PDF report | `python3 build_report_v6d6e.py` (or appropriate version script) |
| Build a source bundle | `python3 build_zip_v6d6e.py` |
| Check engine parses | `python3 code/parse_check.jl` |
| Run the CI guard | `python3 test_ci_guard.py` (fails if q_perp>1e4 AND !pt_guard_triggered) |
| Send a Telegram delivery | `python3 prepare_telegram_delivery.py` |

## Versioning

This sandbox uses [Semantic Versioning](https://semver.org/): `vX.Y.Z`.

- **X** (major) — breaking schema change in engine output (e.g. swapping `q_rad` for `q_rad_MWm2`)
- **Y** (minor) — new diagnostic field, new case support
- **Z** (patch) — bug fix that doesn't change output schema

The "Lengyel" sub-version suffix (e.g. `v0.6.5 / v6d.5`) is a human-readable alias. It maps 1:1
to the `vX.Y.Z` tag. Either form is valid; the tag is canonical.

## Commit message convention (Conventional Commits)

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat` — new feature (engine diagnostic, runner, etc.)
- `fix` — bug fix
- `docs` — documentation only
- `style` — formatting, no code change
- `refactor` — code change that neither fixes a bug nor adds a feature
- `test` — add or modify tests
- `chore` — maintenance (CI, deps, build)
- `revert` — revert a previous commit

**Scopes (optional):**
- `engine` — `code/server/fuse_engine.jl`
- `bpm` — `BoundaryPlasmaModels.jl/src/{LengyelModel,StangebyModel}/`
- `runner` — scripts that execute FPP cases
- `build` — `build_report_*.py`, `build_zip_*.py`, `build_engine_pdf_*.py`
- `manifest` — `MANIFEST_v6d*.json`
- `ci` — pre-commit hooks, test_ci_guard.py, engineering_gate_*.py
- `docs` — README, CHANGELOG, PRs/, reports/

**Examples:**
```
feat(engine): add q_poloidal_omp_MWm2 to top-level result
fix(bpm): fall back to total_power_inside when IMAS.power_sol returns 1W
docs(changelog): document v6d.6e review-7 changes
test(ci): add IPB98(y,2) canonical-form regression test
```

## Branching model

This sandbox uses a simplified trunk-based model:

| Branch | Purpose | Lifetime |
|---|---|---|
| `master` | Always shippable. Tagged releases live here. | permanent |
| `wip/<version>` | In-progress work. e.g. `wip/v6d.6f-unitsfix` | ephemeral (merge or delete within a session) |
| `feat/<scope>` | Optional, for non-trivial work. e.g. `feat/stangeby-imp-api` | ephemeral |

**Rules:**
1. `master` is always shippable. The last commit on `master` matches the most recent tag.
2. WIP work happens on `wip/<version>` or `feat/<scope>` branches.
3. Tags are created on `master` at release time. Tags are never moved.
4. To start a new version: `git checkout -b wip/v6d.X master`. When done: merge to master, tag.

## Pre-commit hook (MANDATORY)

The pre-commit hook runs on every `git commit`. It checks:

1. **Julia files** (`*.jl`): `julia --check-bounds=yes -e 'Meta.parse(read(...))'` — must parse cleanly
2. **Python files** (`*.py`): `python3 -m py_compile` — must compile
3. **Shell scripts** (`*.sh`): `bash -n` — must parse
4. **CHANGELOG.md**: if any tracked code file changed, CHANGELOG must have an `[Unreleased]` entry
5. **No `outputs/` or `*.bak.jl`** accidentally added (catches .gitignore bypasses)

To install:
```bash
ln -s ../../.githooks/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

The hook is **not** installed by default — every contributor must opt in. To opt in once per clone:
```bash
git config core.hooksPath .githooks
```

## Testing

| Test | When to run | What it checks |
|---|---|---|
| `test_ci_guard.py` | After every engine change | Catches 4.4×10⁴ MW/m² PT garbage regression |
| `code/parse_check.jl` | After every .jl edit | Julia parse |
| `code/tests/test_nt.jl` | After every NT-related engine change | NT 3-case regression |
| `code/server/run_tier3_lengyel.sh` | Before tagging | Tier-3 Lengyel sweep (Lengyel responds to impurities, zeff 1→2.1) |
| `code/server/run_v6_stangeby_3case.sh` | After BPM PR A lands | Stangeby responds to impurities |
| PR-Tests (in `PRs/_reviewer_p2_test_specs.md`) | After upstream PRs land | IPB98(y,2) canonical, q_rad < 5%, closed-curve |

**Before tagging a new version**, the following must pass:
1. `test_ci_guard.py`
2. `code/parse_check.jl`
3. Tier-3 Lengyel sweep
4. NT bit-identical vs previous version (manual compare of `outputs/.../ne0.json`)

## Filing upstream PRs

This sandbox is **not** an upstream. The 3 upstream packages are:
- FUSE.jl
- BoundaryPlasmaModels.jl
- IMAS.jl

The sandbox ships 4 copy-paste-ready upstream items in `PRs/` (and as PDFs in
`hermes cache/documents/`). To file them:

1. Open the .md file in `PRs/`
2. Copy body into the GitHub "New issue" or "New pull request" form
3. For PRs: source branch is in your FUSE/BPM/IMAS clone (the diffs are conceptual; re-implement
   in your clone)
4. After filing, record the GitHub issue/PR # in `CHANGELOG.md` under `[Unreleased]`
5. After merge: re-run the validation suite, update CHANGELOG, tag a new version

**No `gh` CLI on this host. No GitHub auth configured. User files PRs manually.**

## What NOT to do

1. **Do not** edit files under `/c/Users/lamkuenai/Projects/...` (capital P) — it's a duplicate
   that has caused path confusion
2. **Do not** edit files under `/home/lamkuenai/...` — that path doesn't exist in the current WSL
3. **Do not** commit `*.bak.jl` files to the repo — they're in `.gitignore` for a reason
4. **Do not** commit `outputs/` contents — also `.gitignore`d; regenerable
5. **Do not** move the working `fuse_engine.jl` without backing it up first
6. **Do not** tag a WIP version as `v0.X.Y` — use a `wip/` branch instead
7. **Do not** edit the upstream `FUSE.jl/`, `BoundaryPlasmaModels.jl/`, `IMAS.jl/` directly — those
   are read-only reference clones; create the patch in the upstream repo's clone and file a PR

## Contacts

This is a personal sandbox. The "user" is `K Lam`. The "agent" is `hermes`. No team, no Slack, no
code review. When in doubt, ask the user.
