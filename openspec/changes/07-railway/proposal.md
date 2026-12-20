# Proposal

## Why

hausmeister moves its three applications from Scalingo to Railway (its changes 163 and 164; ARCHITECTURE D4), and its
keys go with them: today a key reaches a Scalingo application through hausmeister's own store, and nothing in the key
tool reaches a Railway service. Railway's public API is one GraphQL endpoint whose `variables` query returns the values,
whose `variableCollectionUpsert` sets many variables in one call, and whose own advice for a rotation is to upsert with
`skipDeploys: true` and deploy afterwards (VENDOR-FACTS §3). A sealed variable is never given back, so the store must
say what it cannot prove, and `prune` must not end a key that a deployment from before the push still runs with: the
deployments guide documents the `deployments` query with each one's status and creation time, which settles how.

Board step **07** (`07-railway`, Linear **MAX-12**, milestone **M1 Connectors**). It depends on **02**
(`02-toml-table-and-cli`, MAX-6) and through it on **01**. It blocks **10** (`10-live-suite`, MAX-15), whose Railway
sandbox runs this store and answers its open questions Q4 to Q6 (design.md): 10's tasks 3.4 and 6.1, run by the owner
in its 🖐 7.10 and 7.11 and recorded by its 7.13. Its pause takes the table's time seam `safety.Clock`, which 02 adds
(02's design, Decision 6); it does not depend on 06, whose stores use the same clock. The Railway token provider is
not part of it: it is **MAX-17** ("Railway token provider", label Needs spec, blocked by MAX-12), planned once
ARCHITECTURE OQ-4 is answered. 07 closes when the store lands.

## What Changes

- A built-in store type `railway` (ARCHITECTURE §3 `stores/railway.py`, §6 Store): a place names a project, an
  environment and a service, its `connection` and whether it is a store of `production`. Only a service's own
  variables: the environment's shared variables are no place until a consumer needs one.
- `sync_secrets` is one `variableCollectionUpsert` with `skipDeploys: true` and never `replace`; `restart` is one
  `serviceInstanceRedeploy` after it, two seconds after the push was recorded (`clock.sleep(2)`); `holds`,
  `get_secrets` and `plan` read `variables(…, unrendered: true)`.
- A sealed variable (answered `null`) is never proven: `verify` names it, `update` sets it every time, and the store
  neither seals nor unseals.
- `holders` names each deployment of the service in the place's environment that is not FAILED, SKIPPED or REMOVED
  (any other status, a status no guide lists included) and was not created after the push was recorded, read from
  the newest 100 deployments. An answer it cannot read, one not newest first, or one that names nothing and holds no
  REMOVED deployment, whatever its size, fails, so `prune` ends nothing (when in doubt, wait).
- A built-in connection type `railway`: a token in the login keychain with its type (`account`, `workspace` or
  `project`), sent as `Authorization: Bearer` or as `Project-Access-Token` as Railway documents, to
  `https://backboard.railway.com/graphql/v2`.
- A built-in try type `railway`: `projectToken` for a project token, `project(id)` for an account or workspace token;
  neither receives a value.
- No Railway token provider: a Railway token is a `by-hand` key with the `railway` try (MAX-17 holds the provider).
- A failed call names the operation, the status, the number of errors and a code that is a plain word, no value sent
  and not the token, never an error's message; a call without a readable answer names the operation alone; the rate
  limit and `Retry-After` are named; nothing is retried.
- Time through 02's seam: `RailwayStore.clock: safety.Clock`, a required field the table fills from `clock`, the
  fourth field of 02's `Seams`, which `cli.console` alone fills with `SystemClock()` and the tests' `seams` fixture
  with the fake clock. This change adds no part of the clock.
- Not **BREAKING**: new types.

## Capabilities

### New Capabilities
- `connectors/railway`: the Railway store, its connection and the try: the calls, the one upsert and the redeploy,
  sealed variables, which deployments may still hold an earlier value, and the failures.

### Modified Capabilities
- `core/table`: the table accepts the store, connection and try types of Railway with their fields (ADDED
  requirements; 02 creates the capability and states its type lists as an open registry).

## Impact

- Code: `keyrotator/stores/railway.py`, the `railway` connection in `keyrotator/connections.py`, the try in
  `keyrotator/tries.py`, their models and the `railway` case of `store_of` in `keyrotator/table.py`. No new
  dependency: the GraphQL documents are strings sent as JSON through `safety.ask`.
- Tests: `tests/unit/test_railway_store.py`, `tests/unit/test_table.py`, fixtures under
  `tests/unit/fixtures/railway/` copied from Railway's documented examples and collection; the fake clock of
  `tests/unit/keytable.py` reaches them through 02's `seams` fixture.
- Docs: VENDOR-FACTS §3 (the deployments query and statuses, the error shape, `projectToken`, `project(id)`, the return
  of `serviceInstanceRedeploy`, the sealed-variable line on PR environments; task 1.1), ARCHITECTURE §3, §5.2 and
  §12, AGENTS.md Code Structure, CHANGELOG `## Unreleased`. §4, §13 and TESTING §1 name the clock already (02's task
  5.1).
- External systems: Railway's public API `https://backboard.railway.com/graphql/v2` (unit tests only through a fake
  `ask`); the macOS keychain through 01's connection; the value files and the ledger through 01's steps.
- Open questions (design.md): Q1 (the deployments query) and Q2 (the return of `serviceInstanceRedeploy`) are answered
  by Railway's guide and collection; Q3 (pull-request environments) is a documented limit. Owned by the live suite
  (10): Q4 whether a redeploy reads the upserted variables (10's task 3.4); Q5 what an upsert does to a sealed variable
  (10's task 6.1, part `sealed`); Q6 the order of `deployments`, its largest page, whether a replaced deployment
  becomes REMOVED, and the calls a project token may make (10's task 6.1, part `deployments`, and task 3.4). OQ-4
  blocks MAX-17 only.
- Linear: MAX-12; the last apply pull request is the one that closes it (AGENTS.md, Linear).
