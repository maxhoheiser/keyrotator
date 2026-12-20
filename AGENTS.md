# Agent Guide: keyrotator

## Project Overview

`keyrotator` is a **command-line tool and Python library** that keeps the keys of a repository in step: the value
files of a checkout (`.env.test`, `.env.github.<store>`), the stores they feed (GitHub environments and repository
variables, Deploybase, Scalingo, Railway), described in one `keyrotator.toml` per repository, and a ledger of the
keys (`.env.keys.json`: a name, a time and a salted digest of each key, never a key). It says when a key is due, tries a key, pushes it, verifies the stores, prunes the key it replaced, and makes
the keys a provider lets it make. It replaces `scripts/key_tool.py` and `scripts/rotate_keys.py`, which five
repositories copy today (res-microservices, post-dualezustellung-sdk, leikom-sdk, leikom-rpa, idwell-sdk). Public,
MIT, GitHub `maxhoheiser/keyrotator`.

**It never prints, logs or puts a key on a command line.** A value reaches a subprocess on its stdin or in a file the
call removes; a message names a key, a store, a step or a line number, never a value.

**Python**: 3.13 | **Package manager**: uv | **Build**: hatchling + hatch-vcs | **Lint/format**: ruff | **Types**: mypy
(strict) | **Tests**: pytest | **Commits**: commitizen | **Hooks**: pre-commit. **Releases**: GitHub tags and releases
only, never PyPI (the name there belongs to an unrelated project); a consumer runs
`uvx --from git+https://github.com/maxhoheiser/keyrotator@vX.Y.Z keyrotator` or pins the tag as a uv source.

---

## Project Documents (read before coding)

| Document | What it holds | Consult when |
|---|---|---|
| [Planning: scope, milestones and board](https://linear.app/maxhoh/document/planning-scope-milestones-and-board-ac3cdbf36fd8), the planning document of the Linear project [keyrotator](https://linear.app/maxhoh/project/keyrotator-f499c545a1b1) | Scope, definition of done, milestones, the **board** of OpenSpec changes (one change = one PR) with their dependencies and issues; a step's status is its issue's | Picking the next step; planning a new one (Linear) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The owner's decisions (D1–D10), the model, the TOML table, the connector names, the rotation stages, `keyrotator lint`, dependencies, distribution, the adopters, the open questions | Designing or touching any module; anything an OQ item covers: never guess one |
| [docs/TESTING.md](docs/TESTING.md) | Unit and live rules: fakes of the protocols and of `run`/`ask`/the keychain, generated values only, the on-demand live suite against sandboxes | Writing any test |
| [docs/VENDOR-FACTS.md](docs/VENDOR-FACTS.md) | Every fact about Infisical's names, AWS's stages, Railway, Scalingo, Deploybase, OpenRouter and GitHub that keyrotator relies on, each with its source URL | Every call to a vendor; a fact not there is an open question |
| [docs/WORKFLOW.md](docs/WORKFLOW.md) | The two loops: plan a change as the planner, implement it in a dmux worktree, gate, PR, review, archive | Starting any work; setting up a machine |
| `openspec/` | `changes/<id>/` (proposal, specs, design, tasks, the critic's review) for open steps; `specs/` the merged behaviour; `config.yaml` the rules every artifact follows; `schemas/spec-driven-review/` the artifacts and the review gate | Reading what a step must deliver; checking what the package guarantees today; `make specs` validates all of it |
| [README.md](README.md), [CHANGELOG.md](CHANGELOG.md) | How a consumer installs a tag; every breaking change with its replacement | A release, a breaking change |

---

## Rules for every session

**Safety**

- `main` is protected: never commit to it. Check `git branch --show-current` first and work on a `feature/*`, `fix/*`,
  `refactor/*`, `test/*`, `docs/*`, `ci/*`, `chore/*`, `perf/*` or `security/*` branch.
- Agents commit, push and open draft pull requests; only humans merge. Stay linear: `git rebase main`, then
  `git push --force-with-lease`; never `git merge`.
- **Once the implementer is fully finished** (every task done but the 🖐 ones, the gate green, everything pushed), it
  does all three, in this order: `gh pr ready <n>`; once CI is green, `gh pr comment <n> --body "/review"`; and the
  Linear issue to **In Review** (`linear-max` MCP). **A review costs money: one per pull request,** none for fix
  commits, a second only after a major rework. Details in "Feature lifecycle", step 6.
- **The first line of every pull-request description is its Linear issue, alone on the line, before any heading:**
  `Closes MAX-<n>`, or `Part of MAX-<n>` when the pull request does not finish the issue.
- Never read, print or copy a `.env`, `.env.test`, `.env.github.*` or other `.env*` file or the ledger
  `.env.keys.json`, in this repository or any other. **Never run a keyrotator command, or a sibling's key tool,
  against real value files or real stores**: they are the owner's. Tests use fakes and generated values only.
- Never guess an external API shape (GitHub, OpenRouter, a provider, the macOS keychain): read the vendor's
  documentation or source and record the fact with its URL in `docs/VENDOR-FACTS.md`; what no source states is an
  open question. A library's API (Pydantic, pytest, commitizen, hatch-vcs): its current documentation through
  `context7` (Tools), never memory.
- A credential in a diff, a log or a message: stop and flag it (Secrets).

**Code**

- A key's value never reaches output, a log line, an exception, a `repr` or a command line (Core Concepts).
- Keep it simple: no premature abstraction, no defensive handling of what cannot happen, validation only at the
  boundaries; Pydantic only at a boundary, once there is configuration to read (Code Philosophy).

**Quality**

- The gate is the command, never the agent's claim. One atomic commit per task, made as soon as the task passes the
  gate; never a state that breaks it.
- A hook that **rewrites** a file fails the commit: read the rewrite and `git add` it deliberately. A finding of a
  check is fixed, or answered in the repository's own configuration **with a written reason** (`zizmor.yml`,
  `.github/actionlint.yaml`, `.secrets.baseline`, `.gitallowed`); a check is never switched off and a commit never uses
  `--no-verify`.
- The hooks of ruff, mypy, commitizen, detect-secrets and zizmor run their tool from `uv.lock` (`uv run --frozen`),
  the version `make lint` and CI run; a dependency, an extra or a type stub is added with `uv add`, never in
  `.pre-commit-config.yaml`, which declares no `additional_dependencies`.
- Change a document in the pull request that changes what it states. This guide and `docs/` record what the code
  cannot tell: rules, reasons, traps. History belongs in `git log` or in a change's archive.
- A hand-back names what is left for a person: every 🖐 task, every `**Blocked:**` task with its question, and every
  Linear status the owner must set.

**The gate**, before every push:

```bash
make lint && uv run pytest tests/unit -q && make specs
uv run pre-commit run --all-files
```

---

## Code Structure

```
keyrotator/
├── __init__.py       # __version__ from the installed distribution; the public API arrives with the planned changes
└── py.typed
tests/unit/           # credential-free: the harness tests today, the package's tests as they arrive
├── test_package.py         # the package: __version__
├── test_repo_rules.py      # harness: the session settings, the dmux merge hook, .gitignore, the PR template
├── test_code_rules.py      # harness: the ruff families and their per-file ignores
├── test_commit_gate.py     # harness: the pre-commit hooks, the make targets, the commit scheme
├── test_ci_workflows.py    # harness: the workflows, the required checks, CD's proof and tag steps
├── test_classify_changes.py  # harness: the docs-only classifier
├── test_review_workflow.py # harness: the review on request and PR Agent
├── test_planner_guard.py   # harness: the planner's hook
├── test_validate_specs.py  # harness: make specs
├── test_post_review.py     # harness: the review's poster
└── test_release_docs.py    # harness: README.md and CHANGELOG.md
scripts/
├── post_review.py    # the review's poster (review.yml runs the base branch's copy)
├── validate_specs.py # make specs: strict OpenSpec validation plus the review record of every change
├── setup_git_secrets.sh
└── ci/classify-changes.sh   # docs-only pull requests skip Build Package and Unit Tests
env.examples/         # the templates of this repository's own GitHub stores: pr-review and the repository variables
openspec/             # changes, specs, config.yaml, schemas/spec-driven-review
```

No console script yet: the first change adds `keyrotator.cli:main`.

---

## Core Concepts

### A key is never shown
The tool reads keys and writes them, and nothing else sees them: no output, log line, exception message, `repr`,
progress line or command-line argument carries a value. A subprocess gets a value on its stdin; an error names the
key, the store, the step or the line number of a value file. A test proves it for every path that handles a value.

### The owner's files and stores are the owner's
The value files, the ledger, the login keychain and the GitHub stores of a real repository are touched only by the
owner, from a terminal. An agent never runs a command that opens one; a test builds its own under a temporary
directory and talks to fakes at the boundary.

### Generic
The package knows no repository: the five that copy the tool today describe their own keys, stores and templates.
A name of one of them hard-coded in the package is a defect.

### Vendor facts
Every fact about an external API is an entry of `docs/VENDOR-FACTS.md` with the URL of its source. A shape no source
states is an open question, asked or probed, never guessed.

---

## Development Environment

```bash
make install         # uv venv + sync + editable install
make prepare         # install + pre-commit hooks and their environments + git-secrets patterns
make format          # ruff format + ruff check --fix + mypy
make lint            # ruff check + ruff format --check + mypy
make lint-workflows  # actionlint + zizmor over .github/workflows/ (Pre-commit runs both on every PR)
make specs           # scripts/validate_specs.py: openspec validate --all, strict, plus every review.md's record
make test            # pytest tests/ -v
make build           # wheel + sdist -> dist/
make publish-test    # twine check of dist/; nothing is uploaded anywhere
```

On the owner's machine `cat` is `bat`, `ls` is `eza`, the shell has `noclobber` and `rm`/`cp` prompt: use `/bin/cat`,
`/bin/ls`, `>|`, `/bin/rm -f` and `/bin/cp -f`.

---

## Tools

| Tool | Use |
|---|---|
| `context7` (MCP) | The current documentation of a library: Pydantic, pytest, commitizen, hatch-vcs, uv. Prefer it over memory whenever a method name, a parameter or a return type is uncertain |
| `gh` | Pull requests, checks, comments. Every text goes through a file (Text on GitHub) |
| `linear-max` (MCP) | The plan and the issue of a change: read the planning document and the issue, add a new step's row and issue, set In Review. Not connected in a session: say so in the hand-back |
| The sibling checkouts `../../RES/{hausmeister,post-dualezustellung-sdk,leikom-sdk,leikom-rpa,idwell-sdk}` | Read-only: the key tool this package replaces (`scripts/key_tool.py`, `scripts/rotate_keys.py` and their tests). Never edited from here; never open a value file or a ledger of theirs |

---

## Branch & Git Workflow

**Never push to `main`.** All changes reach `main` exclusively through PRs. One step of the board = one OpenSpec
change = one branch = one PR; a change whose tasks wait for an answer lands in more than one PR and is archived after
the last.

### Feature lifecycle (follow every time)

1. **Sync + check merges**: `git checkout main && git pull`, then `gh pr list --state merged`. For every PR merged
   since the last check, a change whose tasks are all done is archived with `/openspec-archive-change <id>`. Confirm
   the next step's dependencies (the board, the issue's blocked-by relations) are merged.
2. **Branch** from `main`: `<prefix>/<desc>` (a planned step uses its change id), push with `-u origin`.
3. **Implement in atomic commits, committed as you go**: one logical change per commit, made as soon as that unit
   passes the gate. Never a catch-all commit at the end, never finished units sitting uncommitted.
4. **Commit messages via commitizen**: `<Prefix>: <imperative summary>` ≤ 72 chars, prefixes
   `Feature: Fix: Refactor: Test: Docs: CI: Chore: Perf: Security:`. The `commit-msg` hook runs `cz check`. No
   trailers, no footers (Authorship). A `!` after `Feature`, `Fix`, `Perf` or `Security` (`Feature!: rename the push
   command`) marks a break of the public contract and bumps the **major** version; never after a housekeeping prefix
   (the hook rejects `Refactor!:`). No `!` reaches `main` before `v0.1.0` exists.
5. **Validate** before pushing: the gate.
6. **Open the PR as a draft**: `gh pr create --draft --base main --body-file <file>` with the template sections;
   title in commit-message format, no `sp-<n>` and no `MAX-<n>` in it. A title with `!` also adds every removal,
   rename or changed default a consumer sees to [CHANGELOG.md](CHANGELOG.md) under `## Unreleased` / `### Breaking`
   ("old → new"); the archive pull request dates that section with the tag CD cut (`tests/unit/test_release_docs.py`
   pins the format; CD never writes the file).
   **Hand it to review once fully finished, never before** (every task ticked but the 🖐 ones, the gate green, all
   pushed): (1) `gh pr ready <n>`, which starts PR Agent's description; (2) once CI is green on that commit,
   `gh pr comment <n> --body "/review"` (`.github/workflows/review.yml`; `/review-complex` is the owner's call, never
   an agent's); (3) the issue to **In Review**. **One review per pull request: a review costs money**; a second only
   after a major rework, and the hand-back says so. Address the review from its summary comment (`<!-- pr-review -->`
   by `github-actions`): fix or answer each finding in further commits, reply in its thread, resolve a thread only for
   a finding you fixed.
7. **After merge**: delete the branch, return to step 1. The Linear issue closes by itself with the merge of the pull
   request that says `Closes MAX-<n>`.

### Releases

CD (`.github/workflows/cd.yml`) tags `vX.Y.Z` on `main` from the merged titles (`Feature:` minor, `Fix:`/`Perf:`/
`Security:` patch, a `!` major; the rest releases nothing) and attaches the wheel and the sdist to a GitHub release.
**Never PyPI.** It holds every release while the repository variable `RELEASES_ENABLED` is not `true`, releases only
a commit whose code a green CI run tested (walking back through docs-only commits), installs the built wheel with
the hash-locked runtime dependencies in a clean environment and checks its version before the tag, and pushes the
tag only while the tested commit still heads `main`. `tests/unit/test_ci_workflows.py` pins all of it.

### Linear: the plan and the board

The Linear project [keyrotator](https://linear.app/maxhoh/project/keyrotator-f499c545a1b1) (workspace `maxhoh`, team
`MAX`) holds the plan: its planning document [Planning: scope, milestones and board](https://linear.app/maxhoh/document/planning-scope-milestones-and-board-ac3cdbf36fd8)
(scope, definition of done, the milestones **M0 Core, M1 Connectors, M2 Release, M3 Adoption**, the board of steps
with their dependencies and issues) and one issue per step. The repository keeps no board: a step's status is its
issue's. Read the document with the `linear-max` MCP (`get_document`); a session without it takes the row it needs
from the request or asks the owner.

- **One issue per OpenSpec change**, labelled `Spec` and titled `<number> · <title>` (`01 · Check command`). A step
  only a person can do is an issue labelled `Human`, an owner decision one labelled `Decision`. A dependency is a
  blocks / blocked-by relation, never a parent issue.
- **The first line of every pull-request description is its Linear issue** (`Closes MAX-<n>` or `Part of MAX-<n>`).
  Never write `Closes` in a planning or archive pull request: any magic word closes the issue on merge. PR Agent's
  describe may move the author's text: read the body back and check that the line is still first.
- **The link moves the issue by itself**: pull request open → In Progress, merged → Done. **In Review is the one
  status set by hand** (`save_issue`, `state: "In Review"`); a session without the MCP names the issue and "set In
  Review" in its hand-back.
- A new change gets its row on the board and its issue in the same step, both added by the session that opens its
  `docs/plan-<id>` pull request.

### Spec-driven workflow (OpenSpec + dmux)

Step-by-step guide: [docs/WORKFLOW.md](docs/WORKFLOW.md). Every open step of the board is an **OpenSpec change**
`openspec/changes/<id>/` of the schema `spec-driven-review`: `proposal.md`, `specs/<capability>/spec.md`,
`design.md`, `tasks.md` (ending in a Scenario coverage table) and `review.md`, the verdict of the critic
(`factory-core:critic`) written in a fresh context; apply starts only on `VERDICT: APPROVE`, and `make specs` fails
while a review no longer records the plan as it is. Archiving a merged change moves its delta specs into
`openspec/specs/`.

[OpenSpec](https://github.com/Fission-AI/OpenSpec) **2.3.0** (the Makefile's pin; `npm i -g @fission-ai/openspec@2.3.0`)
delivers **skills**: `.agents/skills/openspec*/`, linked from `.claude/skills/` and read by OpenCode from
`.agents/skills/`. They are generated: never edit them; `openspec update` refreshes them. [dmux](https://dmux.ai)
runs one worktree per change. Claude Code is the default agent, OpenCode the alternative.

Roles are enforced by permissions, not by prompts:

- **Implementer**: a plain `claude` session in a dmux worktree, `/openspec-apply-change <id>`. `.claude/settings.json`
  gives it the git workflow without prompts, switches attribution off, and denies `gh pr merge`, the merge calls of
  `gh api`, `git merge`, `rm -rf` and reading `.env*` in every session of this repository.
- **Planner**: `claude --agent planner`, `/openspec-propose` or `/openspec-update-change <id>`. It may edit only
  `openspec/**` and run only `openspec`, `make specs` and read-only git (hook `.claude/hooks/planner-guard.py`,
  pinned by `tests/unit/test_planner_guard.py`); a new change ends with the critic's `review.md`.
- **Reviewer**: `claude --agent reviewer`, plan mode, read-only; a local review against the change and these rules.
  It is not the `/review` comment on GitHub.

OpenCode carries the same roles in `.opencode/agents/*.md`. Never override `permissionMode` or `defaultAgent` of
`.dmux.defaults.json` in `~/.dmux.global.json`: global settings silently win.

### Authorship — never disclose AI involvement

Nothing in this repository or on GitHub may reveal that code, commits, PRs, reviews, or docs were produced with an AI
assistant: no `Co-Authored-By` trailers naming AI tools, no "Generated with …" footers or 🤖 markers, no mention of
AI, assistants or agents in commit messages, PR titles or bodies, review comments, code comments, docstrings or
documentation. Commits are authored solely by the configured git user; PR descriptions are written in neutral,
first-person-plural voice. The review on request holds to the same rule: `scripts/post_review.py` refuses to post a
comment that names a model, a tool or a cost.

### Secrets

Credentials live only in the owner's value files (`.env*`, gitignored) and the ledger; this repository's own CI
keys live in GitHub stores filled from `env.examples/`. **No secret value is committed, a test's or an example's
included**: a test generates the key, the password or the token it needs at run time, and a spec, a task or a
document names such a value by its role ("a generated key"). pre-commit runs `detect-secrets` against
`.secrets.baseline` and `git-secrets` with the patterns of `scripts/setup_git_secrets.sh` (allowlist `.gitallowed`);
the `Pre-commit` job of CI runs them on every pull request. A finding is answered by removing the value or rewording
the line, never by a baseline entry for a real key; the baseline takes only a value that is no secret, named with its
reason in the pull request. If you see a credential in any diff, stop and flag it.

### Text on GitHub — PR bodies, comments, review replies

Every piece of text that reaches GitHub goes through a **file**, never through a shell substitution:

1. Write the Markdown to a file first, with the Write tool or `/bin/cat > file <<'EOF'`. Never bare `cat`: it is
   aliased to `bat` here, which wraps what it prints in a frame and ANSI colour codes.
2. Post it with the file option: `gh pr create --body-file <file>`, `gh pr edit <n> --body-file <file>`,
   `gh pr comment <n> --body-file <file>`, `gh api … -F body=@<file>`. Short literal strings (`--body "/review"`) are
   the only exception.
3. Read it back (`gh pr view <n> --json body -q .body`): no escape sequence (`\x1b`, `^[[`), no `STDIN` label or
   box-drawing frame you did not put there. A corrupted body is replaced at once with `--body-file`.

---

## Writing Tests

1. **Unit tests** under `tests/unit/` need no credential and no network. A value file, a ledger, a template or a key
   a test needs is generated in the test under its temporary directory; no key, real or made up, is committed.
2. **Fakes at the boundary only**: GitHub, a provider and the keychain are faked where the package calls them (a
   subprocess, an HTTP request); the package's own code is never patched. A test never reads the owner's value
   files, the ledger or the keychain and never calls a real store.
3. Every path that handles a value has a test that the value reaches no output, log, exception or command line.
4. A wire fixture of an external API is copied from the vendor's documentation, named after its `docs/VENDOR-FACTS.md`
   entry, never invented.
5. A docs-only PR skips `Build Package` and `Unit Tests` (`scripts/ci/classify-changes.sh` holds the list). A unit
   test that starts reading a file on that list moves it to code in the same PR and extends
   `tests/unit/test_classify_changes.py`. `.claude/settings.json`, `.dmux-hooks/` and the pull-request template are
   code for that reason: `tests/unit/test_repo_rules.py` reads them.
6. **The coverage floor is 90 %** of the lines and branches of `keyrotator/` (`fail_under` of `pyproject.toml`). CI's
   `Unit Tests` and `make test-cov` measure it over the whole unit suite; pytest's `addopts` measure nothing, so a run
   of one test file never fails on it. It never falls: a change below it adds tests in its own pull request. A pull
   request that lowers `fail_under` changes this item in the same commit, with the new number and its reason in one
   sentence; this item is the one place a lowering is recorded.

---

## Code Philosophy

- **Keep it simple**: one function, one responsibility; three similar lines are better than a forced base class. No
  speculative features, no defensive handling of what cannot happen: trust internal code and validate only at the
  boundaries (the caller's input, a value file, a provider's answer).
- **Pydantic at a boundary only**, once there is configuration or an answer to read; plain types inside.
- **One path to each store and provider**: every call to GitHub or a provider goes through one place, so the rule
  that a value never reaches a command line is kept once.
- **No inline comments** unless a non-obvious invariant or a vendor quirk needs one.
- **Docstrings** on every public name of the package, in the Google layout (ruff's `D` rules; `D105` and `D107`
  ignored; tests, scripts and hooks exempt). A docstring says what the signature cannot.
- **No private attribute of a library** in the package. **No `print()`** outside the CLI's one output path.
- **The rules are ruff's, not a reader's**: `pyproject.toml` selects the families a key-handling package needs
  (`S` a process or an opener, `T20` a print, `BLE` a swallowed failure, `DTZ` a naive time, `PGH` a suppression
  without its code, and bugs and dead weight). An exception is a per-file ignore under a comment line giving its
  reason, or one `# noqa: <code>` with its reason in the comment line above. `tests/unit/test_code_rules.py` fails
  on a per-file ignore without its comment, and `PGH004` refuses a `noqa` that names no code.
