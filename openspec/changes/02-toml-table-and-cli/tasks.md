# Tasks

Every task needs 00 (`00-repo-foundation`) and 01 (`01-core-port`) on `main`, with the names and the build order design.md Context lists from 01's
plan. Every test carries the `unit` marker, holds no credential, writes what it needs under `tmp_path` with generated
values, and hands its fakes in through a `table.Seams` of the `conftest.py` fixture and 01's constructors (a `runner`
answering one fake that records every call and answers `git` and `gh`, an `ask` fed documented answers, a `keychain`
answering a fake `Keychain`, the fake clock of `tests/unit/keytable.py`, 01's `Terminal` for `sys.stdin` and `input`);
it patches nothing of the package (TESTING §1, design.md Decisions 6 and 16). No test calls `cli.console`, the one place
the real seams are made. A `python` reference a test imports names a module this repository lacks (`repo_tries`,
`repo_stores`), never `scripts.*` (design.md Decision 16). A scenario whose THEN names a `keyrotator:` line on stderr or
an exit status is tested through `cli.main`, from task 2.2 on. Each task is one commit that passes
`make lint && uv run pytest tests/unit -q && make specs`, under 00's rules (design.md Context): a finding of its ruff
families is fixed, or answered by a per-file ignore or a `# noqa: <code>` with its reason in the comment line above,
and a dependency or type stub is added with `uv add` alone, never in `.pre-commit-config.yaml`. CI's `Unit Tests`
holds `keyrotator/` to 00's coverage floor of 90 % on each pull request; one below it adds tests.

**Two pull requests** (design.md Decision 17). PR 1 is sections 1 to 5 and its description opens with
`Part of MAX-6`; PR 2 is sections 6 to 8, starts from `main` once PR 1 is merged, and opens with `Closes MAX-6`. Each
gets one review; the change is archived after PR 2.

## 1. PR 1: the blocks copied from 01, and the dependency

- [ ] 1.1 Docs: hold this change's two MODIFIED blocks against 01's merged text (design.md Decision 18): core/steps
      "The commands are run by their word" and testing/unit-tests "Every test of the key tool is ported under its
      name", against `openspec/specs/core/steps/spec.md` and `openspec/specs/testing/unit-tests/spec.md` where 01 is
      archived, else `openspec/changes/01-core-port/specs/` on `main`. Where 01's merged wording differs from the
      copy, carry it into the block and keep only this change's edit (`lint` in the list and the usage line, the
      Config loaded after the usage check; no row given to change 02). Where neither differs, nothing is committed and
      the PR description says so; where one differs, the commit changes the plan, so stop for a new critic round,
      whose record `make specs` asks for, before 1.2.

      Verify: `diff` of each block against 01's merged requirement shows only the lines this change edits;
      `npx -y @fission-ai/openspec@2.3.0 validate 02-toml-table-and-cli --strict` passes; `make specs` passes, or
      names only the review record of this change after a difference was carried in.
- [ ] 1.2 Chore: add `pydantic` to the runtime with `uv add pydantic` (design.md Decision 1); `uv.lock` changes with
      it.

      Verify: `uv lock --check` passes; `uv run python -c "import pydantic"` exits 0; `grep -n pydantic
      pyproject.toml` prints one line, under `dependencies`; `uv run pytest tests/unit -q` passes unchanged.

## 2. PR 1: the table and the console script

- [ ] 2.1 Feature: add `keyrotator/table.py` with the models of `[settings]`, `[places.<n>]` and the GitHub store,
      `[connections.<n>]` and `[guardrails.<n>]` (design.md Decisions 1, 4 and 5): fields of the types TOML gives,
      the path type that stays inside the root; `parse(text) -> Table` (pass 1); `TableError(Failure)` holding every
      line; the error lines of Decision 3 (the tag left out, every line through `KEY_SHAPES.sub("[key]", …)`);
      `safety.Clock` (`now()`, an aware UTC time; `sleep(seconds)`) and `safety.SystemClock` as 06's design.md
      Decision 3 gives them, with the fake clock in `tests/unit/keytable.py` whose `sleep` moves `now` and records the
      pause; `Seams` with its four required fields (the runner's maker, `ask`, the keychain's maker, `clock`) and
      `Context` holding `ask` and `clock` (Decision 6), and the `seams` fixture in `tests/unit/conftest.py`;
      and `build(table, root, seams) -> Config` for these sections in 01 Decision 15's order: the root, `Settings` and
      environment; `seams.runner(environment, extra_paths)`, one `GitHubCli(run, root)`, the folder
      `settings.templates_dir(root)`; `seams.keychain()` and each connection once; each store
      `GitHubStore(cli, place.template_path(folder), …)`; `store_of` and `connection_of` as `match` blocks with precise
      return types; lists converted to tuples and frozensets.

      Verify: `uv run pytest tests/unit/test_table.py
      tests/unit/test_safety.py::test_the_system_clock_answers_an_aware_utc_time -q` (the test name 06 planned, so 06
      reuses it), with the tests the Scenario coverage table gives task 2.1,
      through `table.parse`, `table.build` with the `seams` fixture, whose fake records no call, and 01's
      `steps.COMMANDS["envs"](config, [])` read with `capsys`: the defaults and refusals of `[settings]`, the template
      by default, the three GitHub stores, an environment beside an app, a guardrail with `monthly_usd = 0` and with
      `models = []`, the places in the table's order; that two `GitHubStore`s of one table hold the same `GitHubCli`
      and each store's template equals `config.template_of(place.file)`; and that `Seams()` without arguments, and
      `Seams` without `clock`, is a `TypeError`. `make lint` passes `PLC0415` and mypy strict on `table.py`.
- [ ] 2.2 Feature: add discovery and the console script (design.md Decisions 3, 11 and 12, PR 1's part):
      `table.main_checkout(environ, run)` and `table.find(option, environ, seams) -> Found(root, path)` with the lines
      for no checkout, no default table and a named table that does not exist; `steps.dispatch(words, config)`, which
      checks the word first and calls `config()` inside 01's handlers, and the helper `main` of `tests/unit/keytable.py`
      handing it `lambda: config`; `keyrotator/cli.py` with `main(argv, *, seams)`, `seams` required: the global
      options, `--help` (the usage line, one line per command, the options) and `--version`, `--config` without a
      file, the `config` function that finds, reads, parses and builds, a `TableError` printed line by line (the TOML
      decoder's line masked like the others) and then its count, and the interrupt; and `console()`, which alone makes
      `Seams(runner=Runner, ask=safety.ask, keychain=default_keychain, clock=SystemClock())` and returns
      `main(sys.argv[1:], seams=…)`; `[project.scripts] keyrotator = "keyrotator.cli:console"`. Port the key tool's
      `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` into `tests/unit/test_table.py`
      (a fake `run` answering `<tmp_path>/main/.git`), change its row of `tests/unit/fixtures/key_tool_tests.tsv`
      from `02` to `tests/unit/test_table.py`, and change 01's
      `test_every_test_of_the_key_tool_is_ported_under_its_name` to assert no `02` row, 174 rows in files and exactly
      one rename (testing/unit-tests, MODIFIED). Add `test_a_usage_error_loads_no_config` to
      `tests/unit/test_commands.py`. Add to `docs/VENDOR-FACTS.md` a section "Git", under the next free number, with
      `git rev-parse --git-common-dir` and `--path-format=absolute` and its URL.

      Verify: `uv run pytest tests/unit/test_cli.py tests/unit/test_table.py tests/unit/test_commands.py
      tests/unit/test_test_rules.py -q`, with the tests the Scenario coverage table gives task 2.2; the five ported
      `main` tests of `test_commands.py` pass unchanged in name and assertion; the port-list test fails when a row is
      set back to `02`; `uv run keyrotator --version` prints `keyrotator ` and the version and `uv run keyrotator` exits
      2, the only two runs of `console`, neither of which uses a seam; `grep -rn "console(" tests/unit` prints nothing;
      `grep -n "git-rev-parse" docs/VENDOR-FACTS.md` prints the entry.
- [ ] 2.3 Feature: add `keyrotator/tries.py` with `HttpTry` and its entry model (design.md Decision 8): the method, the
      URL template through `safety.secure` with `hosts`, percent-encoded placeholders, `bearer`, `header` and `basic`,
      constant headers, the POST form, `expect`, the `ask` field, and the answer through `safety.refused` and
      `safety.said`, every known key's shape in what `said` returns printed as `[key]`. Add to `docs/VENDOR-FACTS.md` a
      section "OAuth 2.0 error answers", under the next free number, with RFC 6749 §5.2 (the `error` codes, their
      character set, status 400) and its URL.

      Verify: `uv run pytest tests/unit/test_http_try.py -q`, with the tests the Scenario coverage table gives task 2.3,
      against a fake `ask` that records each request: one GET with the bearer and `Accept`; one POST with
      `Authorization: Basic` of the client and its secret and the form; a `302` with a `Location` on another host fails
      with `answers 302` after one request; a base on another host and an `http://` base fail with the sentences of
      `safety.secure` and record no request; `a/b c` becomes `a%2Fb%20c`; a `400` whose `error` is a generated string
      with an OpenRouter key's shape fails with `Vendor API answers 400 ([key])` and not the string; an equal pair of
      entries builds equal, hashable `HttpTry` objects. `grep -n "rfc6749#section-5.2" docs/VENDOR-FACTS.md` prints the
      entry.
- [ ] 2.4 Feature: add the keys: `[keys.<n>]` with `base`, the providers `by-hand`, `made-here` and `openrouter`
      (`provider_of`), `targets` and `shared` (one target per file, the key tool's `shared`), and `try` with the types
      `http` and `openrouter` (`try_of`; 01's `OpenRouterTry(ask, warning_days)`, role `key`); `[probes.<n>]`,
      `[stand_ins]`, `[not_tried]` and `[environment]`; the whole `Config` of design.md Decision 4 in 01 Decision 15's
      order, with one `Tries()` handed to every `ByHand(…, tries=tries)`, `OpenRouterKey(guardrail, connections[name],
      ask)` holding the one connection object of its name, the try's `role` and `cost` on `ByHand` (Decision 7) and its
      `service` and the table's `ask` on `HttpTry`.

      Verify: `uv run pytest tests/unit/test_table.py tests/unit/test_cli.py tests/unit/test_http_try.py -q`, with the
      tests the Scenario coverage table gives task 2.4, through `cli.main` with `Seams` of fakes and a fake terminal:
      the targets of a key listed one by one and of a shared key, both lines of the shared `api`, a made-here key, a
      misspelt field, the path `keys.vendor.provider.service` without `by-hand`, the flag refusals, the six steps, an
      interrupt at the question of `push`, a word that names nothing, a try whose request raises, `targets` and `envs`
      without a terminal and with `git rev-parse` as their only process, `push` without a terminal over value files and
      a ledger of mode 000, `check envs` with the probe `Vendor API` answered `401` with `{"error": "invalid_client"}`
      and `200` and the probe `OpenRouter key` answered `200` on `GET /key` in the shape of VENDOR-FACTS §6, one sign-in
      for two keys, and one `gh repo view` for a push to two stores; the captured output holds no generated value.
- [ ] 2.5 Feature: add pass 2, the references (design.md Decisions 2 and 8): every target's file is a place's; a place's
      file is of the form `.env.<x>` or it names its template, and no two places share a file; the word rules; one key
      per file and variable; exactly one of `targets` and `shared`; a `try` for every by-hand key and for no other, its
      `role` given or defaulted; a provider's `connection` and `guardrail` exist; a try's roles given, the key's role in
      the request and out of the URL, a probe's credential role out of the URL; `hosts` with a leading `{role}` and the
      text after it empty or beginning with `/`; a literal URL beginning `https://`, with no placeholder before the next
      `/` and no `hosts`; `called_in` naming no `.env` file or the ledger; `[stand_ins]` naming places' files;
      `[not_tried]` patterns that compile; `settings.name` where a guardrail exists. Each error is a line with its path,
      in the table's order.

      Verify: `uv run pytest tests/unit/test_table.py -q`, with the tests the Scenario coverage table gives task 2.5;
      each asserts the exact path its scenario names and that the table did not load.
- [ ] 2.6 Feature: add the rule that the table holds no value (design.md Decision 10): every string against
      `KEY_SHAPES`, the names of `headers`, `args` and `environment` against `CREDENTIAL` upper-cased with `-` read as
      `_`, a `form` field of such a name holding nothing but placeholders, and `Authorization` in `headers`.

      Verify: `uv run pytest tests/unit/test_table.py -q -k "pasted_into or constant_header or placeholder_under"`:
      through `cli.main`, a generated string with the shape of an OpenRouter key under `issued_by` is refused at
      `keys.vendor.provider.issued_by` and is in neither stdout nor stderr; `headers = { X-Api-Key = … }` and
      `headers = { Authorization = … }` are refused at their path; `form = { password = "{password}" }` loads.

## 3. PR 1: Python of the repository

- [ ] 3.1 Feature: add `type = "python"` to the providers, the stores and the tries (design.md Decision 9): `ref`
      checked as `<module>:<name>`, the root first on `sys.path`; a provider or store imported and built with `args`
      by `build` and checked for the method names of its protocol, its failure a `TableError` of one line; a try as
      `PythonTry`, imported at its first call and given `args` beside the roles, its failure the check's; the line
      `<path>: names <ref>, which this environment cannot import`, a missing name and an object without its protocol.
      A python try names its `role`.

      Verify: `uv run pytest tests/unit/test_table.py -q -k "python or reference or import or module or registered_type
      or role_nothing"`, through `cli.main`, with a module `repo_tries.py` or `repo_stores.py` written under `tmp_path`
      for the cases that import (names this repository lacks, since pytest has already imported its `scripts` package;
      design.md Decision 16), the root prepended with `monkeypatch.syspath_prepend` and `repo_tries` and `repo_stores`
      dropped from `sys.modules` after each: `targets` runs and imports nothing where the try's module is missing;
      `ref = "tries/repo_tries.py"` is refused at its path; `check client` fails that key with the line holding
      `keys.client.try: names repo_tries:try_client` and `uv run keyrotator`, and the other keys are still checked; a
      store whose module is missing stops `envs` with the line of `places.app.store`; a `repo_tries.py` without
      `try_client` fails with a line naming both; `type = "vault"` names `github` and `python`; a python try without
      `role` is refused at `keys.client.try.role`.

## 4. PR 1: the consumers' tables

- [ ] 4.1 Test: add `tests/unit/fixtures/tables/example-sdk.toml`, leikom-sdk's table in neutral names exactly as
      design.md Decision 15 gives it, and `tests/unit/test_consumer_tables.py`. One test loads it with `Seams` of fakes
      and builds the same table in Python with the model's constructors, as leikom-sdk's `rotate_keys.py` builds its
      own (`Place`, `GitHubStore`, `shared`, `ByHand` with an `HttpTry`, `Guardrail`, `OpenRouterKey`, the OpenRouter
      connection), around the same seams and the `GitHubCli` and `Tries` the loaded Config holds, and asserts the two
      Configs are equal and every copy a built-in holds equal to the Config's (each store's template to
      `config.template_of(place.file)`, the runner's environment to `config.environment`, the OpenRouter try's warning
      to `config.settings.expiry_warning_days`; 01 Decision 15). A second sends the key's try through the fake `ask` and
      asserts what leikom-sdk's
      `try_leikom` sent: one GET to `<base>/estates` with `Authorization: Bearer`, the same `Accept`, a base on a host
      outside the two refused before any request, `200` an answer and `403` a failure.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q`; `grep -rinE
      "leikom|idwell|dualezustellung|hausmeister|\bres-" tests/unit/fixtures/tables` prints nothing.
- [ ] 4.2 Test: add `example-oauth-sdk.toml`, `example-mtls-sdk.toml` and `example-rpa.toml` under
      `tests/unit/fixtures/tables/`: idwell-sdk's, post-dualezustellung-sdk's and leikom-rpa's tables in neutral names,
      as design.md Decision 15 describes them, each with `[settings] name` (two keys of one POST try with `basic` and a
      form; a pair with `ident`, `needs`, `also` and a `python` try `repo_tries:try_client` with `not_tried`; a place
      `.env` with its template, a `python` try `repo_tries:try_sign_in` with `cost`, a GET try with a literal URL and a
      named header). A test loads each, with no module of their `python` tries present, and asserts its keys, targets,
      roles and places.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q -k three`; the grep of 4.1 prints nothing; `grep -rn
      "scripts\." tests/unit/fixtures/tables` prints nothing.

## 5. PR 1: documents and the gate

- [ ] 5.1 Docs: update `docs/ARCHITECTURE.md`: §5.2's example gains `name = "example-sdk"` under `[settings]`; §5.4
      says that providers and stores are imported when the Config is built, tries at their first call, and that lint
      imports none; a §5.5 with the schema table of design.md Decision 4, the `http` try's fields and its URL rules;
      §3's `safety.py` line names `Clock`; §4 names `Seams`, the clock as the fourth seam and what a table makes once
      (design.md Decision 6); §13 gains the PR 1 entries of design.md Migration Plan, the clock among them, each naming
      this change. Update `docs/TESTING.md` §1: the seams a test fakes are the four of `table.Seams` (the process
      maker, `ask`, the keychain maker, the clock), handed in through it and 01's constructors, where §1 names
      `safety.run`; and a unit test may read the committed fixtures under `tests/unit/fixtures/` beside its `tmp_path`.
      Update §2 (`test_table.py`, `test_http_try.py`, `test_cli.py`, `test_consumer_tables.py` and the fixtures under
      `tests/unit/fixtures/tables/`), `AGENTS.md` Code Structure (`table.py`, `tries.py`, `cli.py`, and the console
      script `keyrotator.cli:console` in place of "No console script yet") and `CHANGELOG.md` `## Unreleased` /
      `### Added` (the `keyrotator` command and `keyrotator.toml`).

      Verify: `sed -n '/^### 5.2/,/^### 5.3/p' docs/ARCHITECTURE.md | sed -n '/^```toml/,/^```/p' | sed '1d;$d' |
      uv run python -c "import sys; from keyrotator.table import parse; parse(sys.stdin.read())"` exits 0;
      `grep -n "Clock" docs/ARCHITECTURE.md` finds §3, §4 and §13; `sed -n '/^## 1\./,/^## 2\./p' docs/TESTING.md`
      piped to `grep -q "table.Seams"`, to `grep -q "tests/unit/fixtures/"` and to `grep -qi "clock"` exits 0 each
      time, and to `grep -q "safety.run"` exits 1; `grep -n "keyrotator.cli:console\|tries.py" AGENTS.md` prints both;
      `grep -c "No console script yet" AGENTS.md` prints 0; `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 5.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. Run `uv run pytest tests/unit -q
      --cov=keyrotator`, which meets 00's floor of 90 %. PR 1 is opened as a draft with `Part of MAX-6` as its first
      line.

      Verify: the four commands exit 0.

## 6. PR 2: keyrotator lint

- [ ] 6.1 Chore: move `pyyaml` from the `dev` group to the runtime with `uv add pyyaml` and `uv remove --group dev
      pyyaml`, and add its type stubs with `uv add --group dev types-PyYAML` (design.md Decision 13); `uv.lock` changes
      with it, and `.pre-commit-config.yaml` does not.

      Verify: `uv lock --check` passes; `uv run python -c "import yaml"` exits 0; `grep -n '"pyyaml' pyproject.toml`
      prints one line, under `dependencies`, and `grep -ni '"types-pyyaml' pyproject.toml` one line, under the dev group;
      `uv run pytest tests/unit -q` passes unchanged.
- [ ] 6.2 Feature: add lint's word and root (design.md Decisions 11, 12 and 13): `steps.dispatch(words, config,
      lint)` with `lint` in the usage line, and the helper `main` of `tests/unit/keytable.py` handing it a lint that
      fails the test if called; `table.find_tree(option, environ, seams)` with its line outside a checkout;
      `keyrotator/lint.py` with `run(table, root, words, seams) -> int`: 01's `flagged(words)` first, then no word,
      the findings one per line as `<file>: <sentence>`, 01's closing line, no check yet; the CLI's `lint` function
      that finds the working tree, parses the table there and never builds it; `--help`'s `lint` line. Add `git rev-parse --show-toplevel` and its
      URL to the section "Git" of `docs/VENDOR-FACTS.md`.

      Verify: `uv run pytest tests/unit/test_commands.py tests/unit/test_lint.py tests/unit/test_cli.py -q`, with the
      tests the Scenario coverage table gives task 6.2: the usage line names `lint` and no loader was called; `lint`
      is dispatched without a Config; through `cli.main`, a table whose store is a `python` entry no environment can
      import ends with `lint: done.`; `lint github-ci` is refused; `lint --force` is refused with `--force is no flag
      of this command; it takes none`; the five ported `main` tests pass unchanged; `grep -n "show-toplevel"
      docs/VENDOR-FACTS.md` prints the entry.
- [ ] 6.3 Feature: add the checks "every place has its template and every template its place" and "git ignores the
      value files and the ledger and keeps the templates", the latter through one `git -C <root> check-ignore -z
      --verbose --non-matching --stdin` with the paths on stdin. 01's `Runner` gains the keyword `answers` (the exit
      statuses that are an answer, default `(0,)`), with a test in `tests/unit/test_safety.py` that 1 is a failure
      without it. Add `git check-ignore`'s exit statuses, its `-z` record and the empty fields of a non-matching path,
      with its URL, to the section "Git" of `docs/VENDOR-FACTS.md`.

      Verify: `uv run pytest tests/unit/test_lint.py tests/unit/test_safety.py -q`, with the tests the Scenario
      coverage table gives task 6.3; the fake `run` asserts that no value file's path is among its arguments and that
      the paths reached it on stdin. `grep -n "git-check-ignore" docs/VENDOR-FACTS.md` prints the entry.
- [ ] 6.4 Feature: add the template checks: every target's variable, ident and needs a line of its template and its
      variable a `# secret` line in a GitHub store's; every wanted `# secret` line known to a target of that file;
      every target variable and GitHub secret listed with a placeholder or nothing; no string of a template with a
      key's shape, named by its line number (design.md Decision 13).

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "template or secret or shape or variable or main_checkout"`,
      with the tests the Scenario coverage table gives task 6.4; the generated strings of the filled-secret and
      key-shape cases appear nowhere in the output; with `KEYROTATOR_ROOT` naming the main checkout, the worktree's
      template is the one checked.
- [ ] 6.5 Feature: add the workflow checks (design.md Decision 13): the reads of every workflow by its jobs'
      environments, `GITHUB_TOKEN` left out; each read a line of its kind in the template of its environment's place
      or of the repository variables; no secret outside an environment and none in the repository variables'
      template; an environment that is an expression a finding; every line of a GitHub store's template read; every
      environment a place's; a workflow that is not YAML a finding with its line; places of no GitHub store left out.
      Add to `docs/VENDOR-FACTS.md` §7 the workflow syntax of `jobs.<job_id>.environment` and the `secrets` and `vars`
      contexts, with their URLs.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "workflow or environment or repository or github_token or
      nothing_reads or ends_with or working_tree"`, with the tests the Scenario coverage table gives task 6.5; a
      workflow with a flow mapping (`environment: {name: ci}`) reads as the environment `ci`; in the working-tree
      test the main checkout lacks the template of its place `github-cd`, so a lint that read it would not end with
      `lint: done.`, and the fake recorded `git rev-parse --show-toplevel` and no `--git-common-dir`. `grep -n
      "jobsjob_idenvironment\|secrets-context" docs/VENDOR-FACTS.md` prints both entries.
- [ ] 6.6 Feature: add the OpenRouter checks: every key under a guardrail has its name as `base`, which begins with
      `settings.name` and a hyphen; for a guardrail with `called_in`, every model named in one of its files and every
      `openrouter/<provider>/<model>` they name one of its models; no matched file whose name begins with `.env`, a
      place's file or the ledger is opened.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "guardrail or model or base_apart"`, with the tests the
      Scenario coverage table gives task 6.6, and one where `called_in = ["*"]` matches a `.env.test` of mode 000 and
      lint still ends.
- [ ] 6.7 Feature: add the Makefile checks: targets read from the text with `$(NAME)` expanded from `NAME :=` and
      `NAME =` lines and their continuations, special targets skipped; every `keys-<word>` a command, one of
      `COMMANDS` or `lint` (design.md Decision 13); `keys-guardrails` where the table has a guardrail and the Makefile
      `keys-` targets; the `github-env-<x>` targets one per place `github-<x>` of a GitHub store; no Makefile, no
      finding.

      Verify: `uv run pytest tests/unit/test_lint.py -q -k "make"`, with the tests the Scenario coverage table gives
      task 6.7, and one where a rule `$(KEY_TARGETS):` over a two-line `KEY_TARGETS :=` with a `\` is read whole; the
      scenario's `keys-lint` gives no finding, as change 11's Makefile needs; the fake `run` records no `make`.

## 7. PR 2: the whole repository

- [ ] 7.1 Test: add to `tests/unit/test_consumer_tables.py` a test that writes a whole repository around
      `example-sdk.toml` under `tmp_path`: its templates, the workflows `ci.yml`, `cd.yml` and `pr_agent.yml` reading
      what the templates list, a `.pr_agent.toml` naming the guardrail's models, a Makefile with `keys-*` targets,
      `keys-lint`, `keys-guardrails` and `github-env-*` targets, and every value file and the ledger with mode 000; the
      fake `run` answers `git rev-parse --show-toplevel` with that tree and `git check-ignore` with every value file and
      the ledger ignored. lint passes on it with standard input not a terminal; then each of the 17 cases of design.md
      Decision 13's table is broken in turn: each of the 13 lint cases makes lint exit 1 with a finding that names the
      broken file and name, and each of the 4 cases the table's rules took over makes the table fail to load at the path
      of the break.

      Verify: `uv run pytest tests/unit/test_consumer_tables.py -q -k whole_repository`, parametrized over the 17
      cases and the passing tree.

## 8. PR 2: documents and the gate

- [ ] 8.1 Docs: correct `docs/ARCHITECTURE.md` §5.1, which names the main checkout for every command: the steps'
      root stays the main checkout (`KEYROTATOR_ROOT`, else the parent of `--git-common-dir`), and `keyrotator lint`
      takes its root from the working tree it runs in (`git rev-parse --show-toplevel`), citing core/lint "lint reads
      the working tree it runs in". Update §8 (the checks as built, with the four that became the table's rules) and
      §13 (the PR 2 entry of design.md Migration Plan, naming this change); `docs/TESTING.md` §2 (`test_lint.py`);
      `AGENTS.md` Code Structure (`lint.py`); `CHANGELOG.md` `## Unreleased` / `### Added` (`keyrotator lint`).

      Verify: `sed -n '/^### 5.1/,/^### 5.2/p' docs/ARCHITECTURE.md` piped to `grep -q "show-toplevel"` and to
      `grep -q "lint reads the working tree it runs in"` exits 0 both times; `grep -n "lint.py" AGENTS.md` prints it;
      `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 8.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. Run `uv run pytest tests/unit -q
      --cov=keyrotator`, which meets 00's floor of 90 %.

      Verify: the four commands exit 0.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| core/table: The table of the steps is found at the root of the main checkout | From a worktree | `tests/unit/test_cli.py::test_envs_in_a_worktree_prints_the_table_of_the_main_checkout` | 2.2 |
| core/table: The table of the steps is found at the root of the main checkout | A table named on the command line | `tests/unit/test_cli.py::test_a_table_named_on_the_command_line_wins` | 2.2 |
| core/table: The table of the steps is found at the root of the main checkout | The root named | `tests/unit/test_cli.py::test_the_root_named_starts_no_git` | 2.2 |
| core/table: The table of the steps is found at the root of the main checkout | No table | `tests/unit/test_cli.py::test_no_table_is_one_line` | 2.2 |
| core/table: The table of the steps is found at the root of the main checkout | A named table that does not exist | `tests/unit/test_cli.py::test_a_named_table_that_does_not_exist_is_one_line` | 2.2 |
| core/table: The table of the steps is found at the root of the main checkout | Outside a checkout | `tests/unit/test_cli.py::test_outside_a_checkout_is_one_line` | 2.2 |
| core/table: The whole table is validated before any step runs | A misspelt field | `tests/unit/test_cli.py::test_a_misspelt_field_is_named_and_no_step_runs` | 2.4 |
| core/table: The whole table is validated before any step runs | A number given as text | `tests/unit/test_table.py::test_a_number_given_as_text_is_refused_at_its_path` | 2.1 |
| core/table: The whole table is validated before any step runs | Not TOML | `tests/unit/test_cli.py::test_a_file_that_is_not_toml_is_one_line` | 2.2 |
| core/table: An error names its path and never a value | The type is no part of the path | `tests/unit/test_table.py::test_an_error_path_leaves_out_the_type` | 2.4 |
| core/table: An error names its path and never a value | The value stays out of the message | `tests/unit/test_cli.py::test_a_refused_value_stays_out_of_the_output` | 2.2 |
| core/table: An error names its path and never a value | A key pasted as a name or a type | `tests/unit/test_cli.py::test_a_key_pasted_as_a_name_or_a_type_is_masked` | 2.2 |
| core/table: An error names its path and never a value | A key in the decoder's sentence | `tests/unit/test_cli.py::test_a_key_in_the_decoders_sentence_is_masked` | 2.2 |
| core/table: Settings take their defaults | No settings | `tests/unit/test_table.py::test_a_table_without_settings_gets_every_default` | 2.1 |
| core/table: Settings take their defaults | A setting out of range or outside the root | `tests/unit/test_table.py::test_a_setting_out_of_range_or_outside_the_root_is_refused` | 2.1 |
| core/table: Settings take their defaults | A guardrail without the repository's name | `tests/unit/test_table.py::test_a_guardrail_needs_the_name_of_the_repository` | 2.5 |
| core/table: A place is a value file and its store | The template by default | `tests/unit/test_table.py::test_a_place_takes_its_template_by_default` | 2.1 |
| core/table: A place is a value file and its store | A file of another form | `tests/unit/test_table.py::test_a_place_of_another_file_form_names_its_template` | 2.5 |
| core/table: A place is a value file and its store | One file, two places | `tests/unit/test_table.py::test_two_places_of_one_file_are_refused` | 2.5 |
| core/table: The GitHub store | The three GitHub stores | `tests/unit/test_table.py::test_the_three_github_stores` | 2.1 |
| core/table: The GitHub store | An environment and an app | `tests/unit/test_table.py::test_a_github_store_with_an_environment_and_an_app_is_refused` | 2.1 |
| core/table: A key names its provider and the lines that hold it | Targets listed one by one | `tests/unit/test_table.py::test_targets_listed_one_by_one` | 2.4 |
| core/table: A key names its provider and the lines that hold it | Both forms, or neither | `tests/unit/test_table.py::test_a_key_with_both_forms_or_neither_is_refused` | 2.5 |
| core/table: A key names its provider and the lines that hold it | A file no place has | `tests/unit/test_table.py::test_a_target_file_no_place_has_is_refused` | 2.5 |
| core/table: A shared key is one value in many files | One token in three files | `tests/unit/test_table.py::test_a_shared_key_is_one_target_per_file` | 2.4 |
| core/table: A word names a key or a place, never both | A key named like a place | `tests/unit/test_table.py::test_a_key_named_like_a_place_is_refused` | 2.5 |
| core/table: A word names a key or a place, never both | One line, two keys | `tests/unit/test_table.py::test_one_line_held_by_two_keys_is_refused` | 2.5 |
| core/table: The providers made by hand, made here and at OpenRouter | A guardrail the table lacks | `tests/unit/test_table.py::test_a_guardrail_the_table_lacks_is_refused` | 2.5 |
| core/table: The providers made by hand, made here and at OpenRouter | A secret made here | `tests/unit/test_table.py::test_a_secret_made_here_loads` | 2.4 |
| core/table: A key made by hand is tried by its try | A by-hand key without a try | `tests/unit/test_table.py::test_a_by_hand_key_without_a_try_is_refused` | 2.5 |
| core/table: A key made by hand is tried by its try | A try for a key its provider tries | `tests/unit/test_table.py::test_a_try_for_a_key_its_provider_tries_is_refused` | 2.5 |
| core/table: A key made by hand is tried by its try | A role nothing gives | `tests/unit/test_table.py::test_a_python_try_whose_role_nothing_gives_is_refused` | 3.1 |
| core/table: The http try sends one request | A bearer token | `tests/unit/test_http_try.py::test_a_bearer_token_is_one_get` | 2.3 |
| core/table: The http try sends one request | A form under basic authentication | `tests/unit/test_http_try.py::test_a_form_under_basic_authentication` | 2.3 |
| core/table: The http try sends one request | A redirect | `tests/unit/test_http_try.py::test_a_redirect_is_an_answer` | 2.3 |
| core/table: A base URL from a file goes to the table's hosts alone | A base on another host | `tests/unit/test_http_try.py::test_a_base_on_another_host_sends_nothing` | 2.3 |
| core/table: A base URL from a file goes to the table's hosts alone | A placeholder inside the path | `tests/unit/test_http_try.py::test_a_placeholder_inside_the_path_is_percent_encoded` | 2.3 |
| core/table: A base URL from a file goes to the table's hosts alone | A base without hosts | `tests/unit/test_table.py::test_a_base_url_without_hosts_is_refused` | 2.5 |
| core/table: A base URL from a file goes to the table's hosts alone | A host after the base | `tests/unit/test_table.py::test_a_host_after_the_base_is_refused` | 2.5 |
| core/table: A base URL from a file goes to the table's hosts alone | A placeholder in the host | `tests/unit/test_table.py::test_a_placeholder_in_the_host_is_refused` | 2.5 |
| core/table: An http try names only roles it is given | A placeholder no line fills | `tests/unit/test_table.py::test_a_placeholder_no_line_fills_is_refused` | 2.5 |
| core/table: An http try names only roles it is given | The key in the address | `tests/unit/test_table.py::test_the_key_in_the_address_is_refused` | 2.5 |
| core/table: The http try's answer | A refused token | `tests/unit/test_http_try.py::test_a_refused_token_names_the_status_and_the_oauth_word` | 2.4 |
| core/table: The http try's answer | An answer that proves it | `tests/unit/test_http_try.py::test_an_answer_that_proves_it` | 2.4 |
| core/table: The http try's answer | A key's shape in the error | `tests/unit/test_http_try.py::test_a_key_shape_in_the_error_is_masked` | 2.3 |
| core/table: The OpenRouter try | A key of no table | `tests/unit/test_http_try.py::test_the_openrouter_try_takes_a_key_of_no_table` | 2.4 |
| core/table: A table may name Python of the repository | A command that does not use it | `tests/unit/test_table.py::test_a_python_try_is_not_imported_by_targets` | 3.1 |
| core/table: A table may name Python of the repository | A malformed reference | `tests/unit/test_table.py::test_a_malformed_reference_is_refused` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A try under uvx | `tests/unit/test_table.py::test_a_try_that_cannot_be_imported_fails_its_check_with_one_line` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A store under uvx | `tests/unit/test_table.py::test_a_store_that_cannot_be_imported_stops_the_command` | 3.1 |
| core/table: Python that cannot be imported fails with one line | A name the module lacks | `tests/unit/test_table.py::test_a_name_the_module_lacks_fails_with_one_line` | 3.1 |
| core/table: Connections and guardrails | A guardrail that limits nothing | `tests/unit/test_table.py::test_a_guardrail_that_limits_nothing_is_refused` | 2.1 |
| core/table: Connections and guardrails | A value file among the files of a guardrail | `tests/unit/test_table.py::test_a_value_file_among_a_guardrails_files_is_refused` | 2.5 |
| core/table: Probes and what check envs leaves alone | A pattern that is no regular expression | `tests/unit/test_table.py::test_a_pattern_that_is_no_regular_expression_is_refused` | 2.5 |
| core/table: Probes and what check envs leaves alone | Stand-ins of a file no place has | `tests/unit/test_table.py::test_stand_ins_of_a_file_no_place_has_are_refused` | 2.5 |
| core/table: The table holds no value | A key pasted into the table | `tests/unit/test_table.py::test_a_key_pasted_into_the_table_is_refused_unnamed` | 2.6 |
| core/table: The table holds no value | A credential as a constant header | `tests/unit/test_table.py::test_a_credential_as_a_constant_header_is_refused` | 2.6 |
| core/table: The table holds no value | A placeholder under a credential's name | `tests/unit/test_table.py::test_a_placeholder_under_a_credentials_name_loads` | 2.6 |
| core/table: A type is chosen among the registered types | A store of no registered type | `tests/unit/test_table.py::test_a_store_of_no_registered_type_names_the_registered_types` | 3.1 |
| core/table: The table becomes the Config | The order of the table | `tests/unit/test_table.py::test_the_places_keep_the_tables_order` | 2.1 |
| core/table: The table becomes the Config | One sign-in for two keys | `tests/unit/test_table.py::test_two_keys_of_one_sign_in_are_tried_once` | 2.4 |
| core/table: The table becomes the Config | One repository for every store | `tests/unit/test_table.py::test_every_github_store_of_a_table_asks_the_repository_once` | 2.4 |
| core/table: The table becomes the Config | A table equal to the one written in Python | `tests/unit/test_consumer_tables.py::test_the_example_sdk_table_loads_into_the_config_python_builds` | 4.1 |
| core/cli: One console script runs every command | The table of keys | `tests/unit/test_cli.py::test_targets_prints_one_line_per_file_of_a_shared_key` | 2.4 |
| core/cli: One console script runs every command | The six steps | `tests/unit/test_cli.py::test_cycle_runs_the_six_steps_through_the_console_script` | 2.4 |
| core/cli: Each command takes its own flags | A flag of another command | `tests/unit/test_cli.py::test_a_flag_of_another_command_is_refused` | 2.4 |
| core/cli: Each command takes its own flags | A command without flags | `tests/unit/test_cli.py::test_a_command_without_flags_refuses_one` | 2.4 |
| core/cli: Global options come before the command | Help | `tests/unit/test_cli.py::test_help_names_every_command_its_flags_and_the_options` | 2.2 |
| core/cli: Global options come before the command | The version | `tests/unit/test_cli.py::test_version_prints_the_installed_version` | 2.2 |
| core/cli: Global options come before the command | A table option without its file | `tests/unit/test_cli.py::test_a_table_option_without_its_file_is_a_usage_error` | 2.2 |
| core/cli: Without a command the usage is printed | No command | `tests/unit/test_cli.py::test_without_a_command_the_usage_is_printed_and_nothing_started` | 2.2 |
| core/cli: The exit status says how the command ended | Interrupted at a question | `tests/unit/test_cli.py::test_an_interrupt_is_one_line_and_130` | 2.4 |
| core/cli: A failure is one line | A word that names nothing | `tests/unit/test_cli.py::test_a_word_that_names_nothing_is_one_line` | 2.4 |
| core/cli: An unexpected error is named by its class | A try that breaks | `tests/unit/test_cli.py::test_an_error_of_a_try_is_named_by_its_class_alone` | 2.4 |
| core/cli: Commands that read no value run without a terminal | In a pipeline | `tests/unit/test_cli.py::test_targets_and_envs_run_without_a_terminal` | 2.4 |
| core/cli: Commands that read no value run without a terminal | A step without a terminal | `tests/unit/test_cli.py::test_a_step_without_a_terminal_opens_no_value_file` | 2.4 |
| core/cli: targets and envs read the table alone | The two tables | `tests/unit/test_cli.py::test_targets_and_envs_start_git_alone` | 2.4 |
| core/steps: The commands are run by their word | No command | `tests/unit/test_commands.py::test_the_usage_line_names_lint_and_loads_nothing` | 6.2 |
| core/steps: The commands are run by their word | lint loads no Config | `tests/unit/test_commands.py::test_lint_is_dispatched_without_a_config` | 6.2 |
| testing/unit-tests: Every test of the key tool is ported under its name | The port list | `tests/unit/test_test_rules.py::test_every_test_of_the_key_tool_is_ported_under_its_name` | 2.2 |
| core/lint: lint reads the working tree it runs in | lint in a worktree reads the worktree's table | `tests/unit/test_lint.py::test_lint_reads_the_working_tree` | 6.5 |
| core/lint: lint reads the working tree it runs in | The main checkout named | `tests/unit/test_lint.py::test_the_main_checkout_named_does_not_move_lint` | 6.4 |
| core/lint: lint reads no value | Value files nobody may read | `tests/unit/test_consumer_tables.py::test_the_whole_repository_passes_lint_with_unreadable_value_files` | 7.1 |
| core/lint: lint reads no value | A table that names Python | `tests/unit/test_lint.py::test_lint_runs_on_a_table_whose_python_it_cannot_import` | 6.2 |
| core/lint: Each finding is one line and lint ends with one | Two findings | `tests/unit/test_lint.py::test_each_finding_is_one_line_and_lint_ends_with_the_count` | 6.5 |
| core/lint: Each finding is one line and lint ends with one | A word | `tests/unit/test_lint.py::test_lint_takes_no_word` | 6.2 |
| core/lint: Each finding is one line and lint ends with one | A flag | `tests/unit/test_lint.py::test_lint_takes_no_flag` | 6.2 |
| core/lint: Every place has its template and every template its place | A template missing | `tests/unit/test_lint.py::test_a_missing_template_is_a_finding` | 6.3 |
| core/lint: Every place has its template and every template its place | A template of no place | `tests/unit/test_lint.py::test_a_template_of_no_place_is_a_finding` | 6.3 |
| core/lint: Every line of a key is a line of its template | A variable the template lacks | `tests/unit/test_lint.py::test_a_variable_the_template_lacks_is_a_finding` | 6.4 |
| core/lint: Every line of a key is a line of its template | A key kept as a variable | `tests/unit/test_lint.py::test_a_key_kept_as_a_variable_is_a_finding` | 6.4 |
| core/lint: Every secret a store wants is known to the table | A secret no key names | `tests/unit/test_lint.py::test_a_secret_no_key_names_is_a_finding` | 6.4 |
| core/lint: A template holds no value | A filled secret | `tests/unit/test_lint.py::test_a_filled_secret_is_a_finding_without_its_value` | 6.4 |
| core/lint: A template holds no value | A key's shape | `tests/unit/test_lint.py::test_a_key_shape_in_a_template_is_a_finding_by_line` | 6.4 |
| core/lint: git ignores the value files and the ledger and keeps the templates | A value file git would commit | `tests/unit/test_lint.py::test_a_value_file_git_would_commit_is_a_finding` | 6.3 |
| core/lint: git ignores the value files and the ledger and keeps the templates | A template git ignores | `tests/unit/test_lint.py::test_a_template_git_ignores_is_a_finding` | 6.3 |
| core/lint: Every name a workflow reads is a line of its store's template | A secret the template lacks | `tests/unit/test_lint.py::test_a_workflow_secret_the_template_lacks_is_a_finding` | 6.5 |
| core/lint: Every name a workflow reads is a line of its store's template | The token GitHub hands every run | `tests/unit/test_lint.py::test_github_token_is_no_finding` | 6.5 |
| core/lint: A secret is read from an environment alone | A secret of the repository | `tests/unit/test_lint.py::test_a_secret_of_the_repository_is_a_finding` | 6.5 |
| core/lint: A secret is read from an environment alone | An environment chosen at run time | `tests/unit/test_lint.py::test_an_environment_chosen_at_run_time_is_a_finding` | 6.5 |
| core/lint: Every line of a store's template is read | A line nothing reads | `tests/unit/test_lint.py::test_a_template_line_nothing_reads_is_a_finding` | 6.5 |
| core/lint: Every environment of a workflow is a place | An environment of no place | `tests/unit/test_lint.py::test_an_environment_of_no_place_is_a_finding` | 6.5 |
| core/lint: An OpenRouter key and its guardrail say whose they are | A guardrail named after another repository | `tests/unit/test_lint.py::test_a_guardrail_named_after_another_repository_is_a_finding` | 6.6 |
| core/lint: An OpenRouter key and its guardrail say whose they are | A base apart from its guardrail | `tests/unit/test_lint.py::test_a_base_apart_from_its_guardrail_is_a_finding` | 6.6 |
| core/lint: A guardrail names the models its callers call | A model the reviews call and the guardrail lacks | `tests/unit/test_lint.py::test_a_model_the_guardrail_lacks_is_a_finding` | 6.6 |
| core/lint: A guardrail names the models its callers call | A model nothing calls | `tests/unit/test_lint.py::test_a_model_nothing_calls_is_a_finding` | 6.6 |
| core/lint: The key targets of the Makefile are commands | A target of no command | `tests/unit/test_lint.py::test_a_make_target_of_no_command_is_a_finding` | 6.7 |
| core/lint: The key targets of the Makefile are commands | No target for the guardrails | `tests/unit/test_lint.py::test_no_make_target_for_the_guardrails_is_a_finding` | 6.7 |
| core/lint: The Makefile sends every GitHub store | A store without its target | `tests/unit/test_lint.py::test_a_github_store_without_its_make_target_is_a_finding` | 6.7 |

## Workflow follow-up

- The parent session runs the critic and writes `review.md`; apply starts on `VERDICT: APPROVE` only.
- 05's design still says 02 accepts `from_key` in the schema of a connection; 05 adds the field to its own Deploybase
  connection model (design.md Q2), which `/openspec-update-change 05-deploybase-store` records.
- 06's tasks 1.2 and 7.1 add `safety.Clock`, `safety.SystemClock`, the fake clock, the test
  `test_the_system_clock_answers_an_aware_utc_time`, the fourth field of `table.Seams` and its decision-log entry;
  this change adds all of them (task 2.1, 5.1), so 06's plan reuses them (`/openspec-update-change 06-scalingo`), and
  `cli.console`, not `cli.main`, fills the clock with `SystemClock()`.
- 10's design names `cli.main(argv=None, *, seams=None)`; it is `cli.main(argv, *, seams)`, with the real seams made
  by `cli.console` (design.md Decision 6), which `/openspec-update-change 10-live-suite` records.
- Change 01 must be on `main` before task 1.1, which holds this change's MODIFIED blocks against 01's merged text.
- Archive `02-toml-table-and-cli` from `main` after PR 2 is merged (`/openspec-archive-change 02-toml-table-and-cli`).
