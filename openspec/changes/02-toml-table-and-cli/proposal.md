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
(`01-core-port`, MAX-5): the model, the value files, the steps, the safety seams and the GitHub store, by-hand,
made-here and OpenRouter connectors it ports. It blocks **05**, **06**, **07** and **08**, each of which adds its
`type` to the table, and **11**, which writes this repository's own table and runs `keyrotator lint` in CI.

## What Changes

- **`keyrotator.toml`** (ARCHITECTURE §5), read with `tomllib` and validated as a whole by Pydantic v2 models with
  `extra="forbid"` before any step runs. Every error is one line naming its dotted path in the file
  (`keys.vendor.provider.issued_by`) and never a value; a table that does not load exits 1 having opened no value
  file, ledger or keychain.
- **Its sections**: `settings` (the defaults of ARCHITECTURE §4 and the repository's `name`), `connections`,
  `places` with their store, `guardrails`, `keys` (provider, `try`, `targets` or `shared`, `base`), `probes`,
  `stand_ins`, `not_tried` and `environment`: everything the key tool's `configure` took but its `commands`, which
  no repository passes.
- **The built-in types**, chosen by `type`: providers `by-hand`, `made-here`, `openrouter`; store `github`
  (environment, repository variables, Dependabot); tries `http` and `openrouter`; connection `openrouter`; and
  `python` for a provider, a store or a try. 05 to 08 add theirs to the same registry.
- **The `http` try**: one request (GET or POST, a URL template, the key as a bearer token, in a named header or in
  basic authentication, constant headers, a form), the statuses that prove the key, the hosts a base URL from a
  file may name, no redirect. leikom-sdk's and idwell-sdk's tries and leikom-rpa's Browserbase try become TOML.
- **`python` references** (`ref = "module:Name"`, `args`), imported from the root only when a step uses them; where
  the module cannot be imported, as under `uvx`, the step fails with one line that says to run `uv run keyrotator`.
- **The table holds no value**: a string with a known key's shape, a credential-looking name with a literal value
  in a header, a form, `args` or `environment`, and a literal `Authorization` header are refused.
- **Table discovery** (ARCHITECTURE §5.1): `--config`, `KEYROTATOR_CONFIG`, or `keyrotator.toml` at the root of
  the main checkout; `KEYROTATOR_ROOT` replaces `ROTATE_KEYS_ROOT`.
- **The `keyrotator` console script** with every command of the key tool's `COMMANDS` (`targets`, `list`,
  `validate`, `rotate`, `check` and `check envs`, `push`, `verify`, `prune`, `cycle`, `envs`, `update`, `align`,
  `guardrails`) and `lint`, every flag of its `FLAGS` (`--force`, `--overwrite`) and `--drop`, its usage line and
  exit statuses 0, 1 and 2, `--config`, `--help` and `--version`, and 130 with one line on an interrupt.
- **`keyrotator lint`** (ARCHITECTURE §8): the 17 checks of `test_key_table.py` as one command that reads no
  value, against templates, workflows, the Makefile, git's ignore rules and the files a guardrail's models are
  called in.
- **Dependencies**: `pydantic` and `pyyaml` join the runtime; PyYAML is a deviation from ARCHITECTURE §3 and §9,
  recorded as a decision-log entry.
- Not **BREAKING**: nothing is released yet. Against the key tool, the command, the prefix `rotate_keys:` and the
  root variable are renamed (design.md Decision 13); ADOPTING.md (12) lists them.

## Capabilities

### New Capabilities
- `core/table`: `keyrotator.toml`: where it is found, its sections, fields and defaults, the built-in types and the
  registry, the `http` and `openrouter` tries, `python` references and the `uvx` refusal, the rule that it holds no
  value, its error lines, and the `Config` it loads into.
- `core/cli`: the `keyrotator` console script: its commands and their flags, the global options, the usage line,
  the failure and unexpected-error lines, the exit statuses, and which commands run without a terminal.
- `core/lint`: `keyrotator lint`: the table held to its templates, workflows, Makefile and git's ignore rules, its
  finding lines and its exit status, without reading a value.

### Modified Capabilities
- none. The steps, value files, ledger, safety rules and connectors of 01 are used as 01 leaves them.

## Impact

- Modules (ARCHITECTURE §3): `keyrotator/table.py` (the models, discovery, references, the `Config` build),
  `keyrotator/tries.py` (the `http` try; a module §3 does not list, decision-log entry), `keyrotator/cli.py`,
  `keyrotator/lint.py`. `keyrotator/safety.py` gains one keyword of `run`, so a process may answer an exit status
  that is no failure (`git check-ignore`). `pyproject.toml`: `[project.scripts] keyrotator = "keyrotator.cli:main"`,
  `pydantic` and `pyyaml` in `dependencies`.
- Tests: `tests/unit/test_table.py`, `test_http_try.py`, `test_cli.py`, `test_lint.py`, `test_consumer_tables.py`;
  fixtures `tests/unit/fixtures/tables/` (the four SDK tables in neutral names). The key tool's tests of `main` and
  of `main_checkout` are ported here.
- External systems: the file system of a checkout (the table, `env.examples/`, `.github/workflows/`, the `Makefile`,
  a guardrail's `called_in` files; never a value file, the ledger or the keychain from the table or `lint`); the
  `git` CLI (`rev-parse --git-common-dir`, `check-ignore`), whose facts enter `docs/VENDOR-FACTS.md` with their
  sources in this change; GitHub Actions' workflow syntax, read from files and never called. GitHub, OpenRouter and
  the keychain are reached only through 01's steps. The `http` try sends only what a repository's table says, to the
  hosts it names, and no test sends anything.
- Docs: ARCHITECTURE §3, §5 (its example is not TOML 1.0 and is rewritten), §8, §9 and the decision log;
  VENDOR-FACTS (git, GitHub workflow syntax and contexts, RFC 6749 §5.2); TESTING §2; AGENTS.md Code Structure;
  CHANGELOG `## Unreleased`.
- Open questions: none of ARCHITECTURE OQ-1 to OQ-7 blocks this change. Four questions this plan raises, each with
  the decision it takes until answered, are in design.md "Open questions".
- Linear: MAX-6 is blocked by MAX-5 and blocks the issues of 05, 06, 07, 08 and 11. The planning pull request opens
  with `Part of MAX-6`, the implementing one with `Closes MAX-6`.
