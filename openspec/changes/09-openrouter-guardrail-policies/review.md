<!-- reviewed: sha256:a1d16fadc0b54214 -->
# Review: 09-openrouter-guardrail-policies, round 3
Reviewed: proposal.md (92), design.md (375), specs/connectors/openrouter/spec.md (98), tasks.md (211), .openspec.yaml (3), review.md of round 2 (88). Context: openspec/config.yaml (61), docs/TESTING.md (46), docs/VENDOR-FACTS.md §6 (lines 160-193), docs/ARCHITECTURE.md (lines 72 and 300), AGENTS.md (lines 260-304), CHANGELOG.md (24), .pre-commit-config.yaml (77), .secrets.baseline (the plugin limits). From 10-live-suite: design.md (lines 245-329), tasks.md (lines 240-329), proposal.md (lines 10-25). From 01-core-port: specs/core/steps/spec.md (lines 86-225), specs/connectors/openrouter/spec.md (lines 140-189), tasks.md (10.1, 10.2 and the coverage rows). From 04-rotation-stages: specs/core/steps/spec.md (lines 140-179). From 11-own-review-key: design.md (lines 302-317). From 12-release-0-1-0: the dependency lines (grep). The key tool in ../../RES/post-dualezustellung-sdk: scripts/key_tool.py (`openrouter_rows`, `guardrail_of`, `OpenRouterKey.probe`, `sendable`, `recorded`, `push`, `check`, `verify`, `prune`) and tests/unit/test_key_tool.py (the `OpenRouter` fake at lines 1916-1945, the guardrails tests at lines 2340-2514).
Prior round: REVISE with 2 Majors (09's follow-up conflicted with 10's D15; push/verify/prune promised but untested) and 5 Nits; ESCALATE: human.

## Findings
### N1 [Nit] Context says `push` never runs the key's own proof, but the key tool's `push` does
Where: design.md:29-31 (Context, "What `check` does today"); compare design.md:177-178 (Decision 4, rejected alternative); tasks.md:119-122.
Problem:
- Context says "`push`, `verify` and `prune` never call `check` or the proof". The key tool's `push` reaches `sendable`, which calls `key.provider.probe(held)` (scripts/key_tool.py:1472). Decision 4's rejected alternative even says "`rotate` and `push` call it too". The design therefore contradicts itself.
- Context also says "`push` sends only a recorded key". The key tool's `push` records an unknown key on its own with `recorded(..., adopt=not by_hand)` (line 2333). Where that fails, it still sends the key with no date (lines 2341-2342).
- What the policies line promises still holds: whenever that line prints, the proof has passed, so `push`'s proof passes too. The risk is to the implementer. If they trust Context, they give the fake no answer for `push`'s `GET /key` and `GET /models/user`, and `test_push_verify_and_prune_run_and_read_no_assignment` fails on the fake's 404.

Required change: Correct Context. `push` proves the key by itself and records a key the ledger does not know; only `verify` needs the record. In 2.2's test description, say that the fake answers `push`'s two proof requests, and that `prune` lists the keys with `GET /keys`.

### N2 [Nit] "The management key cannot be read" can pass without 09
Where: spec.md:16-18; tasks.md:105; coverage row at tasks.md:194.
Problem: The WHEN never says that the ledger records the key. With an empty ledger, 01's `recorded` lists the keys through the same connection. It fails with the same line "the login keychain gives no OpenRouter management key; …" after the same two requests, `GET /key` and `GET /models/user`. A test written that way passes on 01's code alone. It never shows that the assignment read handles a missing management key. Every other mapped test can fail. I checked all 19 rows against the spec and against the test names in 2.2 and 2.3.
Required change: In the scenario's WHEN and in 2.2's test, add "whose record the ledger holds".

### N3 [Nit] Two requirement texts do not match their scenarios
Where: spec.md:21 versus spec.md:41 and design.md:233; spec.md:6 versus spec.md:12-18.
Problem:
- "Check fails an OpenRouter key whose assignment cannot be told" says that each line names "what a person does". The unreadable-row line names no action.
- "Check reads the guardrail assignment …" only says that a `legacy` row passes. Its scenarios assert two failures it never states: a key with no row, and a missing management key.

Required change: Either give the unreadable-row line an action or drop "and what a person does" for that shape. Add the no-row failure to the text of the first requirement, keeping it under 500 characters, or move that scenario to the "cannot be told" requirement.

### N4 [Nit] What `guardrails` does with an unreadable row is undecided
Where: design.md:181-192 (Decision 5); spec.md:74.
Problem: Decision 3 fails four row shapes in `check`. Decision 5 only covers rows that say `policies` and says nothing about the other three shapes in `guardrails`: no `managed_by`, a `legacy_policy_types` that is no list, and a list of all three types. With a `null` list, "the types missing from `legacy_policy_types`" is undefined. If the implementer reuses `check`'s judgement, `guardrails` stops before its question. If they skip such rows, it says nothing. No test covers either choice.
Required change: Make one decision in Decision 5, such as naming the row as unreadable under its guardrail and still asking, or failing before the question. Add one scenario or test row for it.

### N5 [Nit] Task 2.3 halts on a test 09 is entitled to extend
Where: design.md:262-263; tasks.md:153-154.
Problem: The stop condition ("Where the second asserts an exact list of requests, stop … instead of changing an assertion") covers `test_each_guardrail_is_set_through_the_connection_of_its_first_key`. 01 adds that test in its task 10.2; it is not ported from the key tool. TESTING §2's rule that a test keeps its assertion covers ported tests. 09's own requirement adds a request to this flow on purpose. Halting there turns a one-line change into a round trip with the owner and leaves 09 unfinished.
Required change: Allow 2.3 to add the guardrail's `GET …/assignments/keys` to an exact request list in that one test, and name the addition in the pull request. Otherwise, give the reason why it must stay untouched.

### N6 [Nit] The documented `key_hash` will likely fail the fixture's pre-commit check
Where: tasks.md:51-54 and 64; .secrets.baseline (HexHighEntropyString, limit 3.0); AGENTS.md:269-271.
Problem: Task 1.2 keeps the 64-hex-character `key_hash` of OpenRouter's example in the JSON fixture. A string like that is far above detect-secrets' hex-entropy limit of 3.0, so 1.2's Verify (`uv run pre-commit run --files …guardrail_key_assignments.json`) will probably fail. The 12-character literal `c56454edb818` in the test strings is close to the limit as well. The plan does not say how to answer such a finding.
Required change: State the answer as AGENTS.md "Secrets" allows it: a baseline entry for OpenRouter's documented example hash, a value that is no secret, named with its reason in the pull request. Alternatively, replace the hash with one generated at test time and drop the literal short hash from the lines.

### N7 [Nit] 2.3's CHANGELOG line does not match its Verify
Where: tasks.md:155-156 versus tasks.md:160.
Problem: The entry "`guardrails` names those keys before its question" does not contain "Guardrail Policies". The Verify `grep -n "Guardrail Policies" CHANGELOG.md` expects both lines to match.
Required change: Write the entry as "`guardrails` names the keys Guardrail Policies manage before its question", or change the grep.

### N8 [Nit] 11's vendor-call table goes stale once 09 lands
Where: 11-own-review-key/design.md:308 and 310; this change's Workflow follow-up.
Problem: 11 lists `check` as "`GET /api/v1/key` with the key; `GET /api/v1/keys` for the ledger", and `guardrails` without the key-assignment list. Once 09 is merged, `check` also reads `GET /models/user`, `GET /guardrails` and the list, and `guardrails` reads the list. This is the same kind of drift between sibling plans that round 2's M1 found with 10.
Required change: Add a follow-up bullet saying that whichever of 09 and 11 lands second updates 11's table.

## Previous findings
- M1 (round 2): fixed. The follow-up now uses 10's D15: a throwaway guardrail `keyrotator-live-probe-<run>`, and the standing guardrail is never edited. The owner chose option C, so the line names unassign and then delete. 10's D15 step 3 and 🖐 7.12 try the same two actions in the same order, which I confirmed in 10's design.md:317-319 and tasks.md:298-301. The parenthetical about the migrated policy is corrected and recorded by 1.1. 10's probe output is named as a route-2 source. Both the design and the follow-up say that the line `check` prints after an edit depends on OQ-3b.
- M2 (round 2): fixed. The new scenario "A key the ledger does not know is recorded before its assignment fails" asserts the recorded line, then the policies line, exit 1 and the ledger read back from disk. "Push, verify and prune still run" asserts that each step exits 0. Both are mapped in the coverage table, and Decision 4 pins the order.
- N1 (round 2): fixed. Decision 7 covers 01's added test, the Verify allows its setup lines, and Decision 5 reads each list through its guardrail's connection. The stop condition is the new N5.
- N2 (round 2): fixed. The new module imports `OpenRouter` and `Sent` from `tests.unit.test_openrouter` and no `Test*` class, and a collect-only Verify checks this.
- N3 (round 2): fixed. 1.2 is a Blocked task. The fixture has one form, the JSON page, its README entry names the source, and each field to replace is named.
- N4 (round 2): fixed. Route 2 requires a `policies` row that lists model availability, and 1.2 stops on a different spelling.
- N5 (round 2): fixed. The contradictory row fails as unreadable, the test is parametrized over the four shapes, and the line for every type is spelled out.

## Summary
All round-2 findings are fixed. The plan now matches 10's D15 exactly, and the record-before-assignment order is pinned by a test that can fail. On the coverage table: all 19 scenarios map to tests named in 2.2 and 2.3, and each can fail except "The management key cannot be read", which needs the ledger to hold the key (N2). The biggest remaining risk is outside the plan's text. Section 2 stays blocked on OQ-3a until a sandbox recording exists, and 2.3 may stop on 01's added test (N5).

VERDICT: APPROVE
