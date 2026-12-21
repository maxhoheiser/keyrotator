# Tasks

Every task needs 01 and 02 on `main`. Tests follow docs/TESTING.md: under `tests/unit`, marked `unit`, credential-free,
with the seams handed at construction (never patched): a fake `ask` that records each request (method, URL, headers,
body) and answers from the fixtures of 1.1, a fake keychain holding a generated token, a fake process runner that
fails the test if any process is started, and the fake clock of 1.2, whose `sleep` moves `now` and records the pause
(no real sleep); value files, templates and a ledger under `tmp_path`; never a real value file, the ledger, the
keychain or Scalingo, and no network. A fixture's value placeholders (`<token>`, `<value>`) are filled with values the
test generates. Every test of a path that handles a value asserts that the captured output, the log and any
exception hold none of the values it generated. A ported hausmeister test keeps its name and its assertion, with the
neutral names and the changes design.md Decision 15 lists, and nothing else changed. A test that runs a step builds
its `Config` in Python with `ScalingoStore`, `ScalingoToken` and `ScalingoConnection` made with the fakes, and calls
01's `steps.dispatch`. Each task is verified by the node IDs it lists, so a missing test fails the run. One commit per
task, each passing `make lint && uv run pytest tests/unit -q && make specs`.

## 1. Documented answers and the clock

- [ ] 1.1 Record in VENDOR-FACTS §4 every fact of design.md's Vendor facts that §4 lacks, each with its URL or its
      permalink at the pinned commit: the containers' call and fields, the review apps' call and fields, the
      envelopes of the variables, the `PUT`, the operation and the tokens, the limits of a name and a value, that none
      of the four lists names pagination and the Go client reads none by page, the `Location`'s documented form and how
      the CLI follows it, the `POST /tokens` example's sign-in beside the Go client's bearer, and that nothing is
      documented for a deleted token's id; replace the "Different mechanism" note of the cross-check with the REST
      calls. Copy the documented examples into `tests/unit/fixtures/scalingo/`: `exchange.json`, `variables.json`,
      `variables_set.json`, `containers.json`, `operation_pending.json`, `operation_error.json`, `review_apps.json`,
      `tokens.json` (without the example's trailing commas), `token_created.json`; and build `operation_running.json`
      and `operation_done.json` from the documented operation object with the documented status, marked BUILT. Every
      value and token becomes a placeholder named by its role; names are neutral. `tests/unit/fixtures/scalingo/README.md`
      lists each file with its VENDOR-FACTS §4 entry and URL, and what was changed.
      Verify: `uv run pytest tests/unit/test_scalingo_fixtures.py::test_every_fixture_parses_and_names_its_source tests/unit/test_scalingo_fixtures.py::test_no_fixture_holds_a_value -q`;
      `grep -n "scm_repo_link/review_apps\|/ps\|operation_waiter" docs/VENDOR-FACTS.md` finds the records.
- [ ] 1.2 Add `safety.Clock` (`now()`, aware UTC; `sleep(seconds)`) and `safety.SystemClock` (design.md Decision 3),
      and the fake clock to `tests/unit/keytable.py`. Record the fourth seam: a decision-log entry in ARCHITECTURE §13
      (2026-12-19, change 06, §4: time is a seam handed at construction, because the Scalingo connection renews its
      bearer and the store polls a restart, and no test may sleep or patch), §4 and §3's `safety.py` line corrected,
      and TESTING §1 naming the clock among the seams.
      Verify: `uv run pytest tests/unit/test_safety.py::test_the_system_clock_answers_an_aware_utc_time -q`;
      `grep -n "Clock" docs/ARCHITECTURE.md docs/TESTING.md` finds §3, §4, §13 and TESTING §1.

## 2. The connection

- [ ] 2.1 Add `connections.scalingo_exchange` and `connections.ScalingoConnection` (`secret()`, `bearer()`, the
      renewal after 50 minutes by the clock, the missing item's `made_by`; design.md Decision 2).
      Verify: `uv run pytest tests/unit/test_scalingo_connection.py::test_a_bearer_of_50_minutes_is_exchanged_again tests/unit/test_scalingo_connection.py::test_an_empty_keychain_says_where_a_scalingo_token_is_made tests/unit/test_scalingo_connection.py::test_the_exchange_sends_the_token_as_the_password_of_basic tests/unit/test_scalingo_connection.py::test_a_bearer_younger_than_50_minutes_is_kept tests/unit/test_scalingo_connection.py::test_the_connection_keeps_its_token_and_bearer_out_of_its_repr -q`.
      The first two are the scenarios "A bearer of 50 minutes is exchanged again" and "An empty keychain"; the second
      replaces hausmeister's `test_an_account_without_a_login_stops_before_its_cli_is_asked`.

## 3. The store's reads

- [ ] 3.1 Add `stores/scalingo.py` with `ScalingoStore(app, region, connection, production, ask, clock)`: `label`,
      `restarts`, `production`, the one request path (the region's base, the connection's bearer, no redirect, every
      status outside `2xx` named and a `429` with the limit, no retry; Decision 12), the variables read once until a
      write (Decision 6), an answer it cannot read or with a further page failing (Decision 5), `get_secrets`, `holds`
      and `plan` (Decision 5).
      Verify: `uv run pytest tests/unit/test_scalingo_store.py::test_a_refused_exchange tests/unit/test_scalingo_store.py::test_the_same_value tests/unit/test_scalingo_store.py::test_another_value tests/unit/test_scalingo_store.py::test_variables_it_cannot_read_are_a_failure tests/unit/test_scalingo_store.py::test_variables_with_a_further_page_are_a_failure tests/unit/test_scalingo_store.py::test_a_refusal_names_the_call_and_the_status tests/unit/test_scalingo_store.py::test_only_what_the_application_lacks_or_holds_differently_is_set tests/unit/test_scalingo_store.py::test_a_quoted_line_is_the_value_the_application_holds -q`.
- [ ] 3.2 Add `copies()`: the review apps read once, one `ScalingoStore` per entry of the application, `production`
      false, an answer other than a `200` with the list failing (Decision 8), each name quoted as one path segment
      (Decision 1).
      Verify: `uv run pytest tests/unit/test_scalingo_store.py::test_the_review_apps_of_an_application_are_its_copies tests/unit/test_scalingo_store.py::test_an_application_without_review_apps_has_no_copy tests/unit/test_scalingo_store.py::test_the_review_apps_of_another_application_are_not_its_copies tests/unit/test_scalingo_store.py::test_review_apps_it_cannot_read_are_a_failure tests/unit/test_scalingo_store.py::test_only_a_place_marked_production_is_a_store_of_production tests/unit/test_scalingo_store.py::test_a_review_app_name_is_quoted_as_one_path_segment -q`.
- [ ] 3.3 Add the containers (read once until a restart, `<type>-<type_index>` and `created_at`, the earlier start
      of a name listed twice, an answer it cannot read failing) and `holders` with its advice (Decision 9).
      Verify: `uv run pytest tests/unit/test_scalingo_store.py::test_a_container_is_its_name_and_the_time_it_started tests/unit/test_scalingo_store.py::test_a_container_that_is_listed_twice_counts_with_its_earlier_start tests/unit/test_scalingo_store.py::test_a_container_that_started_before_the_application_held_a_key_holds_the_old_one tests/unit/test_scalingo_store.py::test_every_container_started_after tests/unit/test_scalingo_store.py::test_a_place_of_the_secnumcloud_region -q`.

## 4. The store's writes and its restart

- [ ] 4.1 Add `sync_secrets` and `apply` (one `PUT`, the answer's body neither kept nor printed; Decision 4); a write
      forgets the variables read (Decision 6).
      Verify: `uv run pytest tests/unit/test_scalingo_store.py::test_over_the_limit tests/unit/test_scalingo_store.py::test_a_read_after_a_write tests/unit/test_scalingo_store.py::test_a_push_sets_its_lines_in_one_put tests/unit/test_scalingo_store.py::test_update_sets_only_the_changed_lines -q`.
- [ ] 4.2 Add `restart` (`NothingRuns` before any `POST`, the operation id from the `Location`'s last segment, the
      operation read every 5 seconds for at most 180 by the clock, the reasons of Decision 7, the error masked and cut;
      a restart forgets the containers read). The store now offers every operation of 01's `Store`, so its scenarios
      run through 01's steps too.
      Verify, the store alone: `uv run pytest tests/unit/test_scalingo_store.py::test_a_restart_waits_until_its_operation_is_done tests/unit/test_scalingo_store.py::test_a_location_on_another_host tests/unit/test_scalingo_store.py::test_a_relative_location tests/unit/test_scalingo_store.py::test_no_operation_to_follow tests/unit/test_scalingo_store.py::test_an_application_without_a_container_is_not_restarted_and_says_why tests/unit/test_scalingo_store.py::test_containers_it_cannot_read_are_a_failure_and_no_empty_application tests/unit/test_scalingo_store.py::test_the_operation_s_error_is_masked_and_cut -q`;
      through 01's steps: `uv run pytest tests/unit/test_scalingo_store.py::test_a_pair_in_one_call tests/unit/test_scalingo_store.py::test_a_push_names_an_application_it_restarted tests/unit/test_scalingo_store.py::test_the_operation_ends_in_error tests/unit/test_scalingo_store.py::test_a_restart_whose_operation_does_not_end_in_time_is_named tests/unit/test_scalingo_store.py::test_a_push_names_an_application_without_a_container_and_fails_nothing tests/unit/test_scalingo_store.py::test_a_line_that_is_not_copied tests/unit/test_scalingo_store.py::test_overwrite_does_not_answer_for_production tests/unit/test_scalingo_store.py::test_two_keys_of_one_place tests/unit/test_scalingo_store.py::test_one_exchange_serves_a_run tests/unit/test_scalingo_store.py::test_nothing_secret_is_shown -q`.
      The keys of the step tests have a fake provider (TESTING §1), so no token call is made before section 5.
      Each step test asserts the scenario's THEN: the exit status, the lines printed and the requests the fake `ask`
      recorded (for "No container": the `PUT`, no `/restart`, exit 0; for "The operation ends done": two operation
      reads 5 seconds apart, exit 0; for "The operation does not end in time": no read after 180 seconds, exit 1).

## 5. The token provider

- [ ] 5.1 Add `providers/scalingo.py` with `ScalingoToken(connection, region, reaches, never, ask)`: `scope`,
      `list_credentials` and `revoke_credentials` (`204` ends, `404` counts as ended; Decision 10). Port
      `test_a_token_is_deleted_by_its_id` without its `404` assertion, which `test_a_token_already_gone` replaces.
      Verify: `uv run pytest tests/unit/test_scalingo_token.py::test_the_tokens_of_the_account_are_listed_by_name_and_date tests/unit/test_scalingo_token.py::test_a_token_is_deleted_by_its_id tests/unit/test_scalingo_token.py::test_a_token_already_gone tests/unit/test_scalingo_token.py::test_tokens_it_cannot_read_are_a_failure tests/unit/test_scalingo_token.py::test_without_a_terminal_the_connection_is_not_read tests/unit/test_scalingo_token.py::test_a_connection_scalingo_refuses_stops_before_any_token_request -q`.
      The last two replace hausmeister's `test_without_a_terminal_no_login_is_read`,
      `test_a_cli_signed_in_as_another_account_stops_before_any_request` and `test_a_login_file_of_another_layout_is_refused`.
- [ ] 5.2 Add `check_active_credentials` (the held token's exchange, then `reaches` and `never`; Decision 10).
      Verify: `uv run pytest tests/unit/test_scalingo_token.py::test_a_token_is_proven_by_the_applications_it_reaches tests/unit/test_scalingo_token.py::test_the_owner_s_token_fails_because_it_reaches_the_other_side tests/unit/test_scalingo_token.py::test_a_token_that_misses_an_application_of_its_own_fails tests/unit/test_scalingo_token.py::test_a_token_scalingo_refuses_is_named_by_the_status -q`.
- [ ] 5.3 Add `issue_credentials` (the connection's bearer, no one-time code, the way by hand on a refusal; Decisions
      10 and 11). The provider now offers every operation of 01's `Provider`, so its scenarios run through 01's
      `rotate`, `list`, `check` and `prune`.
      Verify: `uv run pytest tests/unit/test_scalingo_token.py::test_a_new_token_is_made_with_the_bearer_of_its_connection tests/unit/test_scalingo_token.py::test_a_refused_new_token_names_the_way_by_hand tests/unit/test_scalingo_token.py::test_rotate_leaves_the_earlier_token_alone tests/unit/test_scalingo_token.py::test_only_a_token_named_after_its_key_is_the_key_s_own tests/unit/test_scalingo_token.py::test_no_token_is_shown -q`.

## 6. The try

- [ ] 6.1 Add `providers.scalingo.ScalingoTry(ask)` (Decision 13).
      Verify: `uv run pytest tests/unit/test_scalingo_token.py::test_scalingo_gets_the_token_as_the_password_of_basic tests/unit/test_scalingo_token.py::test_scalingo_refusing_the_token_is_a_failure -q`.

## 7. The types in the table

- [ ] 7.1 Register in `keyrotator/table.py` the store `scalingo`, the connection `scalingo`, the provider
      `scalingo-token` and the try `scalingo` as 02's registry takes a type (an entry model, its union member, its case;
      design.md Decisions 1, 2, 10, 13, 14): each case builds its connector with the one connection object of its name,
      the table's `ask` and the table's clock. Add `clock: Clock` as a fourth required field of 02's seams, filled by
      `cli.main` with `SystemClock()` and by the tests' seams fixture with the fake clock.
      Verify: `uv run pytest tests/unit/test_table.py::test_a_scalingo_place_loads tests/unit/test_table.py::test_a_region_scalingo_does_not_list tests/unit/test_table.py::test_an_application_name_that_is_no_path_segment tests/unit/test_table.py::test_a_scalingo_place_of_a_connection_of_another_type tests/unit/test_table.py::test_a_field_the_scalingo_connection_does_not_take tests/unit/test_table.py::test_a_scalingo_token_key_without_the_applications_it_reaches tests/unit/test_table.py::test_a_scalingo_token_key_of_another_connection_or_region tests/unit/test_table.py::test_a_scalingo_token_kept_by_hand tests/unit/test_table.py::test_a_scalingo_token_of_no_key tests/unit/test_table.py::test_the_scalingo_types_round_trip tests/unit/test_table.py::test_the_stores_of_one_scalingo_connection_share_it -q`.

## 8. Documents

- [ ] 8.1 Update the documents this change makes true: ARCHITECTURE §3 (the fields of `stores/scalingo.py`,
      `providers/scalingo.py` and the `scalingo` connection in `connections.py`), §5.2 (a Scalingo place and its
      connection beside the example), §12 (OQ-7 answered on 2026-12-19: option (c), with (b) for an account with 2FA;
      design.md's Q1 and Q2 as new questions, numbered after the last, each blocking nothing and probed by the live
      suite); AGENTS.md Code Structure (the two modules, the connection, their tests and fixtures); CHANGELOG
      `## Unreleased` / `### Added` (the Scalingo store, connection, token provider and try).
      Verify: `grep -n "scalingo" docs/ARCHITECTURE.md AGENTS.md CHANGELOG.md` finds each; `grep -n "OQ-7" docs/ARCHITECTURE.md`
      shows the answer and its date; `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 8.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/scalingo: Requests go to Scalingo with a bearer of the connection | A place of the SecNumCloud region | `tests/unit/test_scalingo_store.py::test_a_place_of_the_secnumcloud_region` | 3.3 |
| connectors/scalingo: Requests go to Scalingo with a bearer of the connection | Nothing secret is shown | `tests/unit/test_scalingo_store.py::test_nothing_secret_is_shown` | 4.2 |
| connectors/scalingo: Requests go to Scalingo with a bearer of the connection | No token is shown | `tests/unit/test_scalingo_token.py::test_no_token_is_shown` | 5.3 |
| connectors/scalingo: The connection exchanges its token for a bearer of one hour | One exchange serves a run | `tests/unit/test_scalingo_store.py::test_one_exchange_serves_a_run` | 4.2 |
| connectors/scalingo: The connection exchanges its token for a bearer of one hour | A bearer of 50 minutes is exchanged again | `tests/unit/test_scalingo_connection.py::test_a_bearer_of_50_minutes_is_exchanged_again` | 2.1 |
| connectors/scalingo: The connection exchanges its token for a bearer of one hour | A refused exchange | `tests/unit/test_scalingo_store.py::test_a_refused_exchange` | 3.1 |
| connectors/scalingo: A missing Scalingo token says where one is made | An empty keychain | `tests/unit/test_scalingo_connection.py::test_an_empty_keychain_says_where_a_scalingo_token_is_made` | 2.1 |
| connectors/scalingo: A store reads each list once until it writes | Two keys of one place | `tests/unit/test_scalingo_store.py::test_two_keys_of_one_place` | 4.2 |
| connectors/scalingo: A store reads each list once until it writes | A read after a write | `tests/unit/test_scalingo_store.py::test_a_read_after_a_write` | 4.1 |
| connectors/scalingo: A push sets every line in one call | A pair in one call | `tests/unit/test_scalingo_store.py::test_a_pair_in_one_call` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | The operation ends done | `tests/unit/test_scalingo_store.py::test_a_push_names_an_application_it_restarted` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | The operation ends in error | `tests/unit/test_scalingo_store.py::test_the_operation_ends_in_error` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | The operation does not end in time | `tests/unit/test_scalingo_store.py::test_a_restart_whose_operation_does_not_end_in_time_is_named` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | A Location on another host | `tests/unit/test_scalingo_store.py::test_a_location_on_another_host` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | A relative Location | `tests/unit/test_scalingo_store.py::test_a_relative_location` | 4.2 |
| connectors/scalingo: A push restarts the application and waits for its operation | No operation to follow | `tests/unit/test_scalingo_store.py::test_no_operation_to_follow` | 4.2 |
| connectors/scalingo: Verify compares the value the application holds | The same value | `tests/unit/test_scalingo_store.py::test_the_same_value` | 3.1 |
| connectors/scalingo: Verify compares the value the application holds | Another value | `tests/unit/test_scalingo_store.py::test_another_value` | 3.1 |
| connectors/scalingo: Verify compares the value the application holds | Variables it cannot read | `tests/unit/test_scalingo_store.py::test_variables_it_cannot_read_are_a_failure` | 3.1 |
| connectors/scalingo: An update sets only what differs | Only what the application lacks or holds differently is set | `tests/unit/test_scalingo_store.py::test_only_what_the_application_lacks_or_holds_differently_is_set` | 3.1 |
| connectors/scalingo: An update sets only what differs | A quoted line is the value the application holds | `tests/unit/test_scalingo_store.py::test_a_quoted_line_is_the_value_the_application_holds` | 3.1 |
| connectors/scalingo: The review apps of an application are its copies | Two review apps | `tests/unit/test_scalingo_store.py::test_the_review_apps_of_an_application_are_its_copies` | 3.2 |
| connectors/scalingo: The review apps of an application are its copies | No review app | `tests/unit/test_scalingo_store.py::test_an_application_without_review_apps_has_no_copy` | 3.2 |
| connectors/scalingo: The review apps of an application are its copies | Review apps it cannot read | `tests/unit/test_scalingo_store.py::test_review_apps_it_cannot_read_are_a_failure` | 3.2 |
| connectors/scalingo: The review apps of an application are its copies | A line that is not copied | `tests/unit/test_scalingo_store.py::test_a_line_that_is_not_copied` | 4.2 |
| connectors/scalingo: Prune waits for a container that started before the application held the key | A container from before | `tests/unit/test_scalingo_store.py::test_a_container_that_started_before_the_application_held_a_key_holds_the_old_one` | 3.3 |
| connectors/scalingo: Prune waits for a container that started before the application held the key | Every container started after | `tests/unit/test_scalingo_store.py::test_every_container_started_after` | 3.3 |
| connectors/scalingo: Prune waits for a container that started before the application held the key | A container listed twice | `tests/unit/test_scalingo_store.py::test_a_container_that_is_listed_twice_counts_with_its_earlier_start` | 3.3 |
| connectors/scalingo: Prune waits for a container that started before the application held the key | Containers it cannot read | `tests/unit/test_scalingo_store.py::test_containers_it_cannot_read_are_a_failure_and_no_empty_application` | 4.2 |
| connectors/scalingo: An application with nothing running is no failure | No container | `tests/unit/test_scalingo_store.py::test_a_push_names_an_application_without_a_container_and_fails_nothing` | 4.2 |
| connectors/scalingo: A place marked production is a store of production | Overwrite does not answer for production | `tests/unit/test_scalingo_store.py::test_overwrite_does_not_answer_for_production` | 4.2 |
| connectors/scalingo: A place marked production is a store of production | A review app is no store of production | `tests/unit/test_scalingo_store.py::test_only_a_place_marked_production_is_a_store_of_production` | 3.2 |
| connectors/scalingo: Scalingo's limit and refusals are named, never retried | Over the limit | `tests/unit/test_scalingo_store.py::test_over_the_limit` | 4.1 |
| connectors/scalingo: A new token is issued with the bearer of the connection | A new token | `tests/unit/test_scalingo_token.py::test_a_new_token_is_made_with_the_bearer_of_its_connection` | 5.3 |
| connectors/scalingo: A new token is issued with the bearer of the connection | A refused new token names the way by hand | `tests/unit/test_scalingo_token.py::test_a_refused_new_token_names_the_way_by_hand` | 5.3 |
| connectors/scalingo: The account's tokens are listed by name and date | The tokens of the account | `tests/unit/test_scalingo_token.py::test_the_tokens_of_the_account_are_listed_by_name_and_date` | 5.1 |
| connectors/scalingo: The account's tokens are listed by name and date | Only a token named after its key is the key's own | `tests/unit/test_scalingo_token.py::test_only_a_token_named_after_its_key_is_the_key_s_own` | 5.3 |
| connectors/scalingo: A token is deleted by its id | A token is deleted by its id | `tests/unit/test_scalingo_token.py::test_a_token_is_deleted_by_its_id` | 5.1 |
| connectors/scalingo: A token is deleted by its id | A token already gone | `tests/unit/test_scalingo_token.py::test_a_token_already_gone` | 5.1 |
| connectors/scalingo: A token is proven by the applications it reaches | A token is proven by the applications it reaches | `tests/unit/test_scalingo_token.py::test_a_token_is_proven_by_the_applications_it_reaches` | 5.2 |
| connectors/scalingo: A token is proven by the applications it reaches | A token that reaches the other side | `tests/unit/test_scalingo_token.py::test_the_owner_s_token_fails_because_it_reaches_the_other_side` | 5.2 |
| connectors/scalingo: A token is proven by the applications it reaches | A token that misses an application of its own | `tests/unit/test_scalingo_token.py::test_a_token_that_misses_an_application_of_its_own_fails` | 5.2 |
| connectors/scalingo: A token is proven by the applications it reaches | A token Scalingo refuses | `tests/unit/test_scalingo_token.py::test_a_token_scalingo_refuses_is_named_by_the_status` | 5.2 |
| connectors/scalingo: A token is never renewed in place | Rotate leaves the earlier token alone | `tests/unit/test_scalingo_token.py::test_rotate_leaves_the_earlier_token_alone` | 5.3 |
| connectors/scalingo: The scalingo try exchanges the token and nothing else | Scalingo gets the token as the password of Basic | `tests/unit/test_scalingo_token.py::test_scalingo_gets_the_token_as_the_password_of_basic` | 6.1 |
| connectors/scalingo: The scalingo try exchanges the token and nothing else | Scalingo refusing the token is a failure | `tests/unit/test_scalingo_token.py::test_scalingo_refusing_the_token_is_a_failure` | 6.1 |
| core/table: The table declares a Scalingo place | A Scalingo place loads | `tests/unit/test_table.py::test_a_scalingo_place_loads` | 7.1 |
| core/table: The table declares a Scalingo place | A region Scalingo does not list | `tests/unit/test_table.py::test_a_region_scalingo_does_not_list` | 7.1 |
| core/table: The table declares a Scalingo place | An application name that is no path segment | `tests/unit/test_table.py::test_an_application_name_that_is_no_path_segment` | 7.1 |
| core/table: The table declares a Scalingo place | A connection of another type | `tests/unit/test_table.py::test_a_scalingo_place_of_a_connection_of_another_type` | 7.1 |
| core/table: The table declares a Scalingo connection | A field the connection does not take | `tests/unit/test_table.py::test_a_field_the_scalingo_connection_does_not_take` | 7.1 |
| core/table: The table declares a Scalingo token key | A token key without the applications it reaches | `tests/unit/test_table.py::test_a_scalingo_token_key_without_the_applications_it_reaches` | 7.1 |
| core/table: The table declares a Scalingo token key | A token key of another connection or region | `tests/unit/test_table.py::test_a_scalingo_token_key_of_another_connection_or_region` | 7.1 |
| core/table: The table declares the scalingo try | A Scalingo token kept by hand | `tests/unit/test_table.py::test_a_scalingo_token_kept_by_hand` | 7.1 |
| core/table: The table declares the scalingo try | A Scalingo token of no key | `tests/unit/test_table.py::test_a_scalingo_token_of_no_key` | 7.1 |
