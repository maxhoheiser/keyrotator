# Proposal

## Why

OpenRouter now enforces a guardrail as up to three **policies**, one per type (`budget`, `model_availability`,
`moderation`). Changes through the guardrails API still flow into the policies, but a policy edited in the dashboard
or the policies API becomes a copy that no longer follows its guardrail, and from then on "the guardrail no longer
shows what is actually enforced" (VENDOR-FACTS §6, Guardrail Policies). The key tool knows nothing of it: `guardrails`
sets a guardrail with `PATCH /guardrails/{id}` and reports it set, and `check` proves a key only by what OpenRouter
names to the key itself. After one edit in the dashboard, a repository's table can say 50 USD a month and two models
while OpenRouter enforces something else, and neither command says so. OpenRouter's guide says the key-assignment
responses tell it: `managed_by` (`legacy` or `policies`) and `legacy_policy_types` (the types that still follow the
guardrail). ARCHITECTURE OQ-3 asks whether `check` compares the policies of such a key or refuses it with a pointer.

Board step **09** (`09-openrouter-guardrail-policies`, Linear **MAX-9** "09 · OpenRouter Guardrail Policies",
milestone **M1 Connectors**). It depends on **01** (`01-core-port`, MAX-5), which ports the OpenRouter provider,
`guardrails_command` and their 42 tests (`TestAKeyOfOpenRouter`, `TestTryingTheOpenRouterKey`); it blocks **12**
(`12-release-0-1-0`, MAX-16). Its live probes belong to **10** (`10-live-suite`, MAX-15).

## What Changes

- **OQ-3 is decided: refuse with a pointer** (design.md, Decision 1). keyrotator does not read or compare policies;
  it reads whether a key's types still follow the guardrail the table sets, and says so when they do not.
- `check` of an OpenRouter key, after its own proof and its record, reads with the table's management connection the
  guardrail of the table's name (`GET /guardrails`), the hash of the one key OpenRouter lists under the record's name
  (`GET /keys`) and that hash's row in the guardrail's key-assignment list (`GET /guardrails/{id}/assignments/keys`).
  A key with no row, no key or two keys of the name, no guardrail or two of the name, or a row that cannot be read
  fails with a line naming what a person does.
- A row with `managed_by` `policies` whose `legacy_policy_types` lacks `budget` or `model_availability` fails `check`
  for that key: one line names the key, its guardrail and those types, says `guardrails` no longer reaches them, names
  the two actions the owner chose on 2026-12-19 (unassign each policy copy from the key at OpenRouter; delete a copy
  where that does not return the key to its guardrail), says no source yet tells whether either does, says `push`,
  `verify` and `prune` still run on their own, and points to OpenRouter's policies-migration guide. `check` reads the
  assignment after the record, so a key the ledger did not know is recorded first and those three steps do run. A
  copy kept on purpose is a documented dead end for `check` and `cycle` until a later change (the owner's decision of
  2026-12-19).
- Only `moderation` managed by policies (a type the table never sets) fails nothing; the `ok` line names it. A
  `policies` row that lists all three types contradicts the guide and fails as a row that cannot be read.
- `guardrails` reads the key-assignment list of each guardrail it holds and names, before its one question, each key
  whose row says `policies`, by the row's `key_name` and short `key_hash`, with the types; it still sets the guardrail
  after a yes (the types that follow it do take the change), and its closing line counts those keys where there are
  any.
- No request goes under `/guardrails/policies`: the single-key assignment read there creates the assignment it reads
  and needs a read/write key (VENDOR-FACTS §6). Every new request is a `GET`: the guardrail's key-assignment list of
  the guardrails API and, for `check`, the list of keys of the keys API.
- **The code waits on OQ-3a.** OpenRouter's OpenAPI, read on 2026-12-19, states the row's `key_hash`, its `key_name`,
  the list's `offset` and `limit` (at most 100) and its access (a management key, its own workspace's guardrails), but
  lists neither `managed_by` nor `legacy_policy_types` on the row; only the guide states them, naming no endpoint.
  Task 1.1 records the facts; task 1.2 stores the row as a fixture once a source states both fields on it, and
  section 2 is blocked until then (design.md, Open Questions, names three ways out). The chosen one is a recorded
  sandbox answer holding a `policies` row that lists model availability: the output of 10's policies probe or the
  owner's own read of a throwaway guardrail.
- Not **BREAKING**: no command, flag or file changes. `check` can now fail an OpenRouter key it passed before, which is
  the point; no release exists yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `connectors/openrouter` (ADDED requirements only; 01's stay as they are, design.md Decision 8): `check` reads an
  OpenRouter key's row in its guardrail's key-assignment list and fails a key whose budget or model availability is
  managed in Guardrail Policies or whose assignment cannot be told; `guardrails` names such keys before its question;
  neither sends a request to the policies API.

## Impact

- Code: `keyrotator/providers/openrouter.py` (`OpenRouterKey.assignment_note(name)` reads the assignment and raises the
  line, answers a note, or answers nothing; `guardrails_command` names such keys) and `check` in `keyrotator/steps.py`,
  which calls it for an OpenRouter key. No new dependency, no new public name, no table field.
- External systems: OpenRouter's management API at `https://openrouter.ai/api/v1`: `GET /guardrails`,
  `GET /guardrails/{id}/assignments/keys` and `GET /keys`, with the management key the table's connection reads from
  the login keychain (01's `openrouter_connection()`). `check` of an OpenRouter key now needs that connection, as
  `rotate` and `list` do.
- Tests: `tests/unit/test_openrouter_policies.py`, importing 01's OpenRouter fake from `tests.unit.test_openrouter`,
  fed with rows of `tests/unit/fixtures/openrouter/guardrail_key_assignments.json` (task 1.2: OpenRouter's documented
  `KeyAssignment` example with `managed_by` and `legacy_policy_types` as the source that settles OQ-3a gives them;
  TESTING §1); 01's OpenRouter tests keep their assertions, two `guardrails` tests gaining setup lines (design.md
  Decision 7).
- Docs: VENDOR-FACTS §6 (the row, the list's parameters, the access, task 1.1; the two fields on the row and their
  source, task 1.2); ARCHITECTURE §12 (OQ-3a to OQ-3c with task 1.1, OQ-3a answered with task 1.2, OQ-3 decided with
  task 2.2), §2 and §3; AGENTS.md Code Structure; CHANGELOG `## Unreleased`.
- Open questions: OQ-3, decided here. Its sub-questions are design.md's Open Questions: OQ-3a (the two fields on the
  row) blocks section 2; OQ-3b (whether a key's own answer shows a policy's budget, which decides the line `check`
  prints after an edit) and OQ-3c (whether unassigning or deleting the copy returns a type under its guardrail) are
  probed by 10's policies probe on a throwaway guardrail (10's D15, task 6.2, 🖐 7.12), never on the live suite's
  standing guardrail.
- Linear: MAX-9. The pull request opens with `Closes MAX-9`.
