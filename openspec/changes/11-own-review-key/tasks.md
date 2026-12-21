# Tasks

Every task needs 00, 01 and 02 on `main`. 02's `core/lint` requirement "lint reads the working tree it runs in" (scenario
"lint in a worktree reads the worktree's table") is what lets `make lint` and `test_the_repository_passes_its_own_lint`
read a worktree's own table (design.md D7). An agent runs only `keyrotator lint`, `targets` and `envs`, which read
no value file; every other command is the owner's, in the main checkout, and appears only in a 🖐 task. The pull
request opens with `Closes MAX-14`. The gate of every task: `make lint && uv run pytest tests/unit -q && make specs`,
and `uv run pre-commit run --all-files` where a workflow changes. Every test of `tests/unit/test_own_keys.py` carries
the marker `unit`, parses the table from
`REPO / "keyrotator.toml"` with `REPO = Path(__file__).resolve().parents[2]`, never through discovery, and runs
keyrotator, `git` and `make` as design.md D9 says (TESTING §1, harness tests): `lint` as the console script, `targets`
through `cli.main` with 02's `seams` fixture, whose `table.Seams` has its four required fields (`runner`, `ask`,
`keychain`, `clock`); none reads a value
file or the ledger, and none patches the package.

Order: 1.1 answers OQ-5. 2.2 needs its names, and 2.3, 3.1, 3.2 and 5.1 need 2.2's table, so all five are
**Blocked**. 2.1 and 3.3 need no answer and may land before 2.2; the pull request carries every task but the 🖐 ones.

## 1. The owner's answer to OQ-5

- [ ] 1.1 🖐 Finish OQ-5 (design.md D4; the owner decided on 2026-12-19 for a workspace of keyrotator's own): make
      the OpenRouter workspace for keyrotator's review key, not the live suite's sandbox; make a management key scoped
      to that workspace, read/write, with an end date (VENDOR-FACTS §6); store it in the login keychain under a service
      of your choosing and the account `openrouter`, with keyring's own command or `security add-generic-password -U -s
      <service> -a openrouter -w`, which asks for it, as 01's answer to OQ-2 says; confirm the budget of 50 USD a month
      (design.md D3). Name the workspace and the service in the pull request or to the implementer: both go into the
      public `keyrotator.toml`. Verify: the implementer has both names; nothing else is passed on.

## 2. The table

- [ ] 2.1 Reword the comment on line 9 of `.pr_agent.toml` (design.md D3, the comment trap) so that it holds no
      `openrouter/` followed by a placeholder: "The models of res-microservices' .pr_agent.toml, through OpenRouter,
      whose prefix PR Agent puts before each model id: Haiku 5.5 costs about what GLM 5.3 did and has a million tokens
      of context; Sonnet 5.5 only answers a request Haiku failed.", wrapped at 120 columns as the file is. No setting
      changes. Verify: `grep -n 'openrouter/' .pr_agent.toml` prints exactly the `model` and `fallback_models` lines;
      `uv run pytest tests/unit/test_review_workflow.py -q` passes.
- [ ] 2.2 **Blocked:** OQ-5, until 1.1 names the workspace and the keychain service. Add `keyrotator.toml` as design.md
      D1 lays it out, with those two names and `[settings] name = "keyrotator"`, in the field names of 02's
      `core/table` as merged. Add `tests/unit/test_own_keys.py` (design.md D9), parsing the table with `table.parse`
      and building no `Config` itself, with
      `test_one_key_holds_the_review_key_under_a_guardrail_with_a_budget` (`settings.name` is `keyrotator`; exactly
      one key targets `OPENROUTER_KEY` of `.env.github.pr-review`, provider `openrouter`, base `keyrotator-review`,
      guardrail named `keyrotator-review`, `monthly_usd` above 0, at least one model),
      `test_the_connection_is_a_keychain_item` (a workspace, a service, the account `openrouter`, no file),
      `test_the_places_are_the_two_github_stores` (exactly `github-pr-review` with the GitHub environment `pr-review`
      and `github-repository` with a GitHub store that names nothing, the repository's variables),
      `test_the_repository_passes_its_own_lint` (the console script `keyrotator lint` with `cwd` `REPO`: stdout ends
      with `lint: done.`, exit 0) and `test_targets_lists_the_review_key_with_its_store` (`cli.main(["targets",
      "openrouter"], seams=seams)` with 02's `seams` fixture, `KEYROTATOR_ROOT` set to `REPO` and `KEYROTATOR_CONFIG`
      removed by `monkeypatch`: returns 0, stdout read with `capsys` holds exactly one line, naming `openrouter`,
      `OPENROUTER_KEY`, `.env.github.pr-review` and `GitHub environment pr-review`, and the fake recorded no process).
      Verify: `uv run pytest tests/unit/test_own_keys.py -q` passes.
- [ ] 2.3 **Blocked:** OQ-5, through 2.2 (it copies 2.2's table). Add to `tests/unit/test_own_keys.py` (design.md D3,
      D9) a fixture that copies `keyrotator.toml`, `env.examples/`, `.github/workflows/`, `.pr_agent.toml`, the
      `Makefile` and `.gitignore` under `tmp_path` and runs `git init -q` there with `git_env`'s isolated configuration;
      `test_lint_passes_on_an_unmodified_copy` (stdout ends with `lint: done.`, exit 0);
      `test_a_model_pr_agent_calls_that_the_guardrail_lacks_fails_lint` (appends `[example]` and
      `model = "openrouter/example/model-z"` to the copied `.pr_agent.toml`) and `test_a_model_no_review_calls_fails_lint`
      (puts `"example/model-y"` first in the copied guardrail's `models`): each runs `keyrotator lint` with `cwd` the
      copy and asserts exactly one finding line, which names the model, a line beginning `lint: 1 failed`, and exit 1; and
      `test_the_guardrail_names_exactly_the_models_the_two_files_call`, which reads `jobs.review.env.REVIEW_MODEL` of
      `review.yml` with `yaml.safe_load` and keeps its quoted strings that match `<provider>/<model>` in full
      (`[A-Za-z0-9._-]+/[A-Za-z0-9._:-]+`, so `'/review-complex'` with its leading `/` is none), asserts there are
      exactly two, reads `config.model` and `config.fallback_models` of `.pr_agent.toml` with `tomllib`, asserts each
      begins with `openrouter/` and removes it, and asserts the union equals the guardrail's `models` as a set, naming
      each model on one side only.
      Verify: `uv run pytest tests/unit/test_own_keys.py -q` passes.

## 3. The targets, the gate and the check

- [ ] 3.1 **Blocked:** OQ-5, through 2.2 (`make lint` reads 2.2's table). Add to the `Makefile` the targets of design.md
      D6 with a comment block naming each in one line (after post-dualezustellung-sdk's), every one in `.PHONY`; `lint`
      runs `$(KEYROTATOR) lint` after the three commands 00 gives it (`ruff check .`, `ruff format --check .`, mypy)
      with no variable assignment, and `format` does not. Add to
      `tests/unit/test_own_keys.py`, each reading `make -n` output with runs of spaces collapsed and trailing spaces
      dropped: `test_a_key_target_runs_its_command`, parametrized over the eleven `keys-*` rows of design.md D6's table
      (the command and the exact line it prints, `keys-guardrails` and `keys-lint` with `keys=openrouter force=1`
      printing no word and no flag); `test_the_store_targets_run_update_and_check` over the five `update-envs`,
      `check-envs` and `github-env-*` rows; and `test_make_lint_ends_with_the_table_lint`, whose last line of
      `make -n lint` is exactly `uv run --python 3.13 keyrotator lint`.
      Verify: `uv run pytest tests/unit/test_own_keys.py -q`; `make lint` passes in the worktree.
- [ ] 3.2 **Blocked:** OQ-5, through 2.2 (the job fails CI without the table). Add the job `key-table`, named
      `Key Table`, to `.github/workflows/ci.yml` as design.md D8 says, and rewrite the header comment for eight required
      checks. In `tests/unit/test_ci_workflows.py`: `REQUIRED_CHECKS` gains `Key Table` after `Dependency Audit`,
      `ALWAYS_RUN_JOBS` gains `key-table`, the comment above them says eight, `ci_run` lists `Key Table=success`, and
      `test_the_key_table_job_runs_the_lint_and_reads_no_secret` pins its command, no `needs`, no `if`, no
      `environment`, no `secrets.`. `docs/WORKFLOW.md` step 8 names the eight checks. Verify:
      `uv run pytest tests/unit/test_ci_workflows.py -q`; `uv run pre-commit run --all-files` (actionlint and zizmor
      clean).
- [ ] 3.3 Add an `AGENTS.md` section "Keys", adapted from post-dualezustellung-sdk's: the table and its places, the
      review key and its guardrail in keyrotator's own OpenRouter workspace (a model or the budget changes in the pull
      request that changes the workflow; `Key Table` fails until they agree), the management key in the login keychain
      and where it is made, the targets, which commands an agent may run (`lint`, `targets`, `envs`) and which are the
      owner's, why the targets run on an up-to-date `main` in the main checkout while `lint` checks its own working tree
      (design.md D5, D7), the first-time steps of design.md D10 and that MAX-4's key is deleted by hand. "Code
      Structure" names `keyrotator.toml`; "Development Environment" names the targets; "Rules for every session" says a
      new secret a job reads is a template line and a key or a tried line of the table. No workspace, keychain item or
      value of a consumer is named. `docs/TESTING.md` stays as it is: its §1 line on harness tests of the repository's
      own configuration landed with this change's planning pull request (design.md D9). Verify:
      `grep -n '^## Keys' AGENTS.md`, `grep -n 'keys-lint' AGENTS.md` and `grep -n 'Key Table' AGENTS.md` each print a
      line, none of which AGENTS.md holds today.

## 4. After the merge

- [ ] 4.1 🖐 Add `Key Table` to the required status checks of the `main` ruleset once the merge's CI run produced it.
      Verify: `gh api repos/maxhoheiser/keyrotator/rules/branches/main --jq '.[] | select(.type ==
      "required_status_checks") | .parameters.required_status_checks[].context'` lists the eight checks, `Key Table`
      among them (design.md, Vendor calls).
- [ ] 4.2 🖐 In the main checkout on an up-to-date `main`: `make keys-align` where `.env.github.pr-review` is missing,
      `make keys-guardrails`, `make keys-rotate keys=openrouter force=1`, `make keys-check keys=openrouter`, `make
      keys-push keys=openrouter`, `make keys-verify keys=openrouter`. Verify: each ends with its line saying done.
- [ ] 4.3 🖐 Delete MAX-4's hand-made key at OpenRouter once 4.2's `verify` passed (design.md D10: `prune` ends only a
      key the ledger records, and that key never was in it); then close MAX-4. Verify: OpenRouter no longer lists it.
- [ ] 4.4 🖐 The next `/review` on a pull request posts its summary. Verify: the summary comment appears, proving the
      reviews use the new key.

## 5. Documentation

- [ ] 5.1 **Blocked:** OQ-5, through 2.2 (it points to 2.2's table). `docs/ARCHITECTURE.md` §11: keyrotator's own table
      as the first one run from TOML (one row); §12: OQ-5 answered on 2026-12-19, a workspace of keyrotator's own,
      named in `keyrotator.toml`. `CHANGELOG.md` `## Unreleased` / `### Added`: "This repository keeps its own review
      key with its own `keyrotator.toml`, and CI runs `keyrotator lint` as the check `Key Table`".
      Verify: `uv run pytest tests/unit/test_release_docs.py -q`; `grep -n 'OQ-5' docs/ARCHITECTURE.md` shows the note.
- [ ] 5.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| delivery/own-keys: The repository passes its own lint | The working tree passes | `tests/unit/test_own_keys.py::test_the_repository_passes_its_own_lint` (also CI's `Key Table`) | 2.2 |
| delivery/own-keys: The table has the two GitHub places | The places are the two GitHub stores | `tests/unit/test_own_keys.py::test_the_places_are_the_two_github_stores` | 2.2 |
| delivery/own-keys: The review key is made under the repository's own guardrail | One key, one guardrail with a budget | `tests/unit/test_own_keys.py::test_one_key_holds_the_review_key_under_a_guardrail_with_a_budget` | 2.2 |
| delivery/own-keys: The review key is made under the repository's own guardrail | The key is listed with its store | `tests/unit/test_own_keys.py::test_targets_lists_the_review_key_with_its_store` | 2.2 |
| delivery/own-keys: The guardrail names exactly the models the reviews call | A model PR Agent calls that the guardrail lacks fails the lint | `tests/unit/test_own_keys.py::test_a_model_pr_agent_calls_that_the_guardrail_lacks_fails_lint` | 2.3 |
| delivery/own-keys: The guardrail names exactly the models the reviews call | The guardrail follows both callers' settings | `tests/unit/test_own_keys.py::test_the_guardrail_names_exactly_the_models_the_two_files_call` | 2.3 |
| delivery/own-keys: The guardrail names exactly the models the reviews call | A model no review calls fails the lint | `tests/unit/test_own_keys.py::test_a_model_no_review_calls_fails_lint` | 2.3 |
| delivery/own-keys: The management key is a keychain item | The connection names a keychain item | `tests/unit/test_own_keys.py::test_the_connection_is_a_keychain_item` | 2.2 |
| delivery/own-keys: The key targets run the package's command | A rotation by force | `tests/unit/test_own_keys.py::test_a_key_target_runs_its_command` (row `keys-rotate`) | 3.1 |
| delivery/own-keys: The key targets run the package's command | Every key by default | `tests/unit/test_own_keys.py::test_a_key_target_runs_its_command` (row `keys-check`) | 3.1 |
| delivery/own-keys: The key targets run the package's command | The lint target takes no word | `tests/unit/test_own_keys.py::test_a_key_target_runs_its_command` (row `keys-lint`) | 3.1 |
| delivery/own-keys: The store targets run update and check | One store from its file | `tests/unit/test_own_keys.py::test_the_store_targets_run_update_and_check` (row `github-env-pr-review`) | 3.1 |
| delivery/own-keys: The store targets run update and check | Every credential once | `tests/unit/test_own_keys.py::test_the_store_targets_run_update_and_check` (row `check-envs`) | 3.1 |
| delivery/own-keys: The local gate runs the lint on its own working tree | The local gate runs the lint | `tests/unit/test_own_keys.py::test_make_lint_ends_with_the_table_lint` | 3.1 |
| delivery/own-keys: CI runs the lint on every change | A docs-only pull request still runs the lint | `tests/unit/test_ci_workflows.py::test_the_key_table_job_runs_the_lint_and_reads_no_secret`; `tests/unit/test_ci_workflows.py::test_the_other_required_jobs_always_run` | 3.2 |
| delivery/own-keys: The main ruleset requires the lint | The ruleset requires the check | `gh api repos/maxhoheiser/keyrotator/rules/branches/main --jq '.[] \| select(.type == "required_status_checks") \| .parameters.required_status_checks[].context'` lists `Key Table` | 4.1 |
