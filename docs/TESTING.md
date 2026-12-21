# keyrotator: testing

## 1. Rules for every test

- Every test carries a marker: `unit` or `live`. `pytest -m unit` is the gate; `live` never runs in a pull request.
- **No test holds a real credential, and none is committed**: a test generates the key, password or certificate it
  needs at run time (`secrets.token_hex`, a throwaway self-signed pair). A fixture names a value by its role.
- No `unittest.mock`, no `MagicMock`, no `monkeypatch.setattr` on a library's internals. A test replaces a
  boundary with a **fake that implements the same protocol** (a `Provider`, a `Store`, a `Connection`) or with a fake
  of one of the three seams keyrotator calls out through: `safety.run` (processes: `gh`, `gcloud`), `safety.ask`
  (HTTP) and `connections.Keychain`. The key tool's tests already work this way; they are ported, not rewritten.
- A unit test never reads a file outside its `tmp_path`, never reads `.env*` or a ledger of the checkout, and never
  calls a network host (a connection to a closed loopback port, to prove a library's refusal path, is no host). The
  live suite (§3) is the one exception: it reads the sandbox values of `.env.live`.
- A harness test of the repository's own configuration (`test_ci_workflows.py`, `test_own_keys.py`) reads its tracked
  files and runs `git`, `make -n` and keyrotator's `lint` and `targets`, which read no value; never a value file.
- A vendor answer a fake returns is copied from the vendor's documented example or a recorded answer of a sandbox,
  sanitised, and names its source (`# VENDOR-FACTS §Railway, variables query`); never invented.
- Where neither a documented example nor a recorded sandbox answer has the shape a test needs (a second page, a missing
  field), the fixture is built from a recorded answer and the vendor's published schema, every field one VENDOR-FACTS
  entry names, and its README line says which.

## 2. Unit tests

- `tests/unit/test_key_tool_port.py` and its siblings: the 174 tests of the key tool's `test_key_tool.py`, split by
  module as the package is (`test_files.py`, `test_ledger.py`, `test_steps.py`, `test_github_store.py`,
  `test_openrouter.py`, …). A ported test keeps its name and its assertion; a rename of an operation (§6 of
  ARCHITECTURE) changes the call, never what is asserted.
- `test_table.py`: every built-in `type` round-trips through `keyrotator.toml`; every error names its path.
- `test_lint.py`: the checks of `keyrotator lint` against small repository trees in `tmp_path`, including the
  checks each SDK's `test_key_table.py` makes today.
- `test_stages.py`: every stage transition of ARCHITECTURE §7, the resume of an interrupted cycle, the migration of
  a key-tool ledger.
- One test module per store and provider, against fakes of `ask`/`run` fed with documented vendor answers.
- `test_safety.py`: nothing a step prints, logs or raises contains a value of a value file (every test of a step
  asserts the captured output holds none of the values it generated); no value is ever in `run`'s arguments.

## 3. Live suite (on demand)

- Runs only by hand: `make test-live` on the owner's Mac, which reads the sandbox values from the environment or from
  `.env.live` of the running checkout (sandbox values only, never a consumer's), or the `live` workflow by
  `workflow_dispatch`, which reads them from the GitHub environment `live`. Never on a pull request or a schedule.
- Targets sandboxes only, each named in `env.examples/env.example.live`: the repository `maxhoheiser/keyrotator-sandbox`
  (GitHub store), an OpenRouter workspace of its own under a guardrail of 1 USD a month, a Deploybase project, a
  Railway project and a Scalingo app made for it. A sandbox holds nothing anyone else uses.
- It runs the whole cycle (`rotate` → `prune`) for one key per provider and one place per store, and leaves every
  sandbox as it found it: the keys it issued are revoked, the variables it wrote removed.
- A live test skips with a reason where its sandbox's values are missing; the workflow fails on any skip.
