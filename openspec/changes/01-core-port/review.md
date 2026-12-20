<!-- reviewed: sha256:3d47254b7cfc30cf -->
# Review: 01-core-port, round 3
Reviewed: proposal.md (112), design.md (559), tasks.md (563), .openspec.yaml (2), specs/core/model/spec.md (86), specs/core/value-files/spec.md (219), specs/core/ledger/spec.md (54), specs/core/connections/spec.md (68), specs/core/steps/spec.md (301), specs/core/safety/spec.md (162), specs/connectors/github-store/spec.md (97), specs/connectors/basic-providers/spec.md (152), specs/connectors/openrouter/spec.md (230), specs/testing/unit-tests/spec.md (45), review.md of round 2 (63). Also read: openspec/config.yaml (60), docs/TESTING.md (46), AGENTS.md (Writing Tests, Code Philosophy), pyproject.toml (pytest and mypy sections), .pre-commit-config.yaml (mypy hook), scripts/validate_specs.py (158), the file list of tests/. Checked against: leikom-sdk scripts/key_tool.py (GitHubStore l.960-1100, github_plan l.1485-1514, verify_place l.2533-2559, show_issued, terminal_only and every command l.2625-2993) and tests/unit/test_key_tool.py (fixtures and helpers l.1-260, every class and test name, TestTheCommands l.1589-1706, TestWhatARepositoryPlugsIn l.2574-2612); keyring 25.7.0 in .venv (core.py, errors.py, backends/fail.py, backend.py, __init__.py).
Prior round: REVISE with 3 Majors (contradictory default-keychain scenarios, `plan` reading variables through `get_secrets`, the terminal-guard test that could not fail on order) and 4 Nits.

## Findings
### N1 [Nit] No test can fail on `list` opening no value file
Where: specs/core/steps/spec.md:273-280; tasks.md 9.9 (l.249), coverage row l.465; leikom-sdk tests/unit/test_key_tool.py:1641-1642
Problem: The requirement promises in its title and its text that `list` "SHALL open no value file". Its one scenario asserts only what is printed. The ported test deletes the value files before `list` runs, but the readers ask `is_file()` first, so a `list` that read them would still pass. Round 2 closed the same gap for `targets` and `envs`. Besides those two, `list` is the only command that runs without a terminal, and this property is why it is not on the terminal-only list.
Required change: Pick one:
- Add a scenario "No value file opened", and a new test that runs `list` under `opened(root)` with `whole(root, token)` and a ledger written. It asserts that the record names the ledger and no value file.
- Drop the clause from the requirement.

### N2 [Nit] "All written" is more than `whole()` writes
Where: specs/core/safety/spec.md:125-127; specs/core/steps/spec.md:269-271; tasks.md 9.1 (l.198-199), 9.9 (l.256-259); design.md l.352
Problem: Both scenarios say the value files and templates "are all written". `whole(root, token)` writes `.env.test`, `.env.github.ci` and `.env.github.cd`, but not `.env.github.pr-review` (leikom-sdk test_key_tool.py:221-231).
Required change: Pick one:
- Write `.env.github.pr-review` in both new tests.
- Reword the scenarios to "every template and the value files of `api`".

### N3 [Nit] Task 9.1 does not say how the two-configs test proves its reads
Where: specs/core/model/spec.md:19-21; tasks.md 9.1 (l.197), coverage row l.341
Problem: The THEN says each run "reads only the value files under its own root". Task 9.1 names the test but not how it asserts this. Without a stated check, an implementer may assert only the printed places, and that cannot fail on a read of the other root.
Required change: Say that `opened(root_b)` stays empty while `validate` runs on the first Config, and the other way round. `opened` arrives in the same task.

## Previous findings
- M1 (round 2): fixed. core/connections now says that `default_keychain()` answers a keyring keychain over the active backend and reads no item. Its scenario uses `PYTHON_KEYRING_BACKEND` with the fail backend. It no longer contradicts core/model's `TypeError` for a connection made without a keychain. Task 6.2 calls `keyring.core.init_backend()`, so the test no longer depends on keyring's per-process cache. I checked against keyring 25.7.0: `load_env()` comes before `load_config()`, `fail.Keyring.get_password` raises `NoKeyringError`, and that class subclasses `KeyringError`.
- M2 (round 2): fixed. Decision 4 and task 8.1 keep `secrets()` and `variables()` as whole reads, and `get_secrets` is `variables()` filtered. Scenario "A variable only the store holds" and the new `TestVerify::test_a_variable_the_store_holds_and_the_file_lacks_is_named` cover it. The expected text matches the key tool's row in `verify_place` (l.2554).
- M3 (round 2): fixed. `opened(root)` records the paths under the root named by `open`, `os.listdir` and `os.scandir` audit events. The new guard test asserts an empty record and empty standard output for all nine commands. It then shows that the record sees a read, by running `validate` from a terminal. The parenthetical in Decision 14 is corrected. `targets` and `envs` get their own new test. All nine commands in the key tool call `terminal_only` before they print anything (l.2739-2901), so empty standard output is the ported behaviour.
- N1 (round 2): fixed. `GitHubStore` made without `cli` is in the scenario and in task 11.1.
- N2 (round 2): fixed. The `config` helper and the fixtures `api`, `site`, `github`, `token`, `tries` and `config` move to 8.1. The key tool's root table holds `ByHand` keys only, so 7.1 is enough.
- N3 (round 2): fixed. `tmp_path_factory.mktemp("outside") / "templates"`.
- N4 (round 2): fixed. The requirement now says "use `unittest.mock` or patch a name of the package", which is what the finder enforces.

## Summary
The coverage table is complete and every row maps to a test or check that can fail on its scenario. There are 211 scenarios and 211 rows: model 11, value-files 31, ledger 6, safety 24, connections 8, steps 49, github-store 13, openrouter 40, basic-providers 24, unit-tests 5. The scenario names match the specs. The four new or changed rows (l.406, l.419, l.451, l.464) point at new tests that fail when the behaviour breaks, and the ported counts still come to 173 here plus 1 in 02. Every round-2 finding is resolved. What remains are three small coverage and wording gaps, the largest being that no test can fail on `list` opening no value file (N1).

VERDICT: APPROVE
