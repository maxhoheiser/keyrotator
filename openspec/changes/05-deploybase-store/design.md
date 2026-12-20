# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01 and 02 on `main`.** 01 gives the model (`Place`, `Target`, `Held`, `Plan`), the steps (`push`, `verify`,
  `prune`, `update`, `cycle`, their questions and their output), the store protocol in Infisical's names (ARCHITECTURE
  §6: `sync_secrets`, `get_secrets`, `holds`, `label`, `restarts`, `production`, `copies`, `restart`, `holders`,
  `plan`, `apply`), `NothingRuns`, `safety.ask` (one urllib request, no redirect, an `Answer` of status, a JSON object
  and the headers; a body that is no JSON object, or is cut off at its `BODY_LIMIT` of 64 KiB, reads as `{}`),
  `ledger.moment`, the readers of `files` that take the `Config` (`text_of`, `read_variable`, `filled_lines`,
  `read_held`, `apart`: a missing file's message names the template it is filled from, through
  `config.template_of(file)`), `steps.in_files`, and the `KeychainConnection`. A seam is a required constructor field
  with no default (01 Decision 3). 02 gives `keyrotator.toml`, its Pydantic models with `extra = "forbid"`, the `http`
  try, and an open registry of `type`s (02 Decisions 5 and 6): each section is a discriminated union whose members are
  built by one `match` each, `store_of(entry, place, context)` and `connection_of(entry, context)` among them, with a
  `case` per type, from a `Context` that `table.build` fills from `Seams(runner, ask, keychain, clock)` in 01 Decision
  15's order: (1) the root, the `Settings` and the environment; (2) the runner, one `GitHubCli`, one `Tries`, the
  templates folder, `context.ask` and the clock (`safety.Clock`, which this store does not read: it never waits or
  polls); (3) `context.keychain` from `seams.keychain()` and each connection once, by name; (4) the
  stores, then the keys' targets, providers and tries; (5) the `Config`. 02's `Context` holds no key entry and no
  target, and 02 does not model `from_key`: this change adds both to its own `deploybase` connection (Decision 8).
- **The key tool has no Deploybase store.** The nearest is `GitHubStore` (the key tool's `scripts/key_tool.py`): a store
  that gives no secret back, whose `holds` proves a line by GitHub's `updatedAt` against the time the files hold the
  key, and whose `plan` sets every filled secret. This store follows it.
- **Deploybase** (VENDOR-FACTS §5 and the operation pages read on 2026-12-19, Vendor facts below): env vars per
  project, each under one `environment` (`production`, `preview`, `all`) with `targets` (`build`, `runtime`); values
  are never returned; a set is an upsert by key and environment; a build-target change reaches a deployment at its
  next build, a runtime-target change reaches production functions at once; a push to the default branch builds and
  promotes, any other branch builds a preview; a drift call compares the live deployment's build values with the
  current ones by name; an API key always acts as a Member, and only an Admin, which no key is, creates, rotates or
  revokes keys.
- **The first consumer** (ARCHITECTURE §11): Deploybase builds its site from the repository. The default branch is
  built with the `production` scope and promoted automatically; every other branch builds a preview (the owner's
  answer to round 1, Question 1).

## Goals / Non-Goals

**Goals:**
- A place of `keyrotator.toml` is a Deploybase project and scope, under `uvx`, with no Python in the repository.
- Every call is one that VENDOR-FACTS §5 or the operation page it cites states; whatever no page states is avoided or
  guarded, and an open question, and no task waits for one.
- `prune` never ends a key the live production deployment may still bake in.

**Non-Goals:**
- Issuing, rotating or revoking Deploybase API keys: Admin only (VENDOR-FACTS §5). A `DEPLOYBASE_API_KEY` a repository
  keeps in a value file is a `by-hand` key with an `http` try (02), as the fixture table shows.
- Preview deployments: Deploybase offers no drift for them (VENDOR-FACTS §5), so a preview built before a push keeps
  its earlier build value and is not checked (Risks).
- Promotion (`POST /api/v1/projects/{id}/promote`), waiting for a build, and the clock of 02's `Seams`: the store
  never polls; the drift keeps `prune` waiting instead (Decision 7).
- The MCP server (`https://mcp.deploybase.eu/mcp`): it lists names only and adds nothing the REST API lacks.
- `remove_secrets`: no step of 05 removes a line; the live suite (10) adds it for its cleanup (01's design, Decision
  4; decisions of round 1 of 10).

## Decisions

### 1. The place: project, scope, targets, branch, connection (ARCHITECTURE §2, §5.2, §5.3, §6)

```toml
[connections.deploybase]
type = "deploybase"
from_key = "deploybase"        # or keychain = { service = "deploybase-member", account = "deploybase" }

[places.site]
file = ".env.site"

[places.site.store]
type = "deploybase"
project = "prj_example"
scope = "production"
targets = ["build"]
branch = "main"
connection = "deploybase"
```

- `DeploybaseStore(project, scope, targets, branch, connection, template, member_key, ask)`: `connection` is the table
  name of the connection (the failure lines name it), `template` the resolved path of the place's template,
  `member_key` the built connection, `ask` the table's `context.ask`.
- `template: Path` is held as `GitHubStore` holds it (01 Decision 15): it equals `config.template_of(place.file)`, and
  the store reads nothing from it, since the step hands `plan` the text of that same file. It serves the one failure
  that names the templates folder, by `template.parent.name` (Decision 5), as the GitHub store names it. *Rejected:*
  the folder passed as a field of its own: a second rule of where a place's template lives beside
  `Place.template_path`, which 01 Decision 15 makes the only one.
- `label` is `Deploybase project <project> (<scope>)`. `restarts` is `<project> (a build of <branch>)` where the place
  builds production (Decision 6) and empty otherwise, so 01's push question says what it starts.
- `production` is true for the scopes `production` and `all`, false for `preview`: the scope already says it.
  *Rejected:* a `production = true` field as the GitHub store has; for Deploybase it could only contradict the scope or
  be forgotten.
- `targets` is `build`, `runtime` or both, none twice, and defaults to both, as Deploybase does for a new variable
  (VENDOR-FACTS §5). It is always sent, so the place states what a line gets and a push resets targets someone changed
  in the dashboard (Decision 4).
- `branch` is required where the place builds production, because `POST /api/v1/deployments` requires it, and refused
  elsewhere, where it would do nothing. It must be the project's default branch: any other branch builds a preview and
  leaves production alone (concepts/deployments), which `restart` checks (Decision 6). *Rejected:* reading the default
  branch instead of a field: `restarts` names the build in the push question without a request, and the table states
  which build a push starts.
- `project` takes letters, digits, `_` and `-` alone, so it is one path segment; an entry id from an answer is
  percent-encoded with nothing kept (`urllib.parse.quote(id, safe="")`), as 02's `http` try encodes a placeholder. No
  request can then reach `/api/v1/api-keys` through a crafted segment.
- `copies()` is empty: Deploybase keeps no copy of a project's variables that this store could reach.

### 2. Writing: the list, then PATCH or POST per line (ARCHITECTURE §6 `sync_secrets`; VENDOR-FACTS §5)

`sync_secrets(lines)` lists `GET /api/v1/projects/{id}/env` once and refuses an overlap before any write (Decision 3).
Then, line by line in the order given: the scope's entry of that name gets `PATCH /api/v1/projects/{id}/env/{envVarId}`
with `value` and `targets`; a name the scope lacks gets `POST /api/v1/projects/{id}/env` with `key`, `value`,
`environment` and `targets`. It then lists once more (Decision 4). A refused write stops the rest: the failure names
the lines written before it, the line refused with its reason, and the lines not sent; no value. A list without its
documented fields fails before any write (Decision 15).

A failure of `sync_secrets` after a first write leaves the store partly set, and 01's `push` reports it as it reports
every store that raised: `<label>: NOT SET: <failure>`, where the failure names the lines written; it calls no
`restart`, so a build place gets no build, and the ledger notes no store as having seen the key. The next `push` finds
the store not proven to hold every line (01's `unsettled` asks `holds` line by line) and sends all the key's lines
again, since the lines of a key go together (01's push). *Rejected:* a build after a partial write: it would bake in
half a pair.

Settled from the operation pages (round 1, M8): the PATCH "Partially updates an environment variable: its value, its
targets, or both. The key and environment cannot change", so one call carries both. A POST is an "upsert by
key+environment", so a scope holds at most one entry of a name: the list never shows two, and the store has no case
for it. The list takes no query parameter and its answer carries no paging field, so one list is the whole list.

*Rejected:* `POST /env` for every line, which the upsert now allows. The store lists before writing anyway (the
overlap, the earlier `updated_at` of Decision 4), and the PATCH of the listed entry is the write whose `updated_at`
the live suite probes (Q3, the owner's answer 4); switching is one line once that probe has run. *Rejected:* the bulk
import `POST /env/bulk`: it carries every value of a file in one `.env` text, and what it does with a held name is not
stated.

### 3. Exactly one scope (ARCHITECTURE §6 `holds`; VENDOR-FACTS §5; Q1; the owner's answer 2)

The store writes and counts only entries whose `environment` is its scope. `all` reaches the same builds as
`production` and as `preview`; `production` and `preview` do not overlap. Where the overlapping scope holds a name of
the lines, `sync_secrets` refuses before any write, and `holds` fails, both naming the entry there by scope and id and
that one of the two is deleted at Deploybase; `plan` refuses a name it would set in the same words (Decision 5).
Which entry a build gets is not stated (Q1): a production entry beside an older `all` entry could leave the build on
the `all` value while the drift shows nothing, and `prune` would end the key the build runs on. The store never
changes an entry of another scope. *Rejected:* writing anyway and letting `verify` name the overlap: the store would
make a state it then refuses for good.

### 4. Proof by date and targets, and the list after a write (ARCHITECTURE §6 `holds`; the key tool's `GitHubStore.holds`; Q3; the owner's answer 4)

`holds(variable, secret, since)` lists the variables and proves the line when the scope's entry of the name lists an
`updated_at` at or after `since` and the place's targets. Both times are read with `ledger.moment` and compared in UTC;
an `updated_at` that `moment` cannot read fails naming the field, never the answer. Without `since` the line is named
as given back to nobody with nothing to hold it against, as the GitHub store says it. A scope without the name gives
`… was last set never, …`; other targets give both lists. `get_secrets` returns an empty mapping and sends nothing.
"Never" is said only of a list that was read: a list without its documented fields fails `holds` naming the operation
(Decision 15), never as a line not set.

After its writes, `sync_secrets` lists once more. A written line whose entry the scope does not list, or whose changed
entry lists the same `updated_at` as before the write, fails the push, naming the line as written and what the list
shows (no entry, or the `updated_at` unchanged): `verify` could not prove it by date. So a PATCH that does not move
`updated_at` (Q3) shows at the push, not at every later `verify`. The live suite (10) probes the same thing on the
sandbox. A second list that cannot be read (Decision 15) fails the push the same way: its failure names the
operation and the field, and every line written before it as written, as a refused write names them (Decision 2), so
the person learns that those lines were set. As in Decision 2, 01's push then prints the store as NOT SET with that
failure and starts no build; the next `push` finds the lines unproven by date and sends the key's lines again.

*Rejected:* the drift call as proof: it covers build targets of production alone and compares with the live
deployment, not with the files. *Rejected:* reading the PATCH answer's `updated_at`: a POST has no earlier one to hold
it against, and one list covers both.

### 5. Update: the template decides what is sent (ARCHITECTURE §6 `plan`, `apply`; the key tool's `github_plan`)

`plan(values, template)` fills `Plan` as `github_plan` does for a store of secrets alone: `secrets` every filled name
the template lists (of either kind: Deploybase gives neither back), `fresh` those of them the scope does not hold,
`unfilled` every name the template lists that holds a placeholder or nothing, `unknown` every name the template lacks
(never set), `extra` every name the scope holds that the file lacks; `changed`, `same` and `misplaced` stay empty.
Without a template (the step hands `plan` no text, 01 Decision 15) it fails with "`<label>` has no template in
`<folder>/`: nothing says which line belongs there", `<folder>` being `template.parent.name` of its `template` field
(Decision 1), as the GitHub store names it ("has no template in env.examples/: …", 01 Decision 15), and sends no
request. `apply` sends `Plan.secrets` through `sync_secrets` with each line's value as `files.value`
reads it. So 01's `verify <place>` names `fresh` secrets as SECRETS THE STORE LACKS, `update` marks them new, and no
name the template lacks is sent.

`plan` reads the one list `sync_secrets` would read and refuses, in the words of Decision 3, a name of `Plan.secrets`
that the overlapping scope also holds. So `verify <place>` fails on the same state that `verify <key>` and
`update <place>` refuse, and names it: 01's `verify <place>` prints `<place>: FAILED: <failure>`, and `update <place>`
fails before its question. A name the overlapping scope holds and the place would not set (an `extra` one, or one of
another place) is not the store's, and is left alone. *Rejected:* a row of the plan that tells the person to delete
one entry: 01's `Plan` has no field for it, and its push would refuse the name anyway. *Rejected:* a place view that
ignores the other scope: `verify site` would pass on a line of the file that is no key's while `update site` refuses
it.

### 6. Restart: a build of the default branch (ARCHITECTURE §6 `restart`; VENDOR-FACTS §5; the owner's answer 1)

The build path serves a project Deploybase builds from its repository, as the first consumer's is. A place whose
scope is `production` or `all` and whose targets hold `build` restarts with `GET /api/v1/projects/{id}`: where its
`default_branch` is the place's `branch`, one `POST /api/v1/deployments` with `project_id` and `branch` follows, and
`201` is restarted (its body is not read). Any other `default_branch` sends no build and returns the reason naming
both branches and that a build of another branch is a preview. The project's page types `default_branch` as a string
and does not say whether it can be null; a `null` reads as a project that names no default branch, and returns the
reason naming the place's branch and that the project names none, with no build. An answer whose `data` lacks the key
`default_branch` is unreadable (Decision 15) and starts no build either. `403` returns that the key's role is too low or
the team's deploys are paused or suspended; `422` that the project has no repository to build from, and that a project
deployed by upload takes `targets = ["runtime"]`; any other status that status. `restart` remembers that it queued a
build, for `holders` (Decision 7).

A project deployed by upload is built outside Deploybase, so a build-target value never reaches it: such a place takes
`targets = ["runtime"]`, whose values reach production functions at once. A place with runtime targets alone raises
`NothingRuns` ("a runtime value reaches production at once"), a preview place `NothingRuns` ("a preview build takes the
values at its next build"); 01's push prints either as nothing restarted and counts no failure.

*Rejected:* promoting after the build: a push of the default branch promotes by itself (concepts/deployments), and
whether a build the API queues does too (Q2) does not matter, since the drift keeps `prune` waiting until a deployment
built since is live. *Rejected:* waiting for the build: the store never polls (Non-Goals).

### 7. Who may hold the earlier value: the drift (ARCHITECTURE §6 `holders`, §7 `prune`; VENDOR-FACTS §5; the owner's answer 3)

For a place that builds production, `holders(lines, seen)` reads `GET /api/v1/projects/{id}/env/drift` once:

| Drift answer | `holders` names |
|---|---|
| a name of `lines` in `added` or `changed` | the live deployment (its id) as built before that name was set: `prune` waits until a deployment built since is live; where this run queued a build, that it is not live yet |
| `recorded` false, `deployment_id` set | the live deployment as one whose build values cannot be checked (built before Deploybase recorded them, or uploaded: a project deployed by upload takes runtime targets alone) |
| `recorded` false, `deployment_id` null | nothing: no deployment is live |
| no name of `lines` in the lists, `recorded` true | nothing |
| a `2xx` answer without its documented fields (Decision 15) | no list: `holders` fails naming the operation |

The lines say "until a deployment built since is live", never "a new build ends it": whether a build the API queues
goes live by itself (Q2) does not change them. A runtime-only or preview place asks no drift and names nothing.

An unreadable drift never reads as "nothing": defaults for `recorded` or `deployment_id` would read it as "no
deployment is live", and `prune` would end the key the live build runs on, the one case Goal 3 excludes. `holders`
raises instead, and 01's `prune` takes a failure while it asks who may still hold the earlier value as the reason it
ends nothing (the key tool's `needed` and `end_by_hand` turn a `Failure` of `still_held` into that reason): `prune`
prints NOTHING ENDED naming the unreadable drift and is run again later.

So `cycle` of a key on a build place stops at `prune` by design: its push queued a build seconds before, the drift
still names the line, and `prune` ends nothing, naming the live deployment and the build this run queued; 01's remedy
says to run `prune` again. The person runs `prune <key>` once the build is live. The live suite (10) retries `prune`
with a bound instead of asserting a passing cycle (10, as revised for round 1).

*Rejected:* naming nothing for a build place, as the GitHub store does when no run is going: a production build bakes
the value in until it is built again, so `prune` would end what production runs on. *Rejected:* `prune` polling the
drift through 02's clock: no bound on a build is documented, so the wait would hold the person's terminal for a time
nobody can state, where running `prune` again later costs one command.

### 8. The connection: a Member key a person makes (ARCHITECTURE §2, §6 Connection; VENDOR-FACTS §5; round 1, B1)

The `deploybase` connection takes exactly one of two forms (ARCHITECTURE §2):

- `keychain = { service, account }`: 01's `KeychainConnection("Deploybase Member key", service, account, made_by,
  keychain)`, `made_by` being "a signed-in admin of the Deploybase team makes a Member API key; store it with `security
  add-generic-password -U -s <service> -a <account> -w`, which asks for it".
- `from_key = "<key>"`: a `KeyConnection("Deploybase Member key", key, targets, checkout)` in `connections.py`,
  reading the Member key from the value files of a key of the table. The usual form: a repository whose workflow calls
  Deploybase keeps `DEPLOYBASE_API_KEY` as a `by-hand` key in a GitHub environment anyway, and keyrotator then talks
  to Deploybase with the same key, kept once.

How `KeyConnection` is built and what it reads:
- **What the readers need.** 01's readers take the `Config` (`read_held(config, target)`, `apart(config, target)`,
  and `text_of`, `read_variable` and `filled_lines` under them), and use only two things of it: `config.root`, and
  `config.template_of(file)`, from which `text_of` names the template a missing file is filled from ("`.env.github.ci`
  does not exist in …; it is filled from env.examples/env.example.github.ci"), the message the ported tests pin. A
  connection is built in step (3), before the `Config` exists, and the frozen `Config` holds it through the place's
  store, so it cannot hold the `Config`. 05 therefore types the readers' first parameter as `files.Checkout`, a
  `Protocol` of a read-only `root: Path` and `template_of(file: str) -> Path`. The `Config` already is one, so no call
  in `steps` changes and no message changes. The other is `files.Templates(root, by_file)`, a frozen dataclass whose
  `template_of(file)` answers `by_file[file]`; every target's file is a place's (02's pass 2), so every lookup finds
  one.
- **Read through `files`.** The one-value comparison of `steps.in_files` (every target read with `read_held`, `apart`
  first, "`<files>` hold different keys" where they differ, the lines a try needs merged) moves unchanged into
  `files.held_in(checkout, targets) -> Held`. `steps.in_files` calls `held_in(config, key.targets)` and keeps the
  by-hand check of the lines a try reads, which needs `ByHand`. `connections.py` may import `files` (01 Decision 1),
  never `steps`. A failure is wrapped as "the Deploybase Member key is read from the key `<key>`: …", so it names the
  key and the files, never a value.
- **Its inputs, in step (3).** 05 adds two fields to 02's `Context`, both set before step (3): `keys`, the table's key
  entries by name (`Table.keys` of pass 1), and `templates`, the `files.Templates` of the root and of every place's
  file with its template path, worked out in step (2), once the folder exists, by `Place.template_path(folder)` of a
  `Place` of the entry's name, file and template and no store (01 Decision 15: the one rule of a template's path, the
  one step (4) hands each store). The `deploybase` case of `connection_of(entry, context)` builds
  `KeyConnection("Deploybase Member key", entry.from_key, targets_of(context.keys[entry.from_key]), context.templates)`.
  `targets_of(entry) -> tuple[Target, ...]` is the function step (4) builds every key's targets with (`targets` one by
  one, `shared` one target per file); where 02's code builds them inline, task 1.3 moves that code into `targets_of`
  unchanged, so the key's targets and its connection's come from one function and 02's tests of `targets` and `shared`
  pass unchanged. A `Target` holds no store (01: `Config.store_of(target)` finds it), so it can be built in step (3).
- *Rejected:* `held_in(root, targets)` with the root alone: `text_of` could not name the template, so `steps.in_files`
  would lose "; it is filled from env.examples/…". *Rejected:* readers of `(root, template_of)`: the two dozen calls of
  the readers in `steps` would change for the same effect. *Rejected:* a connection that reads the `Config` lazily
  through a callable set after step (5): a frozen value completed after the fact. *Rejected:* building the connection
  in step (4) after the keys: the stores of step (4) need it, and 02 builds the stores before the keys.
- **A by-hand key only.** The table refuses a `from_key` that names a key of another provider: only a signed-in admin
  makes a Member key (VENDOR-FACTS §5), and a key keyrotator itself rotates would change under a connection that has
  read it.
- **Read once.** The first `secret()` reads and keeps the value in a field outside `repr` and comparison, as the
  `KeychainConnection` does; every request of the run carries it.
- **The terminal.** The commands guard it: every command that opens a value file calls 01's terminal guard before it
  does, and only those (`push`, `verify`, `prune`, `update`, `cycle`) reach a store's request. `targets` and `envs`
  print `label` and `restarts`, which read nothing. The connection adds no guard of its own.

keyrotator sends nothing to `/api/v1/api-keys`. After a person makes a new Member key and writes it into the key's
lines, the next run reads the new one. The connection is proven by its store's first request, as 01 proves the
OpenRouter management key by its first call (01's Decision 4: `validate_credentials()` arrives with its first caller).
*Rejected:* a separate proof before the first request: Deploybase documents no call that proves a key without naming a
project. *Rejected:* the keychain alone: the same key would be kept twice, and a renewal would have to reach both.

### 9. How the entries are built and how a test reaches the seams (ARCHITECTURE §4; TESTING §1; round 1, M9)

05 adds one entry model to two of 02's unions and one `case` to each of their functions (02 Decision 5), and two
fields to 02's `Context` (Decision 8); it adds no method to an entry model, which 02 rejects. The cases:

- `store_of(entry, place, context)`, `case DeploybaseStoreEntry()`: `DeploybaseStore(project, scope, targets, branch,
  connection, template=place.template_path(folder), member_key=context.connections[entry.connection],
  ask=context.ask)`, the targets converted to a tuple. `folder` is the templates folder `build` keeps in the `Context`
  from step (2) (`settings.templates_dir(root)`, 02 Decision 6), the argument 02's `github` case hands
  `place.template_path`; so the store's template is the Config's by construction (01 Decision 15), and the loader test
  holds it equal to `config.template_of(".env.site")` (task 4.1).
- `connection_of(entry, context)`, `case DeploybaseConnectionEntry()`: with `keychain`, the `KeychainConnection` of
  Decision 8 with `context.keychain`; with `from_key`, the `KeyConnection` of Decision 8 from `context.keys` and
  `context.templates`. That form needs no seam: it reads value files, which a test writes under `tmp_path`.

Pass 2 (02 Decision 2) gains the checks that need more than one field or the whole table: the `branch` rule of
Decision 1 (so its line names `….store.branch`, not the store), `from_key` names a key of the table whose provider is
`by-hand`, and a Deploybase place's `connection` names a connection of type `deploybase`. Each is a line with its
path, as every table error is. Pass 1 refuses an unknown scope or target, a `targets` list that is empty or names one
twice, and a `project` that is no path segment.

A store test builds `DeploybaseStore` with a fake `ask` that records each request and answers from the fixtures, and a
`template` path under `tmp_path`. A step
test loads the static-site table (Decision 13) through 02's loader with fake `Seams(runner=…, ask=…, keychain=…,
clock=…)`: that `ask`, a `keychain` making a fake `Keychain` that counts its reads, a `runner` making a run that fails
any process, and the fake clock of `tests/unit/keytable.py`, which no Deploybase call reads; value files, templates and
the ledger under `tmp_path`. Nothing is patched.

### 10. Refusals and the rate limit are named, never retried (ARCHITECTURE §6; VENDOR-FACTS §5)

Every answer outside `2xx` fails the call with its purpose and the status: `401` as "Deploybase refuses or has expired
the key of the connection `<name>`; a signed-in admin of the team makes a new Member key" (agent keys expire after 90
days); `404` naming the method and the path refused, and on `/env/{envVarId}` the entry id as one Deploybase no longer
has (deleted since the list), with the line refused and the lines written as Decision 2 names them, so a write never
reads as an unknown project; on any other path, the project the path names; `429` naming the limit and the UTC time of `X-RateLimit-Reset`, or that Deploybase gave
no reset time where the header is missing or no integer. No error body is read, and no body is printed (a `2xx`
body is read only for the fields of Decision 15). Nothing is retried: a push of one line to one place makes six
requests (the list of `holds` through 01's `unsettled`, the list, the write and the list of `sync_secrets`, the
project and the build of `restart`), and `prune` one list per line and one drift, far under 300 requests a minute per
endpoint; a second attempt of a write after an unknown outcome is the person's call. *Rejected:* sleeping until the
reset: the bucket is shared with every key and session of the team (VENDOR-FACTS §5), so the wait has no bound this
store knows.

### 11. lint for a Deploybase place (02 Decision 13; round 1, N7)

The checks of lines by kind (`# secret`, `# variable`) and every workflow check are GitHub's: no workflow reads a
Deploybase scope, and Deploybase keeps no secret or variable apart. They do not apply to a Deploybase place, and no
check is added. lint's checks of every place still apply (its template exists, every template has its place, git
ignores the value file), and the template governs `update` through `plan` (Decision 5).

### 12. The core/table delta is ADDED only (02's Decision 5; round 1, N2)

02 states the registry as open: 05 to 08 each add their types with an ADDED requirement of `core/table` (02, as
revised for round 1). The two requirements here add the `deploybase` store and connection without changing 02's text,
so the archived spec does not contradict itself. *Rejected:* a MODIFIED block of 02's list: four changes would each
rewrite the same requirement, and the last archive would win.

### 13. The static-site fixture table (ARCHITECTURE §11, D3, D6; round 1, N5)

`tests/unit/fixtures/tables/static-site.toml`, the table of a repository without Python, in neutral names. It names
no Python reference, so it runs under `uvx` (ARCHITECTURE §5.4). The `http` try's literal `https://` URL takes no
`hosts` (02 Decision 8). It has a guardrail, so it names `settings.name` (02's core/table "Settings take their
defaults"), and the guardrail's name begins with it and a hyphen (02's core/lint).

```toml
[settings]
name = "example"

[connections.openrouter]
type = "openrouter"
workspace = "example-workspace"
keychain = { service = "example-openrouter-management", account = "openrouter" }

[connections.deploybase]
type = "deploybase"
from_key = "deploybase"

[places.github-ci]
file = ".env.github.ci"
store = { type = "github", environment = "ci" }

[places.site]
file = ".env.site"

[places.site.store]
type = "deploybase"
project = "prj_example"
scope = "production"
targets = ["build"]
branch = "main"
connection = "deploybase"

[guardrails.site]
name = "example-site"
monthly_usd = 5
models = ["vendor/model-a"]

[keys.openrouter]
base = "example-site"
provider = { type = "openrouter", connection = "openrouter", guardrail = "site" }
targets = [{ file = ".env.github.ci", variable = "OPENROUTER_KEY" }]

[keys.deploybase]
targets = [{ file = ".env.github.ci", variable = "DEPLOYBASE_API_KEY" }]

[keys.deploybase.provider]
type = "by-hand"
service = "Deploybase API"
issued_by = "a signed-in admin of the Deploybase team makes a Member API key"
ended_by = "a signed-in admin of the Deploybase team revokes the earlier key"

[keys.deploybase.try]
type = "http"
url = "https://api.deploybase.eu/api/v1/projects/prj_example/env"
bearer = "key"

[keys.indexnow]
targets = [{ file = ".env.site", variable = "INDEXNOW_KEY" }]

[keys.indexnow.provider]
type = "made-here"
owner = "the site's search-engine key file"
min_length = 32
cost = "the site serves the new key file after its next build"
ended_by = "a new key replaces it once the site serves the new key file"
```

### 14. Fixtures from the documented examples (TESTING §1; round 1, N4)

The drift example holds every field, so its three variants are the example with its values edited (a name in
`changed`; `recorded` false with an id; `recorded` false with `null`). The 201 of a deployment and the 200 of a PATCH
and a POST are the examples verbatim; the store reads none of them. No error answer is a file: the store reads no
error body, and the `429` tests need the header alone. No unreadable answer is a file either (Decision 15): a test
takes a documented file and drops one field, or hands the fake `ask` the `{}` that 01's `ask` makes of a body that is
no JSON object or is cut off.

The list example's entries hold `environment` and `targets` alone, and the project example holds a few fields of
`data` and no `default_branch`. The store needs `id`, `key` and `updated_at` of the list, and `data.default_branch` of
the project. Those fixtures are the example with only the fields the
same operation's schema names added, each listed in the README as "schema, no example value"; `updated_at` takes the
RFC 3339 UTC form (`2026-12-01T10:05:00Z`), an assumption of Q3 that `holds` guards. This deviates from TESTING §1
("copied from the vendor's documented example"), so task 5.1 records it in the decision log (ARCHITECTURE §13). The
live suite (10) runs the store against the sandbox, which tests the real shape. *Rejected:* waiting for a recorded
sandbox answer: 05 lands before 10, and 10 needs this store.

### 15. A `2xx` answer without its documented fields fails the call (ARCHITECTURE §6; VENDOR-FACTS §5; round 2, M3)

01's `ask` hands the store `{}` for a body that is no JSON object, and for one cut off at 64 KiB. The store reads three
answers, and each read checks the fields the operation page documents before it uses any:

| Operation | Documented fields the store requires |
|---|---|
| `GET /api/v1/projects/{id}/env` (`holds`, `plan`, both lists of `sync_secrets`) | `data`, an array whose entries each carry `id`, `key`, `environment`, `targets` (an array) and `updated_at` |
| `GET /api/v1/projects/{id}/env/drift` (`holders`) | `data`, an object with the arrays `added`, `changed` and `removed`, the boolean `recorded` and the key `deployment_id` (a string or null) |
| `GET /api/v1/projects/{id}` (`restart`) | `data`, an object with the key `default_branch` (a string or null, Decision 6) |

A `2xx` answer that lacks one fails the call as "Deploybase answered `<method> <path>` without `<field>`", naming the
operation and the field and no text of the answer. No default stands in for a missing field: a missing `data` read as
an empty list would make the overlap check pass and name every line "never set", and a drift read with defaults would
let `prune` end the key the live build runs on (Decision 7). So `holds` fails, `sync_secrets` fails before any write
at its first list and, at its second, naming the lines it wrote (Decision 4), `plan` fails before its question, `restart` returns the reason and starts no build, and `holders` fails, which makes
`prune` end nothing. An `updated_at` that is there but no time is Decision 4's line, naming the variable's field.
*Rejected:* reading what is there and skipping the rest: the store would act on half a list it cannot tell from a
whole one.

### 16. Two pull requests (AGENTS.md, Linear; round 3, N4; the owner's decision)

The change carries about 500 to 550 lines outside its tests (the critic's estimate of round 3), above the roughly 400
one pull request should carry, so it lands in two, as 02 does (02 Decision 17). PR 1 is the connection from a key
(tasks section 1): `files.Checkout`, `Templates` and `held_in`, `KeyConnection`, the two `Context` fields, `targets_of`
and the `deploybase` connection type in its `from_key` form, with its pass-2 check and its `case`. It changes no
message and stands alone: a table may declare such a connection, which nothing uses yet. Its description opens with
`Part of MAX-10`. PR 2 starts from `main` once PR 1 is merged: the documented answers, the store, the store type, the
`keychain` form of the connection, the static-site table, the steps on it and the documents (sections 2 to 5); it
opens with `Closes MAX-10`. Each gets one review; the change is archived after PR 2. *Rejected:* one pull request: a
review of 550 lines reads the moves inside `files` and `steps` beside a new store and misses one of them. *Rejected:*
the store first: PR 2's step tests run on the static-site table, whose connection is the `from_key` form, so that form
goes first.

### Vendor facts used (VENDOR-FACTS §5, and the operation pages task 2.1 records there; read 2026-12-19)

| Call or fact | Used by | Source |
|---|---|---|
| Base `https://api.deploybase.eu/api/v1/` | every call | https://docs.deploybase.eu/guides/environment-variables/ |
| `GET /api/v1/projects/{id}/env`: `data[]` of `id`, `key`, `environment`, `targets`, `updated_at` (a string, no format stated), no value; no query parameter, no paging field (`meta` is `request_id`, `timestamp`, `trace_id`); the example holds `environment` and `targets` alone; 200, 401, 404 | `holds`, `plan`, `sync_secrets` | https://docs.deploybase.eu/api/operations/apiv1projectsidenv/get/ |
| `POST /api/v1/projects/{id}/env`: "Creates or updates a single environment variable (upsert by key+environment)"; `key`, `value`, `environment` required; `targets` optional (a new variable gets both, an existing one keeps its own); 200 | `sync_secrets`; one entry per name and scope | https://docs.deploybase.eu/api/operations/apiv1projectsidenv/post/ |
| `PATCH /api/v1/projects/{id}/env/{envVarId}`: "its value, its targets, or both. The key and environment cannot change"; body `value`, `targets`; 200 with the entry; 403 `FORBIDDEN`, and for runtime targets `DEPLOYS_PAUSED_FOR_REVIEW`, `ACCOUNT_SUSPENDED` | `sync_secrets` | https://docs.deploybase.eu/api/operations/apiv1projectsidenvenvvarid/patch/ |
| `GET /api/v1/projects/{id}/env/drift`: `added`, `changed`, `removed` (sorted, never null), `deployment_id` (nullable), `recorded` (false: the lists are empty and mean unknown); the example holds every field | `holders` | https://docs.deploybase.eu/api/operations/apiv1projectsidenvdrift/ |
| `GET /api/v1/projects/{id}`: `data` (the project) and `meta`; `data.default_branch` a string, not marked nullable; the example is `data` alone with a few fields and no `default_branch` | `restart` | https://docs.deploybase.eu/api/operations/apiv1projectsid/get/ |
| `POST /api/v1/deployments`: `project_id`, `branch` required; 201 `data` with `id`, `status`, `branch`, `is_preview`, `source` (`git`, `upload`); 403 `FORBIDDEN` (role too low), `DEPLOYS_PAUSED_FOR_REVIEW`, `ACCOUNT_SUSPENDED`, `INSUFFICIENT_SCOPE`; 404 project not found; 422 "Project has no repository to build from" | `restart` | https://docs.deploybase.eu/api/operations/apiv1deployments/post/ |
| "A push to your project's default branch builds and promotes automatically." "Any other branch builds a preview instead and leaves production alone." | Decisions 1, 6, 7; Q2 | https://docs.deploybase.eu/concepts/deployments/ |
| Scopes and targets; a build-target change applies from the next build, a runtime-target change at once | Decisions 1, 3, 6, 7 | https://docs.deploybase.eu/guides/environment-variables/ |
| `Authorization: Bearer`; Member role; Admin-only key management; key expiry; 300 requests a minute per team per endpoint, `X-RateLimit-Reset` (Unix time), 429 | Decisions 8, 10 | https://docs.deploybase.eu/guides/api-keys/ |

### Libraries

None new. HTTP goes through 01's `safety.ask` (urllib, no redirect); `urllib.parse.quote` of the standard library; the
table models are Pydantic v2 as 02 sets them up, their shape checked with context7 there.

## Risks / Trade-offs

- [A clock that runs behind Deploybase's] → a line set shortly before the files held the key could pass as set after.
  The time between `rotate` and `push` is normally minutes, a skew seconds; the failure lines name both times.
- [A dashboard edit of the value after the push] → passes `holds` by date whatever its value, as a GitHub secret does.
  `verify` says "set since the files hold the key", never "holds the value". A change of targets fails `holds`.
- [A preview deployment built before the push] → keeps the earlier build value and is not checked (Non-Goals); a
  preview place says after its push that a preview build takes the values at its next build.
- [`updated_at` in a form `moment` cannot read, or not moved by a PATCH (Q3)] → `holds` fails naming the field, and the
  push fails at its second list naming the line as written; neither passes a line it cannot prove.
- [`cycle` on a build place never passes in one run] → by design (Decision 7); the line names the queued build and 01's
  remedy says to run `prune` again.
- [A fixture's added fields differ from Deploybase's real answer] → Decision 14; the live suite (10) runs the store
  against the sandbox before a consumer adopts it.
- [The team's shared rate-limit bucket] → a push during a busy CI can meet `429`; the line names when to run again.
- [A project whose list of variables exceeds 01's 64 KiB `BODY_LIMIT`] → every call that lists fails naming the list
  without `data` (Decision 15), never acting on half of it. At a few hundred bytes an entry that is some hundreds of
  variables; raising the limit is a change of 01's constant, for all of `ask`'s callers.
- [02's merged code names a part otherwise than this plan (`Context`, its templates folder `folder`, `connection_of`,
  `targets_of`)] → the binding
  follows 02's merged code, as 02 does for 01's (02, Risks); no requirement here names a Python identifier of 02.

## Migration Plan

None: a new type. A repository adopts it in its own change (ARCHITECTURE §11, D6).

## Open Questions

New questions, added to ARCHITECTURE §12 by task 5.1 (numbered there); none changes a spec, the approach or a task,
because the store avoids or guards each one.

- **Q1** Which entry does a build get where a name is set under `all` and under `production` (or `preview`)? No probe
  exists; the store refuses the overlap (Decision 3), so nothing depends on the answer.
- **Q2** Does a deployment that `POST /api/v1/deployments` queues for the default branch go live by itself, as a push
  of that branch does (concepts/deployments)? The holders lines do not depend on it (Decision 7). The live suite (10)
  shows it: its bounded retry of `prune` passes only once a build made since the push is live.
- **Q3** The form of `updated_at` (the pages type it as a string and their examples hold none), and whether a PATCH of
  the value moves it. Guarded by `holds` and the push's second list (Decision 4); probed by the live suite (10): a
  PATCH, then the list's `updated_at`.
- Settled in round 1 (no longer open): the body of the `201` of `POST /api/v1/deployments` (documented, not read);
  the PATCH body (both fields at once); duplicate entries of a name in one scope (the upsert rules them out); paging of
  the list (none).
