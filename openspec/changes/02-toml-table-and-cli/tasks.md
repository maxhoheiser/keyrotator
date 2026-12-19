# Tasks

Every task needs 01 (`01-core-port`) on `main`: the model, the value files, the steps with their thirteen commands,
the seams `safety.run`, `safety.ask` and `connections.Keychain`, and the GitHub, by-hand, made-here and OpenRouter
connectors (design.md Context, A1 to A3). Every test carries the `unit` marker, holds no credential, writes what it
needs under `tmp_path` with generated values, fakes `git` through `safety.run` and a service through `safety.ask`, and
patches nothing of a library (TESTING §1). Each task is one commit that passes
`make lint && uv run pytest tests/unit -q && make specs`.

## 1. Dependencies

- [ ] 1.1 Add `pydantic` and `pyyaml` to the runtime with `uv add pydantic pyyaml`, and take `pyyaml` out of the
      `dev` group (design.md Decisions 1 and 12). `uv.lock` changes with them.

      Verify: `uv lock --check` passes; `uv run python -c "import pydantic, yaml"` exits 0; `grep -n pyyaml
      pyproject.toml` prints one line, under `dependencies`; `uv run pytest tests/unit -q` passes unchanged.

## 2. The table

- [ ] 2.1 Add `keyrotator/table.py` with the models of `[settings]`, `[places.<n>]` and the GitHub store,
      `[connections.<n>]` and `[guardrails.<n>]` (design.md Decisions 1, 4 and 5), `parse(text, root) -> Table`
      (pass 1), `build(table, root) -> Config` for these sections with no key yet, `TableError(Failure)` holding every
      line, and the error lines of Decision 3. Every model is strict, closed and hides its input; the store is a union on `type`.

      Verify: `uv run pytest tests/unit/test_table.py -q`, with the tests the Scenario coverage table gives task 2.1:
      the defaults and the refusals of `[settings]`, the template by default, the three GitHub stores through 01's
      `envs` command (`COMMANDS["envs"](config, [])`, its output read with `capsys`), an environment beside an app, a
      guardrail with `monthly_usd = 0` and with `models = []`, the places in the table's order, and a generated string
      under `expiry_warning_days` that appears in no line of the `TableError`.
- [ ] 2.2 Add `keyrotator/tries.py` with `HttpTry` and its entry model (design.md Decision 7): the method, the URL
      template through `safety.secure` with `hosts`, percent-encoded placeholders, `bearer`, `header` and `basic`,
      constant headers, the POST form, `expect`, and the answer `<service> answers <status>`, the OAuth error word and
      `<service> did not answer`. Add to `docs/VENDOR-FACTS.md` a section on OAuth error answers with RFC 6749 §5.2
      (the `error` codes and their character set, status 400), the source of the error word.

      Verify: `uv run pytest tests/unit/test_http_try.py -q -k "not refused_token and not proves_it and not
      openrouter"`, against a fake `safety.ask` that records each request: one GET with the bearer and `Accept`; one
      POST with `Authorization: Basic` of the client and its secret and the form; a `302` with a `Location` on another
      host fails with `answers 302` after one request; a base on another host and an `http://` base fail with the
      sentences of `safety.secure` and record no request; `a/b c` becomes `a%2Fb%20c`; an equal pair of entries
      builds equal, hashable `HttpTry` objects. `grep -n "rfc6749#section-5.2" docs/VENDOR-FACTS.md` prints the entry.
- [ ] 2.3 Add the keys: `[keys.<n>]` with `base`, the providers `by-hand`, `made-here` and `openrouter`, `targets`
      and `shared` (one target per file, the key tool's `shared`), and `try` with the types `http` and `openrouter`
      (the latter 01's `try_openrouter`, role `key`); `[probes.<n>]`, `[stand_ins]`, `[not_tried]` and
      `[environment]`; and the whole `Config` of design.md Decision 4, the try's `role` and `cost` going to `ByHand`
      (Decision 6) and its `service` to `HttpTry`.

      Verify: `uv run pytest tests/unit/test_table.py tests/unit/test_http_try.py -q`, with the tests the Scenario
      coverage table gives task 2.3: `targets` of a key listed one by one and of a shared key (01's
      `COMMANDS["targets"]`), a made-here key, the path `keys.vendor.provider.service` without `by-hand`, and through
      01's `check envs` with a fake terminal and a fake `safety.ask`: the probe `Vendor API` answered `401` with
      `{"error": "invalid_client"}` and `200`, and the probe `OpenRouter key` answered `200` on `GET /key` in the shape
      of VENDOR-FACTS §6; the captured output holds no generated value. Two keys whose tries differ only by `role` hold
      equal try objects.
- [ ] 2.4 Add pass 2, the references (design.md Decisions 2 and 7): every target's file is a place's; a place's file
      is of the form `.env.<x>` or it names its template, and no two places share a file; paths stay inside the root;
      the word rules (names, `all`, `envs`, a key's name and kind against the places' names and files); one key per
      file and variable; exactly one of `targets` and `shared`; a `try` for every by-hand key and for no other, and
      its `role` given or defaulted; a provider's `connection` and `guardrail` exist; a try's roles given, the key's
      role in the request and out of the URL, a probe's credential role out of the URL, `hosts` with a base and
      without one otherwise; `called_in` naming no `.env` file or the ledger; `[stand_ins]` naming places' files;
      `[not_tried]` patterns that compile. Each error is a line with its path, in the table's order.

      Verify: `uv run pytest tests/unit/test_table.py -q`, with the tests the Scenario coverage table gives task 2.4;
      each asserts the exact path its scenario names and that the table did not load.
- [ ] 2.5 Add the rule that the table holds no value (design.md Decision 9): every string against `KEY_SHAPES`, the
      names of `headers`, `args` and `environment` against `CREDENTIAL` upper-cased with `-` read as `_`, a `form`
      field of such a name holding nothing but placeholders, and `Authorization` in `headers`.

      Verify: `uv run pytest tests/unit/test_table.py -q -k "pasted or constant_header or placeholder_under"`: a
      generated string with the shape of an OpenRouter key under `issued_by` is refused at
      `keys.vendor.provider.issued_by` and is in no line; `headers = { X-Api-Key = … }` and `headers = { Authorization
      = … }` are refused at their path; `form = { password = "{password}" }` loads.

## 3. Python of the repository

- [ ] 3.1 Add `type = "python"` to the providers, the stores and the tries (design.md Decision 8): `ref` checked as
      `<module>:<name>`, the root first on `sys.path`; a provider or store imported and built with `args` when the
      table loads and checked for the method names of its protocol; a try as `PythonTry`, imported at its first call
      and given `args` beside the roles; the lines for a module that cannot be imported, a missing name and an object
      without its protocol. A python try names its `role`.

      Verify: `uv run pytest tests/unit/test_table.py -q -k "python or reference or import or module or
      built_in_type or role_nothing"`, with a module written under `tmp_path` for the cases that import and `sys.path` and
      `sys.modules` restored after each: `targets` runs and imports nothing where the try's module is missing;
      `ref = "scripts/key_tries.py"` is refused at its path; `check client` fails that key with the line naming the
      ref, `keys.client.try` and `uv run keyrotator`, and the other keys are still checked; a store whose module is
      missing is a table error at `places.app.store`; a module without `try_client` fails with a line naming both;
      `type = "vault"` names `github` and `python`; a python try without `role` is refused at `keys.client.try.role`.

## 4. keyrotator lint

- [ ] 4.1 Add `keyrotator/lint.py` with `run(config, table, root, words) -> int`: no word, the findings printed one per
      line as `<file>: <sentence>`, the key tool's closing line (design.md Decision 12); the checks "every place has
      its template and every template its place" and "git ignores the value files and the ledger and keeps the
      templates", the latter through one `git -C <root> check-ignore -z --verbose --non-matching --stdin` with the
      paths on stdin. `safety.run` gains a keyword naming the exit statuses that are an answer (default 0 alone),
      with a test that 1 is a failure without it. Add `docs/VENDOR-FACTS.md` §8 Git with `git check-ignore`'s exit
      statuses, its `-z` record and the empty fields of a non-matching path, with its URL.

      Verify: `uv run pytest tests/unit/test_lint.py -q`, with the tests the Scenario coverage table gives task 4.1;
      the test that lint opens no value file sets every value file and the ledger to mode 000 and expects
      `lint: done.`; the fake `run` asserts that no value file's path is among its arguments. `grep -n "git-check-ignore"
      docs/VENDOR-FACTS.md` prints the entry.
- [ ] 4.2 Add the template checks: every target's variable, ident and needs a line of its template and its variable
      a `# secret` line in a GitHub store's; every wanted `# secret` line known to a target of that file; every target
      variable and GitHub secret listed with a placeholder or nothing; no string of a template with a key's shape,
      named by its line number (design.md Decision 12).

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "template or secret or shape or variable"`, with the tests the
      Scenario coverage table gives task 4.2; the generated strings of the filled-secret and key-shape cases appear
      nowhere in the output.
- [ ] 4.3 Add the workflow checks (design.md Decision 12): the reads of every workflow by its jobs' environments,
      `GITHUB_TOKEN` left out; each read a line of its kind in the template of its environment's place or of the
      repository variables; no secret outside an environment and none in the repository variables' template; an
      environment that is an expression a finding; every line of a GitHub store's template read; every environment a
      place's; a workflow that is not YAML a finding with its line. Add to `docs/VENDOR-FACTS.md` §7 the workflow
      syntax of `jobs.<job_id>.environment` and the `secrets` and `vars` contexts, with their URLs.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "workflow or environment or repository or github_token or
      nothing_reads or ends_with"`, with the tests the Scenario coverage table gives task 4.3; a workflow with a flow mapping
      (`environment: {name: ci}`) reads as the environment `ci`. `grep -n "jobsjob_idenvironment\|secrets-context"
      docs/VENDOR-FACTS.md` prints both entries.
- [ ] 4.4 Add the OpenRouter checks: every key under a guardrail has its name as `base`, which begins with
      `settings.name` and a hyphen; for a guardrail with `called_in`, every model named in one of its files and every
      `openrouter/<provider>/<model>` they name one of its models; no matched file whose name begins with `.env`, a
      place's file or the ledger is opened.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "guardrail or model or base_apart"`, with the tests the
      Scenario coverage table gives task 4.4, and one where `called_in = ["*"]` matches a `.env.test` of mode 000 and
      lint still ends.
- [ ] 4.5 Add the Makefile checks: targets read from the text with `$(NAME)` expanded from `NAME :=` and `NAME =`
      lines and their continuations, special targets skipped; every `keys-<word>` a command; `keys-guardrails` where
      the table has a guardrail and the Makefile `keys-` targets; the `github-env-<x>` targets one per place
      `github-<x>` of a GitHub store; no Makefile, no finding.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "make"`, with the tests the Scenario coverage table gives
      task 4.5, and one where a rule `$(KEY_TARGETS):` over a two-line `KEY_TARGETS :=` with a `\` is read whole; the
      fake `run` records no `make`.

## 5. Finding the table and the console script

- [ ] 5.1 Add `table.find(config_option, environ) -> (root, path)` (design.md Decision 10): `KEYROTATOR_ROOT`, else
      `git rev-parse --path-format=absolute --git-common-dir` through `safety.run`; `--config`, else
      `KEYROTATOR_CONFIG`, else `<root>/keyrotator.toml`; the lines for no checkout and no table. Port the key tool's
      `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` with `KEYROTATOR_ROOT`. Add to
      `docs/VENDOR-FACTS.md` §8 `git rev-parse --git-common-dir` and `--path-format`, with the URL.

      Verify: `uv run pytest tests/unit/test_cli.py -q -k "worktree or named or root_named or no_table or
      outside"`, with the tests the Scenario coverage table gives task 5.1. `grep -n "git-rev-parse"
      docs/VENDOR-FACTS.md` prints the entry.
- [ ] 5.2 Add `keyrotator/cli.py` and `[project.scripts] keyrotator = "keyrotator.cli:main"` (design.md Decision
      11): the global options, the usage line and exit 2, `--help` and `--version`, the table found and loaded with
      every `TableError` line printed as `keyrotator: <table>: <line>`, `COMMANDS` as 01's thirteen and `lint`, the
      failure line, the unexpected-error line, and the interrupt. Port the key tool's tests of `main`
      (`test_without_a_command_it_names_them_and_exits_two`,
      `test_a_command_that_opens_a_value_file_runs_from_a_terminal_only`,
      `test_the_two_tables_are_printed_and_nothing_is_read_or_called`,
      `test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone`,
      `test_the_six_steps_pass_once_the_stores_were_set`) through `cli.main`, with the prefix `keyrotator:`, the new
      usage line and, in the two-tables test, the one `git rev-parse` allowed (design.md Decision 15); a test of 01's
      that already proves the same step through `steps.COMMANDS` stays where it is.

      Verify: `uv run pytest tests/unit/test_cli.py -q`, with the tests the Scenario coverage table gives task 5.2;
      `uv run keyrotator --version` prints `keyrotator ` and the version; `uv run keyrotator` exits 2.

## 6. The consumers' tables

- [ ] 6.1 Add `tests/unit/fixtures/tables/example-sdk.toml`, leikom-sdk's table in neutral names exactly as design.md
      Decision 14 gives it, and `tests/unit/test_consumer_tables.py`. One test builds the same table in Python with the
      model's constructors as leikom-sdk's `rotate_keys.py` builds its own (`Place`, `GitHubStore`, `shared`,
      `ByHand` with an `HttpTry`, `Guardrail`, `OpenRouterKey`, the OpenRouter connection) and asserts that the loaded
      `Config` equals it. A second sends the key's try through a fake `safety.ask` and asserts what leikom-sdk's
      `try_leikom` sent: one GET to `<base>/estates` with `Authorization: Bearer`, the same `Accept`, a base on a host
      outside the two refused before any request, `200` an answer and `403` a failure.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q`; `grep -rinE
      "leikom|idwell|dualezustellung|hausmeister|\bres-" tests/unit/fixtures/tables` prints nothing.
- [ ] 6.2 Add `example-oauth-sdk.toml`, `example-mtls-sdk.toml` and `example-rpa.toml` under
      `tests/unit/fixtures/tables/`: idwell-sdk's, post-dualezustellung-sdk's and leikom-rpa's tables in neutral names,
      as design.md Decision 14 describes them (two keys of one POST try with `basic` and a form; a pair with `ident`,
      `needs`, `also` and a `python` try with `not_tried`; a place `.env` with its template, a `python` try with
      `cost`, a GET try with a literal URL and a named header). A test loads each, with no module of their `python`
      tries present, and asserts its keys, targets, roles and places.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q -k three`; the grep of 6.1 prints nothing.
- [ ] 6.3 Add a test that writes a whole repository around `example-sdk.toml` under `tmp_path`: its templates,
      `.gitignore`, the workflows `ci.yml`, `cd.yml` and `pr_agent.yml` reading what the templates list, a
      `.pr_agent.toml` naming the guardrail's models, and a Makefile with `keys-*` targets, `keys-guardrails` and
      `github-env-*` targets. lint passes on it; then each of the 17 cases of design.md Decision 12's table, what
      `test_key_table.py` checks, is broken in turn: each of the 13 lint cases makes lint exit 1 with a finding that
      names the broken file and name, and each of the 4 cases the table's rules took over makes the table fail to load
      at the path of the break.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q -k whole_repository`, parametrized over the 17
      cases.

## 7. Documents and the gate

- [ ] 7.1 Update `docs/ARCHITECTURE.md` (the planning pull request already added `tries.py` and PyYAML to §3 and §9,
      rewrote §5.2's example in sub-tables and opened the §13 decision log): a §5.5 with the schema table of
      design.md Decision 4 and the `http` try's fields; §5.4 says that providers and stores are imported at load and
      tries at their first call; §8 lists the checks as built, with the four that became the table's rules; §13
      gains the entries of design.md Migration Plan, each naming this change.

      Verify: `sed -n '/^### 5.2/,/^### 5.3/p' docs/ARCHITECTURE.md | sed -n '/^```toml/,/^```/p' | sed '1d;$d' |
      uv run python -c "import sys, tomllib; tomllib.loads(sys.stdin.read())"` exits 0; `grep -n "PyYAML\|tries.py"
      docs/ARCHITECTURE.md` prints the lines of §3 and §9.
- [ ] 7.2 Update `docs/TESTING.md` §2 (`test_http_try.py`, `test_cli.py`, `test_consumer_tables.py` and the fixtures
      under `tests/unit/fixtures/tables/`), `AGENTS.md` Code Structure (`table.py`, `tries.py`, `cli.py`, `lint.py`,
      and the console script in place of "No console script yet") and `CHANGELOG.md` `## Unreleased` / `### Added`
      (the `keyrotator` command, `keyrotator.toml` and `keyrotator lint`).

      Verify: `grep -n "keyrotator.cli:main\|tries.py" AGENTS.md` prints both; `grep -c "No console script yet"
      AGENTS.md` prints 0; `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 7.3 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| core/table: The table is found at the root of the main checkout | From a worktree | `tests/unit/test_cli.py::test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` | 5.1 |
| core/table: The table is found at the root of the main checkout | A table named on the command line | `tests/unit/test_cli.py::test_a_table_named_on_the_command_line_wins` | 5.1 |
| core/table: The table is found at the root of the main checkout | The root named | `tests/unit/test_cli.py::test_the_root_named_starts_no_git` | 5.1 |
| core/table: The table is found at the root of the main checkout | No table | `tests/unit/test_cli.py::test_no_table_is_one_line` | 5.1 |
| core/table: The table is found at the root of the main checkout | Outside a checkout | `tests/unit/test_cli.py::test_outside_a_checkout_is_one_line` | 5.1 |
| core/table: The whole table is validated before any step runs | A misspelt field | `tests/unit/test_cli.py::test_a_misspelt_field_is_named_and_no_step_runs` | 5.2 |
| core/table: The whole table is validated before any step runs | A number given as text | `tests/unit/test_table.py::test_a_number_given_as_text_is_refused_at_its_path` | 2.1 |
| core/table: The whole table is validated before any step runs | Not TOML | `tests/unit/test_cli.py::test_a_file_that_is_not_toml_is_one_line` | 5.2 |
| core/table: An error names its path and never a value | The type is no part of the path | `tests/unit/test_table.py::test_an_error_path_leaves_out_the_type` | 2.3 |
| core/table: An error names its path and never a value | The value stays out of the message | `tests/unit/test_table.py::test_a_refused_value_stays_out_of_the_message` | 2.1 |
| core/table: Settings take their defaults | No settings | `tests/unit/test_table.py::test_a_table_without_settings_gets_every_default` | 2.1 |
| core/table: Settings take their defaults | A setting out of range or outside the root | `tests/unit/test_table.py::test_a_setting_out_of_range_or_outside_the_root_is_refused` | 2.1 |
| core/table: A place is a value file and its store | The template by default | `tests/unit/test_table.py::test_a_place_takes_its_template_by_default` | 2.1 |
| core/table: A place is a value file and its store | A file of another form | `tests/unit/test_table.py::test_a_place_of_another_file_form_names_its_template` | 2.4 |
| core/table: A place is a value file and its store | One file, two places | `tests/unit/test_table.py::test_two_places_of_one_file_are_refused` | 2.4 |
| core/table: The GitHub store | The three GitHub stores | `tests/unit/test_table.py::test_the_three_github_stores` | 2.1 |
| core/table: The GitHub store | An environment and an app | `tests/unit/test_table.py::test_a_github_store_with_an_environment_and_an_app_is_refused` | 2.1 |
| core/table: A key names its provider and the lines that hold it | Targets listed one by one | `tests/unit/test_table.py::test_targets_listed_one_by_one` | 2.3 |
| core/table: A key names its provider and the lines that hold it | Both forms, or neither | `tests/unit/test_table.py::test_a_key_with_both_forms_or_neither_is_refused` | 2.4 |
| core/table: A key names its provider and the lines that hold it | A file no place has | `tests/unit/test_table.py::test_a_target_file_no_place_has_is_refused` | 2.4 |
| core/table: A shared key is one value in many files | One token in three files | `tests/unit/test_table.py::test_a_shared_key_is_one_target_per_file` | 2.3 |
| core/table: A word names a key or a place, never both | A key named like a place | `tests/unit/test_table.py::test_a_key_named_like_a_place_is_refused` | 2.4 |
| core/table: A word names a key or a place, never both | One line, two keys | `tests/unit/test_table.py::test_one_line_held_by_two_keys_is_refused` | 2.4 |
| core/table: The built-in providers | A guardrail the table lacks | `tests/unit/test_table.py::test_a_guardrail_the_table_lacks_is_refused` | 2.4 |
| core/table: The built-in providers | A secret made here | `tests/unit/test_table.py::test_a_secret_made_here_loads` | 2.3 |
| core/table: A key made by hand is tried by its try | A by-hand key without a try | `tests/unit/test_table.py::test_a_by_hand_key_without_a_try_is_refused` | 2.4 |
| core/table: A key made by hand is tried by its try | A try for a key its provider tries | `tests/unit/test_table.py::test_a_try_for_a_key_its_provider_tries_is_refused` | 2.4 |
| core/table: A key made by hand is tried by its try | A role nothing gives | `tests/unit/test_table.py::test_a_python_try_whose_role_nothing_gives_is_refused` | 3.1 |
| core/table: The http try sends one request | A bearer token | `tests/unit/test_http_try.py::test_a_bearer_token_is_one_get` | 2.2 |
| core/table: The http try sends one request | A form under basic authentication | `tests/unit/test_http_try.py::test_a_form_under_basic_authentication` | 2.2 |
| core/table: The http try sends one request | A redirect | `tests/unit/test_http_try.py::test_a_redirect_is_an_answer` | 2.2 |
| core/table: A base URL from a file goes to the table's hosts alone | A base on another host | `tests/unit/test_http_try.py::test_a_base_on_another_host_sends_nothing` | 2.2 |
| core/table: A base URL from a file goes to the table's hosts alone | A placeholder inside the path | `tests/unit/test_http_try.py::test_a_placeholder_inside_the_path_is_percent_encoded` | 2.2 |
| core/table: A base URL from a file goes to the table's hosts alone | A base without hosts | `tests/unit/test_table.py::test_a_base_url_without_hosts_is_refused` | 2.4 |
| core/table: An http try names only roles it is given | A placeholder no line fills | `tests/unit/test_table.py::test_a_placeholder_no_line_fills_is_refused` | 2.4 |
| core/table: An http try names only roles it is given | The key in the address | `tests/unit/test_table.py::test_the_key_in_the_address_is_refused` | 2.4 |
| core/table: The http try's answer | A refused token | `tests/unit/test_http_try.py::test_a_refused_token_names_the_status_and_the_oauth_word` | 2.3 |
| core/table: The http try's answer | An answer that proves it | `tests/unit/test_http_try.py::test_an_answer_that_proves_it` | 2.3 |
| core/table: The OpenRouter try | A key of no table | `tests/unit/test_http_try.py::test_the_openrouter_try_takes_a_key_of_no_table` | 2.3 |
| core/table: A table may name Python of the repository | A command that does not use it | `tests/unit/test_table.py::test_a_python_try_is_not_imported_by_targets` | 3.1 |
| core/table: A table may name Python of the repository | A malformed reference | `tests/unit/test_table.py::test_a_malformed_reference_is_refused` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A try under uvx | `tests/unit/test_table.py::test_a_try_that_cannot_be_imported_fails_its_check_with_one_line` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A store under uvx | `tests/unit/test_table.py::test_a_store_that_cannot_be_imported_stops_the_table` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A name the module lacks | `tests/unit/test_table.py::test_a_name_the_module_lacks_fails_with_one_line` | 3.1 |
| core/table: Connections and guardrails | A guardrail that limits nothing | `tests/unit/test_table.py::test_a_guardrail_that_limits_nothing_is_refused` | 2.1 |
| core/table: Connections and guardrails | A value file among the files of a guardrail | `tests/unit/test_table.py::test_a_value_file_among_a_guardrails_files_is_refused` | 2.4 |
| core/table: Probes and what check envs leaves alone | A pattern that is no regular expression | `tests/unit/test_table.py::test_a_pattern_that_is_no_regular_expression_is_refused` | 2.4 |
| core/table: Probes and what check envs leaves alone | Stand-ins of a file no place has | `tests/unit/test_table.py::test_stand_ins_of_a_file_no_place_has_are_refused` | 2.4 |
| core/table: The table holds no value | A key pasted into the table | `tests/unit/test_table.py::test_a_key_pasted_into_the_table_is_refused_unnamed` | 2.5 |
| core/table: The table holds no value | A credential as a constant header | `tests/unit/test_table.py::test_a_credential_as_a_constant_header_is_refused` | 2.5 |
| core/table: The table holds no value | A placeholder under a credential's name | `tests/unit/test_table.py::test_a_placeholder_under_a_credentials_name_loads` | 2.5 |
| core/table: Every type is chosen from the built-ins | A store of no built-in type | `tests/unit/test_table.py::test_a_store_of_no_built_in_type_names_the_known_types` | 3.1 |
| core/table: The table becomes the Config | The order of the table | `tests/unit/test_table.py::test_the_places_keep_the_tables_order` | 2.1 |
| core/table: The table becomes the Config | A table equal to the one written in Python | `tests/unit/test_consumer_tables.py::test_the_example_sdk_table_loads_into_the_config_python_builds` | 6.1 |
| core/cli: One console script runs every command | The table of keys | `tests/unit/test_cli.py::test_the_two_tables_are_printed_and_nothing_is_read_or_called` | 5.2 |
| core/cli: One console script runs every command | The six steps | `tests/unit/test_cli.py::test_the_six_steps_pass_once_the_stores_were_set` | 5.2 |
| core/cli: Each command takes its own flags | A flag of another command | `tests/unit/test_cli.py::test_a_flag_of_another_command_is_refused` | 5.2 |
| core/cli: Each command takes its own flags | A command without flags | `tests/unit/test_cli.py::test_a_command_without_flags_refuses_one` | 5.2 |
| core/cli: Global options come before the command | Help | `tests/unit/test_cli.py::test_help_names_every_command_and_its_flags` | 5.2 |
| core/cli: Global options come before the command | The version | `tests/unit/test_cli.py::test_version_prints_the_installed_version` | 5.2 |
| core/cli: Global options come before the command | A table option without its file | `tests/unit/test_cli.py::test_a_table_option_without_its_file_is_a_usage_error` | 5.2 |
| core/cli: Without a command the usage is printed | No command | `tests/unit/test_cli.py::test_without_a_command_it_names_them_and_exits_two` | 5.2 |
| core/cli: The exit status says how the command ended | Interrupted at a question | `tests/unit/test_cli.py::test_an_interrupt_is_one_line_and_130` | 5.2 |
| core/cli: A failure is one line | A word that names nothing | `tests/unit/test_cli.py::test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone` | 5.2 |
| core/cli: An unexpected error is named by its class | A provider that breaks | `tests/unit/test_cli.py::test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone` | 5.2 |
| core/cli: Commands that read no value run without a terminal | In a pipeline | `tests/unit/test_cli.py::test_lint_and_envs_run_without_a_terminal` | 5.2 |
| core/cli: Commands that read no value run without a terminal | A step without a terminal | `tests/unit/test_cli.py::test_a_command_that_opens_a_value_file_runs_from_a_terminal_only` | 5.2 |
| core/cli: targets and envs read the table alone | The two tables | `tests/unit/test_cli.py::test_the_two_tables_are_printed_and_nothing_is_read_or_called` | 5.2 |
| core/lint: lint reads no value | Value files nobody may read | `tests/unit/test_lint.py::test_lint_opens_no_value_file` | 4.1 |
| core/lint: Each finding is one line and lint ends with one | Two findings | `tests/unit/test_lint.py::test_each_finding_is_one_line_and_lint_ends_with_the_count` | 4.3 |
| core/lint: Each finding is one line and lint ends with one | A word | `tests/unit/test_lint.py::test_lint_takes_no_word` | 4.1 |
| core/lint: Every place has its template and every template its place | A template missing | `tests/unit/test_lint.py::test_a_missing_template_is_a_finding` | 4.1 |
| core/lint: Every place has its template and every template its place | A template of no place | `tests/unit/test_lint.py::test_a_template_of_no_place_is_a_finding` | 4.1 |
| core/lint: Every line of a key is a line of its template | A variable the template lacks | `tests/unit/test_lint.py::test_a_variable_the_template_lacks_is_a_finding` | 4.2 |
| core/lint: Every line of a key is a line of its template | A key kept as a variable | `tests/unit/test_lint.py::test_a_key_kept_as_a_variable_is_a_finding` | 4.2 |
| core/lint: Every secret a store wants is known to the table | A secret no key names | `tests/unit/test_lint.py::test_a_secret_no_key_names_is_a_finding` | 4.2 |
| core/lint: A template holds no value | A filled secret | `tests/unit/test_lint.py::test_a_filled_secret_is_a_finding_without_its_value` | 4.2 |
| core/lint: A template holds no value | A key's shape | `tests/unit/test_lint.py::test_a_key_shape_in_a_template_is_a_finding_by_line` | 4.2 |
| core/lint: git ignores the value files and the ledger and keeps the templates | A value file git would commit | `tests/unit/test_lint.py::test_a_value_file_git_would_commit_is_a_finding` | 4.1 |
| core/lint: git ignores the value files and the ledger and keeps the templates | A template git ignores | `tests/unit/test_lint.py::test_a_template_git_ignores_is_a_finding` | 4.1 |
| core/lint: Every name a workflow reads is a line of its store's template | A secret the template lacks | `tests/unit/test_lint.py::test_a_workflow_secret_the_template_lacks_is_a_finding` | 4.3 |
| core/lint: Every name a workflow reads is a line of its store's template | The token GitHub hands every run | `tests/unit/test_lint.py::test_github_token_is_no_finding` | 4.3 |
| core/lint: A secret is read from an environment alone | A secret of the repository | `tests/unit/test_lint.py::test_a_secret_of_the_repository_is_a_finding` | 4.3 |
| core/lint: A secret is read from an environment alone | An environment chosen at run time | `tests/unit/test_lint.py::test_an_environment_chosen_at_run_time_is_a_finding` | 4.3 |
| core/lint: Every line of a store's template is read | A line nothing reads | `tests/unit/test_lint.py::test_a_template_line_nothing_reads_is_a_finding` | 4.3 |
| core/lint: Every environment of a workflow is a place | An environment of no place | `tests/unit/test_lint.py::test_an_environment_of_no_place_is_a_finding` | 4.3 |
| core/lint: An OpenRouter key and its guardrail say whose they are | A guardrail named after another repository | `tests/unit/test_lint.py::test_a_guardrail_named_after_another_repository_is_a_finding` | 4.4 |
| core/lint: An OpenRouter key and its guardrail say whose they are | A base apart from its guardrail | `tests/unit/test_lint.py::test_a_base_apart_from_its_guardrail_is_a_finding` | 4.4 |
| core/lint: A guardrail names the models its callers call | A model the reviews call and the guardrail lacks | `tests/unit/test_lint.py::test_a_model_the_guardrail_lacks_is_a_finding` | 4.4 |
| core/lint: A guardrail names the models its callers call | A model nothing calls | `tests/unit/test_lint.py::test_a_model_nothing_calls_is_a_finding` | 4.4 |
| core/lint: The key targets of the Makefile are commands | A target of no command | `tests/unit/test_lint.py::test_a_make_target_of_no_command_is_a_finding` | 4.5 |
| core/lint: The key targets of the Makefile are commands | No target for the guardrails | `tests/unit/test_lint.py::test_no_make_target_for_the_guardrails_is_a_finding` | 4.5 |
| core/lint: The Makefile sends every GitHub store | A store without its target | `tests/unit/test_lint.py::test_a_github_store_without_its_make_target_is_a_finding` | 4.5 |
