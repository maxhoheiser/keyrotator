<!-- reviewed: sha256:2cd3ea0709d83e6f -->
# Review: 08-neon-logfire-gemini, round 4
Reviewed: openspec/changes/08-neon-logfire-gemini/{proposal.md (118), design.md (720), tasks.md (434), specs/connectors/neon/spec.md (324), specs/connectors/logfire/spec.md (164), specs/connectors/gemini/spec.md (103), specs/core/table/spec.md (117), specs/core/safety/spec.md (26), review.md (round 3, 83), .openspec.yaml (3)}. Repository files: openspec/config.yaml (61), scripts/validate_specs.py (158), docs/TESTING.md (46). Sibling plans: 04 design.md (L160-529, headings, grep for `08` and `rotate_credentials`), 04 tasks.md (L70-119), 04 specs/core/steps/spec.md (L15-139), 04 proposal.md (grep); 02 design.md (grep for `dispatch` and `Clock`), 02 tasks.md (L425-443), 02 specs/core/table (requirement titles); 01 design.md (L43-77, headings, grep). Requirement titles of 05 to 07 checked for collisions. hausmeister: scripts/rotate_keys.py (L295-454, L457-536, L1130-1166), scripts/key_tool.py (`patient_probe` L1651-1659), tests/unit/repo/test_rotate_keys.py (L7044-7074, plus a grep of the test names).
Prior round: REVISE with ESCALATE. One Major (a pending role password had no scenario or test, and 04's way out was keyed to `rotate_credentials`) and 7 Nits.

## Findings
### N1 [Nit] Decision 12's "ended at its service" line for a role password is claimed but not tested
Where: design.md:330-335; tasks.md:161-164 (3.4); 04 specs/core/steps/spec.md:118-134; 04 design.md:471-479.
Problem: This is the same pattern as round 3's M1, on the other branch. Task 3.4 says a `NeonRolePassword` counts as a provider that renews in place "wherever 04 tells such a provider apart (the row and its Decision 12 sentence)". The new test pins only the row. 04 proves its Decision 12 scenario ("A key renewed in place whose files hold the current key again") with `Own`, which has `rotate_credentials`. If the role password falls into 04's generic branch, it gets "given up; `prune <key>` ends it". The files then hold a password Neon has already ended, and the line should name `rotate <key> --force`. The impact is wording only.
Required change: Add a test to 3.4, or a scenario with its coverage row. The case: the files hold the current password again beside a pending one, and `rotate db-x` runs. Expected: the version becomes `previous`, the output says the files may hold a password Neon no longer accepts and names `rotate db-x --force`, and no `neon` command ran. Otherwise drop the claim from 3.4.

### N2 [Nit] "No `FATAL:` line means no server answered" is recorded nowhere
Where: design.md:193-196, :603; specs/connectors/neon/spec.md:306, :321-323; hausmeister rotate_keys.py:1138-1156.
Problem: hausmeister's `postgres_reason` uses `FATAL:` only to pick which line to report. It never uses it to decide whether a server answered. Neon's proxy is known to answer some refusals with `ERROR:` (Neon's connection-errors page shows `ERROR: password authentication failed for user …`; to be checked). The rule would call such a refusal `Unanswered`. No step reads a role password's `Unanswered` (design.md:612-614), so behaviour does not change. But the spec states a classification ("no server answered") that the code would not make.
Required change: Pick one:
- Have 1.1 (Neon's connection-errors page) or 🖐 1.2 (a wrong password against the sandbox branch) record the text Neon sends, and classify on what follows `failed:` (`FATAL:` or `ERROR:`).
- Word the requirement as the rule it implements and name the limit under Risks.

### N3 [Nit] Row 370 proves only half its THEN
Where: tasks.md:90-92 (2.2), :150-151 (3.3); coverage row tasks.md:370.
Problem: The scenario has two parts:
- The first part, a closed port giving `Unanswered`, is proven by the real `sign_in`.
- The second part, a `FATAL:` refusal that is no `Unanswered`, is proven only by `nothing_answered` returning false, plus a fake that raises a plain `Failure`.

The branch of the real `sign_in` that builds the plain `Failure` never runs. A `sign_in` that always wraps in `Unanswered` would pass every listed test.
Required change: Mirror `listing_of`. Give `sign_in` a pure `refusal_of(error, parameters) -> Failure`. Test it on a constructed `psycopg.OperationalError` with a `FATAL:` line (plain `str` argument) and one without (`Unanswered`), both without a parameter value.

### N4 [Nit] "Refutes" contradicts the project-key scenario, and the mixed cases have no test
Where: design.md:601-602, :278-279; specs/connectors/neon/spec.md:304-319; hausmeister rotate_keys.py:445-452.
Problem: Three related gaps:
- Decision 17 defines refutation as "its project answering other than `200`, one in `never` other than `404`". Read literally, that includes 5xx and no answer, so scenario 3 (a `never` project answering `502`) would count as refuted.
- No scenario pins a mixed case: one read unanswered while another refutes (`project-1` `503` while `project-2` answers `200`).
- For storage, hausmeister proved a pair on any `ClientError` at a foreign endpoint, and returned at the first foreign endpoint that did not answer. 08 now makes a foreign `failed` an `Unanswered`, and "unless another listing refutes" implies walking on past it. Neither change is stated as a change or tested.

Required change:
- Write "a status below 500 other than `200`" and "… other than `404`".
- State whether a `silent` or `failed` foreign endpoint stops the walk.
- Add one mixed case each to `test_a_project_key_neon_does_not_answer_is_unanswered` and `test_a_listing_that_could_not_be_made_is_unanswered`, including a foreign `failed`.

### N5 [Nit] 08 counts 408 and 429 as refusals, unlike 04's OpenRouter try
Where: design.md:592-621; 04 design.md:287-290.
Problem: 04 reasons that "a timeout, a rate limit … and a fault of the service say nothing about the key". 08's rule covers only no answer and 500 or above. So a rate-limited try of a pending, unlisted Neon, Logfire or Gemini key gives the version up, and the next `--force` issues another key. 04 accepts that cost, but the two rules now disagree without a stated reason.
Required change: Either count 408 and 429 as `Unanswered` (one more case in each Unanswered test), or add the reason under Decision 17's *Rejected* (see Question 1).

### N6 [Nit] Two sentences of the Context are stale
Where: design.md:39-41, :10-11; 04 design.md:193-196, :222, :242, :471-472; 04 proposal.md:36, :102; 04 tasks.md:242; 01 design.md:52-54.
Problem:
- "04's plan still names '08's `rotate_credentials`'" is no longer true: 04 now names `steps.reset` everywhere it mentions 08.
- `confirmed` is in `safety.py` and `url_with_password` in `model.py` (01's layout), not in "`steps.py`, `files.py` and `ledger.py`".

Required change: Drop or correct the 04 sentence, and name the right modules.

### N7 [Nit] Decision 14's "what changes, and nothing else" leaves out 04's API
Where: design.md:347 versus :516-547; 04 design.md:377-391.
Problem: Ported role-password tests that set up a known password call 01's `note(key, record)` and read `current`. 04 makes the stage required and renames `current` to `files_version`. Decision 7 mentions the rename, but Decision 14's closed list, which the tasks cite as the rule for ported tests, does not.
Required change: Add an item to Decision 14: set-ups pass `"current"` to `note`, and reads use `files_version`, as 04's Decision 9 does for 01's tests.

### N8 [Nit] Pull request B's first task runs a test that pull request A adds
Where: design.md:573-574; tasks.md:54-55 (1.1 adds `test_vendor_fixtures.py` and the README format), :217 (5.1), :282 (8.1).
Problem: Decision 15 says "B and C need the change's dependencies … not A". But 5.1 and 8.1 verify with `tests/unit/test_vendor_fixtures.py` and follow 1.1's README format. Branched from `main` before A merges, B has neither.
Required change: State that B and C branch from `main` after A merges (or stack on A).

## Previous findings
- M1 (round 3): fixed.
  - Decision 7 (design.md:320-337) puts the route after 04's file checks and pending check, assigns the role password to 04's row "none: `push` and `verify` are the way out", and rules out 04's Decision 6 try (`listed = False`).
  - The new requirement "A pending role password is not reset again" (neon spec L224-232) has its scenario, its test in 3.4 (L175-180) and coverage row 355.
  - 04 itself now lists the role password in that row and in its route order (04 design.md:222, :242).
- N1 (round 3): fixed: "02's `safety.Clock`" (design.md:20-21, proposal.md:57).
- N2 (round 3): fixed: the deviation and its reason are in the decision-log entry (design.md:708-711) and in task 4.1 (L200-201).
- N3 (round 3): fixed: `rows: … | None = None` (design.md:436).
- N4 (round 3): fixed: 19 sign-ins per line are asserted (spec L220-222, task 3.4 L172-174). This matches key_tool.py's `patient_probe`: 18 pauses, 19 probes.
- N5 (round 3): fixed: two relative planted sources, planted as `providers/neon.py` (design.md:146-155, task 2.2 L96-100).
- N6 (round 3): fixed: Decision 17 settles `Unanswered` for every probe and try and `None` for every revoke. Each has a test in 3.1, 3.2, 3.3, 6.2, 6.3 or 8.3.
- N7 (round 3): fixed: Google's reason alone proves a limited key (Decision 11). 8.1 records the reason, and 8.3 is **Blocked:** on 🖐 8.2 while it is UNVERIFIED.

Scenario coverage: the specs hold 116 scenarios (53 neon, 27 logfire, 14 gemini, 18 core/table, 4 core/safety). The table has 116 rows, and every requirement and scenario title matches its spec. Every row names one of two kinds of test:
- a new test named in a task's Verify (for Gemini, the coverage table together with 8.3's "the scenarios of every connectors/gemini requirement");
- a hausmeister test that exists under that name (spot-checked).

The `-k` filters of 3.1, 3.2, 3.3, 6.2, 6.3 and 8.3 match the table tests the rows name. Every mapped test can fail, with two exceptions:
- row 370's second half is proven only indirectly (N3);
- row 341's "nothing was sent" holds by construction (reading `client.meta`), not by an assertion.

## Questions
1. Should 08's probes and tries treat 408 and 429 as `Unanswered`, as 04 does for OpenRouter? Options: A) yes, both; B) no, only no answer and 500 or above.

## Summary
The round-3 Major is fixed at the root: the role password's route sits after 04's checks, 04 and 08 now agree on its way out, and a test pins that no second reset happens while a pending password is in the stores. The extras mechanism, the seams and the coverage table hold. The remaining risk is small: a few classifications are stated more confidently than they are tested or sourced (Neon's refusal text, mixed unanswered and refuting reads, 04's Decision 12 line for a role password), and none of them changes what a step does to a key.

VERDICT: APPROVE
