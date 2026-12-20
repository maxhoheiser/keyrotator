# Tasks

Every task needs 01, 02, 05–08 and 11 on `main`. An agent never runs a live test or a probe: its verification of a live
module is `--collect-only`, and every live run is a 🖐 task of section 7. Four pull requests (design.md D22): A is 0.1
and sections 1 and 2, B sections 3, 4 and 6, C section 5, D 7.13 and section 8; a **Blocked** 2.4 moves 2.4 and 2.5 to
the head of B. A, B and C open with `Part of MAX-15`, D with `Closes MAX-15`. The gate of every task:
`make lint && uv run pytest tests/unit -q && make specs` (11 puts `keyrotator lint` into `make lint`), and
`uv run pre-commit run --all-files` where a workflow, a template or `keyrotator.toml` changes. A task that adds a
sandbox (3.x, 4.x, 5.x) adds, in its one commit, the sandbox's names to `env.examples/env.example.live` under a comment
`# sandbox: <name>`, a `by-hand` key with the try of design.md D17 for each of its `# secret` lines to
`keyrotator.toml`, its `secrets.`/`vars.` lines to the `env` of `live.yml`'s suite step, and its table to
`tests/unit/test_live_suite.py::test_every_live_table_loads`, so `keyrotator lint` passes at every commit (design.md
D17). A name a task lists follows the fields of the store or provider as merged. A subprocess pytest run inside the
unit suite runs as `sys.executable -m pytest … --collect-only -q --no-cov -p no:cacheprovider`, so it writes no
coverage file and no cache into the root.

## 0. The copied requirements

Numbered 0 so that the task numbers 05, 07 and 11 cite stay (design.md D21).

- [ ] 0.1 Hold this change's two copied blocks against their siblings' merged text (design.md D21): core/model "The
      operations of a provider and a store" against 01's, and delivery/own-keys "The table has the two GitHub places"
      (the FROM of the RENAMED line, and the block MODIFIED as "The table has the three GitHub places") against 11's,
      each in `openspec/specs/<capability>/spec.md` where the sibling is archived, else in
      `openspec/changes/<id>/specs/` on `main`. Where the merged wording differs, carry it into the block and keep only
      this change's edit (`remove_secrets` in the list and its two scenarios; three places with `live`). Check that no
      merged requirement of `connectors/github-store`, `deploybase`, `scalingo` or `railway` is already titled "A
      removal takes out the named lines the store holds". Where nothing differs, nothing is committed and pull request
      A says so; where a block differs, the commit changes the plan, so stop for a new critic round, whose record
      `make specs` asks for, before 1.1.
      Verify: `diff` of each block against the sibling's merged requirement shows only this change's edit;
      `npx -y @fission-ai/openspec@2.3.0 validate 10-live-suite --strict` passes; `make specs` passes, or names only this
      change's review record after a difference was carried in.

## 1. The facts and the harness

- [ ] 1.1 Record in `docs/VENDOR-FACTS.md` §7, each with its source URL: `GH_TOKEN` and `GH_REPO`
      (https://cli.github.com/manual/gh_help_environment); `gh secret delete NAME` with `-e/--env`, `-a/--app`,
      `-R/--repo` (https://cli.github.com/manual/gh_secret_delete) and `gh variable delete NAME` with `-e/--env`,
      `-R/--repo` (https://cli.github.com/manual/gh_variable_delete), and that neither page says what a missing name
      answers; `GET /repos/{owner}/{repo}` (GitHub's REST reference of repositories); and the fine-grained token
      permissions that `gh secret set --env`, `gh secret delete --env`, `gh secret list`, `gh variable list`,
      `gh run list` and that call need on one repository (GitHub's documentation of fine-grained token permissions;
      design.md L1). A permission no page states is written UNVERIFIED, and 🖐 7.1 gives the token that permission's
      read and write, named in TESTING §3. In §8, beside 08's Neon facts, PostgreSQL's limit of 63 bytes on an
      identifier such as a role name (https://www.postgresql.org/docs/current/sql-syntax-lexical.html, "Identifiers and
      Key Words"), which 1.4's names keep (design.md D11). Verify: `grep -n 'GH_REPO\|gh secret delete\|gh variable
      delete\|fine-grained\|63 bytes' docs/VENDOR-FACTS.md` shows each line with its URL.
- [ ] 1.2 `pyproject.toml`: register the marker `live` (beside `unit`) and add `-p pytester -m 'not live'` to `addopts`
      (design.md Libraries: the last `-m` wins). `Makefile`: a new `test-live` runs `uv run pytest tests/live -m live
      --tb=line --show-capture=no -p no:cacheprovider --no-cov -o junit_logging=no -v` and is added to `.PHONY`. Add
      `tests/live/__init__.py` and `tests/unit/test_live_suite.py` with `test_a_plain_run_deselects_the_live_tests` (a
      subprocess collection of `tests/live` in the root, with no `-m` of its own, exits 0 or 5 and lists no node id of
      `tests/live/`; 5 is pytest's exit when no test is selected, as while `tests/live/` holds no test and once every
      test there is deselected), `test_every_live_test_carries_the_marker` (the same with `-m "not live"`; its failure
      lists every node id it selected) and `test_a_test_without_the_marker_is_named` (pytester: a module without the
      marker, the marker registered in the inner run's configuration, collected with `-m "not live"`, lists that test's
      id). AGENTS.md "Development Environment" gains `make test-live`: "the owner's, on the Mac: it reaches the
      sandboxes".
      Verify: `uv run pytest tests/unit/test_live_suite.py -q`; `make -n test-live` prints `-m live`.
- [ ] 1.3 In one commit (design.md D8, D17): `env.examples/env.example.live`, a header comment and no name yet;
      `.github/workflows/live.yml` as D8 lays it out but without the skip step, which 1.6 adds with its script, its
      suite step's `env` empty, with a header comment that says why each guard is there; in `keyrotator.toml` the place
      `live` (`file = ".env.live"`, store the GitHub environment `live`). Extend `tests/unit/test_ci_workflows.py`:
      `test_live_starts_only_on_dispatch`, `test_live_runs_only_on_main`,
      `test_live_reads_its_values_in_one_step_of_the_live_job`, `test_live_holds_contents_read_alone_and_keeps_nothing`
      (workflow and job permissions exactly `contents: read`, checkout `persist-credentials: false`, setup-uv
      `enable-cache: false`), `test_live_runs_one_at_a_time_and_is_never_cancelled`,
      `test_live_reports_failures_by_name_alone` (the suite step's pytest command holds `--tb=line`, `--show-capture=no`
      and `junit_logging=no`, and no step uploads the report), and `test_only_the_reviews_name_an_environment` renamed
      `test_only_the_reviews_and_the_live_suite_name_an_environment` with `live.yml: live`.
      `tests/unit/test_live_suite.py::test_the_live_value_file_is_ignored_by_git` runs `git check-ignore -q .env.live`
      in the root and expects exit 0. `tests/unit/test_own_keys.py`: `test_the_places_are_the_two_github_stores`
      becomes `test_the_places_are_the_three_github_stores` (RENAMED and MODIFIED `delivery/own-keys` "The table has the
      three GitHub places"); 11's `test_the_repository_passes_its_own_lint` (11's task 2.2) is not changed and stays
      green. Verify: `uv run pytest tests/unit/test_ci_workflows.py tests/unit/test_own_keys.py
      tests/unit/test_live_suite.py -q`; `uv run keyrotator lint` ends with `lint: done.`; `uv run pre-commit run
      --all-files` (actionlint and zizmor clean, no new `zizmor.yml` entry).
- [ ] 1.4 Add `tests/live/values.py` (design.md D4, D11): `names()` reads the template's names, their kind and their
      sandbox (the `# sandbox: <name>` comment above them); `values(sandbox, root=…, environ=…)` takes each of that
      sandbox's names from the environment first, else from `.env.live` under `root` (by default the checkout of the
      module, `Path(__file__).parents[2]`) through keyrotator's value-file reader, and never writes `os.environ`;
      `need(sandbox)` returns them or calls `pytest.skip("missing <names> (<sandbox> sandbox)")`; `run_id()` (the
      workflow's `<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>`, else 8 hexadecimal characters made once a session, at most 24
      characters), the table of slugs of design.md D11, and `base(slug)`, `variable(slug)` and `role(slug)`, each
      refusing a name above 63 characters with `pytest.fail`. Nothing is read at import or collection. Unit tests in
      `tests/unit/test_live_suite.py`, values generated with `secrets.token_hex` under `tmp_path` and set with
      `monkeypatch.setenv`: `test_the_environment_wins_over_the_file`, `test_the_file_fills_a_name_the_environment_lacks`,
      `test_a_name_outside_the_template_is_not_read`, `test_a_missing_name_skips_its_sandbox_alone` (pytester, in
      process: two tests of two sandboxes, one missing a name; `assert_outcomes(passed=1, skipped=1)`, the reason names
      the sandbox and the name, and the output holds no generated value),
      `test_run_names_are_unique_per_attempt_and_short` (attempts 1 and 2 of a run id of 19 digits: no name of one
      equals or continues a name of the other, every name of every slug is at most 63 characters, and no slug starts
      another), `test_every_name_the_suite_reads_is_a_template_line` (every `\bLIVE_[A-Z0-9_]+\b` under `tests/live/`,
      which `KEYROTATOR_LIVE_` does not match, is a line of the template). AGENTS.md "Code Structure": `env.examples/`
      names the live template.
      Verify: `uv run pytest tests/unit/test_live_suite.py -q`.
- [ ] 1.5 Add `tests/live/sandbox.py` and `tests/live/conftest.py` (design.md D1–D3, D5, D6, D11, D12, D18):
      `checkout(tmp_path, table, template, values)` writing the table, the template and the value file (mode 600);
      `SandboxKeychain`, 01's `Keychain` protocol answered from a dict, and `seams(items)` making 02's
      `Seams(runner=Runner, ask=safety.ask, keychain=lambda: SandboxKeychain(items), clock=SystemClock())` (D5);
      `objects(checkout, seams)` building the `Config` with `table.parse` and `table.build` and answering the place's
      store and the key's provider; `command(words, terminal, seams)` running `keyrotator.cli.main(words, seams=seams)`
      in process with `--config` and `KEYROTATOR_ROOT`, capturing with `capfd`, reading the throwaway value file again
      and passing the output through `no_value_in` with the sandbox values and every value the file now holds before
      answering it (D18); `no_value_in(output, values, command)`, which checks each value and its secret parts (a URL's
      password, a JSON object's `private_key`, each line of 16 characters or more of a multi-line value or part), calls
      `pytest.fail(..., pytrace=False)` naming the variables, never the value, and is never wrapped in `assert`; the
      stand-in of 01 (`Terminal` of `tests/unit/keytable.py`) and `asked(terminal, expected)`, failing on a question
      not expected or one expected and not asked, naming it; `kept(output, key)` and
      `revoked(output, key, name)` for round two's success lines; `settle(command, key, holder, every=30, bound=900,
      clock=…)` with 02's `safety.Clock`; `capped(output, guardrail)` reading the `OpenRouter holds:` line; and a
      fixture that, after the test, pass or fail, lists the store by `plan({}, template).extra`, removes with
      `remove_secrets` the names that match the test's variable (equal to it or continuing it after `_`, D11), lists the
      provider by `list_credentials()`, revokes each key that matches the test's base (after `-`), lists both again and
      fails naming any name of the run still there. Unit tests with fakes of the `Provider` and `Store`
      protocols, a fake `command` and a fake `Clock`: `test_the_teardown_runs_after_a_failure`,
      `test_a_leftover_is_named_without_its_value`, `test_the_teardown_leaves_another_runs_names_alone`,
      `test_settle_passes_once_prune_exits_0_after_naming_the_deployment`, `test_settle_fails_at_once_on_another_reason`,
      `test_settle_fails_at_the_bound_naming_the_last_line`, `test_a_kept_ledger_record_fails_the_round`,
      `test_an_unexpected_question_fails_naming_it`, `test_a_guardrail_above_one_dollar_is_refused` (held lines of
      2 USD monthly, 1 USD weekly, no budget, every model), `test_the_output_check_finds_a_value`,
      `test_the_output_check_finds_a_part_of_a_structured_value` (the password of a generated URL and a line of the
      `private_key` of a generated JSON key, each printed alone, are named by their variable; a value issued by a fake
      command into the value file is found in that command's output),
      `test_a_leak_is_reported_by_name_alone` (pytester: a test whose output holds a generated value, run with
      `make test-live`'s options and `--junitxml`; the run fails, and neither its output nor the JUnit file holds the
      value) and `test_the_sandbox_keychain_answers_only_the_tables_items` (it answers the services and accounts it was
      given and `None` for any other). Verify: `uv run pytest tests/unit/test_live_suite.py -q`; `uv run pytest
      tests/live -m live --collect-only -q` collects without reading `.env.live`.
- [ ] 1.6 Port `scripts/ci/assert_no_skips.py` and `tests/unit/test_assert_no_skips.py` from post-dualezustellung-sdk
      without `--allow-unconfigured` and its `POSTAL_*` names (design.md D10): exit 0 only when tests ran and none was
      skipped; exit 1 on a skip (each printed `<classname>::<name>: <reason>`), on zero tests, on a missing or
      unreadable file. Rename every test and fixture that names the consumer to a neutral one. Tests include
      `test_a_skip_fails_and_is_named`, `test_an_empty_report_fails`, `test_a_missing_or_unreadable_report_fails`,
      `test_a_complete_report_passes`. In the same commit, the step `Fail on a skipped test` of design.md D8 joins
      `live.yml`, with `tests/unit/test_ci_workflows.py::test_live_fails_on_a_skipped_test` (the step follows the pytest
      step with `!cancelled()` and runs `python3 scripts/ci/assert_no_skips.py` on the report). AGENTS.md "Code
      Structure" lists the script.
      Verify: `uv run pytest tests/unit/test_assert_no_skips.py tests/unit/test_ci_workflows.py -q`; `uv run pre-commit
      run --all-files`.

## 2. Taking a line out of a store

Each store's `remove_secrets` lists once, removes only the names it holds, sends no value, restarts nothing and is
tested against the documented answers through the seams the store is made with (design.md D7). The protocol follows
last.

- [ ] 2.1 `GitHubStore.remove_secrets` (ADDED `connectors/github-store`, "A removal takes out the named lines the store
      holds"): `gh secret delete` for a listed secret, `gh variable delete` for a listed variable, with the store's
      `--env` or `--app dependabot` and `--repo`, through its `GitHubCli`. Tests in `tests/unit/test_github_store.py`
      with 01's `gh` fake: `test_remove_takes_out_what_the_store_lists` and `test_remove_takes_a_dependabot_secret_out`.
      Verify: `uv run pytest tests/unit/test_github_store.py -q`.
- [ ] 2.2 `DeploybaseStore.remove_secrets` (ADDED `connectors/deploybase`, "A removal takes out the named lines the
      store holds"): the list, then `DELETE /api/v1/projects/{id}/env/{envVarId}` for each named entry of the place's
      scope alone; any `2xx` is removed, another status fails naming the variable, the store and the status, a `401`,
      `404` or `429` also as 05's requirement "Deploybase's refusals are named and never retried" names it: a `404`
      names `DELETE /api/v1/projects/{id}/env/{envVarId}` and the entry id as one Deploybase no longer has, and stays a
      failure (VENDOR-FACTS §5; RFC 9110 §15.3; design.md D7).
      Tests in `tests/unit/test_deploybase_store.py` with a fake `ask` fed 05's documented list:
      `test_a_removal_takes_out_the_place_s_entry_alone`, `test_a_refused_removal_is_named`.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py -q`.
- [ ] 2.3 `ScalingoStore.remove_secrets` (ADDED `connectors/scalingo`, "A removal takes out the named lines the store
      holds"): `GET /v1/apps/{app}/variables`, then `DELETE /v1/apps/{app}/variables/{variable_id}` per held name, ids
      from the list in the envelope 06 recorded; any `2xx` is removed, a `404` counts as removed, another status fails
      naming the variable, the application and the status (VENDOR-FACTS §4; design.md D7). Tests in
      `tests/unit/test_scalingo_store.py`: `test_a_variable_is_taken_out_by_its_id`, `test_a_refused_removal_is_named`
      (a `403`), `test_a_variable_gone_since_the_list_counts_as_removed` (a `404`).
      Verify: `uv run pytest tests/unit/test_scalingo_store.py -q`.
- [ ] 2.4 Record the fields of `VariableDeleteInput` in VENDOR-FACTS §3 from Railway's collection file
      (https://gql-collection-server.up.railway.app/railway_graphql_collection.json), beside Infisical's observation.
      Then `RailwayStore.remove_secrets` (ADDED `connectors/railway`, "A removal takes out the named lines the store
      holds"): the `variables` query, then one `variableDelete` per held name with those fields, no `skipDeploys`; a
      failure named as 07's "A failed call is named without an error's message". Tests in
      `tests/unit/test_railway_store.py`: `test_a_variable_is_taken_out`,
      `test_a_refused_removal_is_named_without_the_error_s_message`. **Blocked:** L5 where the collection does not
      state the input's fields. Verify: `uv run pytest tests/unit/test_railway_store.py -q`; `grep -n
      'VariableDeleteInput' docs/VENDOR-FACTS.md` shows the fields with the collection's URL.
- [ ] 2.5 Add `remove_secrets(names)` to the Store protocol in `keyrotator/model.py` (MODIFIED `core/model`), and to the
      method names 02's loader requires of a `python` store where it writes them out. Every `repo_stores.py` that
      `tests/unit/test_table.py` writes under `tmp_path` for a store that loads (02's task 3.1, the class `AppStore` of
      `core/table`'s scenarios) gains `remove_secrets`; the case of an object without its protocol keeps a store that
      lacks a method. `docs/ARCHITECTURE.md`: §6, `remove_secrets` arrived with 10 and is called by the live suite
      alone; §5.4, a repository's own `python` store offers `remove_secrets` (it may fail naming that it removes no
      line). Tests: `tests/unit/test_model.py::test_every_built_in_offers_its_operations_under_their_new_names` now
      covers it, `tests/unit/test_model.py::test_every_built_in_store_takes_lines_out`, and
      `tests/unit/test_steps.py::test_no_step_removes_a_line` (a store that records every call; `push`, `update` and
      `cycle` record no `remove_secrets`). Verify: `uv run pytest tests/unit/test_model.py tests/unit/test_steps.py
      tests/unit/test_table.py -q`; `make lint` (mypy strict); `grep -n remove_secrets docs/ARCHITECTURE.md` shows §5.4
      and §6.

## 3. The stores

Each module carries `pytestmark = pytest.mark.live`, takes its values with `need`, builds its throwaway checkout with
1.5's helpers, runs two rounds on one made-here key whose one target is its place (design.md D2), asserts the stand-in's
questions with `asked` and round two's line with `kept`, and leaves the teardown to 1.5's fixture.

- [ ] 3.1 `tests/live/test_github_store.py::test_two_rounds_replace_the_key_in_the_environment` (sandbox `github`:
      `LIVE_GITHUB_OWNER`, `LIVE_GITHUB_REPOSITORY`, `LIVE_GITHUB_ENVIRONMENT` as variables, `LIVE_GITHUB_TOKEN` as a
      secret): the place is the environment, reached with `GH_REPO` and `GH_TOKEN` set for this test alone (D9); `cycle
      all --force --overwrite` twice, then `verify` exits 0. Where `gh repo view` does not follow `GH_REPO`, the checkout
      becomes a git repository whose `origin` is the sandbox and VENDOR-FACTS §7 says so. Add
      `tests/unit/test_live_suite.py::test_every_live_table_loads` (each module's table, built with generated values,
      loads with `table.parse` and `table.build` and fake seams, and `keyrotator targets` lists its key) and
      `test_make_test_live_selects_only_the_live_tests` (the words after `uv run` of the command `make -n test-live`
      prints, run as a subprocess collection, select at least one test and none outside `tests/live/`). Verify:
      `uv run pytest tests/live/test_github_store.py --collect-only -m live -q` lists the test; `uv run pytest
      tests/unit/test_live_suite.py -q`; `uv run keyrotator lint`.
- [ ] 3.2 `tests/live/test_deploybase_store.py::test_two_rounds_rebuild_the_project` (sandbox `deploybase`:
      `LIVE_DEPLOYBASE_PROJECT`, `LIVE_DEPLOYBASE_BRANCH`, `LIVE_DEPLOYBASE_API_KEY`): the place is the project's scope
      `production`, targets `["build"]`, with a `deploybase` connection answered by D5's keychain; round one `cycle`,
      round two the steps through `verify` and `settle` with the holder phrase of 05's merged `holders`; the push
      question answered `yes` in each round (a store of production), the prune question in round two. Each round's push
      output holds `Deploybase project <project> (production): restarted` and no `nothing restarted`, so a table whose
      targets build nothing fails here, not as a `settle` that passes without a build. Round two's push and `verify`
      cover 05's Q3, its `settle` 05's Q2. Its live run waits for 7.3's answer to 05's Q2 (design.md D2).
      Verify: as 3.1 for this module.
- [ ] 3.3 `tests/live/test_scalingo_store.py::test_two_rounds_restart_the_app` (sandbox `scalingo`:
      `LIVE_SCALINGO_REGION`, `LIVE_SCALINGO_APP`, `LIVE_SCALINGO_TOKEN`): the place is the app with a `scalingo`
      connection; `cycle all --force --overwrite` twice; each round's output holds `Scalingo application <app>:
      restarted` and no `nothing restarted`. The app has no repository link (D16), so every push asks its review apps
      as 06's Q1 does; where 06's Q1 is answered otherwise, the app stays unlinked and this test's live run waits for
      06's fix (design.md "Questions handed to the live suite"). Verify: as 3.1 for this module.
- [ ] 3.4 `tests/live/test_railway_store.py::test_two_rounds_redeploy_the_service` (sandbox `railway`:
      `LIVE_RAILWAY_PROJECT`, `LIVE_RAILWAY_ENVIRONMENT`, `LIVE_RAILWAY_SERVICE`, `LIVE_RAILWAY_DOMAIN`,
      `LIVE_RAILWAY_TOKEN`): the place is the service with a `railway` connection of `token_type = "project"` (07's Q6,
      D16); round one `cycle`, round two the steps through `verify` and `settle` with the holder phrase of 07's merged
      `holders`, whose failure on an answer not newest first or with no REMOVED deployment fails the test at once
      (design.md D2); each round's push output holds `Railway <project>/<environment>/<service>: restarted` and no
      `nothing restarted`. After `settle`, `serves(page, variable, key)` reads
      `https://<LIVE_RAILWAY_DOMAIN>/live.json` through `keyrotator.safety.ask` and requires the SHA-256 of the second
      key (07's Q4, D20). `tests/unit/test_live_suite.py::test_the_page_of_the_second_key_passes` and
      `test_the_page_of_the_first_key_fails_naming_the_variable` (generated keys and pages; the failure holds neither key
      nor digest). Verify: as 3.1 for this module.

## 4. The providers

Each module runs `cycle all --force --overwrite` twice on one key whose target is a place without a store (design.md D3).

- [ ] 4.1 `tests/live/test_openrouter_key.py::test_two_cycles_revoke_the_earlier_key` (sandbox `openrouter`:
      `LIVE_OPENROUTER_WORKSPACE`, `LIVE_OPENROUTER_MANAGEMENT_KEY`; design.md D12): `guardrails` answered `yes`, then
      `guardrails` answered `no` and `capped` before any key; two cycles, round two's prune answered `yes` and
      `revoked <first key>` in its output; `list_credentials()` lists the second key and not the first. Verify: as 3.1
      for this module.
- [ ] 4.2 `tests/live/test_scalingo_token.py::test_two_cycles_revoke_the_earlier_token` (the `scalingo` sandbox's names):
      a `scalingo-token` key of the sandbox service account (OQ-7's option (c), D13), `reaches = [LIVE_SCALINGO_APP]`,
      `never = ["keyrotator-live-none-<run>"]`; each `rotate` issues the token with the connection's exchanged bearer
      (06's Q2); round two's prune answered `yes`. Verify: as 3.1 for this module.

## 5. The extras

- [ ] 5.1 Record in VENDOR-FACTS §8 (Neon) and §10 (Google), which 08 added, each with its source URL (design.md D14,
      L2–L4): `NEON_API_KEY`, `--api-key`, `--config-dir` and their order before `credentials.json`, and the package and
      command names (https://neon.com/docs/reference/neon-cli); `neon roles create` and `neon roles delete`, their flags
      and what `create` answers (Neon's CLI reference of `neon roles`); what an organisation API key may reach;
      `gcloud auth activate-service-account --key-file`
      (https://docs.cloud.google.com/sdk/gcloud/reference/auth/activate-service-account) and `CLOUDSDK_CONFIG` (Google's
      documentation of gcloud's configuration directory); the API keys role a service account needs on one project; and
      whether GitHub's `ubuntu-24.04` runner image has `neon` and `gcloud` (GitHub's runner-images list), else the
      pinned install each vendor documents. A fact no page states is written UNVERIFIED and the task that needs it stays
      **Blocked** naming it. Verify: `grep -n 'NEON_API_KEY\|neon roles create\|CLOUDSDK_CONFIG\|ubuntu-24.04'
      docs/VENDOR-FACTS.md` shows each line with its URL or UNVERIFIED.
- [ ] 5.2 `live.yml`: a step before the suite step, holding no value, that puts `neon` and `gcloud` on `PATH` as 5.1
      recorded, each pinned to one version and installed without running package scripts (none where the image has it).
      `tests/unit/test_ci_workflows.py::test_live_installs_its_commands_before_the_values` (the step precedes the suite
      step, names a version for each command it installs, and has no `env` and no `secrets.` reference).
      **Blocked:** L3. Verify: `uv run pytest tests/unit/test_ci_workflows.py -q`; `uv run pre-commit run --all-files`.
- [ ] 5.3 `tests/live/test_neon_project_key.py::test_two_cycles_revoke_the_earlier_key` (sandbox `neon`:
      `LIVE_NEON_PROJECT`, `LIVE_NEON_OTHER_PROJECT`, `LIVE_NEON_API_KEY`): a `neon-project-key` of `LIVE_NEON_PROJECT`
      with `never = [LIVE_NEON_OTHER_PROJECT]`, `NEON_API_KEY` and the configuration directory set for this test alone
      (D14); round two's prune answered `yes`. **Blocked:** L2 where 5.1 left the credential's way unstated.
      Verify: as 3.1 for this module.
- [ ] 5.4 `tests/live/test_neon_storage_key.py::test_two_cycles_revoke_the_earlier_pair` (the `neon` sandbox's names and
      `LIVE_NEON_BRANCH`, `LIVE_NEON_STORAGE_ENDPOINT`, `LIVE_NEON_STORAGE_REGION`): a `neon-storage-key` with the fields
      08's type takes; as 5.3 for the command. **Blocked:** L2 as 5.3. Verify: as 3.1 for this module.
- [ ] 5.5 `tests/live/test_neon_role_password.py::test_two_cycles_reset_the_password` (the `neon` sandbox's names and
      `LIVE_NEON_HOST`, `LIVE_NEON_DATABASE`, `LIVE_NEON_OWNER_ROLE`): before round one the test makes the run's role
      with `neon roles create` and writes its URL into the value file; a `neon-role-password` of that role, `first` the
      owner role and database; each round's own-rotation question answered `yes`; the teardown drops the role with
      `neon roles delete` and lists the roles again (design.md D14). **Blocked:** L2, L4. Verify: as 3.1 for this
      module.
- [ ] 5.6 `tests/live/test_logfire_key.py::test_two_cycles_revoke_the_earlier_key` (sandbox `logfire`:
      `LIVE_LOGFIRE_PROJECT`, `LIVE_LOGFIRE_PROJECT_ID`, `LIVE_LOGFIRE_MANAGEMENT_KEY`): a `logfire` key of the project
      with `grants = ["send"]` and a `logfire` connection (`region = "eu"`) answered by D5's keychain; round two's prune
      answered `yes`. Verify: as 3.1 for this module.
- [ ] 5.7 `tests/live/test_gemini_key.py::test_two_cycles_revoke_the_earlier_key` (sandbox `gemini`:
      `LIVE_GEMINI_PROJECT`, `LIVE_GEMINI_SERVICE_ACCOUNT_KEY`): the service-account key written to a file of mode 600
      under `tmp_path` and activated in a `gcloud` configuration directory there, both for this test alone (D14); a
      `gemini` key of the project without `allowed_addresses`; round two's prune answered `yes`. The `python` try of D17,
      `tests/live/tries.py:gemini_service_account`, lands here with
      `tests/unit/test_live_suite.py::test_the_gemini_try_names_no_value` (a fake process seam: its answer and failure
      hold no generated value). **Blocked:** L2 where 5.1 left `CLOUDSDK_CONFIG` unstated. Verify: as 3.1 for this
      module.

## 6. The probes

- [ ] 6.1 `tests/live/probe_railway.py`, run as `uv run python -m tests.live.probe_railway tokens|deployments|sealed` and
      never collected by pytest (design.md D19): with the `railway` sandbox's values and D5's seams, `tokens` (OQ-4,
      for MAX-17), `deployments` (07's Q6) and `sealed` (07's Q5, its removal in a `finally`), each printing what D19
      names alone, and a token whose delete is refused by its id, name and status (D19).
      `tests/unit/test_live_suite.py::test_the_railway_probe_prints_no_value` (each part's printing function on a
      generated answer holding a token or a value), `test_the_railway_probe_names_a_token_it_could_not_delete` (a fake
      `ask` refuses the delete: the printed lines hold the token's id, name and status and no part of the generated
      token), `test_the_sealed_probe_removes_its_variable_after_a_failure` (a fake store: a failure after the first set
      still sends `remove_secrets`), and `test_the_probes_are_not_collected` (a subprocess collection of `tests/live`
      with `-m live` lists no probe module). Verify: `uv run pytest tests/unit/test_live_suite.py -q`.
- [ ] 6.2 `tests/live/probe_openrouter_policies.py`, run as `uv run python -m tests.live.probe_openrouter_policies`
      from a terminal and never collected (design.md D15): its throwaway guardrail and key, the four steps, its own
      calls through `keyrotator.safety.ask`, the end in a `finally`. Its steps take `ask`, the stand-in or terminal, and
      the pause as parameters. `tests/unit/test_live_suite.py::test_the_policies_probe_prints_no_value` (its printing
      function on generated rows and a generated `GET /key` answer) and
      `test_the_policies_probe_ends_what_it_made_after_a_failure` (a fake `ask` records the requests; a failure in step
      2 still sends `DELETE /guardrails/{id}` and a revocation of each key of the base, then `GET
      /guardrails/policies/budget`, and the last lines say the workspace lists neither and name by id and name the
      budget policy the fake still lists; a refused revocation is named by the key's name and hash, never the key);
      `test_the_probes_are_not_collected` covers it too. Verify: `uv run pytest tests/unit/test_live_suite.py -q`.

## 7. The sandboxes and the runs

Each 🖐 sandbox task ends with its credential made with an end date where the vendor offers one, its plan and monthly
price told to the implementer for 7.13, and nothing else in it that anyone uses. Where 08's own 🖐 sandbox projects
(its tasks 1.2, 5.2, 8.2) exist, the owner reuses them for 7.6–7.8.

- [ ] 7.1 🖐 Create the repository `maxhoheiser/keyrotator-sandbox` with the minimal app of design.md D16 (`serve.py`,
      `Procfile`, empty `requirements.txt`, `.python-version`, `index.html`) and no workflow, and one environment named
      as `LIVE_GITHUB_ENVIRONMENT`; make a fine-grained token limited to that repository with the permissions 1.1
      recorded.
- [ ] 7.2 🖐 Create an OpenRouter workspace for the sandbox alone and a management key scoped to it, read/write
      (VENDOR-FACTS §6).
- [ ] 7.3 🖐 Create a Deploybase team that holds only one project, linked to the sandbox repository's default branch, and
      an API key of that team (an Admin action; VENDOR-FACTS §5). Then answer 05's Q2 with the kind of build it asks
      about: queue a build of the default branch through the API, `POST https://api.deploybase.eu/api/v1/deployments`
      with `project_id` and `branch` (VENDOR-FACTS §5), the `Authorization: Bearer` header read by `curl -H @<file>`
      from a file of mode 600 so the key is on no command line, the file deleted after; tell whether that build goes
      live without a promote.
- [ ] 7.4 🖐 Create a Railway project with one service deployed from the sandbox repository at the smallest size, one
      replica, with a public domain, and a project token of its environment (D16). Where 7.10 shows Railway refusing
      the project token a call of the store, make a workspace token of a workspace holding the sandbox alone instead,
      and tell the implementer which call was refused.
- [ ] 7.5 🖐 Create a Scalingo service account without 2FA that holds only one app, deployed by `git push` of the
      sandbox repository to the app's Scalingo remote and linked to no repository, with one `web` container of the
      smallest size, and an API token of that account (design.md D13, D16). Where 7.10 shows the review apps call of an
      app without a link failing the push (06's Q1), tell the implementer its status; the app stays unlinked, and the
      next run waits for 06's fix.
- [ ] 7.6 🖐 Create a Neon organisation that holds two projects alone, Object Storage enabled on the first (Neon's private
      beta), a database and its owner role on the first's branch, and an organisation API key.
- [ ] 7.7 🖐 Create a Logfire organisation with one project, and an organisation API key with the scopes 08's `logfire`
      connection names.
- [ ] 7.8 🖐 Create a Google Cloud project with the Generative Language API enabled, and a service account holding the
      API keys role on that project alone (5.1), with a key.
- [ ] 7.9 🖐 Create the GitHub environment `live` in this repository with deployment branches limited to `main`. Fill
      `.env.live` in the main checkout from `env.examples/env.example.live` and send it with `uv run keyrotator update
      live`.
- [ ] 7.10 🖐 After 7.3's answer, run `make test-live` in the main checkout, then dispatch `live` on `main`; both green
      with no skip. Where 09 is on `main` by then, the run covers its assignment read; otherwise dispatch once more after
      09's merge, before 12's release task. Where 3.4 fails at its bound naming a deployment from before, tell the
      implementer the status Railway's dashboard shows for the newest deployment of the sandbox service (design.md,
      the Q6 row). Where a teardown, a timeout or a cancel left names, delete the keys and
      variables named `keyrotator-live-<run>` and `KEYROTATOR_LIVE_<RUN>` and the Neon roles `keyrotator_live_<run>` of
      that run and attempt (design.md D11), and run again.
- [ ] 7.11 🖐 After 7.4, run `uv run python -m tests.live.probe_railway tokens`, then `deployments`, then `sealed` (at its
      pause, seal the variable it names in Railway's dashboard) in the main checkout, and hand the output (status lines,
      field names and what D19 names) to the implementer.
- [ ] 7.12 🖐 After 7.10, run `uv run python -m tests.live.probe_openrouter_policies` in the main checkout: at its first
      pause edit the budget policy of the guardrail it names in OpenRouter's dashboard, at its second unassign that copy
      from the probe's keys, at its third delete the copy; hand its output to the implementer. Then run `make test-live`
      with `-k openrouter` added: green.
- [ ] 7.13 Record from the owner's messages: in TESTING §3 the two green runs (`ran green`, the date, the workflow run's
      URL, the modules that ran) and each sandbox's plan and monthly price; the dated answers of 05's Q2 and Q3, 06's Q1
      and Q2, 07's Q4, Q5 and Q6, OQ-4 (naming MAX-17) and 09's OQ-3b and OQ-3c in VENDOR-FACTS §3, §4, §5, §6 and
      ARCHITECTURE §12; a shape of 08 a run proved, beside its UNVERIFIED mark. A "needs promote" for 05's Q2, an
      answer to 06's Q1 other than a `200` with a `review_apps` list, a "no" for 07's Q4, or a "no" for the replaced
      deployment of 07's Q6 (3.4's `settle` failing at its bound naming a holder from before where the new deployment
      is SUCCESS, or at once on 07's sentence of no REMOVED deployment) goes into ARCHITECTURE §12 as a finding against
      that change. Verify: `grep -n 'ran green'
      docs/TESTING.md` shows the dated line; `grep -n 'OQ-4\|OQ-3b' docs/ARCHITECTURE.md` shows the dated answers.

## 8. Documentation

- [ ] 8.1 Rewrite `docs/TESTING.md` §3 in full: `tests/live/` and its modules, the marker deselected by default and
      `make test-live`, the values (the template and its sandbox comments, the environment first, `.env.live` of the
      running checkout, the exception to §1 and its limits), the suite's keychain behind 02's seam, the workflow and its
      guards, the sandboxes with what each credential reaches and the sandbox app (design.md D16), the two rounds and
      `settle`, the Railway page of digests, the stand-in's answers, the teardown by the run's names, the extras'
      commands apart from the owner's login, the skip rule, no value in a report, the probes, cost, and that the
      Railway token stays by hand until MAX-17, keeping 7.13's record of the runs. §1 points to §3 for the exception,
      and its harness bullet adds the subprocess `pytest --collect-only` runs with `--no-cov -p no:cacheprovider`, which
      collect without running a test. Verify: `grep -n 'tests/live\|make test-live\|env.example.live\|assert_no_skips\|
      settle\|live.json' docs/TESTING.md` finds each; `grep -n 'collect-only' docs/TESTING.md` finds §1's bullet.
- [ ] 8.2 `docs/ARCHITECTURE.md` §12: L1–L5 under the next free OQ numbers, and dated notes on OQ-3, OQ-4 and OQ-7 and
      on each sibling question of design.md "Questions handed to the live suite", naming this change's task that
      settles it. `AGENTS.md` "Code Structure":
      `tests/live/` and the probes; "Writing Tests": a live test's rules in three lines pointing to TESTING §3.
      `CHANGELOG.md` `## Unreleased` / `### Added`: "An on-demand live suite against sandboxes (`make test-live`, the
      `live` workflow); a store can take its lines out (`remove_secrets`)". Verify: `uv run pytest
      tests/unit/test_release_docs.py -q`; `grep -n 'live suite\|remove_secrets' docs/ARCHITECTURE.md AGENTS.md
      CHANGELOG.md`.
- [ ] 8.3 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Workflow follow-up

- Archive the change after its last pull request is merged, and after 01, 05, 06, 07 and 11 are archived, since its
  MODIFIED and RENAMED requirements need 01's and 11's capabilities in `openspec/specs/` and its ADDED connector
  requirements belong beside 05's, 06's and 07's (design.md, Migration Plan) (`/openspec-archive-change 10-live-suite`).
- The answer to OQ-4 goes to MAX-17 (the Railway token provider), which plans that provider and its live test.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| testing/live-suite: Live tests run only when asked for | A plain run deselects the live tests | `tests/unit/test_live_suite.py::test_a_plain_run_deselects_the_live_tests` | 1.2 |
| testing/live-suite: Live tests run only when asked for | make test-live runs the live tests alone | `tests/unit/test_live_suite.py::test_make_test_live_selects_only_the_live_tests` | 3.1 |
| testing/live-suite: Live tests run only when asked for | A live test without the marker is caught | `tests/unit/test_live_suite.py::test_a_test_without_the_marker_is_named`; `tests/unit/test_live_suite.py::test_every_live_test_carries_the_marker` | 1.2 |
| testing/live-suite: Sandbox values come from the environment or .env.live | The environment wins over the file | `tests/unit/test_live_suite.py::test_the_environment_wins_over_the_file` | 1.4 |
| testing/live-suite: Sandbox values come from the environment or .env.live | The file fills a name the environment lacks | `tests/unit/test_live_suite.py::test_the_file_fills_a_name_the_environment_lacks` | 1.4 |
| testing/live-suite: Sandbox values come from the environment or .env.live | A name the template does not list is not read | `tests/unit/test_live_suite.py::test_a_name_outside_the_template_is_not_read` | 1.4 |
| testing/live-suite: A test with missing values skips and names them | A missing key skips one sandbox | `tests/unit/test_live_suite.py::test_a_missing_name_skips_its_sandbox_alone` | 1.4 |
| testing/live-suite: The live workflow runs only by hand on main | A pull request starts no live run | `tests/unit/test_ci_workflows.py::test_live_starts_only_on_dispatch` | 1.3 |
| testing/live-suite: The live workflow runs only by hand on main | A dispatch on another branch runs nothing | `tests/unit/test_ci_workflows.py::test_live_runs_only_on_main` | 1.3 |
| testing/live-suite: The live workflow runs only by hand on main | The sandbox values stay in one step | `tests/unit/test_ci_workflows.py::test_live_reads_its_values_in_one_step_of_the_live_job` | 1.3 |
| testing/live-suite: The live workflow runs only by hand on main | The job can write nothing and keeps nothing | `tests/unit/test_ci_workflows.py::test_live_holds_contents_read_alone_and_keeps_nothing` | 1.3 |
| testing/live-suite: One live run at a time, never cancelled by another | A second dispatch waits | `tests/unit/test_ci_workflows.py::test_live_runs_one_at_a_time_and_is_never_cancelled` | 1.3 |
| testing/live-suite: A skipped or empty live run fails the workflow | One skip fails the run | `tests/unit/test_assert_no_skips.py::test_a_skip_fails_and_is_named`; `tests/unit/test_ci_workflows.py::test_live_fails_on_a_skipped_test` | 1.6 |
| testing/live-suite: A skipped or empty live run fails the workflow | An empty report fails the run | `tests/unit/test_assert_no_skips.py::test_an_empty_report_fails` | 1.6 |
| testing/live-suite: A skipped or empty live run fails the workflow | A missing report fails the run | `tests/unit/test_assert_no_skips.py::test_a_missing_or_unreadable_report_fails` | 1.6 |
| testing/live-suite: A skipped or empty live run fails the workflow | A complete run passes | `tests/unit/test_assert_no_skips.py::test_a_complete_report_passes` | 1.6 |
| testing/live-suite: Each store runs two rounds against its sandbox | The second round replaces the first key in the environment | `tests/live/test_github_store.py::test_two_rounds_replace_the_key_in_the_environment` (run in 7.10) | 3.1 |
| testing/live-suite: Each store runs two rounds against its sandbox | A store that runs something is restarted | `tests/live/test_scalingo_store.py::test_two_rounds_restart_the_app` (run in 7.10) | 3.3 |
| testing/live-suite: A prune that waits for a restart is retried within a bound | The drift clears | `tests/unit/test_live_suite.py::test_settle_passes_once_prune_exits_0_after_naming_the_deployment`; `tests/live/test_deploybase_store.py::test_two_rounds_rebuild_the_project` (run in 7.10) | 1.5, 3.2 |
| testing/live-suite: A prune that waits for a restart is retried within a bound | Another reason fails at once | `tests/unit/test_live_suite.py::test_settle_fails_at_once_on_another_reason` | 1.5 |
| testing/live-suite: A prune that waits for a restart is retried within a bound | The bound fails the test | `tests/unit/test_live_suite.py::test_settle_fails_at_the_bound_naming_the_last_line` | 1.5 |
| testing/live-suite: The redeployed Railway service runs on the second key | The service reads the upserted key | `tests/unit/test_live_suite.py::test_the_page_of_the_second_key_passes`; `tests/live/test_railway_store.py::test_two_rounds_redeploy_the_service` (run in 7.10) | 3.4 |
| testing/live-suite: The redeployed Railway service runs on the second key | The service still runs on the first key | `tests/unit/test_live_suite.py::test_the_page_of_the_first_key_fails_naming_the_variable` | 3.4 |
| testing/live-suite: The stand-in answers the questions a round asks and no other | The earlier made-here key is ended after a yes | `tests/unit/test_live_suite.py::test_a_kept_ledger_record_fails_the_round`; `tests/live/test_github_store.py::test_two_rounds_replace_the_key_in_the_environment` (run in 7.10) | 1.5, 3.1 |
| testing/live-suite: The stand-in answers the questions a round asks and no other | An unexpected question fails the test | `tests/unit/test_live_suite.py::test_an_unexpected_question_fails_naming_it` | 1.5 |
| testing/live-suite: Each provider runs two rounds against its sandbox | The earlier OpenRouter key is revoked | `tests/live/test_openrouter_key.py::test_two_cycles_revoke_the_earlier_key` (run in 7.10) | 4.1 |
| testing/live-suite: Each provider runs two rounds against its sandbox | A role password is reset twice | `tests/live/test_neon_role_password.py::test_two_cycles_reset_the_password` (run in 7.10) | 5.5 |
| testing/live-suite: The OpenRouter sandbox key is capped at 1 USD | A guardrail above 1 USD stops the test | `tests/unit/test_live_suite.py::test_a_guardrail_above_one_dollar_is_refused` | 1.5 |
| testing/live-suite: Every live test leaves no name of its run behind | A failed round is still cleaned up | `tests/unit/test_live_suite.py::test_the_teardown_runs_after_a_failure` | 1.5 |
| testing/live-suite: Every live test leaves no name of its run behind | A leftover is reported by name | `tests/unit/test_live_suite.py::test_a_leftover_is_named_without_its_value` | 1.5 |
| testing/live-suite: Live names are unique to the run | Another run's key survives a teardown | `tests/unit/test_live_suite.py::test_the_teardown_leaves_another_runs_names_alone` | 1.5 |
| testing/live-suite: Live names are unique to the run | A second attempt of a run names apart | `tests/unit/test_live_suite.py::test_run_names_are_unique_per_attempt_and_short` | 1.4 |
| testing/live-suite: No sandbox value reaches the output or the report | The captured output holds no value | `tests/unit/test_live_suite.py::test_the_output_check_finds_a_value`; `tests/live/test_openrouter_key.py::test_two_cycles_revoke_the_earlier_key` (run in 7.10) | 1.5, 4.1 |
| testing/live-suite: No sandbox value reaches the output or the report | A printed part of a value is found | `tests/unit/test_live_suite.py::test_the_output_check_finds_a_part_of_a_structured_value` | 1.5 |
| testing/live-suite: No sandbox value reaches the output or the report | A leak is reported by name alone | `tests/unit/test_live_suite.py::test_a_leak_is_reported_by_name_alone` | 1.5 |
| testing/live-suite: The template names every sandbox value | A name outside the template is caught | `tests/unit/test_live_suite.py::test_every_name_the_suite_reads_is_a_template_line` | 1.4 |
| testing/live-suite: The template names every sandbox value | The filled file is never committed | `tests/unit/test_live_suite.py::test_the_live_value_file_is_ignored_by_git` | 1.3 |
| testing/live-suite: The probes run apart from the suite and print no value | The probes are not collected | `tests/unit/test_live_suite.py::test_the_probes_are_not_collected` | 6.1, 6.2 |
| testing/live-suite: The probes run apart from the suite and print no value | A probe prints no value | `tests/unit/test_live_suite.py::test_the_railway_probe_prints_no_value`; `tests/unit/test_live_suite.py::test_the_policies_probe_prints_no_value` | 6.1, 6.2 |
| testing/live-suite: The probes run apart from the suite and print no value | The policies probe leaves nothing of its run | `tests/unit/test_live_suite.py::test_the_policies_probe_ends_what_it_made_after_a_failure` | 6.2 |
| testing/live-suite: The probes run apart from the suite and print no value | What a probe could not end is named | `tests/unit/test_live_suite.py::test_the_railway_probe_names_a_token_it_could_not_delete` | 6.1 |
| core/model: The operations of a provider and a store | The built-ins under their new names | `tests/unit/test_model.py::test_every_built_in_offers_its_operations_under_their_new_names` | 01 (11.1), 2.5 |
| core/model: The operations of a provider and a store | Every built-in store takes lines out | `tests/unit/test_model.py::test_every_built_in_store_takes_lines_out` | 2.5 |
| core/model: The operations of a provider and a store | No step removes a line | `tests/unit/test_steps.py::test_no_step_removes_a_line` | 2.5 |
| connectors/github-store: A removal takes out the named lines the store holds | A secret and a variable are taken out | `tests/unit/test_github_store.py::test_remove_takes_out_what_the_store_lists` | 2.1 |
| connectors/github-store: A removal takes out the named lines the store holds | A Dependabot secret is taken out | `tests/unit/test_github_store.py::test_remove_takes_a_dependabot_secret_out` | 2.1 |
| connectors/deploybase: A removal takes out the named lines the store holds | A removal takes out the place's entry alone | `tests/unit/test_deploybase_store.py::test_a_removal_takes_out_the_place_s_entry_alone` | 2.2 |
| connectors/deploybase: A removal takes out the named lines the store holds | A refused removal is named | `tests/unit/test_deploybase_store.py::test_a_refused_removal_is_named` | 2.2 |
| connectors/scalingo: A removal takes out the named lines the store holds | A variable is taken out by its id | `tests/unit/test_scalingo_store.py::test_a_variable_is_taken_out_by_its_id` | 2.3 |
| connectors/scalingo: A removal takes out the named lines the store holds | A refused removal is named | `tests/unit/test_scalingo_store.py::test_a_refused_removal_is_named` | 2.3 |
| connectors/scalingo: A removal takes out the named lines the store holds | A variable gone since the list counts as removed | `tests/unit/test_scalingo_store.py::test_a_variable_gone_since_the_list_counts_as_removed` | 2.3 |
| connectors/railway: A removal takes out the named lines the store holds | A variable is taken out | `tests/unit/test_railway_store.py::test_a_variable_is_taken_out` | 2.4 |
| connectors/railway: A removal takes out the named lines the store holds | A refused removal is named without the error's message | `tests/unit/test_railway_store.py::test_a_refused_removal_is_named_without_the_error_s_message` | 2.4 |
| delivery/own-keys: The table has the three GitHub places | The places are the three GitHub stores | `tests/unit/test_own_keys.py::test_the_places_are_the_three_github_stores` | 1.3 |
