# Proposal

## Why

Five providers of hausmeister's `scripts/rotate_keys.py` exist nowhere else (D1: no secret platform rotates them):
Neon's project API key (`NeonProjectKey`), the Object Storage key pair of a branch (`NeonStorageKey`), the password of
a database role (`NeonRolePassword`, whose rotation is a reset in place with its push in the same run), Logfire's API
keys (`LogfireKey`) and Google AI Studio's Gemini keys (`GeminiKey`). They issue 37 of hausmeister's keys (3 Neon
project keys, 10 storage pairs, 8 role passwords, 12 Logfire keys, 4 Gemini keys) and carry 99 of its tests, and none
can move into keyrotator while they import `boto3` and `psycopg` at the top of a file every command loads: the core
must run under `uvx` with python-dotenv, keyring, Pydantic and PyYAML alone (ARCHITECTURE §3, §9). D4 makes Neon,
Logfire and Gemini extras of the package; reading the code shows that only Neon needs Python packages (`boto3` for the
pair's listing, `psycopg` for the password's sign-in), while Logfire is plain HTTPS and Gemini runs the `gcloud` CLI.

Board step **08** (`08-neon-logfire-gemini`, Linear **MAX-13** "08 · Neon, Logfire and Gemini extras", milestone
**M1 Connectors**). It depends on **02** (`02-toml-table-and-cli`, MAX-6), on **04** (`04-rotation-stages`, MAX-8;
in Linear MAX-8 blocks MAX-13) and on **00** (`00-repo-foundation`, MAX-18 blocks MAX-13: the hooks run from
`uv.lock`), and through them on **01**: the role password's renewal writes its new password
through 04's ledger, `files_version` and `note(…, "pending")`, with no fallback to 01's. It blocks **10**
(`10-live-suite`, MAX-15).

## What Changes

- Extras in `pyproject.toml`: `[neon]` with `boto3` and `psycopg[binary]`; `[logfire]` and `[gemini]` declared as D4
  names them, installing nothing beyond the core (design.md Decision 1). The dev group installs `keyrotator[neon]`, so
  CI's unit tests and mypy see both packages.
- `providers/neon.py` imports neither package: the two library calls live in `providers/neon_libraries.py`, which the
  storage and role-password providers load with `importlib` where a step proves such a key, before anything is made,
  written, recorded or revoked (design.md Decision 2). Without `[neon]`, loading the table, `lint`, `targets`, `envs`,
  `validate`, `list`, `verify`, `update`, `align`, and every step of a Neon project key and of the `neon` try run; a step that proves a
  storage pair or a role password fails that key with one line naming the type, the extra and its install line.
- Built-in provider types ported from hausmeister, each with its probe (ARCHITECTURE §6 Provider):
  - `neon-project-key`: through the `neon` CLI (`api-keys create/list/revoke`), proven by the Neon API answering its
    project and refusing the projects it must not reach.
  - `neon-storage-key`: a pair through `neon credentials create/list/revoke`, narrowed to a branch and to reading or
    writing, proven by listing the buckets of its branch and being refused at every foreign endpoint.
  - `neon-role-password`: reset with `neon roles reset-password --no-wait` after a question asked whatever the flag,
    a throwaway first through the owner's `neon psql` where the role never had a password, written into every line
    (the password inside a URL alone), proven by a sign-in on each, then pushed and restarted in the same run. The
    renewal is `steps.reset`, routed by type as 01 routes a secret made here, since it calls the steps' helpers and a
    provider never imports `steps` (Decision 7); it notes the new password `pending` in 04's ledger. The route comes
    after 04's file checks and pending check: while the files hold a pending password, `rotate` asks nothing and resets
    nothing, and `--force` fails naming `push` and `verify`, 04's way out of a key renewed in place. It lists nothing,
    and its revoke runs nothing and counts the password as ended (ARCHITECTURE §6): the ledger is its list.
  - `logfire`: an API key of one project that may send or query, made, listed and revoked with a management key of
    the organisation (a `logfire` connection in the keychain), held to the table's project and scopes by Logfire's own
    answer and revoked again where they differ; a revoke answered `404` counts as ended (ARCHITECTURE §6), where
    hausmeister failed.
  - `gemini`: a key of one Google project limited to the Gemini API and, where the table says so, to some callers'
    addresses, through `gcloud services api-keys`; a limited key is proven by a `403` carrying the reason Google gives
    a caller outside its allowed addresses, which task 8.1 records, never by the status alone (Decision 11).
- Built-in try types `neon`, `logfire`, `logfire-query` and `gemini`, ported from hausmeister's tries.
- Every probe and try of 08 answers 04's `Unanswered` where its request got no answer or a status of 500 or above (a
  storage pair's listing nothing answered or an S3 error of 500 or above; a role password's sign-in no server
  answered), a try failing with one, so an outage keeps a pending key; every revoke answers `None`, no propagation
  time (04's Decisions 6 and 11; design.md Decision 17).
- Every seam is a field without a default, as 01 decided: the `Runner`, `ask`, the role password's clock
  (02's `safety.Clock`, handed as `Seams.clock`; 01's `patient_probe` now takes a clock and pauses with its `sleep`) and
  the Neon providers' library calls (`sign_in`, `url_parameters`, `list_buckets`, with the signatures of
  Decision 3). 02's registry hands the real ones, `load_libraries` among them, which no `Seams` field holds; tests of
  the storage pair and the role password build their provider with fakes (a decision-log entry).
- The table states what a role password's targets must be (a password line or a URL line, each with
  `copied = false`, so no copy of a store gets the role's password) and holds its `role` to a lowercase identifier,
  so no text of the table reaches the owner's statement beyond the role's name (Decision 8).
- A new Neon key or Gemini key whose answer does not hold it is named for a person to revoke, as Logfire's is.
- `safety.ask` takes a body limit per call and its answer carries the objects of a JSON list as `rows` (none by
  default, so every `Answer` built today still builds), an empty list told apart from no list (Decision 10), for
  Logfire's list of keys.
- No module but `providers/neon_libraries.py` imports `boto3`, `botocore`, `psycopg` or that submodule, which a test
  reads with `ast` over the whole package (Decision 2); the dev group's `keyrotator[neon]` and S3 stubs reach the mypy
  hook, which runs in the project's environment since 00, with no edit of `.pre-commit-config.yaml` (Decision 1).
- 87 of hausmeister's 99 tests of these providers are ported under their names, with neutral names in place of its
  projects, branches, roles and keys; one that reads hausmeister's own role script is replaced by a test of the
  table's field; the 11 that check hausmeister's own table stay there.
- One change in three pull requests: Neon with the extra and the registry (tasks 0 to 4), Logfire with `safety.ask`
  (5 to 7), Gemini (8 and 9) (Decision 15). Task 0.1 first holds the names and titles this plan takes from 01, 02 and
  04 against their merged text, and re-copies any MODIFIED block from it (Decision 16).
- Not **BREAKING**: new types and extras; `patient_probe` is internal.

## Capabilities

### New Capabilities
- `connectors/neon`: the `[neon]` extra, the three Neon providers, the role password's renewal and the `neon` try.
- `connectors/logfire`: the Logfire provider, its connection and its two tries.
- `connectors/gemini`: the Gemini provider and its try.

### Modified Capabilities
- `core/table`: the table accepts the Neon, Logfire and Gemini types with their fields, the project a `neon` try is
  given, a role password's two target shapes (each with `copied = false`) and its identifier rule (ADDED requirements
  alone: 02 states its lists of types as an open registry that each connector extends, design.md Decision 13).
- `core/safety`: a request's body limit per call and an answer's JSON list (an ADDED requirement).

## Impact

- Code: `keyrotator/providers/neon.py`, `neon_libraries.py`, `logfire.py`, `gemini.py`; `steps.reset`, the routing in
  `steps.rotate` and `patient_probe`'s clock in `keyrotator/steps.py`; the registry entries in `keyrotator/table.py`;
  `Answer` and `ask` in `keyrotator/safety.py`; `pyproject.toml` and `uv.lock` (extras, dev group, the boto3 type
  stubs).
- Tests: `tests/unit/test_neon_extra.py`, `test_neon_libraries.py`, `test_neon_project_key.py`,
  `test_neon_storage_key.py`, `test_neon_role_password.py`, `test_logfire.py`, `test_gemini.py`,
  `test_vendor_fixtures.py`, additions to `test_table.py`, `test_safety.py` and `test_package.py`; fixtures under
  `tests/unit/fixtures/neon/`, `logfire/` and `gemini/`.
- Docs: VENDOR-FACTS gains §8 Neon, §9 Logfire and §10 Google API keys; ARCHITECTURE §3, §6, §9, §12 and four
  decision-log entries (§13); TESTING §1 (the seam `libraries`); AGENTS.md Code Structure; README (the extras);
  CHANGELOG `## Unreleased`.
- External systems: the `neon` CLI and `https://console.neon.tech/api/v2`, Neon Object Storage's S3 endpoints, a Neon
  branch's Postgres; Logfire's API (`https://api-eu.pydantic.dev/api/v1`) and data hosts
  (`https://logfire-<region>.pydantic.dev`); the `gcloud` CLI and `https://generativelanguage.googleapis.com`; the
  macOS keychain (the Logfire management key) through 01's connection; the file system of the checkout, whose value
  files and ledger the role password's renewal writes. Unit tests reach none of them but `tmp_path` and a closed port
  of `127.0.0.1`.
- Risks: Neon's credentials for Object Storage are a private-beta API (design.md, Risks).
- Open questions: every fact these providers use comes from hausmeister's code; VENDOR-FACTS holds none of them, so
  tasks 1.1, 5.1 and 8.1 record each with its official source, Google's reason for an address block among them, the
  owner records sanitised sandbox answers for what no page shows (🖐 1.2, 5.2, 8.2), and Q1 to Q3 of design.md name
  what is still open.
- Linear: MAX-13; pull requests A and B say `Part of MAX-13`, C `Closes MAX-13` (AGENTS.md, Linear).
