<!-- reviewed: sha256:d71c785487c665c4 -->
# Review: 10-live-suite, round 3
Reviewed: openspec/changes/10-live-suite/{proposal.md (131), design.md (621), tasks.md (465), specs/testing/live-suite/spec.md (262), specs/core/model/spec.md (22), specs/connectors/github-store/spec.md (19), specs/connectors/deploybase/spec.md (20), specs/connectors/scalingo/spec.md (23), specs/connectors/railway/spec.md (19), specs/delivery/own-keys/spec.md (20), .openspec.yaml (3), review.md (97, round 2)}; openspec/config.yaml (61), pyproject.toml (158), docs/TESTING.md (46), scripts/validate_specs.py (158), Makefile and .gitignore (grep), tests/unit/test_ci_workflows.py (excerpts), .github/workflows (grep), docs/ARCHITECTURE.md §5.4 and §8 (excerpts), docs/VENDOR-FACTS.md §5 and §6 (excerpts). Sibling plans checked against the plan's claims: 01 core/model spec and design Decision 3; 02 design Decision 6, core/table spec (python ref, http try), core/lint spec; 05 refusals requirement and label; 06 label and `production`; 07 design holders, order and `production`; 08 design Decisions 4–11 and extras; 09 design OQ-3b/OQ-3c; 11 own-keys spec (132) and tasks 2.2–2.3. Port source: post-dualezustellung-sdk scripts/key_tool.py (`environment`/`run`, `next_name`, `belongs`, `own`, `end_by_hand`, `prune`, `guardrails_command`).
Prior round: REVISE with 2 Majors (own-keys delta modified the wrong requirement; removal folded into MODIFIED copies of four sibling requirements) and 11 Nits.

## Findings
### N1 [Nit] The Gemini `python` try's `ref` has a form 02 rejects, and it lacks a `role`
Where: design.md:418 (D17 table); tasks.md:289-290 (5.7).
Problem: Both places give `tests/live/tries.py:gemini_service_account` as the ref. 02's core/table only accepts `ref = "<module>:<name>"`, and "A `ref` of another form SHALL be a table error". Its scenario "A role nothing gives" also refuses a by-hand key's `python` try that has no `role`. Built as written, 5.7's commit makes this repository's `keyrotator.toml` fail to load, so `make lint` and 11's `test_the_repository_passes_its_own_lint` go red. The gate catches it, so the rework is small.
Required change: Write `ref = "tests.live.tries:gemini_service_account"` with its `role` and its need (`LIVE_GEMINI_PROJECT`) in D17 and 5.7.

### N2 [Nit] Only OpenRouter asserts that the provider lists the second key and not the first
Where: spec.md:165-167 ("a provider that lists its keys SHALL list the second and not the first afterwards"); tasks.md:238, 245-248, 268-293.
Problem: Only 4.1 states the `list_credentials()` assertion. 4.2, 5.3, 5.4, 5.6 and 5.7 say only "round two's prune answered `yes`". D3's `revoked <A>` line shows that the revoke call returned. It does not show that the vendor stopped listing the key: Gemini's delete is a soft delete, for example. The teardown's second listing cannot tell either, because it comes after the teardown has revoked every key of the base. No scenario covers these providers, so the coverage table cannot show the gap.
Required change: Add the 4.1 assertion to the preambles of sections 4 and 5: after round two, `list_credentials()` names the second key and not the first. The Neon role password is the exception, since it is not listed.

### N3 [Nit] A clause of "A store that runs something is restarted" cannot be asserted
Where: spec.md:114-117.
Problem: The live test cannot observe "the round exits 0 only after the restart's operation is done". That ordering is 06's guarantee, and 3.3's test passes whether or not it holds.
Required change: Make the THEN "the push prints the app's label followed by `restarted`, never `nothing restarted`, and the round exits 0", or name 06's requirement as the clause's proof.

## Previous findings
- M1 (round 2): fixed. 11's "The table has the two GitHub places" is now RENAMED and MODIFIED to three places. The copy matches 11's text apart from `live`. 11's lint requirement is untouched, and the renamed test maps to the renamed scenario.
- M2 (round 2): fixed. Each connector now has one ADDED requirement, "A removal takes out the named lines the store holds", each within 500 characters. The four sibling requirements are untouched. Task 0.1 checks that none of the titles is taken.
- N1 (round 2): fixed. D11 adds slugs of at most 8 characters and a run id with the attempt, at most 24 characters. The longest base is 49 characters, so key names stay within 60 (`next_name` uses `%Y%m%d`), within Scalingo's 64 and within PostgreSQL's 63.
- N2 (round 2): fixed. D18 re-reads the value file after each command and checks the URL password, the `private_key` and the lines of multi-line values.
- N3 (round 2): fixed. 1.6 adds the skip step together with its script.
- N4 (round 2): fixed. 3.2 asserts the Deploybase restart line and the absence of `nothing restarted`.
- N5 (round 2): fixed. A negative answer to 06's Q1 is a finding against 06, and the sandbox stays unlinked.
- N6 (round 2): fixed. A `404` counts as removed and a `403` is the refusal example. D7 says why Deploybase keeps its `404` as a failure.
- N7 (round 2): fixed. spec.md:152-153 allows `no` for the guardrail read-back.
- N8 (round 2): fixed. The runs pass `--no-cov -p no:cacheprovider` and accept exit 0 or 5, the failure lists node ids, and 8.1 extends TESTING §1.
- N9 (round 2): fixed. 7.3 queues the build through `POST /api/v1/deployments`.
- N10 (round 2): fixed. D15 step 4 reads `GET /guardrails/policies/budget` (backed by VENDOR-FACTS §6, `/guardrails/policies/{type}` with `workspace_id`). D19 names an undeleted token by id and name.
- N11 (round 2): fixed. The coverage row now names 3.1; the proposal says one restart per round; 2.5 names `AppStore`; D22 states the PR split; spec.md:29 allows the `tmp_path` files; D11, D13, D15, D19 and D20 cite ARCHITECTURE sections.

## Summary
Every finding from round 2 is resolved. These claims hold against the sources:
- `Runner` passes `os.environ` to `gh`, `neon` and `gcloud`.
- `guardrails` always asks its question.
- `belongs` filters keys by base.
- 08's dev group installs `[neon]`.
- Lint requires no `github-env-live` target.

The coverage check you asked for: the 7 delta specs hold 54 scenarios, and tasks.md has 54 rows whose capability, requirement and scenario names match exactly. Each row names a unit test, a static workflow check or a subprocess or pytester check that can fail. Two rows rely on a live run alone, `The second round replaces…` and `The earlier OpenRouter key is revoked`. Two more, `A store that runs something…` and `A role password is reset twice`, have their only test in a live run, verified in 🖐 7.10. One clause of `A store that runs something…` cannot fail even there (N3). The remaining risks are small:
- the Gemini try's ref is malformed (N1);
- five providers' revoke is shown only by its printed line, not by a re-listing (N2).

VERDICT: APPROVE
