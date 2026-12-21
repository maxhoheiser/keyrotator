# Tasks

Every task after 1.2 needs 01, 02, 07 and 10 on `main`; 04 may or may not be (design.md, Context). The probe (🖐 1.1)
and its record (1.2) come before any code: the record decides whether any later task starts (design.md, Decision 9),
and every task that depends on one of its answers is **Blocked** until 1.2 has recorded it.

Tests follow docs/TESTING.md: under `tests/unit`, marked `unit`, with a fake `ask` handed to the provider and to 07's
try in place of `safety.ask` that records each request (URL, headers, the GraphQL document and its variables) and
answers from the fixtures of 2.1; 02's `seams` fixture of `tests/unit/conftest.py` with its fake clock; a fake keychain
holding a generated connection token; a fake process runner that fails the test if a process is started, except in the
two tests of 3.6 that go through 01's GitHub store and its `gh` fake; value files, templates and a ledger under
`tmp_path`; never a real value file, the ledger, the keychain or Railway, and no network. Every token a test needs is
generated in it (`secrets.token_hex`), and every test of a path that handles a token asserts that the captured output,
the log and any exception hold none of the tokens it generated. The tests of `tests/unit/test_railway_token.py` carry
the prefix of what they prove (`try`, `list`, `issue`, `revoke`, `prune`, `secret`), and each Verify runs the node ids
of its rows in the Scenario coverage table, so a missing test fails it. An agent never runs a live test: a live module is
verified with `--collect-only`, and its run is a 🖐 task (10's rule). One commit per task, each passing
`make lint && uv run pytest tests/unit -q && make specs`, and `uv run pre-commit run --all-files` where a workflow, a
template or `keyrotator.toml` changes. Pull requests: design.md, Decision 12.

## 0. The blocks copied from 07

- [ ] 0.1 Hold this change's delta against 07's capability (`specs/connectors/railway/spec.md`; design.md, Decision 11)
      against 07's merged text, in `openspec/specs/connectors/railway/spec.md` where 07 is archived, else in
      `openspec/changes/07-railway/specs/connectors/railway/spec.md` on `main`: the REMOVED title equals 07's
      requirement "keyrotator issues no Railway token" exactly, and the ADDED scenario "A by-hand Railway token through
      its life" equals 07's scenario of that name word for word. Where nothing differs, nothing is committed and the pull
      request says so; where 07's text differs, carry it into the block, which changes the plan, so stop for a new critic
      round, whose record `make specs` asks for, before section 2.
      Verify: `diff` of each block against 07's merged text shows only this change's edit (the ADDED title and its
      requirement text); `uv run pytest
      tests/unit/test_railway_store.py::test_try_a_by_hand_railway_token_through_its_life -q` passes;
      `openspec validate 13-railway-token-provider --strict` passes.

## 1. The probe and its record

- [ ] 1.1 🖐 Before any code, run the probe of design.md, Decision 9, in one GraphiQL or `curl` session (for `curl`, the
      `Authorization: Bearer` header read with `curl -H @<file>` from a file of mode 600, deleted after), against a
      sandbox project picked at that time: 10's Railway sandbox project (its 🖐 7.4) where it exists, otherwise a
      throwaway project that serves nothing; never a project that serves anything. With an account token, then with a
      workspace token of a workspace that holds that project alone: (1) `projectTokenCreate` for the project's
      environment, named `keyrotator-live-000000000000000000000000-rwtoken-20261221-2`; (2) `projectToken { id
      projectId environmentId }` with the string (1) answered as `Project-Access-Token`; (3) `projectTokens(projectId) {
      edges { node { id name environmentId createdAt } } pageInfo { hasNextPage endCursor } }` without `first` and
      `last`, then with `first: 100`; (4) whether the listed `id` of the new token equals the string (1) answered; (5)
      the format of `createdAt`, its digits replaced; (6) `projectTokenDelete(id)` at once, then (3) once more without
      `first`. Hand the implementer what Decision 9 lists: per kind and step `data`, `200` with `errors` (and the code)
      or another status; whether (2) named the sandbox project and environment; equal or not; whether the two lists of
      (3) held the same tokens; the format; and the answers of (3) and (6) with every id and name replaced by a neutral
      one. Never write down, paste or hand over a token or the answer of (1).
- [ ] 1.2 Record the probe's answers (design.md, Decision 9, "What each answer means for the plan"): in VENDOR-FACTS §3
      "Tokens via the API", a line that opens "Probed on <date> (change 13):" with, per kind, which of
      `projectTokenCreate`, `projectTokens` and `projectTokenDelete` it may call, whether the create's string is the
      token, whether the `id` is the token's value, whether `projectTokens` answers without `first` and `last` what it
      answers with `first: 100`, and the format of `createdAt`, each item taken off the UNVERIFIED line; in
      ARCHITECTURE §12, OQ-4's row "Answered <date> by change 13's probe", with the kind the documents name (the
      workspace token where both kinds may make, list and delete; the account token only where the workspace token is
      refused one of the three and the account token is not) and the note that 10's probe part `tokens` (its task 6.1)
      is redundant. Then apply the outcome table: where the change closes unbuilt, this commit lands alone (design.md,
      Decision 12) and no later task starts; where an answer is a finding against the design, stop for its revision and
      a new critic round before section 2. **Blocked:** Q1 and Q3 to Q6, until 1.1.
      Verify: `grep -n "Probed on .* (change 13)" docs/VENDOR-FACTS.md` shows the line; `grep -n "Answered .* by change
      13's probe" docs/ARCHITECTURE.md` shows OQ-4's row.

## 2. Fixtures

- [ ] 2.1 Add to `tests/unit/fixtures/railway/` (design.md, Decision 13): from the probe's answers, ids and names
      neutral, `createdAt` in the recorded format, `project_tokens.json` (step 3, one token `deploy-production-20261201`
      of `env-1`, and one `deploy-production-20261202` of `env-2` added in the same shape) and
      `project_token_delete.json` (step 6, `true`); `project_token_create.json`, the shape of step 1's answer with a
      placeholder that each test replaces with a generated token; and, built from a recorded answer and the types
      VENDOR-FACTS §3 records, `project_tokens_page_1.json` and `project_tokens_page_2.json` (one token of `env-1` each;
      the first with `hasNextPage` true and an `endCursor`, the second with `hasNextPage` false),
      `project_tokens_empty.json`, `project_token_create_empty.json` and `project_token_delete_false.json`. 07's
      `error.json` and `project_token.json` serve the refusals and the try. Each README line names its source: the
      probe's step and date, or "built from <recorded fixture> and the types of VENDOR-FACTS §3". **Blocked:** Q4 and
      Q5, until 1.2.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_token_fixtures_parse_and_match_their_readme -q`
      (every file named in the README parses and holds what its line names); no fixture holds `displayToken`.

## 3. The provider

- [ ] 3.1 Register the provider type `railway-token` in `keyrotator/table.py` (its entry model with `connection`,
      `project`, `environment`, all required and `extra = "forbid"`; its union member; its case in `provider_of`, which
      hands it the one connection object of its name and the table's `ask`), refusing a connection the table lacks, one
      of another type and one of `token_type = "project"`, each at `keys.<key>.provider.connection` (design.md,
      Decisions 1 and 2). Add `keyrotator/providers/railway.py` with `RailwayToken` (`scope`, its four fields, no
      default); until its task builds it, each operation raises `Failure("<operation> of a Railway token provider is not
      built yet")`, pinned by `test_unbuilt_token_operations_raise`, from which each later task drops its operation.
      Also `test_railway_token_connection_the_table_lacks` and `test_railway_token_provider_with_a_misspelt_field`
      (`enviroment`), each refused before any step at its path. ARCHITECTURE §3: the line of `providers/railway.py`
      becomes "RailwayToken: the project tokens of one environment, made and deleted with an account or workspace token
      (13)". AGENTS.md "Code Structure": the module and its test.
      Verify: `uv run pytest tests/unit/test_table.py::test_railway_token_key_loads
      tests/unit/test_table.py::test_railway_token_provider_without_its_environment
      tests/unit/test_table.py::test_railway_token_connection_that_is_a_project_token
      tests/unit/test_table.py::test_railway_token_connection_of_another_type
      tests/unit/test_table.py::test_railway_token_connection_the_table_lacks
      tests/unit/test_table.py::test_railway_token_provider_with_a_misspelt_field
      tests/unit/test_railway_token.py::test_unbuilt_token_operations_raise -q`; `grep -n "made and deleted with an
      account or workspace token" docs/ARCHITECTURE.md`; `grep -n "test_railway_token.py" AGENTS.md`.
- [ ] 3.2 Add `check_active_credentials` (design.md, Decision 6): 07's `railway` try with the provider's `project` and
      `environment` and `token_type = "project"`, one request, no second implementation of the query.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_try_a_token_of_its_environment
      tests/unit/test_railway_token.py::test_try_a_token_of_another_environment -q`: both through 01's `check` of a key
      the ledger records, the request carrying `Project-Access-Token` and no `Authorization`, one request each.
- [ ] 3.3 Add `list_credentials` (design.md, Decision 4): the document of Decision 4, `first: 100` on every page only
      where 1.2 recorded that `projectTokens` needs it, `after` with the answer's `endCursor` while
      `pageInfo.hasNextPage` is true, the tokens of the provider's environment as `IssuedKey(ident, name, created)` with
      `created` through `ledger.moment` and `stamp`, `displayToken` never selected, an answer it cannot read failing.
      Also `test_list_a_token_missing_a_field`, parametrized over a token without `id`, without `name` and without
      `environmentId`, and `test_list_a_page_without_a_usable_cursor`, parametrized over `hasNextPage` true with a
      `null` `endCursor` and with an `endCursor` already answered, each failing with "Railway's answer to projectTokens
      cannot be read". **Blocked:** Q4, Q5 and Q6, until 1.2.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_list_tokens_of_two_environments
      tests/unit/test_railway_token.py::test_list_two_pages
      tests/unit/test_railway_token.py::test_list_a_token_without_a_creation_time
      tests/unit/test_railway_token.py::test_list_an_answer_without_its_tokens
      tests/unit/test_railway_token.py::test_list_a_token_missing_a_field
      tests/unit/test_railway_token.py::test_list_a_page_without_a_usable_cursor -q`; no recorded document holds
      `displayToken`.
- [ ] 3.4 Add `issue_credentials` (design.md, Decision 3): one `projectTokenCreate`, never sent again; a refusal (a
      status from 400 to 499, or below 500 with `errors`) with 07's line; no HTTP answer, a status of 500 or above, or a
      `2xx` whose field is no non-empty string with 07's line and the token that may exist; nothing written on either.
      Also `test_issue_an_answer_that_is_no_string`, parametrized over a number, `null` and a `data` without the field,
      each failing as "An empty token" does, and `test_issue_over_the_rate_limit` (a `429` with `Retry-After`: 07's
      rate-limit line, one create sent, no target file and no ledger record changed). **Blocked:** Q3, until 1.2.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_issue_through_rotate
      tests/unit/test_railway_token.py::test_issue_railway_refuses_the_create
      tests/unit/test_railway_token.py::test_issue_no_answer_to_the_create
      tests/unit/test_railway_token.py::test_issue_a_gateway_error
      tests/unit/test_railway_token.py::test_issue_an_empty_token
      tests/unit/test_railway_token.py::test_issue_an_answer_that_is_no_string
      tests/unit/test_railway_token.py::test_issue_over_the_rate_limit -q`: each through 01's `rotate` with its exit
      code; in "Through rotate" the requests are, in order, two `projectTokens` reads of one page each (`own` for the
      age, then the names already taken), one `projectTokenCreate` with `Authorization: Bearer`, and one `projectToken`
      try, which passes at once.
- [ ] 3.5 Add `revoke_credentials` (design.md, Decision 5): one `projectTokenDelete` by id, `true` ends it; on a
      failure, `false` or no field, one more list, ended where the id is gone, else the failure naming name, id and that
      a person deletes it on the project's settings, Tokens, the delete's failure first and a failed list's second; it
      answers `None`. Delete `test_unbuilt_token_operations_raise`. Also `test_revoke_answers_no_propagation_time` and
      `test_revoke_a_failed_delete_and_a_failed_list` (both answered `429`: the line names the delete's failure, then
      the list's, and the token counts as not ended). **Blocked:** Q5, until 1.2.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_revoke_prune_ends_the_earlier_token
      tests/unit/test_railway_token.py::test_revoke_gone_since_the_list
      tests/unit/test_railway_token.py::test_revoke_still_listed
      tests/unit/test_railway_token.py::test_revoke_answers_no_propagation_time
      tests/unit/test_railway_token.py::test_revoke_a_failed_delete_and_a_failed_list -q`: each through 01's `prune`
      with the person's `yes` and its exit code.
- [ ] 3.6 Prove the provider through the steps (design.md, Decisions 7 and 8): `prune` of a key whose target is a
      GitHub environment, through 01's GitHub store and its `gh` fake, sends no `projectTokenDelete` while a run from
      before is running or the environment's secret predates the newest token; two cycles of a key without a store hold
      no token in any output. ARCHITECTURE §5.2: a `railway-token` key beside the example and its `railway` connection
      with the kind 1.2 named. CHANGELOG `## Unreleased` / `### Added`: "The provider `railway-token`: Railway project
      tokens made, tried and deleted per environment, with a <kind> token". **Blocked:** Q1, until 1.2 names the kind.
      Verify: `uv run pytest tests/unit/test_railway_token.py::test_prune_a_run_from_before
      tests/unit/test_railway_token.py::test_prune_a_store_without_the_newest_token
      tests/unit/test_railway_token.py::test_secret_two_cycles_with_generated_tokens -q`; `grep -n 'type =
      "railway-token"' docs/ARCHITECTURE.md`; `grep -n "railway-token" CHANGELOG.md`; `uv run pytest
      tests/unit/test_release_docs.py -q`.

## 4. The live test

- [ ] 4.1 Add the live test of design.md, Decision 10, in one commit: `tests/live/test_railway_token.py::
      test_two_cycles_revoke_the_earlier_token` (slug `rwtoken` in 10's table of `tests/live/values.py`; the test's
      table names the connection's `token_type` as the kind 1.2 recorded); the line `LIVE_RAILWAY_MANAGEMENT_TOKEN`
      under `# secret` of the `railway` sandbox in `env.examples/env.example.live`; a `by-hand` key for it with 07's
      `railway` try of that kind and the sandbox project in `keyrotator.toml`; its `secrets.` line in the `env` of
      `live.yml`'s suite step; the test's table in `tests/unit/test_live_suite.py::test_every_live_table_loads`.
      TESTING §3 names the module. **Blocked:** Q1, until 1.2 names the kind.
      Verify: `uv run pytest tests/live/test_railway_token.py --collect-only -m live -q` lists the test; `uv run pytest
      tests/unit/test_live_suite.py -q` (10's slug, name and template checks pass); `uv run keyrotator lint` ends with
      `lint: done.`; `uv run pre-commit run --all-files`; `grep -n "test_railway_token" docs/TESTING.md`.
- [ ] 4.2 🖐 Make the sandbox's management token of the kind 1.2 named, reaching the sandbox alone (10's D16): a
      workspace token of a workspace that holds the sandbox project alone, or, where 1.2 named the account token, the
      token of a Railway account that holds the sandbox alone. Put it into `.env.live` of the main checkout and send it
      with `uv run keyrotator update live`. Then run `make test-live` with `-k railway_token` added, on the pull
      request's branch where the token exists before `gh pr ready`, else on `main` after the merge and before 12's
      release run: green with no skip. Where the teardown left a token of the base `keyrotator-live-<run>-rwtoken`,
      delete it on the project's settings, Tokens, and run again; a failure that remains is a finding against this
      change, handed to the implementer by its lines.

## 5. The gate

- [ ] 5.1 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Workflow follow-up

- Hand-off (design.md, Decision 12): the one pull request opens with `Closes MAX-17`; once every task but the 🖐 ones is
  done and 5.1 is green on its last commit, `gh pr ready <n>`, then `/review` once CI is green, then MAX-17 to In
  Review. Where 1.2 closes the change unbuilt, 1.2 lands alone in a `docs/` pull request opening with `Part of
  MAX-17`, and the hand-back names MAX-17 for the owner.
- Archive order: **02, 07 and 10 before 13**. This change's delta against `connectors/railway` (a REMOVED and an ADDED
  requirement) applies to the spec 07's archive creates, its `testing/live-suite` requirement belongs beside 10's, and
  its `core/table` delta beside 02's; archive 13 (`/openspec-archive-change 13-railway-token-provider`) only after
  those three are archived and its pull request is merged.
- Apply-time note, not an edit of 10: 10's probe part `tokens` (10's task 6.1, design D19) is redundant once 1.2
  recorded OQ-4's answer; 10's artifacts stay as approved.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/railway-token: A token is made for the provider's environment | Through rotate | `tests/unit/test_railway_token.py::test_issue_through_rotate` | 3.4 |
| connectors/railway-token: A refused create changes nothing | Railway refuses the create | `tests/unit/test_railway_token.py::test_issue_railway_refuses_the_create` | 3.4 |
| connectors/railway-token: A create without a readable answer names the token that may exist | No answer to the create | `tests/unit/test_railway_token.py::test_issue_no_answer_to_the_create` | 3.4 |
| connectors/railway-token: A create without a readable answer names the token that may exist | A gateway error | `tests/unit/test_railway_token.py::test_issue_a_gateway_error` | 3.4 |
| connectors/railway-token: A create without a readable answer names the token that may exist | An empty token | `tests/unit/test_railway_token.py::test_issue_an_empty_token` | 3.4 |
| connectors/railway-token: A token is proven by the project and environment Railway names for it | A token of its environment | `tests/unit/test_railway_token.py::test_try_a_token_of_its_environment` | 3.2 |
| connectors/railway-token: A token is proven by the project and environment Railway names for it | A token of another environment | `tests/unit/test_railway_token.py::test_try_a_token_of_another_environment` | 3.2 |
| connectors/railway-token: Only the tokens of the provider's environment are listed | Tokens of two environments | `tests/unit/test_railway_token.py::test_list_tokens_of_two_environments` | 3.3 |
| connectors/railway-token: Every page of the tokens is read | Two pages | `tests/unit/test_railway_token.py::test_list_two_pages` | 3.3 |
| connectors/railway-token: A list of tokens it cannot read fails | A token without a creation time | `tests/unit/test_railway_token.py::test_list_a_token_without_a_creation_time` | 3.3 |
| connectors/railway-token: A list of tokens it cannot read fails | An answer without its tokens | `tests/unit/test_railway_token.py::test_list_an_answer_without_its_tokens` | 3.3 |
| connectors/railway-token: A token is deleted by its id | Prune ends the earlier token | `tests/unit/test_railway_token.py::test_revoke_prune_ends_the_earlier_token` | 3.5 |
| connectors/railway-token: A token the list no longer holds counts as ended | Gone since the list | `tests/unit/test_railway_token.py::test_revoke_gone_since_the_list` | 3.5 |
| connectors/railway-token: A token the list no longer holds counts as ended | Still listed | `tests/unit/test_railway_token.py::test_revoke_still_listed` | 3.5 |
| connectors/railway-token: No token is deleted while a store or a run may hold the earlier one | A run from before | `tests/unit/test_railway_token.py::test_prune_a_run_from_before` | 3.6 |
| connectors/railway-token: No token is deleted while a store or a run may hold the earlier one | A store without the newest token | `tests/unit/test_railway_token.py::test_prune_a_store_without_the_newest_token` | 3.6 |
| connectors/railway-token: Neither a new token nor the connection's token is shown | Two cycles with generated tokens | `tests/unit/test_railway_token.py::test_secret_two_cycles_with_generated_tokens` | 3.6 |
| connectors/railway: The Railway store and the railway try send no token mutation | A by-hand Railway token through its life | `tests/unit/test_railway_store.py::test_try_a_by_hand_railway_token_through_its_life` (07's task 4.1; held and run by 0.1) | 0.1 |
| core/table: The table declares a Railway token provider | A Railway token key loads | `tests/unit/test_table.py::test_railway_token_key_loads` | 3.1 |
| core/table: The table declares a Railway token provider | A provider without its environment | `tests/unit/test_table.py::test_railway_token_provider_without_its_environment` | 3.1 |
| core/table: The table declares a Railway token provider | A connection that is a project token | `tests/unit/test_table.py::test_railway_token_connection_that_is_a_project_token` | 3.1 |
| core/table: The table declares a Railway token provider | A connection of another type | `tests/unit/test_table.py::test_railway_token_connection_of_another_type` | 3.1 |
| testing/live-suite: The Railway token provider runs two rounds against its sandbox | The earlier Railway token is revoked | `uv run pytest tests/live/test_railway_token.py --collect-only -m live -q` lists `test_two_cycles_revoke_the_earlier_token`, which asserts the scenario; run in 🖐 4.2 | 4.1 |
