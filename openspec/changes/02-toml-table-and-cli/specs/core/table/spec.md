# Spec Delta

## Purpose

`keyrotator.toml` describes one repository's places, keys, connections, guardrails and probes, and loads, validated as a whole and holding no value, into the `Config` every step reads (ARCHITECTURE §5).

## ADDED Requirements

### Requirement: The table is found at the root of the main checkout
The root SHALL be `KEYROTATOR_ROOT`, else the parent of the directory `git rev-parse --path-format=absolute --git-common-dir` prints. The table SHALL be the file `--config` names, else the one `KEYROTATOR_CONFIG` names, else `keyrotator.toml` at the root. A root that cannot be found or a table that does not exist SHALL end the command with one line and exit 1 before anything else is read.

#### Scenario: From a worktree
- **WHEN** `keyrotator envs` runs in a worktree whose git common directory is `<main>/.git`, with `KEYROTATOR_ROOT`, `KEYROTATOR_CONFIG` and `--config` unset
- **THEN** it reads `<main>/keyrotator.toml` and prints the places of that table

#### Scenario: A table named on the command line
- **WHEN** `keyrotator --config other.toml envs` runs while `KEYROTATOR_CONFIG` names a third file
- **THEN** `other.toml` is read, and the root is still the main checkout

#### Scenario: The root named
- **WHEN** `KEYROTATOR_ROOT` names a directory holding a `keyrotator.toml`
- **THEN** that table is read and no `git` process is started

#### Scenario: No table
- **WHEN** the root holds no `keyrotator.toml` and neither `--config` nor `KEYROTATOR_CONFIG` names one
- **THEN** stderr holds one line beginning `keyrotator: no keyrotator.toml at ` that names the root and `--config`, and the exit status is 1

#### Scenario: Outside a checkout
- **WHEN** `git rev-parse` finds no repository and `KEYROTATOR_ROOT` is unset
- **THEN** stderr holds one line naming `KEYROTATOR_ROOT`, and the exit status is 1

### Requirement: The whole table is validated before any step runs
Every section and entry SHALL be validated before the command's first step. An unknown field, a missing required field, a value of another TOML type than the field's and a `type` no built-in has SHALL each be an error. Every error SHALL be printed on stderr as its own line `keyrotator: <table>: <path>: <message>`, and the command SHALL exit 1 without opening a value file, the ledger or the keychain and without calling a store or a provider.

#### Scenario: A misspelt field
- **WHEN** the provider of `keys.vendor` has `issued_bi` in place of `issued_by` and `keyrotator check vendor` runs
- **THEN** stderr holds `keyrotator: keyrotator.toml: keys.vendor.provider.issued_bi: Extra inputs are not permitted` and `keyrotator: keyrotator.toml: keys.vendor.provider.issued_by: Field required`, no value file was opened, and the exit status is 1

#### Scenario: A number given as text
- **WHEN** the table has `max_age_days = "90"` under `[settings]`
- **THEN** a line names `settings.max_age_days`, and the table does not load

#### Scenario: Not TOML
- **WHEN** the table holds a line the TOML decoder refuses
- **THEN** stderr holds one line naming the table and the decoder's line and column, and the exit status is 1

### Requirement: An error names its path and never a value
The path of an error SHALL be the dotted path of its entry in the table (`keys.vendor.targets.0.file`): a list item by its index, and without the `type` the entry was checked as. Its message SHALL speak of the field and SHALL never hold a string the table gave, other than a `type` that names no built-in.

#### Scenario: The type is no part of the path
- **WHEN** the by-hand provider of `keys.vendor` lacks `service`
- **THEN** the line reads `keyrotator: keyrotator.toml: keys.vendor.provider.service: Field required`, with no `by-hand` between `provider` and `service`

#### Scenario: The value stays out of the message
- **WHEN** `expiry_warning_days` under `[settings]` is a generated string of 24 characters
- **THEN** the line names `settings.expiry_warning_days`, and the generated string appears nowhere in stdout or stderr

### Requirement: Settings take their defaults
`[settings]` SHALL take `max_age_days` (a positive integer, default 90), `expiry_warning_days` (zero or more, default 14), `templates` (default `env.examples`), `ledger` (default `.env.keys.json`), `extra_paths` (default none) and `name` (default the root directory's name). A table without `[settings]` SHALL get every default. `templates` and `ledger` SHALL be relative paths that stay inside the root.

#### Scenario: No settings
- **WHEN** the table has no `[settings]` and its root directory is named `example-sdk`
- **THEN** it loads with a key due at 90 days, a warning 14 days before a certificate ends, the templates in `env.examples/`, the ledger `.env.keys.json` and the name `example-sdk`

#### Scenario: A setting out of range or outside the root
- **WHEN** the table has `max_age_days = 0`, or `ledger = "../keys.json"`
- **THEN** the table does not load, and the line names `settings.max_age_days`, or `settings.ledger`

### Requirement: A place is a value file and its store
`[places.<name>]` SHALL take `file`, a path relative to the root that stays inside it, an optional `store` and an optional `template`. The template SHALL default to `env.example.<n>` for a file `.env.<n>`, and a place whose file is not of that form SHALL name its template. No two places SHALL have the same file.

#### Scenario: The template by default
- **WHEN** `[places.github-ci]` has `file = ".env.github.ci"` and no template
- **THEN** its template is `env.examples/env.example.github.ci`

#### Scenario: A file of another form
- **WHEN** `[places.local]` has `file = ".env"` and no template
- **THEN** the table does not load, and the line names `places.local.template`

#### Scenario: One file, two places
- **WHEN** two places name `.env.test`
- **THEN** the table does not load, and the line names the second place's `file`

### Requirement: The GitHub store
A store `type = "github"` SHALL be the repository's variables where it names nothing, the GitHub environment `environment` names, or the Dependabot secrets with `app = "dependabot"`. `environment` and `app` SHALL exclude each other. `production = true` SHALL mark the store as one whose question no flag answers.

#### Scenario: The three GitHub stores
- **WHEN** three places have the stores `{ type = "github" }`, `{ type = "github", environment = "ci" }` and `{ type = "github", app = "dependabot" }`, and `keyrotator envs` runs
- **THEN** their lines end in `the repository variables`, `GitHub environment ci` and `the Dependabot secrets`

#### Scenario: An environment and an app
- **WHEN** a store names both `environment` and `app`
- **THEN** the table does not load, and the line names that store

### Requirement: A key names its provider and the lines that hold it
`[keys.<name>]` SHALL take a `provider`, an optional `base` (default the key's name), and exactly one of `targets` and `shared`. A target SHALL take `file` and `variable` and optionally `ident`, `beside`, `needs`, `also`, `user`, `copied` and `abroad`. Every target's file SHALL be the file of a place, and every variable a name of capital letters, digits and underscores.

#### Scenario: Targets listed one by one
- **WHEN** `keys.openrouter` has `targets = [{ file = ".env.github.pr-review", variable = "OPENROUTER_KEY" }]` and `keyrotator targets openrouter` runs
- **THEN** it prints one line naming `openrouter`, `OPENROUTER_KEY`, `.env.github.pr-review` and the store of that place

#### Scenario: Both forms, or neither
- **WHEN** a key has both `targets` and `shared`, or neither
- **THEN** the table does not load, and the line names the key

#### Scenario: A file no place has
- **WHEN** the first target of `keys.vendor` names `.env.other`, the file of no place
- **THEN** the table does not load, and the line names `keys.vendor.targets.0.file`

### Requirement: A shared key is one value in many files
`shared` SHALL take `files` and every field of a target but `file`, and SHALL stand for one target per file with those same fields, in the order of `files`, as the key tool's `shared` did.

#### Scenario: One token in three files
- **WHEN** `keys.vendor` has `shared = { variable = "VENDOR_TOKEN", files = [".env.test", ".env.github.ci", ".env.github.cd"], needs = { base = "VENDOR_BASE_URL" } }` and `keyrotator targets vendor` runs
- **THEN** it prints three lines naming `VENDOR_TOKEN`, one for each of the three files, in that order

### Requirement: A word names a key or a place, never both
Key and place names SHALL be words of lowercase letters, digits and hyphens, and neither `all` nor `envs`. No key's name or kind (its name up to the first hyphen) SHALL be a place's name or file, and no two keys SHALL hold the same variable of the same file.

#### Scenario: A key named like a place
- **WHEN** the table has a key `github-ci` and a place `github-ci`
- **THEN** the table does not load, and the line names `keys.github-ci`

#### Scenario: One line, two keys
- **WHEN** `keys.vendor` and `keys.backup` both hold `VENDOR_TOKEN` of `.env.test`
- **THEN** the table does not load, and the line names the second key and `VENDOR_TOKEN` of `.env.test`

### Requirement: The built-in providers
A provider SHALL be `type = "by-hand"` with `service`, `issued_by` and an optional `ended_by`; `type = "made-here"` with `owner`, `min_length`, `cost` and `ended_by`; `type = "openrouter"` naming a `connection` of type `openrouter` and a `guardrail` of the table; or `type = "python"`. A `connection` or `guardrail` the table does not have SHALL be an error at that field.

#### Scenario: A guardrail the table lacks
- **WHEN** the OpenRouter provider of `keys.openrouter` names `guardrail = "reviews"` and the table has only `[guardrails.review]`
- **THEN** the table does not load, and the line names `keys.openrouter.provider.guardrail`

#### Scenario: A secret made here
- **WHEN** `keys.signing` has `provider = { type = "made-here", owner = "the application", min_length = 32, cost = "every session ends", ended_by = "nothing is left of the earlier one" }`
- **THEN** the table loads, and `keyrotator targets signing` prints its lines

### Requirement: A key made by hand is tried by its try
A key whose provider is `by-hand` SHALL have a `try`, and a key of any other provider SHALL have none. A try's `role` SHALL name the argument of the try the key is, by default the role its `bearer` or `header` names, and SHALL be given where neither does. `cost` SHALL say what a try does beside answering, so it is asked for first. A try SHALL be of type `http`, `openrouter` or `python`.

#### Scenario: A by-hand key without a try
- **WHEN** `keys.vendor` has a by-hand provider and no `try`
- **THEN** the table does not load, and the line names `keys.vendor.try`

#### Scenario: A try for a key its provider tries
- **WHEN** `keys.openrouter` has an OpenRouter provider and a `try`
- **THEN** the table does not load, and the line names `keys.openrouter.try`

#### Scenario: A role nothing gives
- **WHEN** the by-hand key `keys.client` has `try = { type = "python", ref = "scripts.key_tries:try_client" }`
- **THEN** the table does not load, and the line names `keys.client.try.role`

### Requirement: The http try sends one request
A try `type = "http"` SHALL send one request: `method` GET (default) or POST to `url`, the key in at most one of `bearer` (a role), `header` (a header name and a role) and `basic` (a user role and a password role), with the constant `headers`, and, for POST alone, a `form` whose values may hold `{role}`. It SHALL follow no redirect.

#### Scenario: A bearer token
- **WHEN** the try `{ type = "http", url = "{base}/estates", bearer = "token", headers = { Accept = "application/json" }, hosts = ["test.api.example.com"] }` is tried with the base `https://test.api.example.com/v1` and a generated token
- **THEN** exactly one GET reaches `https://test.api.example.com/v1/estates` with `Authorization: Bearer <the token>` and `Accept: application/json`

#### Scenario: A form under basic authentication
- **WHEN** a try has `method = "POST"`, `url = "{base}/oauth/token/"`, `basic = ["client", "secret"]` and `form = { grant_type = "password", username = "{username}", password = "{password}" }`
- **THEN** one POST carries `Authorization: Basic` of the client and its secret, and the form `grant_type=password` with the file's user and password

#### Scenario: A redirect
- **WHEN** the service answers `302` with a `Location` on another host
- **THEN** no second request is sent, and the try fails with `answers 302`

### Requirement: A base URL from a file goes to the table's hosts alone
A `url` beginning with `{role}` SHALL take that role's value as a base URL that is `https`, names no user before its host, loses its query and fragment, and has a host among `hosts`, which such a try SHALL name; otherwise the try SHALL fail before any request. Other placeholders SHALL be percent-encoded. A `url` without such a start SHALL begin with `https://` and name no `hosts`.

#### Scenario: A base on another host
- **WHEN** the file's base URL is `https://other.example.com` and the try's `hosts` are `["test.api.example.com"]`
- **THEN** the try fails with `its base URL names another host than test.api.example.com, so nothing was sent`, and no request is made

#### Scenario: A placeholder inside the path
- **WHEN** a try has `url = "https://api.example.com/v1/projects/{project}"` and the file's project is `a/b c`
- **THEN** the request goes to `https://api.example.com/v1/projects/a%2Fb%20c`

#### Scenario: A base without hosts
- **WHEN** a try has `url = "{base}/me"` and no `hosts`
- **THEN** the table does not load, and the line names the try's `hosts`

### Requirement: An http try names only roles it is given
Every role an http try names SHALL be given to it: for a key, its `role` or one of the `needs` of every target; for a probe, one of its `uses`. A key's role SHALL appear in the request and never in the `url`, and no role of a probe whose variable looks like a credential SHALL appear in the `url`.

#### Scenario: A placeholder no line fills
- **WHEN** a key's http try has `url = "https://api.example.com/projects/{project}"` and its targets have no `needs` named `project`
- **THEN** the table does not load, and the line names the try's `url`

#### Scenario: The key in the address
- **WHEN** a key's http try has `role = "token"` and `url = "https://api.example.com/check/{token}"`
- **THEN** the table does not load, and the line names the try's `url`

### Requirement: The http try's answer
A status the try `expect`s (default 200) SHALL prove the key with `<service> answers <status>`, where the service is the by-hand provider's `service` or the probe's name. Any other status SHALL fail with the same words and, where the answer's JSON body holds an OAuth `error` word, that word in brackets. No answer SHALL fail with `<service> did not answer`. No message SHALL hold a value of a file.

#### Scenario: A refused token
- **WHEN** `keyrotator check envs` tries the probe `Vendor API` and the service answers `401` with the body `{"error": "invalid_client"}`
- **THEN** a line of its output holds `FAILED  Vendor API: Vendor API answers 401 (invalid_client)`, and no value of the file appears in the output

#### Scenario: An answer that proves it
- **WHEN** the same probe's service answers `200`
- **THEN** a line of its output holds `ok      Vendor API: Vendor API answers 200`

### Requirement: The OpenRouter try
A try `type = "openrouter"` SHALL try an OpenRouter key by the key alone, as the key tool's `try_openrouter` did, under the role `key` unless `role` names another, and SHALL refuse a key OpenRouter takes for a management key.

#### Scenario: A key of no table
- **WHEN** the probe `OpenRouter key` has `uses = { key = "OPENROUTER_KEY" }` and `try = { type = "openrouter" }`, and OpenRouter answers the key's `GET /key` with `200`
- **THEN** `keyrotator check envs` prints `ok` for `OpenRouter key` with `OpenRouter takes it`

### Requirement: A table may name Python of the repository
`type = "python"` with `ref = "<module>:<name>"` and optional `args` SHALL name a provider, a store or a try written in the repository, imported with the root first on the import path. A provider or a store SHALL be imported when the table loads; a try SHALL be imported when a step first calls it, so `targets`, `envs` and `lint` import no try. A `ref` of another form SHALL be a table error.

#### Scenario: A command that does not use it
- **WHEN** a key's try is `{ type = "python", ref = "scripts.key_tries:try_client", role = "key" }`, no such module exists, and `keyrotator targets` runs
- **THEN** it prints the table's targets, and the exit status is 0

#### Scenario: A malformed reference
- **WHEN** a try has `ref = "scripts/key_tries.py"`
- **THEN** the table does not load, and the line names the try's `ref`

### Requirement: Python that cannot be imported fails with one line
Where the module of a `ref` cannot be imported, as under `uvx`, a provider or a store SHALL stop the command as an error of the table, and a try SHALL fail the check of its entry, each with one line naming the `ref` and its path in the table and saying to run `uv run keyrotator` in the repository's environment. A module without the name, or an object without the methods of its section's protocol, SHALL fail with one line naming the `ref`.

#### Scenario: A try under uvx
- **WHEN** `keyrotator check client` runs where `scripts.key_tries` cannot be imported
- **THEN** the check of `client` fails with a line naming `scripts.key_tries:try_client`, `keys.client.try` and `uv run keyrotator`, and the exit status is 1

#### Scenario: A store under uvx
- **WHEN** the store of `places.app` is `{ type = "python", ref = "scripts.stores:AppStore" }`, that module cannot be imported, and `keyrotator envs` runs
- **THEN** stderr holds one line naming `scripts.stores:AppStore`, `places.app.store` and `uv run keyrotator`, and the exit status is 1

#### Scenario: A name the module lacks
- **WHEN** the module under the root exists and has no `try_client`
- **THEN** the check of `client` fails with a line naming `scripts.key_tries:try_client` and the missing name

### Requirement: Connections and guardrails
A connection `type = "openrouter"` SHALL take the `workspace` and the `keychain` item (`service`, `account`) its management key is read from. `[guardrails.<name>]` SHALL take `name`, `monthly_usd` (a positive integer), `models` (at least one, none twice) and `called_in` (paths or globs under the root, none naming a file whose name begins with `.env` or the ledger).

#### Scenario: A guardrail that limits nothing
- **WHEN** a guardrail has `monthly_usd = 0`, or `models = []`
- **THEN** the table does not load, and the line names that field of the guardrail

#### Scenario: A value file among the files of a guardrail
- **WHEN** a guardrail has `called_in = [".env.github.pr-review"]`
- **THEN** the table does not load, and the line names `guardrails.review.called_in.0`

### Requirement: Probes and what check envs leaves alone
`[probes.<name>]` SHALL take `uses` (at least one role and its variable), an optional `also` and a `try` without `role` or `cost`. `[stand_ins]` SHALL map the file of a place to the variables that hold stand-ins, `[not_tried]` a regular expression of a variable's name to why it is not tried, and `[environment]` a variable to the value the tools keyrotator runs see where the shell sets none.

#### Scenario: A pattern that is no regular expression
- **WHEN** `[not_tried]` has the pattern `WATCH_(` with a reason
- **THEN** the table does not load, and the line names that entry of `not_tried`

#### Scenario: Stand-ins of a file no place has
- **WHEN** `[stand_ins]` names `.env.other`, the file of no place
- **THEN** the table does not load, and the line names that entry of `stand_ins`

### Requirement: The table holds no value
The table SHALL not load where one of its strings has the shape of a known key, where `headers`, `args` or `environment` has a name that looks like a credential, where a `form` field with such a name holds anything but `{role}` placeholders, or where `headers` names `Authorization`. The error SHALL name the path and never the string.

#### Scenario: A key pasted into the table
- **WHEN** `issued_by` of a by-hand provider holds a generated string with the shape of an OpenRouter key
- **THEN** the table does not load, the line names `keys.vendor.provider.issued_by`, and the generated string appears nowhere in stdout or stderr

#### Scenario: A credential as a constant header
- **WHEN** a try has `headers = { X-Api-Key = "<a generated string>" }`
- **THEN** the table does not load, and the line names that header

#### Scenario: A placeholder under a credential's name
- **WHEN** a try has `form = { password = "{password}" }` and `password` is one of its key's `needs`
- **THEN** the table loads

### Requirement: Every type is chosen from the built-ins
A provider, store, try and connection SHALL each be chosen by its `type` from the built-ins: `by-hand`, `made-here`, `openrouter` and `python` for a provider; `github` and `python` for a store; `http`, `openrouter` and `python` for a try; `openrouter` for a connection. A `type` no built-in has SHALL be an error at the entry that names the known types.

#### Scenario: A store of no built-in type
- **WHEN** the store of `places.github-ci` has `type = "vault"`
- **THEN** the table does not load, and the line names `places.github-ci.store` and the types `github` and `python`

### Requirement: The table becomes the Config
A table that loads SHALL become one `Config` holding the root, the settings, and the places, keys, probes, connections, stand-ins, patterns and environment of the table in the table's order. The same table and root SHALL always load into an equal `Config`.

#### Scenario: The order of the table
- **WHEN** the table lists the places `local-test`, `github-ci`, `github-cd` and `github-pr-review` in that order and `keyrotator envs` runs
- **THEN** it prints them in that order

#### Scenario: A table equal to the one written in Python
- **WHEN** the neutral copy of leikom-sdk's table is loaded from `tests/unit/fixtures/tables/example-sdk.toml`
- **THEN** its `Config` equals the one the same table builds in Python with the model's constructors
