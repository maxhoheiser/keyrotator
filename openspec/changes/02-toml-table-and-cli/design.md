# Design

## Context

See proposal.md, Why. This change reads the key tool (`scripts/key_tool.py`, `tests/unit/test_key_tool.py`) and the
four SDK tables (`scripts/rotate_keys.py` of leikom-sdk, idwell-sdk, post-dualezustellung-sdk and leikom-rpa) with
their `tests/unit/test_key_table.py`, which is the same file in all four. The facts it carries over:

- **The commands.** `COMMANDS` has thirteen words: `targets`, `list`, `validate`, `rotate`, `check`, `push`,
  `verify`, `prune`, `cycle`, `envs`, `update`, `align`, `guardrails`. `FLAGS` is `rotate: --force` and
  `push: --overwrite`; `cycle` takes both and hands each to its step; `align` takes `DROP = "--drop"`. A flag a
  command does not take is a `Failure` (`flagged`): "`<flag>` is no flag of this command; it takes …".
- **`main`.** No command or an unknown one: `usage: python -m scripts.rotate_keys <commands joined by |> [<key>|<place> ...]`
  on stderr, exit 2. A `Failure`: `rotate_keys: <sentence>` on stderr, exit 1. Any other exception:
  `rotate_keys: stopped by <Class> at <file>:<line> in <function> < …`, innermost frame first, exit 1. Otherwise the
  command's own status: 0 passed, 1 failed. A `KeyboardInterrupt` is not caught and prints Python's traceback.
- **`configure`** takes `places`, `keys`, `probes`, `stand_ins`, `not_tried`, `environment` and `commands`. No
  repository passes `commands` (grep of the five `rotate_keys.py`); res-microservices is the only one that passes
  `probes`, `stand_ins` and `environment`, post-dualezustellung-sdk the only SDK that passes `not_tried`.
- **`main_checkout`**: `ROTATE_KEYS_ROOT`, else the parent of `git rev-parse --path-format=absolute --git-common-dir`,
  through the module's `run`.
- **The review key's name.** `test_key_table.py` holds the key's `base` and its guardrail to `<project>-review`,
  `<project>` read from `pyproject.toml`'s `[project] name`.

**What 01's plan gives** (`openspec/changes/01-core-port/`, read on disk; this change binds to those names):

- **Names** (01 Decision 1). `model`: `Failure`, `Held`, `Target`, `Key`, `Place` (with `template_path(folder)`),
  `Probe`, `Settings` (with `templates_dir(root)`), `Config` (with `template_of(file)`) and the protocols `Provider`,
  `Store`, `Connection`. `safety`: `say`, `say_error`, `ask` (with `opener`), `Runner(environment, extra_paths)` (a
  call takes `stdin`, `quiet`, `env` and `cwd`), `secure`, `refused`, `basic`, `said`, `Tries`, `KEY_SHAPES`,
  `CREDENTIAL`. `files`: `kinds`, `names_of`, `filled`. `connections`: `Keychain`, `KeyringKeychain(backend)`,
  `default_keychain()` (which answers `KeyringKeychain(keyring.get_keyring())`), `KeychainConnection(name, service,
  account, made_by, keychain)`. `providers.by_hand`: `ByHand(…, tries=…)`, `shared()`. `providers.made_here`:
  `MadeHere(owner, least, cost, ended)`. `providers.openrouter`: `Guardrail(name, limit, models)`,
  `OpenRouterKey(guardrail, connection, ask)`, `OpenRouterTry(ask, warning_days)`, `openrouter_connection(workspace,
  service, account, keychain)`. `stores.github`: `GitHubCli(run, root)`, which runs every `gh` with `cwd=root`, and
  `GitHubStore(cli, template, flag="", name="", production=False)`, `template` the resolved path of its place's
  template. `steps`: `COMMANDS` (fixed at thirteen), `dispatch`, `flagged`, `closing`. The helpers a repository's own
  try imports (`Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon`, `ask`; `Answer` joined in 01's second
  round) are exported from `keyrotator` (01 Decision 17).
- **Seams** (01 Decision 3): processes, HTTP and the keychain are values a built-in receives when it is made, never a
  module global a test patches, and none has a default: `Runner`'s `environment` and `extra_paths`, `GitHubCli`'s
  `run` and `root`, `KeyringKeychain`'s `backend`, `KeychainConnection`'s `keychain`, the `ask` of `OpenRouterKey`
  and `OpenRouterTry`, and `ByHand`'s `tries` are required, so a forgotten fake is a `TypeError` before anything runs.
  "The real ones are passed by `default_keychain()` and by 02's loader, nowhere else." `test_test_rules.py` refuses
  `unittest.mock` and a `monkeypatch.setattr` of the package. 01 rejects a `seams` field on `Config`.
- **The order a table is built in** (01 Decision 15): (1) the root, the `Settings` and the environment; (2) one
  `Runner(environment, settings.extra_paths)`, one `GitHubCli(runner, root)`, one `Tries()` and the folder
  `settings.templates_dir(root)`; (3) each connection once; (4) the stores (`GitHubStore(cli,
  place.template_path(folder), …)`), then the providers and tries (`ByHand(…, tries=tries)`, `OpenRouterKey(guardrail,
  connections[name], ask)`, `OpenRouterTry(ask, settings.expiry_warning_days)`); (5) the `Config` with the values of
  (1). A copy a built-in holds comes from a value (1) also puts into the `Config`; "02's loader test holds the copies
  equal to the Config's for its fixture tables". 01 Decision 16: keys naming one connection hold the same object,
  since the loader makes each connection once.
- **The dispatcher** (01 Decision 5): `steps.dispatch(config, words)` owns the usage line, the failure line and the
  unexpected-error line; "02's `cli.main()` reads `sys.argv`, finds and loads the table and calls it".
- **Messages** (01 Decision 7): the prefix `keyrotator: ` and `usage: keyrotator …`.
- **The templates folder** (01 Decisions 13, 15): `settings.templates_dir(root)`, `root / settings.templates` where
  the setting is relative; this change keeps it relative (Decision 4), so the steps read the main checkout's
  templates and lint its working tree's (Decision 11).
- **The port** (01 Decision 14): `test_without_a_command_it_names_them_and_exits_two`,
  `test_a_command_that_opens_a_value_file_runs_from_a_terminal_only`,
  `test_the_two_tables_are_printed_and_nothing_is_read_or_called`,
  `test_a_failure_is_one_line_and_an_unexpected_error_is_named_by_its_class_alone` and
  `test_the_six_steps_pass_once_the_stores_were_set` live in `tests/unit/test_commands.py`, called through the helper
  `main(config, *words)` of `tests/unit/keytable.py`; `tests/unit/fixtures/key_tool_tests.tsv` gives
  `test_the_main_checkout_is_where_the_value_files_are_also_from_a_worktree` to `02`, and
  `test_every_test_of_the_key_tool_is_ported_under_its_name` asserts exactly one `02` row (01 task 11.2;
  testing/unit-tests "Every test of the key tool is ported under its name").
- **The clock** (06 Decision 3): `safety.Clock`, a protocol of `now()` (an aware UTC time) and `sleep(seconds)`, and
  `safety.SystemClock()`, planned by 06 as the fourth field of this change's seams. This change adds both (Decision 6),
  and 06 reuses them.
- **The gate**, as 00 (`00-repo-foundation`) leaves it: `make lint` runs `ruff check .`, `ruff format --check .` and
  mypy; ruff selects 00's twenty families (`PLC0415`, no import inside a function, and `T20`, which leaves `print` to
  01's `safety`, among them); mypy runs with `strict = true` and `disallow_any_explicit`; the hooks run ruff and mypy
  from `uv.lock` in the project's environment, so a dependency or a type stub is added with `uv add` alone; CI's `Unit
  Tests` holds `keyrotator/` to a coverage floor of 90 % (00's design, Decisions 2, 5, 6, 7 and 8). pytest runs with
  `pythonpath = ["."]`, and `tests/unit/test_validate_specs.py` imports this repository's `scripts` package when the
  suite is collected.

## Goals / Non-Goals

**Goals:**
- Each of the four SDK tables written as `keyrotator.toml`, with Python only where a try needs a library of the
  repository (Decision 15).
- The key tool's command line contract under the name `keyrotator`, renamed where Decision 14 lists it and nowhere
  else, through 01's dispatcher.
- `keyrotator lint` doing what the 17 tests of `test_key_table.py` do, for any repository: 13 as its checks, 4 as
  rules of the table.
- A registry of types that 05 to 08 extend with one entry model, one case and one ADDED requirement each.
- Two pull requests of reviewable size (Decision 17).

**Non-Goals:**
- res-microservices' table: its Neon, Gemini, Logfire and Scalingo types are 06's and 08's, its probes' tries are
  `python` references, and the key tool's `by_hand(name, provider, variable, holders)` helper gets no TOML form: a
  table writes one `[keys.<name>-<holder>]` per holder.
- A connection read from a key of the table (`from_key`, ARCHITECTURE §2): 05 adds it on its own Deploybase
  connection.
- Help per command, a `[commands]` section (no consumer passes `commands`), a JSON body for the `http` try, any
  store or provider type beyond GitHub, by hand, made here and OpenRouter.
- This repository's own table and the CI step that runs `lint` (11); README usage and ADOPTING.md (12).

## Decisions

### 1. Pydantic models, one per kind of entry, strict and closed (ARCHITECTURE §5.3, D8, §9)

`keyrotator/table.py` holds one model per section and entry: `Table` (the root), `SettingsEntry`, `PlaceEntry`,
`KeyEntry`, `TargetEntry`, `SharedEntry`, `GuardrailEntry`, `ProbeEntry`, one model per registered `type` of a
provider, store, try and connection, and `PythonEntry`. Every model has
`ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)`. A section that holds several kinds is a union
on `type`, `Annotated[A | B | …, Field(discriminator="type")]`, each member with `type: Literal["…"]`. The TOML key
`try` is the field `try_` with `Field(alias="try")`; errors name it `try`, because `loc_by_alias` defaults to true.

**Field types are what TOML gives**: `str`, `int`, `bool`, `list[str]`, `dict[str, str]` and nested models. Strict
mode in Python mode refuses a `str` for `Path`, a `list` for `tuple` and a `list` for `frozenset`, so no model field
has those types; `build` converts to the `Config`'s tuples, frozensets and paths. A path of the table is a `str`
with an `AfterValidator` that refuses an absolute path and `..`, so `settings.ledger = "../keys.json"` fails in pass
1 at its path.

Verified with context7 (`/pydantic/pydantic`): `extra="forbid"` raises `extra_forbidden`; `strict` refuses `"90"`
for an `int`; strict mode accepts "only Path instances" for `Path` and "only tuple instances" for `tuple`, and the
conversion table gives strict rows only for list→list, tuple→tuple, set→set; a discriminated union validates the
member its tag names, puts the tag into the error's `loc` and raises `union_tag_invalid` for an unknown tag;
`errors(include_input=False)` leaves the input out; `hide_input_in_errors` and `loc_by_alias` are `ConfigDict` keys.
Checked with Pydantic 2.14.1 in a scratch run on `tomllib.loads` output: nested tables validate into models and a
discriminated union under strict mode; a list for `tuple[str, ...]` gives `tuple_type`, for `frozenset[str]`
`frozen_set_type`, a `str` for `Path` `is_instance_of`, `True` for `int` `int_type`; an unknown tag's `loc` ends at
the union (`places.a.store`).

*Rejected:* dataclasses with checks by hand, which rewrite what Pydantic's paths give (D8 chose Pydantic for that);
lax mode, which takes a quoted `"90"` for 90.

### 2. Two passes, and lint stops before the build (ARCHITECTURE §5.3)

`table.parse(text) -> Table` runs both passes; `table.build(table, root, seams) -> Config` makes the `Config`;
`lint` takes the `Table` and never calls `build` (Decision 13). Pass 1 is `Table.model_validate(tomllib.loads(text))`.
Pass 2 runs only on a table whose shape passed and checks what needs the whole table: a target's file against the
places, a place's file form and template, one file per place, the word rules, one key per file and variable,
exactly one of `targets` and `shared`, a `try` for every by-hand key and for no other and its `role`, a provider's
`connection` and `guardrail`, a try's roles, URL and `hosts` (Decision 8), `called_in`, `[stand_ins]`,
`[not_tried]`, `settings.name` where a guardrail exists, and the strings that look like a key (Decision 10). It yields
`(path, sentence)` in the table's order. Both passes end in one `TableError(Failure)` holding every line.

*Rejected:* a `model_validator` on the root, whose error's `loc` is the root and loses the path.

### 3. The error line (ARCHITECTURE §5.3)

Each line of a `TableError` is `<path>: <message>`. The path joins the error's `loc` with dots. A segment that is the
`type` of the input mapping at that point and no key of it is the tag Pydantic adds, and is left out, so the path is
`keys.vendor.provider.service` and not `keys.vendor.provider.by-hand.service`. The message is the error's `msg` from
`errors(include_input=False, include_url=False)`. Every line goes through `KEY_SHAPES.sub("[key]", …)` before it is
kept: pass 1 echoes text of the table in two places, the key of an `extra_forbidden` field (a path segment) and the
tag of `union_tag_invalid` (its message), and both run before pass 2's search for key shapes. A file the TOML decoder
refuses gives one line, the decoder's sentence with its line and column (`Invalid value (at line 2, column 5)`). That
sentence can repeat keys of the table: tomllib's `Cannot declare {key} twice`, `Cannot mutate immutable namespace
{key}`, `Cannot redefine namespace {cont_key}` and `Duplicate inline table key {key_stem!r}` (`_parser.py` of Python
3.13.14) name them, so it is masked like every other line (core/table "A key in the decoder's sentence"; `Cannot
declare ('settings', '<key>') twice (at line 2, column 84)` checked with `tomllib`).

The CLI prints the lines: each as `keyrotator: <table>: <line>` through `say_error`, the table as a path relative to
the root where it lies under it, else as given; then it raises `Failure("<table> does not load: <n> failed, each
named above")`, which the dispatcher prints as its one line. So 01's rule that a failure is one line (core/safety)
holds unchanged.

*Rejected:* `str(ValidationError)`, which prints each `input_value`; one failure of many lines, which 01's handler
prints with the prefix on the first line alone.

### 4. The schema (ARCHITECTURE §4, §5.2)

Names: a place or key is `[a-z0-9][a-z0-9-]*`, a variable `[A-Z][A-Z0-9_]*` (the key tool's `NAME`), a role
`[a-z][a-z0-9_]*` (a keyword argument of a try), a `ref` `<dotted module>:<identifier>`. A path is a relative `str`
that stays inside the root (Decision 1), resolved against the root by `build`.

| Section | Field | TOML | Default | Becomes |
|---|---|---|---|---|
| `[settings]` | `max_age_days` | integer ≥ 1 | 90 | `Settings.max_age_days` |
| | `expiry_warning_days` | integer ≥ 0 | 14 | `Settings.expiry_warning_days` |
| | `templates` | path | `"env.examples"` | `Settings.templates` |
| | `ledger` | path | `".env.keys.json"` | `Settings.ledger` |
| | `extra_paths` | array of strings | `[]` | `Settings.extra_paths` (a tuple) |
| | `name` | string | none; required where a guardrail exists | read by `lint` alone (core/lint) |
| `[connections.<n>]` | `type = "openrouter"`, `workspace`, `keychain = { service, account }` | | | `openrouter_connection(workspace, service, account, keychain)` |
| `[places.<n>]` | `file` | path | required | `Place(name, file, store, template)` |
| | `template` | file name in `templates` | `env.example.<x>` for `.env.<x>`; required otherwise | |
| | `store` | `{ type = "github", environment? \| app = "dependabot", production = false }` or `python` | none | `GitHubStore(cli, template, "--env", env, production)`, `GitHubStore(cli, template)`, `GitHubStore(cli, template, "--app", "dependabot")`, `template` = `place.template_path(folder)` |
| `[guardrails.<n>]` | `name`, `monthly_usd` (> 0), `models` (≥ 1, unique) | | required | `Guardrail(name, limit, models)` |
| | `called_in` | array of paths or globs | `[]` | read by `lint` alone |
| `[keys.<n>]` | `base` | string | the key's name | `Key(name, base, provider, targets)` |
| | `provider` | see below | required | |
| | `try` | see below | required for `by-hand`, refused otherwise | `ByHand.attempt`, `.role`, `.cost` |
| | `targets` | array of targets | exactly one of the two | `Target(…)` each |
| | `shared` | `files` + the fields of a target but `file` | | one `Target` per file (the key tool's `shared`) |
| target | `file`, `variable` | | required | `Target.file`, `.variable` |
| | `ident`, `user` | string | `""` | |
| | `beside`, `needs`, `also` | table of strings | `{}` | |
| | `copied` | boolean | `true` | |
| | `abroad` | `{ <role> = { file, variable } }` | `{}` | `Target.abroad` as `(file, variable)` |
| provider | `by-hand`: `service`, `issued_by`, `ended_by = ""` | | | `ByHand(service, attempt, role, made=issued_by, ended=ended_by, cost, tries)` |
| | `made-here`: `owner`, `min_length` (≥ 1), `cost`, `ended_by` | | all required | `MadeHere(owner, least=min_length, cost, ended=ended_by)` |
| | `openrouter`: `connection`, `guardrail` | names in the table | required | `OpenRouterKey(guardrail, connection, ask)` |
| try | `http` (Decision 8), `openrouter`, `python`; each with `role` and `cost = ""` | | | `HttpTry(…, ask)`, `OpenRouterTry(ask, warning_days)`, `PythonTry(…)` |
| `[probes.<n>]` | `uses` (≥ 1), `also`, `try` (no `role`, no `cost`) | | | `Probe(name, attempt, uses, also)` |
| `[stand_ins]` | `<file of a place> = [<variable>, …]` | | `{}` | `Config.stand_ins` (frozensets) |
| `[not_tried]` | `'<regular expression>' = "<why>"` | literal-string keys, so `\w` needs no escape | `{}` | `Config.not_tried` |
| `[environment]` | `<VARIABLE> = "<value>"` | | `{}` | `Config.environment` |

A `python` entry is `{ type = "python", ref, args = {} }`, `args` a table of strings, integers, booleans and arrays
of strings. The table needs at least one place. Places, keys, probes and their targets keep the table's order, which
`tomllib` keeps (dicts in document order).

`settings.name` has no default (core/table). The key tool read the project name from `pyproject.toml`, which a
repository without Python lacks; a directory name is no substitute, because lint's root in a worktree is the
worktree's directory (Decision 11) and a clone may sit in a directory of another name than its repository.

### 5. The registry of types is open (ARCHITECTURE §5.3, §5.4, §6)

A section's registered types are the members of its discriminated union: providers `by-hand`, `made-here`,
`openrouter`, `python`; stores `github`, `python`; tries `http`, `openrouter`, `python`; connections `openrouter`.
Each union has one function that builds an entry into the protocol it stands for, with a precise return type:
`provider_of(entry, key, context) -> Provider`, `store_of(entry, place, context) -> Store`,
`try_of(entry, service, context) -> Try` (01's type of a try) and `connection_of(entry, context) -> Connection`.
Each is a `match` over the union's members that ends in `assert_never`, so mypy refuses a member without its case.
`context` is the `Context` of Decision 6. `table.py` imports 01's connector modules at its top.

A connector change (05 to 08) adds one entry model, its union member, its `case` and an ADDED requirement of
`core/table` for its type; no requirement of this change lists the types, so none goes stale (core/table "A type is
chosen among the registered types"). 08's extras load their modules inside their own case through
`importlib.import_module`, which `PLC0415` does not cover, and fail with one line naming the extra.
`union_tag_invalid`'s message lists the section's tags, which is the error of an unknown `type`.

*Rejected:* a `build(context) -> object` method per entry model that imports its connector inside: `PLC0415` fails
the lint gate on the import, `object` does not type-check into `Config`'s fields without casts, and every type of this
change is core, so the lazy import serves only 08. A dictionary from which the unions are built at run time: mypy
strict with `disallow_any_explicit` cannot check it. Entry points for third-party types: no third party adds one, and
D3 gives a repository `python`.

### 6. The seams are handed in, and a table makes its shared parts once (TESTING §1; 01 Decision 3)

`table.Seams` is a frozen dataclass of four required fields and no default, as 01's seams have none (01 Decision 3):

- `runner: Callable[[Mapping[str, str], tuple[str, ...]], Run]`, what makes the process seam from an environment and
  extra paths (`Run` is the type `GitHubCli` takes). It is a maker and not a runner, because the real `Runner` carries
  the table's `[environment]` and `settings.extra_paths`, which no caller has before the table is read. Discovery
  and lint call `runner({}, ())` for git (no table is read yet, and git needs nothing of `[environment]`); `build`
  calls `runner(environment, extra_paths)` once.
- `ask`, HTTP (the type of `OpenRouterKey.ask`).
- `keychain: Callable[[], Keychain]`, called once by `build` for a table with a connection, so `targets` of a table
  without one resolves no keyring backend.
- `clock: safety.Clock`, time: `now()` and `sleep(seconds)`. 06 designed it for the stores that wait (06 Decision 3)
  and planned it as the fourth field of these seams; this change adds `safety.Clock`, `safety.SystemClock()`
  (`datetime.now(UTC)`, `time.sleep`) and the field, so 06 reuses all three (the owner's decision, 2026-12-19).
  Nothing of this change reads the time: `build` keeps the clock in the `Context` for the cases of 05 to 08.

`find`, `find_tree`, `build`, `lint.run` and `cli.main(argv, *, seams)` take a `Seams` as a required argument, so a
test that forgets its fakes fails with a `TypeError` before any tool runs. The real seams are named in one place,
`cli.console()`, the console script's entry (`[project.scripts] keyrotator = "keyrotator.cli:console"`): it makes
`Seams(runner=Runner, ask=safety.ask, keychain=default_keychain, clock=SystemClock())` and returns
`main(sys.argv[1:], seams=…)`. No unit test calls `console`; only task 2.2's checks `uv run keyrotator --version` and
`uv run keyrotator` (exit 2) run it, and neither path uses a seam. Every test hands its own: the `seams` fixture of
`conftest.py`, a `runner` answering one recording fake, a fake `ask`, a fake `Keychain` and the fake clock of
`tests/unit/keytable.py`, whose `sleep` moves `now` and records each pause. No module global holds a `Seams` and no
test patches one.

`build` follows 01 Decision 15's order and keeps what it makes in a `Context` for the four functions of Decision 5:
(1) the root, the `Settings` and the environment, from the table; (2) `run = seams.runner(environment,
settings.extra_paths)`, one `GitHubCli(run, root)` that every `GitHubStore` shares (so `gh repo view` runs once, in
the root), one `Tries()` that every `ByHand` shares (so two keys of one sign-in try it once), the folder
`settings.templates_dir(root)`, `seams.ask` and `seams.clock`; (3) the keychain from `seams.keychain()` and each
connection once, by name, and the guardrails by name; (4) the stores, each `GitHubStore(cli,
place.template_path(folder), …)`, then the providers and tries; (5) the `Config` with the values of (1).

These shared parts hold what a run remembers and are shared by identity, not compared by value, so "the same table
always loads into an equal Config" is no claim a test can prove. core/table "The table becomes the Config" therefore
states what a test proves: the table's order, one sign-in for two keys, one `gh repo view` for every store, and a
Config equal to the one the model's constructors build around the same seams and the `GitHubCli` and `Tries` the
loaded Config holds; the same test holds every copy a built-in holds equal to the Config's (each store's template to
`config.template_of(place.file)`, the runner's environment to `config.environment`, the OpenRouter try's warning to
`config.settings.expiry_warning_days`), as 01 Decision 15 asks (task 4.1).

*Rejected:* a `seams` field on `Config` (01 Decision 3: the stores and providers exist before the `Config` that holds
them). Defaults to the real seams on `Seams` (the plan's first draft): one test that forgets its fakes would run `gh`
signed in as the owner, which 01 Decision 3 rejects for its own constructors. `run: Run | None`, with `None` the
table's `Runner`: a default by another name. `cli.main(argv=None, *, seams=None)` making the real seams for `None`
(the second draft): the entry most tests call would default to real `git` at this checkout and, with a terminal fake
answering `yes`, to real `gh`, OpenRouter and the keychain; a check in `test_test_rules.py` refusing a call without
`seams=` would only repeat what a required keyword refuses by itself. The clock left to 06: every test of this
change builds `Seams`, and a field added later changes them all. Patching `safety.run` and `safety.ask` as the key
tool's tests patch `key_tool.run`: forbidden by AGENTS.md and refused by `test_test_rules.py`.

### 7. A by-hand key's try (ARCHITECTURE §5.2, §6)

The TOML puts `try` beside `provider` on the key, as §5.2 does. Its `role` and `cost` become `ByHand.role` and
`ByHand.cost`; the try object built from it holds the request alone. So idwell-sdk's two keys, whose tries are the
same request and differ in their role (`password`, `secret`), build equal try objects, and the table's one `Tries`
(Decision 6) makes one sign-in for both, as their shared `try_idwell` did. `role` defaults to the role `bearer` or
`header` names; the `openrouter` try's default is `key`; a `python` try and an `http` try with `basic` or none name
it. A probe's try takes no `role` or `cost`, since `Probe` has neither.

*Rejected:* `role` on the try object: two keys of one sign-in would make two requests.

### 8. The `http` try (ARCHITECTURE §5.2, §9)

`keyrotator/tries.py` holds `HttpTry`, a frozen, hashable dataclass called with the roles as keyword arguments like
every try. Its fields: `method` (`GET` default, `POST`), `url`, at most one of `bearer` (a role),
`header = (name, role)` and `basic = (user role, password role)`, `headers` and `form` (tuples of pairs, so the
object hashes for `Tries`), `expect` (statuses, default `(200,)`), `hosts`; `service`, set by the loader from the
by-hand provider's `service` or the probe's name; and `ask`, the table's HTTP seam, as `OpenRouterTry` has.

- **The URL.** A template whose start is `{role}` takes that value as a base URL through `safety.secure(base,
  hosts)`, the key tool's rule: `https` only, no user before the host, query and fragment dropped, the host among
  `hosts`, else a `Failure` before any request. Such a template requires `hosts`, and its text after `{role}` is empty
  or begins with `/`: `secure` answers `https://<netloc><path>` without its last slash, so `{base}.other.example/x`
  would name another host after the check passed. A template without a leading placeholder begins with `https://`,
  takes no `hosts` and holds no placeholder before the first `/` after `https://`: percent-encoding keeps letters,
  digits, `.` and `-`, so `https://{tenant}.api.example.com` would let a line of a value file choose the host the key
  goes to. Every other placeholder is percent-encoded with nothing kept (`urllib.parse.quote(value, safe="")`).
  Braces that are no placeholder are refused. All of it is pass 2, before any request.
- **The request** goes through `ask`, which follows no redirect (§9): a 3xx is an answer, and fails unless `expect`ed.
  `bearer` sends `Authorization: Bearer <value>`, `header` `<name>: <value>`, `basic` `safety.basic(user, password)`,
  `headers` as given, `form` url-encoded.
- **The answer.** A status in `expect`: `"<service> answers <status>"`. Another: `Failure` of
  `safety.refused(answer, service)` (`"<service> answers <status>"`, or `"<service> did not answer"` without a status)
  followed by `safety.said(answer)` with `KEY_SHAPES.sub("[key]", …)` over it. `said` is 01's reading of a refused
  token request: the OAuth `error` word and Microsoft's error numbers, in brackets; it stays as 01 ports it. The key
  tool read it from token requests alone, where `error` is a code (RFC 6749 §5.2); an `http` try reads it from any
  service, whose `error` may be free text, so `HttpTry` masks every known key's shape in it (core/table "A key's shape
  in the error"). idwell-sdk's try matched the word against `[a-z_]{1,40}`; its words (`invalid_client`,
  `invalid_grant`) read the same through `said`.
- **The roles** (pass 2): every placeholder and auth role is the key's `role` or a `needs` of every target (for a
  probe, a key of `uses`); an `also` role, which a file may leave empty, cannot be named. The key's role appears in
  the auth fields or the form, never in the URL; a probe's role whose variable matches `CREDENTIAL` never in the URL.

*Rejected:* a sentence per status (leikom-sdk's 403 "knows the token and refuses it the estates"): one repository's
wording, where `answers 403` says the same; a JSON body: no try of the four sends one; `hosts` optional: a typed or
swapped base URL would send the key to any host over TLS; a narrower OAuth word rule in `HttpTry` beside `said`: two
rules for one word; reading `said` only for a try that posts a `form`: a GET try would lose a service's own error
word, and a token endpoint that breaks RFC 6749 could still echo a key.

### 9. Python of the repository (ARCHITECTURE §5.4, §10)

The root goes first on `sys.path` before the first import, so a module of the root wins over an installed one of
the same name. A module already in `sys.modules` is not looked up again; the console script imports no module of a
repository before, so the root's is the one imported, and the tests use module names this repository lacks
(Decision 16). A `python` provider or store is imported and built (`<name>(**args)`) when `build` makes
the Config; a `python` try is a `PythonTry(ref, path, root, args)` that imports on its first call and passes `args`
beside the roles (arrays as tuples, so the arguments stay hashable for `Tries`). It is handed no seam: the
repository's try imports `ask` and the other helpers from `keyrotator` and is tested in its own repository (01
Decision 17). `lint` works from the `Table` alone
and imports or builds no `python` entry, so it runs under `uvx` for every table (core/lint "lint reads no value").

An `ImportError` becomes one line in the form of every table error, `<path>: names <ref>, which this environment
cannot import (<module>); run uv run keyrotator in the repository's own environment, since under uvx a table can
name no Python`. For a provider or a store, `build` raises it as a `TableError` of that line, which the CLI prints as
`keyrotator: <table>: <path>: names …` and stops the command (Decision 3). For a try, `PythonTry` raises it as a
`Failure` at its first call, which fails the check of its entry alone. A missing name, or a provider or store without
the method names of its §6 protocol, is one such line naming the `ref`; a try that is not callable likewise.

*Rejected:* importing every reference when the table is built: `targets` and `envs` of post-dualezustellung-sdk and
leikom-rpa, whose tries are Python, would fail under `uvx`. Importing providers and stores lazily too: `targets` and
`envs` print a store's label and `list` a provider's scope, and no consumer has a provider or store in Python once
05 to 08 port res-microservices'. lint building the Config: a table with a Python store would stop lint under `uvx`
in CI (the owner's decision, 2026-12-19). Importing from the current worktree: the table of the steps comes from the
main checkout (§5.1), and its Python with it.

### 10. The table holds no value (ARCHITECTURE §5.3, §2)

Pass 2 refuses every string that matches `KEY_SHAPES` anywhere in the table; a name of `headers`, `args` or
`environment` that matches `CREDENTIAL` once upper-cased with `-` read as `_` (so `X-Api-Key` is `X_API_KEY`); a
`form` field of such a name whose value is more than `{role}` placeholders; and `Authorization` in `headers`. The line
names the path, never the string, and pass 1's echoes are masked (Decision 3). `extra="forbid"` alone does not
suffice: these four are free mappings.

### 11. Finding the table: the steps' root and lint's (ARCHITECTURE §5.1)

- **The steps** read the main checkout: its value files, their templates and its table, as the key tool read value
  files from it. `table.main_checkout(environ, run) -> Path` is the key tool's function: `KEYROTATOR_ROOT`, else the
  parent of `git rev-parse --path-format=absolute --git-common-dir`. `table.find(option, environ, seams) ->
  Found(root, path)` hands it `seams.runner({}, ())`; the table is `--config`, else `KEYROTATOR_CONFIG` (both relative
  to the working directory), else `<root>/keyrotator.toml`.
- **lint** reads the working tree it runs in (the owner's decision, 2026-12-19; core/lint "lint reads the working
  tree it runs in", which change 11 relies on): everything it reads is tracked (the table, templates, workflows,
  Makefile, `.gitignore`, `called_in`), so a branch is linted as it stands.
  `table.find_tree(option, environ, seams) -> Found`: the root is `git rev-parse --show-toplevel`, the table as above
  with that root; `KEYROTATOR_ROOT`, which names the main checkout of the value files, does not move it.
  `test_key_table.py`, which lint replaces, read its own checkout too (`Path(__file__).resolve().parents[2]`).
- **The lines**: no checkout for the steps, `keyrotator runs inside a git checkout, or with KEYROTATOR_ROOT naming its
  main checkout`; for lint, `keyrotator lint runs inside a git checkout`; no default table, `no keyrotator.toml at
  <root>; write one, or name another with --config`; a named table missing, `no table at <path>, which --config
  names` or `…, which KEYROTATOR_CONFIG names`.

`KEYROTATOR_ROOT` replaces `ROTATE_KEYS_ROOT`. `targets` and `envs` therefore start one `git` where the key tool's
started none (decision-log entry); they still open no value file and call no store.

*Rejected:* taking the root from the directory of a `--config` table: a table in a worktree would lose the main
checkout's value files. lint on the main checkout with `KEYROTATOR_ROOT=$(git rev-parse --show-toplevel)` as its
local form: every adopter's Makefile would carry it, and a run without it lints `main` while the branch changes.

### 12. The console script and the dispatcher (ARCHITECTURE §2, §3; 01 Decision 5)

**The dispatcher** keeps 01's usage line and handlers and learns `lint` (core/steps, MODIFIED):
`steps.dispatch(words, config, lint) -> int`. `config: Callable[[], Config]` gives the Config of the thirteen
commands; `lint: Callable[[Sequence[str]], int]` is the lint command the CLI bound to its table, root and seams. A
missing or unknown first word prints `usage: keyrotator targets|list|validate|rotate|check|push|verify|prune|cycle|envs|update|align|guardrails|lint [<key>|<place> ...]`
and returns 2 before either is called. Otherwise, inside 01's handlers, `lint` runs `lint(words[1:])` and every other
word `COMMANDS[word](config(), words[1:])`. `COMMANDS` stays 01's thirteen; `steps` imports neither `table` nor
`lint`, so the imports still run one way (01 Decision 1).

**The CLI**: `[project.scripts] keyrotator = "keyrotator.cli:console"`; `console()` makes the real seams and returns
`main(sys.argv[1:], seams=…)` (Decision 6). `main(argv, *, seams) -> int` reads the global options while the word is
`--config <file>`, `--config=<file>`, `--help` or `--version`; the next word is the command, and every word after it goes to the command untouched, so a flag anywhere among them meets the command's own
rule. `--help` and `--version` print through `safety.say` and return 0; `--config` without a file prints `steps.USAGE` and returns 2. Then
`main` calls `dispatch` with two functions of its own: `config` finds the table (`find`), reads and parses it
(Decision 2) and builds it (`build`); `lint` finds the working tree (`find_tree`), reads and parses the table there and
calls `lint.run(table, root, words, seams)`. So the finding and loading are the CLI's, run by the dispatcher after its
usage check: a usage error finds and reads nothing, and every failure of finding or loading meets the dispatcher's
handlers. A `TableError` is printed as Decision 3 says. `main` adds one handler of its own around `dispatch`: a
`KeyboardInterrupt` prints `keyrotator: interrupted` and returns 130, the shell's status for SIGINT, instead of a
traceback (decision-log entry). PR 1 changes the dispatcher to `dispatch(words, config)`; PR 2 adds `lint`
(Decision 17).

**01's tests stay 01's.** The five ported `main` tests keep their file, names and assertions; the helper `main(config,
*words)` of `tests/unit/keytable.py` becomes `dispatch(list(words), lambda: config)` in PR 1 and gains, in PR 2, a
lint that fails the test if called. 01's assertion `usage: keyrotator targets|…|guardrails` is still a substring of the new usage line. Every
test through `cli.main` has a name of its own in `tests/unit/test_cli.py`. The port list's main-checkout row moves
from `02` to `tests/unit/test_table.py`, where the ported test calls `table.main_checkout` with a fake `run`. 01's
port-list test asserted exactly one `02` row; task 2.2 changes it to assert no `02` row, 174 rows in files and one
rename, and testing/unit-tests "Every test of the key tool is ported under its name" is MODIFIED to match, so neither
the gate nor the archived spec still asks for a row given to 02.

`--help` prints (PR 1 without the `lint` line, which PR 2 adds):

```
usage: keyrotator targets|list|validate|rotate|check|push|verify|prune|cycle|envs|update|align|guardrails|lint [<key>|<place> ...]

  targets                        the table of keys: key, variable, file, store; reads no value file
  envs                           the table of places: place, file, store; reads no value file
  list                           what each provider issued and the ledger recorded
  validate                       the names of each value file against its template
  rotate [--force]               a new key where the newest is 90 days old, or with --force
  check | check envs             the keys answer and are the ledger's; envs: every credential of every file
  push [--overwrite]             the files' keys into every store that lacks them
  verify                         every store holds what the files hold
  prune                          end every earlier key once nothing may need it
  cycle [--force] [--overwrite]  the six steps in order; stops at the first that fails
  update [<place>] [NAME ...]    a place's store from its value file
  align [--drop]                 a value file written anew in its template's layout
  guardrails                     OpenRouter's guardrails as the table says them
  lint                           the table against templates, workflows, Makefile and git; reads no value

  --config <file>  the table; default KEYROTATOR_CONFIG, else keyrotator.toml at the root (lint: of the working tree)
  --help, --version
```

*Rejected:* `cli.main` owning the usage line and the handlers, with `dispatch` leaving 01's contract (the owner chose
the dispatcher, 2026-12-19). `dispatch(config, words)` unchanged with `lint` in `COMMANDS`: lint needs the table and
the working tree, not a Config, and building one imports the table's Python. Finding the table before the usage
check: `keyrotator` outside a checkout would print a git failure instead of the usage. `argparse`, which prints its
own usage and exits 2 for an unknown flag where the key tool exits 1 with its sentence; click and typer, a dependency
for the same loss.

### 13. `keyrotator lint` (ARCHITECTURE §8)

`keyrotator/lint.py`: `run(table, root, words, seams) -> int`, the `Table` of Decision 2 and the working tree of
Decision 11. It first calls 01's `flagged(words)`, so `lint --force` fails with the sentence of every command without
flags (core/cli "Each command takes its own flags"), then refuses any word left (core/lint "A flag", "A word"). One
function per check, each yielding `Finding(file, sentence)`; the command prints them and ends with 01's
`closing("lint", …, onward=False)`. It reads the targets of a key from the `Table` (`shared` spread over its
files as `build` spreads it) and a place's template by 01's rule (`Settings.templates_dir` of its own root and the
place's template name, Decision 4), so it never makes a `Place` with a store. What
`test_key_table.py` checks, and where it goes:

| test_key_table.py | keyrotator |
|---|---|
| every place has its template, every template its place | lint: templates and places |
| place names and files unique | the table (Decision 2) |
| every store has its make target (`GITHUB_ENV_TARGETS`) | lint: the Makefile sends every GitHub store |
| every key is a line of the template of each file; a secret in a store | lint: every line of a key is a line of its template (GitHub stores) |
| a line that holds a key is one key in every file | the table: one key per file and variable |
| every secret a store wants is a key or a line it is tried with | lint: every secret a store wants is known (variable, ident, needs) |
| a word names a key or a place and never both | the table: the word rules |
| a template holds a placeholder where a secret belongs; no key shape | lint: a template holds no value |
| git ignores the value files and the ledger, keeps the templates | lint: git ignore |
| every name a job reads is a line of its store's template | lint: workflow reads |
| a secret is read from an environment, never the repository | lint: secrets from environments alone |
| every line of a store's template is read from that store | lint: every template line is read |
| every environment of a workflow is a place | lint: environments are places |
| the review key: one OpenRouter key, budget > 0, models | the table: `monthly_usd` > 0, `models` ≥ 1; the single key and its file are one repository's choice |
| key and guardrail named `<project>-review` | lint: base equals the guardrail's name, which begins with `settings.name` and a hyphen |
| every model PR Agent is set to is the guardrail's; every model is named | lint: a guardrail names the models of its `called_in` |
| its guardrail has a make target | lint: `keys-guardrails` where a guardrail and `keys-` targets exist |

- **Workflows**: every `*.yml` and `*.yaml` under `.github/workflows/`, read with `yaml.safe_load` (context7
  `/yaml/pyyaml`: resolves only basic tags; `yaml.YAMLError` is the base of its errors, with `problem` and
  `problem_mark`). mypy strict needs PyYAML's type stubs once `keyrotator/` imports `yaml`, so `types-PyYAML` joins the
  dev group with it (00's design, "Effects on later changes"), and no hook is edited. As in the test: the document without `jobs` is the scope of no environment; each job's scope is
  its `environment`, a string or the `name` of a mapping (GitHub workflow syntax); every string of a scope is searched
  with `\b(secrets|vars)\.([A-Z][A-Z0-9_]*)`; `GITHUB_TOKEN` is left out (GitHub: always in `secrets`). An
  environment holding `${{` is a finding. A workflow that is not YAML is a finding naming the problem and its line.
- **Kinds of line** (`# secret`, `# variable`) are GitHub's distinction, so those checks cover places whose store is
  a GitHub environment or the repository variables. A place of the Dependabot secrets (Q3), a place whose store is a
  `python` entry and a place of 05 to 07's stores take part in no workflow or kind check; 05 to 07 decide for theirs.
- **git**: one `git -C <root> check-ignore -z --verbose --non-matching --stdin`, the paths on stdin, through
  `seams.runner({}, ())` with the exit statuses 0 and 1 taken as answers: 01's `Runner` gains the keyword `answers`
  (default `(0,)`), with its test; with `safety.Clock` (Decision 6) and `steps.dispatch` (Decision 12) it is all this
  change alters in 01's modules. A path is ignored where its record's pattern is
  not empty and does not begin with `!`; a path without a record, as a tracked file has, is not.
- **The Makefile**: rule lines `^<targets>:` that are not `:=`, `::=` or `=` assignments, `$(NAME)` expanded from
  `NAME :=` / `NAME =` lines with their `\` continuations joined, special targets (`.PHONY`) skipped. It is never run.
  A target `keys-<word>` is a command where `<word>` is a word of the dispatcher: one of 01's thirteen `COMMANDS` or
  `lint` (Decision 12), since change 11 gives this repository a `make keys-lint` and lint must pass its own Makefile.
- **Models**: each guardrail's `called_in` globs under the root; a match whose name begins with `.env`, a place's
  file or the ledger is never opened. A model is named where its id occurs in a file; a file's references are
  `\bopenrouter/([A-Za-z0-9._-]+/[A-Za-z0-9._:-]+)`, PR Agent's spelling the test reads.
- **The repository's name** is `settings.name` (Decision 4).

*Rejected:* parsing YAML by indentation (wrong for flow mappings and anchors); a `[lint]` extra (every consumer's CI
would install it, through `uvx --from 'keyrotator[lint] @ git+…'`); `make -pn` (runs the Makefile's `$(shell)`
calls and includes).

### 14. What is renamed or dropped against the key tool

`python -m scripts.rotate_keys` → `keyrotator`; the usage line gains `lint`, and `--help` names `--config`; the prefix
`rotate_keys:` → `keyrotator:`; `ROTATE_KEYS_ROOT` → `KEYROTATOR_ROOT`; `configure(…)` → `keyrotator.toml`, without
`commands`; a repository's `try_*` function → an `http` try or a `python` reference; the 403 sentence of
leikom-sdk's try → `answers 403`; idwell-sdk's OAuth word pattern → 01's `said`; the review key's `<project>` from
`pyproject.toml` → `settings.name`; `test_key_table.py` on its own checkout → `keyrotator lint` on the working tree;
an interrupt → one line and 130. ADOPTING.md (12) lists them.

### 15. The four tables in TOML (ARCHITECTURE §11)

| Repository | Plain TOML | Needs `python` |
|---|---|---|
| leikom-sdk | four places (`.env.test`; environments `ci`, `cd`, `pr-review`); `leikom`: by hand, shared over three files, `http` try GET `{base}/estates`, `bearer = "token"`, `Accept` header, two hosts; `openrouter`: key, guardrail, connection; `[settings] name` | nothing |
| idwell-sdk | five places (with the repository variables); `idwell-password` and `idwell-client`: by hand, shared over three files, the same `http` try POST `{base}/api/oauth/token/`, `basic = ["client", "secret"]`, `form = { grant_type = "password", username = "{username}", password = "{password}" }`, one host, roles `password` and `secret`, `needs` the other four lines (the key tool's `beside_of`); `openrouter`; `[settings] name` | nothing; the OAuth error word is 01's `said` (Decision 8) |
| post-dualezustellung-sdk | five places; `post-client`: by hand, `shared` with `ident`, `needs` (certificate, tenant, user) and `also` (the key's password) over three files; `not_tried` for the key's password; `openrouter`; `[settings] name` | the try (`ref = "scripts.key_tries:try_client"`, `role = "key"`): it builds a TLS context with the SDK's loader and reads the certificate's end with `cryptography` |
| leikom-rpa | four places, `.env` with `template = "env.example.local"`; `rpa-local`, `rpa-ci`, `rpa-restricted-local`, `rpa-restricted-ci`: by hand, shared, one try; `browserbase-local`, `browserbase-ci`: `http` try GET of the vendor's project by `{project}` under a literal `https://` URL, the key in the vendor's own header (`header = { name, role = "key" }`); `openrouter`; `[settings] name` | the web sign-in try (`ref = "scripts.key_tries:try_sign_in"`, `role = "password"`, its `cost`): Playwright through the library |

The fixtures of task 4.2 name the module of the two `python` tries `repo_tries` (Decision 16).

leikom-sdk's table as the fixture `tests/unit/fixtures/tables/example-sdk.toml`, in neutral names (task 4.1):

```toml
[settings]
name = "example-sdk"

[connections.openrouter]
type = "openrouter"
workspace = "example-workspace"
keychain = { service = "example-openrouter-management", account = "openrouter" }

[places.local-test]
file = ".env.test"

[places.github-ci]
file = ".env.github.ci"
store = { type = "github", environment = "ci" }

[places.github-cd]
file = ".env.github.cd"
store = { type = "github", environment = "cd" }

[places.github-pr-review]
file = ".env.github.pr-review"
store = { type = "github", environment = "pr-review" }

[guardrails.review]
name = "example-sdk-review"
monthly_usd = 50
models = ["vendor/model-a", "vendor/model-b", "vendor/model-c"]
called_in = [".pr_agent.toml", ".github/workflows/*.yml"]

[keys.vendor]
shared = { variable = "VENDOR_TOKEN", files = [".env.test", ".env.github.ci", ".env.github.cd"], needs = { base = "VENDOR_BASE_URL" } }

[keys.vendor.provider]
type = "by-hand"
service = "Vendor API"
issued_by = "the vendor issues the token of the test tenant"
ended_by = "have the vendor end the earlier token"

[keys.vendor.try]
type = "http"
url = "{base}/estates"
bearer = "token"
headers = { Accept = "application/ld+json, application/json" }
hosts = ["test.api.example.com", "demo.api.example.com"]

[keys.openrouter]
base = "example-sdk-review"
provider = { type = "openrouter", connection = "openrouter", guardrail = "review" }
targets = [{ file = ".env.github.pr-review", variable = "OPENROUTER_KEY" }]
```

ARCHITECTURE §5.2's example has a guardrail and no `settings.name`; task 5.1 adds `name = "example-sdk"` and proves
the example loads through `table.parse`.

### 16. Tests (TESTING §1, §2)

Every test carries the `unit` marker, holds no credential and starts no network call. A test hands its fakes in
through `Seams` (a `conftest.py` fixture) and 01's constructors and patches nothing of the package: `runner` answers
one fake that records each call (its arguments, its stdin, its `cwd`) and answers `git rev-parse`, `git check-ignore`
and `gh`; `ask` a fake fed answers in the shape the try's own table states or, for OpenRouter's `GET /key`,
VENDOR-FACTS §6; `keychain` answers a fake `Keychain`; the terminal is 01's `Terminal` fake
of `sys.stdin` and `input`, and the process's environment variables are set with `monkeypatch.setenv` (01's
testing/unit-tests allows both). A tree a test needs (table, templates, workflows, Makefile, value files with
generated values, a module of the repository) is written under `tmp_path`; a test that imports from it prepends the
root with `monkeypatch.syspath_prepend` and drops the modules it imported from `sys.modules` afterwards. Such a module
is named `repo_tries` or `repo_stores`, never `scripts.*` (the owner's decision, 2026-12-19): by the time such a test
runs, `sys.modules["scripts"]` is this repository's `scripts` package (Context, the gate), so
`importlib.import_module("scripts.key_tries")` would search that package's `__path__` and never the root under
`tmp_path`, and the cases that need an import would fail on the cannot-import line. *Rejected:* removing `scripts`
and every `scripts.*` from `sys.modules` in each such test: it works, but every such test must remember it, where a
name the repository lacks needs nothing.

Every scenario whose THEN names a `keyrotator:` line on stderr or an exit status is tested through `cli.main`, in a
task at or after the one that adds `cli.main` (2.2). The test that a step without a terminal reads nothing gives the
table a real root and sets every value file and the ledger to mode 000: a read before the guard would end in
`stopped by PermissionError` instead of the guard's one line. A ported test keeps its name and assertion; the tests
of the CLI are new.

### 17. Two pull requests (AGENTS.md "Branch & Git Workflow")

The change is about 1,500 lines of package code; lint alone (13 checks, the YAML and Makefile readers, `check-ignore`)
is about a third, nothing in the table or the CLI depends on it, and PyYAML serves it alone. So it lands in two pull
requests, each one review: **PR 1** (`Part of MAX-6`): the blocks copied from 01 checked again (Decision 18),
pydantic, the table with its seams and the clock, the `http` try, `python` references, discovery, the console script
and the dispatcher's lazy Config, the consumer tables, their documents (tasks 1.1 to 5.2). **PR 2**
(`Closes MAX-6`): PyYAML, the dispatcher's `lint`, `keyrotator lint`, the whole-repository test, lint's documents
(tasks 6.1 to 8.2). PR 2 starts from `main` once PR 1 is merged; the change is archived after PR 2.

*Rejected:* one pull request (several times the review budget for one paid review); lint as its own change (its
requirements are planned here and its CLI word is the dispatcher's; a split change would re-plan both).

### 18. The blocks copied from 01 are copied again at apply time (the owner's rule, 2026-12-19)

This change MODIFIES two requirements that 01 adds: core/steps "The commands are run by their word" and
testing/unit-tests "Every test of the key tool is ported under its name". A MODIFIED block replaces the requirement
whole when the change is archived, so each block here is 01's full text with this change's edit in it. 01 is not
archived and is still being revised; a block copied from an earlier draft of 01 would bring back, on archive, a
sentence 01 has since changed. So task 1.1, before any code, holds each block against 01's merged text
(`openspec/specs/<capability>/spec.md` where 01 is archived, else `openspec/changes/01-core-port/specs/` on `main`)
and carries any difference in, keeping only this change's edit. The blocks were last copied from 01's text on disk on
2026-12-19, after 01's second-round revision: core/steps is unchanged against the earlier copy, testing/unit-tests is
copied for the first time. A difference changes the plan, so `make specs` names the stale review record and the critic
reviews the plan again before task 1.2.

*Rejected:* copying once when the plan is written: 01 changed twice after 02 was first planned. Waiting for 01's
archive: 02 starts once 01 is on `main`, and nothing makes the archive come first.

## External calls and vendor facts

No fact this change needs is in `docs/VENDOR-FACTS.md` yet; the task that first relies on one adds it with its source
in the same commit: a section "Git" (`rev-parse` in 2.2, `check-ignore` and `--show-toplevel` in 6.3), a section
"OAuth 2.0 error answers" (2.3), and §7 GitHub's workflow syntax and contexts (6.5). The two new sections take the
next free numbers when they are written (01 adds a keychain section too).

| Call or input | Fact used | Source |
|---|---|---|
| `git rev-parse --path-format=absolute --git-common-dir` | `--git-common-dir` shows `$GIT_COMMON_DIR` if defined, else `$GIT_DIR`; `--path-format=absolute` prints it absolute and canonical (`--git-common-dir` is among the options it modifies) | https://git-scm.com/docs/git-rev-parse |
| `git rev-parse --show-toplevel` | shows the (by default absolute) path of the top-level directory of the working tree; without a working tree it reports an error; outside a repository most options give a fatal error | https://git-scm.com/docs/git-rev-parse |
| `git -C <root> check-ignore -z --verbose --non-matching --stdin` | exit 0 one or more paths ignored, 1 none, 128 fatal; `-z` with `--stdin` reads NUL-separated paths and writes `<source> NUL <linenum> NUL <pattern> NUL <pathname> NUL`; a pattern keeps its `!`; with `--non-matching` a path matching nothing has every field but the path empty; tracked files are not shown | https://git-scm.com/docs/git-check-ignore |
| a workflow's `jobs.<job_id>.environment` | the environment's `name` alone, or an object with `name` and `url`; `name` can be an expression | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idenvironment |
| `secrets.<NAME>`, `vars.<NAME>` in a workflow | `secrets` holds the secrets available to a run, and `GITHUB_TOKEN` is always in it; `vars` holds the variables of the organization, repository and environment | https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#secrets-context, #vars-context |
| an OAuth `error` in an `http` try's answer | a single ASCII code (`invalid_request`, `invalid_client`, `invalid_grant`, `unauthorized_client`, `unsupported_grant_type`, `invalid_scope`), sent with 400 unless specified otherwise | https://www.rfc-editor.org/rfc/rfc6749#section-5.2 |
| the `openrouter` try: `GET https://openrouter.ai/api/v1/key` with the key | VENDOR-FACTS §6 (`GET /key`, `is_management_key`), through 01's `OpenRouterTry` | as cited there |
| an `http` try's request | the repository's table states it for the repository's own service; keyrotator adds no shape | the table |

GitHub, OpenRouter and the keychain are otherwise reached only through 01's steps, as 01 plans them.

## Libraries

| Library | Used for | Verified |
|---|---|---|
| Pydantic v2 | the table's models and errors; strict mode's conversions | context7 `/pydantic/pydantic` and a scratch run of Pydantic 2.14.1 (Decision 1) |
| PyYAML | `yaml.safe_load` of workflows (PR 2) | context7 `/yaml/pyyaml` (Decision 13) |
| `tomllib` | reading the table | standard library; its error sentence checked on Python 3.13.14 (Decision 3) |
| `importlib`, `urllib.parse`, `datetime`, `time` | `python` references; percent-encoding; `SystemClock` (`datetime.now(UTC)`, `time.sleep`) | standard library |

## Risks / Trade-offs

- [01's implementation renames a part this plan names] → the binding follows 01's merged code; no requirement here
  names a Python identifier of 01.
- [Pydantic changes a message] → the tests pin `Field required` and `Extra inputs are not permitted`; `uv.lock`
  pins the version, and a bump that changes one fails those tests first.
- [A Python try in a worktree runs the main checkout's module] → the table of the steps and its Python come from one
  checkout, the root; Decision 9 says so, and ADOPTING.md (12) repeats it.
- [The steps read the main checkout's table while lint reads the branch's] → intended: the steps act on the value
  files of the main checkout; lint proves the tracked files a pull request changes. ADOPTING.md (12) says so.
- [A repository with a `python` provider or store cannot run a step under `uvx`] → it has Python by definition and
  runs `uv run keyrotator`; the one line says so, and lint runs either way.
- [A string a person writes trips `KEY_SHAPES`] → the line names the path; the text is reworded.
- [A service other than an OAuth token endpoint puts free text into `error`] → every known key's shape in it is
  printed as `[key]` (Decision 8); any other text is printed as the service gave it.
- [PyYAML reads YAML 1.1, so `on:` becomes `True`] → lint reads only `jobs` and the strings of every scope.
- [`check-ignore` with many paths] → one process for all of them; the paths go on stdin, not the command line.
- [01's tests' helper changes twice, in PR 1 and PR 2] → the helper alone; the five ported tests keep their names and
  assertions.
- [OQ-2 makes 01's default keychain `SecurityKeychain(run)`] → `Seams.keychain` then takes the table's `run`, as
  `default_keychain` will; `build` makes the runner before the keychain (step 2 before step 3), so the order holds.

## Migration Plan

Nothing in this repository migrates. Each consumer's adoption change (ARCHITECTURE §11, D6) writes its
`keyrotator.toml` with `[settings] name`, deletes `scripts/key_tool.py`, `test_key_tool.py` and `test_key_table.py`,
points its `make keys-*` targets at `keyrotator` and runs `keyrotator lint` in CI; ADOPTING.md (12) walks it.

Decision-log entries (PyYAML, `tries.py` and §5.2's sub-tables are already in ARCHITECTURE): task 5.1 writes
`configure`'s `commands` dropped; `targets` and `envs` start `git`; an interrupt exits 130; `python` providers and
stores imported when the Config is built, tries at their first call; `settings.name` has no default and a table with a
guardrail names it; the clock is a fourth seam (06's design, added by this change for 06's stores). Task 8.1 writes:
lint reads the working tree, the steps the main checkout (§5.1).

## Open Questions

None blocks a task; each has the decision this change takes until it is answered.

- **Q2.** Settled in ARCHITECTURE §2/§3: a connection is read from the keychain, or from a key of the table
  (`from_key`). This change builds the keychain form (the OpenRouter connection); 05 defines `from_key`'s field on its
  own Deploybase connection model and its ADDED requirement. 05's design still says 02 accepts `from_key` in the
  schema, which this change no longer does.
- **Q3.** The Dependabot secrets in lint's workflow checks: a run Dependabot starts reads them as `secrets.<NAME>` in
  a job without an environment, which "a secret is read from an environment alone" reports. No SDK has such a place;
  res-microservices' adoption brings the rule and its GitHub source.
- **Q4.** Which helpers a repository's Python try imports: settled by 01 Decision 17 (`Failure`, `Answer`, `secure`,
  `refused`, `basic`, `said`, `soon`, `ask` from `keyrotator`); this change hands a `python` try its roles and `args`
  alone.
