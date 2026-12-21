# Design

## Context

See proposal.md, Why. The state this change builds on:

- **07 on `main`** (07's design): the `railway` connection, 01's `KeychainConnection` with `token_type` (`account`,
  `workspace` or `project`) beside it, its missing item naming Railway's token pages (Decision 9); the request path,
  one `POST` of a GraphQL document to `https://backboard.railway.com/graphql/v2` through `safety.ask` with no redirect,
  the token as `Authorization: Bearer` for an account or workspace token and as `Project-Access-Token` for a project
  token (Decision 2); the failure rule, which names the operation, the status, the count of errors, a code that is a
  plain word and no value sent or token, and the connection, never an error's message, and retries nothing; a denied
  query answers `200` with `errors`, a malformed one `400` (Decision 8); the `railway` try, whose project-token form
  sends `projectToken { projectId environmentId }` (Decision 11); the fixtures under `tests/unit/fixtures/railway/`
  with their README; and the requirement "keyrotator issues no Railway token", which this change contradicts and
  carries the edit of (Decision 11 below).
- **10 on `main`** (10's design): the live suite, its harness under `tests/live/` (`values.py`, `sandbox.py`, the
  teardown fixture that lists a provider with `list_credentials()` and revokes every key of the test's base, D11's
  slugs), `env.examples/env.example.live` with its `# sandbox:` comments, the `live` workflow, the place `live` of this
  repository's `keyrotator.toml`, its requirement "Each provider runs two rounds against its sandbox", which lists its
  providers by name, and its Railway sandbox project (10's 🖐 7.4). This change adds its own live test and its own
  requirement to that suite (Decision 10).
- **01 and 02 on `main`**: the provider protocol in Infisical's names (ARCHITECTURE §6), the steps as the key tool has
  them (01's design: ported unchanged in meaning), and 02's table with its open registry of types, `provider_of` and
  its seams. What the steps do around a provider, read in the key tool (post-dualezustellung-sdk
  `scripts/key_tool.py`, read, never run):
  - `rotate` of a listed key reads the provider's list twice before it creates: `own(key)` for the newest key's age
    (L2253) and `issued(deleted=True)` for the names already taken (L2259). It names the new key with
    `next_name(base, taken, <UTC day>)` (`<base>-<YYYYMMDD>`, then `-2`, `-3`; L1263-L1269), calls the provider's
    create, writes every target and the ledger, and only then tries the new key with `patient_probe`: the provider's
    try at once and, while it fails, again every 10 s for up to 180 s (L1651-L1659, `PROBE_SECONDS = 180`,
    `PROBE_PAUSE = 10`). A key that still fails is kept and named `NOT PROVEN`, and `rotate` exits 1 (L2259-L2284). A
    create that answers no key fails before anything is written (L2262-L2263).
  - `check` of a key the ledger knows tries it once (`answering`, L1777-L1783) and lists nothing; a key the ledger does
    not know is matched to the list by `Held.ident` or, where the ledger holds no record of the key, to the one key
    listed (L1819-L1823).
  - `prune` of a listed key reads the list (`own`), then `needed`, which tries the files' key (`answering`, L1880) and
    proves every store and copy (`in_stores`) and that no run older than that may hold the earlier one
    (`still_held`); it prints the keys to revoke with their id (`to revoke: <name> (id <shown>)`, L2615), asks
    "Revoke <n> key(s) of <key>? It takes effect at once." and revokes every key of the base but the newest by
    `created` on `yes` (L2594-L2622, L1871-L1885). A key is one of a base's where its name or ident is the base, or the
    base with a day and a counter (`belongs`, L1257-L1260).
  - 01's GitHub store names a run of an environment that started before its secret was set: "1 workflow run(s) from
    before API_TOKEN was set in GitHub environment ci are still going" (01's `connectors/github-store`).
- **04 is optional.** Where it is merged first, the new token is `pending` until `verify`, the earlier one `previous`
  until `prune` ends it, and `revoke_credentials` answers `float | None` (04's design, Decisions 2 and 11). This
  provider answers `None` from `revoke_credentials` and plain text from its try, which fit 01's protocol and 04's alike.
- **VENDOR-FACTS §3** states the endpoint, the token kinds and their headers, that a project token reaches one
  environment of one project, that deleting a token takes effect at once, and the rate limits. Its entry "Tokens via
  the API" records the introspection of Railway's live schema of 2026-12-21: `projectTokenCreate(input:
  ProjectTokenCreateInput!): String!` with `ProjectTokenCreateInput { projectId: String!, environmentId: String!, name:
  String! }`; `projectTokenDelete(id: String!): Boolean!`; `projectTokens(projectId: String!, first, after, last,
  before): QueryProjectTokensConnection!`, `QueryProjectTokensConnection { edges: [QueryProjectTokensConnectionEdge!]!,
  pageInfo: PageInfo! }`, `QueryProjectTokensConnectionEdge { cursor: String!, node: ProjectToken! }`, `PageInfo {
  hasNextPage: Boolean!, hasPreviousPage: Boolean!, startCursor: String, endCursor: String }`; `ProjectToken { id: ID!,
  name: String!, createdAt: DateTime!, displayToken: String!, projectId: String!, environmentId: String!, project,
  environment }`; and the collection's selection of `projectTokens`, which names `edges` and `pageInfo` alone. Its
  UNVERIFIED line names what the owner's probe settles before any code (Decision 9).

## Goals / Non-Goals

**Goals:**
- A Railway project token is a key keyrotator makes, tries, pushes, verifies and deletes, one key per environment.
- `projectTokenDelete` is sent only where 01's `prune` would revoke: every store proven, no older run, a person's yes.
- Every call is one a Railway source states, and every fact no source states is settled by the owner's probe before any
  code is written (Decision 9); the change closes unbuilt where the probe says Railway does not allow it.

**Non-Goals:**
- Account and workspace tokens as keys (`apiTokenCreate`, `apiTokenDelete`, `workspaceApiTokenDelete`): the
  connection's token is made by hand and never rotated by this provider, as 06's Scalingo connection is (06's design,
  Decision 10). A provider that rotated its own connection would delete the credential it calls with. Such a token in a
  store stays a `by-hand` key with 07's try.
- OAuth tokens: a community thread says Railway blocks `projectTokenCreate` for them (VENDOR-FACTS §3, not official);
  07's connection takes no OAuth token.
- A provider-specific `Unanswered` (04's design, Decision 6): 04 is no dependency, and a plain refusal costs no key under
  04 (it is given up only where the list lacks the pending token, and stays `previous`).
- `validate_credentials()`: the first request proves the connection, as 07's Decision 9 says.
- Any edit of 10's artifacts: 10 stays as approved; its probe part `tokens` becomes redundant once this change's probe
  answered, which is an apply-time note (Decision 10), not an edit of 10.

## Decisions

### 1. The provider and its key (ARCHITECTURE §3 `providers/railway.py`, §5.2, §5.3, §6 Provider; D4)

```toml
[connections.railway-admin]
type = "railway"
keychain = { service = "railway-management", account = "railway" }
token_type = "workspace"

[keys.railway-production]
base = "deploy-production"
provider = { type = "railway-token", connection = "railway-admin", project = "prj-1", environment = "env-1" }
targets = [{ file = ".env.github.production", variable = "RAILWAY_TOKEN" }]

[keys.railway-preview-1]
base = "deploy-preview-1"
provider = { type = "railway-token", connection = "railway-admin", project = "prj-1", environment = "env-4" }
targets = [{ file = ".env.github.preview-1", variable = "RAILWAY_TOKEN" }]
```

- `providers.railway.RailwayToken(connection, project, environment, ask)`, a frozen dataclass: `connection` the one
  object 02's loader makes for that name, `ask` the table's seam (01's design, Decision 3), no default for any field.
- One key per environment, because a project token reaches one environment (VENDOR-FACTS §3) and each environment's
  token sits in its own store. An adopter with six environments has six keys, six bases and one connection.
- `scope` is `Railway project <project>, environment <environment>`. `listed` keeps 01's default (true): `projectTokens`
  lists the tokens.
- The table refuses a missing, unknown or misspelt field, a connection the table lacks, one of another type and one of
  `token_type = "project"` (`core/table`, "The table declares a Railway token provider"). *Rejected:* one key for every
  environment of a project: its tokens would be one value written into six stores, which a project token cannot be.

### 2. The connection: an account or workspace token, never a project token (ARCHITECTURE §2 connection, §6; VENDOR-FACTS §3)

The provider calls with 07's `railway` connection, whose token goes as `Authorization: Bearer` for both kinds it
accepts (VENDOR-FACTS §3), so no code depends on which kind Railway lets call the three operations (Q1). A connection of
`token_type = "project"` is refused by the table for two reasons the sources state: a project token reaches one
environment of one project, and project tokens are what this provider lists and deletes, so a project token as its
connection could end the credential it calls with. 07's missing-item line already says where an account or workspace
token is made. The table accepts both kinds whatever the probe answers: which one the documents name is a document's
choice (Decision 9), not a refusal of the table. *Rejected:* a `from_key` connection: the management token would be a
key of the table, and `prune` could reach it (06's design, Decision 2, refuses it for the same reason).

### 3. Making a token: one `projectTokenCreate` (ARCHITECTURE §6 `issue_credentials`; VENDOR-FACTS §3)

```graphql
mutation($input: ProjectTokenCreateInput!) { projectTokenCreate(input: $input) }
```

with `input` = `{projectId: <project>, environmentId: <environment>, name: <name>}` and the connection's token. A `2xx`
answer without `errors` whose `data.projectTokenCreate` is a non-empty string is the new token: `Held(secret=<it>)`.
That the string is the token's value (Q3) the probe shows before any code (Decision 9); `rotate` also tries it after
writing it with this provider's `check_active_credentials` (Decision 6), so a string that is no token of that
environment would be named `NOT PROVEN`, `rotate` would exit 1, and `push` sends no key that fails `check` (the key
tool, L2276-L2279).

- **Never sent twice.** One request per name, no retry: a second create could make a second token (Infisical disables
  retries on OpenRouter's create for the same reason, VENDOR-FACTS §1e).
- **A refusal** (a status from 400 to 499, `429` included, or a status below 500 with `errors`, as a denied mutation
  answers `200` with `errors`) fails with 07's line for that answer; nothing is written and nothing is sent again.
  *Rejected:* naming a way by hand (make a token of that name in the dashboard, write it, `check`): `check` matches a
  key the ledger does not know only by its `Held.ident` or where the ledger holds no record of the key (key tool
  L1819-L1823), and a project token's value carries no ident, so a key with history could not adopt it. A key whose
  create Railway refuses for good stays a `by-hand` key (07).
- **No readable answer** (no HTTP answer, a status of 500 or above with or without `errors`, or a `2xx` without
  `errors` whose field is no non-empty string) is no proof that nothing was made: a gateway's `502` or `504` says no
  more than a lost connection. So the failure is 07's line for that answer followed by the token that may exist:
  "…: a token named <name> may exist in <project>/<environment>; `list <key>` shows it, delete it on the project's
  settings, Tokens". Nothing is written (key tool L2262-L2263).
- *Rejected:* reading the list after the create to find the new token's id before writing: a request more per rotation.

### 4. Listing: the tokens of one environment, every page (ARCHITECTURE §6 `list_credentials`; VENDOR-FACTS §3)

```graphql
query($projectId: String!, $after: String) {
  projectTokens(projectId: $projectId, after: $after) {
    edges { node { id name environmentId createdAt } }
    pageInfo { hasNextPage endCursor }
  }
}
```

Every field is one VENDOR-FACTS §3 "Tokens via the API" records from the introspected schema:
`QueryProjectTokensConnection { edges, pageInfo }`, the edge's `node: ProjectToken!`, `PageInfo { hasNextPage:
Boolean!, endCursor: String }` and `ProjectToken`'s `id`, `name`, `environmentId` and `createdAt`.

- **Every page.** While `pageInfo.hasNextPage` is true, the next request sends `after` with that answer's `endCursor`.
  The first request sends no `after`. It sends no `first` where the probe's record (task 1.2) says `projectTokens`
  answers without `first` and `last` the tokens it answers with `first: 100`; where the record says it does not, every
  request sends `first: 100`, the value the probe used (Decision 9, outcome table). The largest `first` Railway takes is
  not stated, and paging by `hasNextPage` needs no more. `endCursor` is nullable in the schema: a page with
  `hasNextPage` true and no `endCursor`, or with an `endCursor` already answered, fails as an answer that cannot be
  read, so a loop is impossible.
- **One environment.** `projectTokens` answers every token of the project; the provider keeps those whose
  `environmentId` is its environment. A token of the key's base in another environment is never listed, so `prune`
  never deletes it.
- **What it keeps.** `IssuedKey(ident=<id>, name=<name>, created=stamp(moment(<createdAt>)))`, 01's `ledger.moment`
  and `stamp`, so the key tool's `own()` orders by a UTC time of one format; that `moment` reads Railway's `DateTime`
  is shown by the format the probe records (Q4). `last_used` stays `None`: `ProjectToken` has no such field. `deleted`
  changes nothing: `projectTokens` takes no argument for deleted tokens.
- **The id is printed.** 01's `prune` and `list` print a key's `ident` (key tool L2615), and Decision 5's failure line
  names it, so the provider relies on the `id` not being the token's value (Q5). No source states it; the probe shows it
  before any code, and where the two are equal the design is revised before any code (Decision 9).
- **Never `displayToken`.** The document does not select it, so whether Railway masks it needs no answer and no answer
  can carry it.
- **An answer it cannot read fails, never reads as shorter** (06's rule, 06's design, Decision 5): no list of tokens, a
  token without an `id`, a `name` or an `environmentId` that is a string, or a `createdAt` that `moment` cannot read,
  fails with "Railway's answer to projectTokens cannot be read". So `rotate` never takes a name for free that is taken,
  and `prune` never keeps a key it did not see.

### 5. Deleting: by id, and a token already gone counts as ended (ARCHITECTURE §6 `revoke_credentials`; VENDOR-FACTS §3)

```graphql
mutation($id: String!) { projectTokenDelete(id: $id) }
```

with the issued token's `ident` and the connection's token. `true` ends it. Deleting takes effect at once
(VENDOR-FACTS §3), which the key tool's question already says.

Where the delete fails (Decision 8), answers `false` or answers without its field, the provider reads `projectTokens`
once more (Decision 4): a list without a token of that id counts the token as ended (ARCHITECTURE §6: "a key already
gone counts as ended"); a list that still holds it fails with "<name> (id <id>) is still listed in
<project>/<environment>: delete it on the project's settings, Tokens", followed by the delete's failure where there was
one. Where the second list fails too (both answered `429`, say), the line names both failures, the delete's first and
the list's second, and the token counts as not ended. `revoke_credentials` answers `None` (no propagation time: the
delete takes effect at once).

*Rejected:* reading an error's code as "not found": Railway documents no code vocabulary, and 07's rule never reads an
error's message. *Rejected:* deleting an id the list did not answer: `prune` hands the provider only listed tokens.

### 6. Trying a token: 07's try of a project token (ARCHITECTURE §6 `check_active_credentials`; 07's design, Decision 11)

`check_active_credentials(held)` calls 07's `railway` try with `project`, `environment` and `token_type = "project"`:
one `projectToken { projectId environmentId }` with `held.secret` as `Project-Access-Token` and no `Authorization`,
proven where both equal the provider's, its lines and failures 07's ("Railway takes it as a token of prj-1/env-1",
"Railway takes it as a token of another project or environment", the failure rule without the connection's name and
with the token left out of the code). No second implementation: one path to Railway (AGENTS.md, Code Philosophy).
`check`, `rotate`'s `patient_probe`, `prune`'s `needed` and 04's try of a pending version all reach it.

### 7. When a token is deleted: 01's `prune`, unchanged (ARCHITECTURE §2 `prune`, §7)

The provider adds no rule of its own about time: `prune` revokes only through `revoke_credentials`, and only after
`needed` passed and a person typed `yes` (Context). For a token in GitHub environment secrets that means: the files hold
the newest token, every environment holds it since it went into the files, and no run of those environments that
started before it may still be running (01's GitHub store). A deploy job that started with the earlier token has ended
before its token is deleted, so whether a delete ends a request in flight needs no answer. Under 04 the earlier token
is `previous` and `prune` ends it the same way. The spec states the outcome where it matters to this provider: no
`projectTokenDelete` while a store or a run may hold the earlier token.

### 8. Failures and values (ARCHITECTURE §3 `safety.py`; 07's design, Decision 8; AGENTS.md "A key is never shown")

Every call goes through 07's request path and failure rule, naming `projectTokenCreate`, `projectTokens` or
`projectTokenDelete` and the connection. None of their variables is a secret: the project and environment ids, a name,
and a token's `id`, which the probe shows is not its value (Q5, Decision 9). The one answer that holds a value is the
create's: its `data` is read into `Held` alone and never into a failure, a line or a `repr` (`Held`'s value is kept out
of its `repr` by 01). The new token travels only into the value files through 01's writer and as the
`Project-Access-Token` of the try; the connection's token only as `Authorization: Bearer`. No process is started. 07's
code rule leaves out a code equal to the connection's token, and the try's leaves out a code equal to the held token.

### 9. The owner's probe, before any code (ARCHITECTURE §12 OQ-4; the owner's decision of 2026-12-21)

Five facts the plan relies on no source states (VENDOR-FACTS §3, UNVERIFIED): which token kind may call
`projectTokenCreate`, `projectTokens` and `projectTokenDelete` (Q1); that the create's `String!` is the token's value
(Q3); the format of `createdAt` (Q4); that the `id` is not the token's value (Q5); and that `projectTokens` answers
without `first` and `last` (Q6). Whether `displayToken` is masked needs no answer (Decision 4). The owner settles the
five in one session before any code is written (🖐 task 1.1), and task 1.2 records the answers in VENDOR-FACTS §3 and
ARCHITECTURE §12; every task that depends on an answer is **Blocked** until that record exists.

**The session.** GraphiQL (https://railway.com/graphiql, VENDOR-FACTS §3) or `curl` against
`https://backboard.railway.com/graphql/v2` with the `Authorization: Bearer` header read from a file of mode 600
(`curl -H @<file>`), so no token is on a command line, the file deleted after. The project is a sandbox the owner picks
at that time: 10's Railway sandbox project (its 🖐 7.4) where it exists, otherwise a throwaway project that serves
nothing; never a project that serves anything. With an account token, then with a workspace token of a workspace that
holds that project alone, in turn:

1. `projectTokenCreate` for the project's environment, named `keyrotator-live-000000000000000000000000-rwtoken-20261221-2`
   (59 characters, the longest name the live test of Decision 10 makes: `keyrotator-live-`, a run id of 24, `-rwtoken`,
   a day, `-2`).
2. `projectToken { id projectId environmentId }` with the string step 1 answered as `Project-Access-Token` (Q3).
3. `projectTokens(projectId) { edges { node { id name environmentId createdAt } } pageInfo { hasNextPage endCursor } }`
   without `first` and `last`, then with `first: 100` (Q6).
4. The owner compares the listed `id` of the new token with the string step 1 answered: equal or not (Q5). The string
   is never written down, pasted anywhere or handed over.
5. The format of `createdAt`, its digits replaced (for example `YYYY-MM-DDTHH:MM:SS.sssZ`) (Q4).
6. `projectTokenDelete(id)` of the new token at once, then step 3 once more without `first`, to see it gone.

The owner hands over, per kind and step: whether it answered `data`, `200` with `errors` (and the code), or another
status; whether step 2 named the sandbox project and environment; equal or not (step 4); whether the two lists of step 3
held the same tokens; `createdAt`'s format; and the answers of steps 3 and 6 with every id and name replaced by a
neutral one, for the fixtures (Decision 13). No token and no answer of step 1 is handed over.

**What each answer means for the plan** (task 1.2 applies it):

| The probe shows | Then |
|---|---|
| both kinds may make, list and delete (steps 1, 3, 6 answer `data`) | the documents name the workspace token (below); section 2 starts |
| exactly one kind may make, list and delete | the documents name that kind; section 2 starts |
| no one kind may make, list and delete, each failing step a refusal (`200` with `errors`, or `401`/`403`) | the change closes unbuilt: no task after 1.2 starts, MAX-17 goes back to the owner with the record, and a Railway token stays a `by-hand` key (07) |
| a step answers `400`, or an answer whose shape is not the one VENDOR-FACTS §3 records (a missing field, another type) | a finding against the design (Decision 3 or 4), never read as a refusal: the design is revised and a new critic round runs before section 2 |
| step 2 does not name the sandbox project and environment | the string is not the token (Q3): a finding against Decision 3, as above |
| step 4: the `id` equals the string | the provider would print a token (Q5): a finding against Decisions 4, 5 and 8, as above |
| step 5: a format `ledger.moment` cannot read | a finding against Decision 4, as above |
| step 3 without `first` answers fewer tokens, or is refused, where `first: 100` lists them | Decision 4 sends `first: 100` on every page, as it says; no revision |

**The kind the documents name** (the owner's decision of 2026-12-21): where both kinds may make, list and delete, the
workspace token, for least privilege: it reaches one workspace and neither personal resources nor other workspaces,
where an account token reaches all of them (VENDOR-FACTS §3). Only where the workspace token is refused one of the
three and the account token is not do the documents name the account token.

*Rejected:* a probe with this change's own code on its pull request's branch (the critic's option A, round 1): a
refusal would show only after the provider was built, a failure of the code would read as a refusal of the vendor, and
the probe's table needed the change's types to load. *Rejected:* 10's probe part `tokens` (10's design, D19): it asks
with the sandbox's project token alone (10's D16), the one kind this provider refuses; once this probe answered, that
part is redundant (Decision 10). *Rejected:* taking an account token as allowed because it is the broadest kind: a
guess.

### 10. This change's own live test in 10's suite (TESTING §3; 10's design, D3, D11, D13, D16, D17)

TESTING §3 runs the whole cycle against a sandbox for one key per provider, and 12 releases only after a green live run
against every sandbox. 10's design leaves this provider's live test to MAX-17 (its D13), and 13 depends on 10 (the
owner's decision of 2026-12-21), so this change adds the test and its own ADDED requirement of `testing/live-suite`,
"The Railway token provider runs two rounds against its sandbox". 10's requirement "Each provider runs two rounds
against its sandbox" lists its providers by name; an ADDED requirement beside it copies none of 10's text, so it
needs no hold against 10's (the owner's drift rule applies to copied blocks), and the delta archives after 10's
(tasks.md, Workflow follow-up).

- `tests/live/test_railway_token.py::test_two_cycles_revoke_the_earlier_token`, `pytestmark = pytest.mark.live`, as
  10's provider modules are (10's D3, section 4): one `railway-token` key of the `railway` sandbox's
  `LIVE_RAILWAY_PROJECT` and `LIVE_RAILWAY_ENVIRONMENT`, its one target a place without a store, with a `railway`
  connection whose `token_type` is the kind task 1.2 recorded, written into the test's table, answered by 10's
  keychain (D5) with the sandbox's management token; `cycle all --force --overwrite` twice, round two's `prune`
  answered `yes` and its output naming the first token revoked; the teardown is 10's fixture, which lists this
  provider and revokes every token of the test's base.
- Its slug in 10's table of `tests/live/values.py` is `rwtoken` (at most 8 lower-case letters; neither the start of
  any slug of 10's D11, `rail` among them, nor started by one), so its base is `keyrotator-live-<run>-rwtoken` and its
  longest token name 59 characters, the length the probe's name had.
- One name joins the `railway` sandbox's lines of `env.examples/env.example.live`: `LIVE_RAILWAY_MANAGEMENT_TOKEN`
  under `# secret`. In the same commit, as 10's D17 requires so that `keyrotator lint` passes at every commit: a
  `by-hand` key with 07's `railway` try of the recorded kind and the sandbox project for it in this repository's
  `keyrotator.toml`, its `secrets.` line in the `env` of `live.yml`'s suite step, and the test's table in
  `tests/unit/test_live_suite.py::test_every_live_table_loads`. *Rejected:* a variable
  `LIVE_RAILWAY_MANAGEMENT_TOKEN_TYPE`: task 1.2 fixes the kind, and the try in `keyrotator.toml` names it anyway, so a
  variable would be a second place that can disagree.
- The sandbox's management token reaches the sandbox alone (10's D16): a workspace token of a workspace that holds the
  sandbox project alone, or, where task 1.2 names the account token, the token of a Railway account that holds the
  sandbox alone (🖐 task 4.2).
- 10's probe part `tokens` (its task 6.1, D19) becomes redundant once this probe answered. That is a note for the apply
  of 13, written into ARCHITECTURE §12's OQ-4 row by task 1.2, not an edit of 10's artifacts, which stay as approved.

*Rejected:* handing the test to 10 as an edit of its plan: 10 is approved, and a new critic round on 10 costs more than
carrying the test here (the owner's decision).

### 11. 07's requirement "keyrotator issues no Railway token" (the owner's rule on copied requirements, 2026-12-19)

07's `connectors/railway` says no step sends `projectTokenCreate`, `projectTokenDelete`, `apiTokenCreate` or
`apiTokenDelete`, "a Railway token is a `by-hand` key". This change makes it untrue for a `railway-token` key. 07 stays
as approved (the owner's decision of 2026-12-21), so this change carries the edit as a delta against 07's capability,
`specs/connectors/railway/spec.md`:

- **REMOVED** "keyrotator issues no Railway token": its title states what is no longer true, so a MODIFIED block, which
  keeps the title, cannot carry the edit.
- **ADDED** "The Railway store and the railway try send no token mutation": what stays true of the calls 07's store and
  try make (a connection makes no call, ARCHITECTURE §6, and the same connection serves this provider), with 07's
  scenario "A by-hand Railway token through its life" word for word, so 07's test of it
  (`tests/unit/test_railway_store.py::test_try_a_by_hand_railway_token_through_its_life`, 07's task 4.1) proves it
  unchanged.

The archive applies the delta to `openspec/specs/connectors/railway/spec.md`, which 07's archive creates, so 07 is
archived before 13 (tasks.md, Workflow follow-up). Both blocks copy 07's text, which may change before 07 is archived:
task 0.1, before any code, holds the REMOVED title and the ADDED scenario against 07's merged text (in
`openspec/specs/connectors/railway/spec.md` where 07 is archived, else in `openspec/changes/07-railway/specs/` on
`main`) and carries a difference in, which changes the plan, so a new critic round runs before section 2 (the owner's
rule of 2026-12-19, as 10's D21 applies it). *Rejected:* RENAMED plus MODIFIED: two blocks that must agree on the old
and new titles, for the same result as REMOVED plus ADDED.

### 12. One pull request, after the probe (AGENTS.md "Branch & Git Workflow")

The probe (🖐 1.1) needs no branch. Where its record (1.2) closes the change unbuilt, 1.2 lands alone in a `docs/`
pull request that opens with `Part of MAX-17`, and the hand-back names MAX-17 for the owner. Otherwise one pull request
holds 0.1, 1.2 and sections 2 to 4 but the 🖐 4.2, and ends with 5.1, the gate, on its last commit; it opens with
`Closes MAX-17`. It is handed to review as AGENTS.md says once every task but the 🖐 ones is done: `gh pr ready`,
`/review` once CI is green, MAX-17 to In Review. The owner's live run (🖐 4.2) runs on its branch where the sandbox
token exists by then, else on `main` after the merge and before 12's release run; its result is a finding against this
change where it fails.

### 13. Fixtures: the probe's answers, and the deviation from TESTING §1 (TESTING §1; AGENTS.md "Writing Tests" 4)

TESTING §1 asks for a fixture copied from a vendor's documented example or from a recorded sandbox answer, sanitised,
never invented. Railway documents no example of these answers, so the fixtures come from the probe:
`project_tokens.json` and `project_token_delete.json` are the answers of the probe's steps 3 and 6, ids and names
neutral, `createdAt` in the recorded format; `project_token_create.json` is the shape of step 1's answer with a
placeholder that each test replaces with a token it generates, since no token is ever recorded. **The deviation:** the
answers no probe step can record (a second page, a token without a field, `false` from the delete, an empty token) are
built from a recorded answer and the types VENDOR-FACTS §3 records, every field one §3 names; each README line says
which, and the owner is asked to add a TESTING §1 line that allows it. *Rejected:* more probe steps for each malformed
answer: Railway cannot be made to send one.

## Vendor facts used

| Call or fact | Used by | Source (VENDOR-FACTS §3) |
|---|---|---|
| `https://backboard.railway.com/graphql/v2`; account, workspace and project tokens; a project token reaches one environment of one project | Decisions 1, 2 | https://docs.railway.com/reference/public-api |
| `Authorization: Bearer` for account and workspace tokens, `Project-Access-Token` for a project token; project tokens on the project's settings, Tokens; deleting a token takes effect at once | Decisions 2, 3, 5, 6 | https://docs.railway.com/integrations/api |
| Rate limits, `429`, `Retry-After`; a denied query answers `200` with `errors`, a malformed one `400` (07's task 1.1) | Decisions 3, 8, 9 | https://docs.railway.com/reference/public-api |
| GraphiQL at `https://railway.com/graphiql`; introspection is supported | Decision 9 | https://docs.railway.com/reference/public-api |
| `projectTokenCreate(input: ProjectTokenCreateInput!): String!`, `ProjectTokenCreateInput { projectId, environmentId, name }` | Decisions 3, 9 | "Tokens via the API", the introspection of `https://backboard.railway.com/graphql/v2`, 2026-12-21 |
| `projectTokenDelete(id: String!): Boolean!` | Decisions 5, 9 | the same entry |
| `projectTokens(projectId!, first, after, last, before): QueryProjectTokensConnection!`; `QueryProjectTokensConnection { edges, pageInfo }`; `QueryProjectTokensConnectionEdge { cursor, node: ProjectToken! }`; `PageInfo { hasNextPage: Boolean!, endCursor: String, … }`; `ProjectToken { id, name, createdAt, displayToken, projectId, environmentId }` | Decisions 4, 9 | the same entry |
| `projectToken: ProjectToken!`, the token in the header | Decisions 6, 9 | the same entry |
| The collection selects `edges` and `pageInfo` of `projectTokens` and shows neither's fields | Decision 4 | "Tokens via the API"; https://gql-collection-server.up.railway.app/railway_graphql_collection.json (read 2026-12-21) |
| `projectToken { projectId environmentId }` with a project token (07's task 1.1) | Decision 6 | https://docs.railway.com/reference/public-api |
| `projectTokenCreate` blocked for OAuth tokens (a community reply, not official) | Non-Goals | https://station.railway.com/questions/o-auth-deploy-flow-failing-on-project-tok-883b760b |
| UNVERIFIED, settled by the probe: Q1, Q3, Q4, Q5, Q6; whether `displayToken` is masked (never selected) | Decisions 3, 4, 9 | "Tokens via the API", its UNVERIFIED line; Open Questions |

## Libraries

None new. The documents are strings sent as JSON through 07's request path over `safety.ask` (urllib, no redirect;
01); `ledger.moment` and `ledger.stamp` are 01's. No library's API shape is relied on beyond what 01 and 07 already
use.

## Risks / Trade-offs

- [Railway lets no one kind make, list and delete] → the probe shows it before any code; the change closes unbuilt and
  the token stays by hand (Decision 9).
- [A probe answer contradicts the design] → a finding, revised with a new critic round before any code (Decision 9).
- [The create's string is no token, despite the probe] → `rotate`'s try fails it and `push` sends nothing (Decision 3);
  the line names the token that may exist and where to delete it.
- [A name Railway refuses] (its rules for `name` are not stated) → `rotate` fails naming the refusal and writes
  nothing; the probe made a name of 59 characters, the longest the live test makes, and an adopter's bases are shorter.
- [A token made by hand under another name, or of the base in another environment] → never listed for the key, so never
  deleted; a person deletes it.
- [Two tokens of one base created in the same second] → `own()` may take the earlier for the newest; `needed` then
  finds the files hold another and `prune` revokes nothing (key tool L1881-L1882).
- [The connection's token reaches a whole workspace or account] → it is in the login keychain only, read from a
  terminal alone (01, 07); the documents name the workspace token where both kinds work.
- [Railway's free plan: 100 requests an hour] → a cycle of one key whose stores are GitHub environments sends about
  eight Railway requests: `rotate` two lists, the create and one try; `check` one try; `prune` a list, one try and the
  delete (`push` and `verify` reach GitHub alone). A token that is slow to answer, or a `429`, adds up to 18 tries of
  `patient_probe` (every 10 s for 180 s), each one more request. Six keys need about 50 requests, which fit the free
  plan's hour only where no try waits; on the free plan an adopter rotates the six keys over two hours (`cycle <key>`
  per key), on Hobby (1,000 an hour) in one run. A `429` names `Retry-After`, and nothing but `patient_probe` sends a
  request again.
- [07's requirement changes before 07 is archived] → task 0.1 holds the REMOVED title and the ADDED scenario against
  07's merged text before any code, and a difference means a critic round (Decision 11).
- [13 waits for 10, which waits for 05, 06, 08 and 11] → the owner's decision of 2026-12-21: the adopter's tokens stay
  `by-hand` keys with 07's try until then.

## Migration Plan

An adopter replaces each `by-hand` Railway key by a `railway-token` key: a `base`, the provider's `connection`,
`project` and `environment`, and a `railway` connection whose token (the kind task 1.2 names) is in the login keychain.
The token a person made before carries no name of the base, so `prune` never lists or deletes it: once the first
`railway-token` token is verified in every store, the person deletes the old one on the project's settings, Tokens, as
11 does with the key of MAX-4. The ledger's record of the old token stays as history. Rollback: the key's provider back
to `by-hand`; the tokens the provider made stay valid until a person deletes them.

## Open Questions

Each is UNVERIFIED in VENDOR-FACTS §3 and settled by the owner's probe (🖐 task 1.1) before any code; task 1.2
records the answers, and the tasks named are **Blocked** until it has.

- **Q1** Which token kind, account or workspace, Railway lets call `projectTokenCreate`, `projectTokens` and
  `projectTokenDelete`. Evidence: the probe's steps 1, 3 and 6 per kind. Blocks every task after 1.2 (the outcome
  decides whether any starts) and names the kind in 3.6, 4.1 and 4.2.
- **Q2**, answered: the fields of `QueryProjectTokensConnection`, its edge type and `PageInfo` (VENDOR-FACTS §3,
  Decision 4).
- **Q3** Whether the `String!` of `projectTokenCreate` is the token's value. Evidence: step 2. Blocks 3.4.
- **Q4** The format of `ProjectToken.createdAt`, and that `ledger.moment` reads it. Evidence: step 5. Blocks 2.1 and 3.3.
- **Q5** That a token's `id` is not its value. Evidence: step 4. Blocks 2.1, 3.3 and 3.5, which list or print ids.
- **Q6** Whether `projectTokens` answers without `first` and `last` what it answers with `first: 100`. Evidence: step 3.
  Blocks 3.3.
- Closed by this design, not asked: whether `displayToken` is masked (never selected, Decision 4); whether a delete ends
  requests in flight (deleted only after every older run ended, Decision 7; VENDOR-FACTS §3: at once); what a delete of
  an unknown id answers (the list decides, Decision 5).
