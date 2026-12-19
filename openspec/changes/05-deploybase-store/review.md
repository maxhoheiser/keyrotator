<!-- reviewed: sha256:24be6a8527a047b6 -->
# Review: 05-deploybase-store, round 4
Reviewed: proposal.md (95), design.md (541), tasks.md (266), specs/connectors/deploybase/spec.md (281), specs/core/table/spec.md (58), .openspec.yaml (2), review.md of round 3 (55). Context: openspec/config.yaml (60); AGENTS.md lines 85-194; docs/ARCHITECTURE.md (headings and its `from_key` and Deploybase lines); docs/VENDOR-FACTS.md §5 (lines 138-159); CHANGELOG.md headings; tests/unit/test_release_docs.py (its groups). From 01: design.md lines 370-409 (Decision 15) and grep for `template_path`, `templates_dir` and `template_of`; specs/core/steps/spec.md lines 11-50 and 120-301. From 02: design.md lines 200-279 (Decisions 5 and 6), grep for `shared` and `Context`, and its specs grepped for a rule on unused connections (none exists). From 10: specs/connectors/deploybase/spec.md (20), design.md call list (line 542), tasks.md Deploybase lines. Key tool (../../RES/post-dualezustellung-sdk/scripts/key_tool.py): `NothingRuns`, the `Store` protocol, `GitHubStore.restart` and `GitHubStore.holders`, `restarted`.
Prior round: round 3 gave REVISE with 1 Major (the store could not name the templates folder) and 5 Nits.

## Findings
### N1 [Nit] Decision 10's rules for 401, 404 and 429 do not fit `restart`
Where: design.md:330-335 (Decision 10), 196-198 (Decision 6).
Problem: Decision 10 says that a `404` on any path other than `/env/{envVarId}` names "the project the path names". `POST /api/v1/deployments` names no project in its path: the project is in the body, and VENDOR-FACTS says this endpoint's 404 means the project was not found. Decision 6 also says `restart` returns "any other status" as just that status, while Decision 10 gives `401` and `429` their own messages. The outcome does not change: the key tool's `restarted` prints a raised `Failure` and a returned reason the same way, as "SET, BUT NOT RESTARTED". But the implementer still has to choose which text a refused build prints. Line 334 is also a single line of about 170 characters, unlike the rest of the file.
Required change: Say that a `404` of `POST /api/v1/deployments` names the project from the body (`prj_example`). Say that `restart` uses Decision 10's messages for `401`, `404` and `429`, and Decision 6's for `403`, `422` and every other status. Rewrap line 334.

### N2 [Nit] "The Member key of the site's own key" can pass without any request
Where: spec connectors/deploybase:259-261; tasks.md:251 (its coverage row) and 4.2.
Problem: The THEN says "every request of the store carries that key as bearer, and the keychain is not read". Both clauses also hold when `verify indexnow` stops before reaching the store. The WHEN does not say the ledger records the key, and 01's `verify` sends a key the ledger does not know to `check` without asking any store. A missing template has the same effect. The scenario states no exit code, so the test can pass without the store ever using the `from_key` connection. Round 3 N1 had the same flaw and was fixed for "No step reaches the API-key endpoints".
Required change: Add "the ledger records the key" to the WHEN. Add to the THEN that at least one `GET /api/v1/projects/prj_example/env` is sent, or state the exit code.

## Previous findings
- M1 (round 3): fixed. `DeploybaseStore` now has a `template: Path` field. It appears in Decision 1, Decision 5, Decision 9's `store_of` case (`place.template_path(folder)`, the folder that 02 keeps in its `Context` from step 2), task 3.1 and task 4.1. The 4.1 loader test holds it equal to `config.template_of(".env.site")`. The failure names `template.parent.name`, as 01 Decision 15's GitHub store does, and 3.3 also tests the case of `config/templates`.
- N1 (round 3): fixed. The THEN now asserts the list request of each command, one build from `push`, one drift read from `prune`, and an exit code of 0 for each.
- N2 (round 3): fixed. Decisions 4 and 15 say that an unreadable second list names the lines written. Task 3.2 has `test_an_unreadable_second_list_names_the_lines_written`.
- N3 (round 3): fixed. Decision 10 now names the entry id for a `404` on `/env/{envVarId}`. The requirement says so, and the new scenario "An entry gone since the list" (3.2) asserts that the project is not named as unknown. 10's tasks follow.
- N4 (round 3): fixed. Decision 16 records the owner's decision on two pull requests: PR 1 is section 1 (`Part of MAX-10`), PR 2 is sections 2 to 5 (`Closes MAX-10`). Each section ends with the gate. PR 1 can stand alone, because 02 has no rule against a connection that no store uses.
- N5 (round 3): fixed. 10's call list (design.md:542) now includes `GET /api/v1/projects/{id}`.

## Summary
Scenario coverage: the specs hold 57 scenarios (46 in connectors/deploybase, 11 in core/table), and the table has exactly one row for each. Every requirement and scenario name matches the specs. Each node id is in a test class or file that its task's Verify runs (1.2, 1.3, 3.1 to 3.5, 4.1, 4.2), and each Verify names the same scenarios as the rows. Every row names a test that can fail. One of them, "The Member key of the site's own key", can also pass without the store sending any request (N2).

The revision closes every finding of round 3. The template now reaches the store by 01's only rule for a template's path, and the two-PR split leaves each PR consistent on its own. The biggest risk left is the form of `updated_at` (Q3), which the fixtures assume. It is guarded at the push and at `verify`, and the live suite (change 10) probes it.

VERDICT: APPROVE
