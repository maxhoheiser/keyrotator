<!-- reviewed: sha256:4747a32fb88f9a76 -->
# Review: 00-repo-foundation, round 3
Reviewed: proposal.md (107), design.md (472), tasks.md (326), specs/delivery/ci-cd/spec.md (196), specs/delivery/repo-conventions/spec.md (252), .openspec.yaml (3), the round-2 review.md (67).

Checked against:
- Repo rules: AGENTS.md (315), openspec/config.yaml (61), openspec/schemas/spec-driven-review/schema.yaml (lines 215-338), docs/TESTING.md (46).
- Config and scripts: pyproject.toml (158), .pre-commit-config.yaml (80), Makefile (88), .github/workflows/ci.yml (226), cd.yml (the proof step, lines 118-163), .github/dependabot.yml (39), scripts/ci/classify-changes.sh (69), scripts/setup_git_secrets.sh (22), .gitignore (43), .claude/settings.json (62), .dmux-hooks/pre_merge (4) and worktree_created (13), .github/pull_request_template.md (28), README.md (lines 36-50), .vscode/*.json.
- Tests: test_commit_gate.py (164), test_ci_workflows.py (1-509), test_classify_changes.py (214), test_planner_guard.py (173), test_validate_specs.py (228), test_post_review.py (462-516), test_review_workflow.py (100-139), and every test definition under tests/unit.
- Installed tools: pytest-cov's plugin.py (340-430) and OpenSpec 2.3.0's validator.js (855-914).
- Later plans: 01 tasks.md (14-43), 11 tasks.md (68-92) and its spec, 12 tasks.md, and greps across changes 01 to 12.
- The sibling key tool: post-dualezustellung-sdk's scripts/key_tool.py (by grep), its Makefile mypy line and its `[tool.mypy]` section.

Prior round: REVISE (ESCALATE) with 1 Major (change 12 missing from the plan updates) and 7 Nits. All 8 are fixed.

## Findings
### N1 [Nit] The archive bullet does not mention the two owner tasks
Where: tasks.md, Workflow follow-up, first bullet (lines 232-234); tasks 8.3 and 8.4; AGENTS.md "Feature lifecycle" step 1
Problem: The bullet archives the change "once its pull request is merged". Task 8.4 can only happen after the merge, and AGENTS.md archives "a change whose tasks are all done". The person running the archive cannot tell whether to wait for 8.3 and 8.4. 12's MODIFIED delta needs the archived requirement before 12 itself is archived.
Required change: Write "once merged and 8.3 and 8.4 are ticked", or say that the archive runs with both still open and why.

### N2 [Nit] mypy strict is not measured on the key tool that 01 ports
Where: design.md Decision 5 (lines 151-162), Risks (402-403), Effects on later changes for 01 (449-455)
Problem: Decision 2 runs ruff on the key tool and lists every finding for 01. Decision 5 runs `mypy --strict` only on today's two targets. In post-dualezustellung-sdk the key tool is checked with the same hand-copied flag list keyrotator has today (Makefile line 42, pyproject.toml lines 91-102), not with strict. So `no_implicit_reexport`, `disallow_untyped_calls`, `strict_equality` and `warn_unused_ignores` are new to that code. The risk is small: a grep finds no bare generic annotations and one used `# type: ignore[explicit-any]` (line 268). Still, the 01 edit list is presented as complete.
Required change: Run `mypy --strict` once over the sibling's key tool. Record the count in Risks, or add the findings to 01's edits.

### N3 [Nit] The Dependabot header still says "the two ecosystems"
Where: tasks.md 8.2; .github/dependabot.yml line 1
Problem: Task 8.2 rewrites the header comment for security updates. It leaves "Dependency updates for the two ecosystems of this package", which becomes wrong once `pre-commit` is added.
Required change: Have 8.2 change the line to three ecosystems.

### N4 [Nit] Two coverage rows rely on indirect tests for part of their THEN
Where: tasks.md lines 294 and 309
Problem:
- "A warning" expects `make specs` to exit 1 "and print it". `test_a_warning_exits_one` checks only the exit code. `test_a_requirement_over_500_characters_fails` checks `judge`, not `main`. Only `test_an_error_exits_one_and_prints_it` checks that a failure is printed, and the row does not name it.
- "The total falls below the floor" maps to two configuration tests. The check that pytest-cov applies `fail_under` is 7.1's Verify line (`Required test coverage of 90`). The CD half of the THEN depends on `test_the_proof_refuses_a_commit_without_a_successful_run`. The row names neither.
Required change: Add `test_an_error_exits_one_and_prints_it` to the first row. Add the 7.1 command and the proof test to the second.

## Previous findings
- M1 (round 2): fixed. 12 is in "Effects on later changes" (design.md 465-471), proposal.md lines 98-99 and the Workflow follow-up. The follow-up's Verify greps 12's `delivery/ci-cd` delta for `ADOPTING`. OpenSpec 2.3.0 reports a MODIFIED delta with no base requirement as INFO only (validator.js 856-902), and `make specs` ignores INFO. So 12's update passes `make specs` even before 00 is archived.
- N1 (round 2): fixed. The plan updates are a `## Workflow follow-up`, and 9.1, the gate, is the last tracked task, as config.yaml requires.
- N2 (round 2): fixed. The plan names `PYSEC-2026-1873` with CVE-2024-35195 as its alias, and gives the OSV URL as `--service-url`'s default.
- N3 (round 2): fixed. 1.1, 1.2 and 3.2 each carry their TESTING.md §1 wording, and 1.1 and 3.2 their Code Structure lines.
- N4 (round 2): fixed. Decision 6 and 2.1 now agree on one `repo: local` block with the five hooks first, and the two-block order is listed as rejected.
- N5 (round 2): fixed. The THEN now says the hook never runs at `commit-msg`.
- N6 (round 2): fixed. All four items are addressed: README is in Impact, `audit` is in the header's always-run list, 11's Context row is covered, and the Verify greps proposal.md and design.md.
- N7 (round 2): fixed. The row names the configuration test alone.

## Summary
The Scenario coverage table is complete. There are 61 scenarios (35 in repo-conventions, 26 in ci-cd) and exactly one row each. Every existing test it names resolves to a real definition, including the class-qualified and parametrized ids. Every new test has an assertion that a named change in its task's Verify makes fail. Every one-time check is a command with an exit code that can fail. The plan does what round 2 asked, with no new contradictions between the specs, the design, the tasks and the files on disk. The biggest remaining risk is the one the design already names: the edits to 11 and 12 depend only on the owner running the six plan updates, and no test notices if one is skipped.

VERDICT: APPROVE
