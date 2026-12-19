# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 and 02 on `main`**: the model, the steps and their output, the store protocol in Infisical's names
  (ARCHITECTURE §6), `Failure` and `NothingRuns`, `safety.ask` (one urllib request, no redirect; status, JSON object,
  headers; handed to a store as its `ask` field, 01's design, Decision 3), `ledger.moment` (an ISO 8601 time read as
  UTC), the keychain connections (01's design, Decision 10), the table with its open `type` registry (ARCHITECTURE
  §5.3; 02 states its type lists as an open registry), 02's `table.Seams` of four required fields, the real ones made
  in `cli.console()` alone and handed to `cli.main(argv, *, seams)` (02's design, Decision 6), and the `by-hand`
  provider.
- **The clock is 02's**: `safety.Clock`, `safety.SystemClock`, `Seams.clock`, the `Context` that holds it, the fake
  clock of `tests/unit/keytable.py` and the `seams` fixture (02's design, Decision 6; 02's task 2.1), with their
  ARCHITECTURE §3, §4, §13 and TESTING §1 entries (02's task 5.1). 06 designed it (06's design, Decision 3) and uses
  the same clock; 07 does not depend on 06 and adds no part of it (Decision 12).
- **How 01's steps use a store** (the key tool's `push`, `restarted`, `still_held`, `prune`, `end_by_hand`): `push`
  calls `sync_secrets`, then records since when the store holds the lines (`seen`, UTC cut to whole seconds,
  `YYYY-MM-DDTHH:MM:SSZ`), then calls `restart`; `update` records `seen` after `apply` and before `restart` too.
  `prune` calls `holds` per line, then `holders(lines, seen)`; a `Failure` from either is a reason, so `prune` prints
  `NOTHING REVOKED` (`NOTHING ENDED` for a by-hand key), ends nothing and asks nothing.
- **No Railway code exists** in the key tool or in hausmeister's `scripts/rotate_keys.py`: this store is new. Its
  shape follows the Scalingo store of 06 (values are given back, one write call, a restart after it) and the rotation
  Railway itself advises.
- **VENDOR-FACTS §3** states the endpoint, the token types and their headers, the rate limits, the `variables` query,
  `variableCollectionUpsert`, `variableDelete`, the sealed variables, `serviceInstanceRedeploy`, and the token
  mutations with what about them is UNVERIFIED. Railway's guides and collection, read on 2026-12-19 for this plan,
  state more; task 1.1 records each with its URL (table "Vendor facts used").

## Goals / Non-Goals

**Goals:**
- A Railway service's variables in one environment as a place, with one redeploy per push.
- Every call is one a Railway source states; whatever none states is an open question with its owner.
- `prune` never revokes a key that a deployment of the place's service in the place's environment, created before the
  push, may still run with; where the store cannot tell, it waits.

**Non-Goals:**
- An environment's shared variables as a place (the owner's decision, 2026-12-19): no consumer needs one yet, and the
  services that reference a shared variable would hold its earlier value unseen. A later change adds it with the
  services it redeploys and watches.
- Pull-request environments (Q3) and other services that reference the place's variables (`${{<service>.<NAME>}}`):
  outside the place, documented limits (Risks).
- Issuing or revoking Railway tokens: MAX-17, once OQ-4 is answered (Decision 10).
- Removing a line: `remove_secrets` arrives with its first caller (01's design, Decision 4), the live suite's cleanup
  (10), for which `variableDelete` is documented (VENDOR-FACTS §3).
- Sealing or unsealing, writing references, `sharedVariableConfigure`.

## Decisions

### 1. The place and the connection (ARCHITECTURE §2, §5.3, §6)

```toml
[connections.railway]
type = "railway"
keychain = { service = "railway-api", account = "railway" }
token_type = "workspace"

[places.api]
file = ".env.api"
store = { type = "railway", project = "prj-1", environment = "env-1", service = "svc-1", connection = "railway",
          production = true }
```

- `project`, `environment` and `service` are required: a place is one service's variables, as ARCHITECTURE §2 and
  §3 describe the Railway store.
- `label` is `Railway <project>/<environment>/<service>`; `restarts` is the service.
- `production` is a field, false by default, as for Scalingo (06).
- `token_type` says which header the token goes in (Decision 2). *Rejected:* telling the type from the token's text:
  Railway documents no shape of a token.
- `copies()` is empty: a pull-request environment is outside the place (Q3).

### 2. Endpoint and header (ARCHITECTURE §6 Connection; VENDOR-FACTS §3)

Every request is `POST https://backboard.railway.com/graphql/v2` with `{"query": …, "variables": …}` as JSON. An
`account` or `workspace` token goes as `Authorization: Bearer <token>`, a `project` token as
`Project-Access-Token: <token>` and no `Authorization`, as Railway's API page says. `safety.ask` follows no redirect.
*Rejected:* `https://backboard.railway.app/graphql/v2`, which Railway's collection and Infisical still use: the
reference page names `.com`. *Rejected:* Infisical's `Authorization: <token>` without `Bearer`, an observation of its
source, not Railway's statement.

### 3. Writing: one upsert that deploys nothing (ARCHITECTURE §6 `sync_secrets`; VENDOR-FACTS §3)

```graphql
mutation($input: VariableCollectionUpsertInput!) { variableCollectionUpsert(input: $input) }
```

with `input` = `projectId`, `environmentId`, `serviceId`, `variables` (the lines) and `skipDeploys: true`; `replace`
is never sent. `apply(plan, lines)` sends the plan's `changed` and `secrets` the same way, each value as the key
tool's `value()` reads its line. The mutation returns a Boolean (VENDOR-FACTS §3): `false`, or no such field, fails
with `Railway answered variableCollectionUpsert with false: nothing says the lines were set`.
*Rejected:* `variableUpsert` per line: a pair would be written in two requests, against a limit of 100 requests an
hour on the free plan. *Rejected:* letting the upsert deploy: Railway's own advice is `skipDeploys: true`, then a
deployment. *Rejected:* `replace: true`: it deletes every variable not in the set, a sealed one included, which the
store cannot send back (Infisical avoids it for the same reason, VENDOR-FACTS §3).

### 4. Restart: the service's latest deployment again (ARCHITECTURE §6 `restart`; VENDOR-FACTS §3; Q2, Q4)

```graphql
mutation($serviceId: String!, $environmentId: String!) {
  serviceInstanceRedeploy(serviceId: $serviceId, environmentId: $environmentId)
}
```

- `restart()` first pauses with `clock.sleep(2)` (Decision 12), then sends the mutation once for the place's
  service. 01's steps record `seen` right before `restart`, so on clocks that agree within a second the
  deployment Railway makes is created after the end of the second `seen` names, which is what `holders` counts as
  from after (Decision 7).
- The collection selects nothing from the mutation (a scalar; "Redeploy a service instance"), which settles Q2: an
  answer without errors whose field is neither `false` nor missing is a redeploy Railway took. Any failure
  (Decision 8) is the reason the restart did not happen, and so are `false` and a missing field (`Railway answered
  serviceInstanceRedeploy with false: nothing says the service was redeployed`): 01 prints `SET, BUT NOT RESTARTED`
  and the push fails. That includes a service Railway never deployed: telling it apart would need the error's
  message, which the store never reads, so `restart` never raises `NothingRuns`.
- "restarted", 01's word, means Railway took the redeploy. It cannot release a key early: `holders` keeps `prune`
  waiting until the earlier deployment is in a terminal state, which rests on Railway ending a deployment that a
  newer one replaced (Q6, Risks).
- The restart does not wait for the new deployment: a build can take minutes and each status read costs one request
  of the hourly limit; `holders` covers `prune`.
- Whether the deployment it makes reads the variables upserted with `skipDeploys: true` is not stated (Q4, answered
  by 10's task 3.4, Risks).
*Rejected:* `serviceInstanceDeployV2`, a new deployment that may take a newer commit than what runs.
*Rejected:* `deploymentRedeploy(id)`, which needs a deployment that can be redeployed, chosen by a rule VENDOR-FACTS §3
records only as Infisical's observation. *Rejected:* `deploymentRestart(id)`, "without rebuilding": no better stated
than the redeploy as to the variables, and it needs a deployment id first.

### 5. Reading: the raw values (ARCHITECTURE §6 `holds`, `get_secrets`, `plan`; VENDOR-FACTS §3)

```graphql
query($projectId: String!, $environmentId: String!, $serviceId: String) {
  variables(projectId: $projectId, environmentId: $environmentId, serviceId: $serviceId, unrendered: true)
}
```

answers a flat map of name to value; an answer that is no such map cannot be read (Decision 8). Each `holds` call
reads it once: no cache, since a read after a write in the same run must see the write.

- `holds(variable, secret, since)` proves a line whose value is the file's; otherwise it answers
  `<label> holds another value of <VARIABLE> than the file`, or `<label> lacks <VARIABLE>` for a name it does not
  hold, or the sealed line of Decision 6. No line holds a value.
- `get_secrets(names)` answers the names asked that the map holds with a value; a sealed name is left out.
- `plan(values, template)` is the store's own function in `stores/railway.py`: hausmeister's `scalingo_plan` rule
  (the filled lines Railway lacks or holds with another value are `changed`, those it holds the same `same`, the
  changed ones it lacks `fresh`, placeholders `unfilled`, names only Railway holds `extra`) plus the filled names it
  answers as `null` in `secrets`. The template is not read: Railway has no kind of line. *Rejected:* importing 06's
  `plan`: 07 does not depend on 06, and the two differ in the sealed names; a third caller may share it.
- `unrendered: true` keeps a reference as written, so a reference never passes for the key it resolves to.
  *Rejected:* rendered values: a reference to another service's variable would resolve to a value the file never
  held.

### 6. Sealed variables are never proven (ARCHITECTURE §6 `holds`, `plan`; VENDOR-FACTS §3; Q5)

A sealed value "is never visible in the UI nor can it be retrieved via the API", and with `unrendered: true` Railway
answers it as `null` (an observation of Infisical's source, VENDOR-FACTS §3). So `holds` fails for it: `<VARIABLE> of
<label> is sealed: Railway gives its value back to nobody, so no step proves it; keep the variables keyrotator writes
unsealed`. `plan` puts it into `Plan.secrets`, set by every `update` as a GitHub secret is. What an upsert does to a
sealed variable is not stated (Q5; the variables guide says only that a person updates one through the dashboard's
menu, not through the Raw Editor): a refusal is a failure (Decision 8), and a value set but still sealed stays
unproven, so `prune` waits either way. The upsert's input holds the five fields of Decision 3 and nothing else, so
the store never seals or unseals a variable; that is a Non-Goal, stated by the upsert's own requirement rather than a
clause of its own. *Rejected:* trusting the push: `prune` would revoke a key no call proved replaced. *Rejected:* a
date as for a GitHub secret: `variables` gives none.

### 7. Who may hold the earlier value: deployments from before (ARCHITECTURE §6 `holders`, §7; Q1, Q6)

```graphql
query($input: DeploymentListInput!) {
  deployments(input: $input, first: 100) { edges { node { id status createdAt } } }
}
```

with `input` = `projectId`, `environmentId`, `serviceId` (the deployments guide, which settles Q1).

- **States.** The guide lists ten statuses and says of none whether it runs again. FAILED, SKIPPED and REMOVED name a
  deployment that failed, was skipped or was removed, and are taken as terminal. Every other status may hold the
  earlier value: SUCCESS, SLEEPING and CRASHED (the deployment may wake or restart), BUILDING, DEPLOYING, QUEUED and
  WAITING, and any status the guide does not list (Infisical's source also shows INITIALIZING, NEEDS_APPROVAL,
  REMOVING).
- **Times.** `createdAt` is read with `ledger.moment` as a UTC instant. `seen` names a whole second, so the instant it
  records lies within that second: a deployment is from after only where its `createdAt` is at or after `seen` plus
  one second. Any earlier deployment is from before: when in doubt, wait. The 2-second pause of Decision 4 puts the
  push's own redeploy after that mark.
- **Holders.** `holders(lines, seen)` names each deployment on the answer that may hold the earlier value and is from
  before: `deployment <id> of <label> is <STATUS>, created <createdAt>, before the store held the lines at <seen>:
  redeploy the service in Railway, then run prune again`.
- **Order.** Newest first is what the guide's "latest deployment" example with `first: 1` implies; no source states
  it (Q6). The answer carries every `createdAt`, so the store checks the order at no cost: where an entry was created
  later than the entry before it, `holders` fails (`Railway answered the deployments of <label> not newest first, so
  one that still runs may lie beyond them`). Equal times pass.
- **Beyond the page.** One request of the newest 100 (the guide pages with `first`; the collection adds `after`,
  `before`, `last` and a `pageInfo` whose fields it does not show). Railway may answer fewer than asked (its largest
  `first` is Q6), so the size of the answer proves nothing. A deployment beyond the page is older than every one on
  it. Where one on it is REMOVED, a newer deployment replaced that one, and none older still runs: both rest on Q6.
  So where `holders` names no deployment and the answer holds no REMOVED one, whatever its size, it fails (`the
  deployments Railway answered for <label> hold no REMOVED one, so an earlier one that still runs may lie beyond
  them: redeploy the service in Railway, then run prune again`). Where it names one, `prune` waits anyway, and the
  holder's line is the one a person acts on (and the one 10's `settle` reads).
- **Unreadable.** An answer without `data.deployments.edges` as a list of nodes, each with an `id`, a `status` that
  is a string and a `createdAt` that `moment` reads, fails (Decision 8), so `prune` ends nothing. A refusal fails the
  same way.
- The checks run in this order: unreadable, order, holders, beyond the page.
- **Until each task builds it.** From task 2.1, which registers the store, every operation not yet built raises
  `Failure("<operation> of a Railway store is not built yet")`; `holders` raises `Failure` with `the deployments of
  <label> are not read yet (Q1), so nothing rules out one that runs with the earlier value` until task 3.3; and the
  `railway` try raises `Failure("the railway try is not built yet")` until task 4.1, so `check` of a key with that
  try fails naming it. `Failure`, because 01's `restarted`, `end_by_hand`, `needed` and `check` turn only a `Failure`
  into a reason; anything else would crash the step. No commit between the tasks lets `prune` end a key: `holders`
  refuses until 3.3, and from 3.3 it names the deployment from before, which no redeploy replaces before 3.6 builds
  `restart`. Tests of tasks 2.1 and 3.1 pin the interim, not a scenario: the specs state what the change delivers.
*Rejected:* naming nothing: a redeploy that fails to start leaves the earlier deployment running on the earlier key,
and `prune` would end it. *Rejected:* paging through every deployment with `after`: `pageInfo`'s fields are not
stated, and a service's history would cost one request of the hourly limit per page. *Rejected:* `pageInfo.hasNextPage`
in place of the REMOVED rule: no Railway source shows `pageInfo`'s fields (task 1.1 records what the collection
shows); a later change may read it once one does. *Rejected:* the earlier full-page rule (fail only where the answer
holds 100 deployments and none is REMOVED): an answer of the oldest first, or a page Railway caps below 100, would
pass while a deployment that runs lies beyond it. *Rejected:* failing on a page without a REMOVED deployment even
where a holder is named: `prune` waits either way, and the holder's line names the deployment to act on. *Rejected:*
a tolerance in the other direction (counting a deployment created up to a few seconds before `seen` as from after):
it would release a deployment someone started right before the push.

### 8. Failures: never an error's message (ARCHITECTURE §3 `safety.py`, masked failures; VENDOR-FACTS §3)

One rule for every call (`variables`, `variableCollectionUpsert`, `serviceInstanceRedeploy`, `deployments`, the try's
queries); the first row that matches is the failure, and nothing is retried:

| Answer | Failure |
|---|---|
| no status (`safety.ask` got no HTTP answer) | `Railway did not answer <operation>` |
| `429` | `Railway's rate limit of <X-RateLimit-Limit> requests is used up at <operation>; it takes requests again in <Retry-After> seconds`, each header's part left out where Railway does not send it (`Railway's rate limit is used up at <operation>` where it sends neither) |
| `errors` in the body, any status | `Railway answered <operation> with status <status> and <n> error(s) (code <CODE>), using the connection <name>` |
| another status outside `2xx`, without `errors` | the same line with `0 error(s)` and no code |
| a `2xx` without errors whose body is no JSON object, has no `data` object, or (for a query) has a `data` that is not the shape the query reads | `Railway's answer to <operation> cannot be read` |

A mutation's `data` object without the mutation's field is read as `false` (Decisions 3 and 4), not as this table's
last row. The rows without an answer and with an answer that cannot be read name the operation alone; the two rows of
a status name the operation, the status, the count, the code and the connection. `<CODE>` is the first error's
`extensions.code` only where it is a plain word (`[A-Z][A-Z0-9_]{0,63}`, the whole string) and is none of a value of
the request's variables, a line of one and the token the request sent: a value line all in capitals, such as an
access key id, is a plain word too, and so may a token be, since Railway documents no shape of one (Decision 1). Any
other code is left out. An error's `message` and `traceId`, the request's variables and the token are never part of a
failure. Railway answers a query that runs but is denied with `200` and the failure in `errors`, each
error with `message`, `extensions.code` and `traceId`; a malformed request with `400`; the limit with `429` (the
public-API reference). *Rejected:* showing the message with the request's values struck out (the key tool's
`postgres_reason`): a value echoed JSON-escaped, line by line or in part passes the strike; only the upsert carries
values, but one rule for every call is simpler and the code says what the message would.

### 9. The connection (ARCHITECTURE §2, §6 Connection; 01's design, Decision 10)

The `railway` connection is 01's `KeychainConnection` with `token_type` beside it. Its missing item reads "the login
keychain gives no Railway token; make an account or workspace token on https://railway.com/account/tokens, or a
project token on the project's settings, Tokens, and store it with `security add-generic-password -U -s <service> -a
<account> -w`, which asks for it" (the pages of VENDOR-FACTS §3). It is proven by the store's first request, as 01
proves the OpenRouter management key by its first call (`validate_credentials()` is not added, 01's design,
Decision 4); every failure of a store call names the connection (Decision 8). Which calls a project token may make is
Q6: a refusal is an ordinary failure. *Rejected:* proving it first with `projectToken`: no step calls a proof before
its first request.

### 10. No token provider: MAX-17 (ARCHITECTURE §12 OQ-4)

A Railway token is a `by-hand` key with the `railway` try (Decision 11):

```toml
[keys.railway]
provider = { type = "by-hand", service = "Railway",
             issued_by = "a person makes a project token on the project's settings, Tokens",
             ended_by = "delete the earlier token on the same page; it ends at once" }
try = { type = "railway", project = "prj-1", environment = "env-1", token_type = "project" }
targets = [{ file = ".env.github.deploy", variable = "RAILWAY_TOKEN" }]
```

`projectTokenCreate`, `projectTokenDelete`, `projectTokens`, `apiTokenCreate` and `apiTokenDelete` exist in Railway's
collection, but the fields of their inputs and which token may call them are UNVERIFIED (VENDOR-FACTS §3). The
provider is MAX-17 ("Railway token provider", label Needs spec, blocked by MAX-12), planned once OQ-4 is answered; it
changes the requirement "keyrotator issues no Railway token" then. *Rejected:* a Blocked task in 07: 07 could never
close if the answer is no, and its specs could not archive while 10 and hausmeister build on the store.

### 11. The `railway` try (ARCHITECTURE §3 `tries.py`, §5.2)

`try = { type = "railway", project, environment, token_type }`, its key the role `token`, sent in the header of
`token_type` (Decision 2). It lives in `keyrotator/tries.py` beside 02's `http` try, with its own `ask` field. Neither
query receives a value:

- `project`: `query { projectToken { projectId environmentId } }` (the public-API reference). Both equal to the try's
  `project` and `environment`: `Railway takes it as a token of <project>/<environment>`; others: `Railway takes it as
  a token of another project or environment`.
- `account`, `workspace`: `query($id: String!) { project(id: $id) { id } }` (the projects guide). The `id` equal to
  the try's `project`: `Railway reads the project <project> with it`. `environment` is not taken: such a token's scope
  is an account or a workspace (VENDOR-FACTS §3), never one environment.

Any failure is Decision 8's without the connection's name: the try's token is the line's, and Decision 8's code rule
leaves out a code equal to it. *Rejected:* the `variables`
query without a service: it receives every shared value to prove a token. *Rejected:* `me`, which the reference says
works for an account token only. *Rejected:* the `http` try of 02: a GraphQL `POST` with a document and the header by
token type is no plain request.

### 12. Time: the table's `safety.Clock` (02's design, Decision 6; ARCHITECTURE §4, TESTING §1)

The stores share one time seam, 02's (02's design, Decision 6, after 06's design, Decision 3; the owner's decision of
2026-12-19). `RailwayStore.clock: safety.Clock` is a required field with no default, as 01's seams are; `restart`
calls `clock.sleep(2)` and reads no `now`, since `holders` compares two instants it is given.

- **What it is.** `safety.Clock`, a protocol of `now()` (aware, UTC) and `sleep(seconds)`; `safety.SystemClock()`,
  which answers `datetime.now(UTC)` and calls `time.sleep`; and `clock: Clock`, the fourth required field of 02's
  `table.Seams`. The real seams, `clock=SystemClock()` beside `ask=safety.ask`, are made in `cli.console()`, the
  console script's entry, alone; `cli.main(argv, *, seams)` takes them as a required argument and makes none. 02's
  `build` keeps the clock in its `Context`, and the `railway` case task 2.1 adds to 02's `store_of` hands it to the
  store, as it hands it `ask`.
- **In the tests.** The fake clock of `tests/unit/keytable.py`, whose `sleep` moves `now`, records the pause and
  returns at once; the `seams` fixture of `tests/unit/conftest.py` puts it into `Seams`, so a test that loads a
  Railway place through the table never sleeps. Both are 02's.
- **Who adds it.** 02: its task 2.1 adds `safety.Clock`, `SystemClock`, the fake clock, `Seams.clock` with the
  `seams` fixture, the `Context` holding it and `test_the_system_clock_answers_an_aware_utc_time`, and its task 5.1
  the ARCHITECTURE §3, §4, §13 and TESTING §1 entries. 07 adds no part of the clock, no field of `Seams`, nothing to
  `cli` and no decision-log row: its store takes the clock as a field, and its tests take the fake through the
  fixture. 06 reuses the same clock and is no dependency of 07.
- 08's Neon providers take a `sleep` callable of their own (08's design, Decision 3): a provider's seam, which 08
  aligns with the clock or not.

*Rejected:* a `sleep` callable of 07's own, as planned before: two time seams side by side, and 02's loader would
hold a real `time.sleep` where 02 names the real seams in `cli.console` alone, so a test that loads a Railway place
would sleep. *Rejected:* a `SystemClock()` made anywhere but in `cli.console` (in `cli.main`, or as the store's
default): a test that forgets its fakes would sleep or reach real systems, which 02's Decision 6 rejects.
*Rejected:* `time.sleep` called directly: a unit test would wait or patch the package.

### Vendor facts used (VENDOR-FACTS §3; the facts marked 1.1 are recorded there by task 1.1)

| Call or fact | Used by | Source |
|---|---|---|
| `https://backboard.railway.com/graphql/v2`; token types | Decisions 1, 2 | https://docs.railway.com/reference/public-api |
| `Authorization: Bearer` for account, workspace, OAuth; `Project-Access-Token` for project tokens; token pages; deleting a token takes effect at once | Decisions 2, 9, 10 | https://docs.railway.com/integrations/api |
| Rate limits, `X-RateLimit-Limit`, `Retry-After`, `429` | Decision 8 | https://docs.railway.com/reference/public-api |
| A denied query answers `200` with `errors`; each error has `message`, `extensions.code`, `traceId`; malformed `400` (1.1) | Decision 8 | https://docs.railway.com/reference/public-api |
| `projectToken { projectId environmentId }`; `me` for account tokens only (1.1) | Decision 11 | https://docs.railway.com/reference/public-api |
| `variables(projectId, environmentId, serviceId, unrendered)`: a flat map with values | Decision 5 | https://docs.railway.com/guides/manage-variables |
| Sealed variables: never retrievable; `null` with `unrendered: true`; updated through the dashboard's menu, not the Raw Editor (1.1) | Decisions 5, 6 | https://docs.railway.com/guides/variables and Infisical `railway-sync-fns.ts` L37-L64 (VENDOR-FACTS §3) |
| `variableCollectionUpsert(input)`: `replace`, `skipDeploys`; Boolean | Decision 3 | https://docs.railway.com/guides/manage-variables |
| "`skipDeploys: true` for all services, then trigger deployments manually" | Decisions 3, 4 | https://docs.railway.com/guides/manage-variables |
| `serviceInstanceRedeploy(serviceId, environmentId)`; selects nothing, "Redeploy a service instance" (1.1) | Decision 4 | https://docs.railway.com/guides/manage-services and https://gql-collection-server.up.railway.app/railway_graphql_collection.json |
| `deployments(input: DeploymentListInput!, first)` with `edges { node { id status createdAt } }`, input `projectId`, `serviceId`, `environmentId`; the ten statuses; the collection's `after`, `before`, `last`, `pageInfo` (1.1) | Decision 7 | https://docs.railway.com/guides/manage-deployments and the collection |
| `project(id) { id … }` (1.1) | Decision 11 | https://docs.railway.com/guides/manage-projects |
| "Sealed variables are not copied over when creating PR environments"; the environments guide is silent on the other variables (1.1) | Q3 | https://docs.railway.com/guides/variables and https://docs.railway.com/guides/environments |
| The token mutations, UNVERIFIED | Decision 10 | the collection |

### Libraries

None new: the documents are strings and travel as JSON through `safety.ask`; no GraphQL client. `time.sleep` and
`datetime.now(UTC)` of the standard library are called inside `safety.SystemClock` alone (02's).

## Risks / Trade-offs

- [Q4: the redeploy may keep the variables of the deployment it repeats] → `prune` rests on the assumption that the
  new deployment reads the upserted values; if it does not, it revokes a key the running deployment uses. Until 10's
  task 3.4 answers Q4 and its task 7.13 records the answer, ARCHITECTURE §12 names it, and an adopter checks the new
  deployment's variables in the dashboard before its first `prune` of a Railway key.
- [Q6: Railway does not mark a replaced deployment REMOVED] → `holders` names the replaced deployment as from before
  for as long as its status may run, and where it names none, the page rule fails for want of a REMOVED one: every
  Railway `prune` waits and ends no key, safely but for good. 10's task 3.4 shows it, because its `settle` passes only
  once `holders` names nothing and the answer holds a REMOVED deployment, and fails at its bound or at once otherwise.
  10's task 7.13 then writes the answer into ARCHITECTURE §12 as a finding against 07, whose follow-up reads another
  sign of replacement.
- [Q6: a deployment older than a REMOVED one still runs] → it is beyond the page only behind 100 newer deployments
  (fewer where Railway caps the page), one of them REMOVED, and `prune` would end its key. No source states that
  Railway runs one deployment of a service instance at a time; 10's tasks 3.4 and 6.1 are where a second one would
  show.
- [A local clock behind Railway's] → a deployment someone started within that many seconds before the push counts
  as from after. [A local clock ahead by a second or more] → the push's own redeploy counts as from before and `prune`
  waits; the line names both times and the remedy, a redeploy in Railway. macOS keeps its clock by network time.
- [Q3: a pull-request environment made from the place's environment before the push] → it keeps the earlier key
  (the variables guide implies a copy: sealed ones are "not copied over"); `verify` and `holders` never look at it, so
  `prune` may revoke a key a preview deployment uses. A documented limit in ARCHITECTURE §12: a project whose services
  hold rotated keys keeps pull-request environments off, or closes them before `prune`.
- [Another service references the place's variable (`${{svc-1.NAME}}`)] → it resolves at that service's next
  deployment, which this store neither makes nor watches. A documented limit in ARCHITECTURE §12: give each service
  that uses a rotated key its own line and place.
- [Q6: the order of `deployments` or a page smaller than asked] → an answer that is not newest first fails
  (Decision 7, Order), and a page of any size passes only where it names a holder or holds a REMOVED deployment
  (Beyond the page). 10's task 6.1 probes both.
- [The free plan's 100 requests an hour] → each `holds` reads `variables` once per line, so a cycle of one key whose
  pair sits in one Railway place sends at most nine requests (push: two reads, the upsert, the redeploy; verify: two
  reads; prune: two reads and the deployments); about ten such key-places fit an hour. A `429` names `Retry-After`.
- [A redeploy that fails to build or start] → the earlier deployment keeps running, `holders` names it and `prune`
  waits.
- [A service Railway never deployed] → the push fails as not restarted (Decision 4); it passes once the service has
  a deployment.
- [A person seals a variable keyrotator writes] → `verify` fails for it from then on and `prune` waits; the line says
  to keep such variables unsealed. Unsealing is impossible (VENDOR-FACTS §3): the person deletes and writes it again.
- [The `.com` endpoint differs from the collection's `.app`] → the docs are followed; the live suite (10) calls `.com`.

## Migration Plan

None: a new type. hausmeister's move to Railway (its changes 163, 164) adopts it in its own change.

The owner's rule against drift: a MODIFIED block copied from a sibling change that is not archived yet is copied again
from that sibling's archived spec at apply time, and diffed. 07 holds no MODIFIED block: `connectors/railway` is new,
and its `core/table` delta is ADDED requirements alone, so no task of 07 copies one. 10 holds a MODIFIED copy of 07's
"A push sets every line in one upsert that deploys nothing"; 10 copies it again from 07's archived spec at its own
apply. This revision leaves that requirement's text as it was.

## Open Questions

- **OQ-4** (ARCHITECTURE §12): blocks MAX-17 only; task 5.1 moves its "Blocks" cell from 07 to MAX-17.
- Answered from Railway's sources, recorded in VENDOR-FACTS §3 by task 1.1:
  - **Q1** The query of a service's deployments with their state and creation: `deployments` (Decision 7).
  - **Q2** The return of `serviceInstanceRedeploy`: a scalar, nothing selected (Decision 4).
- A documented limit, added to ARCHITECTURE §12 by task 5.1 with "none (a documented limit)" in its "Blocks" cell:
  - **Q3** Whether a pull-request environment copies its base environment's variables when it is made. The docs say
    only that sealed ones are not copied; 07 treats every pull-request environment as outside the place, and an
    adopter's change states whether its project uses them.
- Open, owned by the live suite (10, as its design's table "Questions handed to the live suite" states), added to
  ARCHITECTURE §12 by task 5.1 with the next free numbers, each "How it is answered" naming 10's tasks:
  - **Q4** Whether the deployment `serviceInstanceRedeploy` makes reads the variables upserted with
    `skipDeploys: true`. Answered by 10's task 3.4,
    `tests/live/test_railway_store.py::test_two_rounds_redeploy_the_service`, which reads the sandbox service's
    `/live.json` after round two's `settle` and requires the digest of the second
    key (10's D20); recorded by 10's task 7.13.
  - **Q5** What `variableCollectionUpsert` does to a sealed variable: refused, set and still sealed, or unsealed.
    Probed by 10's task 6.1, part `sealed` of `tests/live/probe_railway.py` (10's D19), run by the owner in 10's 🖐
    7.11; recorded by 10's task 7.13.
  - **Q6** The order of `deployments`, the largest `first` Railway takes, whether Railway marks a deployment REMOVED
    once a newer one replaces it (so that none older than a REMOVED one still runs), and whether a project token may
    call `variables`, `variableCollectionUpsert`, `serviceInstanceRedeploy` and `deployments` of its environment. The
    order and the largest `first`: 10's task 6.1, part `deployments`, run in 🖐 7.11 (the number of nodes and whether
    `createdAt` falls, for `first` of 1 to 1000). The replaced deployment: 10's task 3.4, whose round-two `settle`
    passes only once `holders` names nothing and the answer holds a REMOVED deployment. The project token's calls:
    3.4 itself, run with a `project` token (10's D16). Recorded by 10's task 7.13.
- No longer needed with shared places dropped and the try reading no variables: whether `serviceId` may be left out of
  `VariableCollectionUpsertInput`, and who may read an environment's shared variables.
