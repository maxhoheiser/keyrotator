# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 on `main`** (01's design, Decisions 1, 3, 4, 10, 14 and 16). `keyrotator/providers/openrouter.py` holds
  `Guardrail`, `OpenRouterKey`, `OpenRouterTry`, `openrouter_connection()` and `guardrails_command`. `OpenRouterKey`
  takes the guardrail, the connection and an `ask` field (the HTTP seam, `safety.ask` by default): it issues a key
  (`POST /keys`) and assigns it to its guardrail (`POST /guardrails/{id}/assignments/keys`), deleting it again where
  that fails; it lists keys (`GET /keys?include_disabled=true`, paged to the first empty page) and revokes one by its
  hash (`DELETE /keys/{hash}`); it proves a key by itself, without the management key (`check_active_credentials`:
  what `GET /key` names to the key and the models it may call). `guardrails_command` finds each guardrail of the table
  by name (`GET /guardrails?limit=25`, paged by `offset` until `total_count`; `guardrail_of` answers the one row of a
  name, `None` for none, and fails for two), shows what OpenRouter holds, asks once, and sets each with
  `PATCH /guardrails/{id}` or makes it with `POST /guardrails`, each through the connection and `ask` of the first key
  under it (01's Decision 16). `Guardrail.body` sends `allowed_models`, `limit_usd`, `reset_interval` and
  `include_byok_in_budgets`, nothing of moderation. The management key comes from the login keychain through the
  connection `openrouter_connection()` makes, a `KeychainConnection` whose `secret()` reads at a terminal only.
  `check(config, key)` lives in `keyrotator/steps.py`, the one module that knows the built-in classes; every step runs
  through `steps.dispatch(config, words)`. Tests: the key tool's `TestAKeyOfOpenRouter` and
  `TestTryingTheOpenRouterKey` with their OpenRouter fake, ported into `tests/unit/test_openrouter.py`, plus 01's two
  connection tests (01's Decisions 14 and 16).
- **What `check` does today** (the key tool's `check`, ported). The key's own proof, then the ledger's record of the
  key the files hold (`recorded`: the last record where the digest matches, else a key the provider lists exactly once
  under the name, which it records and saves at once, printing `<key>: recorded in the ledger as <name>`). A failure
  prints `<key>: <line>`; a pass prints `<key>: ok, the files hold <name>` and what the provider adds after a `;` (a
  `ByHand` key's answer). Nothing reads an assignment. `check <place>` runs the same `check` for every key of the
  place's file; `check envs` tries each key by its provider's proof alone. `push`, `verify` and `prune` never call
  `check` or the proof, but `push` sends only a recorded key and `verify` answers a key the ledger does not know with
  "the ledger does not know the key of the files; `check <key>` records it" (01's core/steps).
- **What OpenRouter states** (VENDOR-FACTS §6). The migration guide (read 2026-12-18 and again 2026-12-19): the three
  policy types and their settings; edits in Guardrail Policies do not flow back; an edited policy is a copy "in that
  workspace" with a new ID; "Guardrail member and API key assignment responses include two fields", `managed_by` and
  `legacy_policy_types`, without naming an endpoint; of the **migrated** policy, "You can't delete a migrated policy
  directly. Unassign it, or delete the guardrail"; nothing on whether a **copy** can be deleted, and nothing on how a
  type returns under its guardrail. OpenRouter's OpenAPI (read 2026-12-19, Decision 2): the key-assignment row carries
  `key_hash` and `key_name`, and **neither `managed_by` nor `legacy_policy_types`**.

## Goals / Non-Goals

**Goals:**
- `check` never passes an OpenRouter key whose budget or models the table no longer governs, and `guardrails` never
  says it set what it no longer reaches.
- Every new call is a `GET` with the connection the table already has: the guardrail's key-assignment list (guardrails
  API) and, for `check`, the list of keys (keys API).

**Non-Goals:**
- No reading, comparing or writing of policies (`/guardrails/policies/*`), and no table field for them.
- No repair: keyrotator does not unassign, delete or overwrite a policy copy, and does not delete a guardrail.
- `check envs` tries an OpenRouter key by its own proof, as 01 has it; `check <key>` and `check <place>` read the
  assignment (a place runs `check` for each key of its file).
- `list`, `rotate`, `push`, `verify` and `prune` are unchanged. A key `rotate` makes is assigned to its guardrail as
  before; whether its row then says `policies` is the live suite's question (OQ-3c).

## Decisions

### 1. OQ-3: refuse with a pointer, for the types the table sets (ARCHITECTURE §12 OQ-3, §6)

`check` fails an OpenRouter key whose row says `managed_by` `policies` and whose `legacy_policy_types` lacks `budget`
or `model_availability`, with one line that names the types, the two actions a person tries and OpenRouter's guide.
Reasons:

- **The table cannot be compared with a copy it never wrote.** A policy edited in the dashboard is the owner's
  deliberate act in OpenRouter; keyrotator cannot tell which of the two is meant to win, so it tells and passes
  nothing it cannot prove. No table change makes such a key pass: `check` judges `managed_by` and
  `legacy_policy_types`, not values, and the copy keeps the key `policies` whatever the table says.
- **Comparing needs calls keyrotator must not make.** The policies' assignments of one key are read through
  `GET /guardrails/policies/assignments/api-keys/{hash}`, which creates the assignment it reads and needs a read/write
  key (VENDOR-FACTS §6): a write inside `check`, which is read-only (ARCHITECTURE §2).
- **The table would need a second model of the same rule.** A guardrail is what keyrotator sets; a policy per type
  is a different object with its own ID, assignments and workspace default.

**What a person can do** (the owner's answer of 2026-12-19 to round 2's question 1, option C). Two actions, both at
OpenRouter and in this order: unassign each policy copy from the key; where that does not return the key to its
guardrail, delete the copy. No source says that either does: VENDOR-FACTS §6 states that an edit makes a copy with a
new ID and that the **migrated** policy cannot be deleted directly, and says nothing of deleting a copy or of how a
type returns (OQ-3c). The line names both actions and says so. 10's policies probe tries the same two, unassign and
then delete, on its throwaway guardrail (10's D15, step 3), so its answer covers what the line prints. **A copy kept on
purpose is a documented dead end** (the owner's decision of 2026-12-19): `check`, and so `cycle`, fail for that key
until a later change offers a way to accept the copy. `push`, `verify` and `prune` read no assignment, and `check`
keeps the record it made before the assignment failed (Decision 4), so they still run on their own, which the line
names: the key can still be sent, proven in its stores and its predecessor revoked step by step.

*Rejected:* (a) compare the policies with the table (above); (b) overwrite the copy with `PUT
/guardrails/policies/{type}/{id}`: undoes a deliberate edit, writes outside the guardrail the table names, and needs
shapes no source states; (c) warn and pass: a passing `check` would claim that the table governs the key, and `cycle`
would go on to `push` and `prune` on that claim; (d) ignore it (today): `check` may pass a key whose enforced budget
differs, depending on what `GET /key` names to it (OQ-3b); (e) a table field per guardrail that accepts the copy, or
failing on `budget` only and passing `model_availability` with a note: not in this change (the owner's answer of
2026-12-19), a later change if wanted; (f) one action only in the line (unassign alone, or delete alone): no source
says which works, and the owner chose to name both with the probe trying both.

Only `budget` and `model_availability` fail a key: they are what `Guardrail.body` sets (`limit_usd`, `reset_interval`,
`include_byok_in_budgets`; `allowed_models`), the settings VENDOR-FACTS §6 lists under those two types. `moderation`
managed in policies is named on the `ok` line and fails nothing, because the table never sets it.

### 2. The signal is read from the guardrail's key-assignment list (VENDOR-FACTS §6, Guardrails API)

`GET /guardrails/{id}/assignments/keys?limit=100`, paged by `offset` with the helper 01 ports for `GET /guardrails`
(it stops at `total_count`, never asking past the end). The guardrail is found by name in `GET /guardrails` as `rotate`
and `guardrails` already find it (`guardrail_of`). What OpenRouter's OpenAPI states of this list, read on 2026-12-19
at https://openrouter.ai/docs/openapi/openapi.yaml (operation `listGuardrailKeyAssignments`, schemas
`ListKeyAssignmentsResponse` and `KeyAssignment`):

| Asked | What the OpenAPI states |
|---|---|
| The row's hash field | `key_hash`, required, "Hash of the assigned API key"; beside it `key_name` ("Name of the API key"), `key_label`, `id`, `guardrail_id`, `assigned_by` (string or null), `created_at`, all seven required. The documented example holds exactly these seven. |
| `managed_by` | **Not stated**: no property of `KeyAssignment`, nor anywhere in the file. |
| `legacy_policy_types` | **Not stated**, likewise. |
| Query parameters | `offset`: integer ≥ 0 or null, default 0; `limit`: integer 1 to 100, default 50 ("max 100"). Pagination `offsetLimit` over `$.data`. |
| Response | `{ data: KeyAssignment[], total_count }`, both required; `total_count` is "Total number of key assignments for this guardrail". |
| Access level | "Management key required"; "A workspace-scoped management key reaches only guardrails in its own workspace; any other guardrail returns 404"; 403 "Only management keys can perform this operation". The operation names no grant. The management-keys guide (https://openrouter.ai/docs/guides/overview/auth/management-api-keys.md): a Read only key "can call every read (`GET` …) that a read/write key of the same scope can call"; Custom keys grant chosen resources, and the guide names none for this list. The OpenAPI calls `guardrails:read` "guardrail read access" for a Custom key in `KeyBudget.guardrail_id`, not on this operation. The table's connection issues keys (`POST /keys`), so it is a read/write key of the workspace and reads the list either way. |

**So the block of task 1.2 holds as of 2026-12-19.** The hash field, the parameters and the access level are settled;
`managed_by` and `legacy_policy_types` are stated only by the guide, for "API key assignment responses", naming no
endpoint. Task 1.1 records these facts; task 1.2 stores the row once a source states both fields on it, and section 2
is **Blocked** on that (Open Questions, OQ-3a).

*Rejected:* `GET /guardrails/assignments/keys` (every key assignment of the workspace, same `KeyAssignment` rows): it
reads the other repositories' assignments too, and the per-guardrail list already holds every row this check needs.
*Rejected:* the policies API (Decision 1).

### 3. `check` finds the key's row by the hash of the one key of the record's name (ARCHITECTURE §2, `check`)

`check` knows the key the files hold by the ledger's record (its name at OpenRouter), not by its hash: the file holds
the key alone, and `GET /key` answers a `label`, no hash (the OpenAPI's `getCurrentKey`). So the hash is the `hash` of
the one row of `GET /keys` (01's `list_credentials`) whose `name` is the record's, and the row judged is the one of
the assignment list whose `key_hash` is that hash. Every other row of the list belongs to another key and is never
judged. `GET /keys` lists every key of the workspace, so a second key of the record's name is seen wherever it is
assigned; matching the row's `key_name` alone would miss one outside the guardrail. The outcomes:

| What OpenRouter lists | `check` |
|---|---|
| no guardrail of the table's name | fails: `guardrails` makes it, then `rotate <key> --force` |
| two or more guardrails of the name | fails with `guardrail_of`'s line |
| no key of the record's name (renamed or deleted there; an expired key is not listed, `include_expired` defaults to false, but it fails its own proof first) | fails: `rotate <key> --force` makes one it knows |
| two or more keys of the name | fails: a person deletes or renames all but one; the key tool leaves two of one name to a person (`prune` refuses them) |
| one key, no row of its hash | fails: not under its guardrail, `rotate <key> --force` |
| one key, its row unreadable: no `managed_by`; a `managed_by` neither `legacy` nor `policies`; `policies` with a `legacy_policy_types` that is no list; `policies` with a list that holds all three of `budget`, `model_availability` and `moderation` | fails: the answer cannot be told (a vendor answer is validated at the boundary) |
| one key, its row `legacy` | passes |
| one key, its row `policies` lacking `budget` or `model_availability` | fails, Decision 1 |
| one key, its row `policies` lacking `moderation` alone | passes with the note, Decision 1 |

A `policies` row whose list lacks none of the three types contradicts the guide, which says `policies` means at least
one type is managed in policies and names exactly these three types: no reading of it rests on a source, so it fails
as an answer that cannot be told. *Rejected:* passing it because the table's two types follow the guardrail: that
guesses that a type the guide does not name is the one in policies. Where OpenRouter documents a fourth type,
VENDOR-FACTS records it and a later change reads it.

The reads run in that order: the guardrail, the keys, the list. A step that fails reads nothing after it.

### 4. The provider method and how `check` calls it (ARCHITECTURE §3 and §6; 01's Decision 1)

`OpenRouterKey.assignment_note(name: str) -> str | None`, where `name` is the ledger record's name (`Record.issued`).
It takes the guardrail from `self.guardrail` and the connection and `ask` it already holds, makes the reads of
Decision 3 and has three outcomes:

- it **raises `Failure`** with the line of Decision 6 where the table no longer governs the key (Decision 1) or the
  assignment cannot be told (Decision 3);
- it **answers the note** `OpenRouter manages moderation in Guardrail Policies, which the table does not set` where
  `moderation` alone is missing from `legacy_policy_types`;
- it **answers `None`** for a row that says `legacy`.

`steps.check` calls it for `isinstance(key.provider, OpenRouterKey)`, after the key's own proof passed and
`recorded` answered the record, inside the `try` that already turns a `Failure` into `<key>: <line>`; a note is added
to the `ok` line after `; `, as a `ByHand` key's answer is. **A record `recorded` made stays in the ledger when the
assignment then fails**: `recorded` saves it before it returns (the key tool's `Ledger.note`), it says which key the
files hold, which stays true, and it is what lets `push` send the key and `verify` prove it, which the policies line
promises. A call before `recorded` would leave a key the ledger did not know unrecorded for good, so `push` and
`verify` would stay blocked; the scenarios "A key the ledger does not know is recorded before its assignment fails" and
"Push, verify and prune still run" pin the order.

*Rejected:* reading `assignment_note` with `getattr` as `steps` reads `listed`, `ended` and `grants`: those are
attributes any provider, a repository's own included, may declare; this method belongs to the built-in OpenRouter
provider, and `steps` is the module that knows the built-ins and tests them with `isinstance` (the key tool's `check`
tests `ByHand | MadeHere`). *Rejected:* inside `check_active_credentials`: it gets only the secret (no name, no hash),
and `rotate` and `push` call it too, so every push of an OpenRouter key would need the management key. *Rejected:* a
new method on the provider protocol: one provider has policies.

### 5. `guardrails` tells, then sets as before (ARCHITECTURE §2, `guardrails`)

For each guardrail of the table that OpenRouter holds, `guardrails_command` reads its key-assignment list before the
question, **through the connection and `ask` that set that guardrail**: those of the first key under it (01's
Decision 16), the same pair its `GET /guardrails` and its `PATCH` use. A workspace-scoped management key answers 404
for another workspace's guardrail (Decision 2), so any other connection could fail where the setting would not. It
prints, under the guardrail's two lines, one line for each row that says `policies`: the row's `key_name`, the first
12 characters of its `key_hash` (01's short hash) and the types missing from `legacy_policy_types`. It reads no
`GET /keys`: the row carries both name and hash (Decision 2). After a yes it sets the guardrail as 01 does, because the
types that still follow it do take the change. Where there are such keys, the closing line counts them. A guardrail
OpenRouter does not hold yet has no list and is not read. *Rejected:* refusing to set a guardrail with such keys: it
would also stop the change from reaching the types and keys that still follow it.

### 6. Messages (ARCHITECTURE §2; AGENTS.md, Core Concepts)

A message names the table's key, the record's name, the guardrail and the types, never a key or the management key
(AGENTS.md, Core Concepts). Types are spelt as `legacy_policy_types` spells them (the guide's type list:
`budget`, `model_availability`, `moderation`; the policy paths spell `model-availability`; task 1.2 holds the
spelling to the source that lifts OQ-3a), in that order, joined by `, ` and ` and `. With the table's key
`openrouter`, the record `the-repository-review-20261219` and the guardrail `the-repository-review`, the lines as
printed (`openrouter: ` is the `<key>: ` that `check` puts before a failure and its `ok`):

```text
policies (fails):
openrouter: OpenRouter manages budget of the key the-repository-review-20261219 in Guardrail Policies, which neither the guardrail the-repository-review nor `guardrails` reaches; unassign each policy copy from the key at OpenRouter, and delete a copy where unassigning it does not return the key to its guardrail, though no source yet says either does; `push`, `verify` and `prune` still run on their own; see https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md

every type in policies (fails):
openrouter: OpenRouter manages budget, model_availability and moderation of the key the-repository-review-20261219 in Guardrail Policies, which neither the guardrail the-repository-review nor `guardrails` reaches; unassign each policy copy from the key at OpenRouter, and delete a copy where unassigning it does not return the key to its guardrail, though no source yet says either does; `push`, `verify` and `prune` still run on their own; see https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md

a key the ledger did not know, then policies (fails; 01's recorded line first):
openrouter: recorded in the ledger as the-repository-review-20261219
openrouter: OpenRouter manages budget of the key the-repository-review-20261219 in Guardrail Policies, … (as above)

moderation only (passes):
openrouter: ok, the files hold the-repository-review-20261219; OpenRouter manages moderation in Guardrail Policies, which the table does not set

no row:
openrouter: OpenRouter lists the key the-repository-review-20261219 in no row of the guardrail the-repository-review: it is under another guardrail or none; `rotate openrouter --force` makes one under it

no key of the name:
openrouter: OpenRouter lists no key named the-repository-review-20261219: it was renamed or deleted there; `rotate openrouter --force` makes one it knows

two keys of the name:
openrouter: OpenRouter lists 2 keys named the-repository-review-20261219, so the key of the files cannot be told: a person deletes or renames all but one there

no guardrail:
openrouter: OpenRouter has no guardrail named the-repository-review: `guardrails` makes it, and `rotate openrouter --force` then makes a key under it

two guardrails (01's guardrail_of):
openrouter: OpenRouter holds 2 guardrails named the-repository-review: delete all but one of them there

unreadable row (each of the four shapes of Decision 3):
openrouter: OpenRouter's row of the key the-repository-review-20261219 under the guardrail the-repository-review says neither that the guardrail governs it nor which types Guardrail Policies manage

no management key (01's connection line):
openrouter: the login keychain gives no OpenRouter management key; make one in the workspace ...

guardrails, under a guardrail's two lines:
  the key the-repository-review-20261219 (c56454edb818) follows Guardrail Policies for budget: setting this guardrail does not reach it

guardrails, closing line where there are such keys:
guardrails: done. `check openrouter` holds each key to its own; 1 key(s) named above follow Guardrail Policies, which this did not set.
```

The pointer is the public guide `https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md`. The
short hash `c56454edb818` is the start of the `key_hash` of OpenRouter's documented `KeyAssignment` example, which
the fixture of task 1.2 keeps.

### 7. The ported tests and the new module (TESTING §2)

01's OpenRouter tests keep their names and assertions. None of them passes `check` for an OpenRouter key (the one
`check` test fails at the key's own proof, before any assignment is read). OpenRouter's fake answers every path it was
not told with 404, so a `guardrails` test that holds a guardrail OpenRouter already has would now fail at that
guardrail's key-assignment list. Two do, and each gains setup lines only, an empty page (`{"data": [],
"total_count": 0}`) for the key-assignment list of each guardrail it holds at OpenRouter:

- the ported `test_a_missing_guardrail_is_made_and_one_that_is_there_is_set_whole` holds one (`rail-review`): one
  line; its assertions read the last two requests, which are still the `POST` and the `PATCH`;
- 01's added `test_each_guardrail_is_set_through_the_connection_of_its_first_key` (01's task 10.2) holds its
  guardrails on two connections: one line per guardrail it holds at OpenRouter. Its assertion that each list and each
  write carries its own connection's management key holds for the new reads too, because each list is read through
  its guardrail's connection (Decision 5). Where that test as merged asserts an exact list of requests, an added
  setup line cannot keep it green: task 2.3 stops there and names it in the hand-back instead of changing an assertion.

No other `guardrails` test holds a guardrail OpenRouter has (`test_keys_under_one_guardrail_through_two_connections_are_refused`
sends nothing at all), so no other list is read, and `guardrails` reads no `GET /keys` (Decision 5). A test 01 adds
that passes `check` for an OpenRouter key gains the same kind of setup line (the guardrail, the keys and the list).

The new tests go into `tests/unit/test_openrouter_policies.py`. It imports the fakes `OpenRouter` and `Sent` and the
guardrails it needs from `tests.unit.test_openrouter`, where 01's Decision 14 keeps them as fakes of one file; it
imports no `Test*` class, so pytest collects no ported test a second time, and `tests/unit/test_openrouter.py` changes
only by the setup lines above. The fixture 01's `openrouter` fixture builds inside its test class cannot be imported,
so the new module's own fixture builds the same seams: the fake as the key's `ask`, and a keychain fake that hands over
a generated management key. Its two page helpers (the guardrails page, the key-assignment page) are its own, as 01's
`guardrails` and `managed` are methods of 01's class. *Rejected:* moving the fakes to `tests/unit/keytable.py`: it
changes a file 01 just settled for a module of one change.

### 8. No requirement of 01 changes; the behaviour is ADDED (ARCHITECTURE §6)

01's requirements stay true word for word, so this change adds requirements to `connectors/openrouter` and modifies
none. "guardrails sets the table's guardrails after one question" still shows each guardrail beside what OpenRouter
holds, asks once, sets after a yes and sends nothing but lists without one; its closing line changes only where a key
is managed in policies, which none of its scenarios has. "check proves the key of the files and records it" proves a
key "the way its provider says", which for an OpenRouter key now includes its assignment, and still records it first.
"A key is proven by the models it may call" still reads no keychain where a key fails its own proof, because the
assignment is read after it. With no `## MODIFIED` block, the owner's rule that a block copied from an unarchived
sibling is re-copied at apply time has nothing to act on here; a revision that adds one makes its re-copy the first
task.

## Vendor facts used (VENDOR-FACTS §6)

| Call or field | Entry | Source |
|---|---|---|
| `GET /guardrails` → `{ data, total_count }`, `offset`, `limit` ≤ 100 | Guardrails API | https://openrouter.ai/docs/openapi/openapi.yaml |
| `GET /guardrails/{id}/assignments/keys`: `offset` (≥ 0, default 0), `limit` (1–100, default 50) → `{ data, total_count }`; row `KeyAssignment` with `key_hash`, `key_name` and five more, all required; management key; workspace scope, 404 for another workspace's guardrail | Guardrails API (task 1.1 adds the row, the parameters and the access) | https://openrouter.ai/docs/openapi/openapi.yaml (`listGuardrailKeyAssignments`) |
| `GET /keys` → `{ data }`, rows with `hash` and `name`, paged by `offset` | Management keys and `/api/v1/keys` | https://openrouter.ai/docs/openapi/openapi.yaml |
| `GET /key` answers a `label`, no hash | Management keys and `/api/v1/keys` (task 1.1 adds it) | https://openrouter.ai/docs/openapi/openapi.yaml (`getCurrentKey`) |
| Read only keys call every `GET`; Custom keys grant chosen resources | Management keys (task 1.1 adds it) | https://openrouter.ai/docs/guides/overview/auth/management-api-keys.md |
| `managed_by` (`legacy`, `policies`), `legacy_policy_types` (types still following the guardrail), in "Guardrail member and API key assignment responses"; **not in the OpenAPI's `KeyAssignment`** | Guardrail Policies (task 1.2 adds the source that states them on the row) | https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md; OQ-3a |
| The policy types and their settings; edits do not flow back; an edited policy is a copy with a new ID; the migrated policy cannot be deleted directly (unassign it or delete the guardrail); nothing on deleting a copy | Guardrail Policies | same guide |
| A single-key policy assignment read creates it and needs a read/write key | Guardrail Policies | https://openrouter.ai/docs/guides/overview/auth/management-api-keys.md |

## Libraries

None new: the standard library as 01 uses it, and 01's helpers (`ask`, the list helper, `guardrail_of`,
`list_credentials`).

## Risks / Trade-offs

- [No source states `managed_by` and `legacy_policy_types` on the row] → as of 2026-12-19 this holds: section 2 is
  blocked on OQ-3a, and 12 waits on 09. It lifts by route 2 of Open Questions (chosen): a recorded sandbox answer,
  from 10's policies probe or the owner's own read, stored by task 1.2.
- [The source spells model availability otherwise than `model_availability`] → task 1.2 stops before its commit: the
  spec's lines and Decision 6 name the spelling, so a plan update changes them before section 2.
- [A person keeps a policy copy on purpose] → `check` and `cycle` fail that key until a later change: a documented
  dead end. The line names the two actions (unassign each copy from the key; delete a copy where that does not return
  the key), says no source tells whether either does (OQ-3c), and says that `push`, `verify` and `prune` still run on
  their own.
- [`check` of an OpenRouter key now needs the management key] → it reads the same connection `rotate`, `list` and
  `guardrails` read, at a terminal only; a missing key fails that key with the line 01 already prints, after the
  key's own proof and before any request to the management API.
- [One edit copies a type for a guardrail's keys] → every key under that guardrail fails `check`. Guardrails are named
  per repository, so that is the keys of the repository whose guardrail it is; the other repositories' guardrails in
  the workspace are not touched. The live suite's own standing guardrail is never edited for this reason (10's D15).

## Migration Plan

None: no file, ledger or table changes. Rollback is reverting the commits of section 2.

## Open Questions

- **OQ-3** (ARCHITECTURE §12): decided by Decision 1; recorded as decided by task 2.2.
- **OQ-3a**, new: whether the row of `GET /guardrails/{id}/assignments/keys` carries `managed_by` and
  `legacy_policy_types`, and how `legacy_policy_types` spells model availability (the guide's type list says
  `model_availability`). The OpenAPI read on 2026-12-19 settles the rest (Decision 2) and lists neither field; the
  guide states them for "API key assignment responses" without naming an endpoint. **Blocks section 2.** It lifts by
  one of:
  1. OpenRouter's OpenAPI lists both on `KeyAssignment`: task 1.2 stores the documented example with them, and
     section 2 proceeds as planned.
  2. The guide's sentence and a recorded, sanitised answer of a sandbox workspace's list showing both fields are
     source enough (TESTING §1 accepts a recorded sandbox answer for a fake). **Chosen on 2026-12-19 (the owner's
     planning session):** route 2, unless route 1 appears first. The answer must hold a row with `managed_by`
     `policies` whose `legacy_policy_types` lists model availability, so the spelling is settled with the fields; a
     recording of `legacy` rows alone does not lift the block. Two sources serve:
     - **10's policies probe** (10's D15, task 6.2, 🖐 7.12): its step 2 prints, after the owner edited the budget
       policy of the throwaway guardrail `keyrotator-live-probe-<run>`, the key's row with its field names,
       `managed_by` and `legacy_policy_types`; it needs no part of 09. A budget edit leaves model availability under
       the guardrail, so that row lists it. No separate recording is needed where that output exists.
     - **The owner's own read** of a throwaway sandbox guardrail's list after editing its budget policy, the same
       state by hand, never on 10's standing guardrail `keyrotator-live`. It serves where 09 should not wait for 10's
       7.12, which runs only after 10's full live run (7.10).
     Task 1.2 stores the row and VENDOR-FACTS §6 cites it, and section 2 proceeds.
  3. A plan update reads the policy side instead: the OpenAPI states that a budget policy's list row
     (`listBudgetPolicies`, `GET /guardrails/policies/budget`, a read-only `GET`) carries
     `replaced_legacy_guardrail_ids` ("IDs of the v1 guardrails this policy replaced") and `is_legacy_mapped`, but
     only an `api_key_count`, not the keys. It changes Decision 1 and the requirement that no request goes under
     `/guardrails/policies`.
- **OQ-3b**, new, for the live suite (10's D15, step 2): whether what `GET /key` names to a key (the budget 01's proof
  reads) is the policy copy's or the guardrail's. It decides whether 01's proof alone already sees an edited budget;
  Decision 1 fails the key either way, but which line `check` prints after an edit depends on it: where `GET /key`
  names the copy's budget and the edit changed its amount or interval, 01's proof fails first with its own line
  ("OpenRouter holds it under no guardrail of …", 01's "A key is proven by its own budget") and no assignment is read;
  otherwise the proof passes and `check` prints the policies line of Decision 6. The OpenAPI says a
  `KeyBudget.guardrail_id` is the ID "of the guardrail policy whose budget applies", the synced policy's for a budget
  still managed through a guardrail; whether it names the copy after an edit is part of the probe.
- **OQ-3c**, new, for the live suite (10's D15, steps 2 and 3): how a type returns under its guardrail once copied,
  by unassigning the copy from the key, by deleting the copy, or by neither (the guide states only that the migrated
  policy is unassigned rather than deleted, and nothing of a copy); and whether a key `rotate` makes under a copied
  guardrail gets `policies` at once. 10's probe tries unassign, then delete, the order the line of Decision 6 names.
  Once 10's task 7.13 records the answer, a later change shortens the line to the action that works, or says that
  neither does.
- Settled by the OpenAPI read on 2026-12-19 and recorded by task 1.1: the row's hash field (`key_hash`), the list's
  query parameters and maximum `limit`, and the access level (Decision 2). (The `budgets` field of `GET /key` and
  `GET /models/user`, which 01's proof reads, are recorded by 01's task 1.2.)
