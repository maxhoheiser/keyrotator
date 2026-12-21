# Proposal

## Why

An adopter on Railway holds one project token per Railway environment (production, test and four preview slots in the
first adopter), each a GitHub environment secret its deploy workflow reads. Today a person makes each one in Railway's
dashboard and deletes the earlier one by hand: change 07 keeps a Railway token a `by-hand` key with the `railway` try
(07's design, Decision 10), because ARCHITECTURE OQ-4 left open whether the public API can make and delete one. The
owner's own project has now moved to Railway, so these tokens are live and due like every other key. Railway's live
GraphQL schema, read by introspection on 2026-12-21, answers half of OQ-4: `projectTokenCreate(input: {projectId,
environmentId, name}): String!`, `projectTokenDelete(id): Boolean!` and `projectTokens(projectId)` with its connection,
edge and `PageInfo` (VENDOR-FACTS §3 "Tokens via the API"). Which token kind may call them no source states.

Board step **13** (`13-railway-token-provider`, Linear **MAX-17** "Railway token provider", milestone **M1
Connectors**). It is blocked by **MAX-12** (`07-railway`), whose `railway` connection, request path, failure rule and
`railway` try it builds on and whose capability it edits, and by **MAX-15** (`10-live-suite`), whose suite takes its
live test (the owner's decisions of 2026-12-21); through them by **01**, **02**, **05**, **06**, **08** and **11**.
**04** (MAX-8, the stages) is no dependency: the provider makes, lists, tries and deletes, and the steps decide when,
with 01's ledger or 04's stages alike. It blocks nothing on the board.

## What Changes

- A built-in provider type `railway-token` (ARCHITECTURE §3 `providers/railway.py`, `RailwayToken`; §6 Provider):
  a key names the `connection`, the `project` and the one `environment` its token is for, so an adopter's six tokens
  are six keys, each with its own base.
- `issue_credentials(name)` is one `projectTokenCreate` with the connection's account or workspace token, never sent
  again; the string Railway answers is the new token, which `rotate` writes and then tries, as 01's `rotate` tries
  every new key.
- `list_credentials()` reads every page of `projectTokens` of the project by `pageInfo.hasNextPage` and `endCursor`,
  and keeps the tokens of the provider's environment, by id, name and creation time; it never selects `displayToken`.
  An answer it cannot read fails.
- `revoke_credentials(issued)` is one `projectTokenDelete` by id; a token the list no longer holds after a refused
  delete counts as ended. `prune` reaches it only once the files and every store hold the newest token and no run
  older than the push may hold the earlier one (01's `prune`, 04's `previous` stage where 04 is merged).
- `check_active_credentials(held)` is 07's `railway` try of a project token: `projectToken { projectId environmentId }`
  with the token as `Project-Access-Token`, both equal to the provider's.
- A refused create writes nothing; a create without a readable answer writes nothing either and names the token that
  may exist and where to delete it.
- The table refuses a `railway-token` provider whose connection is a project token: such a token reaches one
  environment (VENDOR-FACTS §3) and is the kind the provider lists and deletes.
- Neither the new token nor the connection's token reaches output, a log, an exception, a `repr` or a command line.
- 07's requirement "keyrotator issues no Railway token" is removed and replaced by "The Railway store and the railway
  try send no token mutation", with 07's scenario unchanged.
- 🖐 Before any code, the owner probes a sandbox project in one GraphiQL or `curl` session, with an account token and
  then a workspace token: create, try the answered string, list without and with `first`, compare the listed `id` with
  the token, note `createdAt`'s format, delete. Its record in VENDOR-FACTS §3 decides the plan (design.md, Decision 9):
  where no one kind may make, list and delete, the change closes unbuilt; a malformed or unreadable answer is a finding
  against the design, never a refusal; where both kinds may, the documents name the workspace token (least privilege).
- A live test of the provider joins 10's suite with its own `testing/live-suite` requirement, and a sandbox management
  token of the kind the probe named; 10's probe part `tokens` becomes redundant (an apply-time note, no edit of 10).
- Not **BREAKING**: a new type.

## Capabilities

### New Capabilities
- `connectors/railway-token`: the Railway project-token provider: making a token for one environment, listing and
  deleting the tokens of that environment, trying a token, and the failures.

### Modified Capabilities
- `connectors/railway`: 07's "keyrotator issues no Railway token" is REMOVED, and "The Railway store and the railway
  try send no token mutation" ADDED with 07's scenario; archived after 07 (design.md, Decision 11).
- `core/table`: the table accepts the provider type `railway-token` with its fields (ADDED requirements; 02 states its
  type lists as an open registry, as 06 and 07 add to it).
- `testing/live-suite`: ADDED "The Railway token provider runs two rounds against its sandbox", beside 10's provider
  requirement; archived after 10 (design.md, Decision 10).

## Impact

- Code: `keyrotator/providers/railway.py` (`RailwayToken`), its entry model and the `railway-token` case of
  `provider_of` in `keyrotator/table.py`. It reuses 07's request path, failure rule and try; no new dependency.
- Tests: `tests/unit/test_railway_token.py`, `tests/unit/test_table.py`, fixtures under
  `tests/unit/fixtures/railway/` built from the fields VENDOR-FACTS §3 records, the token in each answer generated at
  run time; `tests/live/test_railway_token.py` in 10's suite, with its lines in `env.examples/env.example.live`,
  `keyrotator.toml`, `.github/workflows/live.yml` and `tests/unit/test_live_suite.py`.
- Docs: VENDOR-FACTS §3 (the probe's dated answers), ARCHITECTURE §3, §5.2 and §12 (OQ-4 answered), TESTING §3 (the
  module), AGENTS.md Code Structure, CHANGELOG `## Unreleased` / `### Added`. The fixtures that no probe step can record
  are built from a recorded answer and §3's types, a deviation from TESTING §1 that design.md, Decision 13, names.
- External systems: Railway's public API `https://backboard.railway.com/graphql/v2` (`projectTokenCreate`,
  `projectTokens`, `projectTokenDelete`, `projectToken`; unit tests only through a fake `ask`; the owner's probe through
  GraphiQL at `https://railway.com/graphiql` or `curl`, and the live run, against a sandbox project, never one that
  serves anything); the macOS keychain through 07's `railway`
  connection; the value files, the ledger and the stores through 01's steps; GitHub's environment `live` through 10's
  workflow.
- Open questions (design.md, Open Questions), each UNVERIFIED in VENDOR-FACTS §3 and settled by the 🖐 probe (task
  1.1) before any code, recorded by task 1.2; the tasks that need an answer are **Blocked** until then: **Q1** which
  token kind (account, workspace) may call the three operations; **Q3** whether `projectTokenCreate`'s string is the
  token; **Q4** the format of `createdAt`; **Q5** that a token's `id` is not its value, since `prune` and `list` print
  ids; **Q6** whether `projectTokens` answers without `first` and `last`. **Q2**, the fields of the connection, its edge
  and `PageInfo`, is answered by VENDOR-FACTS §3. Closed by the design, not asked: whether `displayToken` is masked
  (never selected) and whether a delete ends requests in flight (`prune` deletes only after every older run ended;
  VENDOR-FACTS §3: deleting takes effect at once).
- Linear: MAX-17, blocked by MAX-12 and MAX-15. One pull request, opening with `Closes MAX-17`; where the probe closes
  the change unbuilt, only its record lands, opening with `Part of MAX-17` (design.md, Decision 12). Archived after 02,
  07 and 10.
