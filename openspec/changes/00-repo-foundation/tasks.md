# Tasks

Every task is one commit (`<Prefix>: <summary>`, at most 72 characters) that passes
`make lint && uv run pytest tests/unit -q && make specs`; a task that touches `.pre-commit-config.yaml` or a workflow
also passes `uv run pre-commit run --all-files`. Tests follow docs/TESTING.md: under `tests/unit`, credential-free,
reading tracked files and running `git`, `bash` on a tracked script or hook (with a stand-in the test writes first on
`PATH` where the script calls a tool) or `ruff` on a source the test writes (§1, harness tests, as tasks 1.1, 1.2 and
3.2 state it with the tests that first need it), never a value file, the ledger, the keychain, a GitHub store or a
provider's API, and no network. A scratch file a Verify line needs is written under a folder the checkout ignores
(`.pr-review/`) and removed afterwards; a key it needs is generated there at run time, never committed. One pull
request, its first line `Closes MAX-18`; nothing here releases (no `Feature:` or `Fix:` title). `CHANGELOG.md` gains
no line (no consumer sees a change) and `docs/ARCHITECTURE.md` no section or §13 entry (no section governs repository
tooling, design.md Context and Decision 8); the pull request says both. The change blocks 01, 03, 08 and 11 on the
board (Linear: MAX-18 blocks MAX-5, MAX-7, MAX-13 and MAX-14). The hand-back names 8.3 and 8.4 as the owner's, and
the plan updates of the Workflow follow-up as open, each of the six plans by its id (design.md, Effects on later
changes).

## 1. Pin what the scaffolding already does

- [x] 1.1 Test: add `tests/unit/test_repo_rules.py`, the harness test of the session settings, the dmux merge hook,
      `.gitignore` and the pull-request template, and count the three files it reads as code (design.md Decision 1):
      `test_the_session_settings_deny_merges_and_value_files_and_drop_attribution` (`.claude/settings.json` read with
      `json`: the deny list holds `Bash(gh pr merge *)`, `Bash(gh api */merge*)`, `Bash(gh api *mergePullRequest*)`,
      `Bash(gh api *enablePullRequestAutoMerge*)`, `Bash(git merge *)`, `Bash(rm -rf *)`, `Read(.env)` and
      `Read(.env.*)`; `attribution.commit` and `attribution.pr` are empty text), `test_the_dmux_merge_hook_refuses`
      (`bash .dmux-hooks/pre_merge` exits 1 and its standard error holds `Nothing reaches main except through a PR`),
      `test_value_files_the_ledger_and_key_files_are_ignored` (copies the checkout's `.gitignore` into a repository it
      creates with `git init` under `tmp_path` and runs `git check-ignore -q <path>` there with `HOME` and
      `XDG_CONFIG_HOME` set to `tmp_path`, `GIT_CONFIG_GLOBAL` to `os.devnull` and `GIT_CONFIG_NOSYSTEM=1`, so no
      global, system or `info/exclude` ignore counts and no tracked file answers for itself; it exits 0 for `.env`,
      `.env.test`, `.env.github.ci`, `.env.keys.json`, `keyrotator.local.toml`, `client.pem`, `client.key`,
      `bundle.p12` and `bundle.pfx`, none of which exists, and 1 for `env.examples/env.example.github.pr-review`) and
      `test_the_pull_request_template_starts_with_the_linear_line` (first line `Closes MAX-<n>`; the `## ` headings are
      `Milestone & Change`, `Why`, `What`, `Changes`, `Testing` in that order). In `scripts/ci/classify-changes.sh`,
      `is_docs` opens with the arm `.claude/hooks/* | .claude/settings.json | .dmux-hooks/*) return 1`, ahead of the
      `.claude/*` and `.dmux*` arms, the docs arm drops `.github/pull_request_template.md`, and the comment above it
      names the three files and `test_repo_rules.py`. In `tests/unit/test_classify_changes.py`,
      `.github/pull_request_template.md` moves from `DOCS_PATHS` to `CODE_PATHS`, which also gains
      `.claude/settings.json` and `.dmux-hooks/pre_merge`; `.dmux.defaults.json` stays in `DOCS_PATHS`. `ci.yml`'s
      header comment lists the docs paths as `.claude/` except the hooks and `settings.json` and `.dmux*` except
      `.dmux-hooks/`, with no pull-request template; `AGENTS.md` "Writing Tests" item 5 adds that
      `.claude/settings.json`, `.dmux-hooks/` and the pull-request template are code because `test_repo_rules.py` reads
      them. `AGENTS.md` "Code Structure" names the harness modules under `tests/unit/`, `test_repo_rules.py` among
      them. `docs/TESTING.md` §1's harness line names `test_commit_gate.py`, `test_classify_changes.py` and
      `test_repo_rules.py` beside `test_ci_workflows.py` and `test_own_keys.py`, and lets a harness test run `bash` on a
      tracked script or hook beside `git`, `make -n` and keyrotator's `lint` and `targets` (design.md Decision 1).
      Verify: `uv run pytest tests/unit/test_repo_rules.py tests/unit/test_classify_changes.py
      tests/unit/test_ci_workflows.py -q` passes; removing `Read(.env.*)` from the settings fails the first test,
      removing the `*.pem` line of `.gitignore` fails the third, and removing the new `is_docs` arm fails
      `test_a_code_path_alone_runs_everything[.claude/settings.json]` (each reverted); `grep -n test_repo_rules
      AGENTS.md docs/TESTING.md` finds a line in each.
- [x] 1.2 Test: add `test_the_git_secrets_patterns_are_registered_once` to `tests/unit/test_repo_rules.py` (spec "The
      git-secrets patterns are registered once"): in a repository it creates with `git init` under `tmp_path`, with the
      isolated git environment of 1.1, it writes a stand-in `git-secrets` into a `bin/` folder under `tmp_path` (after
      the stand-in `gh` of `test_ci_workflows.py`) that appends each call to a file and implements `--add -- <pattern>`
      as `git config --add secrets.patterns <pattern>`, puts that folder first on `PATH`, and runs
      `bash <checkout>/scripts/setup_git_secrets.sh` twice from the repository, each exiting 0. Then
      `git config --local --get-all secrets.patterns` lists three lines, three distinct, and the stand-in was called
      exactly three times. `docs/TESTING.md` §1's harness line adds that the test may first put a stand-in it writes on
      `PATH` where the script calls a tool.
      Verify: `uv run pytest tests/unit/test_repo_rules.py -q -k git_secrets` passes; deleting `is_registered
      "$pattern" ||` from the script fails it (reverted); `grep -n stand-in docs/TESTING.md` finds §1's line.
- [x] 1.3 Test: add `test_the_pre_commit_job_runs_every_hook_and_checks_the_commits` to
      `tests/unit/test_ci_workflows.py`: the step `Run git-secrets` runs `git secrets --pre_commit_hook > /dev/null
      2>&1` inside `if !`; the step `Run the other pre-commit hooks` has `env` `{"SKIP": "git-secrets"}` and runs
      `uv run pre-commit run --all-files`; the step `Check the commit messages` has
      `if: github.event_name == 'pull_request'` and runs `cz check --rev-range`.
      Verify: `uv run pytest tests/unit/test_ci_workflows.py -q -k pre_commit_job` passes.

## 2. Hooks from the lock

- [x] 2.1 Chore: run the dev group's tools from the lock in their hooks and keep the commit message to commitizen
      (design.md Decision 6), first among the rule changes so every later commit's hooks run the versions `uv.lock`
      holds. `.pre-commit-config.yaml` gains `default_stages: [pre-commit]` as its first key; the remote repositories of
      ruff-pre-commit (with the stopgap's comment), mirrors-mypy, commitizen and detect-secrets leave it; the local
      hooks `ruff-check`, `ruff-format`, `mypy`, `commitizen` and `detect-secrets` of Decision 6 take their place, in
      that order at the head of the one `repo: local` block, ahead of git-secrets and zizmor; zizmor's entry becomes `uv
      run --frozen zizmor --offline --min-severity high --config zizmor.yml`. In `tests/unit/test_commit_gate.py`:
      `ZIZMOR_ENTRY` gains `--frozen`; `test_every_dev_tool_hook_runs_from_the_lock` (each of the six hooks has
      `language: system` and an entry that starts with `uv run --frozen` followed by `ruff`, `ruff`, `mypy`, `cz`,
      `detect-secrets-hook` and `zizmor`), `test_no_hook_declares_its_own_dependencies` (no hook has
      `additional_dependencies`), `test_the_mypy_hook_checks_what_make_lint_checks` (the paths after `mypy` in the
      hook's entry equal those of the `lint` recipe's mypy line) and `test_only_commitizen_reads_the_commit_message`
      (`default_stages` is `["pre-commit"]`, commitizen's `stages` is `["commit-msg"]`, every other hook sets no
      `stages` or `["pre-commit"]`). `AGENTS.md` "Quality" gains one bullet: these hooks run from `uv.lock`; a
      dependency, an extra or a type stub is added with `uv add` and never in `.pre-commit-config.yaml`.
      Verify: `uv run pre-commit run --all-files` passes; `uv run pre-commit run detect-secrets --all-files` exits 0; a
      message file holding `update stuff` under `.pr-review/` makes `uv run pre-commit run commitizen --hook-stage
      commit-msg --commit-msg-filename .pr-review/msg` exit 1, and one holding `Docs: x` exit 0; with the `Docs: x`
      file, `uv run pre-commit run --hook-stage commit-msg --commit-msg-filename .pr-review/msg` prints exactly one hook
      line, `commitizen check`, and exits 0, so no other hook, the manifest-staged ones included, reads a message;
      deleting `default_stages` fails `test_only_commitizen_reads_the_commit_message` (reverted); `uv run pytest
      tests/unit/test_commit_gate.py -q` passes; the message file is removed.

## 3. The ruff rule set

- [ ] 3.1 Refactor: fix the three findings of today's tests that the wider rule set raises and no ignore answers
      (design.md Decision 4): `check=False` on the `subprocess.run` calls of `tests/unit/test_ci_workflows.py`
      (`run_step`) and `tests/unit/test_classify_changes.py` that read the exit code themselves, and
      `next(iter(bump_map))` in `tests/unit/test_commit_gate.py`.
      Verify: `uv run ruff check . --select PLW1510,RUF015` prints `All checks passed!`; the gate passes.
- [ ] 3.2 Chore: widen the ruff rule set (design.md Decisions 2 to 4). In `pyproject.toml`: `select` the twenty
      prefixes of Decision 2; `ignore = ["D105", "D107", "PT018"]` with a comment above it giving the reasons; the four
      per-file ignores of Decision 4, each after its comment line. Add `tests/unit/test_code_rules.py` with
      `test_ruff_selects_the_families` (tomllib: `select` as a set equals the twenty, `ignore` equals the three,
      `line-length` 120, `target-version` `py313`), `test_every_per_file_ignore_carries_its_reason` (reads the raw text
      of `[tool.ruff.lint.per-file-ignores]` up to the next table: every entry line follows a `#` line),
      `test_a_planted_finding_fails_in_the_package` parametrized `S603`, `T201`, `BLE001`, `DTZ005`, `PGH004` (each runs
      `sys.executable -m ruff check --no-cache --output-format concise --stdin-filename keyrotator/_planted.py -` from
      the root on a short source written in the test and finds its code in the output; the source for `S603` is a
      function that calls `subprocess.run(["git", *args], check=True)` on its parameter `args`, since ruff reports no
      `S603` for a list of literals, and the one for `BLE001` catches `Exception` without re-raising it) and
      `test_the_tests_may_assert_and_start_processes_but_not_print` (the same with `tests/unit/_planted.py`: an
      `assert` and the same `subprocess.run(["git", *args], check=True)` raise none of `S101`, `S603`, `S607`; a
      `print` raises `T201`). `AGENTS.md` "Code Philosophy" gains one bullet: the families are checked by ruff, an
      exception is a per-file ignore with its reason or a `# noqa: <code>` with its reason above it. `AGENTS.md` "Code
      Structure" adds `test_code_rules.py` to the harness modules under `tests/unit/`; `docs/TESTING.md` §1's harness
      line names `test_code_rules.py` and lets a harness test run `ruff` on a source it writes (design.md Decision 1).
      Verify: `make lint` passes; `uv run pytest tests/unit/test_code_rules.py -q` passes; deleting the comment above
      the `scripts/**/*.py` entry fails `test_every_per_file_ignore_carries_its_reason`, and writing the planted list as
      `["git", "status"]` fails `test_a_planted_finding_fails_in_the_package[S603]` (each reverted); `grep -n
      test_code_rules AGENTS.md docs/TESTING.md` finds a line in each.

## 4. One formatter

- [ ] 4.1 Chore: format with ruff only and leave prose alone (design.md Decision 7). `[tool.ruff]` replaces
      `exclude = ["docs"]` by `extend-exclude = ["docs", "*.md"]`; `make lint` runs `ruff format --check .` between
      `ruff check .` and mypy; CI's `Ruff Lint` gains the step `Check formatting` running `uv run ruff format --check .`
      after `Run ruff`. Add to `tests/unit/test_code_rules.py` `test_ruff_is_the_only_formatter` (no hook id or entry of
      `.pre-commit-config.yaml` names black, `pyproject.toml` has no `[tool.black]` and no `black` requirement, `uv.lock`
      holds no package `black`) and `test_ruff_leaves_markdown_and_docs_alone` (`extend-exclude` holds `docs` and
      `*.md`, no `exclude` key); to `tests/unit/test_commit_gate.py`
      `test_lint_checks_the_rules_the_format_and_the_types` (the `lint` recipe runs `ruff check .`, `ruff format
      --check .` and `mypy keyrotator .claude/hooks/planner-guard.py` in that order, a later line allowed, as 11 appends
      one; `format` runs `ruff format .`, `ruff check --fix .` and the same mypy call); to
      `tests/unit/test_ci_workflows.py` `test_the_lint_and_type_jobs_run_the_gate_commands` (`Ruff Lint` runs
      `uv run ruff check .` and `uv run ruff format --check .`, `Mypy` runs
      `uv run mypy keyrotator .claude/hooks/planner-guard.py`, each after `uv sync --frozen --group dev`). `AGENTS.md`
      "Development Environment" and `README.md` "Develop" describe `make lint` as ruff check, ruff format check and
      mypy.
      Verify: `uv run ruff format --check .` exits 0 with every open change's planning documents in the tree; `make
      lint` passes; `uv run pytest tests/unit/test_code_rules.py tests/unit/test_commit_gate.py
      tests/unit/test_ci_workflows.py tests/unit/test_release_docs.py -q` passes.

## 5. Strict types

- [ ] 5.1 Chore: make mypy strict (design.md Decision 5): `[tool.mypy]` sets `strict = true` beside
      `disallow_any_explicit`, keeps `python_version`, `warn_unused_configs`, `no_implicit_optional`,
      `show_error_codes` and `pretty`, and drops the four flags strict's list holds. Add `test_mypy_is_strict` to
      `tests/unit/test_code_rules.py` (`strict` and `disallow_any_explicit` are true).
      Verify: `make lint` passes; `uv run pytest tests/unit/test_code_rules.py -q -k mypy` passes.

## 6. Hygiene hooks

- [ ] 6.1 Chore: add the nine hygiene hooks of pre-commit-hooks `v6.0.0` (design.md Decision 11): `check-json`,
      `check-case-conflict`, `check-executables-have-shebangs`, `check-shebang-scripts-are-executable`,
      `check-symlinks`, `destroyed-symlinks`, `check-vcs-permalinks`, `detect-private-key` and `mixed-line-ending` with
      `args: [--fix=lf]`; `EXPECTED_HOOKS` of `tests/unit/test_commit_gate.py` gains the nine, and
      `test_line_endings_are_rewritten_to_lf` asserts that `mixed-line-ending` has `args == ["--fix=lf"]`.
      Verify: `uv run pre-commit run --all-files` passes; `uv run pytest tests/unit/test_commit_gate.py -q` passes;
      under `.pr-review/`, a file written with `printf 'a\r\nb\r\n'`, every line CRLF, makes
      `uv run pre-commit run mixed-line-ending --files <file>` exit 1 and leaves it `a\nb\n` (`--fix=auto` would leave
      it as it was); a file whose line links a GitHub file under `blob/main/` with a `#L1` anchor, written with `printf`
      at run time, makes `uv run pre-commit run check-vcs-permalinks --files <file>` exit 1 naming the file and line; a
      key written by `openssl genpkey -algorithm ed25519 -out .pr-review/k.pem` makes `uv run pre-commit run
      detect-private-key --files .pr-review/k.pem` exit 1 printing `Private key found: .pr-review/k.pem` and nothing of
      the key; the three files are removed.

## 7. The coverage floor

- [ ] 7.1 CI: enforce a coverage floor of 90 percent (design.md Decision 8): `[tool.coverage.report]` gains
      `fail_under = 90`; `addopts` becomes `-ra -q`; CI's `Unit Tests` runs
      `uv run pytest tests/unit -v --cov=keyrotator --cov-report=term-missing`; `make test-cov` keeps its flags. Add
      `test_the_coverage_floor_is_set_once_and_never_measured_by_default` to `tests/unit/test_code_rules.py`
      (`fail_under` is 90, `[tool.coverage.run]` has `branch = true` and `source = ["keyrotator"]`, `addopts` holds no
      `--cov`, the `test-cov` recipe holds `--cov=keyrotator`) and `test_unit_tests_measure_coverage_against_the_floor`
      to `tests/unit/test_ci_workflows.py` (the run of `Unit Tests` is that command). `AGENTS.md` "Writing Tests" gains
      item 6: the floor, where it is measured, that it never falls, and that a pull request lowering `fail_under`
      changes this item in the same commit with the new number and its reason, the one place a lowering is recorded.
      Verify: `uv run pytest tests/unit -q` passes and prints no coverage table; `uv run pytest tests/unit -q
      --cov=keyrotator` exits 0 and prints a line starting `Required test coverage of 90` (coverage may write the floor
      as `90.0%`); `uv run pytest tests/unit/test_package.py -q` passes; `make test-cov` passes.

## 8. The audit and Dependabot

- [ ] 8.1 CI: add the job `Dependency Audit` of design.md Decision 9 to `ci.yml`, without `needs` or `if`, its
      `setup-uv` step pinning `version: "0.13.15"` under the comment of Decision 9; the header comment names seven
      required checks and adds `audit` to the jobs it says always run. In `tests/unit/test_ci_workflows.py`:
      `REQUIRED_CHECKS` gains `Dependency Audit` and `ALWAYS_RUN_JOBS` `audit`, the comment above them says seven; the
      stand-in CI run of `ci_run` lists `Dependency Audit=success` and its docstring counts six other jobs;
      `test_the_audit_runs_uv_audit_over_the_lock` (the job's `setup-uv` step has a `version` matching
      `^\d+\.\d+\.\d+$`, its last step runs `uv audit --frozen --preview-features audit`, no step passes a bare
      `--ignore`, the job names no environment). `docs/WORKFLOW.md`, Workflow 2 step 8, names the seven checks.
      Verify: `uv run pytest tests/unit/test_ci_workflows.py -q` passes; `uv run pre-commit run actionlint --all-files`
      and `uv run pre-commit run zizmor --all-files` pass; `uv audit --frozen --preview-features audit` exits 0 (it
      sends the public lock's package names and versions to OSV, nothing else). Then, with uv `0.13.15` (`uv --version`;
      where the local uv differs, `uvx uv@0.13.15` in its place), the one-time proof of the exit codes: in
      `.pr-review/audit-probe/`, a `pyproject.toml` with `name = "audit-probe"`, `version = "0.0.0"`, `requires-python =
      ">=3.13"` and the one dependency `requests==2.31.0`, affected by the advisory uv lists as `PYSEC-2026-1873` (alias
      CVE-2024-35195, fixed in 2.32.0); `uv lock --directory .pr-review/audit-probe`; `uv audit --frozen
      --preview-features audit --directory .pr-review/audit-probe` exits 1 and lists `PYSEC-2026-1873` (the CVE appears
      only in its advisory link, `https://nvd.nist.gov/vuln/detail/CVE-2024-35195`); the same command with
      `--service-url http://127.0.0.1:9/`, a closed loopback port, exits 2; the folder is removed. The pull request
      quotes both exit codes.
- [ ] 8.2 CI: add the `pre-commit` ecosystem to `.github/dependabot.yml` (design.md Decision 10: weekly on Monday,
      `cooldown.default-days: 14`, prefix `Chore`, one group `hooks` with the pattern `*`); its header comment says that
      security updates are a repository setting and skip the cooldown. Add
      `test_dependabot_updates_each_ecosystem_weekly_after_the_cooldown` to `tests/unit/test_ci_workflows.py` (exactly
      `uv`, `github-actions` and `pre-commit`, each `interval: weekly`, `day: monday`, `cooldown.default-days` 14,
      prefixes `Chore`, `CI`, `Chore`; `uv` groups the development dependencies, the other two every entry).
      `docs/VENDOR-FACTS.md` §7 gains the Dependabot, repository-settings and setup-uv facts of design.md "Vendor
      facts", each with its URL and the date read.
      Verify: `uv run pytest tests/unit/test_ci_workflows.py -q -k dependabot` passes; `grep -n
      "automated-security-fixes\|cooldown\|pre-commit\|setup-uv" docs/VENDOR-FACTS.md` finds each fact.
- [ ] 8.3 🖐 The owner enables Dependabot alerts and Dependabot security updates for the repository (Settings, Advanced
      Security).
      Verify: `gh api repos/maxhoheiser/keyrotator/automated-security-fixes --jq .enabled` prints `true`;
      `gh api -i repos/maxhoheiser/keyrotator/vulnerability-alerts` answers `204`.
- [ ] 8.4 🖐 After the merge's CI run on `main` has produced the check, the owner adds `Dependency Audit` to the
      required status checks of the `main` ruleset.
      Verify: `gh api repos/maxhoheiser/keyrotator/rules/branches/main --jq '.[] | select(.type ==
      "required_status_checks") | .parameters.required_status_checks[].context'` lists the seven checks.

## 9. The gate

- [ ] 9.1 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. Run
      `uv run pre-commit run --all-files` and `uv run pytest tests/unit -q --cov=keyrotator`; both green.
      Verify: the five commands exit 0.

## Workflow follow-up

- Archive the change once its pull request is merged (`/openspec-archive-change 00-repo-foundation`), without waiting
  for the plan updates below (owner's decision, 2026-12-19), so both capabilities are in `openspec/specs/` while they
  run.
- 🖐 Before each of 01, 02, 03, 08, 11 and 12 is applied, the owner runs `/openspec-update-change <id>` on it in a
  planner session and records its new review round (design.md, Effects on later changes; Linear records MAX-18
  blocking MAX-5, MAX-7, MAX-13 and MAX-14, and 02 and 12 wait for 01 and 11). The edits: `01-core-port`,
  `03-dotenv-value-files` and `08-neon-logfire-gemini` drop the edit of the mypy hook's `additional_dependencies`
  (01 task 6.1, 03 and 08 task 2.1) and every line of their proposal.md and design.md that plans it (08 keeps
  `types-boto3[s3]` in the dev group); `01-core-port` also gives task 3.1 the per-file ignore of `keyrotator/safety.py`
  (`T201`, `S603`, `S310`) with each reason in the comment above, ports the key tool's two `# noqa: BLE001` lines with
  their reason above each, gives `datetime.fromtimestamp` at the key tool's line 2680 a time zone (`DTZ006`), collapses
  the nested `if` of the key tool's one `SIM102`, fixes its ported tests' `RUF043` (three), `C406` and `SIM300`, and
  its task 1.1 marks `test_repo_rules.py` and `test_code_rules.py` with the other modules; `02-toml-table-and-cli`
  adds `types-PyYAML` to the dev group and edits no hook; `11-own-review-key` counts eight required checks in its
  proposal.md, design.md's Context row (seven names after this change, not six) and D8, task 3.2 and task 4.1;
  `12-release-0-1-0` adds a MODIFIED delta of
  `delivery/ci-cd` "A docs-only change skips the build and the unit tests", the requirement whole with `docs/` but
  `docs/ADOPTING.md` in its docs list, and a scenario (a pull request that changes only `docs/ADOPTING.md` makes the
  classifier write `code=true`) mapped to the `test_classify_changes.py` case of its task 1.1, and lists
  `delivery/ci-cd` under Modified Capabilities. The hand-back of this change names each plan as open until it is
  updated.
  Verify: `grep -n additional_dependencies openspec/changes/0[138]-*/proposal.md openspec/changes/0[138]-*/design.md
  openspec/changes/0[138]-*/tasks.md` shows no line that plans an edit of the hook's list; `grep -n "safety.py" -A 2
  openspec/changes/01-*/tasks.md` shows `T201`, `S603` and `S310`; `grep -n types-PyYAML openspec/changes/02-*/tasks.md`
  finds a line; `grep -n -i eight openspec/changes/11-*/proposal.md openspec/changes/11-*/design.md
  openspec/changes/11-*/tasks.md` finds a line in each; `grep -n ADOPTING
  openspec/changes/12-*/specs/delivery/ci-cd/spec.md` finds the requirement and its scenario; `make specs` passes for
  all six.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| delivery/repo-conventions: Commit messages follow the prefix scheme | A free-form message is rejected | `tests/unit/test_commit_gate.py::test_the_commit_scheme_takes_the_breaking_marker_only_after_a_releasable_prefix` | existing |
| delivery/repo-conventions: Commit messages follow the prefix scheme | The breaking marker on a housekeeping prefix | `tests/unit/test_commit_gate.py::test_the_commit_scheme_takes_the_breaking_marker_only_after_a_releasable_prefix` | existing |
| delivery/repo-conventions: Every session is denied merges, recursive deletes and value files | The settings as committed | `tests/unit/test_repo_rules.py::test_the_session_settings_deny_merges_and_value_files_and_drop_attribution` | 1.1 |
| delivery/repo-conventions: A local merge is refused | Merge from the dmux menu | `tests/unit/test_repo_rules.py::test_the_dmux_merge_hook_refuses` | 1.1 |
| delivery/repo-conventions: The planner edits only openspec and runs only planning commands | The planner edits code | `tests/unit/test_planner_guard.py::TestEdit::test_outside_denied` | existing |
| delivery/repo-conventions: The planner edits only openspec and runs only planning commands | A chained command | `tests/unit/test_planner_guard.py::TestBash::test_denied` | existing |
| delivery/repo-conventions: The planner guard denies value files, unknown tools and malformed input | A value file | `tests/unit/test_planner_guard.py::test_environment_files_denied` and `::test_environment_file_patterns_denied` | existing |
| delivery/repo-conventions: The planner guard denies value files, unknown tools and malformed input | An unknown tool or a broken payload | `tests/unit/test_planner_guard.py::test_unknown_tools_denied` and `::test_malformed_input_denied` | existing |
| delivery/repo-conventions: Value files, the ledger and key files stay out of git | A value file and a template | `tests/unit/test_repo_rules.py::test_value_files_the_ledger_and_key_files_are_ignored` | 1.1 |
| delivery/repo-conventions: The git-secrets patterns are registered once | Running the setup twice | `tests/unit/test_repo_rules.py::test_the_git_secrets_patterns_are_registered_once` | 1.2 |
| delivery/repo-conventions: detect-secrets runs against the baseline | The baseline covers the tree | `uv run pre-commit run detect-secrets --all-files` exits 0 | 2.1 |
| delivery/repo-conventions: The commit gate carries exactly its hooks | A hook is dropped or added | `tests/unit/test_commit_gate.py::test_the_gate_carries_exactly_its_hooks` | 6.1 |
| delivery/repo-conventions: The commit gate carries exactly its hooks | A hook that names no stage | `tests/unit/test_commit_gate.py::test_only_commitizen_reads_the_commit_message`; `uv run pre-commit run --hook-stage commit-msg --commit-msg-filename .pr-review/msg` prints only `commitizen check` | 2.1 |
| delivery/repo-conventions: The hygiene hooks reject broken files | A line ending in CRLF | `tests/unit/test_commit_gate.py::test_line_endings_are_rewritten_to_lf`; `uv run pre-commit run mixed-line-ending --files <scratch all-CRLF file>` exits 1 and leaves it LF | 6.1 |
| delivery/repo-conventions: The hygiene hooks reject broken files | A line link to a branch | `uv run pre-commit run check-vcs-permalinks --files <scratch file>` exits 1 naming the file and line | 6.1 |
| delivery/repo-conventions: The hygiene hooks reject broken files | A private key block | `uv run pre-commit run detect-private-key --files .pr-review/k.pem` exits 1 printing only `Private key found: .pr-review/k.pem` | 6.1 |
| delivery/repo-conventions: Every tool the dev group pins runs from the lock in its hook | A new version of ruff in the lock | `tests/unit/test_commit_gate.py::test_every_dev_tool_hook_runs_from_the_lock` | 2.1 |
| delivery/repo-conventions: Every tool the dev group pins runs from the lock in its hook | A runtime dependency is added | `tests/unit/test_commit_gate.py::test_no_hook_declares_its_own_dependencies` and `::test_the_mypy_hook_checks_what_make_lint_checks` | 2.1 |
| delivery/repo-conventions: make prepare installs the hooks | The recipe of prepare | `tests/unit/test_commit_gate.py::test_prepare_installs_both_stages_and_builds_every_hook_environment` | existing |
| delivery/repo-conventions: The make targets the documents name exist | A target the documents name is missing | `tests/unit/test_commit_gate.py::test_every_target_the_documents_name_exists` | existing |
| delivery/repo-conventions: make lint checks the rules, the format and the types | An unformatted module | `tests/unit/test_commit_gate.py::test_lint_checks_the_rules_the_format_and_the_types` | 4.1 |
| delivery/repo-conventions: Ruff checks the families a key-handling package needs | A process started in the package | `tests/unit/test_code_rules.py::test_a_planted_finding_fails_in_the_package[S603]` | 3.2 |
| delivery/repo-conventions: Ruff checks the families a key-handling package needs | A print in the package | `tests/unit/test_code_rules.py::test_a_planted_finding_fails_in_the_package[T201]` | 3.2 |
| delivery/repo-conventions: Ruff checks the families a key-handling package needs | A blind except, a naive time or a blanket suppression | `tests/unit/test_code_rules.py::test_a_planted_finding_fails_in_the_package[BLE001]`, `[DTZ005]` and `[PGH004]` | 3.2 |
| delivery/repo-conventions: An exception to a rule is a per-file ignore with its reason | An entry without its reason | `tests/unit/test_code_rules.py::test_every_per_file_ignore_carries_its_reason` | 3.2 |
| delivery/repo-conventions: An exception to a rule is a per-file ignore with its reason | A test asserts and starts git | `tests/unit/test_code_rules.py::test_the_tests_may_assert_and_start_processes_but_not_print` | 3.2 |
| delivery/repo-conventions: mypy is strict | The configuration | `tests/unit/test_code_rules.py::test_mypy_is_strict` | 5.1 |
| delivery/repo-conventions: Ruff is the only formatter and leaves prose alone | A planning document with a Python block | `tests/unit/test_code_rules.py::test_ruff_leaves_markdown_and_docs_alone`; `uv run ruff format --check .` exits 0 | 4.1 |
| delivery/repo-conventions: Ruff is the only formatter and leaves prose alone | A second formatter | `tests/unit/test_code_rules.py::test_ruff_is_the_only_formatter` | 4.1 |
| delivery/repo-conventions: make specs is strict and keeps each review tied to its plan | A warning | `tests/unit/test_validate_specs.py::TestTheCommand::test_a_warning_exits_one` and `::TestTheVerdict::test_a_requirement_over_500_characters_fails` | existing |
| delivery/repo-conventions: make specs is strict and keeps each review tied to its plan | An edit after the review | `tests/unit/test_validate_specs.py::TestTheReviewRecord::test_any_edit_to_the_plan_after_the_review_fails` | existing |
| delivery/repo-conventions: make specs is strict and keeps each review tied to its plan | A ticked task | `tests/unit/test_validate_specs.py::TestTheReviewRecord::test_ticking_a_task_keeps_the_review` | existing |
| delivery/repo-conventions: Breaking changes are listed in CHANGELOG.md | The changelog as committed | `tests/unit/test_release_docs.py::test_unreleased_comes_first_with_every_group` and `::test_every_other_heading_is_a_dated_tag` | existing |
| delivery/repo-conventions: The review poster refuses attribution | A summary that names a model | `tests/unit/test_post_review.py::test_attribution_refuses_to_post` | existing |
| delivery/repo-conventions: A pull request starts with its Linear issue | The template as committed | `tests/unit/test_repo_rules.py::test_the_pull_request_template_starts_with_the_linear_line` | 1.1 |
| delivery/ci-cd: CI's jobs are the required checks | A matrix is added | `tests/unit/test_ci_workflows.py::test_no_job_of_ci_declares_a_strategy` | existing |
| delivery/ci-cd: CI's jobs are the required checks | A path filter is added | `tests/unit/test_ci_workflows.py::test_ci_carries_no_path_filter` | existing |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | A file a harness test reads | `tests/unit/test_classify_changes.py::test_a_code_path_alone_runs_everything[.claude/settings.json]`, `[.dmux-hooks/pre_merge]` and `[.github/pull_request_template.md]` | 1.1 |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | A docs-only pull request | `tests/unit/test_classify_changes.py::test_a_docs_path_alone_skips_the_two_jobs` and `tests/unit/test_ci_workflows.py::test_the_build_and_test_jobs_skip_on_a_docs_only_change` | existing |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | Code moved into the docs tree | `tests/unit/test_classify_changes.py::test_code_moved_into_the_docs_tree_counts_by_its_old_path` | existing |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | No file list | `tests/unit/test_classify_changes.py::test_without_a_file_list_the_run_is_full` | existing |
| delivery/ci-cd: The other required jobs always run | A docs-only pull request still runs them | `tests/unit/test_ci_workflows.py::test_the_other_required_jobs_always_run` | 8.1 |
| delivery/ci-cd: The lint and type jobs run the gate's commands | An unformatted file reaches a pull request | `tests/unit/test_ci_workflows.py::test_the_lint_and_type_jobs_run_the_gate_commands` | 4.1 |
| delivery/ci-cd: CI runs every hook and checks the commits | The steps of the job | `tests/unit/test_ci_workflows.py::test_the_pre_commit_job_runs_every_hook_and_checks_the_commits` | 1.3 |
| delivery/ci-cd: Unit Tests enforce the coverage floor | The total falls below the floor | `tests/unit/test_ci_workflows.py::test_unit_tests_measure_coverage_against_the_floor` and `tests/unit/test_code_rules.py::test_the_coverage_floor_is_set_once_and_never_measured_by_default` | 7.1 |
| delivery/ci-cd: Unit Tests enforce the coverage floor | One test file locally | `tests/unit/test_code_rules.py::test_the_coverage_floor_is_set_once_and_never_measured_by_default` alone (`addopts` holds no `--cov`) | 7.1 |
| delivery/ci-cd: Every CI run audits the locked dependencies | A locked package with a known vulnerability | `uv audit --frozen --preview-features audit --directory .pr-review/audit-probe` over a lock holding `requests==2.31.0` exits 1 listing `PYSEC-2026-1873` (alias CVE-2024-35195, in its advisory link), with the uv the job pins | 8.1 |
| delivery/ci-cd: Every CI run audits the locked dependencies | The vulnerability service cannot be reached | the same command with `--service-url http://127.0.0.1:9/` exits 2 | 8.1 |
| delivery/ci-cd: Every CI run audits the locked dependencies | The job as committed | `tests/unit/test_ci_workflows.py::test_the_audit_runs_uv_audit_over_the_lock` | 8.1 |
| delivery/ci-cd: Every action follows the pin policy | A third-party action by tag | `tests/unit/test_ci_workflows.py::test_every_action_follows_the_pin_policy` | existing |
| delivery/ci-cd: Every action follows the pin policy | A hash without its version | `tests/unit/test_ci_workflows.py::test_every_action_follows_the_pin_policy` | existing |
| delivery/ci-cd: A secret is read only from an environment | A secret read without an environment | `tests/unit/test_ci_workflows.py::test_a_secret_is_read_from_an_environment_and_never_from_the_repository` | existing |
| delivery/ci-cd: A secret is read only from an environment | CI and CD name no environment | `tests/unit/test_ci_workflows.py::test_only_the_reviews_name_an_environment` (no job of `ci.yml` or `cd.yml` in its map; the audit job of 8.1 included) | 8.1 |
| delivery/ci-cd: The workflows are audited at every commit | The audits by hand | `tests/unit/test_commit_gate.py::test_lint_workflows_runs_both_audits_and_is_no_ci_check` | existing |
| delivery/ci-cd: CD runs only after a green CI push run on main | A pull-request run | `tests/unit/test_ci_workflows.py::test_cd_runs_only_for_a_green_push_run_on_main_or_a_dispatch_there` | existing |
| delivery/ci-cd: Only CD's release job can write, and it runs nothing it resolves | An unlocked tool beside the write token | `tests/unit/test_ci_workflows.py::test_no_unlocked_tool_runs_beside_the_write_token` | existing |
| delivery/ci-cd: Dependabot updates each ecosystem weekly after a two-week cooldown | The configuration | `tests/unit/test_ci_workflows.py::test_dependabot_updates_each_ecosystem_weekly_after_the_cooldown` | 8.2 |
| delivery/ci-cd: Dependabot alerts and security updates are on | The repository's settings | `gh api repos/maxhoheiser/keyrotator/automated-security-fixes --jq .enabled` prints `true`; `gh api -i repos/maxhoheiser/keyrotator/vulnerability-alerts` answers `204` | 8.3 |
| delivery/ci-cd: The main ruleset requires the seven checks | The rules of main | `gh api repos/maxhoheiser/keyrotator/rules/branches/main --jq '.[] \| select(.type == "required_status_checks") \| .parameters.required_status_checks[].context'` lists the seven names | 8.4 |
| delivery/ci-cd: A review runs only on request | A comment by an outsider | `tests/unit/test_review_workflow.py::test_the_review_job_admits_exactly_a_members_review_comment` | existing |
| delivery/ci-cd: PR Agent only describes on its own | A pull request marked ready | `tests/unit/test_review_workflow.py::test_pr_agent_only_describes_on_its_own` | existing |
