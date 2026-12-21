# Spec Delta

## Purpose

What GitHub runs for keyrotator: the CI jobs that are the required checks of `main`, the docs-only gate, the coverage
floor, the dependency audit, the pin and secret policies of every workflow, CD's trigger and write split, Dependabot and
the two review workflows. How CD cuts a release belongs to `delivery/releases`.

## ADDED Requirements

### Requirement: CI's jobs are the required checks
CI SHALL run on every pull request to `main`, every push to `main` and on dispatch, and every job of `ci.yml` but
`Changes` SHALL be a required check of the `main` ruleset, each check name carried by exactly one job, with no job
declaring a matrix and no trigger declaring a path filter.

#### Scenario: A matrix is added
- **WHEN** a job of `ci.yml` declares a `strategy`
- **THEN** the unit suite fails naming the job, because its check name would no longer match the ruleset

#### Scenario: A path filter is added
- **WHEN** a trigger of `ci.yml` declares `paths` or `paths-ignore`
- **THEN** the unit suite fails, because a skipped workflow leaves its required checks pending

### Requirement: A docs-only change skips the build and the unit tests
`Build Package` and `Unit Tests` SHALL skip when `scripts/ci/classify-changes.sh` finds only docs paths (`docs/`,
`openspec/`, `.claude/` but its hooks and `settings.json`, `.agents/`, `.opencode/`, `.vscode/`, `.dmux*` but
`.dmux-hooks/`, `AGENTS.md`, `CLAUDE.md`, `opencode.json`), and SHALL run when any other path changed, a path moved out
of code included, or when no file list exists.

#### Scenario: A file a harness test reads
- **WHEN** a pull request changes only `.claude/settings.json`, `.dmux-hooks/pre_merge` or
  `.github/pull_request_template.md`
- **THEN** the classifier writes `code=true`

#### Scenario: A docs-only pull request
- **WHEN** a pull request changes only a docs path such as `docs/ARCHITECTURE.md` or `openspec/changes/12-x/tasks.md`
- **THEN** the classifier writes `code=false`, and both jobs carry the condition that skips them on it

#### Scenario: Code moved into the docs tree
- **WHEN** a pull request moves `scripts/post_review.py` to `docs/post_review.py`
- **THEN** the classifier writes `code=true`

#### Scenario: No file list
- **WHEN** the run is a dispatch, or the diff cannot be listed
- **THEN** the classifier writes `code=true`

### Requirement: The other required jobs always run
`Ruff Lint`, `Mypy`, `OpenSpec`, `Pre-commit` and `Dependency Audit` SHALL run on every CI run, with neither `needs`
nor `if`.

#### Scenario: A docs-only pull request still runs them
- **WHEN** `ci.yml` is read
- **THEN** none of the five jobs has `needs` or `if`

### Requirement: The lint and type jobs run the gate's commands
After `uv sync --frozen --group dev`, `Ruff Lint` SHALL run `uv run ruff check .` and `uv run ruff format --check .`,
and `Mypy` SHALL run `uv run mypy keyrotator .claude/hooks/planner-guard.py`.

#### Scenario: An unformatted file reaches a pull request
- **WHEN** a pull request holds a Python file `ruff format` would rewrite
- **THEN** `Ruff Lint` fails

### Requirement: CI runs every hook and checks the commits
`Pre-commit` SHALL run git-secrets over every tracked file in a step that prints no matched line, then every other hook
with `pre-commit run --all-files`, and on a pull request `cz check` over the commits since the base branch.

#### Scenario: The steps of the job
- **WHEN** the `Pre-commit` job of `ci.yml` is read
- **THEN** its git-secrets step sends the hook's output to `/dev/null`, its hook step skips only `git-secrets`, and its
  commit check runs `cz check --rev-range` on pull requests only

### Requirement: Unit Tests enforce the coverage floor
`Unit Tests` SHALL run `uv run pytest tests/unit` with `--cov=keyrotator`, and `[tool.coverage.report]` SHALL set
`fail_under = 90` over the lines and branches of `keyrotator/`. pytest's `addopts` SHALL not measure coverage, so a run
of one test file or of the live suite never fails on the floor.

#### Scenario: The total falls below the floor
- **WHEN** the unit suite covers less than 90 % of `keyrotator/`
- **THEN** `Unit Tests` fails and the CD proof finds no green run for that commit

#### Scenario: One test file locally
- **WHEN** `uv run pytest tests/unit/test_package.py -q` runs
- **THEN** it measures no coverage and passes on the tests alone

### Requirement: Every CI run audits the locked dependencies
`Dependency Audit` SHALL run `uv audit --frozen --preview-features audit` with the exact uv version its `setup-uv`
step pins, over every package of `uv.lock`, reading no secret, and fail when the vulnerability service knows a
vulnerability of one or cannot be reached; it SHALL ignore an advisory only with `--ignore-until-fixed <id>`, never
with `--ignore`.

#### Scenario: A locked package with a known vulnerability
- **WHEN** `uv.lock` pins a version the vulnerability service lists as affected
- **THEN** `uv audit` exits 1 and the job fails

#### Scenario: The vulnerability service cannot be reached
- **WHEN** `uv audit` gets no answer from the service
- **THEN** it exits non-zero and the job fails, never passing without an audit

#### Scenario: The job as committed
- **WHEN** `ci.yml` is read
- **THEN** the job `Dependency Audit` pins an exact uv version in its `setup-uv` step, runs
  `uv audit --frozen --preview-features audit`, names no environment and passes no bare `--ignore`

### Requirement: Every action follows the pin policy
An action outside `actions/*` SHALL be pinned to a commit hash with its release as a `# v<version>` comment, every action
SHALL name one reference across all workflows, and `zizmor.yml` SHALL name exactly the policies `actions/*: ref-pin`
and `"*": hash-pin`.

#### Scenario: A third-party action by tag
- **WHEN** a workflow uses a third-party action by a tag
- **THEN** the unit suite fails naming the file and the line

#### Scenario: A hash without its version
- **WHEN** a hash pin carries no `# v<version>` comment
- **THEN** the unit suite fails naming the file and the line

### Requirement: A secret is read only from an environment
A job that reads a stored secret SHALL name the environment that holds it, no workflow SHALL read a secret outside a
job, and no job of CI or CD SHALL name an environment, since none of them reads a secret.

#### Scenario: A secret read without an environment
- **WHEN** a job reads `secrets.X` and names no environment
- **THEN** the unit suite fails naming the job

#### Scenario: CI and CD name no environment
- **WHEN** the jobs of `ci.yml` and `cd.yml` are read
- **THEN** none of them names an environment

### Requirement: The workflows are audited at every commit
actionlint and zizmor (`--offline --min-severity high --config zizmor.yml`) SHALL run as hooks over `.github/workflows/`,
and `make lint-workflows` SHALL run both on request, with no CI step of its own.

#### Scenario: The audits by hand
- **WHEN** the Makefile and `ci.yml` are read
- **THEN** `lint-workflows` runs both hooks with `--all-files` and `ci.yml` does not call it

### Requirement: CD runs only after a green CI push run on main
CD SHALL start only for a completed CI run of a push to `main` whose conclusion is `success`, or for a dispatch on
`main`, and never for its own bot.

#### Scenario: A pull-request run
- **WHEN** a CI run of a pull request completes
- **THEN** CD's version job does not run

### Requirement: Only CD's release job can write, and it runs nothing it resolves
CD's workflow and its version job SHALL hold read permission only (the version job with `actions: read` beside it),
the release job alone `contents: write`; no step of any workflow SHALL run `uvx`, and the release job SHALL install
nothing but the built wheel and hash-locked requirements.

#### Scenario: An unlocked tool beside the write token
- **WHEN** a step of the release job runs `pip install`, `uv build`, `python -m build` or `uv pip install` without
  `--require-hashes` or `--no-deps`
- **THEN** the unit suite fails naming the step

### Requirement: Dependabot updates each ecosystem weekly after a two-week cooldown
`.github/dependabot.yml` SHALL update `uv` (prefix `Chore`, development dependencies grouped), `github-actions`
(prefix `CI`, every action grouped) and `pre-commit` (prefix `Chore`, every hook grouped) every Monday, a version
update waiting 14 days after its release.

#### Scenario: The configuration
- **WHEN** `.github/dependabot.yml` is read
- **THEN** it holds exactly the three ecosystems, each weekly on Monday with `cooldown.default-days` 14 and its prefix

### Requirement: Dependabot alerts and security updates are on
The repository SHALL have Dependabot alerts and Dependabot security updates enabled, so a fix for a known
vulnerability of a package in `uv.lock` or of an action is proposed at once, without the cooldown.

#### Scenario: The repository's settings
- **WHEN** the owner reads `repos/maxhoheiser/keyrotator/automated-security-fixes` and
  `repos/maxhoheiser/keyrotator/vulnerability-alerts` with `gh api`
- **THEN** the first answers `enabled: true` and the second answers 204

### Requirement: The main ruleset requires the seven checks
The `main` ruleset SHALL require the status checks `Build Package`, `Ruff Lint`, `Mypy`, `Unit Tests`, `OpenSpec`,
`Pre-commit` and `Dependency Audit`.

#### Scenario: The rules of main
- **WHEN** the rules GitHub applies to the branch `main` are read
- **THEN** the contexts of their required status checks include the seven names

### Requirement: A review runs only on request
The review workflow SHALL start a review only for a comment starting with `/review` on a pull request, by an owner, a
member or a collaborator and not by a bot; any other run SHALL join a concurrency group of its own.

#### Scenario: A comment by an outsider
- **WHEN** a user who is no owner, member or collaborator comments `/review`
- **THEN** the review job does not run

### Requirement: PR Agent only describes on its own
PR Agent SHALL run when a pull request opens ready or is marked ready, write its description and nothing else on its
own, and skip bots, drafts, outsiders and comments starting with `/review`.

#### Scenario: A pull request marked ready
- **WHEN** a draft pull request is marked ready
- **THEN** PR Agent writes the description and posts no review and no code suggestion
