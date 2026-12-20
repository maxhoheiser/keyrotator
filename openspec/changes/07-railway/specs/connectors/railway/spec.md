# Spec Delta

## Purpose

A Railway service's variables in one environment as a store: keyrotator sets them in one upsert that deploys nothing,
redeploys the service after it, proves what Railway gives back, names what it cannot prove, and keeps `prune` waiting
while a deployment from before the push may still run (VENDOR-FACTS §3).

## ADDED Requirements

### Requirement: Requests go to Railway's GraphQL endpoint with the header of the token's type
Every request SHALL be a `POST` of one GraphQL document to `https://backboard.railway.com/graphql/v2`, carrying the
connection's token as `Authorization: Bearer` for an `account` or `workspace` token and as `Project-Access-Token`,
without `Authorization`, for a `project` token.

#### Scenario: An account token
- **WHEN** a `verify` runs with a connection of `token_type = "account"`
- **THEN** its request goes to `https://backboard.railway.com/graphql/v2` with `Authorization: Bearer` and the token, and no `Project-Access-Token`

#### Scenario: A project token
- **WHEN** a `verify` runs with a connection of `token_type = "project"`
- **THEN** its request carries the token as `Project-Access-Token` and no `Authorization` header

### Requirement: No request follows a redirect
A request SHALL never follow a redirect: an answer that names another location SHALL fail the call, and the token SHALL
reach no other host.

#### Scenario: A redirect to another host
- **WHEN** the `variables` query is answered `302` with a `Location` on another host
- **THEN** no second request is sent, and `verify` fails naming `variables` and the status 302

### Requirement: Neither the token nor a value is shown
No output, log line, exception or command line SHALL hold the connection's token or a value of a line.

#### Scenario: Nothing secret is shown
- **WHEN** a push, a `verify` and a `prune` run with a generated token and generated values
- **THEN** the captured output, the log and every exception hold neither, and no process was started

### Requirement: A missing Railway token says how one is stored
Where the keychain gives the `railway` connection no token, the failure SHALL say where a person makes an account,
workspace or project token and how it is stored under the connection's service and account, and nothing SHALL be sent.

#### Scenario: An empty keychain
- **WHEN** the keychain holds no item for the connection `railway` of the service `railway-api` and the account `railway`
- **THEN** it fails with "the login keychain gives no Railway token; make an account or workspace token on https://railway.com/account/tokens, or a project token on the project's settings, Tokens, and store it with `security add-generic-password -U -s railway-api -a railway -w`, which asks for it", and nothing is sent

### Requirement: A push sets every line in one upsert that deploys nothing
`sync_secrets` SHALL send one `variableCollectionUpsert` whose input holds the place's `projectId`, `environmentId`
and `serviceId`, the lines as `variables` and `skipDeploys: true`. It SHALL never send `replace`.

#### Scenario: A pair in one upsert
- **WHEN** a push sets `EXAMPLE_ACCESS_KEY_ID` and `EXAMPLE_SECRET_ACCESS_KEY` of a place
- **THEN** exactly one `variableCollectionUpsert` names both in `variables`, with the place's project, environment and service and `skipDeploys` true, and its input has no `replace`

### Requirement: An upsert Railway answers false fails
An upsert answered without errors but with `false`, or without its field, SHALL fail the push of that place.

#### Scenario: Railway answers false
- **WHEN** the upsert is answered `200` with `variableCollectionUpsert` false
- **THEN** the place is named `NOT SET` with "Railway answered variableCollectionUpsert with false: nothing says the lines were set", no redeploy is sent, and the push exits 1

### Requirement: A push redeploys the place's service once, after a pause
After a push that set lines, `restart` SHALL pause 2 seconds through the table's clock and then send one
`serviceInstanceRedeploy` with the place's `serviceId` and `environmentId`. A failure, `false` or no field SHALL be
the reason the restart did not happen.

#### Scenario: A service place
- **WHEN** a push sets two lines of a place
- **THEN** after the one upsert the clock records one pause of 2 seconds, then exactly one `serviceInstanceRedeploy` names the place's service and environment, and the push reports the place as restarted

#### Scenario: A redeploy Railway refuses
- **WHEN** the redeploy is answered `200` with an error
- **THEN** the push prints `SET, BUT NOT RESTARTED` for the place with the failure, and exits 1

#### Scenario: Railway answers the redeploy false
- **WHEN** the redeploy is answered `200` with `serviceInstanceRedeploy` false
- **THEN** the push prints `SET, BUT NOT RESTARTED` for the place with "Railway answered serviceInstanceRedeploy with false: nothing says the service was redeployed", and exits 1

### Requirement: holds proves the value Railway holds
`holds` SHALL read `variables` with the place's project, environment and service and `unrendered: true`, and prove a
line whose value equals the file's. Another value, or a name Railway does not hold, SHALL be named without a value.

#### Scenario: The same value
- **WHEN** the query answers the file's value of `EXAMPLE_TOKEN`
- **THEN** `holds` proves the line, and the query it sent carries `unrendered: true`

#### Scenario: Another value
- **WHEN** the query answers another value of `EXAMPLE_TOKEN`
- **THEN** `holds` answers "Railway prj-1/env-1/svc-1 holds another value of EXAMPLE_TOKEN than the file", holding neither value

#### Scenario: A name Railway lacks
- **WHEN** the query answers no `EXAMPLE_TOKEN`
- **THEN** `holds` answers "Railway prj-1/env-1/svc-1 lacks EXAMPLE_TOKEN"

### Requirement: get_secrets answers the values that are not sealed
`get_secrets` SHALL answer, of the names asked, those the query answers with a value, and leave out a name it answers
as `null`.

#### Scenario: A sealed name is left out
- **WHEN** `get_secrets` asks `EXAMPLE_ID` and `EXAMPLE_TOKEN`, and the query answers `EXAMPLE_ID` with a value and `EXAMPLE_TOKEN` as `null`
- **THEN** it answers `EXAMPLE_ID` alone

### Requirement: A sealed variable is never proven
A variable the query answers as `null` is sealed, its value given back by no call (VENDOR-FACTS §3). `holds` SHALL fail
naming it as sealed, and `plan` SHALL set it as a line whose value cannot be compared.

#### Scenario: Verify of a sealed variable
- **WHEN** the query answers `EXAMPLE_TOKEN` as `null`
- **THEN** `verify` fails naming `EXAMPLE_TOKEN` of the store as sealed, a value Railway gives back to nobody, and `prune` ends nothing

#### Scenario: Update of a sealed variable
- **WHEN** `update` plans a file that holds `EXAMPLE_TOKEN`, which the query answers as `null`
- **THEN** the plan sets `EXAMPLE_TOKEN` among the lines whose value cannot be compared

### Requirement: An update sets only what differs
`plan` SHALL set the filled lines Railway lacks or holds with another value, and list those it holds with the same
value as the same, those it lacks as fresh, placeholders as unfilled, and names it holds that the file lacks as extra.

#### Scenario: The plan of a service file
- **WHEN** the file holds `A=1`, `B=2`, `C=3` and `D=<d>`, and the query answers `A` as `1`, `B` as `old` and `E` as `5`
- **THEN** the plan sets `B` and `C`, lists `A` as the same, `C` as fresh, `D` as unfilled and `E` as extra

### Requirement: holders names the deployments from before that may still run
`holders` SHALL read the newest 100 deployments of the place's service in its environment and name each whose status
is none of FAILED, SKIPPED and REMOVED, a status the guide does not list included, and whose `createdAt` is earlier
than one second after the time the store was seen to hold the lines, with its id, status, both times and the advice
to redeploy the service in Railway.

#### Scenario: A deployment from before
- **WHEN** the service's `SUCCESS` deployment was created at `2026-12-06T19:09:57Z` and the store was seen to hold the lines at `2026-12-06T22:45:00Z`
- **THEN** `holders` names that deployment with `SUCCESS` and both times, and `prune` ends nothing

#### Scenario: Within the second the store was seen
- **WHEN** a `SUCCESS` deployment was created at `2026-12-06T22:45:00.600Z` and the store was seen at `2026-12-06T22:45:00Z`
- **THEN** `holders` names it

#### Scenario: A crashed and a building deployment from before
- **WHEN** the deployments, newest first, are a `BUILDING` one created at `2026-12-06T22:40:00Z`, a `CRASHED` one created at `2026-12-06T19:09:57Z` and a `REMOVED` one created earlier, and the store was seen at `2026-12-06T22:45:00Z`
- **THEN** `holders` names the `BUILDING` and the `CRASHED` deployment, each with its status, and `prune` ends nothing

#### Scenario: A status the guide does not list
- **WHEN** a deployment created at `2026-12-06T19:09:57Z` has the status `EXAMPLE_STATUS`, and the store was seen at `2026-12-06T22:45:00Z`
- **THEN** `holders` names it with `EXAMPLE_STATUS`, and `prune` ends nothing

#### Scenario: Only deployments from after
- **WHEN** the deployments, newest first, are one `SUCCESS` created at `2026-12-06T22:45:02Z` and one `REMOVED` and one `FAILED` created before the store was seen at `2026-12-06T22:45:00Z`
- **THEN** `holders` names nothing

### Requirement: holders fails where it cannot tell
`holders` SHALL fail, so that `prune` ends nothing, where the deployments answer cannot be read, where an entry lacks
an id, a status or a readable `createdAt`, where an entry was created later than the entry before it, or where it
names no deployment and the answer holds no REMOVED one, whatever the answer's size.

#### Scenario: A page without a removed deployment
- **WHEN** the deployments, newest first, are a `SUCCESS` one created at `2026-12-06T22:45:02Z` and a `FAILED` one created at `2026-12-06T19:09:57Z`, and the store was seen at `2026-12-06T22:45:00Z`
- **THEN** `holders` fails naming that an earlier deployment that still runs may lie beyond them, and `prune` ends nothing

#### Scenario: An answer that is not newest first
- **WHEN** the deployments query answers a `REMOVED` deployment created at `2026-12-06T19:09:57Z` before a `SUCCESS` one created at `2026-12-06T22:45:02Z`
- **THEN** `holders` fails naming that Railway answered the deployments not newest first, and `prune` ends nothing

#### Scenario: An entry without a creation time
- **WHEN** the deployments query answers an entry without `createdAt`
- **THEN** `holders` fails with "Railway's answer to deployments cannot be read", and `prune` ends nothing

#### Scenario: A deployments answer that cannot be read
- **WHEN** the deployments query is answered `200` with `deployments` holding no `edges`
- **THEN** `holders` fails with "Railway's answer to deployments cannot be read", and `prune` ends nothing

### Requirement: A failed call is named without an error's message
A store call answered with `errors`, or with a status outside `2xx` other than `429`, SHALL fail naming the
operation, the status, the number of errors, the first error's `extensions.code` where it is a plain word that is no
value sent, no line of one and not the token sent, and the connection; never an error's message, the request's
variables or the token. No request SHALL be retried.

#### Scenario: An error that repeats a multi-line value
- **WHEN** the upsert of a generated two-line value is answered `200` with one error whose message holds that value JSON-escaped and whose `extensions.code` is `EXAMPLE_CODE`
- **THEN** the push names "Railway answered variableCollectionUpsert with status 200 and 1 error(s) (code EXAMPLE_CODE), using the connection railway", and neither the value, a line of it nor its escaped form appears in the output

#### Scenario: A code that is no plain word
- **WHEN** the upsert is answered with one error whose `extensions.code` is `Example code, with words`
- **THEN** the push names "Railway answered variableCollectionUpsert with status 200 and 1 error(s), using the connection railway", without the code

#### Scenario: A code that is a line of a value
- **WHEN** the upsert of a generated two-line value whose second line is a plain word in capitals is answered with one error whose `extensions.code` is that line
- **THEN** the push names "Railway answered variableCollectionUpsert with status 200 and 1 error(s), using the connection railway", and that line appears nowhere in the output

#### Scenario: A code that is the token
- **WHEN** the upsert, sent with a generated token that is a plain word in capitals, is answered `200` with one error whose `extensions.code` is that token
- **THEN** the push names "Railway answered variableCollectionUpsert with status 200 and 1 error(s), using the connection railway", and the token appears nowhere in the output

#### Scenario: A status outside 2xx without errors
- **WHEN** the `variables` query is answered `503` with no `errors`
- **THEN** `verify` names "Railway answered variables with status 503 and 0 error(s), using the connection railway"

### Requirement: A call without a readable answer names the operation alone
A store call that gets no HTTP answer, or a `2xx` answer without `errors` whose body is no JSON object or lacks the
`data` the call reads, SHALL fail naming the operation alone, and no request SHALL be retried. A mutation's `data`
without the mutation's field is not such an answer: it is read as `false`.

#### Scenario: No answer
- **WHEN** the `variables` query gets no HTTP answer
- **THEN** `verify` names "Railway did not answer variables", and only one request was sent

#### Scenario: An answer that cannot be read
- **WHEN** the `variables` query is answered `200` with a body that is no JSON object
- **THEN** `verify` names "Railway's answer to variables cannot be read", and `prune` ends nothing

### Requirement: Over the rate limit the call names when Railway takes requests again
A `429` SHALL fail the call naming Railway's rate limit from `X-RateLimit-Limit` and the seconds of `Retry-After`,
each where Railway sends it, and no request SHALL be sent again.

#### Scenario: Over the rate limit
- **WHEN** the upsert is answered `429` with `Retry-After` `60` and `X-RateLimit-Limit` `100`
- **THEN** the push names "Railway's rate limit of 100 requests is used up at variableCollectionUpsert; it takes requests again in 60 seconds", and no second upsert is sent

### Requirement: A place marked production is a store of production
A Railway place SHALL be a store of production, whose question no flag answers, only where the table marks it
`production = true`.

#### Scenario: Overwrite does not answer for production
- **WHEN** `push --overwrite` would set a line of a place marked `production = true` and of one that is not
- **THEN** the production place is asked and the other is set without a question

### Requirement: The railway try proves a project token by its project and environment
A `railway` try of `token_type = "project"` SHALL send `projectToken { projectId environmentId }` with the line's
token as `Project-Access-Token`, and prove it only where both equal the try's `project` and `environment`. It SHALL
receive no variable, and a failure SHALL never name the token.

#### Scenario: A token of its project and environment
- **WHEN** the try of `prj-1` and `env-1` runs on a generated token and `projectToken` answers `prj-1` and `env-1`
- **THEN** the try answers "Railway takes it as a token of prj-1/env-1", and the request carried the token as `Project-Access-Token`

#### Scenario: A token of another environment
- **WHEN** `projectToken` answers `prj-1` and `env-2`
- **THEN** the try fails with "Railway takes it as a token of another project or environment"

#### Scenario: A token Railway refuses
- **WHEN** `projectToken` is answered `200` with an error of code `EXAMPLE_CODE`
- **THEN** the try fails with "Railway answered projectToken with status 200 and 1 error(s) (code EXAMPLE_CODE)", without the token

#### Scenario: A token Railway echoes as the code
- **WHEN** `projectToken`, sent with a generated token that is a plain word in capitals, is answered `200` with one error whose `extensions.code` is that token
- **THEN** the try fails with "Railway answered projectToken with status 200 and 1 error(s)", without the code, and the token appears nowhere in the output

### Requirement: The railway try proves an account or workspace token by its project
A `railway` try of `token_type = "account"` or `"workspace"` SHALL send `project(id) { id }` of its `project` with the
line's token as `Authorization: Bearer`, and prove it where the answer's `id` is that project. It SHALL receive no
variable.

#### Scenario: A workspace token that reads its project
- **WHEN** the try of `prj-1` with `token_type = "workspace"` runs on a generated token and `project` answers the id `prj-1`
- **THEN** the try answers "Railway reads the project prj-1 with it", and the request carried `Authorization: Bearer` and the token

### Requirement: keyrotator issues no Railway token
No step SHALL send a mutation that creates or deletes a Railway token (`projectTokenCreate`, `projectTokenDelete`,
`apiTokenCreate`, `apiTokenDelete`): a Railway token is a `by-hand` key, tried with the `railway` try (ARCHITECTURE
OQ-4; the provider is MAX-17).

#### Scenario: A by-hand Railway token through its life
- **WHEN** `check`, `rotate`, `push`, `verify` and `prune` run in turn for a `by-hand` key whose line `RAILWAY_TOKEN` is filled in a file without a store, with a `railway` try of `token_type = "project"` that `projectToken` answers with the try's project and environment
- **THEN** each exits 0, `check` having sent exactly one request, `projectToken`, and no request names `projectTokenCreate`, `projectTokenDelete`, `apiTokenCreate` or `apiTokenDelete`
