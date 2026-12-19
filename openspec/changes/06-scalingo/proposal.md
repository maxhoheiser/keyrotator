# Proposal

## Why

hausmeister, the largest consumer (ARCHITECTURE §11: six Scalingo applications and two Scalingo tokens among 1,928
lines of table), keeps its Scalingo store and token provider in its own `scripts/rotate_keys.py`, and RES may use
Scalingo again after its move to Railway (D4). The store drives the `scalingo` CLI: `env-set --file` to write,
`env` and `env-get` to read, `restart`, then `ps` polled every 5 s for up to 180 s until no container from before is
listed, and `review-apps` for the copies, parsed from the CLI's box-drawn tables (VENDOR-FACTS §4, cross-check). Under
`uvx` in another repository the CLI may be missing, and its tables are no contract. The token provider reads a service
account's login from a CLI home of its own per account, a layout only hausmeister has. Scalingo's REST API does all
of it with documented calls: a bulk `PUT` of the variables, a `GET` that returns their values, a `POST` restart
answered with an operation to poll, a list of the containers with the time each started, and a list of the review
apps (VENDOR-FACTS §4, and design.md's Vendor facts for what §4 does not record yet).

Board step **06** (`06-scalingo`, Linear **MAX-11** "06 · Scalingo store and token", milestone **M1 Connectors**). It
depends on **02** (`02-toml-table-and-cli`, MAX-6) and through it on **01**. It blocks **10** (`10-live-suite`,
MAX-15), whose Scalingo sandbox app runs this store and probes the two questions this plan leaves open.

## What Changes

- A built-in store type `scalingo` (ARCHITECTURE §3 `stores/scalingo.py`, §6 Store): a place names an application,
  its region (`osc-fr1` or `osc-secnum-fr1`, the two VENDOR-FACTS §4 lists), its `connection` and whether it is a
  store of `production`.
- REST in place of the CLI: `sync_secrets` is one `PUT /v1/apps/{app}/variables`; `holds`, `get_secrets` and `plan`
  read `GET /v1/apps/{app}/variables`; `copies()` reads `GET /v1/apps/{app}/scm_repo_link/review_apps`; `holders`
  and the check for an application that runs nothing read `GET /v1/apps/{app}/ps`; `restart` is
  `POST /v1/apps/{app}/restart`, followed by its operation, read by its id, until `done` or `error`. No value reaches a
  command line, and no temporary file is needed.
- An answer the store cannot read, or one that names a further page, fails naming the application; it is never read
  as an empty list. A store reads each of its lists once until it writes, so a step on the largest table stays within
  Scalingo's 60 requests a minute but for the case design.md Decision 6 counts.
- A built-in connection type `scalingo`: an API token in the login keychain, exchanged at
  `POST https://auth.scalingo.com/v1/tokens/exchange` for a bearer of one hour, again after 50 minutes, one bearer for
  every store and provider of the connection.
- Time becomes a seam handed at construction (`safety.Clock`), a deviation from ARCHITECTURE §4 recorded in its §13.
- A built-in provider type `scalingo-token` (ARCHITECTURE §6 Provider), ported from hausmeister's `ScalingoToken`:
  issues a token with `POST /tokens` and the connection's bearer, lists and deletes by id (a token already gone counts
  as ended), and proves a token by the applications it must reach and those it must not. A token is never renewed in
  place (`PATCH /tokens/{id}/renew` ends the earlier one at once).
- ARCHITECTURE OQ-7 is answered by the owner (2026-12-19): the tokens this provider rotates belong to a service
  account without two-factor authentication; any account with it keeps its token by hand. No one-time code is asked.
- A built-in try type `scalingo` for a by-hand Scalingo token or a probe: the line's token is exchanged, nothing else.
- hausmeister's 15 tests of the store and 10 of the token and its try are ported under their names, their transport
  assertions moved from the CLI's command lines to the REST requests, and the few whose mechanism is gone renamed
  (design.md Decision 15); its 5 tests of the CLI's login home are replaced by tests of the connection.
- Not **BREAKING**: new types.

## Capabilities

### New Capabilities
- `connectors/scalingo`: the Scalingo application store, its connection, the token provider and the try: the calls,
  the restart and its wait, the copies, who may still hold an earlier value, the reads once per step, and the refusals.

### Modified Capabilities
- `core/table`: the table accepts the store, connection, provider and try types of Scalingo with their fields. ADDED
  requirements only: 02 states its built-in types as an open registry that each connector change adds to.

## Impact

- Code: `keyrotator/stores/scalingo.py`, `keyrotator/providers/scalingo.py` (the provider and the try), the `scalingo`
  connection in `keyrotator/connections.py`, `Clock` and `SystemClock` in `keyrotator/safety.py`, their entry models
  in `keyrotator/table.py`. No new dependency: HTTP through `safety.ask`.
- Tests: `tests/unit/test_scalingo_fixtures.py`, `tests/unit/test_scalingo_connection.py`,
  `tests/unit/test_scalingo_store.py`, `tests/unit/test_scalingo_token.py`, `tests/unit/test_table.py`,
  `tests/unit/test_safety.py`, the fake clock in `tests/unit/keytable.py`, fixtures under
  `tests/unit/fixtures/scalingo/` (documented answers, neutral names, values as placeholders).
- Docs: VENDOR-FACTS §4 (the calls and answers design.md reads), ARCHITECTURE §3, §4, §5.2, §12 (OQ-7 answered, two new
  questions) and §13 (the clock), TESTING §1, AGENTS.md Code Structure, CHANGELOG `## Unreleased`.
- External systems: Scalingo's API `https://api.<region>.scalingo.com/v1` and `https://auth.scalingo.com/v1` (unit
  tests only through a fake `ask`); the macOS keychain through 01's connection; the value files and the ledger through
  01's steps.
- Open questions: OQ-7 answered (above). Settled from developers.scalingo.com and the sources of Scalingo's CLI and Go
  client: the containers with their start, the review apps' call, the envelopes, pagination, the form of the
  `Location`. Open, with the behaviour until the live suite answers (design.md): Q1 what the review apps' call answers
  for an application without a repository link (until then: a failure naming the application); Q2 whether
  `POST /tokens` takes the connection's bearer, where the docs' example signs in with a password (until then: the
  bearer, and a refusal names the way by hand).
- Linear: MAX-11; the last apply pull request is the one that closes it (AGENTS.md, Linear).
