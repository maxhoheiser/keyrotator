# Design

## Context

See proposal.md, Why. The state this change builds on:

- **01, 02 and 04 on `main`** (08 depends on 02 and 04, MAX-6 and MAX-8 block MAX-13): the model, with every built-in
  taking what it calls out through as a field without a default (01's core/model, "A built-in is made with what it
  calls out through"); the steps (`rotate`, `check`,
  `push`, `verify`, `prune`, `list`) and the helpers hausmeister's reset calls (`confirmed`, `next_name`,
  `write_variable`, `url_with_password`, `read_held`, `patient_probe`, `in_files`, `in_stores`, `behind`, `stores_of`,
  `push`, the ledger), all in `steps.py`, `files.py` and `ledger.py`; `steps.rotate` routing a `MadeHere` key to
  `remake` by its type, since a provider never imports `steps` (01's design, Decisions 1 and 12); the provider protocol
  in Infisical's names (ARCHITECTURE §6); the `Runner` (`Runner(environment, extra_paths)`, both fields required; a
  process, values on stdin, `quiet`, a per-call `cwd`, the `PATH` check) and `safety.ask` with its `opener` (01's
  design, Decision 3); `KeychainConnection` and the terminal guard; the table's registry (02's design, Decision 5):
  one entry model per type, a member of its section's discriminated union, built by one `case` of
  `provider_of(entry, key, context)`, `try_of` or `connection_of`, a `match` ending in `assert_never`, with
  `table.py` importing the connector modules at its top; the build's `Context` holding the runner, `seams.ask`, the
  connections and `seams.clock` (02's design, Decision 6: `Seams` has four required fields, `runner`, `ask`,
  `keychain` and `clock`, the clock 02's `safety.Clock` of `now()` and `sleep(seconds)`); and `Config.environment`
  (ARCHITECTURE §4). `lint` reads the parsed table and builds no entry.
- **00 on `main`** (MAX-18 blocks MAX-13): the hooks run ruff and mypy from `uv.lock` in the project's environment with
  no `additional_dependencies`; ruff selects 00's twenty families, every exception a per-file ignore or a coded `noqa`
  with its reason; mypy is strict; CI's `Unit Tests` holds `keyrotator/` to a coverage floor of 90 % (00's design,
  Decisions 2, 4, 5, 6 and 8).
- **hausmeister's `scripts/rotate_keys.py`** (read, never run), the source of the port: `NeonProjectKey` (L295-L329),
  `GeminiKey` (L332-L385), `NeonStorageKey` (L388-L454) with `s3_client` (L270-L281), `NeonRolePassword`
  (L457-L536) with `reset` (L1799-L1928), `password_line` and `password_in_url` (L1711-L1726), `postgres_parameters`,
  `postgres_reason`, `connected`, `try_postgres`, `try_postgres_url` (L1121-L1178), the Logfire management key, list
  and `LogfireKey` (L654-L787), and the tries `try_gemini` (L1246), `logfire_host`, `logfire_project`,
  `try_logfire`, `try_logfire_query` (L1341-L1375) and `try_neon` (L1408). It imports `boto3`, `botocore` and
  `psycopg` at its top; `neon` and `gcloud` are CLIs it runs.
- **Its tests** (`tests/unit/repo/test_rotate_keys.py`): `TestTheStorageKeys` (15), `TestADatabasePassword` (42),
  `TestTheTableOfDatabasePasswords` (6), `TestTheLogfireKeys` (22), and in `TestWhatAProbeIsBuiltFrom` and
  `TestTheProbes` the Postgres helpers (7), Logfire's region and tries (5), Neon's try (1) and Gemini's try (1): 99.
- **04's ledger API** (04's design, Decision 1), on `main` before this change starts: `files_version(key)` (01's
  `current`, renamed), `note(key, record, stage)` with a required stage, `promote`, `drop`, `forget`, `saw`; a renewal
  enters as `pending` and `verify` (or `prune`, where it proves the stores) promotes it; `rotate` runs its file checks
  and its pending check before it hands a key on (04's Decisions 4 and 12), and names a way out per provider from
  Decision 4's table. 04 also adds `model.Unanswered`, a `str` that says a try could not be made, which `rotate` reads
  before it drops a pending version of a listed key (04's Decision 6), and makes `revoke_credentials` answer
  `float | None`, the seconds a revocation takes to reach every request (04's Decision 11). 04's plan still names "08's
  `rotate_credentials`" (its design, Decisions 1, 2 and 4; its proposal; its task on the role password): 08 offers
  none (Decision 7), and those lines mean `steps.reset`.
- **VENDOR-FACTS has no Neon, Logfire or Google section.** Every shape below is what hausmeister's code relies on
  today; tasks 1.1, 5.1 and 8.1 record each with its official source before any task uses it.

## Goals / Non-Goals

**Goals:**
- The five providers and four tries in keyrotator, with hausmeister's behaviour and tests, and nothing named after it.
- A table that names a Neon type loads, lints and lists under `uvx` with the core's four dependencies; only a step
  that proves a storage pair or a role password needs `[neon]`.
- No value on a command line or in output, as in hausmeister: the reset's throwaway goes on stdin, a CLI failure that
  may quote it is withheld.

**Non-Goals:**
- hausmeister's tries of other services (`try_bucket`, `try_microsoft`, `try_leikom`, …): its adoption names them as
  `python` references (ARCHITECTURE §5.4) or later changes add them.
- A branch's owner role and other roles no application signs in as: a person resets them (hausmeister's own rule).
- Logfire's write and read tokens of a project's settings: Logfire's API gives them no name, so they are in no list
  (hausmeister's `LogfireKey` docstring); the provider makes API keys instead.

## Decisions

### 1. The extras (ARCHITECTURE D4, §3, §9)

```toml
[project.optional-dependencies]
neon = ["boto3>=1.36", "psycopg[binary]>=3.2,<4"]
logfire = []
gemini = []
```

`[neon]` is what the two library calls of Decision 3 import: `boto3` for the pair's listing, `psycopg` for the
password's sign-in, with the binary build so that `uvx` needs no libpq on the machine. `[logfire]` and `[gemini]` are
declared as D4 names them and install nothing: the Logfire provider is HTTPS through `safety.ask`, the Gemini provider
runs `gcloud`. Each extra lands with its vendor's pull request (Decision 15). *Rejected:* leaving out the two empty
extras: D4 is the owner's decision and its install line names them; dropping them is one line of `pyproject.toml` and
the README. A consumer runs `uvx --from 'keyrotator[neon] @ git+https://github.com/maxhoheiser/keyrotator@vX.Y.Z'
keyrotator …`, a PEP 508 requirement with extras that `uvx --from` takes (verified: context7 `/astral-sh/uv`,
docs/guides/tools.md).

The dev group gains `keyrotator[neon]`, a dependency group's reference to the project's own extra, which uv keeps as an
edge of the group (verified: context7 `/astral-sh/uv`, `crates/uv-lock/src/lock/mod.rs`), so CI's
`uv sync --frozen --group dev` installs both packages for the unit tests and `make lint`'s mypy without a change to
`ci.yml`, and the type stubs of boto3 for S3, `types-boto3[s3]` (boto3 ships none; mypy is strict with
`disallow_any_explicit`). `types-boto3` is the current name of the stubs mypy_boto3_builder publishes, `boto3-stubs`
its legacy one, and the extra `s3` adds the S3 client's types (verified: context7 `/youtype/mypy_boto3_builder`,
`mypy_boto3_builder/package_data.py` and `generators/base_generator.py`); task 2.1 checks the name and version on PyPI
when it adds them. `psycopg` ships its own types.

**The pre-commit mypy hook.** Since 00 it runs `uv run --frozen mypy` in the project's environment, which `uv run`
syncs with the dev group, and no hook declares `additional_dependencies` (00's design, Decision 6); `[tool.mypy]` has
no `ignore_missing_imports`. So the dev group's `keyrotator[neon]` and `types-boto3[s3]` reach the hook as they reach
`make lint`, at the versions `uv.lock` holds, with no edit of `.pre-commit-config.yaml`; task 2.2 runs `uv run
pre-commit run mypy --all-files` once the submodule exists. *Rejected:* `ignore_missing_imports` for the three: the
submodule's calls would go unchecked, which is where a wrong keyword of `boto3.client` or `psycopg.connect` would hide.

### 2. Without the extra: the library calls live in a submodule loaded on use (ARCHITECTURE §3, §5.3; 02's design, Decision 5; a decision-log entry)

`keyrotator/providers/neon.py` holds the three providers, `Listing`, the protocol `NeonLibraries` and
`load_libraries`, and imports neither `boto3`, `botocore` nor `psycopg`. The two library calls and what they need
(`sign_in`, `url_parameters`, `postgres_reason`, `s3_client`, `list_buckets`) live in
`keyrotator/providers/neon_libraries.py`, which imports both packages at its top. `load_libraries(kind)` imports that
submodule with `importlib.import_module` (no import statement in a function, so ruff's `PLC0415` holds) and turns a
`ModuleNotFoundError` of `boto3`, `botocore` or `psycopg` into one `Failure`: "`<kind>` needs the extra
keyrotator[neon]: run keyrotator with `uvx --from 'keyrotator[neon] @ git+…'`, or add `keyrotator[neon]` to the dev
group". It holds neither the module's message nor a cause.

So 02's registry builds every Neon entry where the extra is missing. `table.py` imports `providers.neon` at its top,
as it imports every connector module (02's design, Decision 5), and the `case`s of `neon-storage-key` and
`neon-role-password` in `provider_of` hand the provider `load_libraries` itself as its `libraries`, a function no build
calls. The provider calls `self.libraries("<its type>")` at the start of every operation that needs the libraries,
before it makes, writes, records or revokes anything (a read-only listing that `rotate` of a listed key runs first,
`neon credentials list`, may come before it). The function is the same object in every build, so two Configs of one
table compare equal where 02's loader test compares them; a `functools.partial` per type would compare by identity and
never be equal. Which operations call it, and what runs without the extra:

| Needs `[neon]` | Runs without it |
|---|---|
| `check_active_credentials` of `neon-storage-key` and `neon-role-password`, so every step that proves such a key: `check` (`check envs`, `check <place>`), `rotate`, `push`, `prune` of a pair before it revokes, and `cycle` through them | loading the table, `lint`, `targets`, `envs`, `validate`, `update`, `align`, `list` and `verify` of every Neon key; `prune` of a role password (it forgets ledger records); every step of `neon-project-key` and the `neon` try |
| `issue_credentials` of `neon-storage-key`, before `neon credentials create`: the listing that follows the make needs them | |
| `steps.reset` of a role password, before it reads a file or asks (Decision 7) | `rotate` of a role password whose files hold a pending version, which never reaches `reset` (Decision 7) |

A step that meets the failure fails that key with the line, as it fails a key for any `Failure`; nothing else of the
key was made, written, recorded or revoked. *Rejected:* a stand-in provider when the import fails: a second object per
type that has to answer every operation, and a table could still not tell which steps run. *Rejected:* failing every
command at load: a repository's CI could no longer run `keyrotator lint` under `uvx`. *Rejected:* a module per Neon
type: hausmeister uses the three together, and only the submodule needs the packages. *Rejected:* what 02's design,
Decision 5, still says of this change, that "08's extras load their modules inside their own case through
`importlib.import_module` … and fail with one line naming the extra": that is a failure at build, so a table naming a
storage pair would not load without the extra. This decision supersedes that sentence; 02 drops it when it is next
revised.

A test makes the extra unimportable with `monkeypatch.setitem(sys.modules, "psycopg", None)` (and `boto3`,
`botocore`) and removes `keyrotator.providers.neon_libraries` from `sys.modules` with `monkeypatch.delitem(…,
raising=False)`, so `load_libraries` imports it afresh and meets the missing package even after another test loaded it;
`monkeypatch` restores both. That is the interpreter's import table, no function of the package or of a library.

Those tests prove the paths that call `libraries()` and the ones that do not, but not that no module imports a
library at its top: `cli`, `table`, `steps` and `lint` are already in `sys.modules` when the test runs, loaded by the
test module's own imports, so an `import psycopg` added to `table.py` would never run again under the patch. The
static half is `test_no_module_but_the_submodule_imports_a_neon_library`: it reads every module under `keyrotator/`
with `ast`, `providers/neon_libraries.py` alone left out, and finds any `import` or `from … import` of `boto3`,
`botocore`, `psycopg` (or a module under them) or `neon_libraries`, and any `importlib.import_module` or `__import__`
of such a name, but the one call in `load_libraries` of `providers/neon.py`. A relative `from` is resolved against the
package of the module it is in (`ImportFrom.level`), so `from .neon_libraries import sign_in` and
`from . import neon_libraries` in `providers/neon.py` are found as `keyrotator.providers.neon_libraries`; names are
compared by their dotted parts, so `keyrotator.providers.neon`, which `table.py` and `steps.py` import, is not taken
for the submodule. It walks the package as it is when it runs, so a module a later task adds is held too, and its
finder runs over six planted sources (`import psycopg`, `from botocore.exceptions import ClientError`,
`from keyrotator.providers import neon_libraries`, `importlib.import_module("keyrotator.providers.neon_libraries")`
in a function of another name, and, planted as `keyrotator/providers/neon.py`, `from .neon_libraries import sign_in`
and `from . import neon_libraries`) and finds each, and over a seventh, `from keyrotator.providers.neon import
load_libraries`, and finds nothing, so the check is shown to fail where it must and only there. *Rejected:* running
the tests of the extra in a fresh interpreter (`sys.executable -I`):
it proves one command per process at the cost of a subprocess per test, and still none of the commands no test runs.

### 3. The seams of the Neon providers and the wait (TESTING §1; ARCHITECTURE §4; a decision-log entry)

01 made every seam a field without a default, so a built-in made without one fails when it is made (01's core/model);
02's `Seams` holds its clock the same way. The Neon providers take theirs that way. The runner, `ask` and the clock are 02's
(`Context`, from `Seams`); `libraries` is the one seam no `Seams` field holds, handed by the registry's `case` as
Decision 2 says:

```python
# keyrotator/providers/neon.py
@dataclass(frozen=True)
class Listing:
    outcome: Literal["listed", "refused", "failed", "silent"]
    word: str = ""  # "refused", "failed": the S3 error code; "silent": the class name of the library's error

class NeonLibraries(Protocol):
    def sign_in(self, parameters: Mapping[str, str]) -> str: ...
    def url_parameters(self, url: str, sslmode: str, channel_binding: str) -> dict[str, str]: ...
    def list_buckets(self, ident: str, secret: str, region: str, endpoint: str) -> Listing: ...

def load_libraries(kind: str) -> NeonLibraries: ...

NeonProjectKey(project, never, run, ask)
NeonStorageKey(project, branch, endpoint, region, write, foreign, run, libraries)
NeonRolePassword(project, branch, role, first, elsewhere, run, libraries, clock)
#   run: safety.Runner; ask: safety.ask's signature; libraries: Callable[[str], NeonLibraries], called with the
#   provider's type; clock: safety.Clock, 02's Seams.clock. None of the four has a default.
```

The calls of `neon_libraries.py`:

- `sign_in(parameters) -> str`: `psycopg.connect(connect_timeout=15, **parameters)` and
  `select current_user, current_database()`; it answers "the database takes the role and answers a query" and
  **raises** `Failure("the database refuses: <reason>")` for any `psycopg.Error`, the reason `postgres_reason`'s line
  with every value of the parameters struck out, without cause or context (hausmeister `connected`, L1159-L1165;
  keyword parameters of `psycopg.connect` verified with context7 `/psycopg/psycopg`, `connection.py`). Where the
  error's text holds no `FATAL:` line, no server answered (`nothing_answered(error)`, `postgres_reason`'s own rule:
  libpq reports a refusal of any address as `FATAL:`), and the `Failure`'s one argument is 04's
  `Unanswered("the database refuses: <reason>")`, the same words (Decision 17).
- `url_parameters(url, sslmode, channel_binding) -> dict[str, str]`: the scheme `postgres(ql)(+<driver>)://` made
  `postgresql://`, read with `psycopg.conninfo.conninfo_to_dict`, `sslmode` and `channel_binding` set where the URL
  names none; **raises** `Failure("it is no connection URL libpq reads")` for a value libpq does not read
  (hausmeister `postgres_parameters`).
- `list_buckets(ident, secret, region, endpoint) -> Listing`: `s3_client(…).list_buckets()`; it **returns** and
  never raises for the library's errors, which `listing_of(error)` reads: `Listing("listed")`; a `ClientError` whose
  `response["ResponseMetadata"]["HTTPStatusCode"]` is 500 or above → `Listing("failed", <Error.Code>)`; any other
  `ClientError` → `Listing("refused", <Error.Code>)`; `BotoCoreError` → `Listing("silent", <its class name>)`. The
  caller tells the four apart by `outcome` (`ClientError.response`'s `Error` and `ResponseMetadata.HTTPStatusCode`
  verified with context7 `/boto/botocore`, `docs/source/client_upgrades.rst` and `botocore/stub.py`).
- `s3_client(ident, secret, region, endpoint)`: `boto3.client("s3", aws_access_key_id=ident,
  aws_secret_access_key=secret, region_name=region, endpoint_url=endpoint, config=Config(connect_timeout=10,
  read_timeout=20, retries={"total_max_attempts": 1}, s3={"addressing_style": "path"}))`. hausmeister passes
  `retries={"max_attempts": 1}` and calls it one attempt; botocore reads `max_attempts` as retries after the first,
  so that is two. keyrotator sends one, as hausmeister meant (botocore `Config`'s `retries`, `total_max_attempts`,
  `s3.addressing_style` and timeouts, and `client.meta.region_name`, `.endpoint_url` and `.config`, verified with
  context7 `/boto/botocore`, `docs/source/reference/config.rst` and `botocore/client.py`).

**The wait.** hausmeister's reset waits for the branch with the key tool's `patient_probe`, up to `PROBE_SECONDS = 180`
in steps of `PROBE_PAUSE = 10`, and its tests set `PROBE_SECONDS` to 0, a patch TESTING §1 forbids. This change adds a
required parameter to 01's `patient_probe(provider, held, clock)`, which pauses with `clock.sleep(PROBE_PAUSE)` and
counts its pauses as before. `steps.reset` passes the provider's `clock`, the table's one clock (02's `Seams.clock`,
02's `safety.Clock`). 01's `rotate` passes `safety.SystemClock()`, whose `sleep` is the `time.sleep` 01's
`patient_probe` called itself: the same call one frame up, no new real call, and no test of 01's `rotate` pauses,
since its probes pass at once (01's design). **That is a real seam made outside `cli.console`**, where 02's Decision 6
names every real seam once and 07's design rejects a `SystemClock()` made anywhere else. The deviation is named, with
its reason, in the decision-log entry of task 4.1: 01's `steps` already made this real call, and moving it into the
`Config` or `Seams` would make 01's own wait fakeable, which is not this change's. The fake clock of 02's
`tests/unit/keytable.py` records each pause and returns at once. It serves
`test_a_new_password_the_branch_has_not_applied_goes_to_no_store_and_stays_known`,
`test_lines_that_do_not_sign_in_as_they_are_say_so_in_the_question_and_after_the_reset` and
`test_the_branch_is_waited_for_three_minutes_in_steps_of_ten_seconds`, which asserts 18 pauses of 10 seconds and, on a
key whose password line signs in and whose URL line is refused, 19 sign-ins with the new password on each line, as
the fake libraries record them: hausmeister's probe stops at the first line refused, so a refused password line would
leave the URL line untried.
*Rejected:* a `sleep` seam of its own (the round-1 plan): a second seam for time beside 02's clock. *Rejected:* `rotate`
reading the table's clock: the `Config` holds no seam (01's Decision 3), and making 01's own wait fakeable is not this
change's. *Rejected:* a loop of its own in `reset` (two copies of the wait).

**Where the registry hands `libraries`** (TESTING §1; the decision-log entry): 02 names every real seam once, in
`cli.console`, through `Seams`; `libraries` is real inside the registry, as `load_libraries`, so no test through
`cli.main` or `table.build` can fake a sign-in or a listing. That is what the tests of the extra (3.5) want: they meet
the real `load_libraries`. Every other test of `neon-storage-key` and `neon-role-password` builds its provider directly
with the fake libraries and the fake clock, and puts it in a Config made for the case (01's way, `dataclasses.replace`
of a Config's `keys`). *Rejected:* a fifth `Seams` field for one extra: every test of 02 to 07 would build it for a
seam only two of 08's types read.

**What the fakes cannot prove** is proven by the real calls, which reach no service: `sign_in` by parts and by URL at a
closed port of `127.0.0.1` (`test_a_database_that_refuses_is_a_failure_without_the_password`, hausmeister's
`closed_port`), `list_buckets` there (`test_a_listing_at_a_closed_port_did_not_answer`: `silent`, neither the id nor
the secret in the word), and the client's configuration read from `s3_client(…).meta` without a request
(`test_the_object_store_client_is_built_as_the_application_builds_it`: `region_name`, `endpoint_url`,
`config.s3["addressing_style"]`, `config.retries["total_max_attempts"]`, `config.connect_timeout`,
`config.read_timeout`). That botocore signs with the id and never sends the secret is SigV4's; the tests check what
keyrotator hands it. *Rejected:* hausmeister's loopback S3 server answering XML: possible for S3, impossible for
Postgres, and a second style of fake beside TESTING §1's. *Rejected:* patching `psycopg`, `boto3` or a function of the
package: TESTING §1 and AGENTS.md forbid it.

### 4. `neon-project-key` (ARCHITECTURE §6; hausmeister `NeonProjectKey`)

| keyrotator | Call |
|---|---|
| `scope` | `Neon, project <project>` |
| `issue_credentials(name)` | `neon api-keys create --name <name> --project-id <project> -o json` → `key` |
| `list_credentials()` | `neon api-keys list --org-id <org> -o json`, rows whose `project_id` is the project: `id`, `name`, `created_at`, `last_used_at`; `<org>` from `neon projects get <project> -o json` → `org_id`, once per run (a memo of the provider) |
| `revoke_credentials(issued)` | `neon api-keys revoke <id> --org-id <org>` |
| `check_active_credentials(held)` | `GET https://console.neon.tech/api/v2/projects/<project>` → `200`, and for each of `never` → `404` |

`never` generalises hausmeister's hard-coded production project: a table names the projects a key must not reach. An
answer without `key` fails "Neon made a key and its answer does not hold it; REVOKE IT AT NEON, where it is named
<name>", where hausmeister answered an empty key: the key exists at Neon and nobody holds it. It needs no extra. A read
that got no answer or 500 and above is `Unanswered`, and the revoke answers `None` (Decision 17).

### 5. `neon-storage-key` (hausmeister `NeonStorageKey`)

`issue_credentials` loads the libraries (Decision 2), then runs `neon credentials create --name <name> --scope
storage:read [--scope storage:write] -o json --project-id <project> --branch <branch>` and holds
`s3_secret_access_key` with `token_id` as the public half; an answer without either fails naming the pair to revoke at
Neon, as Decision 4. `list_credentials` runs `neon credentials list -o json …` and keeps rows without `revoked_at`
(all with `deleted`), each an `IssuedKey` with `short = token_id_short` and `grants = scopes`; `revoke_credentials`
runs `neon credentials revoke <token_id> …`; `check_active_credentials` asks `list_buckets` at `endpoint`, then at each
`foreign` endpoint, with the table's `region` (hausmeister's constant `eu-central-1`). A listing `silent` or `failed`
makes the problem `Unanswered`, unless another listing refutes the pair (Decision 17). The listing's naming of a pair
whose grants differ from the table's is 01's `list`, fed by `grants`.

The access key id goes on `revoke`'s command line: it is the public half, which every signed S3 request carries
in clear in its `Authorization` header (`Credential=<id>/…`), so a process list learns nothing a request does not show.
Its `nak_live_` shape is one of `KEY_SHAPES`, so a failure line masks it, and `list` shows the short id because shared
output names no id of that shape.

### 6. `neon-role-password`: the provider's part (hausmeister `NeonRolePassword`)

| keyrotator | Call |
|---|---|
| `scope` | `Neon, project <project>, branch <branch>, role <role>` |
| `issue_credentials(name)` | `neon roles reset-password <role> --project-id <project> --branch <branch> --no-wait -o json` → `password` (an empty key where the answer has none, which `reset` names) |
| `set_throwaway()` | `neon psql <branch> --project-id <project> --role-name <first.role> --database-name <first.database> -- -v ON_ERROR_STOP=1 -q -f -`, the statement `ALTER ROLE <role> PASSWORD '<secrets.token_urlsafe(32)>';` on stdin, `quiet` |
| `list_credentials()` | none; `listed = False`, so the steps read the ledger |
| `revoke_credentials(issued)` | runs nothing and answers `None`: the password that replaced it ended it, and a key already gone counts as ended (ARCHITECTURE §6) |
| `check_active_credentials(held)` | loads the libraries, then signs in with the password as its file's user (`host`, `database`, `user` and the `also` lines `port`, `sslmode`, `channel_binding`) and with each URL as written, `sslmode=require` where the file names none; a refused sign-in's problem is its `Failure`'s argument as it is, so a sign-in no server answered stays `Unanswered` (Decision 17) |

hausmeister's `revoke` raised "<name> is ended already: the password that replaced it ended it". No step calls it:
`prune` of a provider with `listed = False` ends the earlier version through 01's `end_by_hand` and the ledger, never
through `revoke_credentials` (04's Decision 2). Following §6, the call answers that the key is ended, and the ported
`test_neon_lists_no_password_and_ends_none_on_request` asserts that the revoke runs no command and does not fail, in
place of the raise (Decision 14). *Rejected:* keeping the raise: §6's contract is one for every provider, and a caller
that revokes what a listing or a person named would stop on a key that is ended.

`first` and `elsewhere` replace hausmeister's owner role, its database per project and its free text. `--no-wait`
keeps hausmeister's reason: a reset that waited for the branch and failed would answer no password after Neon had ended
the earlier one. The throwaway's text is `token_urlsafe`'s alphabet, so no quote ends its literal, and the role is an
identifier the table checked (Decision 8), so nothing else enters the statement.

### 7. The role password's renewal lives in `steps.py` (ARCHITECTURE §6; 01's design, Decisions 1 and 12; a decision-log entry)

hausmeister's `reset` calls `confirmed`, `next_name`, `write_variable`, `url_with_password`, `read_held`, `in_files`,
`in_stores`, `behind`, `stores_of`, `push`, `patient_probe` and the ledger, all of `steps`, and a provider never imports
`steps`. So the renewal is `steps.reset(config, key, provider, force) -> bool`, hausmeister's `reset` on 01's helpers,
and `steps.rotate` routes a key whose provider is a `NeonRolePassword` to it, after the same loop over the target files,
as it routes a `MadeHere` key to `remake`. `NeonRolePassword` offers no `rotate_credentials`, as `MadeHere` offers
none; `steps` imports `providers.neon`, which imports neither library (Decision 2). `reset` calls
`provider.libraries("neon-role-password")` first, before it reads a file or asks.

**The route comes after 04's checks.** `steps.rotate` runs 04's file checks and its pending check (04's design,
Decisions 4 and 12) on a role password before it routes the key to `reset`, as it does before `remake`, a provider's
`rotate_credentials` or `issue_credentials`: a missing target file, a line beside the key that waits, then the pending
version. So `reset` never sees a key whose files hold a pending version, the usual state after every reset until
`verify` and after 04's migration. For such a key `rotate` asks nothing, runs no `neon` command, loads no library and
signs in nowhere: without `--force` it passes naming the version, since when it is in the files, `push <key>` and
`verify <key>`; with `--force` it fails naming `push <key>` and `verify <key>`. That is 04's row "none: `push` and
`verify` are the way out" (its Decision 4 table), the row of a key its provider renews in place: the reset has ended
the earlier password at Neon, so the pending one is the only one that signs in. 04's Decision 6 try does not apply:
`NeonRolePassword` has `listed = False`, and 04 tries only a pending version of a key whose provider lists its keys.
Where the files hold another key than the pending version, 04's Decision 12 gives the version up first and says the
files may hold a key its service no longer accepts, then `rotate` goes on to `reset` as for a key without one. 04 keys
both rules to a provider that renews in place and proves them with 01's `Own`, which has `rotate_credentials`;
`NeonRolePassword` has none, so task 3.4 makes it count wherever 04 tells such a provider apart (the row and Decision
12's sentence), and `test_a_pending_password_is_not_reset_again_with_or_without_force` pins it (connectors/neon, "A
pending role password is not reset again"). *Rejected:* the route before 04's checks, as one more early branch of
`rotate`: a second `rotate --force` would reset again and end at once the pending password the stores may already
hold.

`reset` keeps hausmeister's order: the age and ledger check (`--force` for a password the ledger does not know, none
asked under the maximum age), every line read and signed in before anything ends, the question asked whatever the flag,
the reset, the throwaway where the reset's failure holds Neon's text for a role without a password (the key names
`first`; without it `reset` fails naming the role and `first`), every line written (the password alone inside a URL),
the record in the ledger, `patient_probe` with the provider's `clock`, then 01's `push` of the key with `overwrite` and
`in_stores`. 08 depends on 04, so `reset` uses 04's ledger API alone: it reads `files_version(key)` for its age check
and notes the new password with `note(key, record, "pending")`, as `rotate` notes a new key; `verify` promotes it once
every store holds it, and `rotate` hands `reset` no key with a pending version (04's design, Decisions 1, 2 and 4).
The ported tests that read the ledger after a reset read `files_version`, as 04 adapts 01's. *Rejected:*
`providers/neon.py` importing `steps`, with a check that `steps` never imports it: a cycle that only a local import
breaks, which `PLC0415` refuses, against 01's Decision 1.

### 8. What a role password's entry holds (ARCHITECTURE §5.2, §5.3; 02's design, Decisions 2 and 4)

hausmeister builds a role password's targets with `password_line` and `password_in_url`, which have no TOML form; the
probe reads fixed roles from them. The table states both shapes, checked in 02's second pass, so a wrong one fails at
load and not at `check`:

| Line | `needs` | `beside` | `also` | `user` | `copied` |
|---|---|---|---|---|---|
| password | exactly `host`, `database`, `user` | `{ <the variable of user> = <role> }` | `port`, `sslmode`, `channel_binding` at most | none | `false`, written out |
| URL | none | none | `sslmode`, `channel_binding` at most | the key's `role` | `false`, written out |

**`copied = false` is required in both shapes** (the owner's decision, 2026-12-19). 02's target takes `copied` with
the default `true` (02's design, Decision 4), and a store's copies (a review app of a Scalingo application, 06) get
every line that is copied. hausmeister's `password_line` and `password_in_url` set `copied=False`, and the ported
`test_a_review_app_is_sent_no_password_of_its_parent_and_is_counted_by_no_step` depends on it: a review app gets no
password of its parent's role. A ported table that left the field out would send the role's password to every copy.
So the second pass fails a role password's target whose `copied` is not `false`, at `targets.<n>.copied`.
*Rejected:* `false` as this type's default: the same target model would read a missing field two ways by the key's
type, and a table read without the type in mind would mislead. *Rejected:* 02's default standing: the leak above.

`role` and `first.role` match `[a-z_][a-z0-9_]{0,62}`, a lowercase unquoted Postgres identifier (63 bytes at most), so
the throwaway statement names the role unquoted and nothing else, and the same text is the role in `reset-password`, a
URL's user and `beside`, since Postgres folds an unquoted name to lowercase. *Rejected:* quoting the role as an
identifier in the statement: safe for SQL, but then the CLI argument, the URL's user and `beside` would compare a name
that differs from the one the database keeps.

The fields of every entry this change adds, `required`, a default, or optional:

| Entry | Field | |
|---|---|---|
| provider `neon-project-key` | `project` | required |
| | `never` | default `[]` |
| provider `neon-storage-key` | `project`, `branch`, `region` | required |
| | `endpoint` | required, an `https` URL |
| | `write` | default `true` |
| | `foreign` | default `[]`, `https` URLs |
| provider `neon-role-password` | `project`, `branch`, `role` | required; `role` an identifier |
| | `first` | optional; where given, `{ role, database }`, both required, `role` an identifier |
| | `elsewhere` | default `""` |
| try `neon` | `role` (default `key`), `cost` (default `""`); reads the role `project` from its key's `needs` or its probe's `uses` | |
| connection `logfire` | `keychain = { service, account }` | required |
| | `region` | default `"eu"`, the one value (Q2) |
| provider `logfire` | `connection` (a `logfire` connection of the table), `project`, `project_id` (a UUID), `grants` (`send`, `query`; at least one, none twice) | required |
| tries `logfire`, `logfire-query` | `role` (default `token`), `cost` (default `""`) | |
| provider `gemini` | `project` | required |
| | `allowed_addresses` | default `[]` |
| try `gemini` | `role` (default `key`), `cost` (default `""`) | |

### 9. `logfire` and its connection (hausmeister `LogfireKey`)

The `logfire` connection is 01's `KeychainConnection` made by `providers.logfire.logfire_connection(service, account,
keychain)`, its `made_by` naming what a person makes (an API key of the organisation with
`organization:create_api_key`, `organization:read_api_key`, `organization:write_api_key`, and `project:write_otlp` and
`project:read_otlp` to pass on) and `security add-generic-password -U -s <service> -a <account> -w`; `region = "eu"`
gives `https://api-eu.pydantic.dev/api/v1`, the one management host the code uses (Q2). `LogfireKey(project,
project_id, grants, connection, ask)`, `ask` without a default.

`issue_credentials` sends `POST /api-keys/` with `name`, the scopes of `grants` (`send` → `project:write_otlp`,
`query` → `project:read_otlp`) and `project_id`; it takes `token` from the `201`. Where `api_key.project_id` or
`api_key.scopes` differ, it revokes the key again (`DELETE /api-keys/<id>/`) and fails "… it is revoked again" on
`204`, else "… REVOKE IT AT LOGFIRE, where it is named <name>", as for an answer without the key. That revoke takes
`204` alone and names every other answer, a `404` included, for a person: its id comes from the answer that already
differed from what was asked, so a `404` there proves no key gone, and a key of another project left alive is the
worse error. `list_credentials` reads `GET /api-keys/` with a limit of 1 MiB: `rows` a list (empty included) is the
list; a `401` or `403` is the refused management key; another status or `rows` of none fails "Logfire, asked for its
API keys, did not answer with a list this module reads". It keeps rows of `project_id` that are not `active: false`
(all with `deleted`), grants in the table's words. `check_active_credentials` is `/v1/info` for `send` (its
`project_name` must be `project`) and `/v2/query` for `query`, at the host of the token's region
(`pylf_v<n>_<region>_`; none → `us`; other than `eu`, `us` → refused before sending). A `401` or `403` of the
management API names what to make and where to store it. `revoke_credentials` sends `DELETE /api-keys/<id>/`: `204`
ends the key, `404` counts as ended, since a key already gone is ended (ARCHITECTURE §6; hausmeister failed on it),
and any other status fails naming the key's name and the status. `prune` revokes only what `list_credentials()` lists
without `deleted` (01's `prune`, the key tool's `own`), so the `404` is a key ended between the listing and the
revoke; either answers `None`. `/v1/info` or `/v2/query` without an answer or with 500 and above makes the problem
`Unanswered` (Decision 17). ARCHITECTURE §3 calls the key a "write token"; task 7.1 corrects it, a decision-log entry.

The CLIs' revokes (`neon api-keys revoke`, `neon credentials revoke`, `gcloud services api-keys delete`) keep the CLI's
failure line for an id already ended: what each answers for one is not recorded, a CLI's message is withheld where it
may quote a value, and reading "already gone" into a failure would be a guess. The window is the same few seconds
between the listing and the revoke, and the next `prune` no longer lists the key.

### 10. `safety.ask` reads a JSON list within a limit (ARCHITECTURE §3 `safety.py`; AGENTS.md, one path to each provider)

Logfire answers its keys as one JSON list, up to 1 MiB (hausmeister reads it with a request of its own,
`logfire_rows`). `ask` gains a keyword `limit` (64 KiB, the key tool's `BODY_LIMIT`, by default), and `Answer` gains
`rows: tuple[Mapping[str, object], ...] | None = None`, last of its fields, so `Answer(None)` (01's `ask` for no
answer), `Answer(status, body)` (the fakes of 02 to 07) and a repository's own try that builds one (01's Decision 17
exports `Answer`) build as before. `ask` reads `limit + 1` bytes; a body longer than `limit` gives
`rows = None` and an empty `body`. A body read whole that is one JSON array gives the objects among its items as
`rows`, whatever the status, and leaves every other item out, as hausmeister's `logfire_rows` keeps only the
dictionaries of its list; an empty array gives `()`; any other body gives `rows = None` and `body` as 01 reads it.
01's requirement "A refusal is an answer" holds unchanged: `body` stays the JSON object alone, and a refusal that is a
list carries it as `rows` beside an empty body. The new requirement is an ADDED one of `core/safety`; 01's tests of
`ask` pass unchanged.
*Rejected:* Logfire's own urllib request: a second path to a provider, where the rule that a value never reaches a log
or a redirect would have to be kept twice. *Rejected:* `rows` as an empty tuple for no list: `[]` (a project without
keys, `test_rotate_makes_the_first_key_writes_it_and_records_it`) and an object would read alike.

### 11. `gemini` (hausmeister `GeminiKey`)

| keyrotator | Call |
|---|---|
| `scope` | `Google, project <project>` |
| `issue_credentials(name)` | `gcloud services api-keys create --project=<project> --key-id=<name> --display-name=<name> --api-target=service=generativelanguage.googleapis.com [--allowed-ips=<a,b>]`, then `gcloud services api-keys get-key-string <name> --project=<project> --location=global --format=json` → `keyString` |
| `list_credentials(deleted)` | `gcloud services api-keys list --project=<project> --format=json [--show-deleted]`: last part of `name`, `displayName`, `createTime` |
| `revoke_credentials(issued)` | `gcloud services api-keys delete <id> --project=<project> --location=global` (Google keeps a deleted key 30 days; `undelete` brings it back) |
| `check_active_credentials(held)` | `GET https://generativelanguage.googleapis.com/v1beta/models?pageSize=1`, `x-goog-api-key`: `200` without `allowed_addresses`; with them, `403` whose reason is the address block (below) |

**A limited key is proven by Google's reason, not by its status** (the owner's answer, 2026-12-19). A `403` also
comes from a project whose Gemini API is not enabled, or a key whose API target leaves Gemini out; hausmeister proved
any `403`, so such a key would be proven, pushed, and the working one pruned. Google's error body names a reason
beside the status, which `ask` already reads into `Answer.body`. Task 8.1 records, with its official source, which
reason Google answers for a caller outside a key's allowed addresses and where its body carries it (VENDOR-FACTS §10);
where no official page states it, the entry is UNVERIFIED, Q1 names it, and 8.3 is **Blocked:** until 🖐 8.2 records
a sanitised `403` of such a key from a sandbox. The probe proves a limited key by that reason alone; a `403` of another
reason or of none is named with its status and the reason Google gave, and proves nothing. The `gemini` try fails
"as a key limited to other addresses does" on that reason alone, and names any other `403` with its reason.
*Rejected:* any `403` (hausmeister's rule): the key above. *Rejected:* a second call that lists the key's restrictions
with `gcloud`: it proves what the key says, not what Google does with a call from here.

`GeminiKey(project, allowed_addresses, run, ask)`. Where `get-key-string` fails or answers no `keyString` after the
create, `issue_credentials` fails "Google made <name> and its string could not be read; DELETE IT AT GOOGLE with
`gcloud services api-keys delete <name> --project=<project> --location=global`". `gcloud` runs through the
table's `Runner`, with the table's `[environment]` (02; `Config.environment`, ARCHITECTURE §4), where a repository
sets `CLOUDSDK_ACTIVE_CONFIG_NAME`; the shell's own value wins, as in the key tool's `environment()`. A missing `gcloud`
is the `Runner`'s line. The models without an answer or with 500 and above make the problem `Unanswered`, and the
revoke answers `None` (Decision 17).

### 12. The tries

`neon` (hausmeister `try_neon`: `GET …/projects/<project>`, the roles `key` and `project`), `gemini` (`try_gemini`,
the role `key`), `logfire` (`try_logfire` through `logfire_project`, the role `token`) and `logfire-query`
(`try_logfire_query`, the role `token`: `POST /v2/query` with `sql` `SELECT count(*) AS points FROM metrics` and
`min_timestamp` one minute ago, `Accept: text/csv`, the status alone read since the body is a table). Each is a try
object of 02's kind with an `ask` field without a default; each fails with an `Unanswered` for no answer and 500 and
above (Decision 17).

### 13. `core/table` takes ADDED requirements alone (02's design, Decision 5)

02 states its lists of provider, try and connection types as an open registry that each connector's requirement
extends: its requirements "The providers made by hand, made here and at OpenRouter", "A key made by hand is tried by
its try", "Connections and guardrails" and "A type is chosen among the registered types" (02's specs/core/table, as on
disk on 2026-12-19), as 05 to 07 rely on too. So this change adds requirements to `core/table` and modifies none,
and the archived capability holds no requirement that lists the types as closed.

### 14. The port of the tests (docs/TESTING.md §2)

| hausmeister | keyrotator | Tests |
|---|---|---|
| `TestTheStorageKeys` | `tests/unit/test_neon_storage_key.py` | 15 |
| `TestADatabasePassword` | `tests/unit/test_neon_role_password.py` | 41, and `test_the_owner_s_psql_opens_a_database_the_role_script_names_for_that_project` (it reads hausmeister's role script) replaced by `test_the_owner_s_psql_opens_the_database_the_table_names` |
| the Postgres helpers of `TestWhatAProbeIsBuiltFrom` (6) and `test_a_database_that_refuses_is_a_failure_without_the_password` | `tests/unit/test_neon_libraries.py` | 7 |
| `TestTheLogfireKeys` | `tests/unit/test_logfire.py` | 17 |
| Logfire's region (3) and tries (2) | `tests/unit/test_logfire.py` | 5 |
| `test_the_watch_s_neon_key_reads_the_project_of_its_file` | `tests/unit/test_neon_project_key.py` | 1 |
| `test_a_gemini_key_of_no_table_has_to_answer_from_this_machine` | `tests/unit/test_gemini.py` | 1 |

87 ported, 1 replaced, and 11 stay in hausmeister as tests of its own table: `TestTheTableOfDatabasePasswords` (6)
and, of `TestTheLogfireKeys`, `test_each_holder_has_a_key_of_its_own_for_one_project_and_one_thing`,
`test_production_s_project_is_reached_by_production_and_its_watch_alone`,
`test_a_key_is_named_at_logfire_after_the_repository_and_its_name_here` (it checks hausmeister's bases),
`test_every_file_whose_template_lists_a_logfire_line_holds_a_key` and
`test_the_key_of_a_ui_goes_with_the_address_of_logfire_s_region_and_to_no_review_app`. 87 + 1 + 11 = 99. The project
key and the Gemini key have no provider tests in hausmeister; tasks 3.1 and 8.3 write them.

A ported test keeps its name and its assertions. What changes, and nothing else:
- the findings 00's rules raise in a ported test, each fixed as `ruff rule <code>` says, the assertion checking what it
  checked (`assert`, the processes a test starts and its placeholder tokens are answered by the tests' per-file ignore,
  and `PT018` is ignored everywhere; 00's design, Decisions 3 and 4);
- names: hausmeister's projects, branches, roles, applications, files, keychain items and keys become `project-1`,
  `br-1`, `role_x`, `example-app`, `.env.x`, `example-logfire-management` and `example-sdk-…`; a test that picked a
  key from hausmeister's `KEYS` (`storage-api-test`, `storage-storybook`, `logfire-ci`, `logfire-ui-test`) builds the
  same key in its own table;
- the call: an operation of ARCHITECTURE §6 takes its new name; `rotate(key, root)` becomes `steps.rotate(config, …)`;
- the fakes: hausmeister's `Database` becomes the fake `Runner` and the fake libraries of the provider
  (`sign_in` raises its refusal as `connected` did; `url_parameters` is the real one of the submodule), and its
  `PROBE_SECONDS` patch the fake clock of 02's `tests/unit/keytable.py`; the Logfire stand-in is the fake `ask`, its
  keychain the fake `Keychain`, with the keychain command and the `-a <account>` of 01's Decisions 7 and 10;
- ARCHITECTURE §6, "a key already gone counts as ended": `test_neon_lists_no_password_and_ends_none_on_request` asserts
  that the role password's revoke runs no command and does not fail, in place of its raise (Decision 6);
  `test_a_key_is_revoked_by_its_id` of Logfire drops its assertion that a `404` fails, and the new
  `test_a_logfire_key_already_gone` and `test_a_revoke_logfire_refuses_names_the_key` assert the `404` and another
  status (Decision 9), as 06 drops the same assertion of Scalingo's (06's design, Decision 10);
- 04's Decision 11: `test_neon_lists_no_password_and_ends_none_on_request`, `test_a_pair_is_revoked_by_its_id` and
  Logfire's `test_a_key_is_revoked_by_its_id` also assert that the revoke answers `None` (Decision 17);
- Q2 of round 3: `test_a_gemini_key_of_no_table_has_to_answer_from_this_machine` answers its `403` with the body
  8.1 or 8.2 records for a caller outside a key's allowed addresses, its assertions unchanged (Decision 11);
- what a Logfire test asserts beside its own: `test_a_refused_management_key_says_which_one_to_make_and_where_to_store_it`
  holds the listing's failure to the same text as the make's (the scopes, the keychain item, no management key), where
  hausmeister asserts the status alone for the listing; `test_without_a_terminal_the_keychain_is_not_read` asserts
  that the fake `Keychain` recorded no read, beside no request;
- the storage tests, where the fake `list_buckets` replaces the loopback object store:
  `test_a_pair_is_proven_by_listing_the_buckets_of_its_branch` asserts that the listing was asked once with the pair's
  id, its secret, `eu-central-1` and the endpoint, in place of `Credential=<id>/`, `/eu-central-1/s3/aws4_request` and
  the secret's absence from the signed header; `test_a_pair_another_project_refuses_is_proven` asserts the foreign
  endpoint was asked with the id, in place of `Credential=<id>/`; `test_another_project_that_does_not_answer_proves_nothing`
  and `test_an_object_store_that_is_not_there_is_a_problem_without_the_pair` get `Listing("silent",
  "EndpointConnectionError")` in place of a closed port, their assertions on the line unchanged; the XML refusal
  becomes `Listing("refused", "InvalidAccessKeyId")`, the listing `Listing("listed")`. Decision 3's three tests of the
  real calls cover what these no longer reach.

Five ported tests of `TestADatabasePassword` (`test_a_url_names_its_user_and_its_password_as_they_are_meant`,
`test_a_new_password_changes_no_other_character_of_a_url`,
`test_a_password_nobody_escaped_is_replaced_whole_and_its_line_is_a_url_again`,
`test_the_key_of_a_url_line_is_the_password_inside_it_and_its_line_the_whole_url`,
`test_a_file_that_signs_in_as_another_user_is_not_the_key_s`) and `test_a_rotate_that_failed_does_not_say_to_rotate_again`
pin 01's handling of a role password's lines and pass before this change's code; they keep the class whole, and
no task names them as its proof. So does Logfire's
`test_a_listing_says_where_a_key_may_do_something_else_than_the_table`, which calls 01's `granted` with hand-built
grants: the scenario's proof is the new
`test_list_names_a_logfire_key_that_may_do_more_than_the_table`, which runs `list` on a listing whose row of a key that
sends carries `project:read_otlp`. New tests, for what hausmeister never tested or what this change adds, are named in
the tasks and the Scenario coverage table.

### 15. Three pull requests (AGENTS.md, one change = one issue)

About 620 lines of hausmeister's code move, with 87 tests and the docs; one pull request would be twice the size the
guide asks for. One change, three pull requests along the capabilities, each green on its own:

| Pull request | Tasks | First line |
|---|---|---|
| A: Neon, with the extra and the registry | sections 0 to 4 | `Part of MAX-13` |
| B: Logfire, with `safety.ask`'s limit and rows | sections 5 to 7 | `Part of MAX-13` |
| C: Gemini | sections 8 and 9 | `Closes MAX-13` |

B and C need the change's dependencies (01, 02 and 04), not A; they are opened in this order so that
`pyproject.toml`, `uv.lock` and the registry grow one vendor at a time.

### 16. Blocks of an unarchived sibling are copied again at apply time (the owner's rule, 2026-12-19)

A MODIFIED block replaces a requirement whole when a change is archived, so a block copied from an earlier draft of a
sibling that is not archived yet would bring back, on archive, a sentence the sibling has since changed. This change
copies no block today: `core/table` and `core/safety` take ADDED requirements alone (Decision 13). It does rely on its
siblings' names and titles: 01's `Answer`, `ask`, `patient_probe`, `Runner`, `KeychainConnection` and its requirement
"A refusal is an answer"; 02's `Seams` with `clock`, `safety.Clock`, `provider_of`, `try_of`, `connection_of` and its
requirement "A type is chosen among the registered types"; 04's `files_version`, `note(…, "pending")`,
`model.Unanswered`, `revoke_credentials` answering `float | None`, the order of its pending check and the row "none:
`push` and `verify` are the way out" of its Decision 4 table. So task 0.1, before any code
of pull request A, holds each against the sibling's merged text (`openspec/specs/` where the sibling is archived, else
its change folder on `main`), and re-copies from that text any block a revision of this plan has made MODIFIED by then.
A difference changes the plan, so `make specs` names the stale review record and the critic reviews it again before
task 1.1. Pull requests B and C repeat the check for what they rely on before their first task (5.1, 8.1).
*Rejected:* copying once when the plan is written: 01, 02 and 04 have each changed since this plan was first written.

### 17. A try that could not be made, and what a revoke answers (04's design, Decisions 6 and 11; the owner's answer, 2026-12-19)

04 leaves it to each connector whether its tries answer `Unanswered`; a plain `str` counts as a refusal, and 04's
`rotate` drops a pending version of a listed key on a refusal. The owner decided that every probe and try of 08 tells
the two apart: a try that got no answer, or a status of 500 or above, could not be made. So an outage of Neon, Logfire
or Google during `rotate` keeps a pending key that still works.

| Probe or try | `Unanswered` where | Every other failure |
|---|---|---|
| `neon-project-key` | a read of its project or of one in `never` got no answer or 500 and above, and no read refutes the key (its project answering other than `200`, one in `never` other than `404`) | a refusal |
| `neon-storage-key` | a listing it needs is `silent` or `failed` (Decision 3), and none refutes the pair (its endpoint `refused`, a foreign one `listed`) | a refusal |
| `neon-role-password` | the sign-in that fails reached no server (no `FATAL:` line, Decision 3) | a refusal: Postgres has no status like 500 and above, and which errors a server sends that are not about the password is no fact this plan has |
| `logfire` | `/v1/info` or `/v2/query` got no answer or 500 and above | a refusal, another `project_name` and a region nobody knows included |
| `gemini` | the models got no answer or 500 and above | a refusal, every `403` included |
| tries `neon`, `logfire`, `logfire-query`, `gemini` | their request got no answer or 500 and above | a `Failure`, as 02's tries fail |

The words stay the ones each uses ("Neon did not answer", "… answers 503"): 04's `Unanswered` is a `str` of the same
text, so every caller that prints or compares it is unchanged. A try fails with `Failure(Unanswered(<its words>))`:
`str(failure)` is the same line, and a probe that goes through a try's request (Logfire's, through `logfire_project`
and the query, as hausmeister's does) answers the `Failure`'s argument as it is, which keeps the type. 01's `ByHand`
turns a try's `Failure` into its text and drops the type; no step reads it there, since a key made by hand is not
listed and 04's Decision 6 never tries it. A role password is not listed either, so 04 never reads its `Unanswered`;
it carries one all the same, since the owner's rule is one for every probe of 08.

Every revoke of 08 answers `None` (04's Decision 11): no fact this plan has says that Neon's CLI, Logfire's `DELETE`
or `gcloud` answers how long a revoked key may still be accepted, so `prune` prints no time for them.

*Rejected:* a plain `str`, as 04 allows (Question 1, B): an outage during `rotate` would drop a pending key that still
works and issue another. *Rejected:* SQLSTATE classes for the role password's sign-in: no source here says which
server errors pass, and no step reads its `Unanswered`.

## Facts used and where they are recorded

VENDOR-FACTS has none of these today. Tasks 1.1, 5.1 and 8.1 add §8 Neon, §9 Logfire and §10 Google API keys and
record each with its official source. A shape no official page shows by example is recorded UNVERIFIED with a
sanitised answer the owner records from a sandbox project (🖐 1.2, 5.2, 8.2), never an invented one, and is probed by
the live suite (10), whose Neon, Logfire and Google sandboxes are its owner tasks.

| Fact | Used by | Where the tasks look for its official source (the URL is recorded then) |
|---|---|---|
| `neon api-keys create/list/revoke`, `neon projects get`, their flags and JSON fields (`key`, `id`, `name`, `project_id`, `created_at`, `last_used_at`, `org_id`) | Decision 4 | Neon's CLI reference of `neon api-keys` and `neon projects` |
| `neon credentials create/list/revoke`, scopes `storage:read`/`storage:write`, `s3_secret_access_key`, `token_id`, `token_id_short`, `scopes`, `revoked_at` | Decision 5 | Neon's CLI reference of `neon credentials` and its Object Storage documentation (private beta, Q3) |
| Neon Object Storage's S3 endpoint per branch, its region, `ListBuckets` and the error code of a refused pair | Decisions 3, 5 | Neon's Object Storage documentation |
| `neon roles reset-password --no-wait`, its `password`; the CLI's failure text for a role without a password (`role without password` in hausmeister); `neon psql … -- <psql args>` | Decisions 6, 7 | Neon's CLI reference of `neon roles` and `neon psql`; https://neon.com/docs/manage/roles, which hausmeister's docstring cites |
| `GET https://console.neon.tech/api/v2/projects/{id}`, bearer; `404` for a project the key may not see | Decisions 4, 12 | Neon's API reference of the project read |
| Logfire's API keys: `POST/GET/DELETE /api/v1/api-keys/`, `api_key`, `token`, `id`, `scopes`, `project_id`, `active`, `created_at`, `last_used_at`; the scope names | Decision 9 | Logfire's API reference of API keys |
| `GET /v1/info` → `project_name`; `POST /v2/query` with `sql`, `min_timestamp`; the bare token; the region prefix and hosts | Decisions 9, 12 | Logfire's SDK and query API documentation |
| `gcloud services api-keys create/get-key-string/list/delete/undelete`, their flags and fields | Decision 11 | the gcloud reference of `gcloud services api-keys` |
| `GET https://generativelanguage.googleapis.com/v1beta/models`, `x-goog-api-key`; `403` for a caller outside a key's allowed addresses, the reason Google's error body names for it and where the body carries it | Decisions 11, 12 | Google's Gemini API reference, its documentation of API key restrictions and of its error model |

## Libraries

`boto3`/`botocore` (`client`, `Config`, `list_buckets`, `ClientError` and its `response`, `BotoCoreError`,
`client.meta`; context7 `/boto/botocore`), `psycopg` 3 (`connect`, `conninfo.conninfo_to_dict`, `Error`; context7 `/psycopg/psycopg`), uv's
extras and dependency groups (context7 `/astral-sh/uv`), the S3 stubs `types-boto3[s3]` (context7
`/youtype/mypy_boto3_builder`), `importlib.import_module` and `ast` of the standard library. Everything else is the
standard library, 01's `safety`, 02's `safety.Clock` and 04's `model.Unanswered`.

## Risks / Trade-offs

- [Neon's Object Storage credentials are a private-beta API] → their CLI commands, flags or fields may change or be
  withdrawn; `neon-storage-key` fails with the CLI's own line (its key shapes masked by the `Runner`), the README marks
  the type as beta, and the live suite (10) runs it before a release.
- [Facts from a consumer's working code, not from VENDOR-FACTS] → tasks 1.1, 5.1 and 8.1 record each before use; a
  fact no page shows is recorded from a sandbox by the owner (1.2, 5.2, 8.2) and probed by the live suite (10), never
  changed by guess.
- [A reset ends the password in use at once] → kept from hausmeister: the question names it, every line is proven
  before and after, and the push follows in the same run.
- [A missing extra met in the middle of a run] → every operation that needs the libraries loads them before it makes,
  writes, records or revokes anything (Decision 2), and the line names the install.
- [Empty extras] → an install line with `[logfire]` or `[gemini]` installs nothing more; the README says so.
- [A Logfire management host for the US region is unknown] (Q2) → `region` takes `eu` alone until it is recorded.
- [One S3 attempt where hausmeister made two] → a listing that a network blip refuses fails `check` once; `check`
  runs again, and a probe that waits is `patient_probe`'s, not the client's.
- [Google's reason for an address block is on no official page] → 8.1 records it UNVERIFIED and 8.3 waits for 🖐
  8.2's sandbox answer (Decision 11); no status alone proves a limited key in the meantime.
- [A Neon, Logfire or Google outage while a version is pending] → `Unanswered` keeps the version (Decision 17); a
  failure 08 cannot tell from a refusal still counts as one, as 04 allows.

## Migration Plan

hausmeister's adoption change replaces its five classes with these types: `NeonProjectKey()` gains `never` with its
production project; `storage(...)` becomes `neon-storage-key` with `endpoint`, `region`, `write`, `foreign`;
`LogfireKey(project, grants)` names `project_id` and a `logfire` connection holding its management key;
`GeminiKey(project, addresses)` becomes `allowed_addresses`. A role password, with hausmeister's `password_line` and
`password_in_url` written out, `copied = false` on both (Decision 8), and neutral names:

```toml
[keys.db-worker]
provider = { type = "neon-role-password", project = "project-1", branch = "br-1", role = "role_x", first = { role = "owner_x", database = "app" }, elsewhere = "the file of a migration by hand" }
targets = [
  { file = ".env.worker", variable = "DB_PASSWORD", needs = { host = "DB_HOST", database = "DB_NAME", user = "DB_USER" }, beside = { DB_USER = "role_x" }, also = { port = "DB_PORT", sslmode = "PGSSLMODE", channel_binding = "PGCHANNELBINDING" }, copied = false },
  { file = ".env.worker", variable = "QUEUE_DATABASE_URL", user = "role_x", also = { sslmode = "PGSSLMODE", channel_binding = "PGCHANNELBINDING" }, copied = false },
]
```

Key names and bases are unchanged, so the ledger's records stay valid.

## Open Questions

New, added to ARCHITECTURE §12 by tasks 4.1 and 7.1:

- **Q1** The official source of each shape in "Facts used" (tasks 1.1, 5.1, 8.1), Google's reason for a caller
  outside a key's allowed addresses among them (Decision 11). A shape none shows by example is recorded UNVERIFIED
  with a sanitised sandbox answer (🖐 1.2, 5.2, 8.2) and probed by the live suite (10) with its Neon, Logfire and
  Google sandboxes.
- **Q2** Logfire's management API host for the US region.
- **Q3** The state of Neon's Object Storage credentials API: its current commands and fields, and whether it leaves
  the private beta.

## Decision-log entries (ARCHITECTURE §13), listed in tasks 4.1 and 7.1

- TESTING §1, ARCHITECTURE §4: one seam beside 02's four (`runner`, `ask`, `keychain`, `clock`), Neon's library calls
  (`libraries`), a field without a default that no `Seams` field holds: the registry hands the real `load_libraries`,
  so every test of `neon-storage-key` and `neon-role-password` builds its provider directly with fake libraries, and
  only the tests of the extra go through the registry (Decision 3). The role password's wait takes 02's
  `Seams.clock`, and 01's `patient_probe` takes a clock (Decision 3). One deviation from 02's Decision 6, which names
  every real seam once in `cli.console`: 01's `rotate` hands `patient_probe` a `safety.SystemClock()` it makes in
  `steps`, because 01's `patient_probe` already called `time.sleep` there (the same real call one frame up, no new
  one), the `Config` holds no seam (01's Decision 3), and making 01's own wait fakeable is not this change's.
- ARCHITECTURE §3: one `providers/neon.py` for the three Neon types, its library calls in
  `providers/neon_libraries.py`, loaded where a step proves a key (Decision 2).
- ARCHITECTURE §6: the role password's renewal in place is `steps.reset`, routed by type as `MadeHere` is, after 04's
  file checks and pending check, with 04's way out of a key renewed in place; it offers no `rotate_credentials`
  (Decision 7).
- ARCHITECTURE §6: every probe and try of 08 answers `Unanswered` for no answer and a status of 500 or above, and
  every revoke of 08 answers `None` (Decision 17).
- ARCHITECTURE §3: `logfire.py` makes API keys that may send or query, not write tokens (Decision 9).
