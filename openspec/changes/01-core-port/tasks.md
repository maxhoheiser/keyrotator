# Tasks

Every task is one commit that passes `make lint && uv run pytest tests/unit -q && make specs`. The source is the key
tool in leikom-sdk (`scripts/key_tool.py`, `tests/unit/test_key_tool.py`), read and never run; a ported test keeps
its name and assertions as design.md Decision 14 says, and names no owner's value. Tests follow docs/TESTING.md:
under `tests/unit`, credential-free, against fakes and values generated in the test, never a real value file, the
ledger, the keychain, a GitHub store or a provider's API, and no network. The rules are 00's (`00-repo-foundation`, on
`main` first; design.md Context): a finding of its ruff families is fixed, or answered by a per-file ignore or a
`# noqa: <code>` with its reason in the comment line above (design.md Decisions 6, 7 and 14), and a ported test fixes
its `RUF043`, `C406` or `SIM300` in the task that ports it. CI's `Unit Tests` holds `keyrotator/` to 00's coverage
floor of 90 % on each pull request: before one is marked ready, `uv run pytest tests/unit -q --cov=keyrotator` passes
on its last commit, and one below the floor adds tests (00's design, Decision 8).

**Four stacked pull requests** (design.md Decision 18, the owner's decision). Each is based on the branch of the one
before; its description's first line is `Part of MAX-5`, the last one's `Closes MAX-5`; each is marked ready and gets
one `/review` once its own tasks are done and CI is green.

| PR | Tasks | Lands |
|---|---|---|
| A | 1.1 to 6.2 | the markers and the patch check, VENDOR-FACTS, the model, safety, value files, the ledger, the keychain |
| B | 7.1 to 9.4 | by hand and made here, the GitHub store, the word layer, `validate`, `align`, `check`, `rotate` |
| C | 9.5 to 9.9 | `push`, `verify`, `prune`, `update`, `list`, `cycle` |
| D | 10.1 to 12.2, with 6.3 and 6.4 | OpenRouter, the public API and the port list, the documents; OQ-2's trial and its answer, here so the owner's trial holds none of A to C |

## 1. Groundwork

- [ ] 1.1 Test: mark the suite. In `pyproject.toml` register the markers `unit` and `live` and add `--strict-markers`
      to `addopts`; give every existing module under `tests/unit/` `pytestmark = pytest.mark.unit` (00's
      `test_repo_rules.py` and `test_code_rules.py` among them); add
      `tests/unit/test_test_rules.py` with `test_every_unit_test_module_carries_the_unit_marker` (every `test_*.py`
      under `tests/unit` sets the marker, and `pyproject.toml` registers exactly `unit` and `live` under
      `--strict-markers`), `test_no_unit_test_uses_unittest_mock_or_patches_the_package` (no `unittest.mock`, no
      `MagicMock`, and no patch of the package as design.md Decision 14 finds it in each module's syntax tree: a
      `setattr`, `delattr`, `setitem` or `delitem` call whose first argument is a name bound from `keyrotator`, an
      attribute chain rooted at one or at `keyrotator`, or a string that is `keyrotator` or starts with
      `keyrotator.`), and `test_a_planted_patch_of_the_package_is_found` (the same finder over four planted
      sources: `from keyrotator import safety` with `monkeypatch.setattr(safety, "ask", …)`,
      `monkeypatch.setattr(keyrotator.steps, "say", …)`, `monkeypatch.setattr("keyrotator.safety.ask", …)`, and
      `monkeypatch.setattr(sys, "stdin", …)`; it finds the first three and not the fourth).
      Verify: `uv run pytest tests/unit -q` passes; deleting the marker line of one module makes the first test fail;
      a test file with `monkeypatch.setattr(safety, "ask", …)` after `from keyrotator import safety`, planted for the
      check and removed again, makes the second fail.
- [ ] 1.2 Docs: record in `docs/VENDOR-FACTS.md` every fact design.md "Vendor facts" marks "to record", each with its
      URL and the date read: in §6 `GET /key`'s `budgets[]` (`scope` with the value `api_key`, `limit_usd`,
      `reset_interval`), `GET /models/user` (`limit` at most 1000, `data[].id`) and `POST /guardrails` answering 201,
      from https://openrouter.ai/docs/openapi/openapi.yaml; in §7 gh's inherited `-R, --repo`, `gh repo view --json
      nameWithOwner` (without an argument, the repository of the current directory), `gh run list` (`--status`
      with its values, `--limit` default 20, JSON field `createdAt`), when a
      workflow run reads its secrets (https://docs.github.com/en/actions/reference/security/secrets), and gh's
      `HTTP 404` text for an unknown environment with a permalink into cli/cli at the pinned commit, or marked
      UNVERIFIED; a new §8 "macOS keychain and keyring": `security find-generic-password -s -a -w` and
      `security add-generic-password -U -s -a -w` from Apple's `security(1)` source or manual, and keyring's
      `get_password`, its macOS backend's query by service and account and its errors, from jaraco/keyring at a pinned
      commit. A fact no source states is written as UNVERIFIED and named in pull request A.
      Verify: `grep -n "budgets\|/models/user\|nameWithOwner\|gh_run_list\|find-generic-password\|get_password"
      docs/VENDOR-FACTS.md` finds each; `make specs` passes.

## 2. The model

- [ ] 2.1 Feature: add `keyrotator/model.py` (design.md Decisions 1, 2, 4): `Failure`, `Skipped`, `NothingRuns`;
      `Held`, `IssuedKey`, `Target` with `variables`, `optional`, `apart`, `held` and `lines`; `url_login` and
      `url_with_password`; `Key` (with `kind`), `Place` (with `goes_to` and `template_path(folder)`), `Probe`,
      `Plan`; the protocols `Provider`, `OwnRotation` (`rotate_credentials(key, config, force)`), `Store` and
      `Connection` (`secret()`), under the names of Decision 4; `Settings` (with `templates_dir(root)`) and `Config`
      with `place_of`, `store_of`, `place_name`, `templates_dir`, `template_of` and `ledger_path`, the two template
      methods calling `Settings.templates_dir` and `Place.template_path` (Decision 15). Docstrings carried over from
      the key tool, reworded where they named a global. Add `tests/unit/test_model.py` with
      `test_the_settings_default_to_the_values_of_the_key_tool`, `test_a_pair_is_written_as_its_two_lines`,
      `test_a_password_inside_a_url_is_written_as_the_whole_url` and
      `test_a_url_without_a_password_is_refused_by_its_variable_and_file`.
      Verify: `uv run pytest tests/unit/test_model.py -q`; `make lint` passes mypy strict on the protocols.

## 3. Safety

- [ ] 3.1 Feature: add `keyrotator/safety.py` (Decisions 3, 6, 7, 17): `say` and `say_error`, the one output path;
      `Answer`, `ask` (with `opener=NO_REDIRECT`), `NoRedirect`, `NO_REDIRECT`; `Runner(environment, extra_paths)`,
      both required, with the key tool's `run` plus the keyword `cwd` and its `environment()`; `secure`, `refused`,
      `basic`, `said`, `soon(expires: str, warning_days: int) -> str`, `status`; `terminal_only`, `confirmed`;
      `Tries` (the key tool's `once` and `TRIES`, with `clear()`); `CREDENTIAL`, `KEY_SHAPES`,
      `USER_AGENT = "keyrotator"`. Export `Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon` and `ask`
      from `keyrotator/__init__.py` (Decision 17). In `pyproject.toml`, `[tool.ruff.lint.per-file-ignores]` gains
      `"keyrotator/safety.py" = ["T201", "S603", "S310"]` after one comment line giving its reasons: the one output
      path, the one process runner with a value on its stdin only, the one opener that follows no redirect (Decision
      6). Port TestAsking (5, the fake opener handed to `ask`), TestTheHostsAKeyIsTriedAt (5),
      TestHttpBasic (1) and TestRunningATool (2) into `tests/unit/test_safety.py`, and the environment test of
      TestWhatARepositoryPlugsIn into TestRunningATool (a `Runner` with an environment and an extra path). Add to
      `tests/unit/test_safety.py` `TestAsking::test_the_user_agent_is_keyrotator` (the header sent is the literal
      `keyrotator`, not `USER_AGENT`), `TestRunningATool::test_a_quiet_call_withholds_the_message_of_its_failure`
      (a tool run with `quiet=True` prints a generated value and fails), `TestRunningATool::test_a_tool_runs_in_the_directory_the_call_names`
      (`sys.executable` printing `os.getcwd()`, with `cwd=tmp_path` and without) and
      `test_soon_warns_within_the_days_it_is_given`; add to `tests/unit/test_package.py`
      `test_the_package_prints_through_one_function` (`print(` appears in `keyrotator/` only inside `say` and
      `say_error`) and `test_a_repository_s_try_imports_its_helpers_from_keyrotator` (the eight names import from
      `keyrotator` and are the objects of `keyrotator.model` and `keyrotator.safety`, `Answer` is the class `ask`
      answers with, and `ask`'s `opener` defaults to `NO_REDIRECT`).
      Verify: `uv run pytest tests/unit/test_safety.py tests/unit/test_package.py -q`;
      `uv run python -c "from keyrotator import Failure, Answer, secure, refused, basic, said, soon, ask"`; `make lint`
      passes, and a `print` planted in `keyrotator/model.py`, tried and reverted, fails it with `T201`.

## 4. Value files

- [ ] 4.1 Feature: add `keyrotator/files.py` (Decision 1) but `shaped`: `statements`, `assignments`, `value`, `filled`,
      `numbers`, `kinds`, `names_of`, `write_variable`, `write_private`, and the readers that take the `Config`
      (`text_of`, `read_variable`, `filled_lines`, `read_held`, `apart`), their messages naming the templates folder
      by its last part (Decision 7). Port TestTheLinesOfAFile (12; the two template tests on a `Config`) and
      TestALineWithASpaceBeforeTheEqualsSign (1) into `tests/unit/test_files.py`, and add
      `test_a_linked_value_file_is_written_where_the_link_points_with_mode_600` to TestTheLinesOfAFile.
      Verify: `uv run pytest tests/unit/test_files.py -q`.

## 5. The ledger

- [ ] 5.1 Feature: add `keyrotator/ledger.py` (Decision 9): `Record`, `Ledger` (`open(path)`, `digest`, `current`,
      `note`, `forget`, `saw`, `save`), `moment`, `stamp`, `age_days`; the refusal names `path.name`. Port TestTheLedger
      (4) into `tests/unit/test_ledger.py` with `Ledger.open(root / ".env.keys.json")`, and add
      `test_a_ledger_of_the_key_tool_is_read_and_written_back_in_its_format` (a ledger written in the key tool's
      layout, with a generated salt, a record and a store seen, keeps its three fields, its salt and its record).
      Verify: `uv run pytest tests/unit/test_ledger.py -q`.

## 6. The keychain

- [ ] 6.1 Feature: add keyring (`uv add keyring`, `uv.lock` with it) and `keyrotator/connections.py` with `Keychain`
      (its `name` and `password(service, account)`), `KeyringKeychain(backend)` with `name = "keyring"` and
      `SecurityKeychain(run)` with `name = "security find-generic-password"`, both fields required (Decisions 3, 10).
      `.pre-commit-config.yaml` stays as it is: since 00 the mypy hook runs in the project's environment. Add
      `tests/unit/test_connections.py` with `test_keyring_reads_the_item_by_service_and_account` (a keyring backend of
      the test holding a generated password), `test_security_reads_the_item_and_its_failure_reads_as_none` (a fake
      runner; the call is `security find-generic-password -s <service> -a <account> -w` with `quiet=True`) and
      `test_a_keyring_error_is_a_failure_named_by_its_class` (the backend raises `KeyringLocked` with a generated value
      in its message). No test touches the real keychain.
      Verify: `uv run pytest tests/unit/test_connections.py -q`; `uv run python -c "import keyring"`;
      `uv run pre-commit run mypy --all-files` passes with `.pre-commit-config.yaml` unchanged.
- [ ] 6.2 Feature: add `KeychainConnection(name, service, account, made_by, keychain)`, `keychain` required, and
      `default_keychain()` (`KeyringKeychain(keyring.get_keyring())`) to `keyrotator/connections.py`: `secret()`
      guards the terminal with the keychain's `name`, reads once, keeps the value out of `repr` and comparison, and
      fails as "the login keychain gives no <name>; <made_by>". Add
      `test_a_connection_shows_its_secret_in_no_repr_and_no_failure` and `test_the_default_keychain_is_keyring`:
      `PYTHON_KEYRING_BACKEND` set to `keyring.backends.fail.Keyring` through `monkeypatch.setenv`, then
      `keyring.core.init_backend()`, then `default_keychain()`, which answers without raising a `KeyringKeychain`
      whose backend is an instance of that class, and whose `password(...)` then fails "the keychain refused:
      NoKeyringError". keyring keeps the backend its first `get_keyring()` picked for the whole process
      (`keyring/core.py`, `_keyring_backend`), so the test picks it again from the variable instead of relying on
      nothing having asked before it; the fail backend stays the process's afterwards and reaches no keychain, and
      keyring reads no configuration file while the variable names a backend (Decision 10).
      Verify: `uv run pytest tests/unit/test_connections.py -q`.
- [ ] 6.3 🖐 (lands in PR D) The owner tries OQ-2 on the Mac, from a terminal, against the existing item of the
      OpenRouter management key (never from a session of an agent), with `uvx --python <version> --with keyring
      python -c "import keyring, getpass; print(keyring.get_password(getpass.getpass('service: '), 'openrouter') is
      not None)"`: first with 3.13, granting "Always Allow" if macOS asks; then with 3.13 again, noting whether macOS
      asks a second time; then with 3.12, noting whether a new build asks again. It prints `True` or `False`, never
      the key. The three answers go into pull request D.
      Verify: pull request D records the three answers and the date.
- [ ] 6.4 **Blocked:** OQ-2, the owner's answer of 6.3 (lands in PR D). Record it in `docs/ARCHITECTURE.md` §12. If
      keyring reads without a prompt per build once allowed, nothing else changes. If a new build asks each time,
      `default_keychain()` answers `SecurityKeychain` on macOS, and the planner first changes the requirement
      "keyring is the default keychain" of `core/connections` (`/openspec-update-change 01-core-port`) and its test
      with it.
      Verify: `uv run pytest tests/unit/test_connections.py -q -k default`; `grep -n "OQ-2" docs/ARCHITECTURE.md`
      shows the answer and its date.

## 7. Keys made by hand and here

- [ ] 7.1 Feature: add `keyrotator/providers/by_hand.py` (`ByHand` with its required keyword field `tries: Tries`
      and the operations of Decision 4; `by_hand()`, `beside_of()` and `shared()`) and
      `keyrotator/providers/made_here.py` (`MadeHere` without `rotate_credentials`, Decision 12); the two `answer`
      methods come with `check` (9.3). Add `tests/unit/test_basic_providers.py` with
      `test_the_helper_gives_one_key_per_file_that_holds_the_variable`.
      Verify: `uv run pytest tests/unit/test_basic_providers.py -q`.

## 8. The GitHub store

- [ ] 8.1 Feature: add `keyrotator/stores/github.py` (Decisions 3, 15): `GitHubCli(run, root)`, both required
      (every `gh` call with `cwd=root`, `repository()` once, the `gh` call with its scope and `--repo`, the runs of a
      state), `GitHubStore(cli, template, flag="", name="", production=False)`, `cli` and the template's `Path`
      required, with the key tool's `secrets()` and `variables()` (the store's own reads of its whole lists, no part
      of the Store protocol), `sync_secrets`, `get_secrets` (`variables()` filtered to the names asked for),
      `holds` and `plan` (both reading `secrets()` and `variables()` whole as the key tool's do, so `plan`'s `extra`
      holds every name the store keeps and the file lacks, Decision 4), `copies`, `restart`, `holders`, `plan`'s
      failure naming `template.parent.name`, `apply` and `no_secret`, and `github_plan` and `UNFINISHED_RUNS`. Add
      `tests/unit/keytable.py` with `Service`, the `gh` fake `GitHub` (it takes `cwd` and records it), the helpers
      `store(github, *scope)` and `config(root, settings=…)` (the table made in the order of Decision 15), the
      constants and `TEMPLATES`, and to `tests/unit/conftest.py` the fixtures `api`, `site`, `github`, `token`,
      `tries` and `config` (the key tool's `root` table as a `Config`), which the two tests below that make a
      `Config` need. Port TestAGitHubStore (6) into `tests/unit/test_github_store.py` and
      add to it `test_the_dependabot_store_keeps_secrets_and_lists_no_variable`,
      `test_the_repository_is_asked_in_the_root_of_the_config` (`monkeypatch.chdir` to another directory under
      `tmp_path`; the fake sees `gh repo view` with `cwd` the root), `test_a_place_that_names_its_template_decides_its_store_s_kinds`
      (a `Config` whose place of `.env.github.ci` names a template that calls `API_TOKEN` a variable beside an
      `env.example.github.ci` that calls it a secret; the store made with `place.template_path(config.templates_dir)`
      equals `config.template_of(".env.github.ci")` and sets `API_TOKEN` with `gh variable set`) and
      `test_get_secrets_gives_back_the_variables_asked_for_and_never_a_secret`.
      Verify: `uv run pytest tests/unit/test_github_store.py -q`.

## 9. The steps

- [ ] 9.1 Feature: add `keyrotator/steps.py` with `select`, `split`, `flagged`, `places_of`, `closing`, `failures`,
      `REMEDY`, `STEPS`, `FLAGS`, `COMMANDS`, `dispatch` (Decision 5; its `except Exception` keeps `# noqa: BLE001`
      with its reason in the comment line above, Decision 7), `targets`, `envs` and `validate` (`validate_place`,
      `validate_command`). Add to `tests/unit/keytable.py` `Terminal`, the helpers `write`,
      `fill`, `whole`, `main`, `records` and `age`, and `opened(root)`, the record of every path under the root an
      `open`, `os.listdir` or `os.scandir` audit event names while its block runs, through one hook the module adds
      with `sys.addaudithook` (Decision 14); and to `tests/unit/conftest.py` the fixture `terminal`. Port
      TestChoosingKeysAndPlaces (4) and TestValidate (6) into `tests/unit/test_steps.py`, and add to TestValidate
      `test_the_templates_folder_of_the_settings_is_read_relative_or_absolute` (`config/templates`, then
      `tmp_path_factory.mktemp("outside") / "templates"`, an absolute folder outside the root whose last part is
      `templates`); into `tests/unit/test_commands.py` `test_the_two_tables_are_printed_and_nothing_is_read_or_called`,
      `test_a_config_holds_the_tables_and_nothing_else_by_default` (Decision 14) and the new
      `test_two_configs_run_in_one_process_each_on_its_own_files` and
      `TestTheCommands::test_targets_and_envs_open_no_file_under_the_root` (with `whole(root, token)` written, the
      record around `targets` and `envs` stays empty).
      Verify: `uv run pytest tests/unit/test_steps.py tests/unit/test_commands.py -q`.
- [ ] 9.2 Feature: add `shaped` to `keyrotator/files.py` and `align_place` and the `align` command to `steps.py`. Port
      TestAlign but `test_drop_is_a_flag_of_align_alone` (16) into `tests/unit/test_align.py`.
      Verify: `uv run pytest tests/unit/test_align.py -q`; every written file has mode 600 and no output holds a
      generated value.
- [ ] 9.3 Feature: add `check` to `steps.py`: `belongs`, `next_name`, `unlisted`, `own`, `waits`, `unmade`,
      `unwritten`, `idle`, `in_files`, `beyond`, `proven`, `answering`, `recorded`, `check`, `tried`, `attempts`,
      `check_file` (its `except Exception` keeping `# noqa: BLE001` with its reason in the comment line above,
      Decision 7) and `check_command`, and the providers' `ByHand.answer` (through its `Tries`) and
      `MadeHere.answer`, which this task alone adds. Port TestCheck
      (14) into `tests/unit/test_steps.py`; into `tests/unit/test_commands.py`
      `test_check_envs_tries_every_credential_of_every_file_and_names_what_it_left_alone`,
      `test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone` (the fake try raises the error,
      Decision 14) and `test_a_provider_says_itself_that_no_call_lists_its_keys`. Add
      `test_the_ledger_is_the_file_the_settings_name` to `tests/unit/test_ledger.py` and
      `test_check_holds_a_secret_made_here_to_its_least_length` to `tests/unit/test_basic_providers.py`.
      Verify: `uv run pytest tests/unit/test_steps.py tests/unit/test_commands.py tests/unit/test_ledger.py
      tests/unit/test_basic_providers.py -q`.
- [ ] 9.4 Feature: add `rotate` to `steps.py`: `patient_probe`, `renew`, `remake`, `rotate` (a `MadeHere` routed to
      `remake`, an `OwnRotation` to `rotate_credentials(key, config, force)`) and `rotate_command`, every age held to
      `config.settings.max_age_days`. Port TestRotate (6) into `tests/unit/test_steps.py` and add
      `test_the_maximum_age_of_the_settings_decides_when_a_key_is_due` to it; port
      `test_rotate_is_the_provider_s_own_where_it_has_one` and
      `test_a_file_that_is_missing_is_named_before_the_provider_renews_anything` into `tests/unit/test_commands.py`
      (`Own.rotate_credentials`); add `test_rotate_makes_a_secret_into_every_target_and_the_ledger_and_prints_none`
      and `test_a_secret_under_the_maximum_age_is_not_made_again_without_force` to
      `tests/unit/test_basic_providers.py`.
      Verify: `uv run pytest tests/unit/test_steps.py tests/unit/test_commands.py tests/unit/test_basic_providers.py -q`.
- [ ] 9.5 Feature: add `push` to `steps.py`: `stores_of`, `behind`, `sendable`, `unsettled`, `agreed`, `push`,
      `restarted` and `push_command` for keys. Port TestPush (7) and TestTheRestartAfterAStoreWasSet (3) into
      `tests/unit/test_steps.py`, and `test_overwrite_answers_the_question_of_a_store_but_never_of_one_of_production`
      into `tests/unit/test_commands.py`.
      Verify: `uv run pytest tests/unit/test_steps.py tests/unit/test_commands.py -q`.
- [ ] 9.6 Feature: add `verify` to `steps.py`: `in_stores`, `verify`, `lines_of`, `strangers`, `verify_place` and
      `verify_command`. Port TestVerify (6) into `tests/unit/test_steps.py`, and add to it
      `test_a_variable_the_store_holds_and_the_file_lacks_is_named` (the store of `cd` holds `OLD_URL` with a
      generated value, `.env.github.cd` has no line of it; `verify github-cd` prints "in the store with no line in the
      file: OLD_URL" and not the value).
      Verify: `uv run pytest tests/unit/test_steps.py -q -k TestVerify`; the new test fails while `plan` reads the
      variables through `get_secrets` with the file's names.
- [ ] 9.7 Feature: add `prune` to `steps.py`: `still_held`, `needed`, `end_by_hand`, `prune` and `prune_command`. Port
      TestPrune (7) into `tests/unit/test_steps.py`; port `test_prune_of_a_key_no_call_lists_is_the_ledger_s` and
      `test_a_line_of_a_key_no_call_lists_that_is_not_filled_waits_and_fails_no_step` into
      `tests/unit/test_commands.py`.
      Verify: `uv run pytest tests/unit/test_steps.py tests/unit/test_commands.py -q`.
- [ ] 9.8 Feature: add `update` to `steps.py`: `torn`, `report`, `file_state` (its modification time read with
      `tz=UTC` and turned to local time, `DTZ006`), `witness` (its nested `if` one condition, `SIM102`),
      `update_place`, `update` (its help naming `keyrotator update`) and the place part of `push_command` (Decision 7). Port
      TestAWholeFileIntoItsStore (8) into `tests/unit/test_update.py`.
      Verify: `uv run pytest tests/unit/test_update.py -q`.
- [ ] 9.9 Feature: add `list` and `cycle` to `steps.py`: `dated`, `granted`, `standing`, `show_recorded`,
      `show_issued` and `cycle`. Port `test_list_reads_the_ledger_and_no_value_file`,
      `test_the_six_steps_run_in_order_and_stop_at_the_first_that_fails`,
      `test_the_six_steps_pass_once_the_stores_were_set`,
      `test_a_command_that_opens_a_value_file_runs_from_a_terminal_only` (on the `config` table, without the key
      tool's patch of `main_checkout`, Decision 14) and
      `test_what_an_issued_key_may_do_is_held_against_what_its_provider_says` into `tests/unit/test_commands.py`, and
      `test_drop_is_a_flag_of_align_alone` into `tests/unit/test_align.py`. Add to TestTheCommands
      `test_without_a_terminal_a_command_opens_no_file_and_prints_nothing`: with `whole(root, token)` written and
      standard input no terminal, each of the nine commands of the ported test exits 1 under `opened(root)` with an
      empty record and an empty standard output; then, with the terminal in place, `validate` under the same record
      opens `.env.test`.
      Verify: `uv run pytest tests/unit/test_commands.py tests/unit/test_align.py -q`; moving the guard of
      `validate_command` below its first read of a value file, tried and reverted, makes the new test fail.

## 10. OpenRouter

- [ ] 10.1 Feature: add `keyrotator/providers/openrouter.py`: `Guardrail` (Decision 11), `openrouter_connection`
      (its `keychain` required), `openrouter_rows(path, what, connection, ask)`, `openrouter_guardrails(connection,
      ask)`, `guardrail_of`, `openrouter_key`, `openrouter_refused`, `OpenRouterKey(guardrail, connection, ask)` and
      `OpenRouterTry(ask, warning_days)`, every field required (Decision 3); the guardrail description of Decision 7.
      Port TestTryingTheOpenRouterKey (5) and the 25 tests of TestAKeyOfOpenRouter that 10.2 does not name into
      `tests/unit/test_openrouter.py`, with the connection of workspace `example-workspace`, service
      `example-management` and account `openrouter` over a `SecurityKeychain` with a fake runner, and the
      OpenRouter fake answering under `https://openrouter.ai/api/v1`; add to TestTryingTheOpenRouterKey
      `test_the_warning_is_the_one_the_try_is_made_with` (made with 30 days, a key that ends in 20).
      Verify: `uv run pytest tests/unit/test_openrouter.py -q`; `grep -rn "example-management" tests/unit` finds the
      neutral name and the owner's item appears nowhere.
- [ ] 10.2 Feature: add `guardrails_of_table`, `held_guardrail` and `guardrails_command` to
      `keyrotator/providers/openrouter.py` and `guardrails` to `steps.COMMANDS`: each guardrail through the
      connection and `ask` of its first key, each connection's guardrails listed once, and keys under one guardrail
      with different connections refused before the terminal guard (Decision 16). Add to TestAKeyOfOpenRouter
      `test_each_guardrail_is_set_through_the_connection_of_its_first_key` (two connections over two fake keychains
      holding two generated management keys; each list and each write carries its own) and
      `test_keys_under_one_guardrail_through_two_connections_are_refused` (no keychain read, no request). Port the
      other 12 tests of TestAKeyOfOpenRouter into `tests/unit/test_openrouter.py`:
      `test_the_guardrails_of_a_table_are_each_named_once_in_its_order`,
      `test_the_list_says_that_a_key_of_another_repository_stands_in_it`,
      `test_rotate_writes_a_key_that_came_under_its_guardrail_and_prints_none`,
      `test_check_fails_the_key_of_a_file_that_is_under_no_guardrail`,
      `test_a_missing_guardrail_is_made_and_one_that_is_there_is_set_whole`, `test_anything_but_a_yes_sets_nothing`,
      `test_a_guardrail_openrouter_does_not_take_stops_the_rest`, `test_a_table_with_one_guardrail_is_asked_for_this_one`,
      `test_a_word_is_refused_before_the_keychain_is_read`,
      `test_a_table_without_a_key_of_openrouter_has_nothing_to_set`,
      `test_without_a_terminal_no_guardrail_is_asked_for_or_set` and
      `test_a_guardrail_without_a_budget_or_a_model_is_shown_as_open`; and port
      `test_without_a_command_it_names_them_and_exits_two` into `tests/unit/test_commands.py`.
      Verify: `uv run pytest tests/unit/test_openrouter.py tests/unit/test_commands.py -q`; TestAKeyOfOpenRouter holds
      39 test functions, the 37 of the key tool and the two new ones.

## 11. The public API and the port list

- [ ] 11.1 Feature: export `Config`, `Settings`, the model, the protocols, the built-ins and the failures from
      `keyrotator/__init__.py` (ARCHITECTURE §3), beside the helpers 3.1 exported; update the docstring of
      `tests/unit/test_package.py`; add `test_every_built_in_offers_its_operations_under_their_new_names` and
      `test_a_built_in_made_without_its_seam_is_refused_when_it_is_made` (each of `GitHubCli`, `GitHubStore`,
      `OpenRouterKey`, `OpenRouterTry`, `SecurityKeychain`, `KeyringKeychain` and `KeychainConnection` made without
      its runner, `cli`, `ask`, backend or keychain raises `TypeError`) to `tests/unit/test_model.py`, and
      `test_the_package_holds_no_owner_s_constant_or_local_path` to `tests/unit/test_package.py`.
      Verify: `uv run pytest tests/unit/test_model.py tests/unit/test_package.py -q`;
      `uv run python -c "from keyrotator import Config, Failure, Provider, Store"`.
- [ ] 11.2 Test: add `tests/unit/fixtures/key_tool_tests.tsv` (the 174 test names of the key tool, each with its
      target file, `02` for the main-checkout test, or the new name of the configure test) and
      `test_every_test_of_the_key_tool_is_ported_under_its_name` to `tests/unit/test_test_rules.py`: it asserts 174
      rows of 174 distinct names, exactly one `02` and exactly one rename, and finds every other name, and the new
      name, as a test function of the file its row names (design.md Decision 14).
      Verify: `uv run pytest tests/unit/test_test_rules.py -q`; deleting one row of the list, and separately removing
      one ported test, each makes the check fail.

## 12. Documents and the gate

- [ ] 12.1 Docs: bring the documents to what the code states. `docs/ARCHITECTURE.md` §3 (the layout as built,
      `Guardrail` in `providers/openrouter.py`, `GitHubCli`, `steps.dispatch`, the exports of Decision 17), §4 (the
      `Config` methods, the templates folder against the root, the seams as required fields, `GitHubCli(run, root)`,
      a store's template, the order of Decision 15, and the `Tries` held by the built-ins), §6 (`get_secrets`;
      `remove_secrets` and `validate_credentials` arrive with their first caller) and §12 (OQ-2's state); §13 gets
      three rows dated the day of the commit, change `01-core-port`: §3, `Guardrail` lives in `providers/openrouter.py`
      (Decision 11); §3, `keyrotator` exports the helpers of a repository's own try (Decision 17); §4, `gh` runs in
      the table's root and a GitHub store is made with its place's template (Decisions 3, 15);
      `docs/TESTING.md` §1 (the seams as handed in: `Runner`, `ask` with its opener, `Keychain`) and §2 (the test files
      of design.md Decision 14); `AGENTS.md` "Code Structure" (the modules, no console script until 02); `CHANGELOG.md`
      `## Unreleased` / `### Added` (the library: Config, steps, GitHub store, OpenRouter, by hand, made here, keyring).
      Verify: `uv run pytest tests/unit/test_release_docs.py -q`; `grep -n "GitHubCli\|dispatch" docs/ARCHITECTURE.md`;
      `grep -n "01-core-port" docs/ARCHITECTURE.md` shows the three §13 rows; `make specs`.
- [ ] 12.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. Run `uv run pre-commit run
      --all-files`, whose secret scan finds nothing in `tests/`, and `uv run pytest tests/unit -q --cov=keyrotator`,
      which meets 00's floor of 90 %.
      Verify: the five commands exit 0.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| core/model: One Config carries a table to every step | A Config made with its root alone | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_a_config_holds_the_tables_and_nothing_else_by_default` | 9.1 |
| core/model: One Config carries a table to every step | Two tables in one process | `tests/unit/test_commands.py::TestTheCommands::test_two_configs_run_in_one_process_each_on_its_own_files` | 9.1 |
| core/model: Settings and their defaults | The defaults | `tests/unit/test_model.py::test_the_settings_default_to_the_values_of_the_key_tool` | 2.1 |
| core/model: Settings and their defaults | Another maximum age | `tests/unit/test_steps.py::TestRotate::test_the_maximum_age_of_the_settings_decides_when_a_key_is_due` | 9.4 |
| core/model: Settings and their defaults | Another templates folder | `tests/unit/test_steps.py::TestValidate::test_the_templates_folder_of_the_settings_is_read_relative_or_absolute` | 9.1 |
| core/model: The lines one key becomes | A pair | `tests/unit/test_model.py::test_a_pair_is_written_as_its_two_lines` | 2.1 |
| core/model: The lines one key becomes | A password inside a URL | `tests/unit/test_model.py::test_a_password_inside_a_url_is_written_as_the_whole_url` | 2.1 |
| core/model: The lines one key becomes | A URL without a password | `tests/unit/test_model.py::test_a_url_without_a_password_is_refused_by_its_variable_and_file` | 2.1 |
| core/model: The operations of a provider and a store | The built-ins under their new names | `tests/unit/test_model.py::test_every_built_in_offers_its_operations_under_their_new_names` | 11.1 |
| core/model: A built-in is made with what it calls out through | Made without a seam | `tests/unit/test_model.py::test_a_built_in_made_without_its_seam_is_refused_when_it_is_made` | 11.1 |
| core/model: The package holds no owner's value | A search of the package | `tests/unit/test_package.py::test_the_package_holds_no_owner_s_constant_or_local_path` | 11.1 |
| core/value-files: A value file is read by name and its other lines by number | Names, a repeated name and lines that are not assignments | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_file_is_read_by_name_and_its_other_lines_by_number` | 4.1 |
| core/value-files: A value is read as a run reads it | Quotes and comments | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_is_read_as_a_run_reads_it_without_its_quotes_and_a_comment_after_it` | 4.1 |
| core/value-files: A quoted value may span lines | A PEM block | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_quoted_value_that_spans_lines_is_one_value_with_its_line_breaks` | 4.1 |
| core/value-files: A quoted value may span lines | A quote no line closes | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_quote_no_line_closes_cannot_be_read_and_the_lines_after_it_are` | 4.1 |
| core/value-files: A space before the equals sign is read by align alone | Read only where asked | `tests/unit/test_files.py::TestALineWithASpaceBeforeTheEqualsSign::test_it_is_read_as_an_assignment_only_where_asked_and_never_inside_a_quoted_value` | 4.1 |
| core/value-files: A placeholder is not filled | Placeholders | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_placeholder_or_nothing_is_not_filled` | 4.1 |
| core/value-files: A placeholder is not filled | Values | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_without_a_placeholder_is_filled` | 4.1 |
| core/value-files: A template says which line is a secret | Two sections | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_template_says_which_name_is_a_secret_and_which_a_variable` | 4.1 |
| core/value-files: A template says which line is a secret | A name under neither word | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_name_under_neither_word_is_a_mistake_of_the_template` | 4.1 |
| core/value-files: A template lists the names to fill and those a file may leave out | Required and optional names | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_template_lists_the_names_to_fill_and_the_ones_a_file_may_leave_out` | 4.1 |
| core/value-files: Where a value file's template is | The rule alone | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_value_file_has_the_template_of_its_name` | 4.1 |
| core/value-files: Where a value file's template is | A place names its template | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_place_names_its_template_where_the_name_of_its_file_does_not` | 4.1 |
| core/value-files: One variable is written in place | A line beside a value that spans lines | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_line_is_replaced_whole_and_a_value_that_spans_lines_stays_whole_beside_it` | 4.1 |
| core/value-files: One variable is written in place | Mode and link | `tests/unit/test_files.py::TestTheLinesOfAFile::test_a_linked_value_file_is_written_where_the_link_points_with_mode_600` | 4.1 |
| core/value-files: align writes a file in its template's layout | A file in another order with a line of its own | `tests/unit/test_align.py::TestAlign::test_a_file_is_written_as_its_template_lays_it_out_and_keeps_every_value` | 9.2 |
| core/value-files: align writes a file in its template's layout | The sections of a GitHub store's template | `tests/unit/test_align.py::TestAlign::test_the_sections_of_a_github_template_are_carried_over` | 9.2 |
| core/value-files: Without a yes nothing is written | No answer | `tests/unit/test_align.py::TestAlign::test_without_a_yes_nothing_is_written` | 9.2 |
| core/value-files: A line the file lacks keeps the template's placeholder | A missing name and an optional one the file holds | `tests/unit/test_align.py::TestAlign::test_a_line_the_file_lacks_keeps_its_placeholder_and_a_commented_one_gives_way_to_the_file` | 9.2 |
| core/value-files: align writes NAME=value | Loose lines and a value over lines | `tests/unit/test_align.py::TestAlign::test_a_space_before_the_equals_sign_is_taken_out_and_a_quoted_value_over_lines_stays_whole` | 9.2 |
| core/value-files: Lines no template lists stand at the end | Unreadable lines | `tests/unit/test_align.py::TestAlign::test_a_line_that_cannot_be_read_stands_at_the_end_as_it_is_and_is_never_printed` | 9.2 |
| core/value-files: A name the file holds more than once becomes one line | One filled line and a placeholder | `tests/unit/test_align.py::TestAlign::test_a_name_the_file_has_twice_becomes_the_one_line_that_is_filled` | 9.2 |
| core/value-files: A name the file holds more than once becomes one line | Two different values | `tests/unit/test_align.py::TestAlign::test_of_a_name_filled_twice_and_not_with_one_value_the_last_line_is_kept_and_the_copy_holds_the_other` | 9.2 |
| core/value-files: drop leaves out the lines no template lists | Dropped lines | `tests/unit/test_align.py::TestAlign::test_with_drop_the_lines_no_template_lists_are_left_out_and_the_copy_holds_them` | 9.2 |
| core/value-files: drop leaves out the lines no template lists | Another command with drop | `tests/unit/test_align.py::TestAlign::test_drop_is_a_flag_of_align_alone` | 9.9 |
| core/value-files: The copy holds every line left out and is never overwritten | A later run with drop | `tests/unit/test_align.py::TestAlign::test_a_later_run_goes_on_with_the_copy_that_holds_every_line_it_leaves_out` | 9.2 |
| core/value-files: The copy holds every line left out and is never overwritten | A line added since the copy was made | `tests/unit/test_align.py::TestAlign::test_a_line_added_since_the_copy_was_made_is_not_left_out_while_that_copy_is_there` | 9.2 |
| core/value-files: The copy holds every line left out and is never overwritten | A copy from elsewhere | `tests/unit/test_align.py::TestAlign::test_the_copy_of_an_earlier_run_is_never_overwritten` | 9.2 |
| core/value-files: A file laid out already is left alone | A second run | `tests/unit/test_align.py::TestAlign::test_a_file_laid_out_as_its_template_is_left_alone` | 9.2 |
| core/value-files: A result that would read differently is refused | A quote that would close another line | `tests/unit/test_align.py::TestAlign::test_a_file_whose_lines_would_read_differently_in_the_new_order_is_refused` | 9.2 |
| core/value-files: A missing file is made from its template after a yes | No, then yes | `tests/unit/test_align.py::TestAlign::test_a_file_that_is_not_there_is_made_from_its_template_after_a_yes` | 9.2 |
| core/value-files: Without a word align goes over every place | Every place, no answer | `tests/unit/test_align.py::TestAlign::test_without_a_word_every_place_is_gone_over_and_each_file_has_its_own_question` | 9.2 |
| core/ledger: The ledger holds a digest and never the key | A record | `tests/unit/test_ledger.py::TestTheLedger::test_it_holds_a_digest_and_never_the_key` | 5.1 |
| core/ledger: A digest tells keys apart within one ledger | Two keys, the same ledger again | `tests/unit/test_ledger.py::TestTheLedger::test_a_digest_tells_two_keys_apart_and_is_the_same_the_next_time` | 5.1 |
| core/ledger: A digest tells keys apart within one ledger | Two ledgers | `tests/unit/test_ledger.py::TestTheLedger::test_two_ledgers_give_one_key_two_digests` | 5.1 |
| core/ledger: A ledger of another shape is refused | Files the ledger did not write | `tests/unit/test_ledger.py::TestTheLedger::test_a_file_this_module_did_not_write_is_refused` | 5.1 |
| core/ledger: The ledger keeps the key tool's format | A ledger of the key tool | `tests/unit/test_ledger.py::TestTheLedger::test_a_ledger_of_the_key_tool_is_read_and_written_back_in_its_format` | 5.1 |
| core/ledger: The ledger is the file the settings name | Another name | `tests/unit/test_ledger.py::TestTheLedger::test_the_ledger_is_the_file_the_settings_name` | 9.3 |
| core/safety: A request follows no redirect | A redirect | `tests/unit/test_safety.py::TestAsking::test_a_redirect_is_an_answer_and_no_next_request` | 3.1 |
| core/safety: A credential travels in a header | A header and a form | `tests/unit/test_safety.py::TestAsking::test_a_credential_travels_in_a_header_and_a_form_makes_the_request_a_post` | 3.1 |
| core/safety: A credential travels in a header | A JSON body and another method | `tests/unit/test_safety.py::TestAsking::test_a_json_body_makes_a_post_and_another_method_can_be_named` | 3.1 |
| core/safety: A credential travels in a header | The user agent | `tests/unit/test_safety.py::TestAsking::test_the_user_agent_is_keyrotator` | 3.1 |
| core/safety: A refusal is an answer | A refusal | `tests/unit/test_safety.py::TestAsking::test_a_refusal_is_an_answer_with_its_status_and_a_body_only_where_it_is_an_object` | 3.1 |
| core/safety: A refusal is an answer | No answer | `tests/unit/test_safety.py::TestAsking::test_a_host_that_does_not_answer_or_answers_no_http_is_no_status` | 3.1 |
| core/safety: A base URL is rebuilt from its host and its path | An allowed host | `tests/unit/test_safety.py::TestTheHostsAKeyIsTriedAt::test_a_base_url_is_built_again_from_its_host_and_its_path` | 3.1 |
| core/safety: A base URL is rebuilt from its host and its path | Another host or plain http | `tests/unit/test_safety.py::TestTheHostsAKeyIsTriedAt::test_any_other_host_and_plain_http_are_refused` | 3.1 |
| core/safety: A base URL is rebuilt from its host and its path | No hosts named | `tests/unit/test_safety.py::TestTheHostsAKeyIsTriedAt::test_without_a_host_plain_http_a_user_and_what_is_no_url_are_still_refused` | 3.1 |
| core/safety: A tool gets a value on standard input | A value in, a failure out | `tests/unit/test_safety.py::TestRunningATool::test_a_value_travels_on_standard_input_and_a_failure_names_three_words_and_no_key` | 3.1 |
| core/safety: A tool gets a value on standard input | A missing tool | `tests/unit/test_safety.py::TestRunningATool::test_a_tool_that_is_missing_is_named` | 3.1 |
| core/safety: A tool gets a value on standard input | A withheld message | `tests/unit/test_safety.py::TestRunningATool::test_a_quiet_call_withholds_the_message_of_its_failure` | 3.1 |
| core/safety: A tool runs with the table's environment | Shell and table | `tests/unit/test_safety.py::TestRunningATool::test_a_tool_runs_with_what_the_table_names_where_the_shell_names_nothing` | 3.1 |
| core/safety: A tool runs with the table's environment | A directory | `tests/unit/test_safety.py::TestRunningATool::test_a_tool_runs_in_the_directory_the_call_names` | 3.1 |
| core/safety: An id and a secret make one Basic header | A client | `tests/unit/test_safety.py::TestHttpBasic::test_a_client_s_id_and_secret_are_one_header_and_read_back_as_they_were` | 3.1 |
| core/safety: A repository's own try imports its helpers from the package | The names a try imports | `tests/unit/test_package.py::test_a_repository_s_try_imports_its_helpers_from_keyrotator` | 3.1 |
| core/safety: A repository's own try imports its helpers from the package | An end date | `tests/unit/test_safety.py::test_soon_warns_within_the_days_it_is_given` | 3.1 |
| core/safety: A command that opens a value file runs from a terminal only | No terminal | `tests/unit/test_commands.py::TestTheCommands::test_a_command_that_opens_a_value_file_runs_from_a_terminal_only` | 9.9 |
| core/safety: A command that opens a value file runs from a terminal only | Nothing opened before the refusal | `tests/unit/test_commands.py::TestTheCommands::test_without_a_terminal_a_command_opens_no_file_and_prints_nothing` | 9.9 |
| core/safety: A command that opens a value file runs from a terminal only | guardrails without a terminal | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_without_a_terminal_no_guardrail_is_asked_for_or_set` | 10.2 |
| core/safety: A credential is tried once | Two checks | `tests/unit/test_steps.py::TestCheck::test_a_key_the_ledger_knows_is_not_recorded_again_and_is_tried_once_a_process` | 9.3 |
| core/safety: A credential is tried once | A try that costs something | `tests/unit/test_steps.py::TestCheck::test_a_try_that_costs_something_is_asked_for_first` | 9.3 |
| core/safety: A failure is one line and an unexpected error is named by its class | A failure and an error | `tests/unit/test_commands.py::TestTheCommands::test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone` | 9.3 |
| core/safety: Output takes one path | A search of the package | `tests/unit/test_package.py::test_the_package_prints_through_one_function` | 3.1 |
| core/connections: A management credential is read by service and account, once | Two lists, one read | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_the_management_key_is_read_from_the_keychain_once_a_process` | 10.1 |
| core/connections: A management credential is read by service and account, once | Never shown | `tests/unit/test_connections.py::test_a_connection_shows_its_secret_in_no_repr_and_no_failure` | 6.2 |
| core/connections: keyring reads the item | An item and none | `tests/unit/test_connections.py::test_keyring_reads_the_item_by_service_and_account` | 6.1 |
| core/connections: security reads the item by service and account | The call and a failure | `tests/unit/test_connections.py::test_security_reads_the_item_and_its_failure_reads_as_none` | 6.1 |
| core/connections: A keychain error is named by its class | A locked keychain | `tests/unit/test_connections.py::test_a_keyring_error_is_a_failure_named_by_its_class` | 6.1 |
| core/connections: Without a terminal the keychain is not read | No terminal | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_without_a_terminal_the_keychain_is_not_read` | 10.1 |
| core/connections: A missing item says how one is stored | An empty keychain | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_keychain_without_the_key_says_how_one_is_stored` | 10.1 |
| core/connections: keyring is the default keychain | The default keychain | `tests/unit/test_connections.py::test_the_default_keychain_is_keyring` | 6.2 |
| core/steps: The commands are run by their word | No command | `tests/unit/test_commands.py::TestTheCommands::test_without_a_command_it_names_them_and_exits_two` | 10.2 |
| core/steps: The words name keys and places | Words that name keys | `tests/unit/test_steps.py::TestChoosingKeysAndPlaces::test_all_a_kind_a_key_and_a_place_each_name_keys` | 9.1 |
| core/steps: The words name keys and places | A word that names nothing | `tests/unit/test_steps.py::TestChoosingKeysAndPlaces::test_a_word_that_names_nothing_is_refused_with_what_can_be_named` | 9.1 |
| core/steps: The words name keys and places | A step on files | `tests/unit/test_steps.py::TestChoosingKeysAndPlaces::test_a_step_on_files_takes_a_place_for_its_file_and_not_for_its_keys` | 9.1 |
| core/steps: A flag a command does not take is refused | A wrong flag | `tests/unit/test_steps.py::TestChoosingKeysAndPlaces::test_a_flag_a_command_does_not_take_is_refused` | 9.1 |
| core/steps: A step ends with one line | Done | `tests/unit/test_steps.py::TestValidate::test_a_file_with_the_names_of_its_template_passes` | 9.1 |
| core/steps: A step ends with one line | Failed | `tests/unit/test_steps.py::TestValidate::test_a_file_that_differs_from_its_template_fails` | 9.1 |
| core/steps: validate compares names and never a value | A file that differs | `tests/unit/test_steps.py::TestValidate::test_a_file_that_differs_from_its_template_fails` | 9.1 |
| core/steps: validate compares names and never a value | A piece of a value on a line of its own | `tests/unit/test_steps.py::TestValidate::test_a_piece_of_a_value_on_a_line_of_its_own_is_told_by_its_number_and_never_printed` | 9.1 |
| core/steps: validate compares names and never a value | A quoted value over lines | `tests/unit/test_steps.py::TestValidate::test_a_quoted_value_that_spans_lines_is_one_line_of_its_file_and_never_printed` | 9.1 |
| core/steps: validate compares names and never a value | A placeholder | `tests/unit/test_steps.py::TestValidate::test_a_placeholder_is_named_and_fails_nothing` | 9.1 |
| core/steps: A file a machine lacks fails only where it was asked for | Every place and one place | `tests/unit/test_steps.py::TestValidate::test_a_file_this_machine_lacks_fails_only_when_it_was_asked_for` | 9.1 |
| core/steps: check proves the key of the files and records it | A place | `tests/unit/test_steps.py::TestCheck::test_a_place_is_checked_for_the_keys_of_its_file` | 9.3 |
| core/steps: check proves the key of the files and records it | A line the try needs is missing | `tests/unit/test_steps.py::TestCheck::test_a_line_the_try_reads_and_the_file_lacks_fails` | 9.3 |
| core/steps: check envs tries every credential of every file | Keys, a probe and what is left alone | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_check_envs_tries_every_credential_of_every_file_and_names_what_it_left_alone` | 9.3 |
| core/steps: rotate of a provider that renews in place is the provider's | Own rotation | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_rotate_is_the_provider_s_own_where_it_has_one` | 9.4 |
| core/steps: rotate of a provider that renews in place is the provider's | A missing file | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_a_file_that_is_missing_is_named_before_the_provider_renews_anything` | 9.4 |
| core/steps: push sends a recorded key to every store that lacks it | Two stores | `tests/unit/test_steps.py::TestPush::test_a_recorded_key_goes_to_every_store_that_lacks_it_after_one_question_each` | 9.5 |
| core/steps: push sends a recorded key to every store that lacks it | A no | `tests/unit/test_steps.py::TestPush::test_a_no_sets_nothing_in_that_store_and_the_next_is_still_asked` | 9.5 |
| core/steps: push sends a recorded key to every store that lacks it | A store set since the files hold the key | `tests/unit/test_steps.py::TestPush::test_a_store_set_since_the_files_hold_the_key_is_left_alone` | 9.5 |
| core/steps: push sends a recorded key to every store that lacks it | Two keys of one store | `tests/unit/test_steps.py::TestPush::test_two_keys_of_one_store_go_there_after_one_question` | 9.5 |
| core/steps: push sends a recorded key to every store that lacks it | A store that refuses | `tests/unit/test_steps.py::TestPush::test_a_store_that_refuses_is_counted_and_stops_no_other` | 9.5 |
| core/steps: overwrite never answers for production | A production store | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_overwrite_answers_the_question_of_a_store_but_never_of_one_of_production` | 9.5 |
| core/steps: A restart after a store was set is named | Restarted | `tests/unit/test_steps.py::TestTheRestartAfterAStoreWasSet::test_a_restart_is_named` | 9.5 |
| core/steps: A restart after a store was set is named | Not restarted | `tests/unit/test_steps.py::TestTheRestartAfterAStoreWasSet::test_a_restart_that_did_not_happen_is_named_and_fails` | 9.5 |
| core/steps: A restart after a store was set is named | Nothing runs | `tests/unit/test_steps.py::TestTheRestartAfterAStoreWasSet::test_where_nothing_runs_it_says_why_nothing_restarted_and_fails_nothing` | 9.5 |
| core/steps: verify proves every store of a key without trying it | Both stores proven | `tests/unit/test_steps.py::TestVerify::test_a_secret_set_since_the_files_hold_the_key_proves_its_store` | 9.6 |
| core/steps: verify proves every store of a key without trying it | Set before, or never | `tests/unit/test_steps.py::TestVerify::test_a_secret_set_before_or_never_fails` | 9.6 |
| core/steps: verify proves every store of a key without trying it | A key the ledger does not know | `tests/unit/test_steps.py::TestVerify::test_it_tries_nothing_and_records_nothing` | 9.6 |
| core/steps: verify proves every store of a key without trying it | A store that cannot be asked | `tests/unit/test_steps.py::TestVerify::test_a_store_that_cannot_be_asked_is_not_proven` | 9.6 |
| core/steps: verify of a place holds its file against its store by name | A place | `tests/unit/test_steps.py::TestVerify::test_a_place_is_held_against_its_store_by_name` | 9.6 |
| core/steps: verify of a place holds its file against its store by name | A variable only the store holds | `tests/unit/test_steps.py::TestVerify::test_a_variable_the_store_holds_and_the_file_lacks_is_named` | 9.6 |
| core/steps: verify of a place holds its file against its store by name | A local file | `tests/unit/test_steps.py::TestVerify::test_a_file_of_a_local_run_goes_to_no_store` | 9.6 |
| core/steps: prune ends nothing while a store lacks the newest key | A store that lacks it | `tests/unit/test_steps.py::TestPrune::test_a_store_that_does_not_hold_the_newest_ends_nothing` | 9.7 |
| core/steps: A key that waits fails no step | A line not filled | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_a_line_of_a_key_no_call_lists_that_is_not_filled_waits_and_fails_no_step` | 9.7 |
| core/steps: A key that waits fails no step | Nothing recorded | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_prune_of_a_key_no_call_lists_is_the_ledger_s` | 9.7 |
| core/steps: update sends a place's file to its store after a yes | The names first | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_the_names_are_shown_first_and_nothing_is_set_before_a_yes` | 9.8 |
| core/steps: update sends a place's file to its store after a yes | A yes | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_a_yes_sets_every_filled_secret_and_the_variables_that_differ` | 9.8 |
| core/steps: update sends a place's file to its store after a yes | Named lines | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_named_lines_limit_it_to_those_lines` | 9.8 |
| core/steps: update sends a place's file to its store after a yes | Refused words | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_a_line_the_file_lacks_and_a_file_of_a_local_run_are_refused` | 9.8 |
| core/steps: update sends a place's file to its store after a yes | A name kept as the other kind | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_a_store_keeps_a_name_only_as_a_secret_or_as_a_variable` | 9.8 |
| core/steps: update without a place shows every file and asks which | No place | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_without_a_place_it_shows_the_state_of_every_file_and_asks_which` | 9.8 |
| core/steps: update without a place shows every file and asks which | Wrong words | `tests/unit/test_update.py::TestAWholeFileIntoItsStore::test_a_word_that_is_neither_a_place_nor_a_name_is_refused` | 9.8 |
| core/steps: targets and envs read nothing | The two tables | `tests/unit/test_commands.py::TestTheCommands::test_the_two_tables_are_printed_and_nothing_is_read_or_called` | 9.1 |
| core/steps: targets and envs read nothing | No file opened | `tests/unit/test_commands.py::TestTheCommands::test_targets_and_envs_open_no_file_under_the_root` | 9.1 |
| core/steps: list reads the ledger and no value file | Replaced, due and shared | `tests/unit/test_commands.py::TestTheCommands::test_list_reads_the_ledger_and_no_value_file` | 9.9 |
| core/steps: What an issued key may do is held against the table | Narrower and wider | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_what_an_issued_key_may_do_is_held_against_what_its_provider_says` | 9.9 |
| core/steps: cycle runs the six steps in order | Stopped | `tests/unit/test_commands.py::TestTheCommands::test_the_six_steps_run_in_order_and_stop_at_the_first_that_fails` | 9.9 |
| core/steps: cycle runs the six steps in order | Passed | `tests/unit/test_commands.py::TestTheCommands::test_the_six_steps_pass_once_the_stores_were_set` | 9.9 |
| connectors/github-store: A store is one place GitHub keeps values | An environment and the repository | `tests/unit/test_github_store.py::TestAGitHubStore::test_an_environment_is_asked_with_its_name_and_the_repository_without_one` | 8.1 |
| connectors/github-store: A store is one place GitHub keeps values | The repository of the root | `tests/unit/test_github_store.py::TestAGitHubStore::test_the_repository_is_asked_in_the_root_of_the_config` | 8.1 |
| connectors/github-store: A store is one place GitHub keeps values | The Dependabot secrets | `tests/unit/test_github_store.py::TestAGitHubStore::test_the_dependabot_store_keeps_secrets_and_lists_no_variable` | 8.1 |
| connectors/github-store: An environment GitHub does not know is named with the call that creates it | 404 and another refusal | `tests/unit/test_github_store.py::TestAGitHubStore::test_an_environment_github_does_not_know_is_named_with_the_call_that_creates_it` | 8.1 |
| connectors/github-store: The repository's variables take no secret | A secret for the repository | `tests/unit/test_github_store.py::TestAGitHubStore::test_the_repository_keeps_variables_and_is_sent_no_secret` | 8.1 |
| connectors/github-store: A line goes to the store as its template says | A secret and a variable | `tests/unit/test_github_store.py::TestAGitHubStore::test_a_line_goes_there_as_its_template_says` | 8.1 |
| connectors/github-store: A line goes to the store as its template says | A place that names its template | `tests/unit/test_github_store.py::TestAGitHubStore::test_a_place_that_names_its_template_decides_its_store_s_kinds` | 8.1 |
| connectors/github-store: A line goes to the store as its template says | No value on a command line | `tests/unit/test_steps.py::TestPush::test_a_key_is_never_an_argument_of_a_command` | 9.5 |
| connectors/github-store: A store gives back its variables alone | Asked for three names | `tests/unit/test_github_store.py::TestAGitHubStore::test_get_secrets_gives_back_the_variables_asked_for_and_never_a_secret` | 8.1 |
| connectors/github-store: A variable is proven by its value and a secret by its date | Value, date and no date | `tests/unit/test_github_store.py::TestAGitHubStore::test_a_variable_is_proven_by_its_value_and_a_secret_by_its_date` | 8.1 |
| connectors/github-store: A whole file needs the store's template | No template | `tests/unit/test_github_store.py::TestAGitHubStore::test_a_store_without_a_template_takes_no_file` | 8.1 |
| connectors/github-store: A run from before a secret was set may still hold the earlier one | An unfinished run from before | `tests/unit/test_steps.py::TestPrune::test_a_run_from_before_the_secret_was_set_may_still_hold_the_earlier_one` | 9.7 |
| connectors/github-store: A run from before a secret was set may still hold the earlier one | A run from after | `tests/unit/test_steps.py::TestPrune::test_a_run_made_after_the_secret_was_set_holds_the_newest_and_stops_nothing` | 9.7 |
| connectors/openrouter: A key is made under its guardrail | A new key | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_new_key_is_made_and_put_under_its_guardrail` | 10.1 |
| connectors/openrouter: A key is made under its guardrail | Through rotate | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_rotate_writes_a_key_that_came_under_its_guardrail_and_prints_none` | 10.2 |
| connectors/openrouter: No key is made without its one guardrail | No guardrail | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_without_its_guardrail_no_key_is_made` | 10.1 |
| connectors/openrouter: No key is made without its one guardrail | Two of one name | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_two_guardrails_of_one_name_are_left_to_a_person` | 10.1 |
| connectors/openrouter: A key that did not come under its guardrail is deleted again | Not assigned | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_that_did_not_come_under_its_guardrail_is_deleted_again` | 10.1 |
| connectors/openrouter: A key that did not come under its guardrail is deleted again | The delete fails too | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_that_stays_without_a_guardrail_is_named_in_capitals` | 10.1 |
| connectors/openrouter: A key that did not come under its guardrail is deleted again | An answer without the key | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_made_key_the_answer_does_not_hold_is_named_for_a_person_to_delete` | 10.1 |
| connectors/openrouter: A key that did not come under its guardrail is deleted again | A refused make | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_refused_new_key_is_named_by_the_status_and_nothing_is_put_anywhere` | 10.1 |
| connectors/openrouter: A list is read page after page | A list with a total | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_list_with_a_total_asks_for_no_page_past_its_end` | 10.1 |
| connectors/openrouter: A list is read page after page | The keys | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_the_keys_are_listed_page_after_page_by_name_and_date_and_never_by_their_label` | 10.1 |
| connectors/openrouter: A key belongs to its base | Names of the workspace | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_of_another_repository_is_no_key_of_this_one` | 10.1 |
| connectors/openrouter: A key belongs to its base | The list of the workspace | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_the_list_says_that_a_key_of_another_repository_stands_in_it` | 10.2 |
| connectors/openrouter: A key is deleted by its hash | Deleted and not found | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_is_deleted_by_its_hash` | 10.1 |
| connectors/openrouter: A key is proven by its own budget | No budget | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_under_no_guardrail_fails_before_its_models_are_asked_for` | 10.1 |
| connectors/openrouter: A key is proven by its own budget | A budget of another layer, amount or interval | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_budget_of_another_layer_amount_or_time_is_not_its_guardrail_s` | 10.1 |
| connectors/openrouter: A key is proven by its own budget | A management key in a value file | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_management_key_in_a_value_file_fails` | 10.1 |
| connectors/openrouter: A key is proven by its own budget | A refused key | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_openrouter_refuses_is_named_by_the_status` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | The guardrail's models | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_is_proven_by_its_own_budget_and_by_the_models_it_may_call` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | Another model | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_that_may_call_another_model_fails` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | A missing model | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_that_may_not_call_a_model_of_its_guardrail_fails` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | Every model | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_key_that_may_call_every_model_names_three_and_counts_the_rest` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | No list | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_list_of_models_that_cannot_be_read_or_was_refused_proves_nothing` | 10.1 |
| connectors/openrouter: A key is proven by the models it may call | Through check | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_check_fails_the_key_of_a_file_that_is_under_no_guardrail` | 10.2 |
| connectors/openrouter: A refused management key is named as one to store anew | 401 and 403 | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_management_key_openrouter_refuses_is_named_as_one_to_store_anew` | 10.1 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | Make one, set one | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_missing_guardrail_is_made_and_one_that_is_there_is_set_whole` | 10.2 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | Anything but yes | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_anything_but_a_yes_sets_nothing` | 10.2 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | A refusal | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_guardrail_openrouter_does_not_take_stops_the_rest` | 10.2 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | One guardrail | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_table_with_one_guardrail_is_asked_for_this_one` | 10.2 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | A word | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_word_is_refused_before_the_keychain_is_read` | 10.2 |
| connectors/openrouter: guardrails sets the table's guardrails after one question | No key of OpenRouter | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_table_without_a_key_of_openrouter_has_nothing_to_set` | 10.2 |
| connectors/openrouter: guardrails sets each guardrail through the connection of its first key | Two guardrails through two connections | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_each_guardrail_is_set_through_the_connection_of_its_first_key` | 10.2 |
| connectors/openrouter: guardrails sets each guardrail through the connection of its first key | One guardrail, two connections | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_keys_under_one_guardrail_through_two_connections_are_refused` | 10.2 |
| connectors/openrouter: A guardrail is told and shown in a person's words | Told and sent | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_guardrail_is_told_and_sent_whole_with_a_budget_a_month` | 10.1 |
| connectors/openrouter: A guardrail is told and shown in a person's words | Held | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_a_guardrail_without_a_budget_or_a_model_is_shown_as_open` | 10.2 |
| connectors/openrouter: A guardrail is told and shown in a person's words | The table's guardrails | `tests/unit/test_openrouter.py::TestAKeyOfOpenRouter::test_the_guardrails_of_a_table_are_each_named_once_in_its_order` | 10.2 |
| connectors/openrouter: An OpenRouter key outside the table is tried by itself | Limit and label | `tests/unit/test_openrouter.py::TestTryingTheOpenRouterKey::test_it_asks_openrouter_about_the_key_itself_and_says_its_limit` | 10.1 |
| connectors/openrouter: An OpenRouter key outside the table is tried by itself | An end soon | `tests/unit/test_openrouter.py::TestTryingTheOpenRouterKey::test_a_key_that_ends_soon_is_named_as_one_to_renew` | 10.1 |
| connectors/openrouter: An OpenRouter key outside the table is tried by itself | Another warning | `tests/unit/test_openrouter.py::TestTryingTheOpenRouterKey::test_the_warning_is_the_one_the_try_is_made_with` | 10.1 |
| connectors/openrouter: An OpenRouter key outside the table is tried by itself | A management key | `tests/unit/test_openrouter.py::TestTryingTheOpenRouterKey::test_a_key_that_makes_and_deletes_keys_is_refused` | 10.1 |
| connectors/openrouter: An OpenRouter key outside the table is tried by itself | Any other answer | `tests/unit/test_openrouter.py::TestTryingTheOpenRouterKey::test_any_other_answer_than_200_refuses_it` | 10.1 |
| connectors/basic-providers: A key made by hand is tried with the call its holder signs in with | Tried and recorded | `tests/unit/test_steps.py::TestCheck::test_a_key_that_answers_is_recorded_under_its_name_and_the_day` | 9.3 |
| connectors/basic-providers: A key made by hand is tried with the call its holder signs in with | A line the try takes where a file fills it | `tests/unit/test_steps.py::TestCheck::test_a_line_the_try_takes_where_a_file_fills_it_is_handed_over` | 9.3 |
| connectors/basic-providers: A key made by hand is tried with the call its holder signs in with | A key over lines | `tests/unit/test_steps.py::TestCheck::test_a_key_that_spans_lines_is_tried_and_recorded_whole` | 9.3 |
| connectors/basic-providers: A key made by hand is tried with the call its holder signs in with | Refused | `tests/unit/test_steps.py::TestCheck::test_a_key_its_service_refuses_fails_and_is_not_recorded` | 9.3 |
| connectors/basic-providers: A shared key is one value in every file | Another token in one file | `tests/unit/test_steps.py::TestCheck::test_one_credential_is_one_value_in_every_file` | 9.3 |
| connectors/basic-providers: A shared key is one value in every file | Another base in one file | `tests/unit/test_steps.py::TestCheck::test_the_lines_a_key_is_tried_with_are_the_same_in_every_file` | 9.3 |
| connectors/basic-providers: A new key by hand is the next record | Renewed, then the earlier one again | `tests/unit/test_steps.py::TestCheck::test_a_new_key_in_the_files_is_the_next_record_and_an_earlier_one_again_is_refused` | 9.3 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Not due | `tests/unit/test_steps.py::TestRotate::test_a_key_under_ninety_days_in_the_files_is_not_due` | 9.4 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Due | `tests/unit/test_steps.py::TestRotate::test_a_key_ninety_days_in_the_files_is_named_with_where_the_next_is_made_and_every_line_it_goes_into` | 9.4 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Forced | `tests/unit/test_steps.py::TestRotate::test_force_names_a_key_that_is_not_due` | 9.4 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Never filled | `tests/unit/test_steps.py::TestRotate::test_a_line_that_was_never_filled_is_named_with_where_its_first_key_is_made` | 9.4 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Unknown to the ledger | `tests/unit/test_steps.py::TestRotate::test_a_key_the_ledger_does_not_know_is_sent_to_check` | 9.4 |
| connectors/basic-providers: rotate of a key made by hand names what a person does | Nothing written | `tests/unit/test_steps.py::TestRotate::test_it_makes_nothing_and_writes_nothing` | 9.4 |
| connectors/basic-providers: push of a key made by hand takes the ledger's word | Not recorded | `tests/unit/test_steps.py::TestPush::test_a_key_the_ledger_does_not_know_is_not_sent` | 9.5 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | One record | `tests/unit/test_steps.py::TestPrune::test_one_record_leaves_nothing_to_end` | 9.7 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | A yes | `tests/unit/test_steps.py::TestPrune::test_once_every_store_holds_the_newest_a_yes_forgets_the_earlier_one` | 9.7 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | A no | `tests/unit/test_steps.py::TestPrune::test_a_no_keeps_the_earlier_record_and_fails_nothing` | 9.7 |
| connectors/basic-providers: prune of a key made by hand asks whether the earlier one is ended | Ended by its successor | `tests/unit/test_steps.py::TestPrune::test_a_key_whose_successor_ended_it_is_forgotten_unasked` | 9.7 |
| connectors/basic-providers: A line not filled waits | A placeholder in one file | `tests/unit/test_steps.py::TestCheck::test_a_line_that_is_not_filled_waits_and_fails_nothing` | 9.3 |
| connectors/basic-providers: One key per file that holds a variable | Two holders | `tests/unit/test_basic_providers.py::test_the_helper_gives_one_key_per_file_that_holds_the_variable` | 7.1 |
| connectors/basic-providers: A secret is made here | A first secret | `tests/unit/test_basic_providers.py::test_rotate_makes_a_secret_into_every_target_and_the_ledger_and_prints_none` | 9.4 |
| connectors/basic-providers: A secret is made here | A known secret under the maximum age | `tests/unit/test_basic_providers.py::test_a_secret_under_the_maximum_age_is_not_made_again_without_force` | 9.4 |
| connectors/basic-providers: A secret made here is held to its length | Long and short | `tests/unit/test_basic_providers.py::test_check_holds_a_secret_made_here_to_its_least_length` | 9.3 |
| connectors/basic-providers: A provider says itself that nothing lists its keys | Listed and not | `tests/unit/test_commands.py::TestWhatARepositoryPlugsIn::test_a_provider_says_itself_that_no_call_lists_its_keys` | 9.3 |
| testing/unit-tests: Every unit test carries the unit marker | The modules and the markers | `tests/unit/test_test_rules.py::test_every_unit_test_module_carries_the_unit_marker` | 1.1 |
| testing/unit-tests: No unit test mocks or patches the package | A search of the tests | `tests/unit/test_test_rules.py::test_no_unit_test_uses_unittest_mock_or_patches_the_package` | 1.1 |
| testing/unit-tests: No unit test mocks or patches the package | A planted patch | `tests/unit/test_test_rules.py::test_a_planted_patch_of_the_package_is_found` | 1.1 |
| testing/unit-tests: Every test of the key tool is ported under its name | The port list | `tests/unit/test_test_rules.py::test_every_test_of_the_key_tool_is_ported_under_its_name` | 11.2 |
| testing/unit-tests: No value is committed | The secret scan | `uv run pre-commit run detect-secrets --all-files` exits 0 | 12.2 |

## Workflow follow-up

- The parent session runs the critic and writes `review.md`; apply starts on `VERDICT: APPROVE` only.
- Change 02 ports `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` with table discovery.
- Archive `01-core-port` from `main` after pull request D, the last, is merged (`/openspec-archive-change
  01-core-port`).
- Hand-overs to the plans that build on 01 (their own revisions, not this change): 02's loader builds the table in
  the order of design.md Decision 15 with `GitHubCli(run, root)`, `GitHubStore(cli, template, flag, name,
  production)`, `KeyringKeychain(backend)`, `OpenRouterTry(ask, warning_days)` and `ByHand(…, tries=…)`, and its
  loader test holds each copy equal to the Config's; 12's guide shows the eight names of Decision 17 and
  `soon(expires, warning_days)`.
