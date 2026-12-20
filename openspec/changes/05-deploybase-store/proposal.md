# Proposal

## Why

A repository that deploys to Deploybase keeps its build and runtime variables in a Deploybase project, and the key
tool has no store for it: today such a key is copied into the dashboard by hand, and nothing proves the project holds
the key the value file holds, so nothing may prune the key it replaced. The first consumer without Python
(ARCHITECTURE §11: a site whose keys are an OpenRouter key, a Deploybase API key and a made-here IndexNow key) needs
the project and its scope as a place of its `keyrotator.toml`, run under `uvx`. Deploybase builds that site from its
repository: the default branch with the `production` scope, promoted automatically. Deploybase gives no value back
(VENDOR-FACTS §5), so the store proves a line by the date Deploybase last set it, as the key tool proves a GitHub
secret, and its restart is a build of the default branch, because a build-target value reaches a deployment only when
it is built.

Board step **05** (`05-deploybase-store`, Linear **MAX-10** "05 · Deploybase store", milestone **M1 Connectors**).
It depends on **02** (`02-toml-table-and-cli`, MAX-6: the table, its `type` registry, its `Seams` and the command) and,
through it, on **01** (the model, the steps, `safety.ask`, the files, the connections). It blocks **10**
(`10-live-suite`, MAX-15), whose Deploybase sandbox runs this store.

## What Changes

- A built-in store type `deploybase` (ARCHITECTURE §3 `stores/deploybase.py`, §6 Store): a place names a Deploybase
  `project`, its `scope` (`production`, `preview` or `all`), the `targets` its lines are given (`build`, `runtime`;
  both by default), the `branch` a production build is made from (the project's default branch), and its `connection`.
- `sync_secrets` lists the scope once, refuses before any write a name the overlapping scope (`all` beside
  `production` or `preview`) also holds, writes each line with `PATCH /api/v1/projects/{id}/env/{envVarId}` (value and
  targets) where the scope holds the name and `POST /api/v1/projects/{id}/env` where it does not, then lists again and
  fails where a changed entry's `updated_at` did not move (VENDOR-FACTS §5). The bulk import is not used.
- `holds` proves a line by the list's `updated_at` against the time the files hold the key, and by its targets;
  `get_secrets` returns nothing, because no value is ever returned. `plan` sets every filled line the template lists,
  names the new, unfilled, unknown and extra ones, and refuses a line it would set that the overlapping scope holds,
  as the push does; without a template it fails naming the templates folder, which the store knows from its place's
  template path, as the GitHub store does.
- `restart` is a build: `GET /api/v1/projects/{id}` confirms that the place's `branch` is the project's
  `default_branch`, then `POST /api/v1/deployments` with the project and the branch, for a place that builds
  production. Another default branch, or none, starts no build. A place with runtime targets alone, or a preview
  place, builds nothing; a project deployed by upload takes runtime targets alone.
- `holders` reads `GET /api/v1/projects/{id}/env/drift`: while the live deployment was built before a line was set,
  `prune` waits and says so, naming the build the run queued. `cycle` therefore stops at `prune` right after a build,
  by design.
- A `2xx` answer without the fields its operation page documents (01's `ask` reads a body that is no JSON object, or
  is cut off at 64 KiB, as `{}`) fails the call naming the operation and the field, never as an empty list or "no
  deployment is live": an unreadable drift makes `prune` end nothing.
- A built-in connection type `deploybase`: a Member API key (`dbk_`), read from the lines of a `by-hand` key of the
  table (`from_key`, ARCHITECTURE §2) or from the login keychain. A signed-in admin makes and ends it, because only the
  Admin role, which no API key has, may create, rotate or revoke keys (VENDOR-FACTS §5). keyrotator never issues it.
  `from_key` is the first connection read from a key: a new `KeyConnection` is built with the other connections,
  before any store, from the named key's targets (by the function that builds every key's targets) and a mapping of
  each place's file to its template; it reads through `files.held_in`, the comparison of `steps.in_files` moved into
  `files`, and 01's readers take a `files.Checkout` (the root and a file's template), which the `Config` already is.
- The rate limit (300 requests a minute per team per endpoint) and an expired agent key are named, never retried.
- A fixture table of a static site with neutral names (`[settings] name`, a GitHub environment, a Deploybase
  production scope, an OpenRouter key, a by-hand Deploybase key, a made-here key) loads, lists its places and runs the
  steps against fakes.
- Not **BREAKING**: new types; `files.held_in` and `table.targets_of` are moves inside the package, and 01's readers
  take a type the `Config` satisfies, with every message unchanged.

## Capabilities

### New Capabilities
- `connectors/deploybase`: the Deploybase store and its connection: where it writes, how it proves a line without
  reading it, what its restart builds, when `prune` waits for the live deployment, and what it says when Deploybase
  refuses.

### Modified Capabilities
- `core/table`: the table accepts the store type and the connection type `deploybase` with their fields, and refuses
  anything else with the path of the field (ADDED requirements only: 02 states its registry as open to 05 to 08).

## Impact

- Code: `keyrotator/stores/deploybase.py`; `KeyConnection` in `keyrotator/connections.py`; `Checkout`, `Templates`
  and `held_in` in `keyrotator/files.py`, `held_in` called by `steps.in_files`; in `keyrotator/table.py` the entry
  models as members of 02's unions with their `case`s, two fields of 02's `Context` (`keys`, `templates`) and
  `targets_of`. No new dependency: HTTP goes through `safety.ask` (urllib, no redirect).
- Tests: `tests/unit/test_deploybase_store.py`, `tests/unit/test_deploybase_steps.py`, `tests/unit/test_table.py`
  (the new types), `tests/unit/test_connections.py` and `tests/unit/test_files.py` (the connection from a key),
  fixtures under `tests/unit/fixtures/deploybase/` (documented answers) and
  `tests/unit/fixtures/tables/static-site.toml`.
- Docs: VENDOR-FACTS §5 (the operation pages' facts and their URLs), ARCHITECTURE §3, §5.2, §12 and §13, AGENTS.md
  Code Structure, CHANGELOG `## Unreleased`.
- External systems: Deploybase's API `https://api.deploybase.eu/api/v1` (unit tests only through a fake `ask`); the
  macOS keychain through 01's connection, or the value files of the key `from_key` names; the value files and the
  ledger of a checkout through 01's steps. No GitHub call of its own.
- Open questions (design.md, Open questions), answered with the operation pages read on 2026-12-19 where they could
  be: the PATCH body (both fields at once), duplicate entries (the POST upserts by key and environment), paging of the
  list (none), the `201` of a build (documented, not read) and the project's `data.default_branch` (a string the page
  does not mark nullable; a `null` starts no build either way) are settled. Open: whether a variable of a scope wins
  over the same name under `all` (Q1, the store refuses the overlap); whether a build the API queues goes live by
  itself as a push does (Q2, the store does not depend on it); the form of `updated_at` and whether a PATCH moves it
  (Q3, guarded at the push, probed by the live suite 10). None blocks a task.
- Delivery: two apply pull requests (design.md Decision 16, the owner's decision). PR 1, the connection from a key
  (tasks section 1), opens with `Part of MAX-10`; PR 2, the store, the `keychain` form of the connection and the steps
  on a site (sections 2 to 5), opens with `Closes MAX-10` (AGENTS.md, Linear).
- Linear: MAX-10.
