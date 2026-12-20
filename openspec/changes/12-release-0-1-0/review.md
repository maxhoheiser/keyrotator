<!-- reviewed: sha256:949ea6ead58887a2 -->
# Review: 12-release-0-1-0, round 3
Reviewed: proposal.md (100), design.md (438), tasks.md (175), specs/delivery/releases/spec.md (271), .openspec.yaml (3), review.md of round 2 (113). Checked against: openspec/config.yaml, AGENTS.md, docs/ARCHITECTURE.md (§2, §5, §7, §10–§13), docs/TESTING.md, docs/VENDOR-FACTS.md §7, README.md, .github/workflows/cd.yml, pyproject.toml, scripts/ci/classify-changes.sh, tests/unit/test_ci_workflows.py, tests/unit/test_release_docs.py. Sibling plans: 00 (delivery/ci-cd, delivery/repo-conventions, design), 01 (core/safety, tasks), 02 (design, core/cli, core/table, core/lint, tasks), 03 design §7, 04 (core/ledger, core/steps, design), 10 tasks 7.13. Sibling repositories: post-dualezustellung-sdk `scripts/key_tool.py` (`Answer`, the helpers, `Ledger.open`, the usage line) and `scripts/rotate_keys.py`; the `tests/unit/test_key_tries.py` of leikom-sdk, idwell-sdk and post-dualezustellung-sdk; hausmeister's `tests/unit/repo/` key tests.
Prior round: REVISE with 3 Major (step 8's migration, 02's hand-overs and stale citations, what `test_key_tries.py` keeps and `Answer`) and 5 Nit.

## Findings
### M1 [Major] Step 3 has no place for a repository's own checks of its table, so the first two adopters would drop their test-tenant guards
Where: design.md D6 step 3, the "It drops" bullet (lines 157-160); spec "The guide says how a repository tests its own try" (lines 153-162); task 1.2 `test_step_3_says_how_a_try_is_tested`
Problem: Step 3 sorts `test_key_tries.py` into two buckets:
- it keeps the tests of the repository's own try functions;
- it drops "its checks of the table", which it says are now `keyrotator lint`'s and the table's rules.

The adopters' files also hold a third kind of test. These tests hold the table to the repository's own safety facts, and lint cannot know those facts:
- leikom-sdk `/Users/max/Documents/3_code_repository_local/RES/leikom-sdk/tests/unit/test_key_tries.py:51-76`: the hosts a key is tried at equal the tenant guard's; production's `.env` is no place; every template's base URL is the test tenant.
- idwell-sdk `/Users/max/Documents/3_code_repository_local/RES/idwell-sdk/tests/unit/test_key_tries.py:64-110`: the hosts equal the integration suite's host; the sign-in lines equal the suite's `REQUIRED`; the live system's file is no place; the templates name the training system.
- post-dualezustellung-sdk `tests/unit/test_key_tries.py:59-86, 239-246`: the same kind of check against `tests.integration.postal_env`.

These tests read `KEYS`, `PLACES` and `ALLOWED_HOSTS` from `scripts/rotate_keys.py`, which step 6 deletes. They also call `key_tool.assignments`, `template_of` and `value`, which D10 makes non-public.

leikom-sdk's and idwell-sdk's tries become built-in `http` tries, so the "keeps" bucket is empty for both. Read literally, the guide drops everything left in the file. Those two are D6's first adopters, and the tests they would lose are what keeps production credentials out of rotation and tries.
Required change:
- Add a third bullet to step 3. A repository's own checks of its table are rewritten against `keyrotator.toml`, read with `tomllib` (for example, a try's `hosts` equal the repository's guard, and no place names the production file), and against the templates, read with the repository's own parser. Any helper they still need comes from the eight names (`secure`).
- Narrow "checks of the table" to what lint and the table's rules really cover.
- Add the third bullet to the requirement, to its scenario's THEN and to `test_step_3_says_how_a_try_is_tested`.
- If the owner instead wants a public read-only table loader (Question 1), that is a ninth name in D10 and in 01, not a sentence of the guide.

### N1 [Nit] The hatch-vcs argument of task 4.4 is wrong for this repository's build
Where: design.md Libraries (lines 395-397); tasks.md 4.4 (lines 111-114); Scenario coverage row "The release carries both distributions" (line 143)
Problem: CD's `Build package` sets `SETUPTOOLS_SCM_PRETEND_VERSION` to the derived version (cd.yml:186-190). `Render release notes` has already tagged HEAD in the runner's clone (cd.yml:177-179). The assets are therefore named `0.1.0` whatever the commit or the state of the tree, so "no `.dev` and no local part" proves nothing about which commit was built.

The clause "built from the tagged commit" is proven by the other half of 4.4. Both jobs check out the same `github.sha` (cd.yml:53, 220), and the tag step tags that HEAD. So a tag commit equal to the commit in 4.3's proof line ("code of <sha> was tested at …") is the real evidence. The coverage row leaves out that comparison.
Required change:
- Delete the hatch-vcs inference from Libraries and from 4.4.
- In 4.4 and in the coverage row, compare the commit `git ls-remote` names with the commit in the proof line, or with `gh run view <id> --json headSha`.

### N2 [Nit] Rollback also needs the key tool back
Where: design.md D6 step 8 (lines 183-185)
Problem: Step 6 deletes `scripts/key_tool.py` before step 8. 04's rollback runs "the key tool or a keyrotator before this change", but v0.1.0 already contains 04, so no earlier release exists.
Required change: Say that rollback reverts the adoption's step 6 (the key tool restored from git) and then runs `mv <ledger>.v1 <ledger>`.

### N3 [Nit] The step-order test checks numbers, not titles
Where: design.md D7, "The steps" row (line 256); task 1.2 `test_the_steps_are_in_order`
Problem: D7 reads `## <n>. <title>` and checks only that `<n>` runs from 1 to 8. The scenario's THEN asks that the headings be the requirement's eight steps, and three other scenarios find a step by its title ("Move the tries", "Save the old table's output and write keyrotator.toml", "Let the ledger migrate").
Required change: Have the test compare the eight titles with D6's list.

### N4 [Nit] Two 🖐 tasks have no verification
Where: tasks.md 4.2 (lines 106-107), 4.6 (lines 119-120)
Problem: openspec/config.yaml requires every task to state how it is verified.
Required change:
- 4.2: `gh variable get RELEASES_ENABLED` prints `true`.
- 4.6: `gh release view v0.1.0 --json body --jq .body` contains `docs/ADOPTING.md`.

### N5 [Nit] One green live run, or two?
Where: design.md D3 (lines 97-99); spec "v0.1.0 follows a green live run" (lines 264-270); task 4.1 (lines 102-105)
Problem: D3 waits for "10's two green runs" (10's task 7.13 records two). The spec and 4.1's `grep -n 'ran green'` pass on one line.
Required change: Pick one count, and make 4.1's check count the same number of lines.

### N6 [Nit] The guide's fixed paths and Georgesbar's start
Where: design.md D6, the opening paragraph (lines 133-135) and steps 3, 4 and 6
Problem:
- Step 4 says "replace" make targets, but Georgesbar has none, and without Python it has no try to move in step 3.
- Step 4 points at "post-dualezustellung-sdk's targets" where the key tool's `make keys-*` targets are meant.
- Steps 3 and 6 name the SDKs' file names. hausmeister keeps its key tests as `tests/unit/repo/test_key_tool.py` and `test_rotate_keys.py`.
Required change:
- Say that Georgesbar adds targets in step 4 and writes no Python try in step 3.
- Word step 4 generically.
- Note that a repository whose files are named differently maps them by role.

## Previous findings
- M1 (round 2): fixed. Step 8, the requirement, its scenario and the test now say what 04 does. `list` shows `PENDING` and writes nothing. The first save, by `verify all` or `cycle`, writes version 2 and `.v1`. Until then `rotate` names the pending keys, and rollback is `mv`. This matches 04's core/ledger, core/steps and Migration Plan.
- M2 (round 2): fixed. The four renames, the limit between the steps' table and lint's working tree, the `[project] name` row and step 2's `settings.name` are in. Siblings are cited by requirement or test name, and the names I checked exist in 01, 02 and 04.
- M3 (round 2): fixed. Step 3 now says what the file keeps, what it drops and how a test fakes `ask`. `Answer` is the eighth name, which 01's core/safety and task 3.1 export. The new M1 is a remaining gap in the same paragraph.
- N1 (round 2): fixed. D11 checks bare domain-shaped words and the names in code spans. Both consumers' hosts fall under top-level labels the list holds.
- N2 (round 2): fixed except "built from the tagged commit", whose new argument is wrong (N1 above).
- N3, N4, N5 (round 2): fixed.

## Coverage check (as asked)
- All 33 scenarios of the spec have a row in the table.
- Every bootstrap test the table names exists in `tests/unit/test_ci_workflows.py` or `tests/unit/test_release_docs.py`.
- Every new test is tied to a task, and `run_step` exists for 3.2.
- The manual checks (4.1's grep and `cz bump --get-next`, 4.4, both 4.5 checks, the follow-up's date `test`) can each fail.
- Exceptions:
  - "The release carries both distributions": the row's own check cannot fail on "built from the tagged commit" (N1).
  - "The steps are there in order": the test as specified checks only numbers (N3).

## Questions
1. How does a consumer's test read its own table after adoption? Options: A) `tomllib` on `keyrotator.toml`, whose format is the contract B) a public read-only table loader, a ninth name C) such checks are dropped

## Summary
Every finding of round 2 is fixed. The plan now matches 01, 02 and 04 as they stand on disk, and every scenario maps to a test or a manual check. The biggest risk is M1: step 3's two buckets leave out the adopters' own checks that the table agrees with their test tenant, so the first two adoptions would delete their guard against production hosts.

ESCALATE: human
VERDICT: REVISE

## Owner decision

2026-12-20, the owner: the plan is approved as reviewed above, with this answer and these duties. The plan files stay as the critic read them; the build meets each duty, and its pull request names the test or the change that meets it.

Answer:
1. Question 1 (M1): A. A consumer's test reads its own table with `tomllib` on `keyrotator.toml`, whose format is the contract. No ninth public name.

Duties of the build:
- M1: step 3 of the guide gets a third bullet: a repository's own checks of its table (a try's `hosts` equal the repository's guard, no place names the production file, the templates name the test tenant) are rewritten against `keyrotator.toml` read with `tomllib`, and against the templates read with the repository's own parser; a helper they still need comes from the eight public names. "Checks of the table" in the drop bullet is narrowed to what `keyrotator lint` and the table's rules cover. `test_step_3_says_how_a_try_is_tested` asserts the third bullet. The archive pull request adds the bullet to the requirement's scenario in `openspec/specs/`.
- N1 to N6: settled by the implementer as the findings describe (N1: the hatch-vcs argument this repository's build really takes), each named in the pull request.

VERDICT: APPROVE
