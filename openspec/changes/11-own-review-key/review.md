<!-- reviewed: sha256:8b4b6f617815bc30 -->
# Review: 11-own-review-key, round 4
Reviewed: openspec/changes/11-own-review-key/proposal.md (87), design.md (359), specs/delivery/own-keys/spec.md (132), tasks.md (146), .openspec.yaml (2), review.md of round 3 (69), /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-11-own-review-key.patch (162). Context: openspec/config.yaml (61); 00-repo-foundation proposal.md (107), design.md (472), tasks.md (326), specs/delivery/ci-cd/spec.md (196), specs/delivery/repo-conventions/spec.md (115–174 plus grep); 02-toml-table-and-cli design.md (225–304, 395–434 plus grep), tasks.md (425–450 plus grep), review.md (61), specs/core/lint/spec.md (grep); 10-live-suite (grep); Makefile (88); .github/workflows/ci.yml (1–40); tests/unit/test_ci_workflows.py and test_commit_gate.py (1–150 plus grep); docs/TESTING.md, docs/WORKFLOW.md and docs/VENDOR-FACTS.md (grep).
Prior round: APPROVE with five Nits (10's citation and delta, `keys-lint` against 02's check, the count before the model comparison, 5.1's grep, the `rotate` row's body).

## Findings
### N1 [Nit] Two capabilities now specify the required checks
Where: proposal.md lines 66–67 ("Modified Capabilities: none"); spec.md "CI runs the lint on every change" and "The main ruleset requires the lint"; 00's specs/delivery/ci-cd/spec.md lines 47–53 ("The other required jobs always run", five jobs) and 173–179 ("The main ruleset requires the seven checks").
Problem: 00 is archived as soon as it merges, so `delivery/ci-cd` is in `openspec/specs/` before 11 is applied.
- Once 11 is archived as well, ci-cd still names seven required checks and five jobs that always run. The eighth check and the sixth job live only in `delivery/own-keys`.
- Nothing becomes false, because both ci-cd scenarios say "include". But ci-cd's title reads as the complete list, so a later change that edits that list will not see `Key Table`.
Required change: Do one of these:
- Add a MODIFIED delta of `delivery/ci-cd` that puts `Key Table` into both requirements (the "seven" title also needs a RENAMED line), as 12 does for its docs-only edit.
- Or have the proposal's Capabilities section say that `Key Table`'s requirements stay in `delivery/own-keys` and that ci-cd's lists are not exhaustive.

### N2 [Nit] Task 3.2 leaves out two counts that 00's task 8.1 updates for its own job
Where: tasks.md 3.2; tests/unit/test_ci_workflows.py line 442 (the `ci_run` docstring "the other five succeeded"); ci.yml lines 3–4 ("`lint`, `typecheck`, `specs` and `pre-commit` always run").
Problem: 00's task 8.1 changes the docstring to six other jobs and adds `audit` to the header's list of jobs that always run. Task 3.2 says only "rewrite the header comment for eight required checks" and "`ci_run` lists `Key Table=success`". The docstring would stay at six, and the header might never list `key-table`.
Required change: In 3.2, say that the `ci_run` docstring counts seven other jobs and that the header's list of jobs that always run gains `key-table`.

### N3 [Nit] AGENTS.md "Code Structure" will not list `test_own_keys.py`
Where: tasks.md 3.3 ("'Code Structure' names `keyrotator.toml`"); 00 tasks.md 1.1 and design.md Decision 1 ("The Code Structure tree of AGENTS.md gains each module in the task that creates it").
Problem: After 00, AGENTS.md "Code Structure" lists the harness modules under `tests/unit/` one by one. Task 3.3 adds `keyrotator.toml` to it but not 11's new harness module, so that list becomes incomplete. AGENTS.md "Quality" requires a document to change in the pull request that changes what it states.
Required change: In 3.3, have "Code Structure" also list `test_own_keys.py` among the harness modules, and extend the Verify grep to match.

## Previous findings
- N1 (round 3): still open, in part. 10 has fixed its side: it RENAMES and MODIFIES "The table has the two GitHub places" to three places, and its coverage row cites task 1.3. But 11's design.md still says "10's task 4.1" in Non-Goals (line 46) and D2 (line 100), and 10 adds the place `live` in task 1.3.
- N2 (round 3): fixed on 02's side. 02's core/lint "The key targets of the Makefile are commands" now accepts "one of the key tool's thirteen or `lint`", and its scenario "A target of no command" requires that no finding names `keys-lint`.
- N3 (round 3): still open. tasks.md 2.3 still asserts "exactly two" before the set comparison that would name the model.
- N4 (round 3): still open. 5.1's Verify still greps `OQ-5`, which docs/ARCHITECTURE.md already contains today.
- N5 (round 3): still open. The `rotate` row still lists `(name, workspace_id)`. VENDOR-FACTS §6 line 23 marks `workspace_id` as optional, but 01 sends `{"name"}` alone.

## Summary
The revision matches 00 and 02:
- **00:** the dependency on MAX-18; `make lint` running `keyrotator lint` after `ruff check .`, `ruff format --check .` and mypy, which 00's `test_lint_checks_the_rules_the_format_and_the_types` allows; and eight checks in every place 00's "Effects on later changes" names (the Context row, D8, 3.2, 4.1, WORKFLOW.md), so 00's follow-up grep for "eight" finds a line in all three files.
- **02:** the four-field `Seams` made by `cli.console` alone, `cli.main(argv, *, seams)`, and the fake clock of `tests/unit/keytable.py`, all as 02's Decision 6 and Decision 12 have them.

The spec is unchanged, and the Scenario coverage table still has exactly one row for each of the 16 scenarios, each naming a test and its task. The biggest remaining risk is small: the required checks are now specified in two capabilities (N1).

VERDICT: APPROVE
