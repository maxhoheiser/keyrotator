# Spec Delta

## ADDED Requirements

### Requirement: Check reads the guardrail assignment of an OpenRouter key
Once an OpenRouter key passes its own proof and the ledger names the key the files hold, `check` SHALL read with the management connection the guardrail of the table's name, the hash of the one key listed under the record's name (`GET /keys`) and that hash's row in the guardrail's key-assignment list (`GET /guardrails/{id}/assignments/keys`), judge that row alone, and pass the key where it says `managed_by` `legacy`.

#### Scenario: Every type follows the guardrail
- **WHEN** `check openrouter` runs for a key whose own proof passes and whose record is the one key OpenRouter lists as `the-repository-review-20261219`, and the guardrail's list holds its row with `managed_by` `legacy` beside another key's row with `managed_by` `policies` and an empty `legacy_policy_types`
- **THEN** it prints "openrouter: ok, the files hold the-repository-review-20261219" with nothing after it, and the step exits 0

#### Scenario: The key is not assigned to its guardrail
- **WHEN** `check openrouter` runs for such a key and the guardrail's list holds two rows of other keys and none of the key's hash
- **THEN** it prints "openrouter: OpenRouter lists the key the-repository-review-20261219 in no row of the guardrail the-repository-review: it is under another guardrail or none; `rotate openrouter --force` makes one under it", and the step exits 1

#### Scenario: The management key cannot be read
- **WHEN** `check openrouter` runs for a key whose own proof passes and the login keychain gives no management key for the table's connection
- **THEN** the key fails with the connection's line "the login keychain gives no OpenRouter management key; …", the only requests sent are the key's own `GET /key` and `GET /models/user?limit=20`, and the step exits 1

### Requirement: Check fails an OpenRouter key whose assignment cannot be told
`check` SHALL fail an OpenRouter key with one line naming the record's name or the guardrail and what a person does, where OpenRouter holds no guardrail of the table's name or more than one, lists no key or more than one under the record's name, or answers a row whose `managed_by` is neither `legacy` nor `policies`, or `policies` with a `legacy_policy_types` that is no list or that lists all three types.

#### Scenario: No key of the record's name
- **WHEN** `check openrouter` runs for a key whose own proof passes and `GET /keys` lists no key named `the-repository-review-20261219`
- **THEN** it prints "openrouter: OpenRouter lists no key named the-repository-review-20261219: it was renamed or deleted there; `rotate openrouter --force` makes one it knows", no key-assignment list is read, and the step exits 1

#### Scenario: Two keys of the record's name
- **WHEN** `GET /keys` lists two keys named `the-repository-review-20261219`
- **THEN** it prints "openrouter: OpenRouter lists 2 keys named the-repository-review-20261219, so the key of the files cannot be told: a person deletes or renames all but one there", no key-assignment list is read, and the step exits 1

#### Scenario: No guardrail of the table's name
- **WHEN** `GET /guardrails` holds no guardrail named `the-repository-review`
- **THEN** it prints "openrouter: OpenRouter has no guardrail named the-repository-review: `guardrails` makes it, and `rotate openrouter --force` then makes a key under it", and the step exits 1

#### Scenario: Two guardrails of the table's name
- **WHEN** `GET /guardrails` holds two guardrails named `the-repository-review`
- **THEN** it prints "openrouter: OpenRouter holds 2 guardrails named the-repository-review: delete all but one of them there", and the step exits 1

#### Scenario: A row that cannot be read
- **WHEN** `check openrouter` runs four times for a key whose own proof passes, its row carrying in turn no `managed_by`; `managed_by` `other`; `managed_by` `policies` with `legacy_policy_types` `null`; and `managed_by` `policies` with `legacy_policy_types` `["budget", "model_availability", "moderation"]`
- **THEN** each run prints "openrouter: OpenRouter's row of the key the-repository-review-20261219 under the guardrail the-repository-review says neither that the guardrail governs it nor which types Guardrail Policies manage", and exits 1

### Requirement: Budget or models managed in Guardrail Policies fail check
Where the row says `managed_by` `policies` and `legacy_policy_types` lacks `budget` or `model_availability`, `check` SHALL keep a record it just made and fail the key with one line naming it, its guardrail and each missing type, saying `guardrails` no longer reaches them, to unassign each policy copy and delete a copy where that does not return the key, that no source says either does, that `push`, `verify` and `prune` still run, and OpenRouter's guide; never a key.

#### Scenario: The budget was edited in the dashboard
- **WHEN** `check openrouter` runs for a key whose own proof passes, whose row says `managed_by` `policies` with `legacy_policy_types` `["model_availability", "moderation"]`, beside another key's row with `managed_by` `legacy`
- **THEN** it prints "openrouter: OpenRouter manages budget of the key the-repository-review-20261219 in Guardrail Policies, which neither the guardrail the-repository-review nor `guardrails` reaches; unassign each policy copy from the key at OpenRouter, and delete a copy where unassigning it does not return the key to its guardrail, though no source yet says either does; `push`, `verify` and `prune` still run on their own; see https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md", the output holds neither the key of the file nor the management key, and the step exits 1

#### Scenario: Every type is managed in policies
- **WHEN** `check openrouter` runs for a key whose own proof passes and whose row says `managed_by` `policies` with an empty `legacy_policy_types`
- **THEN** it prints "openrouter: OpenRouter manages budget, model_availability and moderation of the key the-repository-review-20261219 in Guardrail Policies, which neither the guardrail the-repository-review nor `guardrails` reaches; unassign each policy copy from the key at OpenRouter, and delete a copy where unassigning it does not return the key to its guardrail, though no source yet says either does; `push`, `verify` and `prune` still run on their own; see https://openrouter.ai/docs/guides/features/guardrails/policies-migration.md", and the step exits 1

#### Scenario: A key the ledger does not know is recorded before its assignment fails
- **WHEN** `check openrouter` runs for a key whose own proof passes, the ledger holds no record of `openrouter`, OpenRouter lists one key, `the-repository-review-20261219`, and its row says `managed_by` `policies` with `legacy_policy_types` `["model_availability", "moderation"]`
- **THEN** it prints "openrouter: recorded in the ledger as the-repository-review-20261219", then the line of "The budget was edited in the dashboard", the step exits 1, and the ledger holds that record

#### Scenario: Cycle stops at check
- **WHEN** `cycle openrouter` runs for a key whose row says `managed_by` `policies` without `budget` in `legacy_policy_types`
- **THEN** it prints "cycle: stopped at `check`; no later step ran." and no store is asked

#### Scenario: Push, verify and prune still run
- **WHEN** after the `check` of "A key the ledger does not know is recorded before its assignment fails", `push openrouter` answered yes, `verify openrouter` and `prune openrouter` run in turn for that key with one store
- **THEN** each of the three exits 0, none of them sends a request to a key-assignment list, and none prints a line about Guardrail Policies

### Requirement: Moderation managed in Guardrail Policies fails nothing
Where the row says `managed_by` `policies` and `legacy_policy_types` holds `budget` and `model_availability` but not `moderation`, `check` SHALL pass the key and its `ok` line SHALL say that OpenRouter manages `moderation` in Guardrail Policies, which the table does not set.

#### Scenario: Only moderation was edited
- **WHEN** `check openrouter` runs for a key whose own proof passes and whose row says `managed_by` `policies` with `legacy_policy_types` `["budget", "model_availability"]`
- **THEN** it prints "openrouter: ok, the files hold the-repository-review-20261219; OpenRouter manages moderation in Guardrail Policies, which the table does not set", and the step exits 0

### Requirement: Guardrails names the keys it no longer reaches
Before its one question, `guardrails` SHALL read, through the connection that sets it, the key-assignment list of each guardrail of the table that OpenRouter holds and name under it each key whose row says `managed_by` `policies`, by its `key_name` and the first 12 characters of its `key_hash`, with the types missing from `legacy_policy_types`. After a yes it SHALL set the guardrail as before; where there are such keys, its closing line SHALL count them.

#### Scenario: One key under the guardrail follows a policy
- **WHEN** `guardrails` runs for a table with one guardrail, OpenRouter holds it with two rows, one says `managed_by` `policies` with `legacy_policy_types` `["model_availability", "moderation"]`, and the person types yes
- **THEN** before the question it prints that row's line "  the key the-repository-review-20261219 (c56454edb818) follows Guardrail Policies for budget: setting this guardrail does not reach it", the guardrail is set with one `PATCH`, the closing line is "guardrails: done. `check openrouter` holds each key to its own; 1 key(s) named above follow Guardrail Policies, which this did not set.", and the step exits 0

#### Scenario: Every key follows the guardrail
- **WHEN** `guardrails` runs and every row of the guardrail's key-assignment list says `managed_by` `legacy`
- **THEN** the output names no key and no policy type, and the question and the closing line are the ones `guardrails` printed before this change

#### Scenario: A no sets nothing
- **WHEN** `guardrails` names a key managed in policies and the person answers anything but yes
- **THEN** no request but `GET` requests is sent and it ends "guardrails: nothing set."

#### Scenario: Two guardrails through two connections
- **WHEN** `guardrails` runs for a table whose two guardrails, both held by OpenRouter, are set through two connections with two management keys
- **THEN** each guardrail's key-assignment list is read once, with the management key of the connection that sets that guardrail

### Requirement: No request goes to the policies API
`check` and `guardrails` SHALL send no request whose URL contains `/guardrails/policies`, because reading a single-key assignment there creates it and needs a read/write management key (VENDOR-FACTS §6). Every request either step adds SHALL be a `GET`.

#### Scenario: A key managed in policies is checked and its guardrail set
- **WHEN** `check openrouter` runs for a key the ledger records, whose own proof passes, with OpenRouter listing one guardrail, two keys and two rows, the key's saying `managed_by` `policies` without `budget`, and then `guardrails` runs for that table and is answered yes
- **THEN** the requests of `check` are exactly `GET /key`, `GET /models/user?limit=20`, `GET /guardrails?limit=25&offset=0`, `GET /keys?include_disabled=true&offset=0`, `GET /keys?include_disabled=true&offset=2` and `GET /guardrails/<id>/assignments/keys?limit=100&offset=0`, those of `guardrails` exactly `GET /guardrails?limit=25&offset=0`, `GET /guardrails/<id>/assignments/keys?limit=100&offset=0` and `PATCH /guardrails/<id>` (paths under `https://openrouter.ai/api/v1`), and no request URL contains `/guardrails/policies`
