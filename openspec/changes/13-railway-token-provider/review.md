<!-- reviewed: sha256:b73ce36c87acf77b -->
# Review: 13-railway-token-provider, round 2
Reviewed (all under /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/13-railway-token-provider/): proposal.md (95), design.md (453), tasks.md (226), specs/connectors/railway-token/spec.md (127), specs/connectors/railway/spec.md (21), specs/core/table/spec.md (25), specs/testing/live-suite/spec.md (13), .openspec.yaml (2), review.md (102, round 1). For context: AGENTS.md, CLAUDE.md, openspec/config.yaml (61), docs/TESTING.md (48, working tree), docs/VENDOR-FACTS.md L70-117 (working tree), docs/ARCHITECTURE.md L74, L82, L301 (grep only), 07's specs/connectors/railway/spec.md (262), 10's design.md D11, D13, D16, D17 and its testing/live-suite requirement list, 01's github-store spec L92, and post-dualezustellung-sdk `scripts/key_tool.py` L1257-1269, L1651-1659, L1812-1825, L2248-2284 (read, never run).
Prior round: REVISE with 5 Majors (probe table, probe outcomes, printed id, live-suite requirement, request count), 10 Nits and one question, which the owner answered B (owner probe before any code).

## Findings

### N1 [Nit] A create refused for a reason other than the token kind still reads as "closes unbuilt"
Where: design.md Decision 9, outcome table row 3 and step 1; Risks "A name Railway refuses"; tasks.md 1.1, 1.2
Problem: Step 1 uses a 59-character name whose acceptance no source states (the Risks section says so). If Railway refuses that name with `200` and `errors` for both kinds, row 3 reads it as "no one kind may make" and closes the change. The hand-over carries only the code, not the message, so task 1.2 cannot tell a name refusal from a kind refusal. The harm is bounded because that outcome returns MAX-17 to the owner, who saw the message on screen.
Required change: Add one sentence and one row. A step-1 refusal with both kinds is repeated once with a short name before it is read as a refusal of the kind. A refusal of the long name alone is a finding against Decision 10's names, not a refusal.

### N2 [Nit] Step 2 of the probe contradicts "never written down, pasted anywhere"
Where: design.md Decision 9 steps 2 and 4; tasks.md 1.1
Problem: Step 2 sends the string step 1 answered as `Project-Access-Token`, which means pasting it into GraphiQL's headers pane or a header file. With `curl`, step 1's answer also prints to the terminal. The plan does not say how the owner does this, so the owner improvises with a live token (a sandbox one, deleted in step 6).
Required change: Say how. For example: for `curl`, redirect step 1's answer into a second mode-600 file used as `-H @<file>` for step 2 and removed after step 6; for GraphiQL, paste into the headers pane and clear it. Reword "never pasted anywhere" to "never outside that session".

### N3 [Nit] Two references are stale after the renumbering
Where: docs/ARCHITECTURE.md L301 (OQ-4 row); design.md Decision 13
Problem:
- The OQ-4 row still says "13's 🖐 probe (task 3.1), recorded by task 3.2". They are now tasks 1.1 and 1.2. Task 1.2 rewrites the row later, but until then it points at the wrong tasks.
- Decision 13 says "the owner is asked to add a TESTING §1 line". docs/TESTING.md L19-21 of this branch's working tree already holds that line.
Required change: Correct the row in the planning pull request (it is outside `openspec/**`, so name it for whoever commits the docs). Reword Decision 13 to cite the TESTING §1 line.

### N4 [Nit] A 1xx or 3xx answer to the create falls in neither class
Where: design.md Decision 3; spec "A refused create changes nothing" and "A create without a readable answer names the token that may exist"
Problem: A refusal is 400-499, or below 500 with `errors`. "No readable answer" is no HTTP answer, 500 or above, or a `2xx` without a usable field. A `302` without `errors` (07 fails a redirect naming its status) is in neither, so the implementer has to choose the line.
Required change: One clause placing a status below 400 that is not `2xx` and carries no `errors`. I suggest "no readable answer", with the "may exist" line.

### N5 [Nit] `project_tokens.json` is listed as recorded but is partly built
Where: tasks.md 2.1
Problem: The `env-2` token is "added in the same shape", so the fixture is a recorded answer plus a built entry. The task groups it with the fixtures whose README line names the probe's step.
Required change: Its README line names both: the probe's step 3, and the entry built under TESTING §1's schema rule.

## Previous findings
- M1 (round 1): fixed. The probe is a GraphiQL or `curl` session (Decision 9, task 1.1) and loads no `keyrotator.toml`.
- M2 (round 1): fixed. The outcome table separates a refusal (`200` with `errors`, `401`/`403`) from a `400` or an unexpected shape, which is a design finding with a new critic round. Q4 and Q6 are on VENDOR-FACTS §3's UNVERIFIED line (L116) and in Open Questions. Residual: N1.
- M3 (round 1): fixed. Q5 is UNVERIFIED in VENDOR-FACTS §3, probe step 4 compares the `id` with the token, and an outcome row revises Decisions 4, 5 and 8 if they are equal. Tasks 2.1, 3.3 and 3.5 are Blocked on it.
- M4 (round 1): fixed. `specs/testing/live-suite/spec.md` adds the requirement with a scenario, the coverage table maps it to the `--collect-only` check and 🖐 4.2, and the archive order names 10 before 13.
- M5 (round 1): fixed. Task 3.4's Verify states two `projectTokens` reads, one create and one try, which matches key tool L2253, L2259, L2261 and L2276. The Risks bullet now counts about eight requests and up to 18 tries of `patient_probe` (L1651-1659).
- N1 (round 1): fixed. A status of 500 or above is under "no readable answer", with the scenario "A gateway error" and its test.
- N2 (round 1): fixed. The greps of 1.2, 3.1, 3.6 and 4.1 target text that is absent from ARCHITECTURE, VENDOR-FACTS and TESTING today.
- N3 (round 1): fixed. The scenario quotes 01's line (01's github-store spec L92) with `RAILWAY_TOKEN` and `production`.
- N4 (round 1): fixed. The requirement now reads "No call the `railway` store or the `railway` try makes".
- N5 (round 1): fixed. Decision 13 names the deviation and TESTING §1 L19-21 allows it. See N3 and N5 above for the wording left over.
- N6 (round 1): fixed. The variable is rejected in Decision 10 and the kind is written into the test's table.
- N7 (round 1): fixed. The probe's name is the 59-character longest name of the live test.
- N8 (round 1): fixed. There is one pull request; Decision 12 and the Workflow follow-up state the hand-off and where 4.2 runs.
- N9 (round 1): fixed. Task 3.1 adds `test_railway_token_connection_the_table_lacks` and `test_railway_token_provider_with_a_misspelt_field`, and its Verify runs both.
- N10 (round 1): fixed. Decision 5 names both failures, the delete's first, and `test_revoke_a_failed_delete_and_a_failed_list` covers it.
- Question 1 (round 1): answered B. Tasks 1.1 and 1.2 precede all code, and every dependent task is marked Blocked with its question.

## Scenario coverage check
All 23 scenarios of the four delta specs have a row in the tasks.md table, each with a matching name and a task whose Verify runs it:
- connectors/railway-token: 17 scenarios, 17 rows (tasks 3.2 to 3.6).
- connectors/railway: 1 scenario, 1 row (task 0.1, 07's test).
- core/table: 4 scenarios, 4 rows (task 3.1).
- testing/live-suite: 1 scenario, 1 row (task 4.1 by `--collect-only`; the run is 🖐 4.2, as 10's rule requires).

The extra tests the tasks add without a scenario (3.1, 3.3, 3.4, 3.5) each map to requirement text.

## Summary
Every round-1 finding is resolved. The unknowns about the vendor (Q1, Q3 to Q6) are settled by an owner probe before any code, each dependent task is Blocked on its answer, and an answer that contradicts the design forces a revision and a new critic round. The largest remaining risk is the probe's outcome table reading a create refused for a reason other than the token kind (the unverified 59-character name) as "closes unbuilt" (N1). The five nits block nothing and can be fixed when the plan is next touched; any other change to the plan voids this verdict.

VERDICT: APPROVE
