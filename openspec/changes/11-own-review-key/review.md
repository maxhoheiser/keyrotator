<!-- reviewed: sha256:4616562b77221259 -->
# Review: 11-own-review-key, round 3
Reviewed: openspec/changes/11-own-review-key/proposal.md (85), design.md (357), specs/delivery/own-keys/spec.md (132), tasks.md (144), .openspec.yaml (3), review.md of round 2 (64). Context: openspec/config.yaml (61); 02's specs/core/lint (168), core/cli (91), core/table (1–36, 80–139, 240–279), design.md (20–79, 225–264, 340–490), tasks.md (180–279); 10's specs/delivery/own-keys (22), tasks.md (1–45 plus grep), design and proposal (grep); 01 (grep); docs/ARCHITECTURE.md (240–313), docs/TESTING.md (46), docs/VENDOR-FACTS.md §6; Makefile (88), .github/workflows/ci.yml (1–175), review.yml (1–112 plus grep), cd.yml and pr_agent.yml (grep), .pr_agent.toml, env.examples/* (2 files), .gitignore (43), scripts/ci/classify-changes.sh (69), tests/unit/test_ci_workflows.py (100–189, 365–474), test_review_workflow.py (grep), AGENTS.md and CHANGELOG.md (grep); post-dualezustellung-sdk Makefile (78–132).
Prior round: REVISE (ESCALATE: human). M1: lint's working-tree root was not in any plan on disk. N1–N4.

## Findings
### N1 [Nit] 10's plan no longer matches 11's requirements, and 11 cites the wrong task of 10
Where: design.md D2 (lines 98–103) and Non-Goals (line 45); spec.md line 21; 10's specs/delivery/own-keys/spec.md and tasks.md lines 397–398.
Problem:
- 11 says the place `live` is added in "10's task 4.1". On disk, 10 adds it in task 1.3. Task 4.1 is 10's OpenRouter live test.
- Round 2 split 11's "exactly two places" out of "The repository passes its own lint" into a new requirement, "The table has the two GitHub places". 10's delta was not updated:
  - It still MODIFIES "The repository passes its own lint" in the shape from before the split.
  - Its version drops 11's "a worktree included" and the guardrail clause, and adds "exactly three places".
  - Once both changes are archived, the main spec would say both "exactly two places" (11's requirement, which nothing modifies) and "exactly three places" (10's).
  - 10's coverage table also still cites "11 (2.1)" for `test_the_repository_passes_its_own_lint`, which is now task 2.2.
- With the count in its title, 11's requirement forces 10 to rename it, not just modify it.
Required change:
- In 11: cite 10's task 1.3, and consider a title without a count, for example "The table's places are the GitHub stores".
- In the same planning PR, in 10: modify that requirement, not "The repository passes its own lint", and correct rows 397–398.

### N2 [Nit] `keys-lint` assumes 02's Makefile check counts `lint` as a command
Where: design.md D6 ("§8's check … holds for all eleven"); 02 core/lint "The key targets of the Makefile are commands"; 02 design.md line 9 and line 373.
Problem:
- In 02, `steps.COMMANDS` stays at thirteen and does not include `lint`, and no 02 scenario has `keys-lint` in its Makefile.
- If 02's check compares against `COMMANDS`, then `Makefile: keys-lint` becomes a finding when task 3.1 lands. The positive control, `test_the_repository_passes_its_own_lint` and `Key Table` would then fail, and the implementer would have to decide which side gives way. This is the same kind of trap as round 2's comment trap.
Required change: pick one.
- Name the trap in D6 or Risks and say which side gives way.
- Have 02's passing Makefile include `keys-lint`.
- Drop `keys-lint`. `make lint` already runs the lint, and post-dualezustellung-sdk's Makefile has no such target.

### N3 [Nit] The "exactly two" assertion fires before the comparison that names the model
Where: tasks.md 2.3 (`test_the_guardrail_names_exactly_the_models_the_two_files_call`); spec.md lines 57–60.
Problem: The scenario's THEN says the suite fails and names the added or dropped model. If a model is added to or dropped from `REVIEW_MODEL`, the count becomes 3 or 1. The count assertion then fails first, without naming that model.
Required change: Run the set comparison before the count check, or have the count assertion's message list the ids it found next to the guardrail's.

### N4 [Nit] 5.1's Verify grep already passes today
Where: tasks.md 5.1, Verify.
Problem: `grep -n 'OQ-5' docs/ARCHITECTURE.md` already matches line 302, the existing open-question row, so it proves nothing.
Required change: Grep for something the note adds, for example `2026-12-19` in §12 or the decision's wording.

### N5 [Nit] The `rotate` row of the vendor-call table does not match 01's request
Where: design.md, Vendor calls, row `rotate`.
Problem:
- The row lists `POST /api/v1/keys (name, workspace_id)`. 01 sends `{"name"}` only (01 connectors/openrouter spec line 18, design line 469). The key's workspace comes from the management key being scoped to one workspace.
- VENDOR-FACTS §6 says "a workspace key always its own" only for `GET /keys`.
Required change: Change the body to `{"name"}`. Say that the workspace follows from the management key's scope (D4), and that for `POST` this is confirmed only by the owner's run in 4.2.

## Previous findings
- M1 (round 2): fixed.
  - 02's core/lint now has "lint reads the working tree it runs in" (`git rev-parse --show-toplevel`; `KEYROTATOR_ROOT` does not move it), with the scenario "lint in a worktree reads the worktree's table". 02 tasks 6.2 and 6.5 cover it, and task 8.1 corrects §5.1.
  - 11 cites the requirement by name in its Context, D7, the tasks preamble and the proposal.
  - The Risks stop point is task 2.2, which after renumbering is the first task that runs lint.
- N1 (round 2): fixed. The test requires the guardrail's models to equal the `REVIEW_MODEL` ids plus `model` and `fallback_models` (read with tomllib). The id pattern is named and excludes `'/review-complex'`.
- N2 (round 2): fixed. D3 names the comment trap, 11 gives way, and task 2.1 rewords line 9. The Verify step greps `openrouter/`.
- N3 (round 2): fixed. The TESTING §1 line lands with the planning PR (it is in the working tree), task 3.3 leaves it alone, and the AGENTS.md Verify greps `^## Keys`, `keys-lint` and `Key Table`, none of which exist today.
- N4 (round 2): fixed. "The table has the two GitHub places" is its own requirement. The ripple into 10 is N1 above.

## Summary
The coverage table has one row for each of the spec's 16 scenarios. Every row names a test, with the task that adds it, that can fail. The one exception is "The ruleset requires the check": a manual `gh api` check (owner step 4.1) that fails only when someone runs it.

The rest of the plan checks out against the repository:
- The table, the targets, the CI job and the lint expectations match 02's schema and lint rules.
- They also match the real workflows (only `pr-review` is named as an environment, `vars.RELEASES_ENABLED` is read without one, and no secret is read outside an environment), the two templates, `.gitignore` and post-dualezustellung-sdk's Makefile.
- The worktree root rule this plan depends on is now in 02's spec.

The biggest remaining risk is outside this change: 10's delta still modifies 11's requirements in their shape from before the split (N1). Fix it in the same planning PR.

VERDICT: APPROVE
