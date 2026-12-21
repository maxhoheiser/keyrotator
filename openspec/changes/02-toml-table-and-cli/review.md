<!-- reviewed: sha256:8f461408a2f5e740 -->
# Review: 02-toml-table-and-cli, round 5
Reviewed: /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/02-toml-table-and-cli/ design.md (727), tasks.md (450), review.md of round 4 (48), specs/** (5 files, requirement and scenario headings only; the diff and git status show them unchanged since round 4), proposal.md (grep for 00, 01 and MAX), the revision's diff /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-02-r5.patch (46). Context: openspec/changes/00-repo-foundation/design.md (decision headings, `format --check` and PyYAML greps), 00's proposal.md and tasks.md (PyYAML grep), openspec/changes/01-core-port/ design.md and tasks.md (grep for `say` and `T201`), /Users/max/Documents/3_code_repository_local/max/keyrotator/pyproject.toml (grep for pyyaml and pydantic).
Prior round: REVISE with one Major (M1) and two Nits (N1, N2); the seven Nits of round 3 were still open.

## Previous findings
- M1 (round 4), task 6.1's `grep -n pyyaml` prints two lines: fixed. tasks.md 223-224 now reads `grep -n '"pyyaml' pyproject.toml` and `grep -ni '"types-pyyaml' pyproject.toml`. The runtime line is `"pyyaml>=…` (pyproject.toml:45 today), and `"types-pyyaml>=…` does not contain `"pyyaml`, so each grep prints one line. 00's follow-up check (`grep -n types-PyYAML openspec/changes/02-*/tasks.md`, 00 tasks.md:255) still finds task 6.1 at line 220.
- N1 (round 4), wrong decision cited and `--help` output path not named: fixed. design.md:77 cites 00's Decisions 2, 5, 6, 7 and 8, and 00's Decision 7 is the one that adds `ruff format --check .` to `make lint` (00 design.md:246-258). design.md:411 says `--help` and `--version` "print through `safety.say`", which is 01's one output path (01 tasks.md:75) and the only file with the `T201` ignore (01 tasks.md:82).
- N2 (round 4), 00 not named as a prerequisite: fixed. tasks.md:3 reads "Every task needs 00 (`00-repo-foundation`) and 01 (`01-core-port`) on `main`". tasks.md:448 and proposal.md:14-15 and 115 still name 01 alone; that does not contradict line 3.
- N1 (round 3), `http` try echoes free-text `error`: still open (Nit; design.md:692-693).
- N2 (round 3), root half of "A table named on the command line": still open (Nit).
- N3 (round 3), the at-most-one-auth and form-only-for-POST refusals have no task or test: still open (Nit).
- N4 (round 3), the follow-up leaves out 07 and 11: still open (Nit; tasks.md:440-447 list 05, 06 and 10).
- N5 (round 3), lint's remedy: still open (Nit).
- N6 (round 3), archive after 01's archive: still open (Nit; tasks.md:449).
- N7 (round 3), `--help` hard-codes 90 days: still open (Nit; design.md:439).

## Summary
The diff touches four places: design.md:77 and :411, tasks.md:3 and :223-224. Each is the change round 4 asked for, and I found nothing else broken by them. The Scenario coverage table still has one row per scenario with matching names: 109 scenarios and 109 rows (63 core/table, 14 core/cli, 2 core/steps, 1 testing/unit-tests, 29 core/lint). The seven round-3 Nits remain open and do not block; the largest of them is N3, two refusals of the `http` try that no task tests.

VERDICT: APPROVE
