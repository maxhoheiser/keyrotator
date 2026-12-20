<!-- reviewed: sha256:0c121b13a51e0a66 -->
# Review: 06-scalingo, round 2
Reviewed: openspec/changes/06-scalingo/proposal.md (80), design.md (421), tasks.md (180), specs/connectors/scalingo/spec.md (292), specs/core/table/spec.md (60), .openspec.yaml (3), review.md (159, round 1).
Context: AGENTS.md (315), openspec/config.yaml (61), Makefile (88), docs/ARCHITECTURE.md (313), docs/VENDOR-FACTS.md (208), docs/TESTING.md (46); 01-core-port design.md (L40-269), specs/core/steps (L100-219); 02-toml-table-and-cli design.md (L100-279 plus grep), specs/core/table (321); 08 design.md (L90-139 plus grep); 10-live-suite specs/connectors/scalingo (23) plus grep of design.md.
hausmeister: scripts/key_tool.py (L234-256, L586-623, L1104-1142, L1250-1269, L2286-2397, L2520-2622, L2705-2736); scripts/rotate_keys.py (L536-650, L790-903, grep); tests/unit/repo/test_rotate_keys.py (L1098-1277, L2215-2376, test index).
Prior round: REVISE with 9 Majors (Verify filters, task order, the 404 port, the closed type lists, the rate limit, the `Location`, undecided interfaces, open vendor shapes, the body cap and pagination) and 6 Nits.

Coverage check you asked for: the Scenario coverage table has one row for each of the 55 scenarios (46 in connectors/scalingo, 9 in core/table). Each row names a pytest node ID. Every node ID appears in the Verify command of the task the row names, so a missing test fails that task's run. Each test's task comes after the operations its scenario uses. The three rows round 1 flagged now map to step-level tests whose THEN assertions are spelled out in task 4.2 and in Decision 15. All 30 of hausmeister's tests are accounted for: 13 keep their names and 17 are renamed or changed, as Decision 15 lists. Each appears in a Verify command.

## Findings
### N1 [Nit] The ported delete test loses its only failure-path assertion
Where: tasks.md 5.1; spec "A token is deleted by its id"; design.md Decisions 10 and 15
Problem: The spec says any status other than `204` or `404` fails, naming the token. hausmeister pinned this with the `404` assertion of `test_a_token_is_deleted_by_its_id`. Round 1 asked for that assertion to be dropped, and nothing replaces it. An implementation that counts a `403` as ended would pass every test, and `prune` would then report a never-expiring, unscoped token as revoked. TESTING §2 says a port keeps what it asserts.
Suggested: Keep the assertion with `403` (`asked to delete the token another, answers 403`). Add a scenario "A refused delete" and its row in the coverage table.

### N2 [Nit] Two SHALL clauses have no scenario and no test
Where: spec "A store reads each list once until it writes"; spec "Verify compares the value the application holds"; tasks.md 3.1, 4.2
Problem:
- "a restart SHALL do the same for the containers": `restart()` reads and remembers the containers before its `POST`. If the memory is not cleared, `prune` in the same `cycle` sees the pre-restart containers as started before `seen`, and revokes nothing. No test would catch this.
- "`get_secrets` SHALL answer the held values": no test in 3.1 calls it.
Suggested: Add a scenario "A read after a restart" (a restart, then `holders`, gives a second `GET /ps`) and a test of `get_secrets`, or drop that clause.

### N3 [Nit] One requirement overclaims, and Decision 6 undercounts prune
Where: spec "A store reads each list once until it writes"; design.md Decision 6 table
Problem:
- The requirement ends "so one step reads each list of a store at most once". But `update` plans again after `apply` (key_tool L2731-2732), so it reads the variables twice in one step, as it must.
- The `prune all` row leaves out the variable reads. `prune` proves the stores hold the newest key before it asks `holders`, so the count is 1 + 6 + 2 × (6 + r).
Suggested: Write "at most once between writes", and correct the row.

### N4 [Nit] The `scalingo` try's default role contradicts 02's wording
Where: core/table "The table declares the scalingo try"; 02 core/table "A key made by hand is tried by its try"
Problem: 02 says `role` defaults to what `bearer` or `header` names and "SHALL be given where neither does". The `scalingo` try has neither field, yet 06 defaults its role to `token`. 02's own `openrouter` try breaks the same sentence (02 design Decision 7 gives it the default `key`). Once both are archived, the two requirements disagree.
Suggested: Have 02 word the rule as "…or the default role of the try's type". In 7.1, name 02's pass-2 role check as part of registering the try, not only the `try_of` case.

### N5 [Nit] The M1 plans would add two time seams
Where: design.md Decision 3; 08 design.md Decision 3
Problem: 06 rejects a private clock because "05 and 07 may wait too". But 08 is the change that also waits, and it plans its own `sleep: Callable[[float], None]` seam with its own §13 entry. Whichever change lands second adds a second time seam to ARCHITECTURE §4 and TESTING §1.
Suggested: Name 08 in Decision 3 so that 08 takes `safety.Clock`, leaving one §13 entry.

### N6 [Nit] What counts as "does not reach" for `never`, and unchecked app names
Where: design.md Decisions 10 and 12; core/table "The table declares a Scalingo token key"
Problem:
- `never` passes on any status other than `200`. So a `429`, a `5xx` or no answer counts as proof that the token cannot reach the other side.
- Decision 12 ("every answer outside 2xx fails the call") reads as if it covered these reads too, which would turn the expected `404` into a failure. The implementer has to choose.
- Names in `reaches` and `never` go into `GET /v1/apps/{app}`, but unlike the store's `app` they have no pattern.
Suggested: State that `401`, `403` and `404` mean "does not reach", and that any other status fails the check, naming the status. Give `reaches` and `never` the `app` pattern.

### N7 [Nit] Some doc checks cannot fail
Where: tasks.md 8.1, 1.1
Problem:
- In 8.1, `grep -n "scalingo" docs/ARCHITECTURE.md` already matches §3, and `grep -n "OQ-7"` already matches today's row. The check passes with ARCHITECTURE unchanged.
- In 1.1, the single grep passes if any one of its three alternatives matches.
Suggested: Grep for text only this change adds, one grep each: `osc-secnum-fr1` in §5.2, `ScalingoConnection` in §3, `2026-12-19` on the OQ-7 row.

### N8 [Nit] The restart wait prints nothing, and the connection's own token is unprotected
Where: design.md Decisions 2 and 7
Problem:
- hausmeister printed `waiting for <app> to restart ...`. 06 polls up to 180 seconds per application, so a `push all` with review apps can be silent for minutes.
- `GET /tokens` also lists the connection's own token. If a person names it after a key's base, `belongs` claims it and `prune` revokes it, which breaks the connection.
Suggested: Print one progress line through `say` before the first poll, and fit the "ends done" scenario's printed lines to it. Have `made_by` say to name the connection's token after no key of the table.

### N9 [Nit] Implementation readiness: a missing factory, and the PR size
Where: tasks.md 2.1, 7.1
Problem:
- Task 2.1's `test_an_empty_keychain_says_where_a_scalingo_token_is_made` needs the Scalingo `made_by` text before 7.1 exists. No helper is named to build the `KeychainConnection` with that text, as 01's `openrouter_connection` does for OpenRouter.
- My rough estimate is about 480 lines of package code plus about 60 of docs, above the usual 400.
Suggested: Name the factory, for example `scalingo_connection(name, service, account, keychain, ask, clock)`. If the diff does grow past 400 lines, consider splitting the store and connection from the provider and try, with 7.1 split to match.

## Previous findings
- M1 (round 1): fixed. Each task is verified by node IDs, and the three rows map to step tests whose THEN is listed in 4.2 and Decision 15.
- M2 (round 1): fixed. The SecNumCloud scenario moved to 3.3, "Over the limit" to 4.1, and the push, exchange and "Nothing secret is shown" scenarios to 4.2. The step tests use a fake provider.
- M3 (round 1): fixed. Decision 10 decides `404` under ARCHITECTURE §6, 5.1 states the dropped assertion, and Q6 is gone.
- M4 (round 1): fixed. 02 now states an open registry (02 design Decision 5; core/table "A type is chosen among the registered types"). The no-key case is a `[probes]` entry, and the provider has its connection-type and region constraints.
- M5 (round 1): fixed. Each store reads each list once (Decision 6), the requests are counted, and the remaining case is documented.
- M6 (round 1): fixed. The last segment of the `Location` is read under the region's own base, with scenarios for a relative `Location`, another host and a missing one, and with other statuses specified.
- M7 (round 1): fixed. `ScalingoConnection.bearer()` is named, `safety.Clock` is the fourth seam with a §13 entry in 1.2, and `validate_credentials()` is explicitly not added.
- M8 (round 1): fixed. The containers, review apps, envelopes and pagination are settled with sources, and Q1 and Q2 have stated behaviour until answered.
- M9 (round 1): fixed. A further page or an unreadable answer fails, and the 64 KiB bound is argued.
- N1 (round 1): fixed (the rename table in Decision 15).
- N2 (round 1): fixed (masked, cut to 200 characters).
- N3 (round 1): fixed (the dashboard first, the CLI optional).
- N4 (round 1): fixed for the store's `app` and for names from answers. The table's `reaches` and `never` are still open, as N6 above.
- N5 (round 1): fixed (the `made_by` text, `repr` in the scenario, the reason for refusing `from_key`, the migration from the CLI login).
- N6 (round 1): fixed (BUILT fixtures and the fixtures README).

## Summary
Every round-1 finding is fixed: vendor shapes are settled with pinned sources, the interfaces and the time seam are named, task order matches the dependencies, and every scenario maps to a node-ID test that can fail. The biggest remaining risks are the gaps listed above: the delete failure path and the containers reset after a restart, both of which need a test. Separately, until the live suite answers Q1, an application without a repository link fails every push, verify and prune; that is the owner's stated choice.

VERDICT: APPROVE
