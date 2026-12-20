# Proposal

## Why

The key tool is configured in Python. Each of the five repositories copies `scripts/key_tool.py` (2,993 lines) and
writes a `scripts/rotate_keys.py` of its own (95 lines in leikom-sdk, 121 in idwell-sdk, 146 in
post-dualezustellung-sdk, 167 in leikom-rpa, 1,928 in res-microservices) that hands its tables to
`configure(places=…, keys=…)` and runs `python -m scripts.rotate_keys <command>`. Four of them prove that table
against their templates, workflows and Makefile with the same 225-line `tests/unit/test_key_table.py`, 17 tests
that run only where the repository has Python and pytest. After change 01 the steps are a library that takes a
`Config`, but nothing builds one from a file and nothing runs a command, and a repository without Python cannot
describe its keys at all (ARCHITECTURE D3).

Board step **02** (`02-toml-table-and-cli`, Linear **MAX-6**, milestone **M0 Core**). It depends on **01**
(`01-core-port`, MAX-5): the model, the value files, the steps and their dispatcher, the seams, and the GitHub,
by-hand, made-here and OpenRouter connectors it ports. It blocks **05**, **06**, **07** and **08**, each of which adds
its `type` to the table, and **11**, which writes this repository's own table and runs `keyrotator lint` in CI.

## What Changes

- **`keyrotator.toml`** (ARCHITECTURE §5), read with `tomllib` and validated as a whole by Pydantic v2 models with
  `extra="forbid"` before any step runs. Every error is one line naming its dotted path in the file
  (`keys.vendor.provider.issued_by`) and never a value (a path segment or a `type` with a key's shape is printed as
  `[key]`); a table that does not load exits 1 having opened no value file, ledger or keychain.
- **Its sections**: `settings` (the defaults of ARCHITECTURE §4 and the repository's `name`, which a table with a
  guardrail gives), `connections`, `places` with their store, `guardrails`, `keys` (provider, `try`, `targets` or
  `shared`, `base`), `probes`, `stand_ins`, `not_tried` and `environment`: everything the key tool's `configure`
  took but its `commands`, which no repository passes.
- **An open registry of types**, chosen by `type`: providers `by-hand`, `made-here`, `openrouter`; store `github`
  (environment, repository variables, Dependabot); tries `http` and `openrouter`; connection `openrouter`; and
  `python` for a provider, a store or a try. Each type is a requirement of its own; 05 to 08 add theirs with ADDED
  requirements, so no list goes stale.
- **The `http` try**: one request (GET or POST, a URL template, the key as a bearer token, in a named header or in
  basic authentication, constant headers, a form), the statuses that prove the key, the hosts a base URL from a
  file may name, no placeholder that could choose a host, no redirect, and a refusal's `error` text printed with
  every known key's shape masked. leikom-sdk's and idwell-sdk's tries and leikom-rpa's Browserbase try become TOML.
- **`python` references** (`ref = "module:Name"`, `args`): a provider or store is imported when the table is built
  into a Config, a try when a step first calls it; where the module cannot be imported, as under `uvx`, one line says
  to run `uv run keyrotator`. **`lint` never imports or builds a `python` entry**: it works from the parsed table
  alone, so it runs under `uvx` for every table.
- **The table holds no value**: a string with a known key's shape, a credential-looking name with a literal value
  in a header, a form, `args` or `environment`, and a literal `Authorization` header are refused.
- **The seams are handed in**: a `Seams` of the process runner's maker, HTTP, the keychain's maker and the clock
  (`safety.Clock`, the seam 06 designed, added here so 06 reuses it), four fields required as 01's seams are, taken by
  discovery, the loader, lint and `cli.main`; the loader builds a table in 01's order and makes its runner, `gh`, memo
  of tries and keychain once. The real seams are made only in `cli.console`, the console script's entry, which no unit
  test calls. Tests hand fakes; nothing is patched.
- **Where the table is** (ARCHITECTURE §5.1): for the steps, `--config`, `KEYROTATOR_CONFIG`, or `keyrotator.toml`
  at the root of the main checkout (`KEYROTATOR_ROOT` replaces `ROTATE_KEYS_ROOT`); for `lint`, the working tree it
  runs in (`git rev-parse --show-toplevel`), so a branch is linted as it stands.
- **The `keyrotator` console script**: `cli.console` makes the real seams and calls `cli.main(argv, *, seams)`, which
  reads the global options (`--config`, `--help`, `--version`) and hands the words to 01's dispatcher, which keeps its
  usage line and handlers, learns `lint`, and loads the Config only after its usage check. Every command of the key
  tool's `COMMANDS` and its flags, the exit statuses 0, 1 and 2, and 130 with one line on an interrupt.
- **`keyrotator lint`** (ARCHITECTURE §8): 13 of the 17 tests of `test_key_table.py` as checks of one command that
  reads no value, against templates, workflows, the Makefile, git's ignore rules and the files a guardrail's models
  are called in; the other 4 become rules of the table.
- **Dependencies**: `pydantic` joins the runtime (PR 1) and `pyyaml` moves from the dev group to it (PR 2), where
  `types-PyYAML` joins the dev group for mypy strict; each with `uv add` alone, as 00's hooks run from the project's
  environment; ARCHITECTURE §3 and §9 list both runtime dependencies.
- **Two pull requests**: the table, tries, discovery and CLI first (`Part of MAX-6`), then lint with PyYAML
  (`Closes MAX-6`).
- Not **BREAKING**: nothing is released yet. Against the key tool, the command, the prefix `rotate_keys:`, the root
  variable and the source of the review key's name are renamed (design.md Decision 14); ADOPTING.md (12) lists them.

## Capabilities

### New Capabilities
- `core/table`: `keyrotator.toml`: where the steps find it, its sections, fields and defaults, the open registry of
  types, the `http` and `openrouter` tries, `python` references and the `uvx` refusal, the rule that it holds no
  value, its error lines, and the `Config` it loads into with its shared parts.
- `core/cli`: the `keyrotator` console script: its commands and their flags, the global options, the usage, failure
  and unexpected-error lines through the dispatcher, the exit statuses, and which commands run without a terminal.
- `core/lint`: `keyrotator lint`: the working tree it reads, the table held to its templates, workflows, Makefile and
  git's ignore rules without reading a value or importing the table's Python, its finding lines and its exit status.

### Modified Capabilities
- `core/steps`: "The commands are run by their word": the dispatcher also runs `lint` on the table alone, its usage
  line names `lint`, and it loads the Config only after the usage check.
- `testing/unit-tests`: "Every test of the key tool is ported under its name": the port list gives no test to change
  02, since this change ports the main-checkout test into `tests/unit/test_table.py`.

Both blocks are copied from 01's spec deltas, which are not archived yet; task 1.1 re-copies them from 01's merged text
before anything else (design.md Decision 18).

## Impact

- Modules (ARCHITECTURE §3): `keyrotator/table.py` (the models, `Seams`, discovery, references, the `Config` build),
  `keyrotator/tries.py` (the `http` try), `keyrotator/cli.py`, `keyrotator/lint.py`. Of 01's modules: `steps.dispatch`
  takes the Config through a function and a `lint` command; `safety` gains `Clock` and `SystemClock` (06's design)
  and `Runner` the keyword `answers`, so a process may answer an exit status that is no failure (`git check-ignore`).
  `pyproject.toml`: `[project.scripts] keyrotator = "keyrotator.cli:console"`, `pydantic` and `pyyaml` in
  `dependencies`, `types-PyYAML` in the dev group.
- Tests: `tests/unit/test_table.py`, `test_http_try.py`, `test_cli.py`, `test_lint.py`, `test_consumer_tables.py`, new
  tests in 01's `test_commands.py` and `test_safety.py`, the `seams` fixture in `conftest.py` and the fake clock in
  `keytable.py`; fixtures `tests/unit/fixtures/tables/` (the four SDK tables in neutral names). The key tool's test of
  `main_checkout` is ported into `test_table.py`, its row of `tests/unit/fixtures/key_tool_tests.tsv` moves from `02`
  to that file, and 01's port-list test then asserts no `02` row; 01's five ported `main` tests keep their names and
  assertions, their helper hands the dispatcher the new arguments. A `python` reference a test imports names a module
  this repository lacks (`repo_tries`), never `scripts.*`, which pytest has already imported.
- External systems: the file system of a checkout (the table, `env.examples/`, `.github/workflows/`, the `Makefile`,
  a guardrail's `called_in` files; never a value file, the ledger or the keychain from the table or `lint`); the
  `git` CLI (`rev-parse --git-common-dir`, `rev-parse --show-toplevel`, `check-ignore`), whose facts enter
  `docs/VENDOR-FACTS.md` in a section "Git" in this change; GitHub Actions' workflow syntax, read from files and never
  called; RFC 6749 §5.2 for the OAuth error word an `http` try names. GitHub, OpenRouter and the keychain are reached
  only through 01's steps and connectors. The `http` try sends only what a repository's table says, to the hosts it
  names, and no test sends anything.
- Docs: ARCHITECTURE §3 (`safety.py` names the clock), §4 (`Seams`, the clock as the fourth seam), §5.1 (lint's
  root), §5.2 (its example gains `settings.name`), §5.4, a new §5.5 (the schema), §8 and the decision log;
  VENDOR-FACTS (Git, OAuth 2.0 error answers, §7 workflow syntax and contexts); TESTING §1 (the seams through
  `table.Seams`, the committed fixtures) and §2; AGENTS.md Code Structure; CHANGELOG `## Unreleased`.
- Open questions: none of ARCHITECTURE OQ-1 to OQ-7 blocks this change. design.md "Open questions" keeps three
  questions this plan raised, each settled or with the decision it takes; Q2 says that `from_key` is 05's, which 05's
  plan must follow.
- Linear: MAX-6 is blocked by MAX-5 and blocks the issues of 05, 06, 07, 08 and 11. The planning pull request and PR 1
  open with `Part of MAX-6`, PR 2 with `Closes MAX-6`.
