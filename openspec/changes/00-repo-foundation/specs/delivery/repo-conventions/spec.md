# Spec Delta

## Purpose

The rules the hooks, the Makefile, the session settings and the harness tests enforce on every contribution to
keyrotator before it reaches a pull request: commits, sessions, secret hygiene, the hooks, the code rules and the
local gate. What GitHub runs belongs to `delivery/ci-cd`; how a release is cut to `delivery/releases`.

## ADDED Requirements

### Requirement: Commit messages follow the prefix scheme
The `commit-msg` hook and CI's commit check SHALL accept a message only when it matches
`^((Feature|Fix|Perf|Security)!?|Refactor|Test|Docs|CI|Chore): .+`, so that the breaking marker `!` follows only a
prefix that releases.

#### Scenario: A free-form message is rejected
- **WHEN** the commit scheme is applied to `update stuff` or to `feature: x`
- **THEN** it rejects the message

#### Scenario: The breaking marker on a housekeeping prefix
- **WHEN** the commit scheme is applied to `Refactor!: x` and to `Feature!: x`
- **THEN** it rejects the first and accepts the second

### Requirement: Every session is denied merges, recursive deletes and value files
The session settings (`.claude/settings.json`) SHALL deny `gh pr merge`, the merge calls of `gh api`, `git merge`,
`rm -rf` and reading `.env` and `.env.*` in every session of the repository, and SHALL switch the attribution of
commits and pull requests off.

#### Scenario: The settings as committed
- **WHEN** `.claude/settings.json` is read
- **THEN** its deny list holds each of those rules and its attribution sets `commit` and `pr` to empty text

### Requirement: A local merge is refused
The dmux `pre_merge` hook SHALL refuse every local merge with exit code 1 and a line saying that nothing reaches `main`
except through a pull request.

#### Scenario: Merge from the dmux menu
- **WHEN** `.dmux-hooks/pre_merge` runs
- **THEN** it exits 1 and its standard error says that nothing reaches main except through a PR

### Requirement: The planner edits only openspec and runs only planning commands
The planner's hook (`.claude/hooks/planner-guard.py`) SHALL allow an edit only under `openspec/` of the session's
working directory, and a shell command only when it is `openspec` (not `init`, `update`, `config`, `store` or
`archive`), `make specs` or read-only git with no shell operator, substitution, redirect or file-writing flag; it SHALL
deny everything else.

#### Scenario: The planner edits code
- **WHEN** the planner writes `keyrotator/__init__.py` or `openspec/../keyrotator/__init__.py`
- **THEN** the hook exits 2 with a deny decision whose reason names `openspec/**`

#### Scenario: A chained command
- **WHEN** the planner runs `git status; rm -rf /` or `make specs || true`
- **THEN** the hook exits 2 with a deny decision

### Requirement: The planner guard denies value files, unknown tools and malformed input
The planner's hook SHALL deny reading or searching a `.env*` file or `.env.keys.json`, any tool it does not know, and
any payload it cannot read, each with exit code 2.

#### Scenario: A value file
- **WHEN** the planner reads `.env.test` or globs `.env*`
- **THEN** the hook denies with the reason `planner may not read environment files`

#### Scenario: An unknown tool or a broken payload
- **WHEN** the hook is asked about `WebFetch`, or is given text that is not JSON
- **THEN** it exits 2 with a deny decision

### Requirement: Value files, the ledger and key files stay out of git
`.gitignore` SHALL ignore every `.env*` file but the templates under `env.examples/`, the ledger `.env.keys.json`,
`keyrotator.local.toml` and every `*.pem`, `*.key`, `*.p12` and `*.pfx` file.

#### Scenario: A value file and a template
- **WHEN** git is asked whether `.env.test`, `.env.github.ci`, `.env.keys.json`, `client.pem` and
  `env.examples/env.example.github.pr-review` are ignored
- **THEN** the first four are ignored and the template is not

### Requirement: The git-secrets patterns are registered once
`make git-secrets` (`scripts/setup_git_secrets.sh`) SHALL register its three patterns (a private key block, a
1Password share link, an OpenRouter key) in the checkout's git configuration, each once however often it runs.

#### Scenario: Running the setup twice
- **WHEN** `scripts/setup_git_secrets.sh` runs twice in one repository
- **THEN** `git config --get-all secrets.patterns` lists three distinct patterns, each exactly once

### Requirement: detect-secrets runs against the baseline
The `detect-secrets` hook SHALL scan every file but `uv.lock` against `.secrets.baseline`, and the scan of every
tracked file SHALL pass on `main`.

#### Scenario: The baseline covers the tree
- **WHEN** `uv run pre-commit run detect-secrets --all-files` runs on `main`
- **THEN** it exits 0

### Requirement: The commit gate carries exactly its hooks
`.pre-commit-config.yaml` SHALL carry exactly the hooks `tests/unit/test_commit_gate.py` lists and set
`default_stages: [pre-commit]`; `commitizen` SHALL run at the `commit-msg` stage and no other hook SHALL run there, and
`uv run pre-commit run --all-files` SHALL pass on `main`.

#### Scenario: A hook is dropped or added
- **WHEN** a hook is removed from or added to `.pre-commit-config.yaml` without the test's list
- **THEN** the unit suite fails naming the hook as missing or not expected

#### Scenario: A hook that names no stage
- **WHEN** a hook without `stages` is added, or a hook other than `commitizen` names a stage but `pre-commit`
- **THEN** the hook without `stages` never runs at `commit-msg`, and the unit suite fails for the other

### Requirement: The hygiene hooks reject broken files
The `pre-commit` stage SHALL reject a file with CRLF or mixed line endings (rewriting it to LF), invalid JSON, two
paths that differ only in case, an executable file without a shebang, a file with a shebang that is not executable, a
symlink that points to nothing or was replaced by a file, a GitHub line link not pinned to a commit, and a private key
block.

#### Scenario: A line ending in CRLF
- **WHEN** a staged text file's lines all end in CRLF
- **THEN** `mixed-line-ending` rewrites them to LF and the commit fails until the rewrite is staged

#### Scenario: A line link to a branch
- **WHEN** a staged file links `https://github.com/<owner>/<repo>/blob/main/<path>#L<n>`
- **THEN** `check-vcs-permalinks` fails naming the file and the line

#### Scenario: A private key block
- **WHEN** a staged file holds the header of a private key block
- **THEN** `detect-private-key` fails and prints the file's name and nothing of its content

### Requirement: Every tool the dev group pins runs from the lock in its hook
The hooks `ruff-check`, `ruff-format`, `mypy`, `commitizen`, `detect-secrets` and `zizmor` SHALL run their tool through
`uv run --frozen` in the project's environment, so a hook runs the version `uv.lock` holds; no hook SHALL declare
`additional_dependencies`, and the mypy hook SHALL check exactly the paths `make lint` checks.

#### Scenario: A new version of ruff in the lock
- **WHEN** a Dependabot update moves ruff in `uv.lock`
- **THEN** the `ruff-check` and `ruff-format` hooks run that version with no edit of `.pre-commit-config.yaml`

#### Scenario: A runtime dependency is added
- **WHEN** a change adds a runtime dependency with `uv add`
- **THEN** the mypy hook type-checks the code that imports it with no edit of `.pre-commit-config.yaml`

### Requirement: make prepare installs the hooks
`make prepare` SHALL run `make install` and `make git-secrets`, install the `pre-commit` and `commit-msg` hook types and
then build every hook environment, so the first commit that needs one does not wait for it.

#### Scenario: The recipe of prepare
- **WHEN** the Makefile is read
- **THEN** `prepare` installs both hook types before it runs `pre-commit install-hooks`

### Requirement: The make targets the documents name exist
The Makefile SHALL define, and list under `.PHONY`, `install`, `prepare`, `git-secrets`, `test`, `test-cov`, `format`,
`lint`, `lint-workflows`, `specs`, `build`, `test-installed`, `publish`, `publish-test` and `clean`.

#### Scenario: A target the documents name is missing
- **WHEN** one of those targets is removed from the Makefile or from `.PHONY`
- **THEN** the unit suite fails naming it

### Requirement: make lint checks the rules, the format and the types
`make lint` SHALL run `ruff check .`, then `ruff format --check .`, then `mypy keyrotator .claude/hooks/planner-guard.py`;
`make format` SHALL run `ruff format .`, `ruff check --fix .` and the same mypy call.

#### Scenario: An unformatted module
- **WHEN** a Python file under `keyrotator/` or `tests/` is not formatted as `ruff format` would write it
- **THEN** `make lint` fails until `make format` rewrites it

### Requirement: Ruff checks the families a key-handling package needs
Ruff SHALL select `B`, `BLE`, `C4`, `D`, `DTZ`, `E`, `F`, `I`, `PGH`, `PLC`, `PLE`, `PLW`, `PT`, `RUF`, `S`, `SIM`,
`T20`, `TID`, `UP` and `W` at line length 120 for Python 3.13, and SHALL ignore only `D105`, `D107` and `PT018`
everywhere.

#### Scenario: A process started in the package
- **WHEN** a module under `keyrotator/` without a per-file ignore calls `subprocess.run` with a list it was given
- **THEN** `ruff check` reports `S603`

#### Scenario: A print in the package
- **WHEN** a module under `keyrotator/` without a per-file ignore calls `print`
- **THEN** `ruff check` reports `T201`

#### Scenario: A blind except, a naive time or a blanket suppression
- **WHEN** a module under `keyrotator/` catches `Exception` and goes on, calls `datetime.now()` without a time zone,
  or carries a `# noqa` that names no code
- **THEN** `ruff check` reports `BLE001`, `DTZ005` or `PGH004`

### Requirement: An exception to a rule is a per-file ignore with its reason
Every entry of `[tool.ruff.lint.per-file-ignores]` SHALL follow a comment line giving its reason. Outside the package,
tests SHALL be free to assert, start processes and name placeholder tokens, the scripts to start processes and print,
and the planner guard to print and catch any error to deny; docstrings SHALL be required in `keyrotator/` only.

#### Scenario: An entry without its reason
- **WHEN** a per-file ignore is added with no comment line above it
- **THEN** the unit suite fails naming the entry

#### Scenario: A test asserts and starts git
- **WHEN** a module under `tests/unit/` asserts and calls `subprocess.run` with a list it builds, such as
  `["git", *args]`
- **THEN** `ruff check` reports neither `S101`, `S603` nor `S607`, and still reports `T201` for a `print`

### Requirement: mypy is strict
mypy SHALL run with `strict = true` and `disallow_any_explicit = true` over `keyrotator/` and the planner's hook.

#### Scenario: The configuration
- **WHEN** `[tool.mypy]` of `pyproject.toml` is read
- **THEN** it sets `strict` and `disallow_any_explicit` to true

### Requirement: Ruff is the only formatter and leaves prose alone
`ruff format` SHALL be the one formatter: no black hook, no `[tool.black]` and no black dependency SHALL exist, and
ruff SHALL exclude every Markdown file and `docs/`, so no format run rewrites a planning document or a guide.

#### Scenario: A planning document with a Python block
- **WHEN** `uv run ruff format --check .` runs in a checkout whose `openspec/changes/` hold Python blocks
- **THEN** it reports no file under `openspec/` and no Markdown file

#### Scenario: A second formatter
- **WHEN** a black hook, a `[tool.black]` table or a black dependency is added
- **THEN** the unit suite fails naming it

### Requirement: make specs is strict and keeps each review tied to its plan
`make specs` SHALL run `scripts/validate_specs.py` with the pinned OpenSpec CLI, fail on every ERROR and WARNING of
`validate --all --json`, and fail for every open change whose `review.md` first line does not record the digest of its
plan as it is now, a ticked task aside.

#### Scenario: A warning
- **WHEN** the validator's report holds a WARNING, a requirement over 500 characters included
- **THEN** `make specs` exits 1 and prints it

#### Scenario: An edit after the review
- **WHEN** `proposal.md`, `design.md`, `tasks.md` or a file under `specs/` changes after `review.md` was written
- **THEN** `make specs` fails saying the plan changed after the review

#### Scenario: A ticked task
- **WHEN** only a task box of `tasks.md` is ticked after the review
- **THEN** the review record still matches

### Requirement: Breaking changes are listed in CHANGELOG.md
`CHANGELOG.md` SHALL start with `## Unreleased` holding the groups `Breaking`, `Added`, `Fixed`, `Performance` and
`Security` in that order, followed only by sections headed `## vX.Y.Z — YYYY-MM-DD`, newest first, each keeping the
same group order.

#### Scenario: The changelog as committed
- **WHEN** the unit suite reads `CHANGELOG.md`
- **THEN** its first section is `Unreleased` with the five groups and every other heading is a dated tag

### Requirement: The review poster refuses attribution
The review's poster (`scripts/post_review.py`) SHALL post nothing and exit 1 when the summary or an inline comment names
a model, a tool or a cost, printing which part and line refused.

#### Scenario: A summary that names a model
- **WHEN** the session's review text names one of the poster's attribution terms
- **THEN** the poster prints `refusing to post: attribution text in the review`, makes no call to GitHub and exits 1

### Requirement: A pull request starts with its Linear issue
`.github/pull_request_template.md` SHALL start with the line `Closes MAX-<n>`, alone and before every heading, followed
by the sections `Milestone & Change`, `Why`, `What`, `Changes` and `Testing`.

#### Scenario: The template as committed
- **WHEN** the unit suite reads the template
- **THEN** its first line is `Closes MAX-<n>` and its headings are those five in that order
