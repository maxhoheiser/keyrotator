<!-- reviewed: sha256:8d1ab53c0ccf95a9 -->
# Review: 03-dotenv-value-files, round 4
Reviewed: proposal.md (98), design.md (323), specs/core/value-files/spec.md (174), tasks.md (181), .openspec.yaml (2), the round-3 review.md (61), and the revision diff /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-03-dotenv-value-files.patch (103). For context: 00-repo-foundation design.md (472) and tasks.md (326), plus a grep of 00's specs (the hook rule, the coverage floor). From 01-core-port: design.md L1-30, L215-234 and L300-334, and a grep of its tasks and proposal for the ported test names and its `uv add` wording. Also scripts/setup_git_secrets.sh (grep) and docs/ARCHITECTURE.md L257 and L298 (grep).
Prior round: APPROVE with four Nits (no test for the backslash-parity rule; the digest and shape lists miss two inputs; §9's Why is stale; spec wording for several escaped quotes).

## Findings
### N1 [Nit] Task 1.2 adds the dependency by hand, not with `uv add` as 00's rule says
Where: tasks.md:26-27 (task 1.2)
Problem: 00 adds a bullet to AGENTS.md "Quality" (00 tasks.md:85-86): "a dependency, an extra or a type stub is added with `uv add`". Its spec scenario "A runtime dependency is added" says the same. Plans 01 (proposal.md:90, tasks.md:121) and 02 (tasks.md:14, 35) were brought in line with this wording. 03 still has the implementer edit `[project] dependencies` by hand and run `uv lock`. The result is the same lock, but this is now the one plan of the set that departs from the rule 00 writes into AGENTS.md.
Required change: In task 1.2, write "run `uv add 'python-dotenv>=1.2.4,<1.3'`". Keep `uv lock --check` in Verify.

### N2 [Nit] "With `.pre-commit-config.yaml` unchanged" has no command, and nothing checks that 00 is on `main`
Where: tasks.md:7, 44, 88 (the preamble, task 2.1 and its Verify)
Problem: The Verify of task 2.1 states a condition but gives no command for it. 03 now also relies on 00's local mypy hook. If 00 is not merged, `uv run pre-commit run mypy --all-files` fails on `import-not-found`. The plan forbids the only local fix (editing the hook) and gives no stop instruction. Linear's blocker (MAX-18 blocks MAX-7) makes this unlikely, but the task text does not catch it.
Required change: Add `git diff main -- .pre-commit-config.yaml` prints nothing to the Verify of 2.1. In task 1.1, also check that 00 is on `main`, for example that `grep -n "uv run --frozen mypy" .pre-commit-config.yaml` finds the hook. If it does not, stop.

### N3 [Nit] The PEM test does not say which header it may spell
Where: tasks.md:79 (`test_a_generated_pem_pair_is_read_and_kept_byte_for_byte`); spec.md:172
Problem: The test builds `CERT` and `KEY` with "a `-----BEGIN` line". A literal private-key header line (`-----BEGIN`, a space, `PRIVATE KEY-----`; spelled apart here for the secret hooks) in the test source would fail three hooks at commit:
- git-secrets' pattern `BEGIN[[:space:]]([A-Z]+[[:space:]])?PRIVATE[[:space:]]KEY-----` (scripts/setup_git_secrets.sh:7);
- detect-secrets' private-key detector;
- 00's new `detect-private-key` (00 design Decision 11).

The gate catches it, but the implementer then has to pick a workaround on the spot, and AGENTS.md forbids silencing a check.
Required change: In the test description, say that both values use a label the hooks allow (for example `CERTIFICATE`), or that the label is assembled at run time. The source must never hold `BEGIN … PRIVATE KEY`.

## Previous findings
- N1 (round 3): still open. Task 2.1 still has no `A="x`, `y\\"`, `B=1` case, and the parenthetical of `test_a_backslash_before_the_quote_keeps_the_lines_below_readable` (tasks.md:66) still leaves out "line 1 unreadable".
- N2 (round 3): still open. Risks (design.md:304) still names rows 1, 2 and 4, and the Migration Plan (design.md:312-313) names rows 1, 4 and 2. Neither names row 3. The `A="b\" # c"` value change is still not in the proposal's "Five shapes" (proposal.md:50-55).
- N3 (round 3): still open. Task 3.1's §9 bullet (tasks.md:117-119) does not rewrite the Why, and docs/ARCHITECTURE.md:257 still says "deletes the statement parser".
- N4 (round 3): still open. spec.md:50 still reads "whose only second quote is escaped".

## Summary
The revision does what it set out to do, and it matches 00:
- The `additional_dependencies` edit is gone from proposal.md, design.md Decision 8 and task 2.1.
- The statements about 00 are accurate: hooks run through `uv run --frozen`, no `additional_dependencies`, `ruff format --check .` in `make lint`, twenty ruff families, strict mypy, a floor of 90 % that `fail_under` applies whenever coverage is measured. The decisions cited are 00's 2, 5, 6, 7 and 8.
- 00's follow-up grep for `additional_dependencies` finds only lines that state there are none.
- Nothing round 3 approved is changed.
- The Scenario coverage table still has 31 rows for the 31 scenarios, one each. Every test it names is in task 1.2, 2.1, 2.2 or 2.3, or is a ported test whose name matches 01's table.

The biggest remaining risk is still documentation: the four round-3 Nits and the three above. None of them blocks.

VERDICT: APPROVE
