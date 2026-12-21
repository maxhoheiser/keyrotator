# Tasks

Every task needs 01 and 02 on `main`. 02's task 2.1 delivers the clock (`safety.Clock`, `safety.SystemClock`,
`Seams.clock`, the fake clock and the `seams` fixture), which `cli.console` alone fills with `SystemClock()`; no task
of 07 adds a part of it, and 06 is no dependency (design.md Decision 12). Tests follow docs/TESTING.md: under
`tests/unit`, marked `unit`, with a fake `ask` handed to the store and the try in place of `safety.ask` (their `ask`
field, 01's design, Decision 3) that records each request (URL, headers, the GraphQL document and its variables) and
answers from the fixtures of 1.1, 02's fake clock of `tests/unit/keytable.py`, whose `sleep` moves `now`, records each
pause and returns at once, handed in through 02's `seams` fixture of `tests/unit/conftest.py`, a fake keychain holding
a generated token, a fake process runner that fails the test if a process is started, and value files, templates and
a ledger under `tmp_path`; never a real value file, the ledger, the keychain or Railway, and no network. Every test of
a path that handles a value asserts that the captured output, the log and any exception hold none of the values it
generated. The tests of `tests/unit/test_railway_store.py` carry the prefix of the task that writes them (`read`,
`sealed`, `holders`, `write`, `plan`, `restart`, `push`, `try`), and each Verify runs the node ids of its rows in the
Scenario coverage table, so a missing test fails it, beside the parametrized tests it names for a requirement's
clauses that no scenario states. One commit per task, each passing
`make lint && uv run pytest tests/unit -q && make specs`.

## 1. Documented answers

- [ ] 1.1 Record in VENDOR-FACTS §3, each with its URL, what design.md's table "Vendor facts used" marks 1.1: the
      `deployments` query, its input, `edges { node { id status createdAt } }`, the ten statuses and the collection's
      `after`, `before`, `last` and `pageInfo` with whatever fields it shows (manage-deployments guide and collection;
      Q1); `serviceInstanceRedeploy` selecting nothing (collection; Q2); a denied query answering `200` with `errors`
      of `message`, `extensions.code` and `traceId`, and `400` for a malformed request (public-API reference);
      `projectToken` and `me` (reference); `project(id)` (projects guide); a sealed variable updated through the
      dashboard's menu and not the Raw Editor, and "not copied over when creating PR environments" (variables guide),
      beside what the environments guides say of pull-request environments, read again for Q3. Copy the documented
      answers into `tests/unit/fixtures/railway/` (`variables.json` after the variables guide's example,
      `variables_sealed.json` with one `null`, `upsert.json`, `upsert_false.json`, `redeploy.json`, `error.json` in
      the reference's error shape with a neutral `extensions.code`, `deployments.json` after the deployments guide's
      example, `project_token.json`, `project.json`), names neutral, each listed in
      `tests/unit/fixtures/railway/README.md` with its VENDOR-FACTS §3 entry; write
      `test_fixtures_parse_and_match_their_readme`.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_fixtures_parse_and_match_their_readme -q`: every
      file parses and holds what its README line names; `grep -n "fixtures/railway\|deployments(input\|extensions.code"
      docs/VENDOR-FACTS.md` finds the records.

## 2. The types in the table

- [ ] 2.1 Register the models of the store `railway`, the connection `railway` and the try `railway` in
      `keyrotator/table.py`; add `keyrotator/stores/railway.py` with `RailwayStore` (`label`, `restarts`,
      `production`, an empty `copies()`, the required `ask` and `clock` fields, which the `railway` case this task
      adds to 02's `store_of` fills with the `Context`'s `ask` and clock) and the keychain connection with its
      `token_type` and its missing-item line (design.md Decisions 1, 9, 12). Nothing of `safety`, `Seams` or `cli`
      changes: the clock is 02's. Until its task builds it, each operation raises `Failure("<operation> of a Railway
      store is not built yet")`, `holders` raises the `Failure` naming Q1, and the `railway` try raises
      `Failure("the railway try is not built yet")` (Decision 7, "Until each task builds it");
      `test_unbuilt_operations_raise` pins all three, each a `Failure`, and each later task drops its operation from
      it.
      Verify: `uv run pytest tests/unit/test_table.py::test_railway_place_loads
      tests/unit/test_table.py::test_railway_place_without_its_service
      tests/unit/test_table.py::test_railway_place_names_a_connection_of_another_type
      tests/unit/test_table.py::test_railway_token_type_railway_does_not_document
      tests/unit/test_table.py::test_railway_by_hand_token_with_its_try
      tests/unit/test_table.py::test_railway_project_try_without_its_environment
      tests/unit/test_table.py::test_railway_workspace_try_that_names_an_environment
      tests/unit/test_railway_store.py::test_keychain_an_empty_keychain
      tests/unit/test_railway_store.py::test_unbuilt_operations_raise -q`: the seven scenarios of this change's
      core/table requirements, each refusal naming its path, the scenario "An empty keychain" and the stubs.

## 3. The store

- [ ] 3.1 Add the request path (endpoint, header by token type, no redirect; Decision 2), the failure rule of Decision
      8, and `holds` (Decision 5). Add `test_read_prune_waits_while_deployments_are_not_read`: a line `holds`
      proves, and `prune` of its by-hand key, with two records, prints `NOTHING ENDED` naming Q1.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_read_an_account_token
      tests/unit/test_railway_store.py::test_read_a_project_token
      tests/unit/test_railway_store.py::test_read_a_redirect_to_another_host
      tests/unit/test_railway_store.py::test_read_the_same_value
      tests/unit/test_railway_store.py::test_read_another_value
      tests/unit/test_railway_store.py::test_read_a_name_railway_lacks
      tests/unit/test_railway_store.py::test_read_a_status_outside_2xx_without_errors
      tests/unit/test_railway_store.py::test_read_no_answer
      tests/unit/test_railway_store.py::test_read_an_answer_that_cannot_be_read
      tests/unit/test_railway_store.py::test_read_prune_waits_while_deployments_are_not_read -q`: their scenarios
      through 01's `verify` and `prune`; the query sent carries `unrendered: true`.
- [ ] 3.2 Add `get_secrets` and the sealed line of `holds` (Decisions 5 and 6).
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_sealed_name_is_left_out
      tests/unit/test_railway_store.py::test_sealed_verify_of_a_sealed_variable -q`: "A sealed name is left out" and
      "Verify of a sealed variable" through 01's `verify` and `prune`.
- [ ] 3.3 Add `holders` (Decision 7): the `deployments` query of the newest 100, the terminal states, the comparison
      at `seen` plus one second, and the checks in their order (unreadable, not newest first, the holders, no REMOVED
      deployment where none is named). Delete `test_read_prune_waits_while_deployments_are_not_read` and drop
      `holders` from `test_unbuilt_operations_raise`.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_holders_a_deployment_from_before
      tests/unit/test_railway_store.py::test_holders_within_the_second_the_store_was_seen
      tests/unit/test_railway_store.py::test_holders_a_crashed_and_a_building_deployment_from_before
      tests/unit/test_railway_store.py::test_holders_a_status_the_guide_does_not_list
      tests/unit/test_railway_store.py::test_holders_only_deployments_from_after
      tests/unit/test_railway_store.py::test_holders_a_page_without_a_removed_deployment
      tests/unit/test_railway_store.py::test_holders_an_answer_that_is_not_newest_first
      tests/unit/test_railway_store.py::test_holders_an_entry_without_a_creation_time
      tests/unit/test_railway_store.py::test_holders_a_deployments_answer_that_cannot_be_read
      tests/unit/test_railway_store.py::test_holders_an_entry_without_an_id_or_a_status -q`: their scenarios
      on `deployments.json` and answers built from it, each that names or fails through 01's `prune`, which ends
      nothing; the last, parametrized over an entry without `id`, one without `status` and one whose `status` is no
      string, fails each with "Railway's answer to deployments cannot be read".
- [ ] 3.4 Add `sync_secrets` (Decision 3) with the upsert's failures and the code rule of Decision 8.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_write_a_pair_in_one_upsert
      tests/unit/test_railway_store.py::test_write_railway_answers_false
      tests/unit/test_railway_store.py::test_write_an_error_that_repeats_a_multi_line_value
      tests/unit/test_railway_store.py::test_write_a_code_that_is_no_plain_word
      tests/unit/test_railway_store.py::test_write_a_code_that_is_a_line_of_a_value
      tests/unit/test_railway_store.py::test_write_a_code_that_is_the_token
      tests/unit/test_railway_store.py::test_write_over_the_rate_limit
      tests/unit/test_railway_store.py::test_write_an_upsert_answered_without_its_field
      tests/unit/test_railway_store.py::test_write_over_the_rate_limit_with_a_header_missing -q`: their scenarios
      through 01's `push`; no input ever holds `replace`, and no second request follows a failure. Of the last two,
      the first answers `200` with a `data` object without `variableCollectionUpsert` and asserts what "Railway
      answers false" asserts; the second, parametrized over `Retry-After` alone, `X-RateLimit-Limit` alone and
      neither, asserts the line of Decision 8 with each missing header's part left out, and one upsert sent.
- [ ] 3.5 Add `plan` and `apply` (Decisions 3, 5 and 6), `plan` written in `stores/railway.py`, importing nothing of
      `stores/scalingo.py`.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_plan_of_a_service_file
      tests/unit/test_railway_store.py::test_plan_update_of_a_sealed_variable -q`: "The plan of a service file" and
      "Update of a sealed variable" through 01's `update`.
- [ ] 3.6 Add `restart` (Decision 4): `clock.sleep(2)`, then one `serviceInstanceRedeploy`, `false` or a missing field
      read as not redeployed; drop `restart` from `test_unbuilt_operations_raise`, which keeps the try alone.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_restart_a_service_place
      tests/unit/test_railway_store.py::test_restart_a_redeploy_railway_refuses
      tests/unit/test_railway_store.py::test_restart_railway_answers_the_redeploy_false
      tests/unit/test_railway_store.py::test_push_overwrite_does_not_answer_for_production
      tests/unit/test_railway_store.py::test_push_nothing_secret_is_shown
      tests/unit/test_railway_store.py::test_restart_a_redeploy_answered_without_its_field -q`: their scenarios
      through 01's `push`, `verify` and `prune`, with their exit codes; in "A service place" the fake clock records one
      pause of 2 seconds before the redeploy, which follows the upsert; the last answers the redeploy `200` with a
      `data` object without `serviceInstanceRedeploy` and asserts what "Railway answers the redeploy false" asserts.

## 4. The try

- [ ] 4.1 Add the `railway` try in `keyrotator/tries.py` (Decision 11); delete `test_unbuilt_operations_raise`, now
      that the store and the try are built.
      Verify: `uv run pytest tests/unit/test_railway_store.py::test_try_a_token_of_its_project_and_environment
      tests/unit/test_railway_store.py::test_try_a_token_of_another_environment
      tests/unit/test_railway_store.py::test_try_a_token_railway_refuses
      tests/unit/test_railway_store.py::test_try_a_code_that_is_the_token
      tests/unit/test_railway_store.py::test_try_a_workspace_token_that_reads_its_project
      tests/unit/test_railway_store.py::test_try_a_by_hand_railway_token_through_its_life
      tests/unit/test_railway_store.py::test_try_an_account_token_that_reads_its_project -q`: their scenarios; the
      by-hand test runs `check`, `rotate`, `push`, `verify` and `prune` in turn on a table whose `by-hand` key fills
      `RAILWAY_TOKEN` in a file without a store, asserts that each exits 0, that `check` sent exactly one request
      (`projectToken`, as `Project-Access-Token`), and that no request names `projectTokenCreate`,
      `projectTokenDelete`, `apiTokenCreate` or `apiTokenDelete`; the account test is "A workspace token that reads
      its project" with `token_type = "account"`; no try request is the `variables` query.

## 5. Documents

- [ ] 5.1 Update the documents this change makes true: ARCHITECTURE §3 (the fields of `stores/railway.py`, `clock`
      among them, the `railway` connection and the `railway` try in `tries.py`; `providers/railway.py` named as
      MAX-17's), §5.2 (a Railway place beside the example), §12 (OQ-4's "Blocks" cell from 07 to MAX-17; Q3 and the
      references of other services as documented limits with "none (a documented limit)"; Q4 to Q6 of design.md as
      open questions with the next free numbers, "Blocks" none, "How it is answered" naming 10's tasks as design.md's
      Open Questions do: Q4 by 3.4, Q5 by 6.1's `sealed`, Q6 by 6.1's `deployments` and 3.4, each recorded by 7.13);
      AGENTS.md Code Structure (the module, its tests and fixtures); CHANGELOG `## Unreleased` / `### Added` (the
      Railway store, connection and try). §4, §13 and TESTING §1 name the clock already (02's task 5.1), and 07
      changes none of them.
      Verify: `grep -n -i "railway" docs/ARCHITECTURE.md AGENTS.md CHANGELOG.md` finds each; `grep -n "MAX-17"
      docs/ARCHITECTURE.md` finds the OQ-4 row; `grep -n "REMOVED" docs/ARCHITECTURE.md` finds Q6's row;
      `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 5.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/railway: Requests go to Railway's GraphQL endpoint with the header of the token's type | An account token | `tests/unit/test_railway_store.py::test_read_an_account_token` | 3.1 |
| connectors/railway: Requests go to Railway's GraphQL endpoint with the header of the token's type | A project token | `tests/unit/test_railway_store.py::test_read_a_project_token` | 3.1 |
| connectors/railway: No request follows a redirect | A redirect to another host | `tests/unit/test_railway_store.py::test_read_a_redirect_to_another_host` | 3.1 |
| connectors/railway: Neither the token nor a value is shown | Nothing secret is shown | `tests/unit/test_railway_store.py::test_push_nothing_secret_is_shown` | 3.6 |
| connectors/railway: A missing Railway token says how one is stored | An empty keychain | `tests/unit/test_railway_store.py::test_keychain_an_empty_keychain` | 2.1 |
| connectors/railway: A push sets every line in one upsert that deploys nothing | A pair in one upsert | `tests/unit/test_railway_store.py::test_write_a_pair_in_one_upsert` | 3.4 |
| connectors/railway: An upsert Railway answers false fails | Railway answers false | `tests/unit/test_railway_store.py::test_write_railway_answers_false` | 3.4 |
| connectors/railway: A push redeploys the place's service once, after a pause | A service place | `tests/unit/test_railway_store.py::test_restart_a_service_place` | 3.6 |
| connectors/railway: A push redeploys the place's service once, after a pause | A redeploy Railway refuses | `tests/unit/test_railway_store.py::test_restart_a_redeploy_railway_refuses` | 3.6 |
| connectors/railway: A push redeploys the place's service once, after a pause | Railway answers the redeploy false | `tests/unit/test_railway_store.py::test_restart_railway_answers_the_redeploy_false` | 3.6 |
| connectors/railway: holds proves the value Railway holds | The same value | `tests/unit/test_railway_store.py::test_read_the_same_value` | 3.1 |
| connectors/railway: holds proves the value Railway holds | Another value | `tests/unit/test_railway_store.py::test_read_another_value` | 3.1 |
| connectors/railway: holds proves the value Railway holds | A name Railway lacks | `tests/unit/test_railway_store.py::test_read_a_name_railway_lacks` | 3.1 |
| connectors/railway: get_secrets answers the values that are not sealed | A sealed name is left out | `tests/unit/test_railway_store.py::test_sealed_name_is_left_out` | 3.2 |
| connectors/railway: A sealed variable is never proven | Verify of a sealed variable | `tests/unit/test_railway_store.py::test_sealed_verify_of_a_sealed_variable` | 3.2 |
| connectors/railway: A sealed variable is never proven | Update of a sealed variable | `tests/unit/test_railway_store.py::test_plan_update_of_a_sealed_variable` | 3.5 |
| connectors/railway: An update sets only what differs | The plan of a service file | `tests/unit/test_railway_store.py::test_plan_of_a_service_file` | 3.5 |
| connectors/railway: holders names the deployments from before that may still run | A deployment from before | `tests/unit/test_railway_store.py::test_holders_a_deployment_from_before` | 3.3 |
| connectors/railway: holders names the deployments from before that may still run | Within the second the store was seen | `tests/unit/test_railway_store.py::test_holders_within_the_second_the_store_was_seen` | 3.3 |
| connectors/railway: holders names the deployments from before that may still run | A crashed and a building deployment from before | `tests/unit/test_railway_store.py::test_holders_a_crashed_and_a_building_deployment_from_before` | 3.3 |
| connectors/railway: holders names the deployments from before that may still run | A status the guide does not list | `tests/unit/test_railway_store.py::test_holders_a_status_the_guide_does_not_list` | 3.3 |
| connectors/railway: holders names the deployments from before that may still run | Only deployments from after | `tests/unit/test_railway_store.py::test_holders_only_deployments_from_after` | 3.3 |
| connectors/railway: holders fails where it cannot tell | A page without a removed deployment | `tests/unit/test_railway_store.py::test_holders_a_page_without_a_removed_deployment` | 3.3 |
| connectors/railway: holders fails where it cannot tell | An answer that is not newest first | `tests/unit/test_railway_store.py::test_holders_an_answer_that_is_not_newest_first` | 3.3 |
| connectors/railway: holders fails where it cannot tell | An entry without a creation time | `tests/unit/test_railway_store.py::test_holders_an_entry_without_a_creation_time` | 3.3 |
| connectors/railway: holders fails where it cannot tell | A deployments answer that cannot be read | `tests/unit/test_railway_store.py::test_holders_a_deployments_answer_that_cannot_be_read` | 3.3 |
| connectors/railway: A failed call is named without an error's message | An error that repeats a multi-line value | `tests/unit/test_railway_store.py::test_write_an_error_that_repeats_a_multi_line_value` | 3.4 |
| connectors/railway: A failed call is named without an error's message | A code that is no plain word | `tests/unit/test_railway_store.py::test_write_a_code_that_is_no_plain_word` | 3.4 |
| connectors/railway: A failed call is named without an error's message | A code that is a line of a value | `tests/unit/test_railway_store.py::test_write_a_code_that_is_a_line_of_a_value` | 3.4 |
| connectors/railway: A failed call is named without an error's message | A code that is the token | `tests/unit/test_railway_store.py::test_write_a_code_that_is_the_token` | 3.4 |
| connectors/railway: A failed call is named without an error's message | A status outside 2xx without errors | `tests/unit/test_railway_store.py::test_read_a_status_outside_2xx_without_errors` | 3.1 |
| connectors/railway: A call without a readable answer names the operation alone | No answer | `tests/unit/test_railway_store.py::test_read_no_answer` | 3.1 |
| connectors/railway: A call without a readable answer names the operation alone | An answer that cannot be read | `tests/unit/test_railway_store.py::test_read_an_answer_that_cannot_be_read` | 3.1 |
| connectors/railway: Over the rate limit the call names when Railway takes requests again | Over the rate limit | `tests/unit/test_railway_store.py::test_write_over_the_rate_limit` | 3.4 |
| connectors/railway: A place marked production is a store of production | Overwrite does not answer for production | `tests/unit/test_railway_store.py::test_push_overwrite_does_not_answer_for_production` | 3.6 |
| connectors/railway: The railway try proves a project token by its project and environment | A token of its project and environment | `tests/unit/test_railway_store.py::test_try_a_token_of_its_project_and_environment` | 4.1 |
| connectors/railway: The railway try proves a project token by its project and environment | A token of another environment | `tests/unit/test_railway_store.py::test_try_a_token_of_another_environment` | 4.1 |
| connectors/railway: The railway try proves a project token by its project and environment | A token Railway refuses | `tests/unit/test_railway_store.py::test_try_a_token_railway_refuses` | 4.1 |
| connectors/railway: The railway try proves a project token by its project and environment | A token Railway echoes as the code | `tests/unit/test_railway_store.py::test_try_a_code_that_is_the_token` | 4.1 |
| connectors/railway: The railway try proves an account or workspace token by its project | A workspace token that reads its project | `tests/unit/test_railway_store.py::test_try_a_workspace_token_that_reads_its_project` | 4.1 |
| connectors/railway: keyrotator issues no Railway token | A by-hand Railway token through its life | `tests/unit/test_railway_store.py::test_try_a_by_hand_railway_token_through_its_life` | 4.1 |
| core/table: The table declares a Railway place | A Railway place loads | `tests/unit/test_table.py::test_railway_place_loads` | 2.1 |
| core/table: The table declares a Railway place | A place without its service | `tests/unit/test_table.py::test_railway_place_without_its_service` | 2.1 |
| core/table: The table declares a Railway place | A place names a connection of another type | `tests/unit/test_table.py::test_railway_place_names_a_connection_of_another_type` | 2.1 |
| core/table: The table declares a Railway connection | A token type Railway does not document | `tests/unit/test_table.py::test_railway_token_type_railway_does_not_document` | 2.1 |
| core/table: The table declares a Railway try | A by-hand Railway token with its try | `tests/unit/test_table.py::test_railway_by_hand_token_with_its_try` | 2.1 |
| core/table: The table declares a Railway try | A project try without its environment | `tests/unit/test_table.py::test_railway_project_try_without_its_environment` | 2.1 |
| core/table: The table declares a Railway try | A workspace try that names an environment | `tests/unit/test_table.py::test_railway_workspace_try_that_names_an_environment` | 2.1 |
