# Tasks

Every task needs 01 on `main`: `keyrotator/ledger.py` (`Record`, `Ledger`) in the key tool's format,
`keyrotator/steps.py` with `steps.dispatch(config, words)`, the providers with `issue_credentials`,
`list_credentials`, `revoke_credentials` and `check_active_credentials`, and 01's tests and fakes (`tests/unit/keytable.py`
with `Service`, `GitHub`, `Terminal`, `records()` and `age()`; `Own` in `tests/unit/test_commands.py`; the OpenRouter
fake in `tests/unit/test_openrouter.py`). New tests go into `tests/unit/test_stages.py` (TESTING §2), each with the
marker `unit`, with a fake provider of their own that issues and lists keys and whose try can be told to refuse a key
or to answer `Unanswered` (01 has none: `Listed` refuses to issue), and a fake store that proves a key by the value it
gives back and whose `copies` fails where a test says so; every key they use is generated in the test, every ledger and value file is written under `tmp_path`, every
step runs through `main(config, …)` over `steps.dispatch`, and every test of a step asserts its captured output holds
none of the generated keys. One pull request, which opens with `Closes MAX-8`.

## 1. The copied requirements

- [ ] 1.1 Re-copy every MODIFIED block from 01's archived specs and diff it (design.md Decision 13). Needs 01's
      archive on `main` (`openspec/specs/core/ledger`, `core/steps`, `connectors/openrouter` and
      `connectors/basic-providers` exist). For each of the ten MODIFIED requirements, take the block from
      `openspec/specs/<capability>/spec.md`, apply 04's change that Decision 13's table names, and replace the block in
      `openspec/changes/04-rotation-stages/specs/` where the two differ; check that the REMOVED requirement's title is
      in `openspec/specs/core/ledger/spec.md`. Where a block changed, re-check the scenario coverage table below and
      the tasks that cite it.

      Verify: for each MODIFIED title, `diff` of the archived block against 04's block shows only the change
      Decision 13 names for it; `grep -n "The ledger keeps the key tool's format" openspec/specs/core/ledger/spec.md`
      finds the title; `make specs` passes. Commit `Docs: re-copy 04's modified requirements from 01's archive` where a
      block changed; where none did, no commit, and the pull request says so.

## 2. The ledger

- [ ] 2.1 Make `keyrotator/ledger.py` version 2 with the API of design.md Decision 1 (`Version`, `Stage`,
      `versions`, `files_version`, `note(key, record, stage)`, `promote`, `drop`, `forget` keeping the files'
      version, `saw` on the files' version, `"version": 2` on save) and the refusals of Decision 7;
      until task 2.2 a file in the key tool's format is refused with 01's sentence. Change the steps' calls to it
      without changing what they do: `rotate` notes its key `pending`, `check` and `push` record a key the ledger does
      not know `current` where it has no version and `pending` otherwise (Decision 3), and `end_by_hand` names
      `files_version` as kept and calls `forget`. Change the ported calls of the ledger's API (design.md Decision 9:
      `records()` and `age()` in `tests/unit/keytable.py`, the `note` of `test_it_holds_a_digest_and_never_the_key`,
      the `current(...)` of `test_rotate_writes_a_key_that_came_under_its_guardrail_and_prints_none`) and the one
      format assertion of `test_it_holds_a_digest_and_never_the_key` to version 2. Delete 01's
      `test_a_ledger_of_the_key_tool_is_read_and_written_back_in_its_format` from `tests/unit/test_ledger.py`: it
      proves the requirement this change removes, and fails once `save` writes version 2. Tests first:
      `test_a_version_2_ledger_of_another_shape_is_refused` (parametrized: a stage `retired`, two current versions,
      two pending versions, a pending version before a previous one, a version without `seen`; each leaves the file
      unchanged),
      `test_a_ledger_of_a_later_version_is_refused_untouched`,
      `test_a_pending_version_follows_the_current_one_and_is_the_files_version`,
      `test_store_times_stay_with_the_version_they_proved`,
      `test_a_first_check_records_the_key_current`,
      `test_a_renewal_by_hand_is_recorded_pending_beside_the_current_one`,
      `test_a_second_renewal_makes_the_earlier_pending_version_previous`.

      Verify: `uv run pytest tests/unit -q` passes, TestPrune's two tests of a key made by hand among them;
      `git diff main -- tests/unit` shows, outside `tests/unit/test_stages.py`, only those calls, that one assertion
      and the deleted test; `grep -rnF ".current(" keyrotator tests` and
      `grep -n "read_and_written_back_in_its_format" tests/unit/test_ledger.py` print nothing. Commit
      `Feature: keep each key's versions by stage in the ledger`.
- [ ] 2.2 Migrate a ledger of the key tool (design.md Decision 8): `Ledger.open(path)` reads the key tool's format as
      version 2 (each key's last record `pending` with its `seen` times, earlier records `previous`), calls no `Store`
      method, keeps the file's bytes in `migrated`, and the first save writes them to `<ledger>.v1` with mode 600 unless
      that file exists. Tests first:
      `test_a_key_tool_ledger_migrates_its_last_record_to_pending`,
      `test_a_key_tool_ledger_migrates_without_calling_a_store_s_copies` (every store's `copies` fails; `list` exits 0
      and `check api` writes version 2),
      `test_check_writes_version_2_and_keeps_the_key_tool_file_beside`,
      `test_a_later_save_leaves_the_key_tool_copy_alone`. Each builds the key tool's file in the test from generated
      values (a salt from `secrets.token_hex(32)`, digests computed under it), never from a real ledger.

      Verify: `uv run pytest tests/unit/test_stages.py -q -k "migrat or key_tool"` passes; `uv run pytest tests/unit -q`
      passes. Commit `Feature: migrate a ledger of the key tool keeping its salt`.

## 3. The steps

- [ ] 3.1 Tell a try that could not be made from a refusal (design.md Decision 6): add `class Unanswered(str)` to
      `keyrotator/model.py` and export it; OpenRouter's try answers `Unanswered` in its present words for no answer, a
      status of 408, 429 or 500 and above on `GET /key` or on `GET /models/user`, and a 403 or a 200 without a list on
      `GET /models/user`, and a plain `str` for every other failure. Tests first, in `tests/unit/test_openrouter.py`:
      `test_a_try_that_could_not_be_made_is_unanswered` (parametrized, eight cases: on `GET /key` no answer, 503, 429
      and 408; on the models call 200 without a list, 403, 503 and 429),
      `test_a_refused_key_is_no_unanswered_try` (parametrized, four cases: 401 and 403 on `GET /key`, no budget, a
      models list that names another model).

      Verify: `uv run pytest tests/unit/test_openrouter.py -q -k "unanswered"` passes; `uv run pytest tests/unit -q`
      passes, 01's OpenRouter try tests unchanged. Commit `Feature: tell a try that could not be made from a refusal`.
- [ ] 3.2 Make `rotate` refuse a second pending key where the files hold it (design.md Decisions 4 and 6): after the
      file checks that end it today, it reads the files' key; where the files hold the pending version it issues,
      writes and renews nothing, passes naming the version, since when, `push <key>` and `verify <key>`, and with
      `--force` fails naming as well the way out of design.md Decision 4's table for its provider ("delete it at the
      provider" for a listed one). For a listed provider whose list lacks that version, it tries the files' key once
      with `check_active_credentials`: a refusal gives the version up with `Ledger.give_up` (added here, design.md
      Decision 1), with a line naming it and the refusal, and `rotate` goes on; an answer keeps it; an `Unanswered`
      keeps it and is named. Both checks run before any route by provider: `renew`, `remake`, a provider's
      `rotate_credentials` and `issue_credentials`. Until task 3.4, a pending version the files do not hold is kept as one they hold. Give
      01's `test_a_secret_under_the_maximum_age_is_not_made_again_without_force` a current secret in its setup with
      `promote`, its runs without and then with `--force` (design.md Decision 9), its assertions unchanged. Add to
      `docs/VENDOR-FACTS.md` §6 that the OpenAPI file (https://openrouter.ai/docs/openapi/openapi.yaml) states neither
      when `GET /keys` first lists a key `POST /keys` made nor in which order it lists keys. Tests first:
      `test_rotate_issues_nothing_while_a_version_is_pending`,
      `test_rotate_hands_no_key_with_a_pending_version_to_its_provider` (with 01's `Own`, without and with `--force`),
      `test_rotate_names_a_missing_file_before_a_pending_version` (with 01's `Own`),
      `test_rotate_force_with_a_pending_version_is_refused`,
      `test_rotate_gives_up_a_pending_version_its_provider_neither_lists_nor_accepts` (the refused version stays
      `previous`),
      `test_rotate_keeps_a_pending_version_that_answers_though_not_listed`,
      `test_rotate_keeps_a_pending_version_whose_try_could_not_be_made`,
      `test_rotate_names_a_pending_renewal_by_hand_and_refuses_force`,
      `test_rotate_makes_no_second_secret_while_one_is_pending`.

      Verify: `uv run pytest tests/unit/test_stages.py -q -k rotate` passes; `uv run pytest tests/unit -q` passes, 01's
      `TestRotate`, `test_rotate_is_the_provider_s_own_where_it_has_one` and the tests of a secret made here among them;
      `grep -n "first lists" docs/VENDOR-FACTS.md` finds the line. Commit `Feature: issue no second pending key`.
- [ ] 3.3 Make `verify` and `prune` move the stages (design.md Decisions 2, 5 and 6): `verify` proves the stores
      against the version the files hold and, where every store and copy is proven or the key has no store, calls
      `promote` and names both versions on the key's line; `prune` of a key with a pending version runs that proof
      wherever it has an earlier key to end, promotes or ends nothing and fails, and where it has nothing to end adds
      `` `verify <key>` makes <name> current `` to its line; `prune` of a listed key drops each previous version it
      revoked, naming it as forgotten, and no other: a version the list no longer holds stays, with its stage and store
      times, on every run, the "nothing to revoke" run included (design.md Decision 6). Tests first:
      `test_verify_makes_a_proven_pending_version_current`,
      `test_verify_leaves_a_version_pending_while_a_store_is_not_proven`,
      `test_verify_makes_the_pending_version_of_a_key_without_a_store_current`,
      `test_the_first_verify_makes_a_migrated_key_current`,
      `test_prune_promotes_a_proven_pending_version_and_ends_the_earlier_one`,
      `test_prune_ends_nothing_while_a_store_lacks_the_pending_version`,
      `test_prune_leaves_a_lone_pending_version_to_verify`,
      `test_prune_removes_the_version_it_revoked` (it asserts the line that names the version as forgotten),
      `test_prune_keeps_a_previous_version_its_provider_no_longer_lists` (the provider lists one key: "nothing to
      revoke (1 key issued)"; the ledger file is unchanged),
      `test_prune_keeps_a_pending_version_its_provider_does_not_list` (the same list, the files hold the pending
      version: "nothing to revoke (1 key issued)" and `verify api`, the version stays `pending`).

      Verify: `uv run pytest tests/unit/test_stages.py -q -k "verify or prune"` passes; `uv run pytest tests/unit -q`
      passes, 01's `TestVerify` and `TestPrune` unchanged. Commit
      `Feature: move a version to current once every store holds it`.
- [ ] 3.4 Give up a pending version the files no longer hold (design.md Decision 12): add `Ledger.since`, and make
      `Ledger.saw` without `again` date a store anew where its time on the files' version is earlier than `since`
      (design.md Decision 1); `rotate`, with or without `--force` and for every provider, calls `give_up` where the
      files hold another key, says so ("`prune <key>` ends it", or for a key whose new key ends the earlier by itself,
      a key renewed in place or a key made by hand with `ended` empty, that the files may hold a key its service no
      longer accepts and `rotate <key> --force`) and goes on as for a key without a pending version, and where the
      target files hold different keys keeps the version and fails, naming it and `in_files`'s failure; `recorded`
      fails on a version the ledger knows other than `files_version` with the key tool's "again" sentence for one
      written before it, adding "or `rotate <key>` gives up <name>, which is pending" where `files_version` is
      pending, and with "the files hold <name>, given up for <files_version>; <again>" for one written after it;
      `push`, `verify` and `prune` prove each store from `Ledger.since`; `prune` of a listed key keeps the newest
      issued key the ledger does not hold as `previous`; `list` names a given-up version `previous` by its stage
      (design.md Decision 10). In the tests that push a pending key and then give it up, the GitHub fake's `clock` is
      `LONG_AGO` while `push` sets the pending key, so each secret's date is earlier than the store time the ledger
      records, and `AFTER` for a later push (the fake's default `AFTER` would pass any `since`). Tests first:
      `test_rotate_gives_up_a_pending_key_the_files_no_longer_hold` (a listed key, without `--force`; `check` then
      passes),
      `test_rotate_force_gives_up_a_pending_secret_the_files_no_longer_hold` (a secret made here),
      `test_rotate_gives_up_a_renewal_in_place_the_files_no_longer_hold` (with 01's `Own`),
      `test_rotate_keeps_a_pending_version_while_the_files_hold_different_keys` (exit 1),
      `test_check_names_rotate_while_the_files_hold_the_current_version_again` (a key made by hand; `rotate`, then
      `check` passes),
      `test_check_names_a_given_up_version_the_files_hold`,
      `test_a_store_that_held_a_given_up_key_is_proven_anew` (the GitHub fake, both stores set with the pending key
      by `push`),
      `test_a_store_proven_by_its_value_is_dated_anew_after_a_given_up_key` (the test's store that gives its value
      back),
      `test_prune_revokes_a_given_up_key_newer_than_the_files_key`,
      `test_prune_asks_whether_a_given_up_secret_is_ended`,
      `test_prune_asks_whether_a_given_up_renewal_by_hand_is_ended`,
      and in `tests/unit/test_openrouter.py`, with 01's OpenRouter fake,
      `test_prune_keeps_a_given_up_key_openrouter_no_longer_lists` (a key whose one store is `ci`; `push` sets the
      pending key there, the files then hold the current key, `rotate` gives the pending version up, OpenRouter
      lists the current key alone; `prune` says "nothing to revoke (1 key issued)", the ledger keeps the given-up
      version, and `verify` exits 1 naming `ci`).

      Verify: `uv run pytest tests/unit/test_stages.py tests/unit/test_openrouter.py -q -k "given_up or no_longer_hold or different_keys or current_version_again"`
      passes; `uv run pytest tests/unit -q` passes, 01's
      `test_a_new_key_in_the_files_is_the_next_record_and_an_earlier_one_again_is_refused` and `TestPrune` unchanged.
      Commit `Feature: give up a pending key the files no longer hold`.
- [ ] 3.5 Report OpenRouter's `propagation_seconds` in `prune` (design.md Decision 11): `revoke_credentials` answers
      the seconds or `None` (the protocol in `keyrotator/model.py`, every built-in), `OpenRouterKey` reads
      `propagation_seconds` from the 200 answer of `DELETE /keys/{hash}`, and `prune` names the time, rounded up to
      whole seconds, on the revoked key's line. Record in `docs/VENDOR-FACTS.md` §6, in the same commit, that the OpenAPI
      file types `propagation_seconds` `number`, lists it as required and allows only `300`. Tests first, the fake's body
      being the documented example `{"deleted": true, "propagation_seconds": 300}`:
      `test_a_deleted_key_answers_its_propagation_time` (`tests/unit/test_openrouter.py`; the second deletion strips
      `propagation_seconds` from that example),
      `test_prune_names_the_propagation_time_of_a_revoked_key`,
      `test_prune_of_a_provider_without_a_propagation_time_says_revoked_alone`.

      Verify: `uv run pytest tests/unit/test_openrouter.py tests/unit/test_stages.py -q -k propagation` passes;
      `uv run pytest tests/unit -q` passes, `test_a_key_is_deleted_by_its_hash` unchanged; `grep -n "propagation_seconds.*number"
      docs/VENDOR-FACTS.md` shows the line. Commit `Feature: name how long a revoked key may still answer`.
- [ ] 3.6 Pin the resume of an interrupted `cycle` (ARCHITECTURE §7): `test_an_interrupted_cycle_resumes_with_the_key_it_made`
      (the fake provider that issues keys, a due key, `cycle` stopped at `verify` by a no at `push`, then `cycle` with
      yeses: one key issued in both runs, every store holds it, `current`, "cycle: all 6 steps passed.") and
      `test_cycle_force_with_a_pending_version_stops_at_rotate`.

      Verify: `uv run pytest tests/unit/test_stages.py -q -k cycle` passes; 01's cycle tests in
      `tests/unit/test_commands.py` pass unchanged. Commit `Test: pin the resume of an interrupted cycle`.
- [ ] 3.7 Make `list` show the stage (design.md Decision 10) and read a key tool ledger in memory: the stage words
      first in each verdict, a pending version never `DUE`, the current version beside a pending one "current until
      `verify <key>` makes <pending> current", and the pending count after the due count. Add the one setup line of
      `test_list_reads_the_ledger_and_no_value_file` (`tests/unit/test_commands.py`) that promotes its renewal
      (design.md Decision 9). Tests first: `test_list_names_a_pending_version_and_never_due`,
      `test_list_migrates_a_key_tool_ledger_in_memory_and_writes_nothing`.

      Verify: `uv run pytest tests/unit/test_stages.py -q -k list` passes; `uv run pytest tests/unit -q` passes, and
      `git diff main -- tests/unit/test_commands.py` shows one added setup line and no changed assertion. Commit
      `Feature: show each version's stage in list`.

## 4. Documents

- [ ] 4.1 Record the stages in the documents:
      - `docs/ARCHITECTURE.md` §7: the format and the API of design.md Decision 1, the transitions table of Decision 2,
        the migration rule of Decision 8 in place of "current where every store of its targets was seen", `rotate`
        giving up a pending version the files no longer hold beside "promotion of a newer key" as a way into
        `previous`, and one decision-log entry (§13) each for Decisions 3 (how `check` records a key), 5 (`prune`
        promotes what it proves, never a lone pending version), 6 (a pending version the files hold is given up only
        on a refusal of its key, a try that could not be made keeps it, and what OpenRouter's try counts as one; a
        version leaves the ledger only where `prune` ended it, never because a list lacks it), 8 (every migrated last record `pending` until `verify`, no store asked, the `.v1` copy) and
        12 (a pending version the files no longer hold becomes `previous`, and files that hold different keys fail
        `rotate`; `prune` keeps the newest key the ledger does not hold as previous; a store that held it is proven
        anew and dated anew); §6: what `revoke_credentials` answers
        (Decision 11) and that a try may answer `Unanswered` (Decision 6); §12: the open question "When does
        `GET /keys` first list a key `POST /keys` made?" under the next free number, blocking nothing.
      - `docs/TESTING.md` §2: what `tests/unit/test_stages.py` holds, and the ported tests 04 changed with why
        (design.md Decision 9, naming `test_it_holds_a_digest_and_never_the_key` as the one changed assertion).
      - `AGENTS.md` Code Structure: the `ledger.py` line names version 2, the stages and the migration.
      - `CHANGELOG.md` `## Unreleased` / `### Added`: ledger version 2 with stages; a key tool ledger migrates itself,
        every key pending until `verify`, and stays beside as `<ledger>.v1`; the key tool cannot read version 2;
        `prune` names OpenRouter's propagation time; a pending key the files no longer hold is given up.

      Verify: `uv run pytest tests/unit/test_release_docs.py -q` passes; `grep -n '"version": 2' docs/ARCHITECTURE.md`
      finds the format; `grep -n "files_version" docs/ARCHITECTURE.md`, `grep -n "Unanswered" docs/ARCHITECTURE.md`,
      `grep -n "test_it_holds_a_digest_and_never_the_key" docs/TESTING.md` and `grep -nF ".v1" CHANGELOG.md` find their lines. Commit
      `Docs: record the rotation stages and the ledger migration`.
- [ ] 4.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. `uv run pre-commit run
      --all-files` passes too.

## Workflow follow-up

- `docs/ADOPTING.md` (12) describes the migration for a consumer: the first saving step writes version 2, every key
  comes up pending until `verify all` (or a `cycle` without `--force`), the `.v1` copy is the key tool's file, a
  rollback moves it back, the key tool is not run again afterwards, and a ledger named outside `.env*` needs its copy
  added to the ignore file.
- 08, which depends on 04, renews its role password through `steps.reset` on this change's API (`files_version`,
  `note(key, record, "pending")`), after `rotate`'s file and pending checks, with the way out and the give-up line of a
  key renewed in place (design.md Decisions 2, 4 and 12).
- 02's `http` try and 05 to 08's tries answer `Unanswered` where they can tell a try that could not be made; one that
  answers a plain `str` counts as a refusal (design.md Decision 6).
- Archive the change after the pull request is merged (`/openspec-archive-change 04-rotation-stages`), after 01's.

## Scenario coverage

01's ported tests keep their names and sit where 01's design (Decision 14) puts them.

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| core/ledger: The ledger holds a digest and never the key | A record | `tests/unit/test_ledger.py::TestTheLedger::test_it_holds_a_digest_and_never_the_key` (ported, format assertion changed) | 2.1 |
| core/ledger: A ledger of another shape is refused | Files the ledger did not write | `tests/unit/test_ledger.py::TestTheLedger::test_a_file_this_module_did_not_write_is_refused` (ported, unchanged) | 2.1 |
| core/ledger: A ledger of another shape is refused | A version 2 ledger of another shape | `tests/unit/test_stages.py::test_a_version_2_ledger_of_another_shape_is_refused` (five cases) | 2.1 |
| core/ledger: A ledger of another shape is refused | A later version | `tests/unit/test_stages.py::test_a_ledger_of_a_later_version_is_refused_untouched` | 2.1 |
| core/ledger: The ledger keeps every version of a key by stage | A rotation half done | `tests/unit/test_stages.py::test_a_pending_version_follows_the_current_one_and_is_the_files_version` | 2.1 |
| core/ledger: The ledger keeps every version of a key by stage | Per-store times stay with their version | `tests/unit/test_stages.py::test_store_times_stay_with_the_version_they_proved` | 2.1 |
| core/ledger: A ledger of the key tool is migrated keeping its salt | Two records | `tests/unit/test_stages.py::test_a_key_tool_ledger_migrates_its_last_record_to_pending` | 2.2 |
| core/ledger: A ledger of the key tool is migrated keeping its salt | A store whose copies cannot be read | `tests/unit/test_stages.py::test_a_key_tool_ledger_migrates_without_calling_a_store_s_copies` | 2.2 |
| core/ledger: A ledger of the key tool is migrated keeping its salt | The first verify decides | `tests/unit/test_stages.py::test_the_first_verify_makes_a_migrated_key_current` | 3.3 |
| core/ledger: A migration is written once and the key tool's file stays beside it | list reads a key tool ledger | `tests/unit/test_stages.py::test_list_migrates_a_key_tool_ledger_in_memory_and_writes_nothing` | 3.7 |
| core/ledger: A migration is written once and the key tool's file stays beside it | check saves a migrated ledger | `tests/unit/test_stages.py::test_check_writes_version_2_and_keeps_the_key_tool_file_beside` | 2.2 |
| core/ledger: A migration is written once and the key tool's file stays beside it | A later save | `tests/unit/test_stages.py::test_a_later_save_leaves_the_key_tool_copy_alone` | 2.2 |
| core/steps: list reads the ledger and no value file | Replaced, due and shared | `tests/unit/test_commands.py::TestTheCommands::test_list_reads_the_ledger_and_no_value_file` (ported, one setup line added) | 3.7 |
| core/steps: list reads the ledger and no value file | A pending version | `tests/unit/test_stages.py::test_list_names_a_pending_version_and_never_due` | 3.7 |
| core/steps: rotate of a provider that renews in place is the provider's | Own rotation | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_rotate_is_the_provider_s_own_where_it_has_one` (ported, unchanged) | 3.2 |
| core/steps: rotate of a provider that renews in place is the provider's | A missing file | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_a_file_that_is_missing_is_named_before_the_provider_renews_anything` (ported, unchanged) | 3.2 |
| core/steps: rotate of a provider that renews in place is the provider's | A pending version | `tests/unit/test_stages.py::test_rotate_hands_no_key_with_a_pending_version_to_its_provider` | 3.2 |
| core/steps: rotate of a provider that renews in place is the provider's | A missing file beside a pending version | `tests/unit/test_stages.py::test_rotate_names_a_missing_file_before_a_pending_version` | 3.2 |
| core/steps: verify proves every store of a key without trying it | Both stores proven | `tests/unit/test_steps.py::TestVerify::test_a_secret_set_since_the_files_hold_the_key_proves_its_store` (ported, unchanged) | 3.3 |
| core/steps: verify proves every store of a key without trying it | Set before, or never | `tests/unit/test_steps.py::TestVerify::test_a_secret_set_before_or_never_fails` (ported, unchanged) | 3.3 |
| core/steps: verify proves every store of a key without trying it | A key the ledger does not know | `tests/unit/test_steps.py::TestVerify::test_it_tries_nothing_and_records_nothing` (ported, unchanged) | 3.3 |
| core/steps: verify proves every store of a key without trying it | A store that cannot be asked | `tests/unit/test_steps.py::TestVerify::test_a_store_that_cannot_be_asked_is_not_proven` (ported, unchanged) | 3.3 |
| core/steps: prune ends nothing while a store lacks the newest key | A store that lacks it | `tests/unit/test_steps.py::TestPrune::test_a_store_that_does_not_hold_the_newest_ends_nothing` (ported, unchanged) | 3.4 |
| core/steps: prune ends nothing while a store lacks the newest key | A given-up key newer than the files' key | `tests/unit/test_stages.py::test_prune_revokes_a_given_up_key_newer_than_the_files_key` | 3.4 |
| core/steps: prune ends nothing while a store lacks the newest key | A given-up secret | `tests/unit/test_stages.py::test_prune_asks_whether_a_given_up_secret_is_ended` | 3.4 |
| core/steps: rotate issues no second pending key | rotate after a push that was declined | `tests/unit/test_stages.py::test_rotate_issues_nothing_while_a_version_is_pending` | 3.2 |
| core/steps: rotate --force with a pending version is refused | Forced while pending | `tests/unit/test_stages.py::test_rotate_force_with_a_pending_version_is_refused` | 3.2 |
| core/steps: A pending version is given up only when its key is refused | Not listed and refused, then forced | `tests/unit/test_stages.py::test_rotate_gives_up_a_pending_version_its_provider_neither_lists_nor_accepts` | 3.2 |
| core/steps: A pending version is given up only when its key is refused | Not listed, but its key still answers | `tests/unit/test_stages.py::test_rotate_keeps_a_pending_version_that_answers_though_not_listed` | 3.2 |
| core/steps: A pending version is given up only when its key is refused | A try that could not be made | `tests/unit/test_stages.py::test_rotate_keeps_a_pending_version_whose_try_could_not_be_made` | 3.2 |
| core/steps: rotate gives up a pending version the files no longer hold | A listed key whose files hold the current key again | `tests/unit/test_stages.py::test_rotate_gives_up_a_pending_key_the_files_no_longer_hold` | 3.4 |
| core/steps: rotate gives up a pending version the files no longer hold | A secret made here whose files hold the current secret again | `tests/unit/test_stages.py::test_rotate_force_gives_up_a_pending_secret_the_files_no_longer_hold` | 3.4 |
| core/steps: rotate gives up a pending version the files no longer hold | A key renewed in place whose files hold the current key again | `tests/unit/test_stages.py::test_rotate_gives_up_a_renewal_in_place_the_files_no_longer_hold` | 3.4 |
| core/steps: rotate gives up a pending version the files no longer hold | Files that hold different keys | `tests/unit/test_stages.py::test_rotate_keeps_a_pending_version_while_the_files_hold_different_keys` | 3.4 |
| core/steps: A store that held a given-up version is proven anew | Pushed, then given up | `tests/unit/test_stages.py::test_a_store_that_held_a_given_up_key_is_proven_anew` | 3.4 |
| core/steps: A store that held a given-up version is proven anew | Proven by its value after a give-up | `tests/unit/test_stages.py::test_a_store_proven_by_its_value_is_dated_anew_after_a_given_up_key` | 3.4 |
| core/steps: check records a key as current or pending | A first check | `tests/unit/test_stages.py::test_a_first_check_records_the_key_current` | 2.1 |
| core/steps: check records a key as current or pending | A renewal by hand | `tests/unit/test_stages.py::test_a_renewal_by_hand_is_recorded_pending_beside_the_current_one` | 2.1 |
| core/steps: check records a key as current or pending | A second renewal before verify | `tests/unit/test_stages.py::test_a_second_renewal_makes_the_earlier_pending_version_previous` | 2.1 |
| core/steps: check records a key as current or pending | The current version again while one is pending | `tests/unit/test_stages.py::test_check_names_rotate_while_the_files_hold_the_current_version_again` | 3.4 |
| core/steps: check records a key as current or pending | A version given up in the files | `tests/unit/test_stages.py::test_check_names_a_given_up_version_the_files_hold` | 3.4 |
| core/steps: verify makes a pending version current | Every store proven | `tests/unit/test_stages.py::test_verify_makes_a_proven_pending_version_current` | 3.3 |
| core/steps: verify makes a pending version current | A store not proven | `tests/unit/test_stages.py::test_verify_leaves_a_version_pending_while_a_store_is_not_proven` | 3.3 |
| core/steps: verify makes a pending version current | A key without a store | `tests/unit/test_stages.py::test_verify_makes_the_pending_version_of_a_key_without_a_store_current` | 3.3 |
| core/steps: prune proves a pending version before it ends anything | Stores proven, earlier key ended | `tests/unit/test_stages.py::test_prune_promotes_a_proven_pending_version_and_ends_the_earlier_one` | 3.3 |
| core/steps: prune proves a pending version before it ends anything | A store not proven | `tests/unit/test_stages.py::test_prune_ends_nothing_while_a_store_lacks_the_pending_version` | 3.3 |
| core/steps: prune proves a pending version before it ends anything | Nothing to end | `tests/unit/test_stages.py::test_prune_leaves_a_lone_pending_version_to_verify` | 3.3 |
| core/steps: prune forgets a version only once it revoked it | Revoked at the provider | `tests/unit/test_stages.py::test_prune_removes_the_version_it_revoked` | 3.3 |
| core/steps: prune forgets a version only once it revoked it | No longer listed | `tests/unit/test_stages.py::test_prune_keeps_a_previous_version_its_provider_no_longer_lists` | 3.3 |
| core/steps: prune forgets a version only once it revoked it | A pending version it does not list | `tests/unit/test_stages.py::test_prune_keeps_a_pending_version_its_provider_does_not_list` | 3.3 |
| core/steps: prune forgets a version only once it revoked it | A pushed, given-up key no longer listed | `tests/unit/test_openrouter.py::test_prune_keeps_a_given_up_key_openrouter_no_longer_lists` | 3.4 |
| core/steps: prune names how long a revoked key may still answer | OpenRouter's propagation | `tests/unit/test_stages.py::test_prune_names_the_propagation_time_of_a_revoked_key` | 3.5 |
| core/steps: prune names how long a revoked key may still answer | A provider that says nothing | `tests/unit/test_stages.py::test_prune_of_a_provider_without_a_propagation_time_says_revoked_alone` | 3.5 |
| core/steps: An interrupted cycle resumes from its stage | Stopped at push, run again | `tests/unit/test_stages.py::test_an_interrupted_cycle_resumes_with_the_key_it_made` | 3.6 |
| core/steps: An interrupted cycle resumes from its stage | Run again with force | `tests/unit/test_stages.py::test_cycle_force_with_a_pending_version_stops_at_rotate` | 3.6 |
| connectors/openrouter: A key is deleted by its hash | Deleted and not found | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_is_deleted_by_its_hash` (ported, unchanged) | 3.5 |
| connectors/openrouter: A key is deleted by its hash | The time a deletion takes to reach every request | `tests/unit/test_openrouter.py::test_a_deleted_key_answers_its_propagation_time` | 3.5 |
| connectors/openrouter: A try that could not be made says so | Not answered | `tests/unit/test_openrouter.py::test_a_try_that_could_not_be_made_is_unanswered` (eight cases) | 3.1 |
| connectors/openrouter: A try that could not be made says so | Refused | `tests/unit/test_openrouter.py::test_a_refused_key_is_no_unanswered_try` (four cases) | 3.1 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Not due | `tests/unit/test_steps.py::TestRotate::test_a_key_under_ninety_days_in_the_files_is_not_due` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Due | `tests/unit/test_steps.py::TestRotate::test_a_key_ninety_days_in_the_files_is_named_with_where_the_next_is_made_and_every_line_it_goes_into` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Forced | `tests/unit/test_steps.py::TestRotate::test_force_names_a_key_that_is_not_due` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Never filled | `tests/unit/test_steps.py::TestRotate::test_a_line_that_was_never_filled_is_named_with_where_its_first_key_is_made` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Unknown to the ledger | `tests/unit/test_steps.py::TestRotate::test_a_key_the_ledger_does_not_know_is_sent_to_check` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Nothing written | `tests/unit/test_steps.py::TestRotate::test_it_makes_nothing_and_writes_nothing` (ported, unchanged) | 3.2 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | A renewal by hand not yet verified | `tests/unit/test_stages.py::test_rotate_names_a_pending_renewal_by_hand_and_refuses_force` | 3.2 |
| connectors/basic-providers: A secret is made here | A first secret | `tests/unit/test_basic_providers.py::test_rotate_makes_a_secret_into_every_target_and_the_ledger_and_prints_none` (01's, unchanged) | 3.2 |
| connectors/basic-providers: A secret is made here | A known secret under the maximum age | `tests/unit/test_basic_providers.py::test_a_secret_under_the_maximum_age_is_not_made_again_without_force` (01's, made current with `promote`, run without and then with `--force`) | 3.2 |
| connectors/basic-providers: A secret is made here | A pending secret | `tests/unit/test_stages.py::test_rotate_makes_no_second_secret_while_one_is_pending` | 3.2 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | One record | `tests/unit/test_steps.py::TestPrune::test_one_record_leaves_nothing_to_end` (ported, unchanged) | 3.3 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | A yes | `tests/unit/test_steps.py::TestPrune::test_once_every_store_holds_the_newest_a_yes_forgets_the_earlier_one` (ported, unchanged) | 3.3 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | A no | `tests/unit/test_steps.py::TestPrune::test_a_no_keeps_the_earlier_record_and_fails_nothing` (ported, unchanged) | 3.3 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | Ended by its successor | `tests/unit/test_steps.py::TestPrune::test_a_key_whose_successor_ended_it_is_forgotten_unasked` (ported, unchanged) | 3.3 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | A given-up renewal | `tests/unit/test_stages.py::test_prune_asks_whether_a_given_up_renewal_by_hand_is_ended` | 3.4 |
