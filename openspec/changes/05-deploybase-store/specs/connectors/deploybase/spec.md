# Spec Delta

## Purpose

A Deploybase project and one of its scopes as a store: keyrotator writes a place's lines through Deploybase's env-var
API with a Member key, proves them by the date Deploybase set them, and starts a build of the default branch where a
value reaches a deployment only when it is built (VENDOR-FACTS §5).

## ADDED Requirements

### Requirement: Requests carry the connection's key and reach Deploybase alone
Every request of the store SHALL go to `https://api.deploybase.eu/api/v1/` with the key of its connection as
`Authorization: Bearer`, SHALL follow no redirect, SHALL put an entry id from an answer into its path as one
percent-encoded segment, and SHALL never put the key or a value of a line into output, a log line, an exception or a
command line.

#### Scenario: A list carries the bearer and shows no value
- **WHEN** `holds` of the place `site` is asked for a line of a generated value through a connection that holds a generated key
- **THEN** one `GET` reaches `https://api.deploybase.eu/api/v1/projects/prj_example/env` with that key as bearer, and neither the key nor the value is in the captured output, the log or the answer of `holds`

#### Scenario: A redirect is not followed
- **WHEN** the list of variables is answered `302` with a `Location` on another host
- **THEN** no request reaches that host, and `holds` fails naming the status `302`

#### Scenario: An entry id is one path segment
- **WHEN** the list answers the scope's `INDEXNOW_KEY` with the id `env_1/../../api-keys` and `sync_secrets` sets it
- **THEN** the `PATCH` goes to `/api/v1/projects/prj_example/env/env_1%2F..%2F..%2Fapi-keys`, and no request path starts with `/api/v1/api-keys`

### Requirement: A push writes each line into the place's scope
`sync_secrets` SHALL list the project's variables once, change each line whose name the scope holds with
`PATCH /api/v1/projects/{id}/env/{envVarId}` carrying `value` and `targets`, and add each other line with
`POST /api/v1/projects/{id}/env` carrying `key`, `value`, `environment` (the scope) and `targets`, never the bulk
import. A refused write SHALL stop the rest, naming the lines written before it and the line refused.

#### Scenario: A name the scope holds is changed in place
- **WHEN** the list holds `INDEXNOW_KEY` under `production` with the id `env_1` and `sync_secrets` of a production place sets it
- **THEN** one `PATCH` reaches `/api/v1/projects/prj_example/env/env_1` with the value and the place's targets, and no `POST` to `/env` is sent

#### Scenario: A new name is added to the scope
- **WHEN** the list holds no `INDEXNOW_KEY` under `production` and `sync_secrets` of a production place with both targets sets it
- **THEN** one `POST` to `/api/v1/projects/prj_example/env` carries `key` `INDEXNOW_KEY`, the value, `environment` `production` and `targets` `["build", "runtime"]`

#### Scenario: A write refused partway
- **WHEN** `sync_secrets` sets `INDEXNOW_KEY` and then `OTHER_KEY`, and the write of `OTHER_KEY` is answered `422`
- **THEN** it fails naming `INDEXNOW_KEY` as written and `OTHER_KEY` as refused with `422`, sends nothing after that write, and the failure holds no value

### Requirement: A written line is listed again
After its writes, `sync_secrets` SHALL list the project's variables once more and fail, naming the line as written,
where the scope lists no entry of a written line, or where the entry it changed lists the same `updated_at` as before
the write, since `verify` could then not prove it by date.

#### Scenario: A change that did not move updated_at
- **WHEN** the list after the `PATCH` of `INDEXNOW_KEY` shows the same `updated_at` as the list before it
- **THEN** `sync_secrets` fails naming `INDEXNOW_KEY` as written and its `updated_at` as unchanged, and sends no further request

### Requirement: A name under the other scope of the same builds is refused
The store SHALL write and count only entries whose `environment` is its scope. Where the scope that reaches the same
builds (`all` beside `production` or `preview`, either beside `all`) holds a name, `sync_secrets` SHALL refuse before
any write and `holds` SHALL fail, naming the entry there by scope and id and that one is deleted at Deploybase, since
which entry a build gets is not stated.

#### Scenario: A push meets the name under all
- **WHEN** the list holds `INDEXNOW_KEY` under `all` alone with the id `env_2` and `sync_secrets` of a production place sets it
- **THEN** it fails naming `INDEXNOW_KEY` under `all` with `env_2` and that one entry is deleted at Deploybase first, and no write is sent

#### Scenario: The same name under all and production
- **WHEN** the list holds `INDEXNOW_KEY` under `production`, updated after the files held the key, and under `all`
- **THEN** `holds` of the production place fails naming `INDEXNOW_KEY` under both `production` and `all`

#### Scenario: Production and preview do not overlap
- **WHEN** the list holds `INDEXNOW_KEY` under `production`, updated after the files held the key with the place's targets, and under `preview`
- **THEN** `holds` of the production place proves the line

### Requirement: Verify proves a line by the date and the targets Deploybase lists
`holds` SHALL prove a line when the scope's entry of its name lists an `updated_at` at or after the time the files hold
the key and the place's targets, and SHALL otherwise say why, naming the variable, the store and the date it was last
set or `never`, or both lists of targets. It SHALL never read or compare a value. An `updated_at` that is no time SHALL
fail naming the field, never the answer.

#### Scenario: Set after the files held the key
- **WHEN** the files hold the key since `2026-12-01T10:00:00Z` and the scope's entry with the place's targets was updated at `2026-12-01T10:05:00Z`
- **THEN** `holds` proves the line and no value is requested

#### Scenario: Set before the files held the key
- **WHEN** the files hold the key since `2026-12-01T10:00:00Z` and the scope's entry was updated at `2026-11-02T08:00:00Z`
- **THEN** `holds` names the variable, the store and both dates

#### Scenario: Not set in the scope
- **WHEN** the scope holds no entry of the variable
- **THEN** `holds` names the variable as last set `never` in the store

#### Scenario: No time to hold it against
- **WHEN** `holds` is asked with no time since which the files hold the key
- **THEN** it names the variable as given back to nobody with nothing to say since when the files hold it

#### Scenario: Other targets
- **WHEN** the scope's entry was updated after the files held the key with the targets `["runtime"]`, and the place's targets are `["build"]`
- **THEN** `holds` names the variable, `runtime` as the targets Deploybase lists and `build` as the place's

#### Scenario: An updated_at that is no time
- **WHEN** the scope's entry lists an `updated_at` that reads as no time
- **THEN** `holds` fails naming the field `updated_at` of the variable, and the failure holds no text of the answer

### Requirement: An update plans the whole file by its template
`plan` SHALL set every filled line its template lists, marking those the scope lacks as new, and list lines holding a
placeholder or nothing as unfilled, lines the template lacks as unknown and never set, and names only the scope holds
as extra, planning nothing as the same. Before any write it SHALL refuse a place without a template, naming its store
and its templates folder, and a line it would set that the overlapping scope holds, naming that entry.

#### Scenario: The plan of a site file
- **WHEN** the template lists `A`, `B` and `E`, the file holds `A` and `E` filled, `B=change-me` and `D` filled, and the scope holds `A` and `C`
- **THEN** the plan sets `A` and `E` with `E` new, lists `B` as unfilled, `D` as unknown and `C` as extra, and lists no name as the same

#### Scenario: A place without a template
- **WHEN** `plan` runs for the production place `site`, whose template `env.examples/env.example.site` does not exist
- **THEN** it fails with "Deploybase project prj_example (production) has no template in env.examples/: nothing says which line belongs there", and no request is sent

#### Scenario: A place's plan meets the name under all
- **WHEN** `plan` runs for the production place while the template lists `A`, the file holds `A` filled, and the list holds `A` under `production` and under `all` with the id `env_3`
- **THEN** it fails naming `A` under `all` with `env_3` and that one entry is deleted at Deploybase, and no write is sent

#### Scenario: Verify of a place names a secret the scope lacks
- **WHEN** `verify site` runs on the static-site table while the scope holds no `INDEXNOW_KEY` and `.env.site` holds it filled
- **THEN** it exits 1 naming `INDEXNOW_KEY` as a secret the store lacks, and prints no value

### Requirement: A place that builds production starts a build of its default branch
After a push that set a line, a place whose scope is `production` or `all` and whose targets hold `build` SHALL read
`GET /api/v1/projects/{id}` and, where its `default_branch` is the place's `branch`, send one
`POST /api/v1/deployments` with `project_id` and `branch`, counting `201` as restarted. Another default branch, or
none, SHALL start no build, naming both. Its question SHALL name the build.

#### Scenario: One build after two lines
- **WHEN** a push of the static-site table sets two lines of the place `site` and the project's `default_branch` is `main`
- **THEN** after one write per line exactly one `POST /api/v1/deployments` carries `project_id` `prj_example` and `branch` `main`, the question named that build, and the push prints the place as restarted

#### Scenario: A branch that is not the default branch
- **WHEN** `restart` runs for a production place whose `branch` is `release` and the project answers `default_branch` `main`
- **THEN** no request reaches `/api/v1/deployments`, and the reason it gives names `release`, `main` and that a build of another branch is a preview

#### Scenario: A project that names no default branch
- **WHEN** `restart` runs for a production place whose `branch` is `main` and the project answers `default_branch` null
- **THEN** no request reaches `/api/v1/deployments`, and the reason it gives names `main` and that the project names no default branch

### Requirement: A place that builds nothing starts no build
A place whose targets are `runtime` alone, or whose scope is `preview`, SHALL send no deployment request after a push,
and SHALL say that nothing was restarted and why: a runtime value reaches production at once, and a preview build
takes the values at its next build (VENDOR-FACTS §5). Neither SHALL count as a failure.

#### Scenario: Runtime targets alone
- **WHEN** a push sets a line of a production place whose targets are `["runtime"]`
- **THEN** no `GET /api/v1/projects/prj_example` and no request to `/api/v1/deployments` is sent, the push says nothing was restarted because a runtime value reaches production at once, and it exits 0

#### Scenario: A preview place
- **WHEN** a push sets a line of a `preview` place with both targets
- **THEN** no request reaches `/api/v1/deployments`, the push says a preview build takes the values at its next build, and it exits 0

### Requirement: A refused build is named and fails the push
A deployment request answered `403` SHALL be named as a key whose role is too low or a team whose deploys are paused
or suspended, `422` as a project with no repository to build from, for which runtime targets alone fit, and any other
status by itself. The push SHALL name the place as set and not restarted, say that what runs there still holds the
earlier values, and fail.

#### Scenario: A project without a repository
- **WHEN** the deployment request of a push of the place `site` is answered `422`
- **THEN** the push prints the place as set but not restarted, the reason names `422`, the missing repository and `targets = ["runtime"]`, it prints that what runs there still holds the earlier values, and it exits 1

### Requirement: Prune waits for a live deployment built before the push
For a place that builds production, `holders` SHALL read `GET /api/v1/projects/{id}/env/drift` and, while a line's
name is in `added` or `changed`, name the live deployment as built before it was set, which `prune` waits on until a
deployment built since is live. While `recorded` is false and a deployment is live it SHALL name that deployment as
not checkable; with none live it SHALL name nothing.

#### Scenario: The live deployment was built with the earlier value
- **WHEN** the drift answers `changed` `["INDEXNOW_KEY"]` with a `deployment_id` and `recorded` true
- **THEN** `holders` names that deployment of the place as built before `INDEXNOW_KEY` was set, and that `prune` waits until a deployment built since is live

#### Scenario: A live deployment without a snapshot
- **WHEN** the drift answers empty lists, a `deployment_id` and `recorded` false
- **THEN** `holders` names that deployment as one whose build values cannot be checked, and that a project deployed by upload takes runtime targets alone

#### Scenario: No live deployment
- **WHEN** the drift answers empty lists, `deployment_id` null and `recorded` false
- **THEN** `holders` names nothing

#### Scenario: A place that builds nothing asks no drift
- **WHEN** `holders` is asked for a place whose targets are `runtime` alone, and for a `preview` place
- **THEN** no request reaches `/env/drift`, and it names nothing for either

### Requirement: cycle stops at prune right after its build
Right after a push queued a build, `prune` of a key whose place builds production SHALL end nothing while the drift
names its line, naming the live deployment and the build this run queued, and its remedy SHALL say to run `prune`
again; `cycle` SHALL therefore stop at `prune` there by design.

#### Scenario: A cycle right after its build
- **WHEN** `cycle indexnow --force --overwrite` runs on the static-site table, the ledger records an earlier key, the push question of the production place is answered `yes`, and the drift after the build lists `INDEXNOW_KEY` as changed
- **THEN** steps 1 to 5 pass, `prune` prints "NOTHING ENDED" naming the live deployment and the build this run queued, the remedy names `prune indexnow`, and the cycle stops at `prune` and exits 1

### Requirement: A place of production scope is a store of production
A Deploybase place whose scope is `production` or `all` SHALL be a store of production, whose question no flag answers;
a `preview` place SHALL not be.

#### Scenario: Overwrite does not answer for production
- **WHEN** `push --overwrite` would set a line of a `production` place and of a `preview` place
- **THEN** the production place is asked and the preview place is set without a question

### Requirement: Deploybase's refusals are named and never retried
A `401` SHALL fail the call naming the connection, that Deploybase refused or expired its key, and that a signed-in
admin of the team makes a new Member key; a `404` SHALL name the method and path refused, and the entry id where the
path names an entry; a `429` SHALL name the limit and the UTC time `X-RateLimit-Reset` gives, or that it gave none. No
request SHALL be retried, and no answer body printed.

#### Scenario: A refused key
- **WHEN** the list of variables `holds` asks for is answered `401`
- **THEN** `holds` fails naming the connection `deploybase` and that a signed-in admin makes a new Member key, and exactly one request was sent

#### Scenario: Over the rate limit
- **WHEN** a write of `sync_secrets` is answered `429` with `X-RateLimit-Reset` `1798800000`
- **THEN** it fails naming the limit and `2027-01-01T10:40:00Z`, and the write is not sent again

#### Scenario: Over the rate limit without a reset time
- **WHEN** a write of `sync_secrets` is answered `429` without `X-RateLimit-Reset`
- **THEN** it fails naming the limit and that Deploybase gave no reset time, and the write is not sent again

#### Scenario: An unknown project
- **WHEN** the list of variables `holds` asks for is answered `404`
- **THEN** `holds` fails naming `GET /api/v1/projects/prj_example/env` and the project `prj_example`

#### Scenario: An entry gone since the list
- **WHEN** the list holds `INDEXNOW_KEY` under `production` with the id `env_1` and its `PATCH` is answered `404`
- **THEN** `sync_secrets` fails naming `PATCH /api/v1/projects/prj_example/env/env_1`, the entry `env_1` and `INDEXNOW_KEY` as refused, does not name the project as unknown, and sends no further request

### Requirement: An answer without its documented fields fails the call
A read `2xx` answer that lacks a documented field SHALL fail the call, naming the operation and the field, never
text of the answer: the list's `data` array of entries with `id`, `key`, `environment`, `targets`, `updated_at`; the
drift's `data` with `added`, `changed`, `removed`, the boolean `recorded` and `deployment_id`; the project's `data`
with `default_branch`. A failed drift SHALL make `prune` end nothing.

#### Scenario: An unreadable list
- **WHEN** the list of variables `holds` asks for is answered `200` with a body that 01's `ask` reads as `{}`
- **THEN** `holds` fails naming `GET /api/v1/projects/prj_example/env` and `data`, it does not name the variable as last set `never`, and the failure holds no text of the answer

#### Scenario: An unreadable drift
- **WHEN** the drift of a production place is answered `200` with a `data` that lacks `recorded`
- **THEN** `holders` fails naming `GET /api/v1/projects/prj_example/env/drift` and `recorded`, and the failure holds no text of the answer

#### Scenario: An unreadable project
- **WHEN** `restart` runs for the production place `site` and the project is answered `200` with a `data` that lacks `default_branch`
- **THEN** no request reaches `/api/v1/deployments`, and the reason it gives names `GET /api/v1/projects/prj_example` and `default_branch`

#### Scenario: Prune waits on an unreadable drift
- **WHEN** `prune indexnow` runs on the static-site table, the ledger records an earlier key, the scope's entry was set after the files held the key, and the drift is answered `200` with a body that 01's `ask` reads as `{}`
- **THEN** it prints "NOTHING ENDED" naming `GET /api/v1/projects/prj_example/env/drift`, the ledger keeps both records, and it exits 1

### Requirement: A connection from a key reads that key's lines
A `deploybase` connection with `from_key` SHALL take its Member key from the value files of the named key, as the
steps read that key, once per run and never from the keychain, within a command that guards the terminal before it
opens a value file. Files that hold different values of it SHALL fail naming the key and the files, never a value.

#### Scenario: The Member key of the site's own key
- **WHEN** `verify indexnow` runs on the static-site table and `.env.github.ci` holds a generated `DEPLOYBASE_API_KEY`
- **THEN** every request of the store carries that key as bearer, and the keychain is not read

#### Scenario: Files that disagree
- **WHEN** `.env.github.ci` and `.env.github.cd`, the two files of a by-hand key `deploybase`, hold different generated values and its connection is read
- **THEN** it fails naming the key `deploybase` and both files, and the failure holds neither value

#### Scenario: One read per run
- **WHEN** the connection was read once and its file then holds another generated value
- **THEN** the next read gives the first value

#### Scenario: No terminal
- **WHEN** `verify indexnow` runs on the static-site table while standard input is no terminal and `.env.github.ci` does not exist
- **THEN** it fails with "`verify` runs from a terminal only", nothing it prints names `.env.github.ci`, and no request is sent

### Requirement: keyrotator never manages Deploybase's API keys
The `deploybase` connection SHALL be proven by the first request of a store that uses it, and keyrotator SHALL send no
request to `/api/v1/api-keys`: only a signed-in admin creates, rotates and revokes a key (VENDOR-FACTS §5).

#### Scenario: No step reaches the API-key endpoints
- **WHEN** `push`, `verify` and `prune` run in turn for the key `indexnow` of the static-site table, the ledger records an earlier key, every question is answered `yes`, the project's `default_branch` is `main`, and the drift names nothing
- **THEN** each of the three sends `GET /api/v1/projects/prj_example/env`, `push` sends exactly one `POST /api/v1/deployments` and `prune` one `GET /api/v1/projects/prj_example/env/drift`, each exits 0, and no request reaches a path under `/api/v1/api-keys` or `/env/bulk`
