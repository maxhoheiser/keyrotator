<!-- reviewed: sha256:94bf66ed857dc5c9 -->
# Review: 08-neon-logfire-gemini, round 5
Reviewed: under /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/08-neon-logfire-gemini/: proposal.md (118), design.md (725), tasks.md (439), review.md (round 4, 91), and the requirement and scenario titles of specs/connectors/{neon,logfire,gemini}/spec.md and specs/core/{table,safety}/spec.md. Git lists only proposal, design and tasks as modified, so the specs are as round 4 read them. Revision diff: /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-08-neon-logfire-gemini.patch (150). Change 00: design.md (472), tasks.md (326), specs/delivery/repo-conventions/spec.md (L118-197), and greps of specs/delivery/ci-cd/spec.md and review.md (round 3, APPROVE). Repository: openspec/config.yaml (61), plus greps of pyproject.toml and scripts/validate_specs.py. Siblings: 01 tasks.md (L75-99) and a grep of 01 design.md; 04 design.md (L462-483) and a grep of 04 for `steps.reset` and `rotate_credentials`. hausmeister: scripts/rotate_keys.py (definitions by grep, L455-524, the `print`/`datetime` grep) and tests/unit/repo/test_rotate_keys.py (classes and test names by grep).
Prior round: APPROVE with 8 Nits and one question (408/429). This revision only aligns the plan with 00.

## Findings
### N1 [Nit] 00 is missing from two dependency statements and from task 0.1
Where: tasks.md:3; design.md:578-579 (Decision 15); tasks.md:31-42 (0.1)
Problem: design.md:23-26 and proposal.md:16-18 now name 00 as a dependency, but two places still list only 01, 02 and 04:
- tasks.md:3 says "Every task needs 01, 02 and 04 on `main`".
- Decision 15 says B and C need "01, 02 and 04".

Task 0.1 checks what 08 takes from 01, 02 and 04 against their merged text. 08 now also relies on 00's text: the tests' per-file ignore (`S101`, `S105`, `S106`, `S603`, `S607`), `PT018` ignored everywhere, the mypy hook's `uv run --frozen` entry, and the floor. 00 can still change after its approval: its own Risks (00 design.md:416-417) let 01 lower the floor before 08 is applied.
Required change: Name 00 in tasks.md:3 and in Decision 15. Add 00's `delivery/repo-conventions` and `delivery/ci-cd` to 0.1's list. 00 is archived right after its merge, so 0.1 reads them under `openspec/specs/`.

### N2 [Nit] The floor's number is copied five times
Where: tasks.md:22, :213, :276, :317; design.md:25
Problem: 00 writes the floor once, as `fail_under` (00 design.md:43, "one copy of each number", and Decision 8). A lowering is recorded only in AGENTS.md "Writing Tests" item 6. If 01 lowers it, 4.2, 7.2 and 9.2 still demand 90 % while the gate asks for less, and the tasks can no longer be ticked honestly.
Required change: Verify that `uv run pytest tests/unit -q --cov=keyrotator` exits 0; pytest-cov fails it below `[tool.coverage.report] fail_under`. Name the floor as "00's floor" with no number, or as "90 % when this was written".

### N3 [Nit] "Or answered by a per-file ignore" is left open for the package
Where: tasks.md:20-22; design.md:24
Problem: The header lets any ruff finding in ported code be answered by a per-file ignore with its reason. Inside `keyrotator/`, the findings 00 aims at are answered by 01's one path for each, never by a second entry (00 design.md:139-143; AGENTS.md "No `print()` outside the CLI's one output path", "One path to each store and provider"):
- `T201`: `safety.say` and `say_error`.
- `S603`: the `Runner`.
- `S310`: `ask`.

Task 3.4 meets this first: hausmeister's `reset` prints about a dozen lines (rotate_keys.py:2316-2399). 01's `test_the_package_prints_through_one_function` (01 tasks.md:92) would fail on a `T201` entry for `steps.py`, so the gate holds. The plan's wording still points the wrong way.
Required change: Say that in `keyrotator/` a print goes through `safety.say`, a process through the `Runner` and a request through `ask`, with no new per-file ignore. Keep per-file ignores and coded `noqa` for the tests and for a named exception.

### N4 [Nit] Two other 00 gates are not mentioned where 08 meets them first
Where: tasks.md:71-77 (2.1); :51-59 (1.1), :217-220 (5.1), :280-287 (8.1)
Problem:
- **Dependency audit.** 00 adds the required check `Dependency Audit`, which runs `uv audit --frozen --preview-features audit` over every group and extra (00 design.md:282-315). Task 2.1 is the first change after 00 to add a dependency tree (boto3, botocore, s3transfer, urllib3, psycopg). Its Verify does not run the audit, so an advisory would first appear as a red required check on pull request A.
- **Line links.** 00's `check-vcs-permalinks` hook (00 design.md:350-358) refuses a GitHub line link on a branch. Tasks 1.1, 5.1 and 8.1 record source URLs. A link to neonctl's or Logfire's source under `blob/main/…#L…` would fail the commit.
Required change:
- Task 2.1's Verify runs `uv audit --frozen --preview-features audit` with uv 0.13.15, as 00's task 8.1 does.
- Tasks 1.1, 5.1 and 8.1 link a source file at a tag or a commit.

### N5 [Nit] hausmeister has moved since the plan's line numbers
Where: design.md:27-33; design.md:681 (Migration Plan)
Problem: In the hausmeister checkout read today, the cited code sits elsewhere:

| Name | Now at |
|---|---|
| `s3_client` | rotate_keys.py:393 |
| `NeonProjectKey` | :418 |
| `GeminiKey` | :455 |
| `NeonStorageKey` | :525 |
| `NeonRolePassword` | :594 |
| `LogfireKey` | :852 |
| `postgres_parameters` | :1489 |
| `password_line` | :2193 |
| `reset` | :2284 |

The plan cites L270-L1928 for these. The test classes moved too (TestTheStorageKeys :3962, TestADatabasePassword :5586, TestTheLogfireKeys :7279). Their test counts still match Decision 14: 15, 42, 6 and 22.

`GeminiKey.allowed_addresses` now has three states, `tuple[str, ...] | None` (:458-479):
- `None`: any caller may use the key.
- A tuple: those addresses alone.
- `()`: addresses not read yet, so no key is made.

The Migration Plan line "`GeminiKey(project, addresses)` becomes `allowed_addresses`" would turn `()` into 08's default `[]`, which is an unlimited key. No entry of hausmeister's table uses `()` today (:1362-1374), so nothing breaks now.
Required change: Cite hausmeister by name rather than by line, or refresh the numbers. State in the Migration Plan that 08's `[]` is hausmeister's `None`, and that `()` has no counterpart: an adopter leaves such a key out until its addresses are known.

## Previous findings
- N1 (round 4): still open. Task 3.4 still claims 04's Decision 12 sentence with no test. 04 design.md:471-476 now names 08's `steps.reset` there, which makes the test straightforward.
- N2 (round 4): still open (design.md:196-198).
- N3 (round 4): still open (no pure `refusal_of`; row 375's second half is still proven only indirectly).
- N4 (round 4): still open (design.md:606).
- N5 (round 4): still open; the question was not answered.
- N6 (round 4): still open. design.md:43-45 still says 04 names "08's `rotate_credentials`", and 04 no longer does (grep). The module list in design.md:12 is unchanged.
- N7 (round 4): still open. Decision 14's list gained 00's item but not 04's `note(…, "current")` and `files_version` item.
- N8 (round 4): still open (design.md:578-579).

Alignment with 00, checked:
- design.md, proposal.md and tasks.md no longer plan an edit of `additional_dependencies`; 00's follow-up grep finds only "no `additional_dependencies`".
- `types-boto3[s3]` stays in the dev group, as 00's Effects on later changes requires.
- Decision 1 matches 00's Decision 6: `uv run --frozen mypy` in the project's environment, which syncs the dev group.
- Decision 14's new item matches 00's Decisions 3 and 4.
- The coverage commands match 00's Decision 8: `addopts` holds no `--cov`, so the one-file Verify runs stay unaffected.
- Nothing round 4 approved changed: the specs, task numbering, test names and `-k` filters are as before.

Scenario coverage: the specs hold 116 scenarios (53 neon, 27 logfire, 14 gemini, 18 core/table, 4 core/safety). The table has 116 rows, and every requirement and scenario title matches its spec in order.

## Questions
1. Should 08's probes and tries treat 408 and 429 as `Unanswered`, as 04 does for OpenRouter? Options: A) yes, both; B) no, only no answer and 500 or above.

## Summary
The revision does exactly what 00 asks of 08. The hook keeps no dependency list of its own, the dev group's `keyrotator[neon]` and S3 stubs reach the project-environment mypy hook, and the ruff, mypy and coverage rules are named correctly. Specs, tests and the 116-row coverage table are untouched. The remaining risk is small: the plan hard-codes facts that can drift before apply, namely 00's floor number and hausmeister's line numbers and Gemini address states, and task 0.1 does not yet check 00.

VERDICT: APPROVE
