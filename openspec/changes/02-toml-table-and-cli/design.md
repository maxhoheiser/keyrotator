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
- **`main_checkout`**: `ROTATE_KEYS_ROOT`, else the parent of `git rev-parse --path-format=absolute --git-common-dir`.

**What 01 delivers** (ARCHITECTURE §3 to §6; 01 is planned in parallel, so this change builds on that contract and
on no file of 01's):

- A1. `keyrotator.model`: the frozen dataclasses of §4, `Place`, `Key`, `Target`, `Probe`, `Settings`, `Config`,
  with the key tool's fields. The connectors keep their fields: `ByHand(service, attempt, role, made, ended, cost)`,
  `MadeHere(owner, least, cost, ended)`, `Guardrail(name, limit, models)`, `OpenRouterKey(guardrail, …)` with the
  workspace and connection of the table, `GitHubStore(flag, name, production)`, and the OpenRouter connection of §6
  made from a workspace and a keychain item (`service`, `account`).
- A2. `keyrotator.steps.COMMANDS`: each of the thirteen words mapped to a function `(config, words) -> int` that
  carries the key tool's word layer (`flagged`, `select`, `split`, `places_of`, `closing`) and its terminal guard;
  §3 lists `cycle` among the steps, and `cycle` runs commands, not single keys.
- A3. The seams of TESTING §1, `safety.run`, `safety.ask` and `connections.Keychain`, and `safety.secure`,
  `safety.refused`, `safety.KEY_SHAPES`, `safety.CREDENTIAL` and `Failure`; and of the value files `names_of`,
  `kinds`, `filled` and the template of a place.

Where 01 lands another name, the implementer binds to it; no requirement here changes (Open question Q1).

## Goals / Non-Goals

**Goals:**
- Each of the four SDK tables written as `keyrotator.toml`, with Python only where a try needs a library of the
  repository (Decision 14).
- The key tool's command line contract under the name `keyrotator`, renamed where Decision 13 lists it and nowhere
  else.
- `keyrotator lint` doing what the 17 tests of `test_key_table.py` do, for any repository.
- A registry of types that 05 to 08 extend with one entry model each.

**Non-Goals:**
- res-microservices' table: its Neon, Gemini, Logfire and Scalingo types are 06's and 08's, its probes' tries are
  `python` references, and the key tool's `by_hand(name, provider, variable, holders)` helper gets no TOML form: a
  table writes one `[keys.<name>-<holder>]` per holder.
- Help per command, a `[commands]` section (no consumer passes `commands`), a JSON body for the `http` try, any
  store or provider type beyond GitHub, by hand, made here and OpenRouter.
- This repository's own table and the CI step that runs `lint` (11); README usage and ADOPTING.md (12).

## Decisions

### 1. Pydantic models, one per kind of entry, strict and closed (ARCHITECTURE §5.3, D8, §9)

`keyrotator/table.py` holds one model per section and entry: `Table` (the root), `SettingsEntry`, `PlaceEntry`,
`KeyEntry`, `TargetEntry`, `SharedEntry`, `GuardrailEntry`, `ProbeEntry`, one model per built-in `type` of a
provider, store, try and connection, and `PythonEntry`. Every model has
`ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)`. A section that holds several kinds is a union
on `type`, `Annotated[A | B | …, Field(discriminator="type")]`, each member with `type: Literal["…"]`. The TOML key
`try` is the field `try_` with `Field(alias="try")`; errors name it `try`, because `loc_by_alias` defaults to true.

Verified with context7 (`/pydantic/pydantic`): `extra="forbid"` raises `extra_forbidden`; `strict` is a `ConfigDict`
key (default false) and refuses `"90"` for an `int`; a discriminated union validates only the member its tag names,
puts the tag into the error's `loc` (`pet.dog.barks`) and raises `union_tag_invalid` for an unknown tag and
`union_tag_not_found` without one; `ValidationError.errors(include_input=False)` leaves the input out of each error;
`hide_input_in_errors` and `loc_by_alias` are `ConfigDict` keys (defaults false and true).

*Rejected:* dataclasses with checks by hand, which rewrite what Pydantic's paths give (D8 chose Pydantic for that);
lax mode, which takes a quoted `"90"` for 90.

### 2. Two passes: the shape, then the references (ARCHITECTURE §5.3)

`table.parse(text, root) -> Table` runs both passes, and `table.build(table, root) -> Config` makes the `Config`;
`lint` takes both, since `called_in` and `settings.name` are read by it alone. Pass 1 is
`Table.model_validate(tomllib.loads(text))`. Pass 2 runs only on a table whose shape passed and checks
what needs the whole table: a target's file against the places, a provider's connection and guardrail, a try's
roles against the needs of its key's targets or the uses of its probe, the word rules, one key per file and
variable, the template rule of a place, the paths inside the root, the strings that look like a key. It yields
`(path, sentence)` in the table's order. Both passes end in one `TableError(Failure)` holding every line.

*Rejected:* a `model_validator` on the root, whose error's `loc` is the root and loses the path.

### 3. The error line (ARCHITECTURE §5.3)

Each line is `<path>: <message>`; the CLI prints `keyrotator: <table>: <line>`, the table as a path relative to the
root where it lies under it, else as given. The path joins the error's `loc` with dots. A segment that is the
`type` of the input mapping at that point and no key of it is the tag Pydantic adds, and is left out, so the path is
`keys.vendor.provider.service` and not `keys.vendor.provider.by-hand.service`. The message is the error's `msg` from
`errors(include_input=False, include_url=False)`. A file the TOML decoder refuses gives one line, the decoder's
sentence, which names a line and a column and no text of the file (`Invalid value (at line 2, column 5)`, checked
with `tomllib` on Python 3.13.14).

*Rejected:* `str(ValidationError)`, which prints each `input_value`.

### 4. The schema (ARCHITECTURE §4, §5.2)

Names: a place or key is `[a-z0-9][a-z0-9-]*`, a variable `[A-Z][A-Z0-9_]*` (the key tool's `NAME`), a role
`[a-z][a-z0-9_]*` (a keyword argument of a try), a `ref` `<dotted module>:<identifier>`. A path of the table is
relative, stays inside the root (no `..`, not absolute) and is resolved against it.

| Section | Field | TOML | Default | Becomes |
|---|---|---|---|---|
| `[settings]` | `max_age_days` | integer ≥ 1 | 90 | `Settings.max_age_days` |
| | `expiry_warning_days` | integer ≥ 0 | 14 | `Settings.expiry_warning_days` |
| | `templates` | path | `"env.examples"` | `Settings.templates` |
| | `ledger` | path | `".env.keys.json"` | `Settings.ledger` |
| | `extra_paths` | array of strings | `[]` | `Settings.extra_paths` (added to `PATH`) |
| | `name` | string | the root directory's name | read by `lint` alone (core/lint) |
| `[connections.<n>]` | `type = "openrouter"`, `workspace`, `keychain = { service, account }` | | | the OpenRouter connection (A1) |
| `[places.<n>]` | `file` | path | required | `Place(name, file, store, template)` |
| | `template` | file name in `templates` | `env.example.<x>` for `.env.<x>`; required otherwise | |
| | `store` | `{ type = "github", environment? \| app = "dependabot", production = false }` or `python` | none | `GitHubStore("--env", env)`, `GitHubStore()`, `GitHubStore("--app", "dependabot")` |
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
| provider | `by-hand`: `service`, `issued_by`, `ended_by = ""` | | | `ByHand(service, attempt, role, made=issued_by, ended=ended_by, cost)` |
| | `made-here`: `owner`, `min_length` (≥ 1), `cost`, `ended_by` | | all required | `MadeHere(owner, least=min_length, cost, ended=ended_by)` |
| | `openrouter`: `connection`, `guardrail` | names in the table | required | `OpenRouterKey` (A1) |
| try | `http` (Decision 7), `openrouter`, `python`; each with `role` and `cost = ""` | | | |
| `[probes.<n>]` | `uses` (≥ 1), `also`, `try` (no `role`, no `cost`) | | | `Probe(name, attempt, uses, also)` |
| `[stand_ins]` | `<file of a place> = [<variable>, …]` | | `{}` | `Config.stand_ins` (frozensets) |
| `[not_tried]` | `'<regular expression>' = "<why>"` | literal-string keys, so `\w` needs no escape | `{}` | `Config.not_tried` |
| `[environment]` | `<VARIABLE> = "<value>"` | | `{}` | `Config.environment` |

A `python` entry is `{ type = "python", ref, args = {} }`, `args` a table of strings, integers, booleans and arrays
of strings. The table needs at least one place. Places, keys, probes and their targets keep the table's order, which
`tomllib` keeps (dicts in document order).

### 5. The registry of built-in types (ARCHITECTURE §5.3, §5.4, §6)

The registry is the four unions of Decision 1: providers `by-hand`, `made-here`, `openrouter`, `python`; stores
`github`, `python`; tries `http`, `openrouter`, `python`; connections `openrouter`. Each entry model has
`build(context) -> object`, the connector it stands for, and imports its connector module inside `build`, so the
table module imports no connector and a type of an extra (08) validates where its extra is missing; using it then
fails with one line naming the extra. 05 to 08 each add one entry model, its union member and an ADDED requirement of
`core/table`. `union_tag_invalid`'s message lists the known tags, which is the error of an unknown `type`.

*Rejected:* a dictionary from which the unions are built at run time: mypy strict with `disallow_any_explicit`
cannot check it. Entry points for third-party types: no third party adds one, and D3 gives a repository `python`.

### 6. A by-hand key's try (ARCHITECTURE §5.2, §6)

The TOML puts `try` beside `provider` on the key, as §5.2 does. Its `role` and `cost` become `ByHand.role` and
`ByHand.cost`; the try object built from it holds the request alone. So idwell-sdk's two keys, whose tries are the
same request and differ in their role (`password`, `secret`), build equal try objects, and the key tool's `once`
(one try per process for the same call and arguments) makes one sign-in for both, as their shared `try_idwell` did.
`role` defaults to the role `bearer` or `header` names; the `openrouter` try's default is `key`; a `python` try and
an `http` try with `basic` or none name it. A probe's try takes no `role` or `cost`, since `Probe` has neither.

*Rejected:* `role` on the try object: two keys of one sign-in would make two requests.

### 7. The `http` try (ARCHITECTURE §5.2, §9)

`keyrotator/tries.py` holds `HttpTry`, a frozen, hashable dataclass called with the roles as keyword arguments like
every try. Its fields, from the TOML: `method` (`GET` default, `POST`), `url`, at most one of `bearer` (a role),
`header = { name, role }` and `basic = [<user role>, <password role>]` (two roles), `headers` (constant), `form` (POST alone,
values with `{role}`), `expect` (statuses, default `[200]`), `hosts`; and `service`, set by the loader from the
by-hand provider's `service` or the probe's name.

- **The URL.** A template whose start is `{role}` takes that value as a base URL through `safety.secure(base,
  hosts)`, the key tool's rule: `https` only, no user before the host, query and fragment dropped, the host among
  `hosts`, else a `Failure` before any request. Such a template requires `hosts`. Every other placeholder is
  percent-encoded with nothing kept (`urllib.parse.quote(value, safe="")`). A template without a leading placeholder
  starts with `https://` and takes no `hosts`. Braces that are no placeholder are refused.
- **The request** goes through `safety.ask`, which follows no redirect (§9): a 3xx is an answer, and fails unless
  `expect`ed. `bearer` sends `Authorization: Bearer <value>`, `header` `<name>: <value>`, `basic`
  `Authorization: Basic <base64 of user:password>` (the key tool's `basic`), `headers` as given, `form` url-encoded.
- **The answer.** A status in `expect`: `"<service> answers <status>"`. Another: `Failure("<service> answers
  <status>")`, with ` (<word>)` where the JSON body's `error` matches `[a-z_]{1,40}`, the OAuth error codes of
  RFC 6749 §5.2 and the rule of idwell-sdk's try. No answer: `Failure("<service> did not answer")`, the key tool's
  `refused`.
- **The roles** (pass 2): every placeholder and auth role is the key's `role` or a `needs` of every target (for a
  probe, a key of `uses`); an `also` role, which a file may leave empty, cannot be named. The key's role appears in
  the auth fields or the form, never in the URL; a probe's role whose variable matches `CREDENTIAL` never in the URL.

*Rejected:* a sentence per status (leikom-sdk's 403 "knows the token and refuses it the estates"): one repository's
wording, where `answers 403` says the same; a JSON body: no try of the four sends one; `hosts` optional: a typed or
swapped base URL would send the key to any host over TLS.

### 8. Python of the repository (ARCHITECTURE §5.4, §10)

The root goes first on `sys.path` before the first import, so `scripts.key_tries` is the root's and not an installed
package of the same name. A `python` provider or store is imported and built (`<name>(**args)`) when the table loads;
a `python` try is a `PythonTry(ref, path, root, args)` that imports on its first call and passes `args` beside the
roles (arrays as tuples, so the arguments stay hashable for `once`). An `ImportError` becomes one `Failure`: `<path>
names <ref>, which this environment cannot import (<module>): run `uv run keyrotator` in the repository's own
environment; under uvx a table can name no Python`. A missing name, or a provider or store without the method names
of its §6 protocol, is one `Failure` naming the `ref`; a try that is not callable likewise.

*Rejected:* importing every reference at load: `targets`, `envs` and `lint` of post-dualezustellung-sdk and
leikom-rpa, whose tries are Python, would fail under `uvx`. Importing providers and stores lazily too: `targets` and
`envs` print a store's label and `list` a provider's scope, and no consumer has a provider or store in Python once
05 to 08 port res-microservices'. Importing from the current worktree: the table comes from the root (§5.1), and its
Python with it.

### 9. The table holds no value (ARCHITECTURE §5.3, §2)

Pass 2 refuses every string that matches `KEY_SHAPES` anywhere in the table; a name of `headers`, `args` or
`environment` that matches `CREDENTIAL` once upper-cased with `-` read as `_` (so `X-Api-Key` is `X_API_KEY`); a
`form` field of such a name whose value is more than `{role}`
placeholders; and `Authorization` in `headers`. The line names the path, never the string. `extra="forbid"` alone
does not suffice: these four are free mappings.

### 10. Finding the table (ARCHITECTURE §5.1)

`table.find(argv_config, environ) -> (root, path)`: the root is `KEYROTATOR_ROOT`, else the parent of `git
rev-parse --path-format=absolute --git-common-dir`, run through `safety.run`; the table is `--config`, else
`KEYROTATOR_CONFIG` (both relative to the working directory), else `<root>/keyrotator.toml`. A failing `git` gives
`keyrotator runs inside a git checkout, or with KEYROTATOR_ROOT naming its main checkout`; a missing table
`no keyrotator.toml at <root>; write one (ARCHITECTURE §5) or name it with --config`. `KEYROTATOR_ROOT` replaces
`ROTATE_KEYS_ROOT`. `targets` and `envs` therefore start one `git` where the key tool's started none (decision-log
entry); they still open no value file and call no store.

*Rejected:* taking the root from the directory of a `--config` table: a table in a worktree would lose the main
checkout's value files.

### 11. The console script (ARCHITECTURE §2, §3)

`[project.scripts] keyrotator = "keyrotator.cli:main"`. `main(argv=None) -> int` reads global options while the
word is `--config <file>`, `--config=<file>`, `--help` or `--version`; the next word is the command, and every word
after it goes to the command untouched, so a flag anywhere among them meets the command's own rule. An unknown
command, no command or `--config` without a file: the usage line, exit 2. Then the table is found and loaded, and
`COMMANDS[word](config, words)` runs, `COMMANDS` being 01's thirteen and `lint`. `main` keeps the key tool's two
handlers under the prefix `keyrotator:` and adds a third: a `KeyboardInterrupt` prints `keyrotator: interrupted` and
returns 130, the shell's status for SIGINT, instead of a traceback (decision-log entry). `--help` prints:

```
usage: keyrotator [--config <file>] targets|list|validate|rotate|check|push|verify|prune|cycle|envs|update|align|guardrails|lint [<key>|<place> ...]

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

  --config <file>  the table; default KEYROTATOR_CONFIG, else keyrotator.toml at the root of the main checkout
  --help, --version
```

*Rejected:* `argparse`, which prints its own usage and exits 2 for an unknown flag where the key tool exits 1 with
its sentence, and parses `--force` itself; click and typer, a dependency for the same loss.

### 12. `keyrotator lint` (ARCHITECTURE §8)

`keyrotator/lint.py`: `lint(config, table, root) -> list[Finding]`, one function per check, each yielding
`Finding(file, sentence)`; the command prints them and ends with the key tool's `closing("lint", …, onward=False)`.
What `test_key_table.py` checks, and where it goes:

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
  `problem_mark`). As in the test: the document without `jobs` is the scope of no environment; each job's scope is
  its `environment`, a string or the `name` of a mapping (GitHub workflow syntax); every string of a scope is searched
  with `\b(secrets|vars)\.([A-Z][A-Z0-9_]*)`; `GITHUB_TOKEN` is left out (GitHub: always in `secrets`). An
  environment holding `${{` is a finding. A workflow that is not YAML is a finding naming the problem and its line.
- **Kinds of line** (`# secret`, `# variable`) are GitHub's distinction, so those checks cover places whose store is
  a GitHub environment or the repository variables; 05 to 07 decide for their stores. A place of the Dependabot
  secrets takes part in no workflow check (Q3).
- **git**: one `git -C <root> check-ignore -z --verbose --non-matching --stdin`, the paths on stdin, through
  `safety.run` with the exit statuses 0 and 1 accepted (the one keyword this change adds to `run`). A path is ignored
  where its record's pattern is not empty and does not begin with `!`; a path without a record, as a tracked file
  has, is not.
- **The Makefile**: rule lines `^<targets>:` that are not `:=`, `::=` or `=` assignments, `$(NAME)` expanded from
  `NAME :=` / `NAME =` lines with their `\` continuations joined, special targets (`.PHONY`) skipped. It is never run.
- **Models**: each guardrail's `called_in` globs under the root; a match whose name begins with `.env`, a place's
  file or the ledger is never opened. A model is named where its id occurs in a file; a file's references are
  `\bopenrouter/([A-Za-z0-9._-]+/[A-Za-z0-9._:-]+)`, PR Agent's spelling the test reads.
- **The repository's name** is `settings.name`, by default the root directory's name.

*Rejected:* parsing YAML by indentation (wrong for flow mappings and anchors); a `[lint]` extra (every consumer's CI
would install it, through `uvx --from 'keyrotator[lint] @ git+…'`); `make -pn` (runs the Makefile's `$(shell)`
calls and includes).

### 13. What is renamed or dropped against the key tool

`python -m scripts.rotate_keys` → `keyrotator`; the usage line gains `[--config <file>]` and `lint`; the prefix
`rotate_keys:` → `keyrotator:`; `ROTATE_KEYS_ROOT` → `KEYROTATOR_ROOT`; `configure(…)` → `keyrotator.toml`,
without `commands`; a repository's `try_*` function → an `http` try or a `python` reference; the 403 sentence of
leikom-sdk's try → `answers 403`; an interrupt → one line and 130. ADOPTING.md (12) lists them.

### 14. The four tables in TOML (ARCHITECTURE §11)

| Repository | Plain TOML | Needs `python` |
|---|---|---|
| leikom-sdk | four places (`.env.test`; environments `ci`, `cd`, `pr-review`); `leikom`: by hand, shared over three files, `http` try GET `{base}/estates`, `bearer = "token"`, `Accept` header, two hosts; `openrouter`: key, guardrail, connection | nothing |
| idwell-sdk | five places (with the repository variables); `idwell-password` and `idwell-client`: by hand, shared over three files, the same `http` try POST `{base}/api/oauth/token/`, `basic = ["client", "secret"]`, `form = { grant_type = "password", username = "{username}", password = "{password}" }`, one host, roles `password` and `secret`, `needs` the other four lines (the key tool's `beside_of`); `openrouter` | nothing; the OAuth error word is built in (Decision 7) |
| post-dualezustellung-sdk | five places; `post-client`: by hand, `shared` with `ident`, `needs` (certificate, tenant, user) and `also` (the key's password) over three files; `not_tried` for the key's password; `openrouter` | the try (`ref = "scripts.key_tries:try_client"`, `role = "key"`): it builds a TLS context with the SDK's loader and reads the certificate's end with `cryptography` |
| leikom-rpa | four places, `.env` with `template = "env.example.local"`; `rpa-local`, `rpa-ci`, `rpa-restricted-local`, `rpa-restricted-ci`: by hand, shared, one try; `browserbase-local`, `browserbase-ci`: `http` try GET of the vendor's project by `{project}` under a literal `https://` URL, the key in the vendor's own header (`header = { name, role = "key" }`); `openrouter` | the web sign-in try (`ref = "scripts.key_tries:try_sign_in"`, `role = "password"`, its `cost`): Playwright through the library |

leikom-sdk's table as the fixture `tests/unit/fixtures/tables/example-sdk.toml`, in neutral names (task 6.1):

```toml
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

ARCHITECTURE §5.2's first example spread one inline table over two lines, which TOML 1.0 and `tomllib` refuse
("Invalid initial character for a key part", checked on Python 3.13.14); the planning pull request rewrote it in
sub-tables, as above.

### 15. Tests (TESTING §1, §2)

Every test carries the `unit` marker, holds no credential and starts no network call: `git` is a fake of
`safety.run`, a service a fake of `safety.ask` fed answers in the shape the try's own table states or, for
OpenRouter's `GET /key`, VENDOR-FACTS §6. A tree a test needs (table, templates, workflows, Makefile, value files
with generated values, a module of the repository) is written under `tmp_path`; `sys.path` and `sys.modules` are
restored after a test that imports from it. A ported test keeps its name and assertion; the assertions on the prefix
and the usage line change with Decision 13, and `test_the_two_tables_are_printed_and_nothing_is_read_or_called`
allows the one `git rev-parse` of Decision 10.

## External calls and vendor facts

No fact this change needs is in `docs/VENDOR-FACTS.md` yet; the task that first relies on one adds it with its
source in the same commit (2.2 RFC 6749, 4.1 `check-ignore`, 4.3 the workflow syntax and contexts, 5.1 `rev-parse`).

| Call or input | Fact used | Source |
|---|---|---|
| `git rev-parse --path-format=absolute --git-common-dir` | `--git-common-dir` shows `$GIT_COMMON_DIR` if defined, else `$GIT_DIR`; `--path-format=absolute` prints it absolute and canonical | https://git-scm.com/docs/git-rev-parse |
| `git -C <root> check-ignore -z --verbose --non-matching --stdin` | exit 0 one or more paths ignored, 1 none, 128 fatal; `-z` with `--stdin` reads NUL-separated paths and writes `<source> NUL <linenum> NUL <pattern> NUL <pathname> NUL`; a pattern keeps its `!`; with `--non-matching` a path matching nothing has every field but the path empty; tracked files are not shown | https://git-scm.com/docs/git-check-ignore |
| a workflow's `jobs.<job_id>.environment` | the environment's `name` alone, or an object with `name` and `url`; `name` can be an expression | https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idenvironment |
| `secrets.<NAME>`, `vars.<NAME>` in a workflow | `secrets` holds the secrets available to a run, and `GITHUB_TOKEN` is always in it; `vars` holds the variables of the organization, repository and environment | https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#secrets-context, #vars-context |
| an OAuth `error` in an `http` try's answer | a single ASCII code (`invalid_request`, `invalid_client`, `invalid_grant`, `unauthorized_client`, `unsupported_grant_type`, `invalid_scope`), sent with 400 unless specified otherwise | https://www.rfc-editor.org/rfc/rfc6749#section-5.2 |
| the `openrouter` try: `GET https://openrouter.ai/api/v1/key` with the key | VENDOR-FACTS §6 (`GET /key`, `is_management_key`) | as cited there |
| an `http` try's request | the repository's table states it for the repository's own service; keyrotator adds no shape | the table |

GitHub, OpenRouter and the keychain are otherwise reached only through 01's steps, as 01 plans them.

## Libraries

| Library | Used for | Verified |
|---|---|---|
| Pydantic v2 | the table's models and errors | context7 `/pydantic/pydantic` (Decision 1) |
| PyYAML | `yaml.safe_load` of workflows | context7 `/yaml/pyyaml` (Decision 12) |
| `tomllib` | reading the table | standard library; its error sentence checked on Python 3.13.14 (Decision 3) |
| `importlib`, `urllib.parse` | `python` references; percent-encoding | standard library |

## Risks / Trade-offs

- [01 lands other names than A1 to A3] → bind to them; the specs do not change (Q1).
- [Pydantic changes a message] → the tests pin `Field required` and `Extra inputs are not permitted`; `uv.lock`
  pins the version, and a bump that changes one fails those tests first.
- [A Python try in a worktree runs the main checkout's module] → the table and its Python come from one checkout,
  the root; Decision 8 says so, and ADOPTING.md (12) repeats it.
- [A repository with a `python` provider or store cannot run any command under `uvx`] → it has Python by
  definition and runs `uv run keyrotator`; the one line says so.
- [A string a person writes trips `KEY_SHAPES`] → the line names the path; the text is reworded.
- [PyYAML reads YAML 1.1, so `on:` becomes `True`] → lint reads only `jobs` and the strings of every scope.
- [`check-ignore` with many paths] → one process for all of them; the paths go on stdin, not the command line.

## Migration Plan

Nothing in this repository migrates. Each consumer's adoption change (ARCHITECTURE §11, D6) writes its
`keyrotator.toml`, deletes `scripts/key_tool.py`, `test_key_tool.py` and `test_key_table.py`, points its `make
keys-*` targets at `keyrotator` and runs `keyrotator lint` in CI; ADOPTING.md (12) walks it.

Decision-log entries task 7.1 writes (PyYAML, `tries.py` and §5.2's sub-tables are already in ARCHITECTURE):
`configure`'s `commands` dropped; `targets` and `envs` start `git`; an interrupt exits 130;
`python` providers and stores imported at load, tries at their first call.

## Open Questions

None blocks a task; each has the decision this change takes until it is answered.

- **Q1.** The names 01 gives the commands, the model fields and the seams (A1 to A3). Settled by 01's merged plan;
  the binding follows it.
- **Q2.** Settled in ARCHITECTURE §2/§3 by the planning pull request: a connection is read from the keychain, or,
  where the same credential is also a key of the table, from that key's line (`from_key`). This change builds the
  keychain form and accepts `from_key` in the schema; 05 (the Deploybase Member key) is the first to use it.
- **Q3.** The Dependabot secrets in lint's workflow checks: a run Dependabot starts reads them as `secrets.<NAME>` in
  a job without an environment, which "a secret is read from an environment alone" reports. No SDK has such a place;
  res-microservices' adoption brings the rule and its GitHub source.
- **Q4.** Which helpers a repository's Python try imports besides `keyrotator.Failure` (§3): leikom-rpa's sign-in
  uses `secure`, post-dualezustellung-sdk's `soon`. Decided by 01's public API and written into ADOPTING.md (12).
