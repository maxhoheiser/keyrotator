<!-- reviewed: sha256:f1554f2938c9a6f3 -->
# Review: 07-railway, round 4
Reviewed: openspec/changes/07-railway/proposal.md (80), design.md (429), tasks.md (215), specs/connectors/railway/spec.md (263), specs/core/table/spec.md (47), .openspec.yaml (3), review.md (99, round 3). For context I read:
- openspec/config.yaml (61);
- 02: design.md L205–294, plus greps for `Clock`, `Seams`, `cli.console`, `envs` and `store_of`;
- 10: design.md L1–100, L185–209 and L440–529; tasks.md L150–319; specs/connectors/railway/spec.md (19); plus greps for `Q6` and `07`;
- 01: design.md L240–264, specs/core/connections/spec.md L50–68, plus greps for `ask`, `Answer` and `headers`;
- docs/VENDOR-FACTS.md §3 (greps);
- hausmeister scripts/key_tool.py: `ask`, `Answer`, `lowered`, `json_object` and `moment`.

Prior round: REVISE with 1 Major (07 claimed it might add the clock, which 02 now delivers, and task 2.1 named `cli.main` as the place that fills it) and 3 Nits.

## Findings

### N1 [Nit] Migration Plan says 10 holds a MODIFIED copy of 07's push requirement, but it does not
Where: design.md L394–398
Problem:
- The Migration Plan says "10 holds a MODIFIED copy of 07's 'A push sets every line in one upsert that deploys nothing'; 10 copies it again from 07's archived spec at its own apply", and "This revision leaves that requirement's text as it was."
- 10 on disk does neither. 10's design L196–203 explicitly rejects MODIFIED copies of 05/06/07's push requirements.
- Instead, 10 has an ADDED requirement "A removal takes out the named lines the store holds" in `specs/connectors/railway/spec.md` L5. 10's D21 (L481–487) copies only blocks of 01 and 11.
- The claim is harmless for the code, but it tells a 07 implementer that it must not touch that requirement, which no longer holds.

Required change: Say instead that 10 ADDs a requirement to `connectors/railway`, which refers to 07's failure rule. 10 is therefore archived after 07, and no block of 07 is copied.

### N2 [Nit] `safety.ask` lower-cases header names, so the 429 line can lose both of its parts in production while the tests pass
Where: design.md Decision 8 L230; spec L210–215; tasks.md 3.4 L106–112
Problem:
- 01 ports the key tool's `ask` unchanged except for the opener. It answers `lowered(response.headers)` (key_tool.py L606–615), so the store sees `x-ratelimit-limit` and `retry-after`, not the mixed-case names the design and spec spell.
- A store that reads `headers.get("Retry-After")` would pass a fake `ask` that answers mixed-case headers. In production the same store would always print "Railway's rate limit is used up at <operation>", which breaks the requirement's "each where Railway sends it".

Required change:
- In Decision 8, state that the headers are read in lower case, as `safety.ask` hands them.
- In the header text of tasks.md (or in 3.4), state that the fake `ask` answers header names lower-cased, as `safety.ask` does.

### N3 [Nit] "An empty keychain" is tested in 2.1, where "nothing is sent" cannot fail
Where: tasks.md 2.1 L58–60; coverage row L171; spec L43–45
Problem:
- In 2.1, every store operation is a stub that raises before any token is read. So `test_keychain_an_empty_keychain` can only call the connection's `secret()` directly.
- Its THEN clause "and nothing is sent" is then true by construction, and it stays so after 3.1 adds the request path.
- The message part can fail; the no-request part never can.

Required change: In 3.1, extend the test, or add one, so that it runs `verify` on a place whose keychain is empty. Assert the missing-item line and that the fake `ask` recorded no request. Keep the coverage row pointing at the test that runs `verify`.

### N4 [Nit] Which name "using the connection <name>" prints, and Decision 9's "every failure names the connection"
Where: design.md Decision 9 L250 and L255; Decision 8 L236–237; spec L45, L178 and L194; tasks.md 2.1 L42–45
Problem:
- 01's `KeychainConnection.secret()` builds "the login keychain gives no {name}; …" (01 design L259–261). 07's missing-item line therefore needs `name` = "Railway token".
- The failure rows print "using the connection railway", which is the table key.
- Decision 9 says the connection is "`KeychainConnection` with `token_type` beside it". Neither it nor task 2.1's field list says where the store gets the table key.
- Separately, Decision 9 says "every failure of a store call names the connection (Decision 8)". Decision 8's rows for no answer, an answer that cannot be read and `429` do not name it.

Required change:
- Say where the table key comes from, for example the `railway` connection model holds it beside the `KeychainConnection` and `token_type`, and `store_of` hands it to the store.
- Narrow Decision 9's sentence to the two status rows.

### N5 [Nit] A `createdAt` that is not a string crashes `prune` instead of failing
Where: design.md Decision 7 L199–200; tasks.md 3.3 L95–98
Problem:
- `ledger.moment` catches only `ValueError`. `datetime.fromisoformat` raises `TypeError` for a number or `null`.
- "A `createdAt` that `moment` reads" therefore lets a non-string reach `moment` and raise a traceback rather than a `Failure`. 01's `prune` turns only a `Failure` into a reason.
- It is safe in direction, since nothing is revoked, but it contradicts "fails (Decision 8)".

Required change:
- Say "a `createdAt` that is a string `moment` reads".
- Add a non-string `createdAt` case to the parametrized `test_holders_an_entry_without_an_id_or_a_status`.

### N6 [Nit] How the test of "A service place" proves the pause comes before the redeploy
Where: tasks.md 3.6 L126–127; spec L67–69
Problem:
- The fake clock records pauses and the fake `ask` records requests. Two separate recorders cannot show order: a store that sleeps after the redeploy passes a test that only counts one pause of 2 seconds.
- That order is what puts the push's own deployment past `seen` plus one second. Without it, `holders` would name that deployment as from before, and every Railway `prune` would wait until a manual redeploy.

Required change: Have the fake `ask` record the fake clock's `now()` with each request. Assert that the redeploy's time is at least 2 seconds after the upsert's, and that the one pause lies between them.

### N7 [Nit] 10's 7.13 still writes a "finding against 07" only for Q4 (round 3's N1, half fixed)
Where: 07 design.md Risks L356–361; 10 tasks.md 7.13 L305–306 (against 10 design.md L526 and proposal L122, which are fixed)
Problem:
- 10's Q6 row now carries the replaced-deployment part, but 7.13's sentence still reads "a 'no' for 07's Q4 is written … as a finding against that change". 07's Risk states that 7.13 does this for Q6 as well.
- Also, a bound failure that names the earlier deployment has two other causes: the new deployment failed to build, or it took longer than 15 minutes. Reading every such failure as Q6 "no" could record a false finding against 07.

Required change:
- Extend 7.13's sentence to "or a 'no' for the replaced deployment of 07's Q6".
- In 10's Q6 row, qualify the bound case with "where the new deployment is SUCCESS".

## Previous findings
- M1 (round 3): fixed.
  - The proposal (L16–17, L44–46), the design's Context L14–17 and Decision 12 (L297–323), and the tasks header (L3–5) now name 02's Decision 6 and task 2.1 as the clock's source, with `cli.console` alone filling `SystemClock()`.
  - Task 2.1 adds nothing to `safety`, `Seams` or `cli`.
  - 10 L7 and L11 name 02 and "the table's clock".
- N1 (round 3): partly fixed. 10's Q6 row (L526) and proposal L122 carry the REMOVED part; 7.13's sentence does not (this round's N7).
- N2 (round 3): fixed.
  - Decision 8 (L238–240) and the spec (L173) leave out a code equal to the token.
  - The scenarios "A code that is the token" (L188–190) and "A token Railway echoes as the code" (L242–244) are new, with coverage rows L196 and L205.
- N3 (round 3): fixed. Tasks 3.3, 3.4, 3.6 and 4.1 add parametrized or named tests for an entry without an id or a status, an upsert or redeploy without its field, each missing rate-limit header, and an `account` token.

## Summary
I checked the Scenario coverage table as asked, and it is complete:
- all 48 scenarios (41 in connectors/railway, 7 in core/table) map to a named pytest node;
- each node appears in the Verify of the task its row names;
- each asserts its THEN, so it fails when the behaviour is missing. The exceptions are the "nothing is sent" clause of "An empty keychain" (N3) and the order of the pause (N6), which the named tests do not yet pin.

The clock now comes from 02 alone, and `holders` stays fail-safe against every outcome of Q6. Failures never echo a message, a value or the token. The biggest remaining risk is small: header case and pause order are not pinned (N2, N6), so a test could pass on an implementation that misbehaves against real Railway.

VERDICT: APPROVE
