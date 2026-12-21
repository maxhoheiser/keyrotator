# Tasks

Every task needs 01, 02 and 04 on `main` (08 depends on 02 and 04; design.md Context). Tests follow docs/TESTING.md:
under `tests/unit`, marked `unit`, with fakes handed to the providers, connections and tries when they are made, since
every seam is a field without a default (01's core/model; design.md Decision 3): a fake `Runner` answering the `neon`
and `gcloud` commands from the fixtures of 1.1, 1.2, 8.1 and 8.2 and recording each command line and its stdin; a fake
`ask` answering from the fixtures of 5.1 and 5.2 and the Neon and Google fixtures; a fake keychain that records each
read; a fake of the Neon library calls (`sign_in`, `url_parameters`, `list_buckets`), handed through a fake
`libraries` that records each load and each sign-in with its parameters; the fake clock of 02's
`tests/unit/keytable.py`, whose `sleep` records each pause and returns at once; value files, templates and a ledger
under `tmp_path`. A test of `neon-storage-key` or `neon-role-password` builds its provider directly with the fake
libraries and the fake clock; only the tests of the extra (3.5) go through `cli.main`, where the registry hands the real
`load_libraries` (design.md Decision 3). Never a real value file, the ledger, the keychain, Neon, Logfire or Google,
and no network: the three tests of the real library calls reach a closed port of `127.0.0.1` or send nothing. A fixture's credential fields (`key`,
`token`, `password`, `s3_secret_access_key`, `keyString`) hold the placeholder `<generated>`, which the fake replaces
with a value the test generates before it answers, so no value is committed and detect-secrets and git-secrets pass.
Every test of a path that handles a value asserts that the captured output, the ledger, any exception and every
recorded command line hold none of the values it generated. A ported hausmeister test keeps its name and its
assertions but for what design.md Decision 14 lists. One commit per task, each passing
`make lint && uv run pytest tests/unit -q && make specs` under 00's rules (design.md Context): a finding of its ruff
families in the ported code is fixed, or answered by a per-file ignore or a `# noqa: <code>` with its reason in the
comment line above, and CI's `Unit Tests` holds `keyrotator/` to 00's coverage floor of 90 % on each pull request,
whose last gate task runs `uv run pytest tests/unit -q --cov=keyrotator`; one below it adds tests.

Three pull requests (design.md Decision 15): **A** is sections 0 to 4 (`Part of MAX-13`), **B** sections 5 to 7
(`Part of MAX-13`), **C** sections 8 and 9 (`Closes MAX-13`). Each is opened as a draft and handed to review as
`openspec/config.yaml` says once its own sections are done but the 🖐 tasks.

## 0. The siblings' text (pull request A)

- [ ] 0.1 Docs: hold what this plan takes from its unarchived siblings against their merged text (design.md Decision
      16), each against `openspec/specs/<capability>/spec.md` where the sibling is archived, else its folder under
      `openspec/changes/` on `main`: 01's `Answer`, `ask`, `patient_probe`, `Runner`, `KeychainConnection` and its
      requirement "A refusal is an answer"; 02's `Seams` (its field `clock`), `safety.Clock`, `provider_of`, `try_of`,
      `connection_of` and its requirement "A type is chosen among the registered types"; 04's `files_version`,
      `note(…, "pending")`, `model.Unanswered`, `revoke_credentials` answering `float | None`, the order of its pending
      check and its way-out row "none: `push` and `verify` are the way out" (04's Decisions 4, 6, 11 and 12). Confirm
      that `specs/` still holds ADDED requirements alone; any block a revision has made MODIFIED
      is re-copied from the sibling's merged text, keeping only this change's edit. Where nothing differs, nothing is
      committed and pull request A's description says so; where something differs, the commit changes the plan, so
      stop for a new critic round, whose record `make specs` asks for, before 1.1. Pull requests B and C repeat this
      check for what their sections rely on before 5.1 and 8.1 and say so in their descriptions.
      Verify: `grep -c "^## MODIFIED" openspec/changes/08-neon-logfire-gemini/specs/*/*/spec.md` prints `0` for
      every file, or each MODIFIED block's `diff`
      against the sibling's merged requirement shows only this change's lines; `npx -y @fission-ai/openspec@2.3.0
      validate 08-neon-logfire-gemini --strict` passes; `make specs` passes, or names only this change's review record
      after a difference was carried in.

## 1. Neon facts (pull request A)

- [ ] 1.1 Docs: add §8 Neon to `docs/VENDOR-FACTS.md` and record every Neon fact of design.md "Facts used" with the URL
      of its official source; a fact no official page states is recorded UNVERIFIED and named under Q1. Copy the
      documented example answers into `tests/unit/fixtures/neon/` (`api_keys_create.json`, `api_keys_list.json`,
      `projects_get.json`, `credentials_create.json`, `credentials_list.json`, `roles_reset_password.json`), names
      neutral and credential fields `<generated>`, each listed in the folder's `README.md` with its VENDOR-FACTS entry
      and source; a shape no page shows by example is listed there as "to record (1.2)" and gets no file. Add
      `tests/unit/test_vendor_fixtures.py`: every file a README lists parses, holds the fields its line names, and
      holds `<generated>` in every credential field and no string of a `KEY_SHAPES` shape.
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -n "^## 8\. Neon" docs/VENDOR-FACTS.md`.
- [ ] 1.2 🖐 The owner runs, against a sandbox project of his own (never a consumer's), each `neon` command and API
      call whose answer 1.1 left "to record", and the reset of a role that never had a password for the CLI's failure
      text; replaces every id, name, host and value with the neutral names of design.md Decision 14 and `<generated>`;
      revokes every key and pair made for it; and hands the files over. The implementer commits them under the names
      the README gives, each line marked "recorded <date>, sanitised", and records the failure text in VENDOR-FACTS §8.
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -c "to record" tests/unit/fixtures/neon/README.md`
      prints `0`. 3.1 to 3.4 wait for this task where their tests read a fixture "to record" (each marked
      **Blocked:** Q1).

## 2. Packaging and the library calls (pull request A)

- [ ] 2.1 Chore: add the extra `neon` (`boto3`, `psycopg[binary]`) to `pyproject.toml`, and to the dev group
      `keyrotator[neon]` and the boto3 type stubs for S3, `types-boto3[s3]` (name and version checked on PyPI);
      update `uv.lock`. `.pre-commit-config.yaml` stays as it is: since 00 the mypy hook runs in the project's
      environment, dev group included (design.md Decision 1).
      Verify: `uv lock --check` and `uv sync --frozen --group dev` succeed; `uv run python -c "import boto3, psycopg"`
      exits 0; `uv run pytest tests/unit/test_package.py -q -k extras`: the extra `neon` names `boto3` and
      `psycopg[binary]`; `make lint` (mypy) and `uv run pre-commit run mypy --all-files` pass.
- [ ] 2.2 Feature: add `keyrotator/providers/neon_libraries.py` (`sign_in`, `nothing_answered`, `url_parameters`,
      `postgres_reason`, `s3_client`, `listing_of`, `list_buckets`) and, in `keyrotator/providers/neon.py`, `Listing`
      with its four outcomes, `NeonLibraries` and `load_libraries` with its one line for a missing extra (design.md
      Decisions 2, 3 and 17).
      Verify: `uv run pytest tests/unit/test_neon_libraries.py -q`: hausmeister's
      `test_a_url_of_any_driver_is_read_as_libpq_reads_it`, `test_what_a_url_says_of_tls_wins_over_the_variables`,
      `test_a_value_that_is_no_url_is_refused_without_its_text`,
      `test_a_refusal_of_the_server_is_its_last_word_without_a_value_of_the_file`,
      `test_a_refusal_is_named_before_an_address_of_the_host_that_did_not_answer`,
      `test_a_connection_nothing_answered_is_named_by_the_system_s_word` and
      `test_a_database_that_refuses_is_a_failure_without_the_password`; and the new
      `test_the_object_store_client_is_built_as_the_application_builds_it` (reads `s3_client(…).meta`, sends nothing),
      `test_a_listing_at_a_closed_port_did_not_answer`, `test_an_s3_error_of_500_or_above_is_failed` (`listing_of` on
      `ClientError`s built with an error code and an HTTP status: `503` gives `failed`, `403` `refused`, each with its
      code), `test_a_sign_in_nothing_answered_is_unanswered` (the real `sign_in` at a closed port of `127.0.0.1` raises
      a `Failure` whose one argument is an `Unanswered` without the password; `nothing_answered` of an error whose text
      holds a `FATAL:` line is false), `test_a_missing_extra_is_named_with_its_install_line` (`psycopg` unimportable
      and the submodule removed from `sys.modules`, design.md Decision 2) and
      `test_no_module_but_the_submodule_imports_a_neon_library` (every module under `keyrotator/` but
      `providers/neon_libraries.py` read with `ast`: no `import` of `boto3`, `botocore`, `psycopg` or `neon_libraries`,
      absolute or relative, no `importlib.import_module` or `__import__` of them but `load_libraries`' one call; its
      finder finds each of the six planted sources of design.md Decision 2, the two relative ones
      `from .neon_libraries import sign_in` and `from . import neon_libraries` planted as
      `keyrotator/providers/neon.py` among them, and finds nothing in `from keyrotator.providers.neon import
      load_libraries`). `uv run pre-commit run mypy --all-files` passes with the submodule's imports.

## 3. Neon providers and the role password's renewal (pull request A)

- [ ] 3.1 Feature: add `neon-project-key` (`NeonProjectKey` with its four calls, the organisation memo, the failure for
      an answer without `key`, `Unanswered` for a read without an answer or of 500 and above, the revoke answering
      `None`) and the `neon` try, with their entry models in `keyrotator/table.py` (design.md Decisions 4, 8, 12 and
      17).
      Verify: `uv run pytest tests/unit/test_neon_project_key.py -q`: `test_a_new_project_key`,
      `test_the_keys_of_the_project`, `test_a_project_key_is_revoked_by_its_id` (the revoke answers `None`),
      `test_a_new_project_key_the_answer_does_not_hold`, `test_a_key_of_its_own_project_alone`,
      `test_a_key_that_reaches_a_project_it_must_not`, `test_a_project_key_neon_does_not_answer_is_unanswered`
      (no answer and `503` of its project, `502` of a project of `never` beside `200`: each problem an `Unanswered`;
      `401` of its project: none), `test_the_neon_try_neon_does_not_answer_is_unanswered` (no answer and `502`: the
      `Failure`'s argument an `Unanswered`; `404`: not) and hausmeister's
      `test_the_watch_s_neon_key_reads_the_project_of_its_file`; `uv run pytest tests/unit/test_table.py -q -k
      "project_key_that_loads or probe_of_a_neon_key or neon_probe_without"`: the scenarios of "The table declares
      Neon's project keys and storage pairs" (its project key) and "The neon try is given its project".
      **Blocked:** Q1 where the README of `tests/unit/fixtures/neon/` lists a fixture this task's tests read as "to
      record": the task waits for 🖐 1.2.
- [ ] 3.2 Feature: add `neon-storage-key` (`NeonStorageKey` with its four calls, the libraries loaded first, the failure
      for an answer without the pair, `Unanswered` for a listing `silent` or `failed` that no other listing refutes,
      the revoke answering `None`) with its entry model (design.md Decisions 5, 8 and 17).
      Verify: `uv run pytest tests/unit/test_neon_storage_key.py -q`: hausmeister's 15 tests of `TestTheStorageKeys`
      with the changes design.md Decision 14 lists (`test_a_pair_is_revoked_by_its_id` also asserts `None`),
      `test_a_new_pair_the_answer_does_not_hold` and `test_a_listing_that_could_not_be_made_is_unanswered` (the fake
      `list_buckets` answering `silent`, then `failed` at the pair's endpoint, then `listed` there and `silent` at the
      foreign one: each problem an `Unanswered`; `refused` at its endpoint: not);
      `uv run pytest tests/unit/test_table.py -q -k storage_pair_without_its_endpoint`.
      **Blocked:** Q1 where the README of `tests/unit/fixtures/neon/` lists a fixture this task's tests read as "to
      record": the task waits for 🖐 1.2.
- [ ] 3.3 Feature: add `neon-role-password`'s provider part (`NeonRolePassword` with `issue_credentials`,
      `set_throwaway`, `list_credentials`, `revoke_credentials`, `check_active_credentials`) with its entry model and
      the table's checks of a role password: the identifier rule, the two target shapes with `copied = false`, `first`
      (design.md Decisions 6, 8 and 17). The revoke runs nothing, answers `None` and counts the password as ended
      (ARCHITECTURE §6); a sign-in's `Unanswered` stays the problem as it is.
      Verify: `uv run pytest tests/unit/test_neon_role_password.py -q`: hausmeister's
      `test_a_reset_names_the_role_and_its_branch_and_hands_back_neon_s_password`,
      `test_neon_lists_no_password_and_ends_none_on_request` (its revoke runs no command, does not fail and answers
      `None`, design.md Decision 14), `test_check_signs_in_on_every_line_and_records_a_password_the_ledger_does_not_know`,
      `test_check_fails_for_a_password_the_database_refuses_and_for_lines_that_differ`,
      `test_push_sets_a_password_a_person_wrote_into_the_file_as_one_with_its_url`,
      `test_push_sends_no_line_of_a_password_while_another_line_of_it_does_not_sign_in`,
      `test_a_sign_in_runs_on_the_port_and_under_the_tls_lines_of_the_file`,
      `test_verify_holds_the_store_against_the_whole_line_and_names_it_once`,
      `test_list_shows_what_the_ledger_recorded_and_asks_neon_nothing`,
      `test_the_check_of_a_file_names_each_line_of_a_password_with_its_outcome`,
      `test_a_password_line_is_updated_only_together_with_the_line_of_its_user`, and
      `test_the_owner_s_psql_opens_the_database_the_table_names`, which replaces
      `test_the_owner_s_psql_opens_a_database_the_role_script_names_for_that_project`, and the new
      `test_a_sign_in_nothing_answered_stays_unanswered` (the fake `sign_in` raising a `Failure` whose argument is an
      `Unanswered`: the problem is that `Unanswered`; a plain `Failure`: a plain `str`); with them the six ported tests
      of design.md Decision 14 that pass on 01's code alone. `uv run pytest tests/unit/test_table.py -q -k
      "role_password or first_role or role_that or password_line or url_line or copies_of_a_store"`: the scenarios of
      "The table declares a role password", "A database role is a plain identifier" and "The targets of a role
      password have one of two shapes".
      **Blocked:** Q1 where the README of `tests/unit/fixtures/neon/` lists a fixture this task's tests read as "to
      record": the task waits for 🖐 1.2.
- [ ] 3.4 Feature: add `steps.reset`, route a `NeonRolePassword` key to it from `steps.rotate` after 04's file checks
      and pending check, and give 01's `patient_probe` its required `clock` (`clock.sleep(PROBE_PAUSE)`; `reset`
      passing the provider's clock, 02's `Seams.clock`, and `rotate` passing `safety.SystemClock()`); `reset` reads
      04's `files_version` and notes the new password with `note(key, record, "pending")`. Wherever 04 tells a
      provider that renews in place apart (its way-out row "none: `push` and `verify` are the way out" and its
      Decision 12 sentence that the files may hold a key its service no longer accepts), a `NeonRolePassword` counts
      as one (design.md Decisions 3 and 7).
      Verify: `uv run pytest tests/unit/test_neon_role_password.py -q`: the other 24 ported tests of
      `TestADatabasePassword` (design.md Decision 14), among them
      `test_a_new_password_the_branch_has_not_applied_goes_to_no_store_and_stays_known` and
      `test_prune_forgets_the_earlier_record_unasked_once_the_application_runs_on_the_new_one`, and the new
      `test_no_command_line_of_a_reset_or_a_first_password_holds_a_password` (every recorded command line of both
      resets and the owner's `neon psql`, held against the earlier password, both new ones and the throwaway),
      `test_a_role_without_a_password_and_no_first_fails_naming_first`,
      `test_the_branch_is_waited_for_three_minutes_in_steps_of_ten_seconds` (on a key whose password line signs in
      and whose URL line is refused: the fake clock recorded 18 pauses of 10 seconds, and the fake libraries 19
      sign-ins with the new password on each of the two lines) and
      `test_a_pending_password_is_not_reset_again_with_or_without_force` (04's `note(key, record, "pending")` of the
      password the files hold, then `rotate db-x` and `rotate db-x --force` through 02's `steps.dispatch` on a Config
      made for the case: the fake terminal recorded no question, the fake `Runner` no command, the fake libraries
      neither a load nor a sign-in; the first answers 0 and its output names the pending version, `push db-x` and
      `verify db-x`; the second answers 1, names `push db-x` and `verify db-x`, and holds neither "revoke" nor
      "delete" nor `check db-x`); 01's tests of `rotate` and 04's tests of the pending check pass unchanged.
      **Blocked:** Q1 where the README of `tests/unit/fixtures/neon/` lists a fixture this task's tests read as "to
      record": the task waits for 🖐 1.2.
- [ ] 3.5 Test: prove where the extra is needed (design.md Decision 2).
      Verify: `uv run pytest tests/unit/test_neon_extra.py -q`: `test_a_role_password_without_the_extra` and
      `test_a_storage_pair_without_the_extra` (the real `load_libraries`, fake `Runner` and terminal),
      `test_lint_targets_and_list_without_the_extra` (a tree under `tmp_path` with `git init`, its templates and
      `.gitignore`, `keyrotator lint` ending `lint: done.` with exit 0, `keyrotator targets` exiting 0, and
      `keyrotator list storage-ci` at a fake terminal running `neon credentials list` through the fake `Runner` and
      exiting 0) and `test_a_project_key_without_the_extra`, each through `cli.main` with `boto3`, `botocore` and
      `psycopg` unimportable and `keyrotator.providers.neon_libraries` removed from `sys.modules`. These prove the
      paths; 2.2's `ast` test proves that no module imports a library at its top, which a module already loaded
      before the patch would hide here (design.md Decision 2).

## 4. Neon documents (pull request A)

- [ ] 4.1 Docs: update what pull request A makes true: ARCHITECTURE §3 (`providers/neon.py` and
      `providers/neon_libraries.py`, loaded where a step proves a key), §6 (the role password's renewal is
      `steps.reset`, after 04's checks; 08's probes and tries answer `Unanswered`, its revokes `None`), §9 (`boto3` and
      `psycopg` in the extra `[neon]`), §12 (Q1 and Q3 of design.md), and §13 with four of design.md's decision-log
      entries (the seam `libraries` the registry hands, the clock the wait takes, and the `safety.SystemClock()` that
      01's `rotate` makes in `steps`, named as a deviation from 02's Decision 6 with its reason; one Neon module and its
      submodule; the renewal in `steps` after 04's checks; `Unanswered` and the revokes' `None`); TESTING §1 (the seam
      `libraries` beside 02's four,
      and that the tests of its types build their provider directly); README (the extra `[neon]`, its install line,
      what runs without it, the storage key as beta); AGENTS.md Code Structure (the two modules, their tests and
      fixtures); CHANGELOG `## Unreleased` / `### Added`.
      Verify: `grep -n "neon_libraries" docs/ARCHITECTURE.md AGENTS.md`, `grep -n "SystemClock" docs/ARCHITECTURE.md`,
      `grep -n "neon\]" README.md` and `grep -n "libraries" docs/TESTING.md` find each;
      `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 4.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs` on pull request A's last commit; all green;
      `uv run pytest tests/unit -q --cov=keyrotator` meets 00's floor of 90 %.

## 5. Logfire facts (pull request B)

- [ ] 5.1 Docs: add §9 Logfire to `docs/VENDOR-FACTS.md` with every Logfire fact of design.md "Facts used" and its
      URL, UNVERIFIED where no page states it; copy the documented examples into `tests/unit/fixtures/logfire/`
      (`api_key_created.json`, `api_keys.json`, `info.json`) as 1.1 does, with the folder's `README.md`.
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -n "^## 9\. Logfire" docs/VENDOR-FACTS.md`.
- [ ] 5.2 🖐 The owner records, as 1.2 says, each Logfire answer 5.1 left "to record", from a Logfire project of his
      own with a management key of its organisation, and revokes every key made for it; the implementer commits the
      sanitised files.
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -c "to record" tests/unit/fixtures/logfire/README.md`
      prints `0`. 6.2 and 6.3 wait for this task where their tests read a fixture "to record" (each marked
      **Blocked:** Q1).

## 6. safety and Logfire (pull request B)

- [ ] 6.1 Feature: add `limit` to `safety.ask` and `rows` to `Answer` (design.md Decision 10).
      Verify: `uv run pytest tests/unit/test_safety.py -q`: `test_an_answer_carries_a_json_list_as_its_rows` (a list
      of two objects and a number gives the two objects),
      `test_an_empty_list_is_rows_and_not_none`, `test_an_answer_that_is_no_list_carries_no_rows` and
      `test_a_list_longer_than_the_limit_carries_no_rows`, through a fake `opener`; the tests of `ask` that 01 wrote
      pass unchanged.
- [ ] 6.2 Feature: add the extra `logfire` (empty), `keyrotator/providers/logfire.py` with `logfire_connection`,
      `LogfireKey`'s four calls (the revoke: `204` ends, `404` counts as ended, either answering `None`, ARCHITECTURE
      §6; the probe: `Unanswered` for no answer and 500 and above) and the token's region and host, and the entry
      models of the connection and the provider (design.md Decisions 1, 8, 9 and 17).
      Verify: `uv run pytest tests/unit/test_logfire.py -q -k "not bare_token and not one_count and not try_logfire"`:
      hausmeister's 17 ported tests of `TestTheLogfireKeys`, with the changes design.md Decision 14 lists (the `404`
      assertion of `test_a_key_is_revoked_by_its_id` dropped and its `None` asserted; the listing's failure in
      `test_a_refused_management_key_says_which_one_to_make_and_where_to_store_it` held to the scopes, the keychain
      item and no management key; no read of the fake `Keychain` in `test_without_a_terminal_the_keychain_is_not_read`),
      and its three region tests (`test_a_logfire_token_names_its_region`,
      `test_a_logfire_token_without_a_region_is_the_us`, `test_a_logfire_region_nobody_knows_is_refused`); the new
      `test_a_key_logfire_made_for_another_project_and_revoked_says_so`, `test_a_logfire_key_already_gone`,
      `test_a_revoke_logfire_refuses_names_the_key`, `test_list_names_a_logfire_key_that_may_do_more_than_the_table`
      (`list` on a listing whose row of a key that sends carries `project:read_otlp`; its line names the key as
      allowed more than the table says), `test_a_logfire_key_logfire_does_not_answer_is_unanswered` (`/v1/info` without
      an answer and `502`, `/v2/query` `503`: each problem an `Unanswered`; `401`: not; `test_a_logfire_key_already_gone`
      also asserts `None`) and `test_the_logfire_extra_installs_nothing` (reads `pyproject.toml` and the module's
      imports); `uv run pytest tests/unit/test_table.py -q -k
      "grant_logfire or logfire_key_loads or connection_of_another_type"`.
      **Blocked:** Q1 where the README of `tests/unit/fixtures/logfire/` lists a fixture this task's tests read as
      "to record": the task waits for 🖐 5.2.
- [ ] 6.3 Feature: add the `logfire` and `logfire-query` tries with their entry models, each failing with an
      `Unanswered` for no answer and 500 and above (design.md Decisions 12 and 17).
      Verify: `uv run pytest tests/unit/test_logfire.py -q -k "bare_token or one_count or try_logfire"`: hausmeister's
      `test_logfire_gets_the_bare_token_at_the_host_of_its_region` and
      `test_logfire_is_asked_for_one_count_of_the_last_minute_the_way_the_library_queries`, and the new
      `test_a_try_logfire_does_not_answer_is_unanswered` (the `logfire` try without an answer, `logfire-query` `500`:
      the `Failure`'s argument an `Unanswered`; `401` of each: not);
      `uv run pytest tests/unit/test_table.py -q -k probe_of_a_logfire_token`.
      **Blocked:** Q1 where the README of `tests/unit/fixtures/logfire/` lists a fixture this task's tests read as
      "to record": the task waits for 🖐 5.2.

## 7. Logfire documents (pull request B)

- [ ] 7.1 Docs: ARCHITECTURE §3 (`logfire.py` makes API keys that may send or query; the extra `[logfire]` installs
      nothing), §12 (Q2), §13 with design.md's decision-log entry on Logfire's keys; README (the extra `[logfire]`);
      AGENTS.md Code Structure (`logfire.py`, its tests and fixtures); CHANGELOG `## Unreleased` / `### Added`.
      Verify: `grep -n "API keys that may send or query" docs/ARCHITECTURE.md` and `grep -n "logfire\]" README.md` find
      each; `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 7.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs` on pull request B's last commit; all green;
      `uv run pytest tests/unit -q --cov=keyrotator` meets 00's floor of 90 %.

## 8. Gemini (pull request C)

- [ ] 8.1 Docs: add §10 Google API keys to `docs/VENDOR-FACTS.md` with every Google fact of design.md "Facts used" and
      its URL, UNVERIFIED where no page states it; among them the reason Google answers, with a `403`, for a caller
      outside a key's allowed addresses and where its error body carries it (design.md Decision 11), from an official
      source, or UNVERIFIED and named under Q1, which marks 8.3 **Blocked:** until 🖐 8.2 records it. Copy the
      documented examples into `tests/unit/fixtures/gemini/` (`key_string.json`, `keys_list.json`,
      `models_403_address_blocked.json`) as 1.1 does, with the folder's `README.md`.
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -n "^## 10\. Google" docs/VENDOR-FACTS.md`;
      `grep -n "allowed addresses" docs/VENDOR-FACTS.md` finds the reason's entry with its URL or UNVERIFIED.
- [ ] 8.2 🖐 The owner records, as 1.2 says, each `gcloud services api-keys` answer 8.1 left "to record", from a
      Google project of his own, and, where 8.1 left it UNVERIFIED, the `403` body the models answer a key limited to
      an address other than his machine's; he deletes every key made for it; the implementer commits the sanitised
      files and records the reason in VENDOR-FACTS §10 as "recorded <date>, sanitised".
      Verify: `uv run pytest tests/unit/test_vendor_fixtures.py -q`; `grep -c "to record" tests/unit/fixtures/gemini/README.md`
      prints `0`. 8.3 waits for this task where its tests read a fixture "to record" (marked **Blocked:** Q1).
- [ ] 8.3 Feature: add the extra `gemini` (empty), `keyrotator/providers/gemini.py` with `GeminiKey`'s four calls (the
      probe proving a limited key by the reason of VENDOR-FACTS §10 alone, `Unanswered` for no answer and 500 and
      above, the revoke answering `None`) and the failure for a key string that cannot be read, the `gemini` try, and
      their entry models (design.md Decisions 1, 8, 11, 12 and 17).
      Verify: `uv run pytest tests/unit/test_gemini.py -q`: the scenarios of every connectors/gemini requirement,
      hausmeister's `test_a_gemini_key_of_no_table_has_to_answer_from_this_machine` among them (its `403` the body of
      `models_403_address_blocked.json`, design.md Decision 14), `test_a_key_is_deleted_by_its_id` (the revoke answers
      `None`), `test_a_limited_key_refused_for_another_reason_is_not_proven` (that body with its reason replaced, said
      so in the test, and a `403` without a reason), `test_the_gemini_try_names_a_403_without_the_address_block`,
      `test_google_does_not_answer_a_check_or_the_try` and `test_no_gcloud_on_the_path` with a `PATH` that holds no
      `gcloud`; `uv run pytest tests/unit/test_table.py -q -k "gemini_key_without or field_it_does_not_take"`.
      **Blocked:** Q1 where the README of `tests/unit/fixtures/gemini/` lists a fixture this task's tests read as
      "to record", `models_403_address_blocked.json` among them while 8.1 left the reason UNVERIFIED: the task waits
      for 🖐 8.2.

## 9. Gemini documents and the gate (pull request C)

- [ ] 9.1 Docs: ARCHITECTURE §3 (the extra `[gemini]` installs nothing; `gemini.py` runs `gcloud`); README (the extra
      `[gemini]`, `CLOUDSDK_ACTIVE_CONFIG_NAME` through `[environment]`); AGENTS.md Code Structure (`gemini.py`, its
      tests and fixtures); CHANGELOG `## Unreleased` / `### Added`.
      Verify: `grep -n "gemini\]" README.md docs/ARCHITECTURE.md` finds each; `uv run pytest
      tests/unit/test_release_docs.py -q` passes.
- [ ] 9.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green; `uv run pytest tests/unit -q
      --cov=keyrotator` meets 00's floor of 90 %.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/neon: A Neon type needs its extra only where a step proves it | A role password without the extra | `tests/unit/test_neon_extra.py::test_a_role_password_without_the_extra` | 3.5 |
| connectors/neon: A Neon type needs its extra only where a step proves it | A storage pair without the extra | `tests/unit/test_neon_extra.py::test_a_storage_pair_without_the_extra` | 3.5 |
| connectors/neon: A Neon type needs its extra only where a step proves it | Lint, targets and list without the extra | `tests/unit/test_neon_extra.py::test_lint_targets_and_list_without_the_extra`, and `tests/unit/test_neon_libraries.py::test_no_module_but_the_submodule_imports_a_neon_library` for a module loaded before the patch | 3.5, 2.2 |
| connectors/neon: A Neon type needs its extra only where a step proves it | A project key without the extra | `tests/unit/test_neon_extra.py::test_a_project_key_without_the_extra`, and `tests/unit/test_neon_libraries.py::test_no_module_but_the_submodule_imports_a_neon_library` for a module loaded before the patch | 3.5, 2.2 |
| connectors/neon: A project key is issued, listed and revoked through the neon CLI | A new project key | `tests/unit/test_neon_project_key.py::test_a_new_project_key` | 3.1 |
| connectors/neon: A project key is issued, listed and revoked through the neon CLI | The keys of the project | `tests/unit/test_neon_project_key.py::test_the_keys_of_the_project` | 3.1 |
| connectors/neon: A project key is issued, listed and revoked through the neon CLI | A project key is revoked by its id | `tests/unit/test_neon_project_key.py::test_a_project_key_is_revoked_by_its_id` | 3.1 |
| connectors/neon: A new Neon key the answer does not hold is named for revocation | A new project key the answer does not hold | `tests/unit/test_neon_project_key.py::test_a_new_project_key_the_answer_does_not_hold` | 3.1 |
| connectors/neon: A new Neon key the answer does not hold is named for revocation | A new pair the answer does not hold | `tests/unit/test_neon_storage_key.py::test_a_new_pair_the_answer_does_not_hold` | 3.2 |
| connectors/neon: A project key is proven by the projects it reaches | A key of its own project alone | `tests/unit/test_neon_project_key.py::test_a_key_of_its_own_project_alone` | 3.1 |
| connectors/neon: A project key is proven by the projects it reaches | A key that reaches a project it must not | `tests/unit/test_neon_project_key.py::test_a_key_that_reaches_a_project_it_must_not` | 3.1 |
| connectors/neon: A storage pair is issued for one branch with the table's grants | A pair that reads and writes its branch | `tests/unit/test_neon_storage_key.py::test_a_new_pair_reads_and_writes_its_branch_and_is_its_id_and_its_s3_secret` | 3.2 |
| connectors/neon: A storage pair is issued for one branch with the table's grants | A pair of a holder that only reads | `tests/unit/test_neon_storage_key.py::test_a_pair_of_a_holder_that_only_reads_is_made_to_read_alone` | 3.2 |
| connectors/neon: Storage pairs are listed with what each may do | The credentials of the branch without the revoked ones | `tests/unit/test_neon_storage_key.py::test_the_credentials_of_the_branch_are_listed_without_the_revoked_ones` | 3.2 |
| connectors/neon: Storage pairs are listed with what each may do | A listing prints the short id | `tests/unit/test_neon_storage_key.py::test_a_listing_prints_the_short_id_and_never_the_access_key_id` | 3.2 |
| connectors/neon: Storage pairs are listed with what each may do | A pair that may do something else than the table says | `tests/unit/test_neon_storage_key.py::test_a_listing_names_a_pair_that_may_do_something_else_than_the_table_says` | 3.2 |
| connectors/neon: A storage pair is revoked by its id | A pair is revoked by its id | `tests/unit/test_neon_storage_key.py::test_a_pair_is_revoked_by_its_id` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | A pair is proven by listing the buckets of its branch | `tests/unit/test_neon_storage_key.py::test_a_pair_is_proven_by_listing_the_buckets_of_its_branch` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | A pair another project refuses is proven | `tests/unit/test_neon_storage_key.py::test_a_pair_another_project_refuses_is_proven` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | A pair another project accepts is a problem | `tests/unit/test_neon_storage_key.py::test_a_pair_another_project_accepts_is_a_problem` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | A pair its own branch refuses is tried nowhere else | `tests/unit/test_neon_storage_key.py::test_a_pair_its_own_branch_refuses_is_tried_nowhere_else` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | Another project that does not answer proves nothing | `tests/unit/test_neon_storage_key.py::test_another_project_that_does_not_answer_proves_nothing` | 3.2 |
| connectors/neon: A storage pair is proven at its branch and refused elsewhere | An object store that is not there | `tests/unit/test_neon_storage_key.py::test_an_object_store_that_is_not_there_is_a_problem_without_the_pair` | 3.2 |
| connectors/neon: The object store is asked as the application asks it | The client of a listing | `tests/unit/test_neon_libraries.py::test_the_object_store_client_is_built_as_the_application_builds_it` | 2.2 |
| connectors/neon: The object store is asked as the application asks it | A listing at a closed port | `tests/unit/test_neon_libraries.py::test_a_listing_at_a_closed_port_did_not_answer` | 2.2 |
| connectors/neon: A role password is reset only after a question | A no resets nothing | `tests/unit/test_neon_role_password.py::test_a_no_resets_nothing` | 3.4 |
| connectors/neon: A role password is reset only after a question | Lines that do not sign in are named in the question | `tests/unit/test_neon_role_password.py::test_lines_that_do_not_sign_in_as_they_are_say_so_in_the_question_and_after_the_reset` | 3.4 |
| connectors/neon: A reset is Neon's and never on a command line | A reset names the role and its branch and hands back Neon's password | `tests/unit/test_neon_role_password.py::test_a_reset_names_the_role_and_its_branch_and_hands_back_neon_s_password` | 3.3 |
| connectors/neon: A reset is Neon's and never on a command line | No password on a command line | `tests/unit/test_neon_role_password.py::test_no_command_line_of_a_reset_or_a_first_password_holds_a_password` | 3.4 |
| connectors/neon: A reset is Neon's and never on a command line | A reset that answers no password | `tests/unit/test_neon_role_password.py::test_a_reset_that_answers_no_password_writes_nothing_and_says_what_may_have_ended` | 3.4 |
| connectors/neon: A reset is Neon's and never on a command line | A reset command that fails | `tests/unit/test_neon_role_password.py::test_a_reset_command_that_fails_says_that_the_earlier_password_may_be_ended_all_the_same` | 3.4 |
| connectors/neon: A role that never had a password gets a throwaway first | Rotate makes the first password of a role that never had one | `tests/unit/test_neon_role_password.py::test_rotate_makes_the_first_password_of_a_role_that_never_had_one` | 3.4 |
| connectors/neon: A role that never had a password gets a throwaway first | An owner's psql that fails resets nothing | `tests/unit/test_neon_role_password.py::test_an_owner_s_psql_that_fails_resets_nothing_and_names_no_statement` | 3.4 |
| connectors/neon: A role that never had a password gets a throwaway first | A role without a password and no first | `tests/unit/test_neon_role_password.py::test_a_role_without_a_password_and_no_first_fails_naming_first` | 3.4 |
| connectors/neon: A new password goes into every line, is proven, then pushed | A new password goes into every line, is proven and then set and restarted | `tests/unit/test_neon_role_password.py::test_a_new_password_goes_into_every_line_is_proven_and_then_set_and_restarted` | 3.4 |
| connectors/neon: A new password goes into every line, is proven, then pushed | A new password the branch has not applied goes to no store | `tests/unit/test_neon_role_password.py::test_a_new_password_the_branch_has_not_applied_goes_to_no_store_and_stays_known` | 3.4 |
| connectors/neon: A new password goes into every line, is proven, then pushed | The branch is waited for three minutes | `tests/unit/test_neon_role_password.py::test_the_branch_is_waited_for_three_minutes_in_steps_of_ten_seconds` | 3.4 |
| connectors/neon: A pending role password is not reset again | A pending password, then forced | `tests/unit/test_neon_role_password.py::test_a_pending_password_is_not_reset_again_with_or_without_force` | 3.4 |
| connectors/neon: The ledger is the list of role passwords | The provider lists nothing and revokes nothing | `tests/unit/test_neon_role_password.py::test_neon_lists_no_password_and_ends_none_on_request` | 3.3 |
| connectors/neon: The ledger is the list of role passwords | list shows the ledger and asks Neon nothing | `tests/unit/test_neon_role_password.py::test_list_shows_what_the_ledger_recorded_and_asks_neon_nothing` | 3.3 |
| connectors/neon: The ledger is the list of role passwords | check records a password the ledger does not know | `tests/unit/test_neon_role_password.py::test_check_signs_in_on_every_line_and_records_a_password_the_ledger_does_not_know` | 3.3 |
| connectors/neon: The ledger is the list of role passwords | prune forgets the earlier record | `tests/unit/test_neon_role_password.py::test_prune_forgets_the_earlier_record_unasked_once_the_application_runs_on_the_new_one` | 3.4 |
| connectors/neon: A role password is renewed by its age or with force | A password under its age stays and nobody is asked | `tests/unit/test_neon_role_password.py::test_a_password_under_its_age_stays_and_nobody_is_asked` | 3.4 |
| connectors/neon: A role password is renewed by its age or with force | A password the ledger does not know is replaced only with force | `tests/unit/test_neon_role_password.py::test_a_password_the_ledger_does_not_know_is_replaced_only_with_force` | 3.4 |
| connectors/neon: A role password is proven by a sign-in on every line | A sign-in runs on the port and under the TLS lines of the file | `tests/unit/test_neon_role_password.py::test_a_sign_in_runs_on_the_port_and_under_the_tls_lines_of_the_file` | 3.3 |
| connectors/neon: A role password is proven by a sign-in on every line | A database that refuses is a failure without the password | `tests/unit/test_neon_libraries.py::test_a_database_that_refuses_is_a_failure_without_the_password` | 2.2 |
| connectors/neon: A role password is proven by a sign-in on every line | A URL of any driver is read as libpq reads it | `tests/unit/test_neon_libraries.py::test_a_url_of_any_driver_is_read_as_libpq_reads_it` | 2.2 |
| connectors/neon: A reset names the files a person keeps the password in | A reset names the files a person keeps the password in | `tests/unit/test_neon_role_password.py::test_a_reset_names_the_files_a_person_keeps_the_password_in` | 3.4 |
| connectors/neon: The neon try reads the project of its file | A Neon key of no table reads the project of its file | `tests/unit/test_neon_project_key.py::test_the_watch_s_neon_key_reads_the_project_of_its_file` | 3.1 |
| connectors/neon: A Neon try that could not be made is unanswered | A project key Neon does not answer | `tests/unit/test_neon_project_key.py::test_a_project_key_neon_does_not_answer_is_unanswered` | 3.1 |
| connectors/neon: A Neon try that could not be made is unanswered | The neon try Neon does not answer | `tests/unit/test_neon_project_key.py::test_the_neon_try_neon_does_not_answer_is_unanswered` | 3.1 |
| connectors/neon: A Neon try that could not be made is unanswered | A storage listing that could not be made | `tests/unit/test_neon_storage_key.py::test_a_listing_that_could_not_be_made_is_unanswered`, and `tests/unit/test_neon_libraries.py::test_an_s3_error_of_500_or_above_is_failed` for the S3 error's status | 3.2, 2.2 |
| connectors/neon: A Neon try that could not be made is unanswered | A sign-in no server answered | `tests/unit/test_neon_libraries.py::test_a_sign_in_nothing_answered_is_unanswered`, and `tests/unit/test_neon_role_password.py::test_a_sign_in_nothing_answered_stays_unanswered` for the role password's problem | 2.2, 3.3 |
| connectors/logfire: Logfire's management calls carry the connection's key | A refused management key says which one to make and where to store it | `tests/unit/test_logfire.py::test_a_refused_management_key_says_which_one_to_make_and_where_to_store_it` | 6.2 |
| connectors/logfire: Logfire's management calls carry the connection's key | Without a terminal the keychain is not read | `tests/unit/test_logfire.py::test_without_a_terminal_the_keychain_is_not_read` | 6.2 |
| connectors/logfire: Logfire's management calls carry the connection's key | A keychain without the management key says how to store one | `tests/unit/test_logfire.py::test_a_keychain_without_the_key_says_how_to_store_one` | 6.2 |
| connectors/logfire: A new key is made for one project and its scopes | A new key is asked for one project and one scope | `tests/unit/test_logfire.py::test_a_new_key_is_asked_for_one_project_and_one_scope` | 6.2 |
| connectors/logfire: A new key is made for one project and its scopes | Rotate makes the first key of a holder | `tests/unit/test_logfire.py::test_rotate_makes_the_first_key_writes_it_and_records_it` | 6.2 |
| connectors/logfire: A key Logfire made otherwise than asked is revoked again | A key Logfire made with other scopes is revoked again | `tests/unit/test_logfire.py::test_a_key_logfire_made_with_other_scopes_is_revoked_again` | 6.2 |
| connectors/logfire: A key Logfire made otherwise than asked is revoked again | A key Logfire made for another project is revoked again | `tests/unit/test_logfire.py::test_a_key_logfire_made_for_another_project_and_revoked_says_so` | 6.2 |
| connectors/logfire: A key Logfire made otherwise than asked is revoked again | A key Logfire would not revoke again is named for a person | `tests/unit/test_logfire.py::test_a_key_logfire_made_for_another_project_is_revoked_again` | 6.2 |
| connectors/logfire: A key Logfire made otherwise than asked is revoked again | An answer without the key names the key to revoke | `tests/unit/test_logfire.py::test_an_answer_without_the_key_names_the_key_to_revoke` | 6.2 |
| connectors/logfire: Keys are listed with what each may do | The keys of a project are listed with what each may do | `tests/unit/test_logfire.py::test_the_keys_of_a_project_are_listed_with_what_each_may_do` | 6.2 |
| connectors/logfire: Keys are listed with what each may do | A listing says where a key may do something else than the table | `tests/unit/test_logfire.py::test_list_names_a_logfire_key_that_may_do_more_than_the_table` | 6.2 |
| connectors/logfire: Keys are listed with what each may do | An answer that is no list lists nothing | `tests/unit/test_logfire.py::test_an_answer_that_is_no_list_lists_nothing` | 6.2 |
| connectors/logfire: A Logfire key is revoked by its id | A key is revoked by its id | `tests/unit/test_logfire.py::test_a_key_is_revoked_by_its_id` | 6.2 |
| connectors/logfire: A Logfire key is revoked by its id | A key already gone | `tests/unit/test_logfire.py::test_a_logfire_key_already_gone` | 6.2 |
| connectors/logfire: A Logfire key is revoked by its id | A revoke Logfire refuses | `tests/unit/test_logfire.py::test_a_revoke_logfire_refuses_names_the_key` | 6.2 |
| connectors/logfire: A Logfire key is proven by the call its holder makes | A key that sends is proven by the project Logfire takes it for | `tests/unit/test_logfire.py::test_a_key_that_sends_is_proven_by_the_project_logfire_takes_it_for` | 6.2 |
| connectors/logfire: A Logfire key is proven by the call its holder makes | A key Logfire takes for another project is not proven | `tests/unit/test_logfire.py::test_a_key_that_sends_is_proven_by_the_project_logfire_takes_it_for` | 6.2 |
| connectors/logfire: A Logfire key is proven by the call its holder makes | A key that queries is proven by one query | `tests/unit/test_logfire.py::test_a_key_that_queries_is_proven_by_one_query_and_asks_for_no_project` | 6.2 |
| connectors/logfire: A Logfire key is proven by the call its holder makes | A key Logfire refuses is not proven | `tests/unit/test_logfire.py::test_a_key_logfire_refuses_is_not_proven` | 6.2 |
| connectors/logfire: A Logfire try that could not be made is unanswered | A Logfire key Logfire does not answer | `tests/unit/test_logfire.py::test_a_logfire_key_logfire_does_not_answer_is_unanswered` | 6.2 |
| connectors/logfire: A Logfire try that could not be made is unanswered | A Logfire try Logfire does not answer | `tests/unit/test_logfire.py::test_a_try_logfire_does_not_answer_is_unanswered` | 6.3 |
| connectors/logfire: A token's region decides its host | A Logfire token names its region | `tests/unit/test_logfire.py::test_a_logfire_token_names_its_region` | 6.2 |
| connectors/logfire: A token's region decides its host | A Logfire token without a region is the US | `tests/unit/test_logfire.py::test_a_logfire_token_without_a_region_is_the_us` | 6.2 |
| connectors/logfire: A token's region decides its host | A Logfire region nobody knows is refused | `tests/unit/test_logfire.py::test_a_logfire_region_nobody_knows_is_refused` | 6.2 |
| connectors/logfire: The logfire tries ask what a holder asks | Logfire gets the bare token at the host of its region | `tests/unit/test_logfire.py::test_logfire_gets_the_bare_token_at_the_host_of_its_region` | 6.3 |
| connectors/logfire: The logfire tries ask what a holder asks | Logfire is asked for one count of the last minute | `tests/unit/test_logfire.py::test_logfire_is_asked_for_one_count_of_the_last_minute_the_way_the_library_queries` | 6.3 |
| connectors/logfire: The Logfire types need no extra package | The logfire extra installs nothing | `tests/unit/test_logfire.py::test_the_logfire_extra_installs_nothing` | 6.2 |
| connectors/gemini: A Gemini key is made for one project and the Gemini API alone | A key limited to addresses | `tests/unit/test_gemini.py::test_a_key_limited_to_addresses` | 8.3 |
| connectors/gemini: A Gemini key is made for one project and the Gemini API alone | A key without addresses | `tests/unit/test_gemini.py::test_a_key_without_addresses` | 8.3 |
| connectors/gemini: A Gemini key whose string cannot be read is named for deletion | A key whose string cannot be read | `tests/unit/test_gemini.py::test_a_key_whose_string_cannot_be_read_is_named_for_deletion` | 8.3 |
| connectors/gemini: Gemini keys are listed by id, name and creation | The keys of the project | `tests/unit/test_gemini.py::test_the_keys_of_the_project` | 8.3 |
| connectors/gemini: A Gemini key is deleted by its id | A key is deleted by its id | `tests/unit/test_gemini.py::test_a_key_is_deleted_by_its_id` | 8.3 |
| connectors/gemini: A Gemini key is proven by where it answers | A key without addresses answers here | `tests/unit/test_gemini.py::test_a_key_without_addresses_answers_here` | 8.3 |
| connectors/gemini: A Gemini key is proven by where it answers | A key limited to addresses is refused here | `tests/unit/test_gemini.py::test_a_key_limited_to_addresses_is_refused_here` | 8.3 |
| connectors/gemini: A Gemini key is proven by where it answers | A limited key that answers here | `tests/unit/test_gemini.py::test_a_limited_key_that_answers_here` | 8.3 |
| connectors/gemini: A Gemini key is proven by where it answers | A limited key refused for another reason | `tests/unit/test_gemini.py::test_a_limited_key_refused_for_another_reason_is_not_proven` | 8.3 |
| connectors/gemini: The gemini try answers from this machine | A Gemini key of no table has to answer from this machine | `tests/unit/test_gemini.py::test_a_gemini_key_of_no_table_has_to_answer_from_this_machine` | 8.3 |
| connectors/gemini: The gemini try answers from this machine | A 403 of the try without the address block | `tests/unit/test_gemini.py::test_the_gemini_try_names_a_403_without_the_address_block` | 8.3 |
| connectors/gemini: A Gemini try that could not be made is unanswered | Google does not answer a check or the try | `tests/unit/test_gemini.py::test_google_does_not_answer_a_check_or_the_try` | 8.3 |
| connectors/gemini: The Gemini types need no extra package | The gemini extra installs nothing | `tests/unit/test_gemini.py::test_the_gemini_extra_installs_nothing` | 8.3 |
| connectors/gemini: The Gemini types need no extra package | No gcloud on the PATH | `tests/unit/test_gemini.py::test_no_gcloud_on_the_path` | 8.3 |
| core/table: The table declares Neon's project keys and storage pairs | A storage pair without its endpoint | `tests/unit/test_table.py::test_a_storage_pair_without_its_endpoint` | 3.2 |
| core/table: The table declares Neon's project keys and storage pairs | A project key that loads | `tests/unit/test_table.py::test_a_project_key_that_loads` | 3.1 |
| core/table: The neon try is given its project | A probe of a Neon key | `tests/unit/test_table.py::test_a_probe_of_a_neon_key` | 3.1 |
| core/table: The neon try is given its project | A Neon probe without its project | `tests/unit/test_table.py::test_a_neon_probe_without_its_project` | 3.1 |
| core/table: The table declares a role password | A role password with a misspelt field | `tests/unit/test_table.py::test_a_role_password_with_a_misspelt_field` | 3.3 |
| core/table: The table declares a role password | A first role without its database | `tests/unit/test_table.py::test_a_first_role_without_its_database` | 3.3 |
| core/table: A database role is a plain identifier | A role that would end a statement | `tests/unit/test_table.py::test_a_role_that_would_end_a_statement` | 3.3 |
| core/table: A database role is a plain identifier | A first role with a capital letter | `tests/unit/test_table.py::test_a_first_role_with_a_capital_letter` | 3.3 |
| core/table: The targets of a role password have one of two shapes | A password line and a URL line | `tests/unit/test_table.py::test_a_password_line_and_a_url_line` | 3.3 |
| core/table: The targets of a role password have one of two shapes | A password line without its host | `tests/unit/test_table.py::test_a_password_line_without_its_host` | 3.3 |
| core/table: The targets of a role password have one of two shapes | A URL line of another user | `tests/unit/test_table.py::test_a_url_line_of_another_user` | 3.3 |
| core/table: The targets of a role password have one of two shapes | A line the copies of a store would get | `tests/unit/test_table.py::test_a_line_the_copies_of_a_store_would_get` | 3.3 |
| core/table: The table declares the Logfire types | A grant Logfire's keys do not have | `tests/unit/test_table.py::test_a_grant_logfire_s_keys_do_not_have` | 6.2 |
| core/table: The table declares the Logfire types | A Logfire key loads | `tests/unit/test_table.py::test_a_logfire_key_loads` | 6.2 |
| core/table: The table declares the Logfire types | A connection of another type | `tests/unit/test_table.py::test_a_logfire_provider_naming_a_connection_of_another_type` | 6.2 |
| core/table: The table declares the Logfire and Gemini tries | A probe of a Logfire token | `tests/unit/test_table.py::test_a_probe_of_a_logfire_token` | 6.3 |
| core/table: The table declares the Logfire and Gemini tries | A try with a field it does not take | `tests/unit/test_table.py::test_a_try_with_a_field_it_does_not_take` | 8.3 |
| core/table: The table declares the Gemini type | A Gemini key without its project | `tests/unit/test_table.py::test_a_gemini_key_without_its_project` | 8.3 |
| core/safety: An answer carries a JSON list read whole within its limit | A list | `tests/unit/test_safety.py::test_an_answer_carries_a_json_list_as_its_rows` | 6.1 |
| core/safety: An answer carries a JSON list read whole within its limit | An empty list | `tests/unit/test_safety.py::test_an_empty_list_is_rows_and_not_none` | 6.1 |
| core/safety: An answer carries a JSON list read whole within its limit | No list | `tests/unit/test_safety.py::test_an_answer_that_is_no_list_carries_no_rows` | 6.1 |
| core/safety: An answer carries a JSON list read whole within its limit | A list longer than the limit | `tests/unit/test_safety.py::test_a_list_longer_than_the_limit_carries_no_rows` | 6.1 |
