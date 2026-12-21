# keyrotator: architecture

What keyrotator is, the decisions it rests on, its parts and its contract. The open questions are §12; an
implementer treats them as binding and never guesses one. Vendor facts (endpoints, fields, limits) are in
[VENDOR-FACTS.md](VENDOR-FACTS.md), each with its source. This repository is public: it names no tenant, host,
workspace or keychain item of a consumer; examples use `example.com`.

## 1. Decisions

The owner decided these on 2026-12-18, after the analysis of the key tool that five repositories copy today
(hausmeister's `docs/research/key-tool-2026-12-18/`).

| # | Decision | Consequence |
|---|---|---|
| D1 | **Build our own package**; adopt no secret platform | No platform rotates Neon, Logfire, Gemini or Railway keys, and none prunes only after every store is proven and every older run has ended (oss-landscape.md). keyrotator is the key tool, extracted. |
| D2 | **Public repository on the owner's personal account**, MIT | `maxhoheiser/keyrotator`. Any repository of `traekka` or `gaudenzdorfer` installs it without a token. Nothing in it names a value, a host of ours or a person beyond the copyright line. |
| D3 | **The key table is TOML** (`keyrotator.toml`) | A repository without Python (Georgesbar) needs no code. What TOML cannot say (a try that signs in through a browser, a provider of one repository) is a Python reference the table names (§5.4), loaded only where the repository has a Python environment. |
| D4 | **Stores: GitHub, Deploybase, Scalingo, Railway. Providers: by hand, made here, OpenRouter, Scalingo, Railway; Neon, Logfire and Gemini as extras** | Scalingo stays because RES may use it again; Railway is in from the start because hausmeister moves there (its changes 163/164). |
| D5 | **Tests: the key tool's 174 tests, ported**, plus an on-demand live suite against sandboxes | The unit suite needs no network and no credential. The live suite runs only when a person starts it (TESTING.md §3). |
| D6 | **Adoption order**: leikom-sdk, idwell-sdk, post-dualezustellung-sdk, leikom-rpa, hausmeister, Georgesbar | Smallest table first. Each is a change in that repository, planned there (§11). |
| D7 | **Name `keyrotator`** | The name is taken on PyPI by an unrelated project, so keyrotator is **not published to PyPI**: a release is a git tag and a GitHub release, installed from git (§10). |
| D8 | **Reuse libraries where they delete code** | python-dotenv parses value files, keyring reads the management keys, Pydantic validates the table (§9). |
| D9 | **Rotation stages pending, current, previous** in the ledger | An interrupted `cycle` resumes where it stopped instead of issuing a second key (§7). |
| D10 | **Infisical's names for the connector operations** | A provider issues, revokes and rotates credentials, a store syncs and removes secrets, a connection is validated (§6). |

## 2. What it does

A repository keeps its credentials in **value files** of its main checkout (`.env.test`, `.env.github.ci`, …),
each filled from a **template** in `env.examples/` that names every line and says which is a secret and which a
variable. A **place** is one value file and the **store** the whole file goes to: a GitHub environment, the
repository's variables, a Deploybase project scope, a Scalingo app, a Railway service; or no store, for a file a
local run reads. A **key** is one credential with the **provider** that issues it and its **targets**: the lines of
the value files that hold it. A **connection** is the credential keyrotator itself uses to call a provider's or a
store's management API (an OpenRouter management key, a Railway account token): it lives in the login keychain,
never in a value file of its own: it is read from the keychain, or, where the same credential is also a key of
the table (a Deploybase Member key a workflow uses too), from that key's line in its value file (`from_key`).

The life of a key is six steps, each runnable alone, and `cycle` runs them in order:

| Step | What it does | Writes |
|---|---|---|
| `validate` | each value file against its template: missing, additional, unfilled lines | nothing |
| `rotate` | where the current key is 90 days old (or `--force`): a new key, written into every target file | value files, ledger |
| `check` | the files' keys answer at their service (one read-only call each) and are the ones the ledger knows | ledger |
| `push` | the files' keys into every store that lacks them, one question a store, then a restart where the store runs something | stores |
| `verify` | every store holds what the files hold | ledger |
| `prune` | revoke the previous key once every store is verified and no run older than the change is still running | provider |

Beside them: `list` (what each provider issued, against the ledger), `targets` and `envs` (the tables, reading no
file), `check envs` (every credential of every file, tried once), `update` (a store from its file), `align` (a value
file rewritten in its template's layout), `guardrails` (OpenRouter's guardrails as the table says them), and
`lint` (§8), the one command that runs in CI.

## 3. Package layout

```
keyrotator/
├── __init__.py        public API: Config, the model, the protocols, Failure, __version__
├── cli.py             `keyrotator <command> [words] [--flags]`: finds and loads the table, runs a command
├── model.py           Place, Key, Target, Held, IssuedKey, Probe, Plan, Config, the Provider/Store/Connection protocols
├── table.py           keyrotator.toml -> Config: Pydantic models of the table, references to Python (§5.4)
├── files.py           value files: read (python-dotenv), templates, write one variable, align, mode 600, atomic
├── ledger.py          .env.keys.json: stages, digests, migration from the key tool's format
├── steps.py           validate, rotate, check, push, verify, prune, cycle, list, update, align
├── safety.py          terminal guard, no-redirect HTTP, secure(), masked failures, process runner (stdin only)
├── tries.py           the built-in tries (`http`): one read-only call with a key
├── lint.py            `keyrotator lint`: the table against templates, workflows and the Makefile; reads no value
├── connections.py     Connection: where a management credential lives (keychain via keyring, or a key of the table)
├── providers/
│   ├── by_hand.py     ByHand: a person issues and ends it
│   ├── made_here.py   MadeHere: a random secret no service issues
│   ├── openrouter.py  OpenRouterKey, Guardrail (workspace and connection from the table)
│   ├── scalingo.py    ScalingoToken
│   ├── railway.py     RailwayToken (where the API can issue one, OQ-4)
│   ├── neon.py        extra [neon]: project API key, role password, storage key pair
│   ├── logfire.py     extra [logfire]: write token
│   └── gemini.py      extra [gemini]: API key through gcloud
└── stores/
    ├── github.py      GitHubStore: environments, repository variables, Dependabot
    ├── deploybase.py  DeploybaseStore: a project and its scope; a build as its restart
    ├── scalingo.py    ScalingoStore: an app's environment; a restart
    └── railway.py     RailwayStore: a service's variables in one environment; a redeploy
```

The core (everything outside `providers/neon.py`, `logfire.py`, `gemini.py`) depends on python-dotenv, keyring,
Pydantic and PyYAML (lint reads workflows) only, so `uvx` runs it in a repository with no Python. An extra adds what its provider needs.

## 4. The model

Carried over from the key tool's `key_tool.py` unchanged in meaning; only the module globals become a `Config`.

- `Held(secret, ident="", given=(), whole=())`: a key as a file holds it; `ident` is the public half of a pair,
  `given` what a try needs beside it, `whole` the full line where the key sits inside one (a connection URL).
- `IssuedKey(ident, name, created, last_used=None, short="", grants=())`: a key as its provider lists it, no secret.
- `Target(file, variable, ident="", beside={}, needs={}, also={}, user="", copied=True, abroad={})`: one line.
- `Key(name, base, provider, targets)`, `Place(name, file, store=None, template="")`, `Probe(name, attempt, uses, also)`.
- `Config(root, places, keys, probes, connections, stand_ins, not_tried, environment, settings)`: everything a
  step reads. **No module global holds state**: every step takes the `Config`, so two tables can run in one test.
- The three seams of TESTING §1 reach the parts that call out through their constructors, never through a global or
  a patch: a `Runner` (processes, with the Config's environment and extra paths), a `GitHubCli(run)` shared per
  table, an `ask` with an `opener` keyword for HTTP (`OpenRouterKey(ask=…)`), and a `Keychain` behind the
  keychain connection. What a run remembers (keys tried, the repository `gh` names, a management key read once)
  lives in those objects, one per table.

Settings with their defaults: `max_age_days = 90`, `expiry_warning_days = 14`, `templates = "env.examples"`,
`ledger = ".env.keys.json"`, `extra_paths = []` (added to `PATH` for the tools it runs).

## 5. The table: `keyrotator.toml`

### 5.1 Where it is

At the root of the main checkout (the parent of `git rev-parse --git-common-dir`, so a worktree uses the main
checkout's files), or the path in `--config` / `KEYROTATOR_CONFIG`. `KEYROTATOR_ROOT` overrides the root, as
`ROTATE_KEYS_ROOT` did.

### 5.2 Shape (a small SDK repository's table, as an example)

```toml
[settings]
max_age_days = 90

[connections.openrouter]
type = "openrouter"
workspace = "my-workspace"
keychain = { service = "openrouter-management", account = "openrouter" }

[places.local-test]
file = ".env.test"

[places.github-ci]
file = ".env.github.ci"
store = { type = "github", environment = "ci" }

[places.github-pr-review]
file = ".env.github.pr-review"
store = { type = "github", environment = "pr-review" }

[guardrails.review]
name = "example-sdk-review"
monthly_usd = 50
models = ["vendor/model-a", "vendor/model-b"]

[keys.vendor]
shared = { variable = "VENDOR_TOKEN", files = [".env.test", ".env.github.ci"], needs = { base = "VENDOR_BASE_URL" } }

[keys.vendor.provider]
type = "by-hand"
service = "Vendor API"
issued_by = "the vendor issues the token of the test tenant"
ended_by = "have the vendor end the earlier token"

[keys.vendor.try]
type = "http"
url = "{base}/me"
bearer = "token"
hosts = ["test.api.example.com"]

[keys.openrouter]
base = "example-sdk-review"
provider = { type = "openrouter", connection = "openrouter", guardrail = "review" }
targets = [{ file = ".env.github.pr-review", variable = "OPENROUTER_KEY" }]
```

### 5.3 Rules

- Pydantic models validate the whole table before any step runs, with `extra = "forbid"`: a misspelt field is an
  error naming its path in the file (`keys.leikom.provider.issued_by`), never a silent default.
- A `type` names a built-in provider, store, try or connection. Each built-in declares its own fields.
- `shared` is the key tool's `tool.shared`: one key, one variable, many files that must hold the same value.
- A place's `template` defaults to `env.example.<name>` for `.env.<name>`.
- The table never holds a value: a field whose name looks like a credential (`CREDENTIAL` pattern) is refused.

### 5.4 Python where TOML cannot say it

`type = "python"` with `ref = "module.path:Name"` (and `args = {…}`) names a provider, store or try written in the
repository (hausmeister's Leikom sign-in try imports `leikom_rpa`). It is imported from the repository root, so
it works only where keyrotator runs inside the repository's own environment (`uv run keyrotator`); under `uvx`
such an entry fails with one line that says so. The built-ins are themselves registered under their `type`, so a
repository's class and a built-in implement the same protocol (§6).

## 6. Connectors: Infisical's operation names

The key tool's protocols, renamed after Infisical's rotation provider (`TRotationFactory`), secret sync
(`<Destination>SyncFns`) and app connection (`validateCredentials`) contracts, in Python's spelling
(VENDOR-FACTS §1). Behaviour is unchanged; the names say what each call does for every vendor. Where Infisical has no
counterpart, the name stays ours.

**Provider** (Infisical: rotation provider)

| keyrotator | Key tool | Infisical | Does |
|---|---|---|---|
| `scope` | `scope` | — | what one call may reach: the workspace, the project |
| `issue_credentials(name) -> Held` | `create` | `issueCredentials` | a new key named `name` |
| `revoke_credentials(issued)` | `revoke` | `revokeCredentials` | end one key; a key already gone counts as ended |
| `check_active_credentials(held) -> str \| None` | `probe` | `checkActiveCredentials` | one read-only call with the key; why it fails, or `None` |
| `rotate_credentials(key, config, force) -> bool` | `OwnRotation.rotate` | `rotateCredentials` | for a key that cannot wait beside the earlier one (a role password): renews in place |
| `list_credentials(deleted=False) -> list[IssuedKey]` | `issued` | — | what the provider issued under the table's bases |

`Target.lines(held)` keeps its name; it is what Infisical calls `getSecretsPayload`: the lines one key becomes.

**Store** (Infisical: secret sync)

| keyrotator | Key tool | Infisical | Does |
|---|---|---|---|
| `sync_secrets(lines)` | `push` | `syncSecrets` | write lines into the store |
| `get_secrets(names) -> dict` | part of `holds` | `getSecrets` | the values of a store that can be read (Railway, Scalingo, GitHub variables); empty where it cannot (GitHub secrets, Deploybase) |
| `remove_secrets(names)` | part of `apply` | `removeSecrets` | take lines out |
| `holds(variable, secret, since) -> str \| None` | `holds` | — | whether the store holds the value, or a value set after `since` where it cannot be read |
| `label`, `restarts`, `production`, `copies()`, `restart()`, `holders(lines, seen)`, `plan()`, `apply()` | same | — | naming, the restart, the copies of a store, runs older than a change, `update`'s whole-file sync |

**Connection** (Infisical: app connection): `secret()` reads the management credential (keychain through keyring,
or a key of the table) and never shows it. Its protocol is in `model.py`, its implementations in `connections.py`.

01 ports only the operations the key tool has. `remove_secrets` (a store) and `validate_credentials()` (a
connection) are added by the first change whose step calls them, as a MODIFIED requirement of `core/model`.

## 7. Rotation stages and the ledger

The ledger (`.env.keys.json`, mode 600, git-ignored, beside the value files) keeps, per key, the versions keyrotator
knows by stage, after AWS Secrets Manager's `AWSPENDING` / `AWSCURRENT` / `AWSPREVIOUS`:

| Stage | Means | Enters by | Leaves by |
|---|---|---|---|
| `pending` | issued and in the value files; not yet proven in every store | `rotate` | `verify` proves every store: becomes `current` |
| `current` | in the files and every store | `verify` | the next `verify` of a newer pending key: becomes `previous` |
| `previous` | replaced, still valid at the provider | promotion of a newer key | `prune` revokes it once nothing runs that may hold it |

Infisical keeps two credential sets in the same way (Active, Inactive, Revoked, its "dual-phase" rotation), but
revokes the inactive set at the next scheduled rotation; keyrotator revokes `previous` only after `verify` and the
running-jobs check, and never on a timer. A revocation at OpenRouter can take `propagation_seconds` to reach every
request (VENDOR-FACTS §6), which `prune` reports.

Each version records its provider name, when it was written, its digest (HMAC-SHA256 under the ledger's own salt,
cut to 16 hex characters) and, per store, since when the store is known to hold it. Never a key.

**Resume**: `rotate` issues nothing while a key has a `pending` version; it says so and names `push`. `cycle`
therefore resumes an interrupted run from its stage: a `pending` version goes on to check, push and verify, a
`previous` one waits for prune. `--force` with a pending version is refused: the person revokes or adopts it first.

**Migration**: a ledger the key tool wrote (`{"salt", "keys", "seen"}`) is read once and rewritten: the last record
of a key becomes `current` where every store of its targets was seen, else `pending`; every earlier record
`previous`. The salt is kept, so every digest stays valid.

## 8. `keyrotator lint`

What each repository's `test_key_table.py` checks today, as one command that reads no value file and runs in CI:
every variable of a target is a line of its place's template; every template of `env.examples/` belongs to a place;
every secret a workflow under `.github/workflows/` reads comes from a job that names an environment, is a template
line under `# secret` of that environment's place, and is a target or a tried line; every variable a workflow reads
is a template line under `# variable`; every `make keys-*` target the Makefile has is a command (where there is a
Makefile); each OpenRouter guardrail names exactly the models the workflows and `.pr_agent.toml` call.

## 9. Dependencies and what stays ours

| Need | Taken from | Why |
|---|---|---|
| Parse value files, multi-line quoted values, line numbers | python-dotenv `parse_stream` (`Binding.original.line`) | deletes the statement parser; the PEM cases must pass unchanged (change 03) |
| Read a management key | keyring (`get_password(service, account)`); on macOS the same generic password `security add-generic-password -s … -a …` writes | deletes the `security` shell-out, works on Linux and Windows too |
| Validate the table | Pydantic v2 | the boundary of the package; clear errors with the path |
| TOML | `tomllib` (stdlib) | read only |
| Workflows for `lint` | PyYAML `safe_load` | `lint` reads `.github/workflows/*.yml`; parsing YAML by hand would be a parser of our own |
| GitHub | the `gh` CLI, value on stdin | `gh` encrypts a secret for the store and holds the person's login |
| HTTP | `urllib` with a no-redirect opener | a key is never sent on to a host a redirect names |

Not adopted: `neon-api` (no release since 2025-01), the generated OpenRouter SDK (daily releases, follows its own
HTTP rules), PyGithub/githubkit (would need a token and libsodium for what `gh` does), python-dotenv's `set_key`
(no fsync, keeps no mode 600 of a new file): keyrotator writes files itself.

## 10. Distribution

- A release is a tag `vX.Y.Z` on `main` and a GitHub release with the wheel and sdist, cut by `cd.yml` from the
  merged titles (commitizen) while the repository variable `RELEASES_ENABLED` is `true`.
- A repository without Python runs `uvx --from git+https://github.com/maxhoheiser/keyrotator@vX.Y.Z keyrotator <command>`.
- A Python repository adds `keyrotator @ git+https://github.com/maxhoheiser/keyrotator@vX.Y.Z` to its dev group and
  runs `uv run keyrotator`; only there can the table name Python (§5.4).
- Every repository pins one tag; moving to a newer tag is a pull request of its own.
- A `!` in a merged title bumps the major version once `v0.1.0` exists; before that no `!` reaches `main`.

## 11. Consumers and adoption

| Repository | Table today | What keyrotator must have for it |
|---|---|---|
| leikom-sdk | 95 lines: by-hand token (shared over three files), OpenRouter review key | core, GitHub store, `http` try |
| idwell-sdk | 121 lines | the same |
| post-dualezustellung-sdk | 146 lines: client certificate and key as one PEM pair, by hand | multi-line PEM values (change 03), a try that builds a TLS context (`python` ref) |
| leikom-rpa | 167 lines: a web sign-in, Browserbase | `python` try (Playwright) |
| hausmeister | 1,928 lines: Neon, Gemini, Logfire, Scalingo, eight GitHub environments, a local `.env` | the extras, Scalingo now and Railway after its move |
| Georgesbar | none yet: `OPENROUTER_KEY`, `DEPLOYBASE_API_KEY`, `INDEXNOW_KEY` | `uvx`, Deploybase store, `MadeHere` for `INDEXNOW_KEY` |

Each adoption is a change in that repository: its `keyrotator.toml` replaces `scripts/rotate_keys.py`;
`scripts/key_tool.py`, `test_key_tool.py` and `test_key_table.py` are deleted; `make keys-*` call keyrotator;
CI runs `keyrotator lint`; its `test_key_tries.py` stays where it tests its own tries. The ledger migrates itself (§7).

## 12. Open questions

| # | Question | Blocks | How it is answered |
|---|---|---|---|
| OQ-1 | Does python-dotenv's parser read every value file the five repositories hold (PEM pairs, `#NAME=` optional lines, lines a person mistyped) the way the key tool does? | 03 | change 03 runs the key tool's file tests against it; where it differs, the key tool's parser stays |
| OQ-2 | Does keyring read the existing keychain items without a second permission prompt per Python build? | 01 | tried by the owner on the Mac (🖐); if it prompts each time, `security` stays behind the same interface |
| OQ-3 | A policy edited in the dashboard is a copy the guardrail API no longer shows (VENDOR-FACTS §6). Does `check` compare the policies of a key whose assignment says `managed_by: policies`, or refuse it with a pointer? | 09 | decided in 09's design; probed in the live suite |
| OQ-4 | Can a Railway token be issued and revoked through the public API, and by which token? | 13 (MAX-17) | Partly answered 2026-12-21 by introspection (VENDOR-FACTS §3): `projectTokenCreate(input: {projectId, environmentId, name}): String!`, `projectTokenDelete(id): Boolean!`, `projectTokens(projectId)`. Which token kind (account, workspace) may call them: 13's 🖐 probe (task 1.1), recorded by task 1.2. Until 13 lands a Railway token is a `by-hand` key (07) |
| OQ-5 | Which OpenRouter workspace and management key keyrotator's own review key lives in | 11 | the owner (🖐) |
| OQ-6 | `gh secret set` trims the trailing line break of stdin (VENDOR-FACTS §7), so a PEM value in a GitHub secret lacks the final newline its value file holds. Does any consumer need it? | none (a documented limit) | the post SDK's integration suite reads its certificate from such a secret; checked in its adoption change, documented in ADOPTING.md |
| OQ-7 | Scalingo token creation needs `X-Authorization-OTP` when the account has 2FA (VENDOR-FACTS §4): ask for the code on the terminal, or leave the Scalingo token by hand? | 06 | the owner, while 06 is planned in detail |

## 13. Decision log

A change that deviates from a section above records it here in the same pull request: the date, the change, the
section, what was decided and why. The section itself is then corrected.

| Date | Change | Section | Decision | Why |
|---|---|---|---|---|
