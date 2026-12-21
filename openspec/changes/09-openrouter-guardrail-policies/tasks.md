# Tasks

Every task needs 01 on `main`: `keyrotator/providers/openrouter.py` (`OpenRouterKey` with its `ask` seam,
`openrouter_connection()`, `guardrails_command`, `guardrail_of`), `check` in `keyrotator/steps.py`,
`steps.dispatch(config, words)`, and 01's tests in `tests/unit/test_openrouter.py` with their OpenRouter fake
(design.md, Context). New tests go into `tests/unit/test_openrouter_policies.py`, each with the marker `unit`, running
steps through `main(config, …)` with a terminal as 01's tests give one. The module imports the fakes `OpenRouter` and
`Sent` and the guardrails it needs from `tests.unit.test_openrouter`, never a `Test*` class, and builds in its own
fixture the seams 01's `openrouter` fixture builds: the fake as the key's `ask` and a keychain fake that hands over a
generated management key (design.md Decision 7). Every key and management key the tests use is generated in the
test; every key-assignment row the fake gives is built from the fixture of task 1.2 and every other answer is copied
from OpenRouter's documented example, each naming its VENDOR-FACTS entry (TESTING §1). Each step test asserts that the
captured output holds neither the generated key nor the generated management key. No task copies a `## MODIFIED`
block from a sibling: this change has none (design.md Decision 8). The pull request opens with `Closes MAX-9`; a pull
request that lands section 1 alone, while section 2 is blocked, opens with `Part of MAX-9`.

## 1. The vendor facts

- [ ] 1.1 Read OpenRouter's OpenAPI (`https://openrouter.ai/docs/openapi/openapi.yaml`) again and add to
      `docs/VENDOR-FACTS.md` §6, with the URL and the date read (design.md Decision 2):
      - Guardrails API: `GET /guardrails/{id}/assignments/keys` (`listGuardrailKeyAssignments`): query `offset`
        (integer ≥ 0 or null, default 0) and `limit` (1 to 100, default 50); response `{ data, total_count }`, both
        required; the row `KeyAssignment` with its seven required fields (`id`, `key_hash`, `guardrail_id`,
        `key_name`, `key_label`, `assigned_by`, `created_at`) and its documented example; "Management key required";
        a workspace-scoped key reaches only its own workspace's guardrails (404 for another); 403 for a key that is no
        management key. Whether `KeyAssignment` lists `managed_by` and `legacy_policy_types`: on 2026-12-19 it lists
        neither.
      - Management keys: `GET /key` answers a `label` and no hash (`getCurrentKey`); from
        `https://openrouter.ai/docs/guides/overview/auth/management-api-keys.md`, a Read only key calls every `GET` a
        read/write key of its scope can, a Custom key the resources it grants, and the guide names no grant for the
        guardrail lists.
      - Guardrail Policies: the sentence "A migrated policy cannot be deleted directly" gains that it is said of the
        migrated policy, and that the guide says nothing of deleting the copy an edit makes (design.md Decision 1).
      - `docs/ARCHITECTURE.md` §12: rows OQ-3a, OQ-3b and OQ-3c as design.md, Open Questions, states them.

      Verify: `grep -n "key_hash" docs/VENDOR-FACTS.md` shows the entry under Guardrails API with its URL;
      `grep -n "OQ-3a" docs/ARCHITECTURE.md` shows the row; `uv run pytest tests/unit -q` and `make specs` pass.
      Commit `Docs: record the fields of a guardrail's key assignments`.
- [ ] 1.2 **Blocked:** OQ-3a, until route 1 or route 2 of design.md, Open Questions, gives a source that states
      `managed_by` and `legacy_policy_types` on a key-assignment row. Route 2 is chosen: 🖐 the owner hands over either
      the output of 10's policies probe (10's D15 step 2, 🖐 7.12) or their own read of a throwaway sandbox
      guardrail's `GET /guardrails/{id}/assignments/keys` after editing that guardrail's budget policy, never 10's
      standing guardrail `keyrotator-live`. Until it exists, stop after task 1.1 and name OQ-3a in the hand-back.
      Then store one page as `tests/unit/fixtures/openrouter/guardrail_key_assignments.json`
      (`{ "data": [...], "total_count": n }`) and list it in `tests/unit/fixtures/openrouter/README.md` with its
      source (route 1: the OpenAPI's URL and the date read; route 2: "recorded from a sandbox workspace", the date and
      which of the two sources) and what was replaced:
      - its rows hold exactly the field names the source shows; it holds a row with `managed_by` `policies` whose
        `legacy_policy_types` lists model availability, and the `legacy` row where the source shows one (D15 step 1
        does);
      - nothing of the sandbox is kept: `id`, `key_hash`, `guardrail_id`, `key_name`, `key_label` (it holds a part
        of the key), `assigned_by` and `created_at` take the values of OpenRouter's documented `KeyAssignment`
        example (`key_hash` starting `c56454edb818`, `key_label` `prod-key`); only `managed_by` and
        `legacy_policy_types` keep the recorded values;
      - where the source spells model availability otherwise than `model_availability`, stop before the commit and
        name it: the spec's lines and design.md Decision 6 name that spelling, so a plan update changes them first.

      Add to `docs/VENDOR-FACTS.md` §6, Guardrails API: the two fields on the key-assignment row, the spelling of
      model availability and what a `legacy` row carries in `legacy_policy_types` (where shown), with the source as
      the README names it and the fixture's path; mark OQ-3a answered with its date in `docs/ARCHITECTURE.md` §12.

      Verify: `uv run python -m json.tool tests/unit/fixtures/openrouter/guardrail_key_assignments.json` parses;
      `grep -n "guardrail_key_assignments.json" tests/unit/fixtures/openrouter/README.md docs/VENDOR-FACTS.md` finds
      both; `uv run pre-commit run --files tests/unit/fixtures/openrouter/guardrail_key_assignments.json` passes;
      `uv run pytest tests/unit -q` and `make specs` pass. Commit
      `Docs: record the policy fields of a guardrail's key assignment`.

## 2. Reading the assignment

- [ ] 2.1 **Blocked:** OQ-3a (task 1.2). Add `OpenRouterKey.assignment_note(name: str) -> str | None` to
      `keyrotator/providers/openrouter.py` (design.md Decisions 2 to 4, the lines of Decision 6): the guardrail by
      name (`GET /guardrails`, `guardrail_of`), the hash of the one key of `name` (`GET /keys`, 01's
      `list_credentials`), the guardrail's rows (`GET /guardrails/{id}/assignments/keys?limit=100`, paged until
      `total_count`), and the row of that hash alone judged by `managed_by` and `legacy_policy_types`: it raises
      `Failure` with the line, answers the moderation note, or answers `None`. A test row is a row of the fixture of
      task 1.2 with its `key_hash` and `key_name` replaced where the test needs another key (other keys' hashes are
      generated) and `managed_by` and `legacy_policy_types` set as the test says. Tests first, calling the method
      directly:
      `test_the_fixture_holds_the_rows_of_its_source` (every row carries the seven fields of `KeyAssignment`,
      `managed_by` and `legacy_policy_types`; one row says `policies` and lists `model_availability`, the spelling of
      design.md Decision 6),
      `test_a_row_that_follows_the_guardrail_answers_nothing`,
      `test_moderation_alone_in_policies_answers_the_note`,
      `test_budget_in_policies_raises_the_line_with_the_types_in_order`,
      `test_only_the_row_of_the_keys_hash_is_judged` (the key's row `legacy` beside another key's `policies` answers
      `None`; the two swapped raises),
      `test_the_rows_are_read_page_after_page_until_their_total` (a page of 100 and one of 1 with a total of 101:
      offsets 0 and 100, nothing after),
      `test_the_reads_stop_at_the_first_that_fails` (no guardrail: no `GET /keys`; no key of the name: no list).
      Docs in the same commit: `docs/ARCHITECTURE.md` §3, the `openrouter.py` line names the read of a key's row in
      its guardrail's key-assignment list; `AGENTS.md` Code Structure, the `providers/openrouter.py` line 01 adds
      says the same.

      Verify: `uv run pytest tests/unit/test_openrouter_policies.py -q` passes; `uv run pytest tests/unit -q` passes
      with 01's OpenRouter tests unchanged and collected once (`git diff main -- tests/unit/test_openrouter.py` prints
      nothing; `uv run pytest --collect-only -q tests/unit/test_openrouter_policies.py | grep -c TestAKeyOfOpenRouter`
      prints 0); `grep -n "key-assignment" docs/ARCHITECTURE.md AGENTS.md` finds both lines. Commit
      `Feature: read the guardrail assignment of an OpenRouter key`.
- [ ] 2.2 **Blocked:** OQ-3a (task 1.2). Make `steps.check` call `assignment_note(record.issued)` for
      `isinstance(key.provider, OpenRouterKey)`, after the key's own proof and after `recorded` answered (and saved)
      the record, inside the `try` that turns a `Failure` into `<key>: <line>`, and add a note to the `ok` line after
      `; ` (design.md Decision 4). Tests first:
      `test_check_passes_a_key_whose_row_follows_the_guardrail`,
      `test_check_fails_a_key_not_assigned_to_its_guardrail`,
      `test_check_without_the_management_key_sends_nothing_to_the_management_api`,
      `test_check_fails_where_no_key_of_the_records_name_is_listed`,
      `test_check_leaves_two_keys_of_the_records_name_to_a_person`,
      `test_check_fails_without_the_guardrail_of_the_tables_name`,
      `test_check_fails_with_two_guardrails_of_the_tables_name`,
      `test_check_fails_a_row_that_cannot_be_read` (parametrized over the four rows of the spec's scenario: no
      `managed_by`, `managed_by` `other`, `policies` with `legacy_policy_types` `null`, `policies` listing all three
      types),
      `test_check_fails_a_key_whose_budget_is_managed_in_policies`,
      `test_check_names_every_type_when_none_follows_the_guardrail`,
      `test_check_records_a_key_the_ledger_does_not_know_before_its_assignment_fails` (an empty ledger and one key of
      the name: the recorded line, then the policies line, exit 1, and the ledger read back from disk holds the
      record),
      `test_cycle_stops_at_check_for_a_key_managed_in_policies`,
      `test_push_verify_and_prune_run_and_read_no_assignment` (its own empty ledger and one key of the name, the same
      `check` as the test before, then with one store from 01's store fakes: `push` answered yes, then `verify`, then
      `prune`, each exits 0, no request after the `check` holds `/assignments/keys`, and no line after it names
      Guardrail Policies),
      `test_check_names_moderation_managed_in_policies_and_fails_nothing`.
      Each asserts the exact line of the spec's scenario. Docs in the same commit: `docs/ARCHITECTURE.md` §2, the
      `check` row says an OpenRouter key's guardrail assignment is read too, with the management connection, after
      the record; §12, OQ-3 decided by change 09 on its date (`check` fails a key whose `budget` or
      `model_availability` is managed in Guardrail Policies and names the two actions: unassign each copy, delete a
      copy where that does not return the key; a copy kept on purpose is a dead end until a later change; no request
      to the policies API); `CHANGELOG.md` `## Unreleased` / `### Added`: `check` fails an OpenRouter key managed in
      OpenRouter's Guardrail Policies.

      Verify: `uv run pytest tests/unit/test_openrouter_policies.py -q` passes; `uv run pytest tests/unit -q` passes
      with 01's OpenRouter tests unchanged (design.md Decision 7); `uv run pytest tests/unit/test_release_docs.py -q`
      passes; `grep -n "OQ-3" docs/ARCHITECTURE.md` shows the decision with change 09. Commit
      `Feature: fail an OpenRouter key managed in Guardrail Policies`.
- [ ] 2.3 **Blocked:** OQ-3a (task 1.2). Make `guardrails_command` read the key-assignment list of each guardrail
      OpenRouter holds before its question, through the connection and `ask` that set that guardrail, name each row
      that says `policies` by its `key_name`, its short `key_hash` and its missing types, and count them in the closing
      line where there are any (design.md Decision 5). Tests first:
      `test_guardrails_names_a_key_it_no_longer_reaches_and_sets_the_guardrail` (the named row is the fixture's
      `policies` row with `key_name` `the-repository-review-20261219` and the fixture's `key_hash`),
      `test_guardrails_without_such_a_key_prints_what_it_printed_before`,
      `test_guardrails_sets_nothing_without_a_yes`,
      `test_guardrails_reads_each_key_assignment_list_through_its_guardrails_connection` (two guardrails held on two
      connections with two generated management keys: each list is asked once, with its own guardrail's key),
      `test_check_and_guardrails_send_exactly_their_requests_and_none_to_the_policies_api` (asserts the whole recorded
      list of (method, path) pairs of each step equals the spec scenario's, so any extra request fails it, and that no
      recorded URL contains `/guardrails/policies`).
      Add setup lines only to two tests of `tests/unit/test_openrouter.py` (design.md Decision 7), each an empty page
      for the key-assignment list of a guardrail the test holds at OpenRouter:
      `TestAKeyOfOpenRouter::test_a_missing_guardrail_is_made_and_one_that_is_there_is_set_whole` (one line) and
      `TestAKeyOfOpenRouter::test_each_guardrail_is_set_through_the_connection_of_its_first_key` (one line per
      guardrail it holds). Where the second asserts an exact list of requests, stop and name it in the hand-back
      instead of changing an assertion. Docs in the same commit: `docs/ARCHITECTURE.md` §2, `guardrails` also names
      the keys Guardrail Policies manage; `CHANGELOG.md` `### Added`: `guardrails` names those keys before its
      question.

      Verify: `uv run pytest tests/unit/test_openrouter_policies.py -q` passes; `uv run pytest tests/unit -q` passes;
      `git diff main -- tests/unit/test_openrouter.py` shows only added lines that answer a key-assignment list, in
      those two tests, and no changed assertion; `grep -n "Guardrail Policies" CHANGELOG.md` finds both lines. Commit
      `Feature: name the keys a guardrail no longer reaches`.

## 3. Integration check

- [ ] 3.1 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. `uv run pre-commit run
      --all-files` passes too.

## Workflow follow-up

- **OQ-3a** has three ways out (design.md, Open Questions); route 2 is chosen, and task 1.2 names its two sources.
  **10's policies probe** is one (10's D15 step 2, task 6.2, 🖐 7.12): its printed field names, `managed_by` and
  `legacy_policy_types` of the key's row after the budget edit are enough for task 1.2, and no separate recording is
  needed once that output exists. The owner's own read on a throwaway sandbox guardrail is the other, for the case
  that 09 should not wait for 10's 7.12, which runs only after 10's full live run (7.10).
- **OQ-3b and OQ-3c** are probed only by 10's policies probe (10's D15, task 6.2, 🖐 7.12, recorded by 7.13), on the
  throwaway guardrail `keyrotator-live-probe-<run>` that the probe makes and deletes. **Never edit the live suite's
  standing guardrail `keyrotator-live`**: a copy made there never flows back, and once 09 is on `main` every later run
  would fail its `check` (10's D15). The probe's step 3 tries the two actions of the policies line in its order:
  unassign the copy from the probe's keys, then delete it, and prints the rows after each (OQ-3c).
- Where 09 is on `main`, the probe's step 2 runs `check` after the edit; which line it prints depends on OQ-3b
  (design.md, Open Questions): where `GET /key` names the copy's budget and the edit changed its amount or interval,
  01's own proof fails first with "OpenRouter holds it under no guardrail of …" and no assignment is read; otherwise
  `check` prints the policies line of design.md Decision 6.
- Once 10's task 7.13 records OQ-3c, a later change shortens the policies line to the action that works, or says that
  neither does.
- Archive the change after the pull request is merged (`/openspec-archive-change 09-openrouter-guardrail-policies`).

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/openrouter: Check reads the guardrail assignment of an OpenRouter key | Every type follows the guardrail | `tests/unit/test_openrouter_policies.py::test_check_passes_a_key_whose_row_follows_the_guardrail` | 2.2 |
| connectors/openrouter: Check reads the guardrail assignment of an OpenRouter key | The key is not assigned to its guardrail | `tests/unit/test_openrouter_policies.py::test_check_fails_a_key_not_assigned_to_its_guardrail` | 2.2 |
| connectors/openrouter: Check reads the guardrail assignment of an OpenRouter key | The management key cannot be read | `tests/unit/test_openrouter_policies.py::test_check_without_the_management_key_sends_nothing_to_the_management_api` | 2.2 |
| connectors/openrouter: Check fails an OpenRouter key whose assignment cannot be told | No key of the record's name | `tests/unit/test_openrouter_policies.py::test_check_fails_where_no_key_of_the_records_name_is_listed` | 2.2 |
| connectors/openrouter: Check fails an OpenRouter key whose assignment cannot be told | Two keys of the record's name | `tests/unit/test_openrouter_policies.py::test_check_leaves_two_keys_of_the_records_name_to_a_person` | 2.2 |
| connectors/openrouter: Check fails an OpenRouter key whose assignment cannot be told | No guardrail of the table's name | `tests/unit/test_openrouter_policies.py::test_check_fails_without_the_guardrail_of_the_tables_name` | 2.2 |
| connectors/openrouter: Check fails an OpenRouter key whose assignment cannot be told | Two guardrails of the table's name | `tests/unit/test_openrouter_policies.py::test_check_fails_with_two_guardrails_of_the_tables_name` | 2.2 |
| connectors/openrouter: Check fails an OpenRouter key whose assignment cannot be told | A row that cannot be read | `tests/unit/test_openrouter_policies.py::test_check_fails_a_row_that_cannot_be_read` (parametrized over the four rows) | 2.2 |
| connectors/openrouter: Budget or models managed in Guardrail Policies fail check | The budget was edited in the dashboard | `tests/unit/test_openrouter_policies.py::test_check_fails_a_key_whose_budget_is_managed_in_policies` | 2.2 |
| connectors/openrouter: Budget or models managed in Guardrail Policies fail check | Every type is managed in policies | `tests/unit/test_openrouter_policies.py::test_check_names_every_type_when_none_follows_the_guardrail` | 2.2 |
| connectors/openrouter: Budget or models managed in Guardrail Policies fail check | A key the ledger does not know is recorded before its assignment fails | `tests/unit/test_openrouter_policies.py::test_check_records_a_key_the_ledger_does_not_know_before_its_assignment_fails` | 2.2 |
| connectors/openrouter: Budget or models managed in Guardrail Policies fail check | Cycle stops at check | `tests/unit/test_openrouter_policies.py::test_cycle_stops_at_check_for_a_key_managed_in_policies` | 2.2 |
| connectors/openrouter: Budget or models managed in Guardrail Policies fail check | Push, verify and prune still run | `tests/unit/test_openrouter_policies.py::test_push_verify_and_prune_run_and_read_no_assignment` | 2.2 |
| connectors/openrouter: Moderation managed in Guardrail Policies fails nothing | Only moderation was edited | `tests/unit/test_openrouter_policies.py::test_check_names_moderation_managed_in_policies_and_fails_nothing` | 2.2 |
| connectors/openrouter: Guardrails names the keys it no longer reaches | One key under the guardrail follows a policy | `tests/unit/test_openrouter_policies.py::test_guardrails_names_a_key_it_no_longer_reaches_and_sets_the_guardrail` | 2.3 |
| connectors/openrouter: Guardrails names the keys it no longer reaches | Every key follows the guardrail | `tests/unit/test_openrouter_policies.py::test_guardrails_without_such_a_key_prints_what_it_printed_before` | 2.3 |
| connectors/openrouter: Guardrails names the keys it no longer reaches | A no sets nothing | `tests/unit/test_openrouter_policies.py::test_guardrails_sets_nothing_without_a_yes` | 2.3 |
| connectors/openrouter: Guardrails names the keys it no longer reaches | Two guardrails through two connections | `tests/unit/test_openrouter_policies.py::test_guardrails_reads_each_key_assignment_list_through_its_guardrails_connection` | 2.3 |
| connectors/openrouter: No request goes to the policies API | A key managed in policies is checked and its guardrail set | `tests/unit/test_openrouter_policies.py::test_check_and_guardrails_send_exactly_their_requests_and_none_to_the_policies_api` | 2.3 |
