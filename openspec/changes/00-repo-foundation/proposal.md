# Proposal

## Why

The bootstrap commit put the whole harness on `main` (the Makefile, `pyproject.toml`, 16 pre-commit hooks, four
workflows, Dependabot, the planner guard, `scripts/validate_specs.py`, nine harness test modules), but nothing in
`openspec/specs/` says what it guarantees, and checking it on 2026-12-19 found gaps that matter more for a package
whose one job is never to leak a key:

- **Ruff selects nine entries** (`D, E, F, I, W, TID, PLC0415, UP007, UP045`): no bugbear, no bandit, no blind-except,
  no print check. AGENTS.md's "no `print()` outside the one output path" and "one path to each store and provider" are
  rules no tool checks. The wider families raise 383 findings on today's tree, 348 of them `assert` in tests and every
  other one in a test, a script or the planner guard; on the key tool that 01 ports they raise 126, 122 of them `print`.
- **mypy is strict only by a hand-copied flag list**: `strict = true` is missing (`mypy --strict` passes on today's
  two targets).
- **The hooks run other versions than `make lint`**: ruff `v0.16.5` against `0.17.8` in `uv.lock`, mypy `v2.3.1`
  against `2.5.0`, commitizen `v4.18.0` against `4.20.1`. The mypy hook's environment has none of the package's
  dependencies: 01, 03 and 08 each plan to copy a version into its `additional_dependencies`, 02 adds Pydantic and
  PyYAML without doing so, and the hook would then fail every commit on `import-not-found`. No `default_stages` is set,
  so with the `commit-msg` hook type installed every hook that names no stage also runs on the commit message.
- **Formatting rewrites planning documents**: ruff formats Python blocks in Markdown by default since 0.16.0 and only
  `docs/` is excluded. The planning branch's stopgap keeps the remote `ruff-format` hook to `types_or: [python, pyi]`
  (its comment: "Change 00 replaces this hook"), so a commit no longer rewrites a plan, but `make format` still runs
  `ruff format .`: `ruff format --check .` names two planned changes' `design.md` today, and a format run would rewrite
  them and void their review record.
- **No coverage floor, no dependency audit**: `[tool.coverage.report]` sets no `fail_under` (the package is two
  statements, 100 % covered), no job checks `uv.lock` against known vulnerabilities, and Dependabot security updates and
  alerts are off for the repository (`automated-security-fixes` answers `enabled: false`, `vulnerability-alerts` 404).
- **Five more hygiene checks are missing**: invalid JSON, CRLF lines, an executable without a shebang, a broken
  symlink (`.claude/skills/` holds seven) and a GitHub line link not pinned to a commit pass every hook today.

Board step **00** (`00-repo-foundation`, Linear **MAX-18** "00 · Repo foundation", milestone **M0 Core**). It depends on
the bootstrap commit alone and blocks **01** (`01-core-port`, MAX-5), **03** (MAX-7), **08** (MAX-13) and **11**
(MAX-14) on the board, so the port is written under the rules it must keep; the plans that touch the hooks, the
required checks or the docs-only gate are brought in line before they are applied (tasks.md, Workflow follow-up).

## What Changes

- **Specify what is there** as two capabilities, each requirement pinned by an existing harness test or a new one:
  the commit scheme, the session settings, the planner guard, secret hygiene, the hooks, the make targets, `make specs`,
  the changelog and the review poster (`delivery/repo-conventions`); the CI jobs and required checks, the docs-only gate,
  the action pins, secrets only from environments, CD's trigger and write split, Dependabot and the two review workflows
  (`delivery/ci-cd`). CD's release semantics (the hold, the version, the proof, the tag, the wheel check) stay with 12's
  `delivery/releases`.
- **The docs-only gate** counts `.claude/settings.json`, `.dmux-hooks/` and the pull-request template as code, because
  the new `test_repo_rules.py` reads them (AGENTS.md "Writing Tests", item 5).
- **Ruff** selects `B, BLE, C4, D, DTZ, E, F, I, PGH, PLC, PLE, PLW, PT, RUF, S, SIM, T20, TID, UP, W`, ignores
  `D105, D107, PT018`, and answers every exception in `[tool.ruff.lint.per-file-ignores]` with a comment giving its
  reason; three findings of today's tests are fixed.
- **mypy** runs with `strict = true` (and `disallow_any_explicit`) over the same two targets.
- **Hooks from the lock**: ruff, mypy, commitizen, detect-secrets and zizmor run as local hooks through
  `uv run --frozen`, so a hook and `make lint` run the version `uv.lock` holds with every dependency the project has;
  no hook declares `additional_dependencies`. `default_stages: [pre-commit]` keeps every hook but commitizen off the
  commit message.
- **One formatter**: `ruff format`, never black; Markdown and `docs/` are excluded from ruff; `make lint` and CI's
  `Ruff Lint` add `ruff format --check .`.
- **Nine hygiene hooks** from pre-commit-hooks `v6.0.0`: `check-json`, `check-case-conflict`,
  `check-executables-have-shebangs`, `check-shebang-scripts-are-executable`, `check-symlinks`, `destroyed-symlinks`,
  `check-vcs-permalinks`, `detect-private-key`, `mixed-line-ending --fix=lf`. No codespell.
- **Coverage floor** of 90 % (lines and branches of `keyrotator/`) as `fail_under`, measured by CI's `Unit Tests` and
  `make test-cov`; `addopts` stops measuring, so a run of one test file never fails on the floor. AGENTS.md "Writing
  Tests" item 6 states the floor and records a lowering with its reason.
- **Dependency audit**: a CI job `Dependency Audit` runs `uv audit --frozen --preview-features audit` on every run,
  with the uv version its `setup-uv` step pins (`0.13.15`); Dependabot gains the `pre-commit` ecosystem; the owner
  turns on Dependabot alerts and security updates (🖐).
- **Ruleset** (🖐): the owner adds `Dependency Audit` to the required checks of `main`.

## Capabilities

### New Capabilities
- `delivery/repo-conventions`: what every contribution must pass before it reaches a pull request: the commit scheme,
  the session settings and the planner guard, secret hygiene, the pre-commit hooks and where their tools come from, the
  code rules (ruff, mypy strict, one formatter), the make targets, `make specs`, the changelog and the review poster
- `delivery/ci-cd`: what GitHub runs: the CI jobs and the required checks, the docs-only gate, the coverage floor, the
  dependency audit, the pin and secret policies of the workflows, CD's trigger and write split, Dependabot, the review
  workflows

### Modified Capabilities
- none (`openspec/specs/` is empty)

## Impact

- Files: `pyproject.toml` (ruff, mypy, coverage, `addopts`), `.pre-commit-config.yaml`, `Makefile` (`lint`),
  `.github/workflows/ci.yml` (the header, `Ruff Lint`, `Unit Tests`, the new `Dependency Audit`),
  `.github/dependabot.yml`, `scripts/ci/classify-changes.sh` (the three files the new tests read become code), three
  test files fixed, `tests/unit/test_commit_gate.py`, `test_ci_workflows.py` and `test_classify_changes.py` extended,
  two new test modules (`test_repo_rules.py`, `test_code_rules.py`), `AGENTS.md`, `README.md` ("Develop"),
  `docs/TESTING.md` §1, `docs/WORKFLOW.md`, `docs/VENDOR-FACTS.md` §7. No module of `keyrotator/` changes; no consumer
  sees a change, so `CHANGELOG.md` gains no line.
- External systems: GitHub (the workflows, Dependabot's configuration, the repository's security settings and the
  `main` ruleset, read with `gh api` and changed by the owner), OSV through `uv audit` in CI, the file system of a
  checkout (the hooks). No value file, ledger, keychain or provider is touched.
- Later changes: 01, 02, 03, 08 and 11 are approved and 12 is in its own review rounds; all six stay as they are in this
  pull request, and `/openspec-update-change` runs on each before it is applied (tasks.md, Workflow follow-up, named in
  the hand-back; this change is archived after its merge without waiting for them): 01, 03 and 08 drop their edit of the
  mypy hook's `additional_dependencies`; 01 adds the per-file ignore of `keyrotator/safety.py` (`T201`, `S603`, `S310`)
  with its reasons, the reasons above its two `# noqa: BLE001` lines, a time zone for `DTZ006`, a collapsed `if` for
  `SIM102` and the fixes of its tests' `RUF043`, `C406` and `SIM300`; 02 adds `types-PyYAML` to the dev group; 11 counts
  eight required checks; 12 modifies `delivery/ci-cd`'s docs-only requirement, because its `docs/ADOPTING.md` becomes
  code. Linear records MAX-18 blocking MAX-5, MAX-7, MAX-13 and MAX-14; 02 waits for 01 and 12 for 11, so neither needs
  a blocker of its own.
- Open questions of ARCHITECTURE §12: none touched. Answered here with evidence: `uv audit` exists (uv 0.13.15,
  preview) and exits 1 on a lock with a known vulnerability and 2 when the service cannot be reached (measured
  2026-12-19), Dependabot updates `pre-commit` hooks but sends no security update for them, and the repository's
  security settings and required checks as read on 2026-12-19 (design.md, Vendor facts).
- Release: none. No `Feature:` or `Fix:` title; CD holds anyway.
