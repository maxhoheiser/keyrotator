## Why

The unit suite proves every step against fakes fed with the vendors' documented answers (docs/TESTING.md §1, §2), so
nothing proves that a call reaches a real API as written, and several plans leave a question that only a real call
settles: whether a Deploybase `PATCH` moves `updated_at` and whether a default-branch build goes live without a promote
(05, Q3 and Q2); what Scalingo answers for the review apps of an application without a repository link and whether it
issues a token for the connection's bearer (06, Q1 and Q2); whether a Railway redeploy reads the variables upserted
without a deploy, on which `prune`'s safety rests, what an upsert does to a sealed variable, the order and page size of
`deployments` and the calls a project token may make (07, Q4 to Q6), and whether Railway's token mutations can be
called at all (OQ-4, which MAX-17's token provider waits for); every shape of the extras `[neon]`, `[logfire]` and
`[gemini]`, which 08 records as UNVERIFIED where no official page states it (08's open questions), Neon's Object
Storage credentials being a private beta; and what OpenRouter shows of a guardrail whose policy was edited in its
dashboard (09, OQ-3b and OQ-3c). A store built on a wrong answer passes all of its unit tests and fails at its first
real push. ARCHITECTURE D5 and TESTING §3 promise an on-demand live suite against sandboxes, and 12 enables `v0.1.0`
only after TESTING §3 records a green live run against every sandbox (`delivery/releases`). Nothing of it exists: no
`tests/live/`, no marker, no workflow, no template of the sandbox values, and no store can take a line out again, which
every live test must do to leave its sandbox as it found it.

Board step **10** (`10-live-suite`, Linear **MAX-15** "10 · Live suite", milestone **M2 Release**). It depends on
**05** (MAX-10, Deploybase store), **06** (MAX-11, Scalingo store and token), **07** (MAX-12, Railway store and token),
**08** (MAX-13, the extras) and **11** (MAX-14, this repository's own table; Linear records MAX-14 blocking MAX-15) on
`main`, and blocks **12** (MAX-16).

## What Changes

- **A store takes lines out.** `remove_secrets(names)` joins the Store protocol (ARCHITECTURE §6: it arrives with its
  first caller, as a MODIFIED requirement of `core/model`) and the four stores: the GitHub store through
  `gh secret delete` and `gh variable delete`, Deploybase through `DELETE /api/v1/projects/{id}/env/{envVarId}`,
  Scalingo through `DELETE /v1/apps/{app}/variables/{id}` (a `404` counts as removed), Railway through
  `variableDelete`. Each removes only names its store holds, is one requirement ADDED to its connector's capability,
  has unit tests against the documented answers, and is called by no step: only the live suite's teardown calls it.
- `tests/live/`: one module per store (a GitHub environment, a Deploybase project scope, a Scalingo app, a Railway
  service) and per provider with an API (OpenRouter; the Scalingo token of 06; the Neon project key, storage pair and
  role password, the Logfire key and the Gemini key of 08). The Railway token has no provider: it is MAX-17's, once
  OQ-4 is answered. Each writes a throwaway checkout under its `tmp_path` (a `keyrotator.toml` of one place and one
  key, its template, its value file) and runs the real `keyrotator` command on it in two rounds, so the second round
  prunes the first key. Where a store's restart is not
  waited for (Deploybase's build, Railway's redeploy), the second round runs the cycle's steps through `verify` and then
  retries `prune` every 30 seconds for at most 15 minutes, checking every interim line. The Railway test then reads the
  sandbox app's page of digests to show that the redeployed service runs on the second key (07's Q4).
- Every test, pass or fail, revokes every key its run issued and removes every store line its run wrote, then lists its
  sandbox again and fails naming any name of its run still there. Its names are unique to the run and its attempt and
  at most 63 characters long.
- The marker `live`, deselected by default through `addopts`, so `uv run pytest`, `make test`, `make test-cov` and an
  editor's test run never reach a sandbox; `make test-live` selects the live tests alone, on the owner's Mac.
- `env.examples/env.example.live`: every sandbox name, `# secret` or `# variable`, no value. A test takes each name from
  the process environment, else from `.env.live` of its own checkout through keyrotator's value-file reader; a test whose
  names are missing skips and names them, never a value. This is the one exception to TESTING §1's "never reads
  `.env*`", stated in TESTING §3.
- `.github/workflows/live.yml`: `workflow_dispatch` only, the job only on `main`, environment `live`, `contents: read`
  alone, one run at a time and never cancelled, the sandbox values only in the step that runs the suite, the `neon` and
  `gcloud` commands installed before that step, actions pinned by the repository's policy, a JUnit report, failures
  reported by name only (`--tb=line`, `--show-capture=no`, no captured output in the report).
- `scripts/ci/assert_no_skips.py` (post-dualezustellung-sdk's, without its exception for an unconfigured environment)
  fails the workflow on any skipped test and on an empty report.
- Two probes the owner runs, never collected by pytest: `tests/live/probe_railway.py` answers OQ-4 (for MAX-17) and
  07's Q5 and Q6; `tests/live/probe_openrouter_policies.py` answers 09's OQ-3b and OQ-3c on a guardrail and keys of its
  own run, which it deletes at its end, so the suite's standing guardrail is never edited.
- `keyrotator.toml` (11's) gains the place `live` and a `by-hand` key with a try for every secret line of the live
  template, in the same commit as the template and the workflow, so `keyrotator lint` holds the workflow to the table
  at every commit; 11's requirement "The table has the two GitHub places" becomes "The table has the three GitHub
  places" (RENAMED and MODIFIED `delivery/own-keys`), and 11's lint requirement stays as 11 wrote it.
- The two requirements copied whole from a sibling (01's operations of `core/model`, 11's places) are held against
  the sibling's merged text before any code (task 0.1).
- 🖐 The sandboxes, each reachable by its credential alone: the GitHub repository `maxhoheiser/keyrotator-sandbox` with a
  minimal app that each platform runs as one process and that serves the digests of its `KEYROTATOR_LIVE_` variables;
  an OpenRouter workspace of its own under a guardrail of 1 USD a month; a Deploybase team with one project; a Railway
  project with one service and a project token; a Scalingo service account with one app that has no repository link; a
  Neon organisation with two projects (Object Storage on one); a Logfire organisation with one project; a Google Cloud
  project with a service account; the GitHub environment `live`, deployable from `main` only. Before the first run the
  owner answers 05's Q2 on the Deploybase sandbox with a build queued through the API. Then one green run on the Mac
  and one by dispatch, recorded, and the probes.
- Not **BREAKING** for a release: nothing is released yet. A repository's own `python` store must now offer
  `remove_secrets` too, since 02's loader requires every method of the protocol (design.md D7).

## Capabilities

### New Capabilities
- `testing/live-suite`: the on-demand live suite: where its tests live and how they are selected, where their values
  come from, the workflow and its guards, the failure on a skip, two rounds per store and per provider, the bounded wait
  for a restart nobody waits for, the stand-in's answers, the 1 USD cap of the OpenRouter sandbox, the redeployed Railway
  service shown on the second key, leaving no name of a run behind, unique names per run and attempt, no value or
  secret part of one in any output or report, the probes apart from the suite.

### Modified Capabilities
- `core/model`: a store offers `remove_secrets`, which no step calls (MODIFIED, as ARCHITECTURE §6 prescribes).
- `connectors/github-store`: ADDED, a line is taken out with `gh secret delete` or `gh variable delete`.
- `connectors/deploybase`: ADDED, a line is taken out of the place's scope alone, by its id.
- `connectors/scalingo`: ADDED, a line is taken out by its id, with no `scalingo` command.
- `connectors/railway`: ADDED, a line is taken out with one `variableDelete` per name.
- `delivery/own-keys`: RENAMED and MODIFIED, the table has the place `live` beside 11's two.

## Impact

- New: `tests/live/` (`__init__.py`, `values.py`, `sandbox.py`, `conftest.py`, `tries.py`, one `test_*.py` per store
  and issuing provider, `probe_railway.py`, `probe_openrouter_policies.py`), `env.examples/env.example.live`,
  `.github/workflows/live.yml`, `scripts/ci/assert_no_skips.py`, `tests/unit/test_assert_no_skips.py`,
  `tests/unit/test_live_suite.py`. Changed: `keyrotator/model.py` (the protocol), `keyrotator/stores/github.py`,
  `deploybase.py`, `scalingo.py`, `railway.py` (`remove_secrets`), `keyrotator/table.py` where 02's loader writes the
  protocol's method names out, their unit tests, `pyproject.toml` (markers, `addopts`), `Makefile` (`test-live`),
  `keyrotator.toml`, `tests/unit/test_own_keys.py`, `tests/unit/test_ci_workflows.py`, `docs/TESTING.md` §1 and §3,
  `docs/VENDOR-FACTS.md` §3, §5, §7, §8 and §10 (§8 and §10 are 08's Neon and Google sections),
  `docs/ARCHITECTURE.md` §5.4, §6 and §12, `AGENTS.md`, `CHANGELOG.md`.
- External systems, all sandboxes, reached only when a person runs the suite or a probe: GitHub (the sandbox repository
  through `gh`; this repository's environment `live`), OpenRouter (`/api/v1/keys`, `/api/v1/key`, `/api/v1/models/user`,
  `/api/v1/guardrails` and its key assignments; VENDOR-FACTS §6), Deploybase (`/api/v1/projects/{id}/env`,
  `/env/drift`, `/api/v1/deployments`; §5), Railway (GraphQL; §3), Scalingo (`auth.scalingo.com/v1/tokens`,
  `/v1/apps/{app}/variables`, `/ps`, `/scm_repo_link/review_apps`, `/restart`, `/operations`; §4), Neon (the `neon`
  CLI, the console API, a Postgres sign-in, Object Storage; §8), Logfire (its API keys, `/v1/info`; §9), Google
  (`gcloud services api-keys`, the Gemini models list; §10), each through 08's calls; the sandbox app's own page of
  digests on the Railway service's domain. The macOS keychain is not touched: a sandbox's management credential reaches
  its connection through a keychain of the suite's own, handed in as 02's keychain seam (design.md D5), and the `neon`
  and `gcloud` commands run with a configuration of the test's own, never the owner's login (D14). The file system:
  `.env.live` of the running checkout, read only; everything else under `tmp_path`.
- Open questions (ARCHITECTURE §12): **OQ-3** (09's OQ-3b, OQ-3c) probed by task 6.2; **OQ-4** probed by task 6.1, its
  answer handed to MAX-17 (the Railway token provider, blocked by MAX-12); **OQ-7**, answered for 06 (a service account
  without 2FA), shapes the Scalingo sandbox. Each question a sibling plan hands to the suite (05's Q2 and Q3, 06's Q1 and
  Q2, 07's Q4 to Q6, 08's sandbox-only facts and storage pair, 09's OQ-3b and OQ-3c, 12's gate) has a task: design.md
  "Questions handed to the live suite". New, raised here (design.md "Open questions"): L1 the fine-grained token
  permissions of the GitHub sandbox; L2 how `neon` and `gcloud` take a sandbox credential and a configuration of their
  own; L3 how the runner gets `neon` and `gcloud`; L4 `neon roles create` and `delete`; L5 the fields of Railway's
  `VariableDeleteInput`. A "needs promote" for 05's Q2, an answer to 06's Q1 other than a `200` with a list, and a "no"
  to 07's Q4 or to the replaced deployment of 07's Q6 (where the new deployment is SUCCESS) are each a finding
  against that change in ARCHITECTURE §12.
- Cost: per run, one Deploybase build, one Railway redeploy and one Scalingo restart per round, a Neon role made and
  dropped, keys made and revoked at OpenRouter, Scalingo, Neon, Logfire and Google; no model is called. Standing: two
  always-on smallest services (the Scalingo app and the Railway service) and one Deploybase project; the Neon, Logfire,
  Google Cloud and OpenRouter sandboxes on their free tiers, the OpenRouter key under 1 USD a month. Task 7.13 records
  each sandbox's plan and monthly price in TESTING §3 as the owner makes it; the suite adds no other standing resource.
- Linear: four pull requests (design.md D22), each opening with `Part of MAX-15`, the last with `Closes MAX-15`.
