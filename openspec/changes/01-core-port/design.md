# Design

## Context

See proposal.md, Why. The state this change builds on:

- **The package is empty.** `keyrotator/__init__.py` holds `__version__`; `pyproject.toml` has no runtime dependency;
  `tests/unit/` holds the harness tests (package, CI workflows, commit gate, change classifier, review, release docs,
  specs validator, planner guard, and 00's repo and code rules), none of them marked. The gate is `make lint && uv run
  pytest tests/unit -q && make specs` as 00 (`00-repo-foundation`) leaves it: `make lint` runs `ruff check .`, `ruff
  format --check .` and mypy; ruff selects 00's twenty families (`T20`, `S`, `BLE`, `DTZ`, `SIM`, `RUF` and `PLC`, with
  `PLC0415`, no import inside a function, among them), every exception a per-file ignore or a coded `noqa` with its
  reason; mypy runs with `strict = true` and `disallow_any_explicit`; the hooks run ruff and mypy from `uv.lock` in the
  project's environment, with no `additional_dependencies`; CI's `Unit Tests` holds `keyrotator/` to a coverage floor
  of 90 % (00's design, Decisions 2, 4, 5, 6 and 8).
- **The key tool** (`scripts/key_tool.py`, read in leikom-sdk; the five copies hash the same). A docstring of 168
  lines that is its specification; the protocols `Provider`, `OwnRotation`, `Store`; the data `Held`, `IssuedKey`,
  `Target`, `Key`, `Place`, `Probe`, `Plan`, `Record`, `Guardrail`; the providers `ByHand`, `MadeHere`,
  `OpenRouterKey`; the store `GitHubStore`; the module globals `PLACES`, `KEYS`, `PROBES`, `STAND_INS`, `NOT_TRIED`,
  `ENVIRONMENT`, `COMMANDS`, `TRIES` and two `functools.cache`s (`repository()`, `openrouter_management()`), set by
  `configure()`; the steps as functions of `(key, root)`; `main(argv)`. `scripts/rotate_keys.py` of each consumer
  builds its tables and calls `configure()`; no consumer passes `configure`'s `commands` (the five calls, read).
- **Its tests** (`tests/unit/test_key_tool.py`, 2,697 lines, 174 test functions in 22 classes) build a table of
  neutral names (`api.test`, `owner/name`), write value files under `tmp_path`, and replace `key_tool.run`,
  `key_tool.ask`, the tables and `TRIES` with `monkeypatch.setattr`, and `sys.stdin` and `input` with a terminal
  fake. Three of them (the keychain call, the empty keychain, the refused management key) name the owner's
  OpenRouter workspace or keychain item.

## Goals / Non-Goals

**Goals:**
- The key tool as a library whose behaviour and messages a consumer cannot tell apart from the key tool's, but for the
  substitutions of Decision 7.
- A `Config` and protocols that 02 to 09 build on without reopening this change: the table loader of 02 fills the
  `Config`; a store or provider of 05 to 08 implements the protocols of Decision 4 and takes its seam as 01's do.
- The 174 tests ported, every scenario of this change's specs proven by a test or a check that can fail.

**Non-Goals:**
- No console script, no `keyrotator.toml`, no table discovery, no `keyrotator lint`: 02. `main_checkout()` and its
  test go there.
- No python-dotenv (03), no rotation stages or ledger migration (04): the ledger stays in the key tool's format.
- No Deploybase, Scalingo, Railway, Neon, Logfire or Gemini (05 to 08); no Guardrail Policies (09).
- No `remove_secrets` and no `validate_credentials()` (Decision 4); no report of OpenRouter's `propagation_seconds`
  (ARCHITECTURE §7, change 04).

## Decisions

### 1. The layout and the direction of imports (ARCHITECTURE §3)

```
keyrotator/
├── __init__.py          Config, Settings, the model, the protocols, the built-ins, Failure, Skipped, NothingRuns,
│                        the helpers of a repository's own try (Answer, secure, refused, basic, said, soon, ask;
│                        Decision 17), __version__
├── model.py             Failure, Skipped, NothingRuns; Held, IssuedKey, Target, Key, Place (template_path),
│                        Probe, Plan; Provider, OwnRotation, Store, Connection; Settings (templates_dir), Config;
│                        url_login, url_with_password
├── safety.py            say, say_error; Answer, ask, NoRedirect; Runner; secure, refused, basic, said, soon,
│                        status; terminal_only, confirmed; Tries; CREDENTIAL, KEY_SHAPES, USER_AGENT
├── files.py             statements, assignments, value, filled, numbers, kinds, names_of, shaped;
│                        write_variable, write_private; text_of, read_variable, filled_lines, read_held, apart
├── ledger.py            Record, Ledger, moment, stamp, age_days
├── connections.py       Keychain, KeyringKeychain, SecurityKeychain, default_keychain, KeychainConnection
├── providers/by_hand.py ByHand, by_hand(), beside_of(), shared()
├── providers/made_here.py MadeHere
├── providers/openrouter.py Guardrail, OpenRouterKey, OpenRouterTry, openrouter_connection(), guardrails_command
├── stores/github.py     GitHubCli, GitHubStore, github_plan, UNFINISHED_RUNS
└── steps.py             select, split, flagged, places_of; the steps and their commands; COMMANDS; dispatch
```

Imports run one way: `model` ← `safety` ← `files` ← `ledger` ← `connections` ← `providers/*`, `stores/*` ←
`steps`. `steps` is the only module that knows the built-in classes (for the key tool's `isinstance` checks); a
provider or store never imports `steps`. The key tool's helpers that hausmeister's own providers call (`push`,
`in_files`, `in_stores`, `Ledger`) stay public in `steps` and `ledger`, with the `Config` as their first argument,
for change 08.

*Rejected:* one module per step (`validate.py`, `rotate.py`, …): the steps share a dozen helpers (`unmade`,
`in_files`, `recorded`, `in_stores`, `closing`), and ARCHITECTURE §3 names one `steps.py`.

### 2. A Config replaces `configure()` and the module globals (ARCHITECTURE §4)

`Config` is a frozen dataclass with exactly ARCHITECTURE §4's fields: `root: Path`, `places`, `keys`, `probes`
(tuples), `connections: Mapping[str, Connection]` (a protocol of `model.py` with `secret()`, which
`connections.KeychainConnection` implements, so `model` imports nothing of the package), `stand_ins`, `not_tried`,
`environment` (mappings) and `settings: Settings`. `Settings` is frozen: `max_age_days = 90`,
`expiry_warning_days = 14`, `templates = "env.examples"`, `ledger = ".env.keys.json"`,
`extra_paths: tuple[str, ...] = ()`. `Config` answers what the key tool read from the globals: `place_of(file)`,
`store_of(target)` (the key tool's `Target.store`), `place_name(target)` (`Target.place`), `templates_dir`
(`settings.templates_dir(root)`: `root / templates`, or the setting itself where it is absolute), `template_of(file)`
(`place.template_path(templates_dir)` for the place of the file, the rule `env.example.<name>` for any other file)
and `ledger_path`. `Settings.templates_dir(root)` and `Place.template_path(folder)` are the only places a template's
path is worked out (Decision 15). Every step and helper that read a global takes the `Config` first:
`validate_place(config, place)`, `check(config, key)`, `rotate(config, key, force, by_hand)`,
`push(config, keys, overwrite)`, `failures(config, keys, action)`, and so on.

No step of 01 reads `Config.connections`: an `OpenRouterKey` holds its connection, and `guardrails` takes the
connection of a guardrail's first key (Decision 16). The mapping is the table's record of its connections by name,
each made once by 02's loader and handed to the keys that name it; 05's `from_key` connection is the first to be
looked up in it.

`configure`'s `commands` (a repository's own commands beside the steps) is dropped: none of the five consumer tables
passes it, and its one test is replaced (Decision 14).

*Rejected:* a mutable module-level `Config` that `configure()` sets: the same global under another name, and two
tables could not run in one test (ARCHITECTURE §4: "No module global holds state").

### 3. The seams are handed to the parts that call out (TESTING §1; AGENTS.md "Writing Tests")

The three seams of TESTING §1 are values the built-ins receive when they are made, never names a test patches, and
**none of them has a default**:

- **Processes**: `safety.Runner(environment, extra_paths)`, a frozen callable with the key tool's `run` signature
  and one keyword more (`*args, stdin=None, quiet=False, env=None, cwd=None`), and its `environment()`. The key
  tool's `run` read the globals `ENVIRONMENT` and `EXTRA_PATHS`, so the seam has to carry them; `cwd` is the directory
  the tool runs in, the process's own where it is `None`, as in the key tool. `stores.github.GitHubCli(run, root)` is
  the `gh` of one table: it runs every `gh` call with `cwd=root`, answers `repository()` once (the key tool's cached
  `repository()`), runs `gh <words> <scope> --repo <repository>` and lists the runs of a state. So `gh repo view`
  names the repository of the table's root, never the one of the directory the process was started in, and a table
  of repository B run from repository A sets nothing in A. Every `GitHubStore` of a table shares one `GitHubCli`.
  `SecurityKeychain(run)` runs `security`.
- **HTTP**: `safety.ask`, the key tool's function, with one keyword more: `opener`, the no-redirect opener
  `NO_REDIRECT` by default, which the tests of `ask` replace instead of patching `NO_REDIRECT.open` as the key tool's
  tests do. `OpenRouterKey(guardrail, connection, ask)` and `OpenRouterTry(ask, warning_days)` take `ask` as a field.
- **Keychain**: `connections.Keychain` (Decision 10): `KeyringKeychain(backend)`, `SecurityKeychain(run)`, held by
  a `KeychainConnection(name, service, account, made_by, keychain)`.

`GitHubCli.run` and `.root`, `GitHubStore.cli`, `SecurityKeychain.run`, `KeyringKeychain.backend`,
`KeychainConnection.keychain` and the `ask` of `OpenRouterKey` and `OpenRouterTry` are required fields, and so are
`Runner`'s `environment` and `extra_paths`. A test that forgets a fake gets a `TypeError` when it makes
the built-in, before any tool runs, any request is sent or any keychain is read; it can never fall through to `gh`
signed in as the owner, to the network or to the login keychain. The real ones are passed by `default_keychain()`
(which answers `KeyringKeychain(keyring.get_keyring())`) and by 02's loader (Decision 15), nowhere else.

The two remaining process-wide memories move to the objects whose they are: the memo of tries (`TRIES`) is a
`safety.Tries` that every `ByHand` of a table shares (`ByHand.tries`, a required keyword field, so a `ByHand` made
without the table's memo is refused as well), and the management key is cached by its `KeychainConnection`. The
terminal stays `sys.stdin.isatty()` and `input()`, which the tests replace as the key tool's do: it is the person,
not part of the package.

*Rejected:* patching `keyrotator.safety.run` and `keyrotator.safety.ask` as the key tool's tests patch `key_tool.run`
(AGENTS.md forbids patching the package's own code, and one patch serves one table per process). *Rejected:* a
`seams` field on `Config`: the stores and providers exist before the `Config` that holds them, and their protocol
calls (`sync_secrets(lines)`, `issue_credentials(name)`) take no `Config` (ARCHITECTURE §6). *Rejected:* defaults to
the real seams (the plan's first draft): the key tool's tests build `GitHubStore(*CI)` and `OpenRouterKey(REVIEW_RAIL)`
bare in many places, and one missed fake would run `gh secret set` against this repository, call OpenRouter or read
the keychain, all three of which config.yaml and TESTING §1 forbid. *Rejected:* a `cwd` field of the `Runner` set
to the root: the fake `gh` replaces the whole `Runner`, so no test could see where `gh repo view` ran. *Rejected:*
the table naming its repository: one more field each consumer keeps equal to its remote by hand.

### 4. Infisical's operation names (ARCHITECTURE §6, D10; VENDOR-FACTS §1)

| Key tool | keyrotator | Note |
|---|---|---|
| `Provider.create(name) -> Held` | `issue_credentials(name) -> Held` | |
| `Provider.issued(*, deleted) -> list[IssuedKey]` | `list_credentials(*, deleted=False)` | |
| `Provider.revoke(key)` | `revoke_credentials(issued)` | |
| `Provider.probe(held) -> str \| None` | `check_active_credentials(held)` | |
| `Provider.scope` | `scope` | unchanged |
| `OwnRotation.rotate(key, root, force)` | `rotate_credentials(key, config, force)` | the `Config` replaces the root |
| `Store.push(lines)` | `sync_secrets(lines)` | |
| none (the store's whole `variables()` stays beside it) | `get_secrets(names) -> dict[str, str]` | the readable values of those names, filtered from `variables()`; a GitHub secret is never among them |
| `holds`, `plan`, `apply`, `copies`, `restart`, `holders`, `label`, `restarts`, `production` | same | |
| `Target.lines(held)` | same | Infisical's `getSecretsPayload` |
| `listed`, `ended`, `grants`, `account`, `answer` | same | the attributes `steps` reads with `getattr` |

`get_secrets` is in the protocol because ARCHITECTURE §6 lists it there, with what each store of 05 to 07 answers
(Railway and Scalingo their values, Deploybase nothing). No step calls it in 01. The GitHub store keeps the key tool's
`variables()` and `secrets()`, its own reads of the whole lists (no part of the Store protocol; a ported test calls
both), and `holds` and `plan` read through them as the key tool's do: `plan`'s `extra`, which `verify <place>` prints
as "in the store with no line in the file" and `update` as "(it stays; remove it by hand)", is every name the store
holds less the file's, so it needs the whole list and not the file's names. `get_secrets(names)` is `variables()`
filtered to the names asked for: a read the store already makes, not a new one. `remove_secrets` is not in 01: no path
of the key tool removes a line from a store ("They never remove", its docstring), so it would be a write no step calls
and no VENDOR-FACTS entry covers (`gh secret delete`). It comes with the first store whose step removes.
`validate_credentials()` is not in 01 either: the key tool proves the management key by its first call (a 401 or 403
is "OpenRouter refuses the management key of the keychain"), and no step of 01 would call it. ARCHITECTURE §6 is
updated to say both arrive with their first caller (task 12.1).

*Rejected:* keeping the key tool's names with Infisical's as aliases: two names for one call, and D10 decided.
*Rejected:* `holds` and `plan` reading through `get_secrets` with the file's names (round 1's revision): a
variable the store holds and the file lacks would drop out of `extra`, and `verify <place>` and `update` would no
longer name it (`TestVerify::test_a_variable_the_store_holds_and_the_file_lacks_is_named`).

### 5. The dispatcher is the key tool's `main` without `sys.argv` (ARCHITECTURE §3)

`steps.dispatch(config, words) -> int` runs `COMMANDS[words[0]](config, words[1:])`: the usage line and exit 2, a
`Failure` as one line on standard error and exit 1, any other error named by its class and frames. 02's
`cli.main()` reads `sys.argv`, finds and loads the table and calls it, so the output contract is proven here and
02 adds nothing to it. The `COMMANDS` table is fixed (Decision 2).

*Rejected:* only the step functions in 01 and the dispatcher in 02: seven ported tests assert what `main` prints
on standard error (`--drop is no flag of this command`, the usage line, the terminal guard, a failure line), and
they would wait for 02 or change their assertions.

### 6. One output path (AGENTS.md "Code Philosophy")

`safety.say(text="")` prints to standard output and `safety.say_error(text)` to standard error; no other module
calls `print` (a test searches the package). 02's CLI uses the same two. Every captured line of a test passes there,
so the ported tests' `token not in out` holds for every path.

Ruff holds it too (00's design, Decisions 2 and 4): `[tool.ruff.lint.per-file-ignores]` gains
`"keyrotator/safety.py" = ["T201", "S603", "S310"]` after one comment line giving the three reasons (the one output
path; the one process runner, a value on its stdin only; the one opener, which follows no redirect), so a `print`, a
process or a URL opener anywhere else in the package fails `make lint` (task 3.1).

### 7. The message contract: verbatim, with these substitutions

Every line the key tool prints and every failure it raises stays word for word, "this module" included, except:

| Key tool | keyrotator |
|---|---|
| `rotate_keys: ` before a failure on standard error | `keyrotator: ` |
| `usage: python -m scripts.rotate_keys …` | `usage: keyrotator …` |
| `` `security find-generic-password` runs from a terminal only `` | `` `<keychain>` … ``: `security find-generic-password` or `keyring`, the keychain's `name` (Decision 10) |
| the owner's workspace and keychain item in the management key's messages | the connection's workspace, service and account |
| `env.examples/` in a message | the name of the templates folder, its last part (`env.examples` by default; `templates` for `config/templates` or for an absolute `/srv/templates`), since the GitHub store knows the folder only from its template's path (Decision 15) |
| `.env.keys.json` in a message | the settings' ledger name (the same text by default) |
| `make update-envs env=<place>` and `… names="A B"` in `update`'s help | `keyrotator update <place>` and `keyrotator update <place> NAME ...` |
| the guardrail description `OPENROUTER_NOTE`, which names `scripts/rotate_keys.py` | "Set by keyrotator from the repository's keyrotator.toml: change the table, not this page." |
| the user agent `rotate-keys` | `keyrotator` |

The port answers the findings 00's rules raise in the key tool's module without changing a line it prints (00's
design, Decisions 2 and 4): `file_state`'s `datetime.fromtimestamp` takes `tz=UTC` and turns to local time with
`.astimezone()`, so it prints the local time the key tool printed (`DTZ006`, task 9.8); `witness`'s nested `if` becomes
one condition (`SIM102`, task 9.8); and the two `except Exception` that name an unexpected error by its class, in
`main` (now `dispatch`, task 9.1) and `check_file` (task 9.3), keep their `# noqa: BLE001` with their reason moved into
the comment line above it.

### 8. The owner's constants become settings and connection fields (ARCHITECTURE §4, §5.2)

| Key tool | keyrotator |
|---|---|
| `PLACES`, `KEYS`, `PROBES`, `STAND_INS`, `NOT_TRIED`, `ENVIRONMENT` | `Config` fields |
| `MAX_AGE_DAYS`, `EXPIRY_WARNING_DAYS`, `LEDGER` | `Settings.max_age_days`, `.expiry_warning_days`, `.ledger` |
| `TEMPLATES` (the folder beside the script) | `Settings.templates`, resolved against `Config.root` (Decision 13) |
| `EXTRA_PATHS` (two Homebrew paths) | `Settings.extra_paths`, none by default: a table that needs a tool off the shell's `PATH` names it |
| `OPENROUTER_WORKSPACE`, `OPENROUTER_KEYCHAIN`, `OPENROUTER_STORE` | the OpenRouter connection's `workspace`, `service` and `account`; the message is built from them |
| `COMMANDS` | `steps.COMMANDS`, fixed |
| `OPENROUTER_API`, `OPENROUTER_INTERVAL`, `OPENROUTER_MODELS`, `CREDENTIAL`, `KEY_SHAPES`, `PROBE_SECONDS`, `PROBE_PAUSE`, `UNFINISHED_RUNS`, `DIGEST_LENGTH`, `BODY_LIMIT`, the patterns, `BEFORE_ALIGN`, `LEFT_OVER`, `DROP` | unchanged constants of their module: they describe a vendor or the format, no owner |

`soon(expires: str, warning_days: int) -> str` takes the warning as a required argument; `OpenRouterTry(ask,
warning_days)` is made with it, and 02's loader makes it with `settings.expiry_warning_days` (Decision 15). `rotate`,
`renew`, `remake` and `standing` read `config.settings.max_age_days`. A test of the package searches it for the
owner's constant names and for absolute local paths.

### 9. The ledger in today's format (ARCHITECTURE §7)

`Record` and `Ledger` move unchanged: the JSON object `{"salt", "keys", "seen"}`, an HMAC-SHA256 of
`<ident>\n<secret>` under the salt cut to 16 hex characters, mode 600, written through `write_private`.
`Ledger.open(path)` takes `config.ledger_path` where the key tool took the root; the refusal names `path.name`. The
key tool and keyrotator read and write each other's file, so a repository can switch and switch back during its
adoption. Stages and the migration of ARCHITECTURE §7 are change 04's.

### 10. The keychain: keyring, with `security` behind the same seam (ARCHITECTURE D8, §9; OQ-2)

```
class Keychain(Protocol):
    name: str                          # what the terminal guard and a failure name
    def password(self, service: str, account: str) -> str | None: ...
```

- `KeyringKeychain(backend)`: `name = "keyring"` (keyrotator calls keyring's Python API and runs no keyring
  command, so the guard names the library); `backend.get_password(service, account)`. keyring answers `None` for a
  missing item; `KeyringError` and its subclasses (`KeyringLocked`, `NoKeyringError`) become
  `Failure(f"the keychain refused: {type(error).__name__}")` with no message, cause or context.
- `SecurityKeychain(run)`: `name = "security find-generic-password"`; `run("security", "find-generic-password",
  "-s", service, "-a", account, "-w", quiet=True).strip()`, a `Failure` read as `None`, as the key tool reads it.
  The key tool passed `-s` alone; the account is added because keyring needs it and the item was always stored with
  the account the key tool's own instruction names (`-a openrouter`).
- `default_keychain()` answers `KeyringKeychain(keyring.get_keyring())` until OQ-2 is answered (tasks 6.3, 6.4).
  `get_keyring()` picks the backend and reads no item. It is the only place the default is chosen: a
  `KeychainConnection` has no default keychain (Decision 3), and 02's loader hands each connection
  `default_keychain()`. keyring keeps the backend it picked for the whole process (`keyring/core.py`, the module's
  `_keyring_backend`, set by the first `get_keyring()`), so the test of the default detects it again
  (`keyring.core.init_backend()`) after it names the backend in `PYTHON_KEYRING_BACKEND`, whatever ran before it.
- `KeychainConnection(name, service, account, made_by, keychain)`: `secret()` calls `terminal_only(keychain.name)`,
  reads once, caches the value in a field outside `repr` and comparison, and raises `"the login keychain gives no
  {name}; {made_by}"` for none. `providers.openrouter.openrouter_connection(workspace, service, account, keychain)`
  makes the OpenRouter one, `made_by` being "make one in the workspace `<workspace>` at OpenRouter (Keys, Management
  keys) with an end date, and store it with `security add-generic-password -U -s <service> -a <account> -w`, which
  asks for it".

*Rejected:* keyring alone: OQ-2 may show a prompt for every Python build `uvx` makes, and the owner then needs
`security` without a release. *Rejected:* `security` alone: D8 adopts keyring, which works off macOS too.

### 11. `Guardrail` lives in `providers/openrouter.py` (ARCHITECTURE §3)

§3 lists `Guardrail` under both `model.py` and `providers/openrouter.py`. Its `body` is OpenRouter's wire shape
(`allowed_models`, `limit_usd`, `reset_interval`, `include_byok_in_budgets`), so it lives with OpenRouter; the
package exports it. §3 is corrected and the deviation gets its row in §13 (task 12.1).

### 12. A secret made here is rotated by the steps (ARCHITECTURE §3)

The key tool's `MadeHere.rotate` calls `remake` of the steps. In the package that is an import of `steps` by a
provider, a cycle, and ruff's `PLC0415` forbids the local import that would break it. `steps.rotate` therefore checks
`isinstance(provider, MadeHere)` where the key tool checked `OwnRotation`, after the same loop over the target files,
and calls `remake`; `MadeHere` offers no `rotate_credentials`. What `rotate` does is unchanged.

### 13. The templates folder is resolved against the root (ARCHITECTURE §4, §5.1)

The key tool reads templates from the checkout the script runs in and value files from the main checkout; from a
worktree those differ. `Settings.templates_dir(root)` is `root / templates` unless the setting is absolute, so the
table loader of 02 decides by what it writes there (02 may resolve it against the table file). Until 02, nothing but
the tests builds a `Config`. A message names the folder by its last part (Decision 7); a relative and an absolute
setting are both tested (`TestValidate`, task 9.1).

### 14. The 174 tests, ported by module (ARCHITECTURE D5; TESTING §2)

| Key tool class | Tests | Target file |
|---|---|---|
| TestTheLinesOfAFile, TestALineWithASpaceBeforeTheEqualsSign | 12 + 1 | `tests/unit/test_files.py` |
| TestTheLedger | 4 | `tests/unit/test_ledger.py` |
| TestAsking, TestTheHostsAKeyIsTriedAt, TestHttpBasic, TestRunningATool | 5 + 5 + 1 + 2 | `tests/unit/test_safety.py` |
| TestWhatARepositoryPlugsIn: `test_a_tool_runs_with_what_the_table_names_where_the_shell_names_nothing` | 1 | `tests/unit/test_safety.py` |
| TestAGitHubStore | 6 | `tests/unit/test_github_store.py` |
| TestTryingTheOpenRouterKey, TestAKeyOfOpenRouter | 5 + 37 | `tests/unit/test_openrouter.py` |
| TestChoosingKeysAndPlaces, TestValidate, TestCheck, TestRotate, TestPush, TestTheRestartAfterAStoreWasSet, TestVerify, TestPrune | 4 + 6 + 14 + 6 + 7 + 3 + 6 + 7 | `tests/unit/test_steps.py` |
| TestAlign | 17 | `tests/unit/test_align.py` |
| TestAWholeFileIntoItsStore | 8 | `tests/unit/test_update.py` |
| TestTheCommands, but `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` | 7 | `tests/unit/test_commands.py` |
| TestWhatARepositoryPlugsIn, but the environment test | 9 | `tests/unit/test_commands.py` |
| TestTheCommands: `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` | 1 | change 02 (table discovery, ARCHITECTURE §5.1) |

173 here and 1 in 02. The fakes several files use (`Service`, the `gh` fake `GitHub`, `Terminal`), the constants
(`BEFORE`, `AFTER`, `LONG_AGO`, `CI`, `CD`, `REVIEW`, `TEMPLATES`, `UNFILLED`, `COST`) and the helpers (`write`,
`fill`, `whole`, `main`, `records`, `age`, and the new `config` and `store`, which make a table in the order of
Decision 15) go to `tests/unit/keytable.py`; the fixtures (`api`, `site`, `github`,
`terminal`, `token`, `tries`, and `root`, which becomes `config`: the same table as a `Config`) to
`tests/unit/conftest.py`; the fakes of one file (`Runner` of the restart tests, `Own`, `Listed`, `Reply`, `Asked`,
`OpenRouter`, `Sent`) stay in it. `tests/unit/fixtures/key_tool_tests.tsv` lists the 174 names, each with its target
file, or `02`, or the name it was renamed to; `test_test_rules.py` holds it against the suite in both directions it
can fail: it counts 174 rows of 174 distinct names, exactly one `02` and exactly one rename, so a list written short
or a test removed with its row fails; and it finds every other name, and the new name, as a test function of the
file its row names, so a test removed or renamed alone fails.

The check that no test patches the package reads each test module's syntax tree (`ast`), not its text. It collects
the names a module binds from the package (`from keyrotator import safety`, `from keyrotator.steps import say`,
`import keyrotator.safety as s`) and finds every call of `setattr`, `delattr`, `setitem` or `delitem` whose first
argument is one of those names, an attribute chain rooted at one of them or at `keyrotator`, or a string that is
`keyrotator` or starts with `keyrotator.`. A call on `sys`, `builtins`, `os.environ` or a test's own object is no
patch of the package. The finder is a function of `test_test_rules.py`, and
`test_a_planted_patch_of_the_package_is_found` runs it over four planted sources (three patches, one terminal) so
the check is shown to fail.

A ported test keeps its name and its assertions, and its class where the whole class moves (TESTING §2); the
environment test of TestWhatARepositoryPlugsIn joins TestRunningATool. What may change, and nothing else:
- the call: `main("check", "api")` becomes `main(config, "check", "api")` over `steps.dispatch`; module functions take
  the `Config`; an operation of Decision 4 takes its new name;
- the table: `monkeypatch.setattr(key_tool, "KEYS", …)` becomes a `Config` made for the case
  (`dataclasses.replace(config, keys=…)`); `TRIES` reset becomes `tries.clear()`; `cache_clear()` becomes a new
  connection; the `PROBE_SECONDS` and `OPENROUTER_API` patches are dropped (that probe passes at once, and the
  OpenRouter fake answers under the real base);
- the fakes: handed to `GitHubCli`, `OpenRouterKey`, `OpenRouterTry`, `SecurityKeychain` and `ask(opener=…)`
  instead of patched in; the `gh` fake `GitHub` takes the `cwd` keyword and records it; a bare `GitHubStore(*CI)`
  becomes `store(github, *CI)` of `keytable.py`, which makes the store with the table's `GitHubCli` and its place's
  template (Decision 15);
- the owner's workspace and keychain item become `example-workspace` and `example-management`;
- the findings 00's rules raise in the key tool's tests: the three `RUF043`, the one `C406` and the one `SIM300`, each
  fixed as `ruff rule <code>` says, the assertion checking what it checked (`S106`, `S603` and `S607` are answered by
  the tests' per-file ignore, and `PT018` is ignored everywhere; 00's design, Decisions 3 and 4);
- text from Decision 7's substitutions; the keychain call gains `-a openrouter` (Decision 10); the frames of the
  unexpected error name the fake try's frame and a keyrotator module instead of `broken` and `key_tool.py`;
- the variable `ROTATE_KEYS_ROOT`, which the key tool's `root` fixture set and the tables test deleted, is dropped:
  the root is the Config's, and finding it is 02's;
- the two tests that patched `main_checkout`: the terminal guard test drops the patch and runs on the `config`
  table, and the unexpected error is raised by the fake try. 01 has no `main_checkout`, and the readers would not
  show a read before the guard on their own: they ask `is_file()` first and `Ledger.open` answers a fresh ledger for
  a missing file, so a step that read first on a root without files would still exit 1 with the guard's sentence.
  The order is held by the new `test_without_a_terminal_a_command_opens_no_file_and_prints_nothing`, and the
  tables test's "opening no file" by the new `test_targets_and_envs_open_no_file_under_the_root` (below).

Those two new tests run on a table whose value files and templates are written, inside `opened(root)` of
`tests/unit/keytable.py`: the list of every path under the root that an `open`, `os.listdir` or `os.scandir` audit
event names while the block runs, recorded by one hook `keytable.py` adds with `sys.addaudithook`. A hook observes
and changes nothing, so it patches nothing of the package. The guard test asserts, for each of the nine commands
without a terminal, exit 1, an empty standard output and an empty record; then `validate`, run from the terminal
under the same record, opens the value files, so the record is shown to see a read.
*Rejected:* standard output alone: a step that read a file before its guard and printed nothing yet would pass.
*Rejected:* value files of mode 000: a run as root reads them anyway, and `is_file()` still answers yes.

`test_configure_sets_the_tables_and_adds_the_commands_of_the_repository` tests `configure` and repository commands,
which are gone; it becomes `test_a_config_holds_the_tables_and_nothing_else_by_default`, recorded in the port list.

New tests, for what the key tool never tested or what 01 adds: `test_model.py` (settings, the lines of a pair and
of a URL, the operations of the built-ins, a built-in made without its seam), `test_safety.py` (the user agent, a
withheld message, the directory a tool runs in, `soon` with its warning days), `test_connections.py` (keyring and
`security` behind the seam, a locked keychain, no secret in a `repr`, the default), `test_basic_providers.py` (the
by-hand helper; a secret made here: rotate, the maximum age, the length check), `test_files.py` (mode 600 and a
link), `test_ledger.py` (the key tool's format, the settings' name), `test_github_store.py` (the Dependabot store,
the repository of the root, a place that names its template, `get_secrets`), `test_steps.py` (the settings' maximum
age, a templates folder relative and absolute, a variable only the store holds named by `verify <place>`),
`test_openrouter.py` (the try's warning days, the connection each guardrail is set through), `test_commands.py` (two
tables in one process, no file opened before the terminal guard, no file opened by `targets` and `envs`),
`test_package.py` (one output path, no owner's constant, the names a repository's try imports) and
`test_test_rules.py` (markers, no patch and a planted one, the port list). A new test may join a ported class; a
ported test gains no assertion.

### 15. A GitHub store's template, and the order a table is built in (ARCHITECTURE §4, §5.3)

`GitHubStore(cli, template, flag="", name="", production=False)`. `template: Path` is the resolved path of its
place's template and equals `config.template_of(place.file)`; the key tool's store looked its own place up in
`PLACES` for it (`GitHubStore.variable`), which a store cannot do without the `Config`. The store reads `kinds` of
that file where it is one, else every line counts as a secret (the key tool's rule), and its failure without a
template names `template.parent.name` ("has no template in env.examples/: …"). `plan(values, template)` keeps the
protocol's signature: the step hands it the text of `config.template_of(place.file)`, the same file.

02's loader builds a table in this order, and `tests/unit/keytable.py`'s `config(…)` in the same:

1. the root, the `Settings` and the environment mapping, read from the table;
2. from them: one `Runner(environment, settings.extra_paths)`, one `GitHubCli(runner, root)`, one `Tries()` and the
   folder `settings.templates_dir(root)`;
3. each connection once: `openrouter_connection(workspace, service, account, default_keychain())`;
4. the stores, each `GitHubStore(cli, place.template_path(folder), …)`, then the providers and tries:
   `ByHand(…, tries=tries)`, `OpenRouterKey(guardrail, connections[name], safety.ask)`,
   `OpenRouterTry(safety.ask, settings.expiry_warning_days)`;
5. `Config(root, places, keys, probes, connections, stand_ins, not_tried, environment, settings)` with the values
   of step 1.

Every copy a built-in holds comes from a value step 1 also puts into the `Config`, and a template's path comes only
from `Settings.templates_dir` and `Place.template_path`, which `Config.templates_dir` and `Config.template_of` call
as well; so a store's template is the Config's by construction, and the scenario "A place that names its template"
holds it. The requirements say what 01's code guarantees: the steps read the maximum age, the templates folder and
the ledger from the `Config`; the runner and the OpenRouter try use what they were made with (core/model "Settings
and their defaults", core/safety "A tool runs with the table's environment"). 02's loader test holds the copies equal
to the Config's for its fixture tables.

*Rejected:* the template's text in the store: the text cannot say which folder it came from, so the failure could
not name it, and a missing template and an empty one would read alike. *Rejected:* the step handing the store the
kinds: `sync_secrets(lines)` would take a second argument the stores of 05 to 07 have no use for, against
ARCHITECTURE §6.

### 16. `guardrails` sets each guardrail through the connection of its first key (ARCHITECTURE §6)

The key tool listed and set every guardrail with its one management key and its one `ask`. In keyrotator each
`OpenRouterKey` holds its connection and its `ask`, and a table may name several connections. `guardrails_command(
config, words)` groups the table's OpenRouter keys by guardrail in the table's order (the key tool's `guardrails()`)
and takes, for each guardrail, the connection and `ask` of the first key under it. A later key under the same
guardrail with another connection (one that does not compare equal; 02 makes each connection once, so keys naming
one connection hold the same object) is refused, naming both keys, after the word check and the check for no key of OpenRouter and
before the terminal guard, so no keychain is read and nothing is sent. The guardrails of each distinct connection are
listed once, so a table with one connection sends the requests the key tool sent. `openrouter_rows(path, what,
connection, ask)` and `openrouter_guardrails(connection, ask)` take both as arguments; `issue_credentials`,
`list_credentials` and `revoke_credentials` use the key's own.

*Rejected:* one OpenRouter connection per table: a table whose keys live in two workspaces could not set its
guardrails at all. *Rejected:* a connection named on the guardrail entry: a field of 02's table that repeats what its
keys already say, and can contradict it.

### 17. The helpers a repository's own try imports (ARCHITECTURE §3, §5.4)

The owner decided this for change 12 (the guide to adoption): a `python` try imports `Failure`, `Answer`, `secure`,
`refused`, `basic`, `said`, `soon` and `ask` from `keyrotator`, the supported API of v0.1.0, exported from
`keyrotator/__init__.py` beside the model. `Answer` joined the seven in 12's second round, also the owner's decision:
it is the type `ask` answers and `refused` and `said` take, so a try that annotates its own helper needs it from the
same place. `ask` is `safety.ask` itself, the request that follows no redirect with `NO_REDIRECT` as its default
opener: 02 makes a `python` try with its roles and `args` alone, so no seam is handed to it and it calls `ask`
directly; such a try is tested in its own repository. `soon(expires: str, warning_days: int) -> str` takes the warning
days as a required argument, since a try has no `Config`: post-dualezustellung-sdk's `try_client` passes its own
number (`soon(ends.isoformat(), 14)`), as 12's guide shows. `status` stays in `safety` and is no part of that API.
ARCHITECTURE §3 lists only the model and `Failure` as exports; the row of §13 says why (task 12.1).

*Rejected:* declaring `keyrotator.safety` public: every name in it, `Runner` and `Tries` included, would become the
contract of v0.1.0.

### 18. Four stacked pull requests (AGENTS.md, Feature lifecycle)

The owner decided the split (critic round 1, M2 and Question 1): about 3,000 lines in one pull request is too much
for its one review. tasks.md names the four. Each is based on the branch of the one before, opens with
`Part of MAX-5`, and the last opens with `Closes MAX-5`; each gets its own `/review`. OQ-2's 🖐 trial and its
**Blocked** task land in the last, so the owner's trial holds none of the first three.

## Vendor facts

Every external call of this change, with its VENDOR-FACTS entry. A call no entry covers is recorded by task 1.2
before the code that makes it. The OpenRouter OpenAPI file, gh's manual pages and keyring's source were read on
2026-12-19 for this plan; GitHub's page on secrets, gh's source for the `HTTP 404` text and `security(1)` are read by
task 1.2.

| Call | Made by | Source |
|---|---|---|
| `gh secret set NAME [--env E \| --app dependabot] --repo R`, value on stdin | `GitHubStore.sync_secrets`, `apply` | VF §7 (stdin, `-e`, `-a`); `-R, --repo` is gh's inherited flag: to record from https://cli.github.com/manual/gh_secret_set |
| `gh variable set NAME [--env E] --repo R`, value on stdin | `sync_secrets`, `apply` | VF §7; https://cli.github.com/manual/gh_variable_set ("reads from standard input if not specified") |
| `gh secret list --json name,updatedAt`, `gh variable list --json name,value` | `holds`, `get_secrets`, `plan`, `holders` | VF §7; both commands page through every result, so GitHub's 30 variables per page do not cut the list |
| `gh repo view --json nameWithOwner -q .nameWithOwner`, run in the Config's root | `GitHubCli.repository` | to record: https://cli.github.com/manual/gh_repo_view lists the JSON field `nameWithOwner` and, without an argument, views the repository of the current directory's git remote |
| `gh run list --repo R --status S --limit 100 --json createdAt` for S in `queued`, `in_progress`, `waiting`, `requested`, `pending`, `action_required` | `GitHubStore.holders` | to record: https://cli.github.com/manual/gh_run_list (`-L, --limit`, default 20; `-s, --status` takes all six; JSON field `createdAt`) |
| when a workflow run reads its secrets | `GitHubStore.holders` | to record: https://docs.github.com/en/actions/reference/security/secrets, which the key tool cites |
| `gh`'s message for an environment it does not know holds `HTTP 404` | `GitHubCli` call of a store | to record with a permalink into cli/cli at the pinned commit; **UNVERIFIED** until then (the key tool matches the text) |
| `GET /keys?include_disabled=true&offset=N` | `list_credentials` | VF §6 |
| `POST /keys` `{"name"}` → 201, `key`, `data.hash` | `issue_credentials` | VF §6 |
| `DELETE /keys/{hash}` → 200 | `revoke_credentials`, the delete after a failed assignment | VF §6 |
| `GET /guardrails?limit=25&offset=N` → `data`, `total_count` | `issue_credentials`, `guardrails` | VF §6 (limit at most 100) |
| `POST /guardrails/{id}/assignments/keys` `{"key_hashes"}` → `assigned_count` | `issue_credentials` | VF §6 |
| `POST /guardrails` → 201; `PATCH /guardrails/{id}` → 200, lists replaced | `guardrails` | VF §6 states both operations and the replace; the 201 is to record from https://openrouter.ai/docs/openapi/openapi.yaml |
| `GET /key` with the key: `is_management_key`, `is_provisioning_key`, `limit`, `limit_remaining`, `expires_at` | `check_active_credentials`, `OpenRouterTry` | VF §6 |
| `GET /key`: `data.budgets[]` with `scope` (one value `api_key`), `limit_usd`, `reset_interval` | `check_active_credentials` | to record: the OpenAPI file, operation `getCurrentKey` and the budget scope's enum |
| `GET /models/user?limit=20` → `data[].id` | `check_active_credentials` | to record: the OpenAPI file, `/models/user` (`limit` at most 1000) |
| `security find-generic-password -s S -a A -w`; `security add-generic-password -U -s S -a A -w` (named in a message) | `SecurityKeychain`; the connection's message | to record from Apple's `security(1)` (a source permalink into apple-oss-distributions/Security, or the manual) |
| keyring `get_password(service, username) -> str \| None`; the macOS backend matches the service and the account of a generic password; `KeyringLocked` and `KeyringError` | `KeyringKeychain` | to record: jaraco/keyring at a pinned commit (`keyring/backends/macOS/__init__.py`, `keyring/errors.py`); read through context7 `/jaraco/keyring` |

Facts held against the port:

- **OpenRouter `GET /keys` has no total and pages by 100** (VF §6). The key tool's `openrouter_rows` asks offset 0,
  adds the length of each page and asks again until a page is empty; it stops at a `total_count` only where a list
  gives one. So it reads every key: correct for the keys, at the price of one request that answers empty after the
  last page, and that empty page is the only end the documentation implies. The guardrails list sends `limit=25`
  (within the maximum of 100) and stops at its `total_count`: correct too. Unchanged.
- **`GET /keys` leaves out expired keys unless `include_expired` is set** (VF §6). The key tool sends
  `include_disabled=true` alone, so `list_credentials(deleted=True)`, which `rotate` reads for the names already
  taken, never sees an expired key, and `list` shows none. A new name could repeat an expired key's name. Unchanged
  in 01: the behaviour is the key tool's.
- **`DELETE /keys/{hash}` answers `propagation_seconds`** (VF §6). The key tool reads the status alone and 01 keeps
  that; reporting the delay in `prune` is ARCHITECTURE §7, change 04.
- **`gh secret set` trims the trailing line break of stdin** (VF §7, OQ-6). The store sends each value unchanged, as
  the key tool does, so a PEM secret reaches GitHub without its last line break. `verify` proves a secret by its date
  and is not affected. Whether `gh variable set` trims too is stated nowhere (the manual says only that it reads
  stdin): a multi-line variable could compare as "another value". Left to 03 with OQ-6.
- **GitHub's variable lists hold at most 30 per page** (VF §7); `gh variable list` follows the pages itself, so the
  store sees every variable. A call through `gh api` would need its own paging; 01 makes none.

## Libraries

- **keyring** (new runtime dependency): `get_password(service, username)` answers the password or `None`; errors
  `KeyringError`, `KeyringLocked`, `NoKeyringError` in `keyring.errors`; `keyring.get_keyring()` answers the active
  backend (an instance of `keyring.backend.KeyringBackend`, the type of `KeyringKeychain.backend`), reads no item
  and keeps it for the process; `keyring.core.init_backend()` picks it again, `PYTHON_KEYRING_BACKEND` before any
  configuration file; `keyring.backends.fail.Keyring` raises `NoKeyringError` on every read; the macOS backend
  queries `kSecClassGenericPassword` by `kSecAttrService` and `kSecAttrAccount`. Read through context7
  `/jaraco/keyring` on 2026-12-19, and `keyring/core.py` and `keyring/backends/fail.py` of keyring 25.7.0 (the
  version this repository's lock already holds through its development tools); the version is the one
  `uv add keyring` resolves. keyring ships `py.typed`, so mypy checks it in the project's environment, where the mypy
  hook also runs since 00 (task 6.1).
- **subprocess**: `subprocess.run(…, cwd=…)` runs the tool in that directory (the standard library's documentation),
  which `Runner`'s `cwd` hands on.
- **sys.addaudithook**: a hook sees the events `open` (its first argument the path), `os.listdir` and `os.scandir`
  (the standard library's audit events table), and stays for the life of the process; `Path.is_file()` raises no
  event. Checked on 2026-12-19 with a script that read, listed and globbed a temporary folder.
- **pytest**: `markers` and `--strict-markers` in `[tool.pytest.ini_options]`, read through context7
  `/pytest-dev/pytest` on 2026-12-19.
- The standard library as the key tool uses it (`urllib.request` with `HTTPRedirectHandler`, `subprocess.run`,
  `hmac`, `tempfile.mkstemp`, `os.replace`, `secrets`).

## Risks / Trade-offs

- [A built-in made without its seam uses the real one] → removed: no seam has a default (Decision 3), so such a
  built-in raises a `TypeError` when it is made (core/model "A built-in is made with what it calls out through");
  `test_test_rules.py` refuses a patch of the package. Only `default_keychain()` and 02's loader pass the real ones.
- [keyring may prompt per Python build (OQ-2)] → `security` is built and tested behind the same seam; the owner's
  trial (6.3) decides the default before pull request D, the last, is ready.
- [`steps.py` is as long as the key tool's steps (about 1,300 lines)] → accepted: §3 names one module, and a split is
  a refactor once the stages of 04 settle.
- [A message drifts from the key tool's] → the ported assertions pin the text; Decision 7 lists every substitution.
- [The templates folder moves from the code checkout to the root (Decision 13)] → no consumer runs keyrotator before
  02 loads a table, and 02 decides.
- [`ByHand` instances made without the table's `Tries` would each keep their own] → `tries` is a required keyword
  field; 02's loader passes one per table, and the tests pass one per table.
- [A copy a built-in holds drifts from the Config's (a store's template, the runner's environment)] → each is made
  from the values the Config holds, in the order of Decision 15, and a template's path only through
  `Settings.templates_dir` and `Place.template_path`; 02's loader test holds them equal.
- [Two test helpers leave process-wide state: the audit hook of `opened` (Decision 14) and keyring's backend after
  the test of the default (Decision 10)] → accepted: the hook records only while a block runs and changes nothing,
  and the backend left is keyring's fail backend, which reaches no keychain.
- [The four pull requests each pass the gate but the change is only whole at the last] → each lands working code
  with its own tests; nothing consumes keyrotator before 02, and the port list's test (11.2) runs in the last.

## Migration Plan

None: no consumer runs keyrotator before its adoption change (ARCHITECTURE §11), and the ledger keeps the key tool's
format (Decision 9). Rollback is reverting the pull requests of Decision 18, newest first.

## Open Questions

- **OQ-2** (ARCHITECTURE §12): does keyring read the existing keychain item without a prompt per Python build? Both
  keychains are built and tested (6.1, 6.2); the owner tries it on the Mac (🖐 6.3); the default follows (6.4,
  **Blocked:** OQ-2).
- **OQ-6** (ARCHITECTURE §12): the trailing line break `gh secret set` trims; and, not yet a numbered question,
  whether `gh variable set` trims it too. Both are 03's; 01 sends values unchanged.
- The source of `gh`'s `HTTP 404` text for an unknown environment (Vendor facts): recorded with a permalink by task
  1.2, or marked UNVERIFIED there; the behaviour is the key tool's either way.
