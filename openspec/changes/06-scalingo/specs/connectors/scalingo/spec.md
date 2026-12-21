# Spec Delta

## Purpose

A Scalingo application as a store and a Scalingo API token as a key keyrotator issues: the variables are written and
read through Scalingo's REST API, the application is restarted and waited for after a push, its review apps are its
copies, its containers tell `prune` who may still hold an earlier key, and a token is proven by the applications it
reaches (VENDOR-FACTS §4).

## ADDED Requirements

### Requirement: Requests go to Scalingo with a bearer of the connection
A Scalingo store's requests SHALL go under `https://api.<region>.scalingo.com/v1/apps/<app>/` of its place with its
connection's bearer as `Authorization: Bearer`, and no request of the store, connection, provider or try SHALL follow
a redirect. No token, bearer or value SHALL reach output, a log line, an exception, a `repr` or a command line.

#### Scenario: A place of the SecNumCloud region
- **WHEN** the store of a place with `app = "example-app"` and `region = "osc-secnum-fr1"` reads its variables, its review apps and its containers
- **THEN** every request goes under `https://api.osc-secnum-fr1.scalingo.com/v1/apps/example-app/` and carries `Authorization: Bearer` with the bearer its connection exchanged

#### Scenario: Nothing secret is shown
- **WHEN** a push, a `verify` and a `prune` run on a Scalingo place with a generated token, bearer and value
- **THEN** the captured output, the log, every exception and the `repr` of the connection and the store hold none of the three, and no process is started

#### Scenario: No token is shown
- **WHEN** `rotate`, `list`, `check` and `prune` run on a `scalingo-token` key with a generated connection token, bearer and new token
- **THEN** the captured output, the log, every exception and the `repr` of the provider and its connection hold none of the three, and no process is started

### Requirement: The connection exchanges its token for a bearer of one hour
A `scalingo` connection SHALL send its keychain token to `POST https://auth.scalingo.com/v1/tokens/exchange` as the
password of HTTP Basic with an empty user, use the `200` answer's `token` as the bearer of every store and provider
that names the connection, and exchange again once that bearer is 50 minutes old. A refused exchange SHALL fail naming
the connection and the status before any other request.

#### Scenario: One exchange serves a run
- **WHEN** a push and then a `verify` run within one minute on two places whose stores name one connection
- **THEN** exactly one request reaches `/v1/tokens/exchange`, with `Authorization: Basic` of an empty user and the token, and every other request carries the bearer it answered

#### Scenario: A bearer of 50 minutes is exchanged again
- **WHEN** the connection's bearer is asked for again 50 minutes after its exchange
- **THEN** a second exchange is sent, and the bearer it answered is the one given

#### Scenario: A refused exchange
- **WHEN** the exchange is answered `401` and the store then reads its variables
- **THEN** the read fails naming the connection `scalingo` and that Scalingo, asked to exchange the token, answers `401`, and no request reaches `/v1/apps/`

### Requirement: A missing Scalingo token says where one is made
Where the keychain holds no item for a `scalingo` connection, reading it SHALL fail naming the connection, the tokens
page of Scalingo's dashboard and the `security add-generic-password` line with the connection's service and account,
and SHALL send nothing.

#### Scenario: An empty keychain
- **WHEN** the keychain holds no item for the connection `scalingo` with the service `example-scalingo` and the account `scalingo`
- **THEN** reading its bearer fails with "the login keychain gives no Scalingo API token for the connection scalingo; make one in Scalingo's dashboard (https://dashboard.scalingo.com/account/tokens) signed in as the account it acts for, and store it with `security add-generic-password -U -s example-scalingo -a scalingo -w`, which asks for it", and no request is sent

### Requirement: A store reads each list once until it writes
A Scalingo store SHALL read its application's variables, review apps and containers at most once each. Setting its
variables SHALL make the next read of the variables ask again, and a restart SHALL do the same for the containers, so
one step reads each list of a store at most once.

#### Scenario: Two keys of one place
- **WHEN** `verify` runs on two keys whose lines are both in the place of `example-app`
- **THEN** one request reads `/v1/apps/example-app/variables` and one reads `/v1/apps/example-app/scm_repo_link/review_apps`

#### Scenario: A read after a write
- **WHEN** the store has read its variables, then sets a line, then is asked whether it holds a line
- **THEN** a second request reads `/v1/apps/example-app/variables`

### Requirement: A push sets every line in one call
`sync_secrets` SHALL send every line of one push in one `PUT /v1/apps/{app}/variables` whose body is
`{"variables": [{"name": …, "value": …}, …]}`, so that one restart gives every process all of them, and SHALL start
no process.

#### Scenario: A pair in one call
- **WHEN** a push sets a key that is a pair, `EXAMPLE_ACCESS_KEY_ID` and `EXAMPLE_SECRET_ACCESS_KEY`
- **THEN** exactly one `PUT` reaches `/v1/apps/example-app/variables` naming both, and no process is started

### Requirement: A push restarts the application and waits for its operation
After a push set lines, `restart` SHALL send `POST /v1/apps/{app}/restart`, take the operation id from the last path
segment of the `202`'s `Location`, and read `GET /v1/apps/{app}/operations/{id}` of its own region every 5 seconds
until it is `done`, for at most 180 seconds. An `error`, a longer wait, or a `202` that names no operation SHALL be
named as a restart that did not happen.

#### Scenario: The operation ends done
- **WHEN** a push sets a line of `example-app`, whose restart is answered `202` with the `Location` of an operation that answers `running`, then `done`
- **THEN** the push prints `Scalingo application example-app: restarted` and exits 0, and the two reads of the operation were 5 seconds apart on the clock

#### Scenario: The operation ends in error
- **WHEN** the operation of the push's restart answers `error` with the error `container web-1 failed to restart`
- **THEN** the push prints a line holding `SET, BUT NOT RESTARTED` and `its operation ended in error: container web-1 failed to restart`, and exits 1

#### Scenario: The operation does not end in time
- **WHEN** the operation of the push's restart still answers `running` 180 seconds after the `POST`
- **THEN** the push prints a line holding `SET, BUT NOT RESTARTED` and `its operation is still running after 180 seconds`, reads the operation no more, and exits 1

#### Scenario: A Location on another host
- **WHEN** the `202` names the `Location` `https://other.example.com/v1/apps/example-app/operations/op-1`
- **THEN** no request reaches `other.example.com`, and the operation is read at `https://api.osc-fr1.scalingo.com/v1/apps/example-app/operations/op-1`

#### Scenario: A relative Location
- **WHEN** the `202` names the `Location` `/v1/apps/example-app/operations/op-1`
- **THEN** the operation is read at `https://api.osc-fr1.scalingo.com/v1/apps/example-app/operations/op-1`

#### Scenario: No operation to follow
- **WHEN** the `202` carries no `Location`
- **THEN** `restart` answers that `example-app` was asked to restart and named no operation to follow, and no operation is read

### Requirement: Verify compares the value the application holds
`holds` SHALL read `GET /v1/apps/{app}/variables` and prove a line whose value equals the file's; another value or a
missing name SHALL be named without either value. `get_secrets` SHALL answer the held values of the names asked. An
answer without a `variables` list of names and values, or one that names a further page, SHALL fail naming the
application and never be read as empty.

#### Scenario: The same value
- **WHEN** the application holds the file's value of `EXAMPLE_TOKEN`
- **THEN** `holds` proves the line

#### Scenario: Another value
- **WHEN** the application holds another value of `EXAMPLE_TOKEN`
- **THEN** `holds` says `Scalingo application example-app holds another value of EXAMPLE_TOKEN than the file`, holding neither value

#### Scenario: Variables it cannot read
- **WHEN** the variables are answered `200` with a body that holds no `variables` list
- **THEN** `holds` fails naming `example-app` and that its variables are in a shape the store cannot read, and names no line as missing

### Requirement: An update sets only what differs
`plan` SHALL set the filled lines the application lacks or holds with another value, and list the lines it holds with
the same value as the same, those it lacks as fresh, placeholders as unfilled, and names it holds that the file lacks
as extra. A quoted line SHALL be compared by its value.

#### Scenario: Only what the application lacks or holds differently is set
- **WHEN** the file holds `A=1`, `B=2`, `C=3` and `D=<d>`, and the application holds `A=1`, `B=old` and `E=5`
- **THEN** the plan sets `B` and `C`, lists `A` as the same, `C` as fresh, `D` as unfilled and `E` as extra

#### Scenario: A quoted line is the value the application holds
- **WHEN** the file holds `ASSIGN="a b"` and the application holds `ASSIGN` as `a b`
- **THEN** the plan sets nothing

### Requirement: The review apps of an application are its copies
`copies()` SHALL read `GET /v1/apps/{app}/scm_repo_link/review_apps` and be one store per entry whose
`parent_app_name` is the application, named by its `app_name`, so that `push`, `verify` and `prune` count them. A
line its key marks as not copied SHALL go to no review app. An answer other than a `200` with a `review_apps` list
SHALL fail naming the application and the status, never be an empty list.

#### Scenario: Two review apps
- **WHEN** the review apps of `example-app` are answered with `example-app-pr12` and `example-app-pr7`, each with the parent `example-app`
- **THEN** `copies()` are the stores of `example-app-pr12` and `example-app-pr7`

#### Scenario: No review app
- **WHEN** the review apps of `example-app` are answered `200` with an empty list
- **THEN** `copies()` is empty

#### Scenario: Review apps it cannot read
- **WHEN** the review apps of `example-app` are answered `404`
- **THEN** `copies()` fails naming `example-app` and `404`

#### Scenario: A line that is not copied
- **WHEN** a push sets a line whose target is marked as not copied, and `example-app` has the review app `example-app-pr12`
- **THEN** no request reaches `/v1/apps/example-app-pr12/`

### Requirement: Prune waits for a container that started before the application held the key
`holders` SHALL read `GET /v1/apps/{app}/ps` and name each container, as `<type>-<type_index>`, whose `created_at` is
before the time the store was seen to hold the lines, with how to restart the application. A container listed twice
SHALL count with its earlier start. An answer it cannot read SHALL fail, never count as an application without
containers.

#### Scenario: A container from before
- **WHEN** the container of type `web` and index 1 started at `2026-12-06T19:09:57.088Z` and the store was seen to hold `X_ID` and `X_KEY` at `2026-12-06T22:45:00Z`
- **THEN** `holders` names `web-1 of example-app started before it was seen to hold X_ID and X_KEY`, and how to restart `example-app` in Scalingo's dashboard

#### Scenario: Every container started after
- **WHEN** every container started at or after the time the store was seen to hold the lines
- **THEN** `holders` names nothing

#### Scenario: A container listed twice
- **WHEN** `web-1` is listed as started at `2026-12-06T19:09:57.088Z` and again at `2026-12-07T00:10:00.000Z`
- **THEN** it counts as started at `2026-12-06T19:09:57.088Z`

#### Scenario: Containers it cannot read
- **WHEN** the containers are answered without a `containers` list, or with a container that has no `created_at`
- **THEN** `holders` and `restart` fail naming the application, and neither counts it as running nothing

### Requirement: An application with nothing running is no failure
A push to an application whose containers are answered as an empty list SHALL set its lines, send no restart, say
that nothing was restarted because one that starts reads the values as they are now, and count no failure.

#### Scenario: No container
- **WHEN** a push sets a line of `example-app`, whose containers are answered as an empty list
- **THEN** one `PUT` set the line, no request reaches `/restart`, the push prints `Scalingo application example-app: nothing restarted: it runs no container; one that starts reads the values as they are now`, and it exits 0

### Requirement: A place marked production is a store of production
A Scalingo place SHALL be a store of production, whose question no flag answers, only where the table marks it
`production = true`; a review app of it SHALL not be.

#### Scenario: Overwrite does not answer for production
- **WHEN** `push --overwrite` would set a line of a place marked `production = true` and of one that is not
- **THEN** the production place is asked and the other is set without a question

#### Scenario: A review app is no store of production
- **WHEN** the store of a place marked `production = true` has the review app `example-app-pr12`
- **THEN** that store is a store of production, the store of `example-app-pr12` is not, and neither is the store of a place that is not marked

### Requirement: Scalingo's limit and refusals are named, never retried
A `429` SHALL fail the call naming Scalingo's limit of 60 requests a minute; any other status outside `2xx` SHALL fail
naming the call and the status. No request SHALL be retried, and the restart's poll SHALL send at most 12 requests a
minute.

#### Scenario: Over the limit
- **WHEN** the `PUT` of `sync_secrets` is answered `429`
- **THEN** it fails with `Scalingo, asked to set the variables of example-app, answers 429: Scalingo allows 60 requests a minute`, and no second request is sent

### Requirement: A new token is issued with the bearer of the connection
`rotate` of a `scalingo-token` key SHALL send `POST https://auth.scalingo.com/v1/tokens` with
`{"token": {"name": <name>}}`, its connection's bearer and no one-time code, and take the `201` answer's
`token.token` as the key. Any other answer SHALL fail naming the status and the way by hand: a token of that name made
in the dashboard as the connection's account, written into its line, then `update`.

#### Scenario: A new token
- **WHEN** `rotate` makes the key `scalingo-ci` with the base `github-ci` and the answer is `201` with a generated token
- **THEN** the request names `github-ci-<the UTC day>`, carries the connection's bearer and no `X-Authorization-OTP` header, and the generated token is written into the key's line

#### Scenario: A refused new token names the way by hand
- **WHEN** the token request for `github-ci-20261206` is answered `403`
- **THEN** it fails with "Scalingo, asked for a new token, answers 403; make one named github-ci-20261206 in Scalingo's dashboard as the account of the connection scalingo-ci, write it into its line and run `update` for that place", and nothing is written

### Requirement: The account's tokens are listed by name and date
`list` SHALL read `GET https://auth.scalingo.com/v1/tokens` and show each token's id, name, creation and last use,
never a value; an answer other than a `200` with a `tokens` list SHALL fail naming the account of the connection. A
token whose name does not start with the key's base SHALL not be the key's.

#### Scenario: The tokens of the account
- **WHEN** the answer lists two tokens with ids, names, `created_at` and `last_used_at`
- **THEN** `list` shows both by name and date and no token value

#### Scenario: Only a token named after its key is the key's own
- **WHEN** the account holds `github-ci-20261206` and `Scalingo CLI - a-machine`
- **THEN** the first is the key's and the second is not, so `prune` never ends it

### Requirement: A token is deleted by its id
`prune` SHALL end a token with `DELETE https://auth.scalingo.com/v1/tokens/{id}`: `204` ends it, `404` counts as
ended because a key already gone is ended, and any other status SHALL fail naming the token's name.

#### Scenario: A token is deleted by its id
- **WHEN** `prune` ends the token `github-ci-20261101` with the id `tok_1` and the answer is `204`
- **THEN** one `DELETE` reached `/v1/tokens/tok_1` and the token counts as ended

#### Scenario: A token already gone
- **WHEN** the `DELETE` of `github-ci-20261101` is answered `404`
- **THEN** the token counts as ended and nothing fails

### Requirement: A token is proven by the applications it reaches
`check` SHALL exchange the token, then read `GET /v1/apps/{app}` of the provider's region for each application of
`reaches`, which SHALL answer `200`, and of `never`, which SHALL not. A refused exchange or a wrong answer SHALL be
named by application and status, never by the token.

#### Scenario: A token is proven by the applications it reaches
- **WHEN** `example-app` of `reaches` answers `200` and `other-app` of `never` answers `404`
- **THEN** `check` proves the token

#### Scenario: A token that reaches the other side
- **WHEN** `other-app` of `never` answers `200`
- **THEN** `check` fails with `other-app answers 200 (a token of the account of the connection scalingo-ci reads its own applications and none of the other side)`

#### Scenario: A token that misses an application of its own
- **WHEN** `example-app` of `reaches` answers `404`
- **THEN** `check` fails naming `example-app answers 404`

#### Scenario: A token Scalingo refuses
- **WHEN** the exchange of the token is answered `401`
- **THEN** `check` fails with `Scalingo, asked to exchange the token, answers 401` and no application is asked

### Requirement: A token is never renewed in place
The provider SHALL never send `PATCH /tokens/{id}/renew`, which ends the earlier token at once (VENDOR-FACTS §4): a new
token is issued beside the earlier one, which stays valid until `prune` ends it.

#### Scenario: Rotate leaves the earlier token alone
- **WHEN** `rotate` makes a new token while the account holds the earlier one
- **THEN** no request reaches a path ending in `/renew` and no `DELETE` is sent

### Requirement: The scalingo try exchanges the token and nothing else
A `scalingo` try SHALL send the line's token to `POST https://auth.scalingo.com/v1/tokens/exchange` as the password of
HTTP Basic, answer that Scalingo exchanges it, and on another status fail naming it. Neither the token nor the bearer
SHALL appear in its answer.

#### Scenario: Scalingo gets the token as the password of Basic
- **WHEN** the try runs on a generated token and the exchange answers `200` with a generated bearer
- **THEN** one `POST` carries `Authorization: Basic` of an empty user and the token, and the answer holds neither the token nor the bearer

#### Scenario: Scalingo refusing the token is a failure
- **WHEN** the exchange answers `401`
- **THEN** the try fails with `Scalingo, asked to exchange the token, answers 401`
