# Proposal

## Why

The key tool is one file, `scripts/key_tool.py` (2,993 lines), copied byte-identical into five repositories
(res-microservices, post-dualezustellung-sdk, leikom-sdk, leikom-rpa, idwell-sdk; the five copies hash the same),
with `tests/unit/test_key_tool.py` (174 tests) beside each copy. Every fix is made five times. Its tables live in
module globals that `configure()` sets, so a process holds one table and a test patches the module to run another.
The shared half also hard-codes what belongs to one owner: the OpenRouter workspace (`OPENROUTER_WORKSPACE`), the
keychain item of its management key (`OPENROUTER_KEYCHAIN`), two Homebrew paths (`EXTRA_PATHS`), the templates
folder next to the script (`TEMPLATES`), the ledger name (`LEDGER`) and the age limits (`MAX_AGE_DAYS`,
`EXPIRY_WARNING_DAYS`). It reads the keychain only through macOS's `security`.

Board step **01** (`01-core-port`, Linear **MAX-5** "01 · Core port", milestone **M0 Core**). It depends on the
bootstrap on `main` (the harness, the gate, `docs/`) and on **00** (`00-repo-foundation`, MAX-18), whose rules the port
is written under: ruff's wider families, mypy strict, the hooks run from `uv.lock` and the coverage floor. It is the
contract every later step builds on: **02** loads `keyrotator.toml` into the `Config` this change defines and puts a
console script on its commands, **03** swaps the value-file parser under its file tests, **04** adds stages to its
ledger and steps, **05** to **08** add stores and providers against its protocols, **09** extends its OpenRouter
provider. It blocks 02, 03, 04 and 09 directly and the rest through 02.

## What Changes

- The key tool becomes the package `keyrotator`, module by module in the layout of ARCHITECTURE §3: `model.py`,
  `safety.py`, `files.py`, `ledger.py`, `connections.py`, `providers/by_hand.py`, `providers/made_here.py`,
  `providers/openrouter.py`, `stores/github.py` and `steps.py`. Every behaviour and every message stays as the key
  tool has it, but for the substitutions design.md Decision 7 lists (the program's name, the names a table now
  gives).
- `configure()` and the module globals go: one frozen `Config` (root, places, keys, probes, connections, stand-ins,
  untried patterns, environment, settings; ARCHITECTURE §4) is handed to every step, so two tables run in one
  process. The owner's constants become settings and connection fields: `max_age_days` (90),
  `expiry_warning_days` (14), `templates` (`env.examples`), `ledger` (`.env.keys.json`), `extra_paths` (none), and
  the OpenRouter workspace and keychain item of a connection.
- The protocol operations take Infisical's names (ARCHITECTURE §6, D10): `create` → `issue_credentials`, `revoke` →
  `revoke_credentials`, `probe` → `check_active_credentials`, `issued` → `list_credentials`,
  `OwnRotation.rotate` → `rotate_credentials(key, config, force)`, `push` → `sync_secrets`, plus `get_secrets` for
  a store's readable values. Behaviour is unchanged.
- The three seams keyrotator calls out through (TESTING §1) are handed to the parts that use them as fields without a
  default: a process runner (`gh`, `security`), the no-redirect HTTP call, and a `Keychain`. A built-in made without
  its seam fails when it is made, so no test can fall through to `gh`, the network or the keychain, and nothing in
  the package is patched by a test. `gh` is asked for the repository in the root of the table, never in the
  directory the process runs in. A GitHub store is made with the path of its place's template, which the steps read
  as well.
- The management key is read through **keyring** (`get_password(service, account)`), with `security
  find-generic-password` behind the same `Keychain` seam; which one is the default waits for the owner's trial of
  OQ-2 on the Mac.
- The command dispatcher (the key tool's `main` without `sys.argv`) is `steps.dispatch(config, words)`; it prints
  through one output path. There is no console script and no table file yet: change 02 adds both and calls the
  dispatcher.
- `guardrails` sets each guardrail through the connection of the first key under it, and refuses keys under one
  guardrail that name different connections.
- `keyrotator` exports what a repository's own `python` try imports: `Failure`, `Answer` (what `ask` answers and
  `refused` and `said` take), `secure`, `refused`, `basic`, `said`, `soon(expires, warning_days)` and `ask`, the
  request that follows no redirect (the owner's decisions for 12).
- The 174 tests are ported by module under their names and assertions (design.md Decision 14): 173 here, the one
  test of main-checkout discovery in 02. New tests cover what the key tool never tested (a secret made here, the
  keychain seam, two tables in one process, the ledger's format) and the suite's own rules.

Not **BREAKING**: nothing is released yet, and no consumer runs keyrotator before its own adoption change.

## Capabilities

### New Capabilities
- `core/model`: the Config, its settings, the lines a target becomes, the operations a provider and a store offer,
  and a package that names no consumer.
- `core/value-files`: reading value files and templates by name, writing one variable in place, and `align`.
- `core/ledger`: the ledger in the key tool's format: digests, records, the stores seen, and the file it refuses.
- `core/safety`: the one output path, the terminal guard, no-redirect requests, rebuilt base URLs, tools fed on
  standard input, one try per credential, errors named without their message, and the helpers a repository's own
  try imports.
- `core/connections`: a management credential read from the login keychain through keyring or `security`, from a
  terminal only, never shown.
- `core/steps`: the six steps, `cycle`, `targets`, `envs`, `list`, `check envs`, `update` and the dispatcher, with
  their output contract.
- `connectors/github-store`: an environment, the repository variables or the Dependabot secrets through `gh`.
- `connectors/openrouter`: keys made, listed, proven and deleted under a guardrail; the `guardrails` command; the
  try of an OpenRouter key outside the table.
- `connectors/basic-providers`: a key a person makes by hand and a secret made here.
- `testing/unit-tests`: the ported suite, its markers, its fakes and the check that every test of the key tool is
  ported.

### Modified Capabilities
- none: `openspec/specs/` is empty.

## Impact

- Code: the modules above under `keyrotator/`; `keyrotator/__init__.py` exports `Config`, the model, the protocols,
  the built-ins, `Failure` and the helpers of a repository's own try (ARCHITECTURE §3, with a §13 row for the
  helpers); `pyproject.toml` gains the per-file ignore of `keyrotator/safety.py` (design.md Decision 6).
- Dependency: `keyring` (runtime, ARCHITECTURE D8 and §9), added with `uv add` alone: since 00 the mypy hook runs in
  the project's environment. python-dotenv waits for 03, Pydantic for 02.
- Tests: `tests/unit/conftest.py` and the test files of design.md Decision 14; `tests/unit/fixtures/key_tool_tests.tsv`
  lists the 174 names and where each went.
- Docs: ARCHITECTURE §3, §4, §6 and §12 (OQ-2), TESTING §1 and §2, VENDOR-FACTS §6 and §7 and a keychain section,
  AGENTS.md "Code Structure", CHANGELOG `## Unreleased`.
- External systems, all faked in the tests and never reached by them: the file system of a checkout (value files,
  templates, the ledger; a test writes its own under `tmp_path`); GitHub through `gh` as the signed-in person;
  OpenRouter's management API; the macOS login keychain through keyring or `security`.
- Open questions:
  - **OQ-2** (ARCHITECTURE §12): whether keyring reads the existing keychain item without a prompt per Python build.
    Both keychains are built and tested; the owner tries keyring on the Mac (🖐 task), and the default follows the
    answer (a **Blocked** task).
  - **OQ-6**: `gh secret set` trims the trailing line break (VENDOR-FACTS §7). The GitHub store sends every value
    unchanged on standard input, as the key tool does; the answer is 03's.
  - Facts the key tool relies on that VENDOR-FACTS does not record yet (design.md "Vendor facts"), recorded by task
    1.2 before the code that uses them. OpenRouter's (`GET /key`'s budgets, `GET /models/user`, the 201 of
    `POST /guardrails`), gh's (`gh run list`, `gh repo view`, `--repo`) and keyring's were found in their sources on
    2026-12-19; when a workflow run reads its secrets, gh's `HTTP 404` text and `security(1)` are read by 1.2, and
    one without a source is written as UNVERIFIED. Whether `gh variable set` trims a trailing line break is stated
    nowhere and stays open for 03.
- Linear: MAX-5's row on the board stays as planned. The planning pull request opens with `Part of MAX-5`. The
  implementation lands as four stacked pull requests (tasks.md, the owner's decision): the first three open with
  `Part of MAX-5`, the last with `Closes MAX-5`.
