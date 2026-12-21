# Spec Delta

## Purpose

keyrotator keeps its own keys with itself: one `keyrotator.toml` describes this repository's value files, stores and
review key, the make targets run the package's command on it, and CI holds the table to the workflows on every change.

## ADDED Requirements

### Requirement: The repository passes its own lint
`keyrotator lint` run in this repository's working tree, a worktree included, SHALL end with `lint: done.` and exit 0,
so that by 02's `core/lint` every template under `env.examples/` is a place's, every name a workflow reads is a
template line, git ignores every value file and the ledger and no template, and the guardrail names the models its
callers call.

#### Scenario: The working tree passes
- **WHEN** `keyrotator lint` runs with the repository root as its working directory and no `KEYROTATOR_ROOT` or
  `KEYROTATOR_CONFIG` set
- **THEN** stdout ends with `lint: done.`, and the exit status is 0

### Requirement: The table has the two GitHub places
The table SHALL have exactly two places: `github-pr-review`, whose store is the GitHub environment `pr-review`, and
`github-repository`, whose store is the repository's variables.

#### Scenario: The places are the two GitHub stores
- **WHEN** the table is loaded from the repository root
- **THEN** its places are exactly `github-pr-review`, whose store is the GitHub environment `pr-review`, and
  `github-repository`, whose store is the repository's variables

### Requirement: The review key is made under the repository's own guardrail
The table's `settings.name` SHALL be `keyrotator`, and the table SHALL hold exactly one key whose target is
`OPENROUTER_KEY` of `.env.github.pr-review`. The OpenRouter provider SHALL make it with the base `keyrotator-review`
under a guardrail named `keyrotator-review` whose monthly budget is above 0 USD and which names at least one model.

#### Scenario: One key, one guardrail with a budget
- **WHEN** the table is loaded from the repository root
- **THEN** its `settings.name` is `keyrotator`, exactly one key targets `OPENROUTER_KEY`, its provider is `openrouter`,
  its base is `keyrotator-review`, and its guardrail is named `keyrotator-review`, has a monthly budget above 0 and at
  least one model

#### Scenario: The key is listed with its store
- **WHEN** `keyrotator targets openrouter` runs with `KEYROTATOR_ROOT` naming the repository root
- **THEN** it prints one line naming `openrouter`, `OPENROUTER_KEY`, `.env.github.pr-review` and
  `GitHub environment pr-review`, and the exit status is 0

### Requirement: The guardrail names exactly the models the reviews call
The guardrail of the review key SHALL name exactly the models `.github/workflows/review.yml` chooses in
`REVIEW_MODEL` and `.pr_agent.toml` sets as `model` and `fallback_models`, and name both files as its callers, so that a
model added to or dropped from either file fails the gate until the table follows.

#### Scenario: A model PR Agent calls that the guardrail lacks fails the lint
- **WHEN** a git working tree holding a copy of the repository's table, templates, workflows, `.pr_agent.toml`,
  `Makefile` and `.gitignore` has an `openrouter/<provider>/<model>` the guardrail lacks added to `.pr_agent.toml`
- **THEN** `keyrotator lint` in that tree prints one finding, which names the model, then a line beginning
  `lint: 1 failed`, and the exit status is 1

#### Scenario: The guardrail follows both callers' settings
- **WHEN** a `<provider>/<model>` id is added to or dropped from `review.yml`'s `REVIEW_MODEL`, or from
  `.pr_agent.toml`'s `model` or `fallback_models` behind their `openrouter/`, and the guardrail's `models` do not follow
- **THEN** the unit suite fails and names that model

#### Scenario: A model no review calls fails the lint
- **WHEN** the guardrail in such a copy names a model neither file calls
- **THEN** `keyrotator lint` in that tree prints one finding, which names the model, then a line beginning
  `lint: 1 failed`, and the exit status is 1

### Requirement: The management key is a keychain item
The connection of the review key SHALL read OpenRouter's management key from the login keychain item the table names,
by service and account, and SHALL name no value file.

#### Scenario: The connection names a keychain item
- **WHEN** the table is loaded from the repository root
- **THEN** the connection `openrouter` names a workspace, a keychain service and the account `openrouter`, and no file

### Requirement: The key targets run the package's command
`make keys-<command>` SHALL run `uv run keyrotator <command>` for `list`, `validate`, `rotate`, `check`, `push`,
`verify`, `prune`, `cycle` and `align`, with `keys=` as its words (default `all`) and `force=1`, `overwrite=1`,
`drop=1` as `--force`, `--overwrite`, `--drop`. `make keys-guardrails` and `make keys-lint` SHALL run
`keyrotator guardrails` and `keyrotator lint` with no word and no flag.

#### Scenario: A rotation by force
- **WHEN** `make -n keys-rotate keys=openrouter force=1` runs
- **THEN** it prints `keyrotator rotate openrouter --force` run through `uv run`

#### Scenario: Every key by default
- **WHEN** `make -n keys-check` runs
- **THEN** it prints `keyrotator check all` run through `uv run`

#### Scenario: The lint target takes no word
- **WHEN** `make -n keys-lint keys=openrouter force=1` runs
- **THEN** it prints `keyrotator lint` run through `uv run`, with nothing after `lint`

### Requirement: The store targets run update and check
`make update-envs` SHALL run `keyrotator update` with `env=` and `names=` as its words, `make check-envs` SHALL run
`keyrotator check` with `env=` or `envs`, and `make github-env-<name>` SHALL run `keyrotator update github-<name>` for
each place whose store is GitHub and whose name starts with `github-`.

#### Scenario: One store from its file
- **WHEN** `make -n github-env-pr-review` runs
- **THEN** it prints `keyrotator update github-pr-review` run through `uv run`

#### Scenario: Every credential once
- **WHEN** `make -n check-envs` runs
- **THEN** it prints `keyrotator check envs` run through `uv run`

### Requirement: The local gate runs the lint on its own working tree
`make lint` SHALL run `keyrotator lint` after ruff and mypy, setting neither `KEYROTATOR_ROOT` nor `KEYROTATOR_CONFIG`,
so that lint checks the working tree `make` runs in, a worktree included, as 02's `core/lint` "lint reads the working
tree it runs in" states.

#### Scenario: The local gate runs the lint
- **WHEN** `make -n lint` runs
- **THEN** its last command is `uv run --python 3.13 keyrotator lint`, with no assignment before it and nothing after
  `lint`

### Requirement: CI runs the lint on every change
CI SHALL run `uv run keyrotator lint` in a job named `Key Table` on every pull request and push to `main`, whatever
files changed, reading no secret and naming no environment.

#### Scenario: A docs-only pull request still runs the lint
- **WHEN** `ci.yml` is read
- **THEN** the job `Key Table` has neither `needs` nor `if`, runs `uv run keyrotator lint`, names no `environment` and
  reads no `secrets.`

### Requirement: The main ruleset requires the lint
The `main` ruleset SHALL require the status check `Key Table`, so that a pull request whose table and workflows
disagree cannot merge.

#### Scenario: The ruleset requires the check
- **WHEN** the rules GitHub applies to the branch `main` are read
- **THEN** the contexts of their required status checks include `Key Table`
