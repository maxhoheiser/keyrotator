## Context

See proposal.md, Why. What exists today, read in this repository:

| Item | Where | Holds |
|---|---|---|
| The reviews' key | `pr_agent.yml` and `review.yml`, job `environment: pr-review`, `secrets.OPENROUTER_KEY` | one secret of one environment |
| The models they call | `review.yml` line 108: `z-ai/glm-5.3` (`/review`), `anthropic/claude-fable-5.2` (`/review-complex`); `.pr_agent.toml`: `openrouter/anthropic/claude-haiku-5.5`, fallback `openrouter/anthropic/claude-sonnet-5.5` | four models |
| Templates | `env.examples/env.example.github.pr-review` (`# secret` `OPENROUTER_KEY`), `env.examples/env.example.github.repository` (`# variable` `#RELEASES_ENABLED=true`, read by `cd.yml`) | two stores |
| Ignored files | `.gitignore`: `.env*` (templates excepted), `.env.keys.json`, `keyrotator.local.toml` | value files, ledger |
| Required checks | `tests/unit/test_ci_workflows.py` `REQUIRED_CHECKS`: seven names once 00 has added `Dependency Audit`, every job of `ci.yml` but `Changes` | the `main` ruleset |
| Model ids outside the settings | `review.yml` lines 9–10 (header comment, bare ids); `.pr_agent.toml` line 9 (comment `openrouter/<provider>/<model-id>`) and line 15 (`no_temperature_models`, bare) | text lint reads too (D3) |

What 02 delivers and this change uses unchanged:

- `keyrotator.toml` with settings, places, keys, connections and guardrails (ARCHITECTURE §5, 02's `core/table`),
  read by `table.parse(text) -> Table` and built by `table.build(table, root, seams) -> Config`. `table.Seams` is a
  frozen dataclass of four required fields and no default, `runner`, `ask`, `keychain` and `clock`; the real ones are
  made by `cli.console`, the console script's entry, alone, which calls `cli.main(argv, *, seams)`, and every test hands
  in fakes (02 Decision 6). `settings.name` has no
  default, and a table with a guardrail must give it (`core/table` "Settings take their defaults", scenario "A
  guardrail without the repository's name").
- Two roots. Every command but `lint` reads the main checkout (`core/table` "The table of the steps is found at the
  root of the main checkout"). `keyrotator lint` reads the working tree it runs in: 02's `core/lint` requirement "lint
  reads the working tree it runs in" takes its root from `git rev-parse --show-toplevel`, `KEYROTATOR_ROOT` does not
  move it, and its scenario "lint in a worktree reads the worktree's table" proves that in a dmux worktree it checks
  the branch's own files (02 Decision 11). ARCHITECTURE §5.1 still names the main checkout for every command; 02's
  task 8.1 corrects it, citing that requirement.
- The `keyrotator` command with every command and flag of the key tool (§2, 02's `core/cli`), and lint's checks (§8,
  02's `core/lint`), which read no value file.

From 01: the GitHub store, the OpenRouter provider and guardrail, and the keychain connection through keyring (§9,
OQ-2).

The model of this change is post-dualezustellung-sdk's half of the key tool: `scripts/rotate_keys.py` (its
`REVIEW_GUARDRAIL`, the key `openrouter` into `OPENROUTER_KEY` of `.env.github.pr-review`), its Makefile targets and its
AGENTS.md "Keys" section, read and never run.

## Goals / Non-Goals

**Goals:** the review key made, checked, pushed, verified and pruned by keyrotator from TOML; the guardrail held to the
models the reviews call; `keyrotator lint` failing a pull request, and the local gate of a worktree, whose workflows and
table disagree; the same make targets the owner uses in the five repositories.

**Non-Goals:** a change of any module of `keyrotator/`; a new template (both exist); running a command against the
owner's files or stores from an agent; the live suite's place and keys (10's task 4.1: this change blocks 10, Linear
MAX-14 blocks MAX-15); a release (12).

## Decisions

### D1. The table, in ARCHITECTURE §5.2's shape

```toml
[settings]
name = "keyrotator"

[connections.openrouter]
type = "openrouter"
workspace = "<the owner's, 1.1>"
keychain = { service = "<the owner's, 1.1>", account = "openrouter" }

[places.github-pr-review]
file = ".env.github.pr-review"
store = { type = "github", environment = "pr-review" }

[places.github-repository]
file = ".env.github.repository"
store = { type = "github" }

[guardrails.review]
name = "keyrotator-review"
monthly_usd = 50
models = ["z-ai/glm-5.3", "anthropic/claude-haiku-5.5", "anthropic/claude-sonnet-5.5", "anthropic/claude-fable-5.2"]
called_in = [".pr_agent.toml", ".github/workflows/review.yml"]

[keys.openrouter]
base = "keyrotator-review"
provider = { type = "openrouter", connection = "openrouter", guardrail = "review" }
targets = [{ file = ".env.github.pr-review", variable = "OPENROUTER_KEY" }]
```

The field names are §5.2's as 02's `core/table` states them: a GitHub store that names nothing is the repository's
variables; a guardrail takes `name`, `monthly_usd` (a positive integer), `models` and `called_in`; `[settings] name`
has no default, and a table with a guardrail must give it ("Settings take their defaults"), so this table names
`keyrotator`. 02's lint then requires the guardrail's name to begin with `keyrotator-` and the key's `base` to equal
that name (`core/lint` "An OpenRouter key and its guardrail say whose they are"); the default base, the key's name
`openrouter`, would fail, so `base` is written out. The name is the table's, not a directory's, so the copy under
`tmp_path` (D9) and a worktree in a directory of any name lint alike. Where 02 as merged spells a field differently,
the table follows 02, and the table loader and `keyrotator lint` prove it. Each place's template follows §5.3's
default (`.env.github.pr-review` → `env.example.github.pr-review`).

- *Rejected:* keeping the key by hand (MAX-4). It is the case keyrotator exists to end, and it leaves `lint` without a
  table to run on.

### D2. A place for every template, the repository's variables included (ARCHITECTURE §8)

`keyrotator lint` requires every template of `env.examples/` to belong to a place and every variable a workflow reads to
be a template line under `# variable`. `cd.yml` reads `vars.RELEASES_ENABLED` without an environment, so the repository's
variables are the place `github-repository` although no key lives there. The table has these two places and no other;
the place `live` and its by-hand keys are 10's (its task 4.1 needs 11 on `main`, and Linear records MAX-14 blocking
MAX-15), so this change writes no branch for them.

- *Rejected:* adding `live` here when 10 merged first. The order is fixed by the Linear relation, and the branch would be
  work no scenario of this change covers.

### D3. The guardrail: 50 USD a month and exactly the four models (ARCHITECTURE §8; VENDOR-FACTS §6)

The name `keyrotator-review` begins with `settings.name` and a hyphen, as 02's lint requires of every guardrail and its
key's base, because a workspace lists every key and guardrail in it ("An OpenRouter key and its guardrail say whose they
are"). 50 USD a month is the budget of the five repositories' review keys (post-dualezustellung-sdk and leikom-sdk
`REVIEW_GUARDRAIL`); the owner confirms it in 1.1. The models are the four of the Context table, and `called_in` names
the two files that call them. 02's lint holds each model of the guardrail to a mention in one of those files and each
`openrouter/<provider>/<model>` they name to the guardrail (`core/lint` "A guardrail names the models its callers
call"; 02 Decision 13 reads a reference as `\bopenrouter/([A-Za-z0-9._-]+/[A-Za-z0-9._:-]+)` and a mention as any
occurrence of the id in the file's text). That leaves two gaps:

- `review.yml` writes its models bare (`z-ai/glm-5.3`), so lint never sees a model added there.
- A model dropped from a setting stays mentioned: `review.yml`'s header comment (lines 9–10) and `.pr_agent.toml`'s
  `no_temperature_models` (line 15) still name it, so lint passes.

`test_the_guardrail_names_exactly_the_models_the_two_files_call` closes both by reading the settings themselves and
requiring the guardrail's `models`, as a set, to equal the models the two files call (D9):

- `review.yml`, read with PyYAML: the quoted strings of `jobs.review.env.REVIEW_MODEL` that match `<provider>/<model>`
  in full, `[A-Za-z0-9._-]+/[A-Za-z0-9._:-]+` (02's reference pattern behind `openrouter/`), which needs a character
  before the `/` and so takes no id with a leading `/`: `'/review-complex'` of the same expression is none. There must
  be exactly two, one for `/review` and one for `/review-complex`, so a reader that finds none fails.
- `.pr_agent.toml`, read with `tomllib`: `config.model` and every item of `config.fallback_models`, each of which must
  begin with `openrouter/`, which is removed. Comments and `no_temperature_models` are no part of it.

A model on one side only is named in the failure. A model changes in the pull request that changes the workflow.

**The comment trap.** `.pr_agent.toml` line 9 reads `through OpenRouter (openrouter/<provider>/<model-id>)`, and lint
reads comments as it reads settings. 02's pattern as planned finds no reference there, `<` being none of its
characters; a pattern as merged that accepted it would report `<provider>/<model-id>` as a model the guardrail lacks, and the positive control,
`test_the_repository_passes_its_own_lint` and `Key Table` would fail at once, leaving the implementer to choose which
side to fix. This change gives way: task 2.1 rewords the comment so that it holds no `openrouter/` followed by a
placeholder, and the only `openrouter/` references the file holds are its `model` and `fallback_models` lines.

- *Rejected:* dropping "or dropped from" from the requirement. A model dropped from a workflow and left in the
  guardrail stays allowed with nothing calling it, which is what the guardrail exists to prevent.
- *Rejected:* asking 02 to exclude `<` and `>` from a model id. Its pattern already does as planned; the comment is
  this repository's, and one reworded line binds no adopter to a property of one comment.

### D4. The review key lives in a workspace of keyrotator's own (OQ-5)

The owner decided on 2026-12-19: keyrotator's review key and its guardrail live in an OpenRouter workspace of
keyrotator's own. The table is public (ARCHITECTURE D2 and its preamble), so it names no workspace of a consumer; in a
workspace of its own, keyrotator's keys and guardrails are listed apart from any consumer's. It is not the live suite's
sandbox workspace either (TESTING §3: a sandbox holds nothing anyone else uses, and every review uses this key).

What stays the owner's (🖐 1.1, OQ-5): make the workspace; make a management key scoped to it, read/write, with an end
date (VENDOR-FACTS §6: a management key is scoped to the organization or one workspace, its scope and end fixed at
creation); store it in the login keychain under a service of the owner's choosing and the account `openrouter`
(ARCHITECTURE §9: keyring's `get_password(service, account)`); and name the workspace and the service. Both names are
identifiers, no secret, and become public with the table; they say nothing beyond keyrotator. Task 2.2 is **Blocked**
until 1.1 gives them, and every task that needs the table with it (tasks.md).

- *Rejected:* the workspace the five repositories share. Its name is a consumer's and would stand in a public table.
- *Rejected:* the two names in the git-ignored `keyrotator.local.toml`. `.gitignore` lists that file, but no section of
  ARCHITECTURE and no planned change defines it; with a workspace of its own the names hide nothing worth hiding.

### D5. The targets run the checkout's own code (`uv run keyrotator`)

Before 12 no tag exists, so `uvx --from git+…@vX.Y.Z` has nothing to install. `uv run keyrotator` runs the code of the
checkout it is called in, so the owner runs the targets in the main checkout on an up-to-date `main`, which every merge
has reviewed and tested; AGENTS.md "Keys" says so. Every command but `lint` acts on the main checkout's files (§5.1)
whichever checkout's code runs it, which is why those targets are the owner's alone. `lint` reads no value and its own
working tree (Context), so the gate runs it everywhere.

### D6. The targets mirror post-dualezustellung-sdk's (its Makefile, "The keys of the test runs and the reviews")

```make
KEYROTATOR := uv run --python $(PYTHON_VERSION) keyrotator
GITHUB_ENV_TARGETS := github-env-pr-review github-env-repository
KEY_TARGETS := keys-list keys-validate keys-rotate keys-check keys-push keys-verify keys-prune keys-cycle keys-align
$(KEY_TARGETS):  ; @$(KEYROTATOR) $(subst keys-,,$@) $(or $(keys),all) $(if $(force),--force) $(if $(overwrite),--overwrite) $(if $(drop),--drop)
keys-guardrails: ; @$(KEYROTATOR) guardrails
keys-lint:       ; @$(KEYROTATOR) lint
update-envs:     ; @$(KEYROTATOR) update $(env) $(names)
check-envs:      ; @$(KEYROTATOR) check $(or $(env),envs)
$(GITHUB_ENV_TARGETS): ; @$(KEYROTATOR) update $(subst github-env-,github-,$@) $(names)
```

The same words and flags as the key tool's targets, so the owner's habits carry over. Words and flags go to the nine
targets of `KEY_TARGETS` alone: `keys-guardrails` and `keys-lint` take none, because 02's `lint` refuses any word
("A word", exit 1) and `guardrails` takes none in the key tool. Which command takes which flag is the CLI's to say
(02's `core/cli`, "Each command takes its own flags"); the Makefile passes them through. `keys-lint` is new because
`lint` is new, and §8's check "every `make keys-*` target is a command" holds for all eleven. The comment block above
them names each target in one line, as post-dualezustellung-sdk's does.

`make -n <target>` prints each recipe line (GNU make, "Instead of Executing Recipes"), with the spaces an empty
`$(if …)` leaves; the target tests compare each line with runs of spaces collapsed to one and trailing spaces dropped.
With `PYTHON_VERSION := 3.13` the expected lines are:

| Command | Printed line |
|---|---|
| `make -n keys-list` | `uv run --python 3.13 keyrotator list all` |
| `make -n keys-validate` | `uv run --python 3.13 keyrotator validate all` |
| `make -n keys-rotate keys=openrouter force=1` | `uv run --python 3.13 keyrotator rotate openrouter --force` |
| `make -n keys-check` | `uv run --python 3.13 keyrotator check all` |
| `make -n keys-push keys=openrouter overwrite=1` | `uv run --python 3.13 keyrotator push openrouter --overwrite` |
| `make -n keys-verify keys=openrouter` | `uv run --python 3.13 keyrotator verify openrouter` |
| `make -n keys-prune keys=openrouter` | `uv run --python 3.13 keyrotator prune openrouter` |
| `make -n keys-cycle keys=openrouter force=1 overwrite=1` | `uv run --python 3.13 keyrotator cycle openrouter --force --overwrite` |
| `make -n keys-align drop=1` | `uv run --python 3.13 keyrotator align all --drop` |
| `make -n keys-guardrails keys=openrouter force=1` | `uv run --python 3.13 keyrotator guardrails` |
| `make -n keys-lint keys=openrouter force=1` | `uv run --python 3.13 keyrotator lint` |
| `make -n update-envs env=github-pr-review names=OPENROUTER_KEY` | `uv run --python 3.13 keyrotator update github-pr-review OPENROUTER_KEY` |
| `make -n check-envs` | `uv run --python 3.13 keyrotator check envs` |
| `make -n check-envs env=github-pr-review` | `uv run --python 3.13 keyrotator check github-pr-review` |
| `make -n github-env-pr-review` | `uv run --python 3.13 keyrotator update github-pr-review` |
| `make -n github-env-repository` | `uv run --python 3.13 keyrotator update github-repository` |
| `make -n lint` (last line) | `uv run --python 3.13 keyrotator lint` |

### D7. `make lint` runs `keyrotator lint` on its own working tree (AGENTS.md "The gate")

The gate is `make lint && uv run pytest tests/unit -q && make specs`, so an implementer who adds a workflow secret meets
the table's finding before pushing, as CI would. Lint's root is the working tree it runs in: 02's `core/lint`
requirement "lint reads the working tree it runs in" takes it from `git rev-parse --show-toplevel` and keeps
`KEYROTATOR_ROOT` from moving it (02 Decision 11). So in a dmux worktree `make lint` checks the branch's table,
templates, workflows and Makefile, and a broken branch in the shared main checkout turns no other worktree red. The
Makefile therefore sets neither `KEYROTATOR_ROOT` nor `KEYROTATOR_CONFIG` for lint;
`test_make_lint_ends_with_the_table_lint` asserts that the last line of `make -n lint` is exactly
`uv run --python 3.13 keyrotator lint`, with no assignment before it. That lint in a worktree reads the worktree is
02's to prove, by that requirement's scenario "lint in a worktree reads the worktree's table" (02's
`test_lint_reads_the_working_tree`), not this change's.

- *Rejected:* `KEYROTATOR_ROOT=$(CURDIR) $(KEYROTATOR) lint` in this Makefile. 02 owns where lint looks, and every
  adopter's Makefile would need the same assignment to get it right.
- *Rejected:* the lint in CI only. The finding would come after the push, in a pull request that is already up.

### D8. A required job `Key Table` that always runs (`ci.yml`; `tests/unit/test_ci_workflows.py`)

A job of its own, named for what it proves: checkout, Python, `astral-sh/setup-uv` at the hash every workflow uses,
`uv sync --frozen --group dev`, `uv run keyrotator lint`. No `needs` and no `if`, as `Ruff Lint`, `Mypy`, `OpenSpec`,
`Pre-commit` and 00's `Dependency Audit`: it is cheap, and a check that skips must still report. It reads no secret, so it names no environment.
In CI the checkout is its own working tree, so lint reads what the pull request holds. `REQUIRED_CHECKS` gains
`Key Table` after `Dependency Audit`, `ALWAYS_RUN_JOBS` gains `key-table`, the stand-in CI run of the proof tests lists
it, and `ci.yml`'s header comment and `docs/WORKFLOW.md` say eight required checks. The owner adds `Key Table` to the `main` ruleset after this
change merges (🖐 4.1): added earlier, every open pull request without the job would wait for it.

- *Rejected:* a step in `Ruff Lint`. No ruleset change would be needed, but the check's name would hide what failed.

### D9. `tests/unit/test_own_keys.py` pins what this repository chose (post-dualezustellung-sdk `test_key_table.py`)

What 02 already guarantees is not tested again: the table loader refuses two keys holding the same variable of the same
file (`core/table`), and lint finds a template without its place, a value file git would commit and a template git
ignores (`core/lint`). For those this change relies on `test_the_repository_passes_its_own_lint`. The test module pins
what neither checks: the name, places, store, provider, base and guardrail this table chose; that the connection is
a keychain item; the guardrail equal to the models both files set (D3); the make targets; and that lint, run on a copy
of this repository's own files, finds a model added to a caller or to the guardrail.

How it runs, by TESTING §1's line on harness tests of the repository's own configuration (it landed with this change's
planning pull request; the implementation leaves `docs/TESTING.md` alone), with the marker `unit`:

- **The table** is parsed from `REPO / "keyrotator.toml"` with 02's `table.parse(text) -> Table` (as 02 names it on
  `main`) and the root `REPO = Path(__file__).resolve().parents[2]`, never through discovery, so a worktree's test
  reads the worktree's table. A `Table` needs no seams, and no test builds a `Config` itself.
- **lint** runs as its installed console script (`Path(sys.executable).parent / "keyrotator"`) in a subprocess with an
  explicit environment: `PATH`, `HOME` under `tmp_path` and the isolated git configuration `git_env` builds in
  `test_ci_workflows.py` (`GIT_CONFIG_GLOBAL` the null device, `GIT_CONFIG_NOSYSTEM=1`), standard input the null
  device, `cwd` the tree under test. So no `KEYROTATOR_*` of the caller's shell and no global excludes file reaches
  it, and it runs exactly what `make lint` and `Key Table` run. The console script's `cli.console` makes the real
  `Seams`; lint calls only their `runner({}, ())`, for `git rev-parse --show-toplevel` and `git check-ignore`, and
  never builds the table, so the keychain seam is never called (02 Decisions 6 and 11).
- **targets** runs in the test's own process through `cli.main(["targets", "openrouter"], seams=seams)`, with 02's
  `seams` fixture of `tests/unit/conftest.py`: a `table.Seams` of its four required fields, each a fake (a `runner`
  answering one fake that records every call, an `ask`, a `keychain` answering a fake `Keychain`, and the fake clock of
  `tests/unit/keytable.py`). `KEYROTATOR_ROOT`
  is set to `REPO` and `KEYROTATOR_CONFIG` removed with `monkeypatch.setenv` and `delenv`, which patch nothing of the
  package; stdout is read with `capsys`, and the fake recorded no process: no `git`, since `KEYROTATOR_ROOT` names the
  root (`core/table`, scenario "The root named"), and no `gh`. `targets` builds the Config, and `build` calls
  `seams.keychain()` for a table with a connection (02 Decision 6); the fake keeps the test off the login keychain.
- **The model ids** (D3): `review.yml` read with `yaml.safe_load`, `.pr_agent.toml` with `tomllib`, both tracked files
  of `REPO`.
- **make** runs as `make -n <target> [VAR=value …]` with `cwd` set to `REPO` and an environment of `PATH` and `HOME`
  alone, so no `keys`, `force` or `env` of the caller's shell becomes a make variable; nothing is executed.
- **The copy for lint**: `keyrotator.toml`, `env.examples/`, `.github/workflows/`, `.pr_agent.toml`, `Makefile` and
  `.gitignore` are copied under `tmp_path`, and `git init -q` runs there with `git_env`, because lint asks
  `git -C <root> check-ignore` and takes only its exits 0 and 1 as answers (02 Decision 13); outside a repository git
  exits 128.
  The first test runs lint on the unmodified copy and requires `lint: done.` and exit 0, the positive control. Each
  negative test makes one edit: it appends `[example]` and `model = "openrouter/example/model-z"` to the copied
  `.pr_agent.toml`, or puts `"example/model-y"` first in the copied guardrail's `models`; lint then prints exactly one
  finding naming the model and a line beginning `lint: 1 failed`, and exits 1.

No value file and no ledger is read, nothing is sent, and no process but `git`, `make -n` and keyrotator's `lint`
starts; `targets` runs on fakes in the test's own process.

- *Rejected:* `targets` as a subprocess of the console script. Its real seams' `keychain()` resolves a keyring backend,
  which on a CI runner depends on what the session bus offers, and the scenario names an exit status, which 02 tests
  through `cli.main` with its fakes (02 tasks.md, preamble).
- *Rejected:* lint in-process with the `seams` fixture. Its fake `git` would answer `check-ignore` as the test says,
  not as this repository's `.gitignore` does, and reading the real tree is the point of the test.

### D10. The first rotation, and MAX-4's key (🖐 4.2, 4.3)

The owner runs, in the main checkout: `make keys-align` where `.env.github.pr-review` is missing, `make
keys-guardrails`, `make keys-rotate keys=openrouter force=1`, `make keys-check keys=openrouter`, `make keys-push
keys=openrouter`, `make keys-verify keys=openrouter`. `make keys-prune` does not reach MAX-4's key: 01 and 04 have
`prune` end only a key the ledger records as replaced (01's `core/steps`: "nothing to end (0 recorded)"), and the key a
person made for MAX-4 was never in the files or the ledger; it also lives outside the new workspace. So the owner
deletes it at OpenRouter once `verify` has passed, and the next `/review` on a pull request proves the new key.

### Vendor calls (the owner's steps only; none in CI or a test)

| Step | Call | Source |
|---|---|---|
| `guardrails` | `GET /api/v1/guardrails`, `POST /api/v1/guardrails` or `PATCH /api/v1/guardrails/{id}` | VENDOR-FACTS §6 Guardrails API |
| `rotate` | `POST /api/v1/keys` (`name`, `workspace_id`), `POST /api/v1/guardrails/{id}/assignments/keys` | VENDOR-FACTS §6 |
| `check` | `GET /api/v1/key` with the key; `GET /api/v1/keys` for the ledger | VENDOR-FACTS §6 |
| `push`, `verify` | `gh secret set OPENROUTER_KEY --env pr-review` (stdin), `gh secret list --env pr-review --json name,updatedAt` | VENDOR-FACTS §7 |
| the connection | keyring `get_password(service, account)` | ARCHITECTURE §9, OQ-2 |
| 🖐 4.1's check | `gh api repos/maxhoheiser/keyrotator/rules/branches/main --jq '.[] \| select(.type == "required_status_checks") \| .parameters.required_status_checks[].context'` | GitHub REST "Get rules for a branch" (`GET /repos/{owner}/{repo}/rules/branches/{branch}`, the active rules of a branch; a `required_status_checks` rule carries `parameters.required_status_checks[].context`): https://docs.github.com/en/rest/repos/rules |

The last row is a person's check, not a call of the package; it reads the rules GitHub applies to `main`, so it needs no
ruleset id.

### Libraries

- GNU make's `-n` (print the commands without running them), for the target tests: the GNU make manual, "Instead of
  Executing Recipes". `$(or …)` and `$(if …)` are GNU make functions (the manual, "Functions for Conditionals").
- PyYAML for the `ci.yml` pins and `review.yml`'s `REVIEW_MODEL`: a runtime dependency since 02 (its task 6.1), and
  used by `test_ci_workflows.py`. `tomllib` (the standard library) for `.pr_agent.toml`, as `test_review_workflow.py`
  reads it.
- The table loader and the command are 02's; keyring is 01's. No new dependency.

## Risks / Trade-offs

- [The workspace and keychain names become public] → identifiers of keyrotator's own workspace, no secret (D4).
- [The targets run whatever code the checkout holds] → the owner runs them on an up-to-date `main` in the main checkout
  (D5); agents run only `lint`, `targets` and `envs`, which read no value.
- [A push that fails half-way leaves the reviews on the earlier key] → that key stays valid until it is deleted, which
  happens only after `verify` proved the store (ARCHITECTURE §2, §7; D10).
- [`Key Table` blocks a pull request for a finding of lint itself] → the finding names the line; a fault of lint is fixed
  in lint (02's capability), never by dropping the check.
- [A required check added before the job exists blocks every open pull request] → the ruleset follows the merge (D8).
- [02 as merged names its loader or its `seams` fixture differently, or merged without `core/lint` "lint reads the
  working tree it runs in"] → the tests call 02's loader and fixture by their merged names, and the root rule is 02's
  to prove. Where 02 merged without it, lint in a worktree reads the main checkout, which holds no `keyrotator.toml`
  before this change merges, so `test_the_repository_passes_its_own_lint` ends with `no keyrotator.toml at <main>` and
  exit 1 in task 2.2, the first task that runs lint; this change stops there and asks.

## Migration Plan

1. This change merges with `keyrotator.toml`, the targets, the job and the test; CI is green with `Key Table`.
2. 🖐 The owner adds `Key Table` to the ruleset, then runs D10's steps; the next `/review` uses the new key.
3. The owner deletes MAX-4's key at OpenRouter; MAX-4 is closed.

Rollback: delete the job, the targets and the table; the key in `pr-review` keeps working until a person deletes it.

## Open Questions

- **OQ-5** (ARCHITECTURE §12): decided 2026-12-19, a workspace of keyrotator's own (D4). Open until 🖐 1.1: the
  workspace's name and the keychain service of its management key. Blocks tasks 2.2, 2.3, 3.1, 3.2 and 5.1 and
  section 4; task 5.1 records the answer in §12.
- **OQ-2** (01): whether keyring reads the item without a second prompt; this change uses the connection as 01 built it.
