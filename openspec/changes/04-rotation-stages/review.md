<!-- reviewed: sha256:884d34985014080a -->
# Review: 04-rotation-stages, round 4
Reviewed: proposal.md (134), design.md (622), tasks.md (328), specs/core/ledger/spec.md (88), specs/core/steps/spec.md (259), specs/connectors/openrouter/spec.md (32), specs/connectors/basic-providers/spec.md (80), .openspec.yaml (2), review.md of round 3 (85). For context: openspec/config.yaml (60), AGENTS.md (lines 85-124), docs/TESTING.md (45), docs/ARCHITECTURE.md (grep of §1, §7, §12, §13), docs/VENDOR-FACTS.md and CHANGELOG.md (grep). From 01-core-port: specs core/ledger (53), connectors/basic-providers (151), connectors/openrouter (229), and the four core/steps requirements 04 modifies. From the key tool in ../../RES/post-dualezustellung-sdk: scripts/key_tool.py (lines 1044-1058, 1555-1899, 2160-2440, 2500-2669) and tests/unit/test_key_tool.py (lines 40-249, 875-897, 955-1029, 1620-1706).
Prior round: REVISE with 1 Major (Decision 6's drop rule erased the store times `since` reads) and 8 Nits.

## Findings

### M1 [Major] `push` dates a store on `files_version` even when it set a different version there
Where: design.md Decision 1, the `saw` bullet (lines 145-147); Decision 2, row "`push`, `update`, `push <place>`" (line 180); Decision 12, lines 508-510 ("a version is dated only while the files hold it"); key_tool.py:2333-2342 and 2379 (the `push` that 01 ports unchanged).
Problem: When `recorded` fails, the key tool's `push` keeps going for every key not made by hand. It prints "the ledger proves no store holds it", sets `since = ""` (so a GitHub store counts as unproven), sets the store after a yes, and then calls `ledger.saw(name, store.label, again=True)`. In 04, `saw` always dates `files_version`, and that is the version the ledger names, not the one the store just received. Take a listed key or a secret made here with ledger state [A `current`, B `previous` (given up), pushed to `ci` at t1]:
1. Someone restores the files to B, a case Decision 12 itself names ("or restored a file").
2. `push api` sets `ci` to B at t2 and dates `ci` on **A** at t2.
3. The files go back to A. `since(api, ci)` is t1+1s, and GitHub's date t2 is later, so `verify api` reports "ok, held by … ci".
4. `prune` then revokes B, or for a secret made here forgets it, while `ci` still serves B.

This is round 3's failure reached by a different path. It also breaks the ledger SHALL "per store, since when that store is known to hold it" and the premise at lines 508-510. No scenario covers it.
Required change: Where `push` sets or proves a store and the files hold a version the ledger knows other than `files_version`, date that version (the one whose digest matches the value pushed), never `files_version`. Give `saw` the version, or its digest, to date. State this in Decision 1 and Decision 2. Add a scenario and a test: the files hold the given-up B, `push api` sets `ci`, the files hold A again; `verify api` exits 1 naming `ci`, and the ledger dates `ci` on B. A key the ledger does not know at all stays as in the key tool; you can say that in one sentence.

### M2 [Major] The tests of Decision 12's store times cannot fail, or fail on correct code
Where: tasks.md 3.4, lines 146-149 (clock `LONG_AGO` for the pending push) and lines 158-169; specs/core/steps lines 146-152 and 232-234; test_key_tool.py:52-54 (`BEFORE` 2000-01-01, `AFTER` 2999-01-01, `LONG_AGO` 2026-01-01) and 93/114 (the fake dates a secret with `clock`).
Problem: The ledger stamps times with the real clock in whole seconds.
- `check` writes A's `written` at the real time of the run, which is later than 2026-01-01. A secret set at `LONG_AGO` is therefore older than A's `written` too, so it fails the key tool's own test (from `written`) with or without `since`.
- **"Pushed, then given up"** (`test_a_store_that_held_a_given_up_key_is_proven_anew`): every assertion passes with no `since` at all ("verify exits 1", "prune revokes nothing", "push again, then verify exits 0").
- **"A pushed, given-up key no longer listed"** (`test_prune_keeps_a_given_up_key_openrouter_no_longer_lists`): "verify exits 1 naming ci" also passes if B had been dropped, which was round 3's defect. Only its "the ledger keeps the given-up version" assertion can fail.
- **Same-second runs:** a unit test's steps usually run within one second. Then B's store time equals A's `written`, the "later than" in `since` is false, and `since` is A's `written` even with better clocks.
- **"Proven by its value after a give-up"** (`test_a_store_proven_by_its_value_is_dated_anew_after_a_given_up_key`): within one second `since` does not move, so `saw` does not re-date, or re-dates to an equal stamp. "dates ci on the current version later than on the given-up one" then fails on correct code, which invites a code change.
- **Push skipped:** a test that first pushes A at the default `AFTER` makes `push` report that `ci` "already holds" the key, and B is never set.

Required change: In 3.4, date the versions apart through the ledger (TESTING §1 forbids patching the clock):
- Use `age(root, "api", BEFORE)` on A before `rotate`, push B at `LONG_AGO` (between A's `written` and B's store time), and use `AFTER` only for the push after the give-up. Push nothing at `AFTER` before B's push.
- In the value-store test, also set `ci`'s times on A and on B to fixed past times, so that `since` passes A's `written` and the re-date to now is strictly later.
- State for each of the three tests that it fails without `since`, or without `saw`'s re-date.

### M3 [Major] `recorded` orders versions by `written` with no rule for equal times, and a ported test depends on the choice
Where: design.md Decision 12, lines 481-490 ("tells two cases apart by `written`, not by place"); Decision 2, rows at lines 176-177; tasks.md 3.4, lines 141-144, 157 and 171-173; test_key_tool.py:883-897.
Problem: The ported `test_a_new_key_in_the_files_is_the_next_record_and_an_earlier_one_again_is_refused` records both tokens in the same second and asserts "the files hold <first> again, which <second> replaced". Task 3.4 requires it to pass unchanged.
- Read "written before" as strictly earlier, and that ported test fails.
- Read it as "not later", and `test_check_names_a_given_up_version_the_files_hold` fails instead: A is recorded by `check` and B by `rotate` in the same second, so it gets "again, which A replaced" where it expects "given up for".

The implementer has to choose a tie rule and re-date one test, and the plan says neither. Position needs no tie rule: Decision 1 keeps versions oldest first, `note` appends, and `give_up` and `promote` keep places. So position relative to `files_version` is exactly the order in which versions went into the files. This is not the "last one is the files' version" reading that Decision 1 (lines 152-155) and Decision 10 rule out.
Required change: Decide by position relative to `files_version` (before it: "again … replaced"; after it: "given up for"). Alternatively, keep `written`, state that an equal time counts as earlier, and have the given-up test date B after A through the ledger. Say which in Decision 12 and in task 3.4.

### N1 [Nit] `verify` of a key without a store promotes without comparing the files
Where: specs/core/steps lines 180-183 and 193-195; tasks.md 3.3, lines 112-114; key_tool.py:2508-2511 (returns "no store, its file alone holds it" before it reads files or ledger).
Problem: Nothing says that `verify` checks that the files hold the pending version before it promotes. Read literally, a `.env.test` restored to A makes `verify` promote B. After that, `rotate` no longer gives B up (it is `current`), and `check` names A as held "again".
Required change: State that `verify` of a key without a store promotes only where the files hold the pending version (`recorded`, `adopt=False`), and otherwise fails with `recorded`'s sentence.

### N2 [Nit] The kept key of a listed `prune` is undefined, or misleading, when the files' version is not listed
Where: design.md Decision 12, lines 494-501; specs/core/steps lines 61-65 and 197-201; key_tool.py:2599-2608 (`needed(key, root, mine[-1])`).
Problem: The scenario "A pending version it does not list" covers one listed key only.
- With two or more listed keys and the pending B not listed yet (a lag the plan treats as possible), the kept key is the current A. `needed` then fails with "the files hold B, not … A" even if every store holds B, which contradicts "make it current where every store and copy is proven".
- Where every listed key is `previous` (for example, the current one was deleted at the provider by hand), no kept key exists and `needed` has no argument.

Required change: Say that in both cases `prune` ends nothing and fails, naming that the provider does not list the files' version (yet), and that `prune` should be run again once it does.

### N3 [Nit] Likely over the one-PR size guide
Where: tasks.md line 12 ("One pull request").
Problem: Estimated non-test lines:
- `ledger.py`: about 150-200 (version 2, refusals, migration, the `.v1` copy, the new API).
- `steps.py`: about 200-250 (rotate's checks, the try and the give-up, `recorded`'s sentences, promotion in verify and prune, the keep rule, `drop`, the propagation time, list).
- `model.py` and `openrouter.py`: about 40.
- ARCHITECTURE §6, §7, §12 and five decision-log entries.

That is well above about 400.
Required change: Either split the work (for example 2.1-2.2, the ledger and the migration, as one `Part of MAX-8` pull request, and section 3 as the closing one), or record that it stays one pull request and why.

## Previous findings
- M1 (round 3): fixed in the plan. Option C is in Decision 6, the requirement "prune forgets a version only once it revoked it" and the scenario "A pushed, given-up key no longer listed". Its test's `verify` assertion cannot fail as set up (M2), and `push` reopens the same failure (M1).
- N1 (round 3): fixed. The SHALL now says "other than the one it says they hold", and Decision 2 has the two rows split by `written` (see M3 for ties).
- N2 (round 3): fixed. 408 and 429 are `Unanswered` on either call, 403 and 5xx on the models call are classed, and the test has the 429 cases.
- N3 (round 3): fixed as asked, but with `LONG_AGO` the test passes without `since` (M2).
- N4 (round 3): fixed. The exit code is added, the unlisted pending case is a scenario, and 4.1's grep of `test_it_holds_a_digest_and_never_the_key` does not match docs/TESTING.md today.
- N5 (round 3): fixed. MODIFIED block with the scenario "A given-up renewal".
- N6 (round 3): fixed. A key renewed in place names `rotate <key> --force`.
- N7 (round 3): fixed. Decision 4 says "delete, not disable".
- N8 (round 3): fixed in the design. Its test needs dated times (M2).

## Questions
1. Which version does `push` date when the files hold a version other than `files_version` (M1)? Options: A) the version whose digest the pushed value matches; B) none at all.
2. How does `recorded` tell an earlier version from a given-up one (M3)? Options: A) by position relative to `files_version`; B) by `written`, an equal time counting as earlier.

## Summary
On the coverage question: specs/ holds 74 scenarios (ledger 12, steps 43, openrouter 4, basic-providers 15), and the table has 74 rows. Each row's capability, requirement and scenario name matches the spec. Each test is named in its task's list and selected by that task's `-k` filter (3.7's `list` filter also picks three tests of 3.2 and 3.3 whose names contain "list"; this is harmless).
- **Cannot fail:** "Pushed, then given up" (the whole test) and "A pushed, given-up key no longer listed" (its `verify` assertion).
- **Fails on correct code within one second:** "Proven by its value after a give-up".
- **Depend on the undecided tie rule:** "The current version again while one is pending", "A version given up in the files", and 01's ported test.
- **Not covered:** `push`'s dating path (M1) has no scenario.

Option C cleanly removes round 3's defect. The biggest risk is that the store times Decision 12 relies on can still be written to the wrong version by `push`, and that the tests meant to pin them pass whether or not `since` exists.

ESCALATE: human
VERDICT: REVISE

## Owner decision

2026-12-20, the owner: the plan is approved as reviewed above, with these answers and duties. The plan files stay as the critic read them; the build meets each duty, and its pull request names the test or the change that meets it.

Answers:
1. Question 1 (M1): A. Where `push` sets or proves a store, it dates the version whose digest the pushed value matches, never `files_version` by default. A key the ledger does not know at all stays as in the key tool.
2. Question 2 (M3): A. `recorded` decides by position relative to `files_version`: a version before it is "again, which … replaced", a version after it is "given up for". No tie rule on `written` is needed.

Duties of the build:
- M1: `saw` takes the version (or its digest) it dates. Decision 1 and Decision 2 are read with this answer. Add the test M1 asks for: the files hold the given-up B, `push api` sets `ci`, the files hold A again; `verify api` exits 1 naming `ci`, and the ledger dates `ci` on B.
- M2: in task 3.4, date the versions apart through the ledger, never by patching the clock: `age(root, "api", BEFORE)` on A before `rotate`, push B at `LONG_AGO`, use `AFTER` only for the push after the give-up, and push nothing at `AFTER` before B's push. In the value-store test, set `ci`'s times on A and on B to fixed past times. Each of the three tests M2 names is shown to fail without `since`, or without `saw`'s re-date (a RED run named in the pull request).
- M3: the ported test of 01 and `test_check_names_a_given_up_version_the_files_hold` both pass unchanged under the position rule.
- N1 and N2: settled by the implementer as the findings describe, each named in the pull request.
- N3: the change may land in two pull requests; the first says `Part of MAX-8`, the last `Closes MAX-8`.

VERDICT: APPROVE
