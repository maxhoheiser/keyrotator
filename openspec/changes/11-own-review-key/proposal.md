## Why

This repository's two reviews (`.github/workflows/review.yml` and `pr_agent.yml`) call their models with the OpenRouter
key `OPENROUTER_KEY` of the GitHub environment `pr-review`. Today a person makes that key and sets it with `gh secret
set` (Linear MAX-4, label `Human`): nothing holds it to a guardrail, says when it is due, proves that the environment
holds it, or deletes the one it replaced. The five repositories keyrotator replaces do all of that with the key tool's
OpenRouter provider (post-dualezustellung-sdk: `REVIEW_GUARDRAIL` of 50 USD a month and four models, `make keys-*`,
`test_key_table.py`); keyrotator, which replaces that tool, describes its own key nowhere. Its own key is also the
first table keyrotator runs for real, from TOML, before any consumer adopts it (ARCHITECTURE §11), and
`keyrotator lint` (§8) has no repository to run in until one has a table.

Board step **11** (`11-own-review-key`, Linear **MAX-14** "11 · keyrotator's own review key", milestone **M2 Release**).
It depends on **02** (MAX-6: the table, the command and lint, whose `core/lint` requirement "lint reads the working tree
it runs in" gives `make lint` a worktree's own table) and on **00** (MAX-18: `make lint`'s three commands and the
required check `Dependency Audit`) on `main`; it replaces the by-hand key of **MAX-4** and blocks
**10** (MAX-15, which adds the place `live` to this table) and **12** (MAX-16). ARCHITECTURE §12 **OQ-5**: the owner
decided on 2026-12-19 that the review key lives in an OpenRouter workspace of keyrotator's own; making it, its
management key and naming both stays the owner's (🖐 1.1).

## What Changes

- `keyrotator.toml` at the root: `[settings] name = "keyrotator"`, which 02's `core/table` requires of a table with a
  guardrail; the places `github-pr-review` (`.env.github.pr-review` → GitHub environment
  `pr-review`) and `github-repository` (`.env.github.repository` → the repository's variables); the connection
  `openrouter` (keyrotator's own workspace and the keychain item of its management key, named by the owner in 1.1); the
  guardrail `review` named `keyrotator-review`, 50 USD a month, naming exactly the four models the two workflows call
  (`z-ai/glm-5.3`, `anthropic/claude-fable-5.2` from `review.yml`; `anthropic/claude-haiku-5.5`,
  `anthropic/claude-sonnet-5.5` from `.pr_agent.toml`); the key `openrouter`, base `keyrotator-review`, made by the
  OpenRouter provider under that guardrail into `OPENROUTER_KEY` of `.env.github.pr-review`.
- `Makefile`: `keys-list`, `keys-validate`, `keys-rotate`, `keys-check`, `keys-push`, `keys-verify`, `keys-prune`,
  `keys-cycle`, `keys-align` with the words and flags of post-dualezustellung-sdk's targets (`keys=`, `force=1`,
  `overwrite=1`, `drop=1`); `keys-guardrails` and `keys-lint` without a word or flag; `update-envs`, `check-envs`,
  `github-env-pr-review` and `github-env-repository` (`env=`, `names=`); each `uv run keyrotator <command>`.
  `make lint` also runs `keyrotator lint`, after 00's `ruff check`, `ruff format --check` and mypy; it checks the
  working tree it runs in, a dmux worktree included.
- CI: a job `Key Table` in `ci.yml` that runs `uv run keyrotator lint` on every pull request and push, reads no secret
  and always runs; `tests/unit/test_ci_workflows.py` counts it among the required checks. 🖐 The owner adds `Key Table`
  to the `main` ruleset's required checks.
- `tests/unit/test_own_keys.py`: the table parsed from the repository root (its name, its two places, the review key
  under its guardrail, the keychain connection); `keyrotator lint` passing on the repository and finding a model added
  to a caller or to the guardrail in a git copy of it; `keyrotator targets openrouter`, through `cli.main` with 02's
  `seams` fixture, naming the key's store; the guardrail's models equal to `review.yml`'s `REVIEW_MODEL` ids and
  `.pr_agent.toml`'s `model` and `fallback_models`; and the line each make target prints under `make -n`.
- `.pr_agent.toml`: its comment `openrouter/<provider>/<model-id>` is reworded, so the only `openrouter/` references
  lint reads there are the two models PR Agent is set to (design.md D3).
- `docs/TESTING.md` §1 already holds the line on harness tests of the repository's own configuration (they read
  tracked files and run `git`, `make -n` and keyrotator's `lint` and `targets`, never a value file): it landed with
  this change's planning pull request, and the implementation leaves the file alone.
- `AGENTS.md` gains a "Keys" section adapted from post-dualezustellung-sdk's: the table, the review key and its
  guardrail, the management key in the login keychain, the targets, which commands an agent may run (`lint`, `targets`,
  `envs`, which read no value) and which are the owner's, and the first-time steps. `docs/WORKFLOW.md` names eight
  required checks: 00's seven and `Key Table`.
- 🖐 OQ-5: the owner makes keyrotator's workspace and its management key, stores the key in the keychain and names
  both; then sets up the key once: `make keys-guardrails`, `make keys-rotate keys=openrouter force=1`,
  `make keys-check`, `make keys-push`, `make keys-verify`, and deletes the hand-made key of MAX-4 at OpenRouter,
  which `prune` does not reach.
- Not **BREAKING**: no public name, command or file format of the package changes.

## Capabilities

### New Capabilities
- `delivery/own-keys`: this repository's own keys: its `keyrotator.toml` (its two places, the review key under a
  guardrail of exactly the workflows' models), the management key's home, the `make keys-*` targets, `make lint` on
  its own working tree, the `Key Table` check in CI and the ruleset.

### Modified Capabilities
- none. `core/table`, `core/cli` and `core/lint` (02) are used as they are.

## Impact

- New: `keyrotator.toml`, `tests/unit/test_own_keys.py`. Changed: `Makefile`, `.github/workflows/ci.yml`,
  `.pr_agent.toml` (one comment), `tests/unit/test_ci_workflows.py`, `AGENTS.md`, `docs/WORKFLOW.md`,
  `docs/ARCHITECTURE.md` §11 and §12, `CHANGELOG.md`. No module of `keyrotator/` changes; `env.examples/` stays as it
  is (both templates already name what the table needs).
- External systems: none in CI or in a test: `keyrotator lint` reads the table, the templates, the workflows,
  `.pr_agent.toml` and the Makefile and asks `git check-ignore`, never a value; the tests start only `git`, `make -n`
  and keyrotator's `lint`, and run `targets` in-process on fakes of 02's four seams. The owner's 🖐 steps reach
  OpenRouter (`/api/v1/keys`, `/api/v1/guardrails`, `/api/v1/key`; VENDOR-FACTS §6), the GitHub environment `pr-review`
  through `gh` (§7), the `main` ruleset's rules through `gh api` (design.md, Vendor calls), the login keychain through
  keyring (ARCHITECTURE §9, OQ-2) and the value files of the main checkout.
- GitHub: the `main` ruleset gains the required check `Key Table` (🖐). No new secret or variable.
- Open questions: **OQ-5** is decided (a workspace of keyrotator's own); its names come from 🖐 1.1, and tasks 2.2, 2.3,
  3.1, 3.2 and 5.1 and section 4 are **Blocked** until then. **OQ-2** (01) decides whether keyring reads the item
  without a second prompt; this change uses the connection as 01 built it.
- Linear: the pull request opens with `Closes MAX-14`; MAX-14 blocks MAX-15 and MAX-16. The owner closes the `Human`
  issue MAX-4 once 4.3 has deleted its key.
