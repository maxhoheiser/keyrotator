# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 and 02 on `main`**: the model, the steps and their output, the store and provider protocols in Infisical's
  names (ARCHITECTURE §6), `NothingRuns`, `safety.ask` (one urllib request, no redirect; status, JSON object, headers;
  a body read up to `BODY_LIMIT`, 64 KiB, and a body that is cut or no JSON object read as `{}`), the seams handed to a
  built-in at construction as required fields with no default (01's design, Decision 3), the keychain connection
  `KeychainConnection(name, service, account, made_by, keychain)` that reads once from a terminal and keeps the value
  out of its `repr`, the table with its registry of types (02's design, Decision 5), the naming of a new key
  (`<base>-<UTC day>`) and `belongs`.
- **hausmeister's `scripts/rotate_keys.py`** (read, never run), the source of the port:
  - `ScalingoApplication` (L797-L897): `env-set --file` from a `0600` file of a temporary directory, `env` parsed with
    the key tool's `ASSIGNMENT`, `env-get`, `review-apps` matched against `<app>-pr<n>`, `ps` parsed with `CONTAINER`
    (name and `YYYY/MM/DD HH:MM:SS` start), `restart` then `ps` every `RESTART_PAUSE = 5` s for up to
    `RESTART_SECONDS = 180` s until no container from before is listed; `NothingRuns` where `ps` lists none;
    `holders` naming the containers that started before the store was seen to hold the lines; `production` from a
    hard-coded tuple of names; `plan` through `scalingo_plan` (L1780-L1790).
  - `scalingo_bearer` (L539-L545): the exchange; `account_bearer` (L549-L581): the login of a service account's CLI,
    kept in a home of its own, asked `whoami` and read from the CLI's `auth` file.
  - `ScalingoToken` (L584-L648): `create` (`POST /tokens` with the account's bearer, `201`), `issued` (`GET /tokens`),
    `revoke` (`DELETE /tokens/{id}`, `204`), `probe` (the exchange, then `GET /v1/apps/{name}` for `reaches` and
    `never`).
  - `try_scalingo` (L1378-L1381): the exchange alone, for a token of no key.
- **VENDOR-FACTS §4** states the REST calls, the regions, the exchange, the limit, and a cross-check of the code above.
  What it did not record (the containers, the review apps, the envelopes, pagination, the `Location`) this plan read
  on 2026-12-19 from developers.scalingo.com and from the sources of Scalingo's CLI and Go client at pinned commits
  (Vendor facts, below); task 1.1 copies each fact into §4 with its URL.

## Goals / Non-Goals

**Goals:**
- The store and the provider without the `scalingo` CLI and without any home of a CLI: REST alone, so a repository
  under `uvx` needs nothing installed.
- Every behaviour hausmeister's tests pin is kept: one call for a pair, one restart after it and a wait, the copies,
  `prune` waiting for an older container, no failure for an application that runs nothing.
- Both regions VENDOR-FACTS §4 lists; a step stays within Scalingo's 60 requests a minute on the largest table.

**Non-Goals:**
- Renewing a token in place (`PATCH /tokens/{id}/renew`): it ends the earlier one at once (VENDOR-FACTS §4), against
  ARCHITECTURE §7.
- Asking for a one-time code (OQ-7, Decision 11).
- Scaling, deploying, or making review apps: the store reads and writes variables and restarts what runs.
- Restarting one container type (`scope`): a key goes to every process of the application.
- `remove_secrets` and `validate_credentials()`: no step of this change calls them (Decisions 2 and 4).

## Decisions

### 1. The place (ARCHITECTURE §2, §5.3, §6)

```toml
[connections.scalingo]
type = "scalingo"
keychain = { service = "example-scalingo", account = "scalingo" }

[places.worker]
file = ".env.worker"
store = { type = "scalingo", app = "example-app", region = "osc-fr1", connection = "scalingo", production = true }
```

- `label` is `Scalingo application <app>`, `restarts` the application's name, as hausmeister prints them.
- `region` is `osc-fr1` or `osc-secnum-fr1`, the two VENDOR-FACTS §4 lists; the base is
  `https://api.<region>.scalingo.com/v1`. Any other region is refused by the table.
- `app` is lowercase letters, digits and hyphens, so it is one segment of a path. This is keyrotator's rule for a URL
  it builds, not a naming rule Scalingo documents. A name that comes from an answer (a review app, an operation id, a
  token id) is quoted with `urllib.parse.quote(name, safe="")` before it goes into a path, as hausmeister quotes a
  token id.
- `production` is a field, false by default. *Rejected:* hausmeister's tuple of production names: a table names its
  own production, and a review app (a copy) is never production.
- *Rejected:* keeping the CLI for the store, as hausmeister does. The CLI's tables are drawn for a person, its region
  and login are state of the machine, and every call a store makes has a documented REST form (VENDOR-FACTS §4).

### 2. The `scalingo` connection (ARCHITECTURE §2, §6 Connection; VENDOR-FACTS §4; hausmeister `scalingo_bearer`)

`connections.ScalingoConnection(name: str, token: KeychainConnection, ask: Ask, clock: Clock)`, a frozen dataclass:

- `secret() -> str` is the API token, read through `token` (01's `KeychainConnection`: from a terminal only, once, kept
  out of `repr`). It satisfies 01's `Connection` protocol.
- `bearer() -> str` is the bearer every request of a store or provider of this connection carries. The first call
  exchanges the token; a later call exchanges again once `clock.now()` is 50 minutes past the last exchange. The
  bearer and the time of its exchange live in a field outside `repr` and comparison.
- The exchange is `connections.scalingo_exchange(ask, token) -> str`:
  `POST https://auth.scalingo.com/v1/tokens/exchange` with `Authorization: Basic base64(":" + token)` (01's
  `safety.basic("", token)`), `Content-Type: application/json` and no body, as the docs' curl does (VENDOR-FACTS §4
  notes hausmeister sends an empty form body instead). A `200` whose `token` is a string is the bearer; anything else
  is `safety.refused(answer, "Scalingo, asked to exchange the token,")`, and the connection puts its name before it.
  The try (Decision 13) and the provider's check (Decision 10) call the same function with the line's token.
- **One object per connection.** 02's loader builds one object per `[connections.<name>]` into `Config.connections`
  and hands that object to every store and provider entry that names it, as it hands the OpenRouter connection to its
  provider. So every store of a run on one connection shares one bearer.
- **The missing item.** `made_by` is "make one in Scalingo's dashboard (https://dashboard.scalingo.com/account/tokens)
  signed in as the account it acts for, and store it with `security add-generic-password -U -s <service> -a <account>
  -w`, which asks for it". 01 builds the failure "the login keychain gives no <name>; <made_by>"; the name is
  `Scalingo API token for the connection <connection>`.
- **No `validate_credentials()`.** The exchange is the connection's first call and proves it; no step of this change
  calls a separate validation, so ARCHITECTURE §6's rule (added by the first change whose step calls it, as a MODIFIED
  `core/model` requirement) does not apply, and `core/model` is not modified.
- **No `from_key`.** A `from_key` connection reads a key of the table that a workflow uses too (ARCHITECTURE §2, the
  Deploybase Member key). A Scalingo connection's token is a management token made by hand that no store holds, and a
  connection that read the line of a `scalingo-token` key would issue that key's successor with, and in `prune`
  delete, the token it calls with. The table refuses the field.

*Rejected:* exchanging before each request: a push with a restart poll would make up to 40 exchanges against the limit
of 60 a minute. *Rejected:* exchanging once per process: a cycle over several applications with their restarts can
outlast the hour. *Rejected:* a bearer per store: two stores of one connection would exchange twice.

### 3. Time is a seam: `safety.Clock` (ARCHITECTURE §4; TESTING §1; a decision-log entry)

The renewal after 50 minutes and the restart's poll (5 seconds apart, 180 seconds at most) need the time and a pause.
ARCHITECTURE §4 and TESTING §1 name three seams handed through constructors (processes, HTTP, keychain), and a test
never patches the package. So time becomes a fourth seam:

```
class Clock(Protocol):
    def now(self) -> datetime: ...          # aware, UTC
    def sleep(self, seconds: float) -> None: ...
```

`safety.SystemClock()` answers `datetime.now(UTC)` and calls `time.sleep`. `ScalingoConnection.clock` and
`ScalingoStore.clock` are required fields with no default, as 01's seams are. The table hands every Scalingo
connection and store of one table the same clock, the way it hands them `ask`: a fourth field of 02's seams, which the
CLI fills with `SystemClock()` (Decision 14). The tests
hand a fake whose `sleep` moves `now` and records each pause, so no test sleeps. Task 1.2 adds the protocol, records
the deviation in ARCHITECTURE §13 (date, change 06, §4, the fourth seam and why), corrects §4 and §3's `safety.py`
line, and names the clock among the seams of TESTING §1.

*Rejected:* two fields `now` and `sleep`: two values that must agree with each other in a test. *Rejected:* counting
pauses instead of reading the time: a poll whose request takes 20 seconds would wait twelve minutes, not three.
*Rejected:* a clock private to the Scalingo module: 05 and 07 may wait too, and a seam belongs to `safety`.

### 4. Writing: one `PUT` (ARCHITECTURE §6 `sync_secrets`; VENDOR-FACTS §4)

`sync_secrets(lines)` sends `PUT /v1/apps/{app}/variables` with `{"variables": [{"name", "value"}, …]}`, every line of
the push in one call, so a pair is never half set and one restart follows. `apply(plan, lines)` sends the plan's
`changed` lines the same way, each value as the key tool's `value()` reads its line (the CLI read the quoted line
itself). Scalingo answers `200` with every variable it set, values included (Vendor facts): the store reads the
status alone, and the body is neither kept nor printed. A name is at most 64 characters and a value at most 32,768
(Vendor facts); the store sends what the file holds, and Scalingo's refusal names the call and the status
(Decision 12). `remove_secrets` is not added: no step removes a line, and it arrives with its first caller (01's
design, Decision 4), the live suite's cleanup (10), for which `DELETE /v1/apps/{app}/variables/{variable_id}` is
documented.

### 5. Reading: `GET` with values (ARCHITECTURE §6 `holds`, `get_secrets`, `plan`; VENDOR-FACTS §4)

`GET /v1/apps/{app}/variables` answers `{"variables": [{"id", "name", "value"}, …]}`, every variable "without
interpolating anything" (Vendor facts). `holds` compares the file's value with the application's and says
`<label> holds another value of <VARIABLE> than the file` where they differ or the name is missing, as hausmeister
does; `get_secrets(names)` answers the held values of the names; `plan` is hausmeister's `scalingo_plan`, ported
unchanged. `aliases` keeps its default: an alias variable holds a reference, never a key keyrotator wrote.

**An answer it cannot read fails, never reads as empty.** An answer without a `variables` list, or with an entry
without a string `name` and `value`, fails naming the application ("Scalingo answered the variables of example-app in
a shape this store cannot read"), so `plan` never takes a held name for fresh and `holds` never names it missing. An
answer that names a further page (`meta.pagination.next_page`) fails the same way, so a list Scalingo began to page
is never read as short. The same rule holds for the review apps, the containers and the tokens.

**64 KiB is enough, and more fails loudly.** `ask` reads 64 KiB of a body; a longer one is cut, does not parse, and
fails by the rule above, naming the application. 64 KiB hold about 200 variables of 300 bytes; the largest application
of the largest consumer has 82 lines in its template, beside the few its add-ons set. A consumer whose application
holds more raises the limit in a change of its own (08 adds a `limit` to `ask`); 06 does not depend on 08.

### 6. One read per store per step (the owner's decision; ARCHITECTURE §6; VENDOR-FACTS §4 limit)

01's `stores_of(target)` asks `copies()` once per target, and `holds` runs once per line and store (key tool
L1427-L1431); `holders` runs once per key and store. A `ScalingoStore` therefore keeps what it read, as `GitHubCli`
keeps `repository()`: the variables, the review apps (with the copies made from them, so each copy keeps its own
reads) and the containers, each read at most once. A `sync_secrets` or `apply` forgets the variables, and a
`restart` forgets the containers, so the next read asks Scalingo again. The memory is a field outside `repr` and
comparison and lives as long as the store, one table load.

Requests of a step on the largest table (ARCHITECTURE §11: six applications) with r open review apps:

| Step | Requests |
|---|---|
| `verify all` | 1 exchange + 6 review-app lists + (6 + r) variable reads = 13 + r |
| `prune all` | 6 review-app lists + (6 + r) container reads, plus the token calls of Decision 10 |
| `push all`, every store set | the 13 + r reads of verify, then per store one `PUT`, one container read, one `POST`, and one operation read every 5 seconds until done |

A restart of T seconds sends 3 + T/5 requests, so restarts that each take 20 seconds or more send at most 21 a minute.
Where restarts end within a few seconds and many review apps are open, the first minute of a `push all` can pass 60.
Then a `429` names the limit (Decision 12), nothing is retried, 01's push names the store as set and not restarted,
and `prune` keeps waiting for its older containers (Decision 9) until a person restarts it. *Rejected:* pacing every
request: it slows every table for a case of the largest one. *Rejected:* no memory: `verify all` alone would read
each application's variables once per line it holds.

### 7. Restart: the operation, followed by its id (ARCHITECTURE §6 `restart`; VENDOR-FACTS §4)

`restart()` reads the containers (Decision 9) and raises `NothingRuns` where there are none, before any `POST`. It
then sends `POST /v1/apps/{app}/restart` with `{}` (no `scope`: everything restarts). A `202` carries a `Location`
that points to the operation; the documented form is absolute and names the application
(`https://$SCALINGO_API_URL/v1/apps/example-app/operations/<id>`, Vendor facts). The store does what Scalingo's CLI
does: it takes the last segment of the `Location`'s path as the operation id and reads
`GET /v1/apps/{app}/operations/{id}` under its own region's base. So an absolute or a relative `Location`, or one on
another host, reaches the same documented call, and the bearer never goes to a host the `Location` names. It reads
the operation (`{"operation": {…, "status"}}`) 5 seconds after the `POST` and every 5 seconds after that until the
status is `done` (restarted) or `error`, for at most 180 seconds by the clock. Each outcome is a reason 01's push
prints after "SET, BUT NOT RESTARTED":

| Answer | Reason |
|---|---|
| `error` | `example-app was asked to restart and its operation ended in error: <error>` |
| still `pending` or `running` after 180 s | `example-app was asked to restart and its operation is still <status> after 180 seconds` |
| a `202` without a `Location`, or one whose path ends in no segment | `example-app was asked to restart and named no operation to follow` |
| any other status of the `POST` or of an operation read | the refusal of Decision 12 |
| an operation answer without `operation.status` | an answer it cannot read (Decision 5) |

The operation's `error` text passes through 01's `KEY_SHAPES` masking and is cut to 200 characters. The poll sends at
most 12 requests a minute. *Rejected:* hausmeister's comparison of `ps` before and after: the operation states the
outcome, and its `error` says why. *Rejected:* following the `Location` as a URL: the bearer would go wherever the
header points, and an absolute URL check would refuse a relative `Location` the docs do not exclude.

### 8. Copies: the review apps (ARCHITECTURE §6 `copies`; hausmeister `ScalingoApplication.copies`)

`copies()` reads `GET /v1/apps/{app}/scm_repo_link/review_apps`, which answers `{"review_apps": [{…, "app_name",
"parent_app_name"}, …]}` (Vendor facts), and answers one `ScalingoStore` per entry whose `parent_app_name` is the
application, named by its `app_name`, with the parent's region, connection, `ask` and clock and `production` false.
01's `stores_of` sends a line there unless its target is not copied. The docs show the answer of an application with
a repository link and say nothing of one without; Scalingo's Go client accepts only `200`, and its CLI prints "No
review apps found or specified app is not a parent app." for an empty list (Vendor facts), which suggests a `200` with
an empty list. Until the live suite settles it (Open questions, Q1): an answer other than a `200` with a
`review_apps` list fails naming the application and the status, never an empty list (the owner's decision). 01's
`push` then names the key as not pushed to that application, with the failure, so its lines go nowhere on that place
rather than to the parent alone, and `verify` and `prune` count a failure.

### 9. Who holds the earlier value: containers by their start (ARCHITECTURE §6 `holders`, §7)

`GET /v1/apps/{app}/ps` answers `{"containers": [{"id", "type", "type_index", "created_at", "deleted_at", "state",
…}, …]}` (Vendor facts). A container's name is `<type>-<type_index>` (`web-1`), which is the label Scalingo's CLI
prints; `label` itself is not in the docs' example, so the store builds the name from the documented fields. Its
start is `created_at`, parsed with `datetime.fromisoformat` and compared with `seen` as UTC instants (hausmeister
compared the first 19 characters). Every listed container counts, whatever its `state` or `deleted_at` says: a
container counted too long only keeps `prune` waiting. A name listed twice counts with its earlier start.

`holders(lines, seen)` names the containers that started before `seen`:
`web-1 of example-app started before it was seen to hold X_ID and X_KEY: restart example-app in Scalingo's dashboard,
or with `scalingo --region osc-fr1 --app example-app restart` where the CLI is installed`. The command is advice for a
person, never run; the CLI is optional. An answer without a `containers` list, or a container without a string
`type`, an integer `type_index` or a `created_at` it can parse, fails naming the application, so neither `holders` nor
`restart` takes it for an application without containers. `restart()` raises `NothingRuns` ("it runs no container;
one that starts reads the values as they are now") where the list is empty, so no `POST /restart` is ever sent to an
application without containers, and what Scalingo would answer to one needs no answer.

### 10. The token provider (ARCHITECTURE §6 Provider; hausmeister `ScalingoToken`; VENDOR-FACTS §4)

```toml
[keys.scalingo-ci]
base = "github-ci"
provider = { type = "scalingo-token", connection = "scalingo-ci", region = "osc-fr1",
             reaches = ["example-app"], never = ["other-app"] }
targets = [{ file = ".env.github.ci", variable = "SCALINGO_API_TOKEN" }]
```

`providers.scalingo.ScalingoToken(connection: ScalingoConnection, region: str, reaches: tuple[str, ...],
never: tuple[str, ...], ask: Ask)`:

| keyrotator | Call | hausmeister |
|---|---|---|
| `scope` | `Scalingo, the account of the connection <name>` | `Scalingo, account <account>` |
| `issue_credentials(name)` | `POST https://auth.scalingo.com/v1/tokens` `{"token": {"name": name}}` with the connection's bearer and no `X-Authorization-OTP`; `201`; `token.token` | `create` |
| `list_credentials()` | `GET /tokens`; `tokens[]` of `id`, `name`, `created_at`, `last_used_at`; Scalingo lists no deleted token, so `deleted` changes nothing | `issued` |
| `revoke_credentials(issued)` | `DELETE /tokens/{id}`, the id quoted; `204` ends it; `404` counts as ended | `revoke` (`204` only) |
| `check_active_credentials(held)` | `scalingo_exchange` of the held token, then `GET /v1/apps/{app}` of `region` for `reaches` (`200`) and `never` (not `200`) | `probe` |

- **A `404` of the delete counts as ended**, decided under ARCHITECTURE §6 ("a key already gone counts as ended")
  whatever Scalingo documents: the docs state `204` alone and nothing for an id already deleted. hausmeister's
  `test_a_token_is_deleted_by_its_id` asserts that a `404` fails; that assertion is dropped from the port and
  `test_a_token_already_gone` asserts the opposite (Decision 15).
- **The bearer for `POST /tokens`.** The docs' example of `POST /tokens` signs in with the account's username and
  password; Scalingo's Go client creates a token with the bearer an API token exchanges, and hausmeister sends the
  account's bearer (Vendor facts). The provider sends the connection's bearer; the live suite proves it (Q2).
- **No `rotate_credentials`**: a new token waits beside the earlier one (ARCHITECTURE §7).
- The connection holds a token of the account whose tokens the key rotates, made by hand and never rotated by this
  provider. *Rejected:* hausmeister's CLI home per service account (`account_bearer`): a layout of one machine and one
  repository, which ARCHITECTURE §2 replaces with a connection; the checks it made (`whoami` against the account name,
  the layout of the CLI's `auth` file) have no counterpart, because the probe's `reaches` and `never` prove whose token
  a new one is.
- A refused `POST /tokens` keeps hausmeister's way by hand: `Scalingo, asked for a new token, answers 403; make one
  named github-ci-20261206 in Scalingo's dashboard as the account of the connection scalingo-ci, write it into its
  line and run `update` for that place`. The account has no name keyrotator knows, so the connection names it.
- `check` fails with `other-app answers 200 (a token of the account of the connection scalingo-ci reads its own
  applications and none of the other side)`.

### 11. OQ-7: the one-time code (the owner's answer of 2026-12-19)

`POST /tokens` needs `X-Authorization-OTP` when the account has 2FA (VENDOR-FACTS §4). The owner chose option (c):
the tokens this provider rotates belong to a service account without 2FA that collaborates on its own applications
alone, and its connection's token is in the keychain; any account with 2FA keeps its token as a `by-hand` key tried by
the `scalingo` try (b). The provider sends no one-time code and asks for none, so the core gains no terminal question.
A `scalingo-token` key on an account with 2FA is refused by Scalingo and names the way by hand (Decision 10); its
status needs no answer. Task 8.1 records the answer on OQ-7 in ARCHITECTURE §12. *Rejected:* (a), asking for the code
on the terminal: a new kind of question in the core for one provider, for a code that lives seconds.

### 12. Refusals and the limit (VENDOR-FACTS §4)

Every answer outside `2xx` fails the call through `safety.refused`, naming what was asked and the status
(`Scalingo, asked for the variables of example-app, answers 503`); no answer at all is `… did not answer`. A `429`
adds Scalingo's limit: `…, answers 429: Scalingo allows 60 requests a minute`. Scalingo documents no rate-limit
header. No request is retried. No answer body is printed.

### 13. The `scalingo` try (hausmeister `try_scalingo`)

`providers.scalingo.ScalingoTry(ask: Ask)`, called with `token=`, sends `scalingo_exchange(ask, token)` and answers
"Scalingo exchanges it for a bearer token"; the bearer is thrown away. Whose token it is stays open, as in hausmeister.
02 allows a try on a `by-hand` key and on a probe, and on no other key: `try = { type = "scalingo" }` is the try of a
by-hand Scalingo token (OQ-7's (b)) or of a probe that `uses = { token = "<VARIABLE>" }`. Its role is `token`. It
lives beside the provider, as 01's `OpenRouterTry` lives beside `OpenRouterKey`.

### 14. The table: types added, nothing modified (ARCHITECTURE §5.3; 02's design, Decision 5)

02 states its built-in types as an open registry that each connector change adds to, so this change's `core/table`
delta is ADDED requirements only: the `scalingo` store, connection and try, and the `scalingo-token` provider, each
with its fields. Each type enters 02's registry as 02's built-ins do: an entry model, its union member and its case in
the function that builds its section (`connection_of`, `store_of`, `provider_of`, `try_of` in 02's design, Decision
5). The cases hand the store and the provider the one connection object of the name they give (Decision 2), and the
table's `ask` and clock from 02's build context. 02's seams are three required fields (02's design, Decision 6); task
7.1 adds the clock as a fourth, `clock: Clock`, which `cli.main` fills with `SystemClock()` beside `safety.ask` and
every test fills with the fake clock.

### 15. The port of hausmeister's tests (ARCHITECTURE D5; TESTING §2)

A ported test keeps its name and its assertion, its names of hausmeister's applications, accounts and keys becoming
`example-app`, `other-app`, `example-app-pr12`, the connection `scalingo-ci` and the key `scalingo-ci` with the base
`github-ci`; its transport assertions move from the CLI's words to the requests the fake `ask` records. These change
more, and the table is the record:

| hausmeister | keyrotator | What else changes |
|---|---|---|
| `test_only_a_production_application_is_a_store_of_production` | `test_only_a_place_marked_production_is_a_store_of_production` | the `production` field, not a tuple of names |
| `test_a_container_is_its_name_and_the_time_it_started` | same | `<type>-<type_index>` and `created_at` of `containers.json` |
| `test_a_container_that_started_before_the_application_held_a_key_holds_the_old_one` | same | the advice of Decision 9 |
| `test_a_restart_waits_until_no_container_from_before_is_listed` | `test_a_restart_waits_until_its_operation_is_done` | asserts `GET /ps`, `POST /restart`, the operation read until `done`, 5 s apart on the clock |
| `test_a_restart_that_leaves_a_container_from_before_is_named` | `test_a_restart_whose_operation_does_not_end_in_time_is_named` | through 01's push: the reason of Decision 7, exit 1 |
| `test_a_table_whose_rows_it_cannot_read_is_a_failure_and_no_empty_application` | `test_containers_it_cannot_read_are_a_failure_and_no_empty_application` | an answer without `containers`, a container without `created_at` |
| `test_a_push_names_an_application_without_a_container_and_fails_nothing` | same | through 01's push: also the `PUT`, no request to `/restart`, exit 0 |
| `test_a_push_names_an_application_it_restarted` | same | through 01's push: also the operation read until `done`, exit 0 |
| `test_a_new_token_is_made_by_the_account_its_own_cli_names` | `test_a_new_token_is_made_with_the_bearer_of_its_connection` | through 01's rotate: the connection's bearer, no `X-Authorization-OTP`, the line written |
| `test_without_a_terminal_no_login_is_read` | `test_without_a_terminal_the_connection_is_not_read` | the keychain's command in place of `scalingo as <account>` |
| `test_an_account_without_a_login_stops_before_its_cli_is_asked` | `test_an_empty_keychain_says_where_a_scalingo_token_is_made` | the connection's missing item (Decision 2) |
| `test_a_cli_signed_in_as_another_account_stops_before_any_request`, `test_a_login_file_of_another_layout_is_refused` | `test_a_connection_scalingo_refuses_stops_before_any_token_request` | a refused exchange of the connection's token |
| `test_a_refused_new_token_names_the_way_by_hand` | same | the text of Decision 10 |
| `test_a_token_is_deleted_by_its_id` | same | the `404` assertion is dropped (Decision 10) |
| `test_the_owner_s_token_fails_because_it_reaches_the_other_side` | same | the text of Decision 10 |
| `test_a_token_is_proven_by_the_applications_it_reaches` | same | "no CLI was asked" becomes "no process was started" |

The other 13 keep their names (tasks.md names each). The review apps' tests answer `review_apps.json` in place of the
CLI's table; the plan's tests read the held values from a `variables.json`-shaped answer.

## Vendor facts

Read 2026-12-19. Scalingo's CLI at `Scalingo/cli@558c03ff5a837215281196c75a0b05d4b3abffec`, its Go client at
`Scalingo/go-scalingo@731e706e92efca36acc01d372e086518ffe2e073`.

| Call or fact | Used by | Source |
|---|---|---|
| Regions `api.osc-fr1.scalingo.com`, `api.osc-secnum-fr1.scalingo.com`; base `/v1/` | Decision 1 | VF §4; https://developers.scalingo.com/ |
| `POST https://auth.scalingo.com/v1/tokens/exchange`, Basic with an empty user; `{"token"}`; one hour | Decisions 2, 13 | VF §4; https://developers.scalingo.com/tokens |
| 60 requests a minute, `429`, no headers | Decisions 6, 12 | VF §4; https://developers.scalingo.com/ |
| "Some resources … are paginated", with `meta.pagination`; a paginated call says so ("This endpoint supports pagination", child apps); the pages of the variables, containers, review apps and tokens do not | Decision 5 | https://developers.scalingo.com/ (Pagination), https://developers.scalingo.com/apps (List Child Apps) |
| The Go client reads those four lists in one request each, with no page parameter | Decision 5 | https://github.com/Scalingo/go-scalingo/blob/731e706e92efca36acc01d372e086518ffe2e073/env.go#L54-L60, …/apps.go#L336-L347, …/scm_repo_link.go#L240-L252, …/tokens.go#L66-L75 |
| `GET /v1/apps/{app}/variables` → `200` `{"variables": [{"id", "name", "value"}]}`, "All the variables are returned, without interpolating anything" | Decision 5 | https://developers.scalingo.com/environment |
| `PUT /v1/apps/{app}/variables` → `200` `{"variables": [{"id", "name", "value"}]}`; names at most 64 characters, values at most 32,768 | Decision 4 | https://developers.scalingo.com/environment |
| `GET /v1/apps/{app}/ps` → `200` `{"containers": [{"id", "type", "type_index", "created_at", "deleted_at", "state", …}]}`; the example lists a `web` and a `one-off` container | Decision 9 | https://developers.scalingo.com/apps (Get Containers List) |
| The CLI's `ps` prints a container's `label`, a field the docs' example lacks | Decision 9 | https://github.com/Scalingo/cli/blob/558c03ff5a837215281196c75a0b05d4b3abffec/apps/ps.go#L29 |
| `POST /v1/apps/{app}/restart`, `scope` empty or null restarts everything; `202`, empty body; follow the `Location`, "pointing to an `operation` resource" | Decision 7 | https://developers.scalingo.com/apps (Restart an Application) |
| The `Location` of an operation, as documented for the scale: `https://$SCALINGO_API_URL/v1/apps/example-app/operations/52fd2357356330032b080000` | Decision 7 | https://developers.scalingo.com/apps (Scale an Application) |
| The Go client's restart expects `202` and returns the raw `Location`; the CLI takes the last segment of its path as the operation id and reads the operation of the app by that id | Decision 7 | https://github.com/Scalingo/go-scalingo/blob/731e706e92efca36acc01d372e086518ffe2e073/apps.go#L290-L307, https://github.com/Scalingo/cli/blob/558c03ff5a837215281196c75a0b05d4b3abffec/apps/operation_waiter.go#L53-L67 |
| `GET /v1/apps/{app}/operations/{id}` → `200` `{"operation": {"id", "created_at", "finished_at", "status", "type", "error"}}`; `status` `pending`, `running`, `done`, `error` | Decision 7 | https://developers.scalingo.com/operations |
| `GET /v1/apps/{app}/scm_repo_link/review_apps` → `{"review_apps": [{"id", "app_id", "app_name", "parent_app_id", "parent_app_name", "created_at", …}]}` | Decision 8 | https://developers.scalingo.com/scm_repo_link (List Review Apps) |
| The Go client accepts only `200` for that list; the CLI prints "No review apps found or specified app is not a parent app." for an empty one | Decision 8 | https://github.com/Scalingo/go-scalingo/blob/731e706e92efca36acc01d372e086518ffe2e073/scm_repo_link.go#L240-L252, https://github.com/Scalingo/cli/blob/558c03ff5a837215281196c75a0b05d4b3abffec/internal/boundaries/out/renderer/table/review_apps_list.go#L27-L30 |
| `GET /v1/apps/{app}` → `200` | Decision 10 | VF §4; https://developers.scalingo.com/apps |
| `GET /tokens` → `200` `{"tokens": [{"id", "name", "created_at", "last_used_at"}]}` (the example has trailing commas, so it is no valid JSON); `POST /tokens` → `201` `{"token": {…, "token"}}`; `DELETE /tokens/{id}` → `204`; nothing for an id already deleted | Decision 10 | VF §4; https://developers.scalingo.com/tokens |
| The docs' `POST /tokens` example signs in with `-u "<username>:<password>"`; the Go client's `TokenCreate` posts through the auth API client, which carries the bearer an API token exchanges | Decision 10 | https://developers.scalingo.com/tokens; https://github.com/Scalingo/go-scalingo/blob/731e706e92efca36acc01d372e086518ffe2e073/tokens.go#L119-L130, …/client.go#L208-L225 |
| Dates ISO 8601, `YYYY-MM-DDThh:mm:ss.μμμZ` | Decision 9 | https://developers.scalingo.com/ (Dates) |
| The dashboard's tokens page `https://dashboard.scalingo.com/account/tokens` | Decision 2 | VF §4; https://developers.scalingo.com/ |

## Libraries

None new. The standard library as 01 uses it: `safety.ask` (urllib, no redirect), `base64` through `safety.basic`;
`datetime.fromisoformat`, which reads `Z` and fractional seconds since Python 3.11 (docs.python.org, `datetime`;
checked on 3.13.14 with `2021-03-19T15:01:25.088Z` and `2014-09-10T10:17:52.690+02:00`); `urllib.parse.quote` and
`urllib.parse.urlsplit` for the path segments; `time.sleep` inside `SystemClock` alone.

## Risks / Trade-offs

- [A clock that runs behind Scalingo's] → a container started just before `seen` could pass as started after; the
  line names both times, and the push restarts every container right after the write anyway.
- [A large table in the first minute of a push] → a `429` (Decision 6): named, not retried, and `prune` keeps waiting.
- [The connection's token never expires and cannot be scoped] (VENDOR-FACTS §4) → it is kept in the keychain only,
  read from a terminal alone (01), and its account is a service account without other reach (Decision 11).
- [The review apps of an application without a repository link answer something other than a `200`] (Q1) → `push`,
  `verify` and `prune` fail for that application until the live suite settles it; nothing is skipped silently.
- [`POST /tokens` refuses a bearer] (Q2) → `rotate` names the way by hand; the store is unaffected.
- [Review apps of a parent made while a push runs] → a review app made after the list is not set; the next `verify`
  names it.

## Migration Plan

hausmeister's adoption change replaces its `ScalingoApplication` and `ScalingoToken` with these types: each
`ScalingoApplication("<app>")` place becomes `{ type = "scalingo", app, region = "osc-fr1", connection, production }`.
Its stores read today with the owner's CLI login (plain `scalingo`); that login becomes a `scalingo` connection holding
an API token of the owner's account in the keychain, which the owner makes in the dashboard once. Each service
account's CLI home becomes a `scalingo` connection holding a token of that account. The ledger's store labels are
unchanged (`Scalingo application <app>`), so the stores it saw stay seen.

## Open Questions

- **OQ-7** (ARCHITECTURE §12): answered by the owner on 2026-12-19, option (c) with (b) (Decision 11); task 8.1 records
  it.
- New, added to ARCHITECTURE §12 by task 8.1 and probed by the live suite (10) on its sandbox app:
  - **Q1** What `GET /v1/apps/{app}/scm_repo_link/review_apps` answers for an application without a repository link.
    Until then: anything but a `200` with a list fails naming the application (Decision 8).
  - **Q2** Whether `POST https://auth.scalingo.com/v1/tokens` takes the connection's bearer, as Scalingo's Go client
    sends it, where the docs' example signs in with a username and password. Until then: the bearer, and a refusal
    names the way by hand (Decision 10).
- Settled by this plan from the sources above, no longer open: the containers with their start (Decision 9), the
  review apps' call (Decision 8), the envelopes and pagination (Decision 5), the form of the `Location` (Decision 7);
  a restart of an application without containers is never sent (Decision 9); a deleted token's `404` counts as ended
  (Decision 10); the status of `POST /tokens` without a one-time code needs no answer (Decision 11).
