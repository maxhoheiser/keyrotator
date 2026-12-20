<!-- reviewed: sha256:712cc96209835425 -->
# Review: 12-release-0-1-0, round 4
Reviewed: proposal.md (105), design.md (463), tasks.md (198), specs/delivery/releases/spec.md (270), specs/delivery/ci-cd/spec.md (30), .openspec.yaml (2), review.md (106; round 3 plus the owner's decision), the revision's diff /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-12-release-0-1-0.patch (240).

Checked against:
- In this repository: openspec/config.yaml, AGENTS.md ("Writing Tests" item 5), scripts/validate_specs.py, scripts/ci/classify-changes.sh, tests/unit/test_classify_changes.py, the header of .github/workflows/ci.yml, the test names in tests/unit/test_ci_workflows.py, and docs/WORKFLOW.md and docs/TESTING.md (to see whether either holds a docs list).
- Change 00: specs/delivery/ci-cd/spec.md (195), design.md (471, including "Effects on later changes"), tasks.md (task 1.1 and the Workflow follow-up), and the verdict in review.md.
- Change 02: the `hosts` field in core/table, and the format of the testing/unit-tests delta.
- leikom-sdk: tests/unit/test_key_tries.py lines 1-90.

Prior round: round 3 was REVISE (ESCALATE) with 1 Major and 6 Nits. The owner approved it, chose answer A for Q1, and made M1 and N1–N6 duties of the build.

## Findings
### N1 [Nit] The spec edit left for the archive does not narrow the requirement's sentence and has no check
Where: specs/delivery/releases/spec.md:153-162; tasks.md:153-155 (Workflow follow-up, second bullet)
Problem:
- The follow-up adds the third bullet to the scenario only, as the owner wrote. The requirement's sentence still says "its checks of the table go to `keyrotator lint` and the table's rules", with no qualifier.
- So after the archive, `openspec/specs/` holds a requirement that sends every check of the table to lint, while its own scenario (and the guide, D6, D12 and task 1.4) rewrite some of them with `tomllib`.
- The bullet also has no Verify line, although the first follow-up bullet has one. A hand edit of `openspec/specs/` made after the archive is the step most likely to be forgotten.

Required change:
- In the same edit, narrow the phrase to the checks lint and the table's rules cover. The requirement is 412 characters today, so this fits under the 500 limit.
- Add a Verify line, e.g. `grep -n tomllib openspec/specs/delivery/releases/spec.md` finds the scenario's bullet.
- Since the plan is being revised anyway, both edits could instead go into the delta now. The archive then carries them into `openspec/specs/`, which still meets the owner's duty as written.

### N2 [Nit] The MODIFIED copy of 00's requirement can silently revert a later edit of it
Where: specs/delivery/ci-cd/spec.md; tasks.md 1.1 Verify (lines 23-27); design.md D7 (lines 288-295)
Problem:
- Today the delta's requirement is 00's text word for word, apart from `docs/` but `docs/ADOPTING.md` and the new scenario, and all four of 00's scenarios are carried.
- But archiving a MODIFIED delta replaces the whole requirement with this copy. 00 is applied and archived well before 12. If 00 is re-planned, or any change between them edits this requirement, 12's archive undoes that edit, and nothing notices.

Required change: Add to 1.1's Verify a diff of this requirement block in `openspec/specs/delivery/ci-cd/spec.md` against the delta's. It may differ only in `docs/ADOPTING.md` and the scenario "The adoption guide". Any other difference marks 1.1 **Blocked:** until the plan is updated.

### N3 [Nit] Tasks 1.2 and 1.4 overlap on step 3
Where: tasks.md 1.2 (lines 28-33) and 1.4 (lines 64-72)
Problem: Task 1.2 writes the guide "as design.md D6 lays it out", and D6 now contains the third bullet and the narrowed drop bullet. But 1.2's own list for step 3 has only the original items, and its drop item still reads "what goes to `keyrotator lint`". Task 1.4 then says the guide "gets its third bullet". An implementer cannot tell which commit should hold the bullet and the narrowing.
Required change: Say in 1.2 that the third bullet and the narrowing are 1.4's, or merge 1.4 into 1.2.

### N4 [Nit] Owner duties N1–N6 are recorded only in review.md
Where: review.md:102-104; tasks.md Hand-back (lines 139-144)
Problem:
- The revision put the owner's M1 duty into the plan but none of N1–N6. The plan text those findings correct is unchanged: design.md Libraries and task 4.4 (hatch-vcs), D3 against 4.1 (one run or two), tasks 4.2 and 4.6 (no Verify), D6 steps 4 and 8, and D7 "The steps".
- Their only record was the round-3 Owner decision. A new review.md replaces it.
- N1, N4 and N5 sit in 🖐 task text and design text, which an implementer cannot edit without voiding the review.
- This review lists all six under Previous findings so the record survives.

Required change: List the six duties in tasks.md's Hand-back, one line each, or make the edits round 3 specified. Either way the owner's assignment stands; nothing is reopened.

## Previous findings
- M1 (round 3): fixed.
  - D6 step 3 has the third bullet with the owner's three examples, `tomllib`, the repository's own parser and the eight names.
  - The drop bullet names only what `keyrotator lint` and the table's rules cover.
  - D12 records answer A and rejects a ninth public name.
  - Task 1.4 makes `test_step_3_says_how_a_try_is_tested` assert the bullet, and checks that removing it makes the test fail.
  - The scenario edit stays with the archive pull request, as the owner decided (see N1).
  - D12's account of leikom-sdk's `TestTheTestTenant` matches leikom-sdk's tests/unit/test_key_tries.py:51-76.
- N1 (round 3): still open (owner's build duty). The hatch-vcs inference is still in design.md Libraries (lines 420-422), task 4.4 (lines 129-130) and its coverage row (line 162). The tag's commit should be proven against 4.3's proof line or `gh run view <id> --json headSha`.
- N2 (round 3): still open (owner's build duty). D6 step 8's rollback (lines 187-190) should first restore the key tool from git, undoing step 6, and then run `mv <ledger>.v1 <ledger>`.
- N3 (round 3): still open (owner's build duty). D7's "The steps" row (line 260) checks only `<n>`. The test should compare the eight titles with D6's list.
- N4 (round 3): still open (owner's build duty). Task 4.2 needs a check that `gh variable get RELEASES_ENABLED` prints `true`. Task 4.6 needs a check that `gh release view v0.1.0 --json body --jq .body` contains `docs/ADOPTING.md`.
- N5 (round 3): still open (owner's build duty). D3 (lines 97-99) waits for two green runs, while the spec and 4.1's grep accept one line. Pick one count.
- N6 (round 3): still open (owner's build duty). In D6's opening and step 4 (lines 133-135, 169-170): Georgesbar adds targets and writes no Python try; step 4 should be worded generically; files named differently (hausmeister's `tests/unit/repo/`) are mapped by role.

## Coverage check (as asked)
- The table has 38 rows: 33 for delivery/releases and 5 for delivery/ci-cd. Every scenario of both deltas has exactly one row.
- The new rows cite tests that either exist now or are added by a named task:
  - existing: `test_a_code_path_alone_runs_everything`, `test_a_docs_path_alone_skips_the_two_jobs`, `test_code_moved_into_the_docs_tree_counts_by_its_old_path` and `test_without_a_file_list_the_run_is_full` in test_classify_changes.py, and `test_the_build_and_test_jobs_skip_on_a_docs_only_change` in test_ci_workflows.py;
  - added by 00's task 1.1: the three cases for files a harness test reads;
  - added by 12's task 1.1: the `docs/ADOPTING.md` and `docs/TESTING.md` cases.
- Task 1.4 is mapped to "The try's tests are stated", together with 1.2.

## Match with 00
- The delta does what 00's design ("Effects on later changes") and its tasks.md follow-up ask: the requirement whole, with `docs/` but `docs/ADOPTING.md` and the same four scenarios; the new scenario mapped to task 1.1's case; and `delivery/ci-cd` under Modified Capabilities.
- The requirement is 412 characters, under the 500 limit.
- Task 1.1 also updates the other places 00 writes the docs list: the comment in the script, the comment at the head of `ci.yml`, and AGENTS.md "Writing Tests" item 5. No test reads the `ci.yml` comment.
- Non-Goals and Impact now say that only that comment of `ci.yml` changes, and the dependency on 00 being archived is stated in the proposal, D7 and the tasks preamble.
- Changes 02, 03, 04 and 10 already carry MODIFIED deltas of capabilities that are not archived yet, so `make specs` accepts this delta before 00 is archived.

## Summary
The revision carries the owner's answer faithfully (D12, step 3's third bullet, the narrowed drop bullet, task 1.4 with a check that can fail), matches 00's requested delta, and still covers every scenario. What remains is upkeep of the record rather than design. N1–N6 now live only in review.md (this review carries them). The requirement sentence in `openspec/specs/` stays unnarrowed after the archive. The MODIFIED copy of 00's requirement needs a drift check when 12 is applied.

VERDICT: APPROVE
