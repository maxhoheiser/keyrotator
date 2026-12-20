# Spec Delta

## Purpose

`keyrotator lint` holds a repository's table to its templates, workflows, Makefile and git's ignore rules without reading a value, so CI can run it on every pull request in place of each repository's `test_key_table.py` (ARCHITECTURE §8).

## ADDED Requirements

### Requirement: lint reads the working tree it runs in
`keyrotator lint` SHALL take its root from `git rev-parse --show-toplevel`, the working tree it runs in, and read the table there, or the one `--config` or `KEYROTATOR_CONFIG` names, with the templates, workflows, Makefile and guardrail files of that tree. `KEYROTATOR_ROOT`, which names the main checkout of the value files, SHALL not move it. Outside a checkout lint SHALL end with one line and exit 1.

#### Scenario: lint in a worktree reads the worktree's table
- **WHEN** `keyrotator lint` runs in a worktree whose branch adds the place `github-staging`, its template and the workflow that reads it, none of which the main checkout has, and whose main checkout lacks the template of its place `github-cd`
- **THEN** lint reads the worktree's table, templates and workflows, names neither `github-staging` nor `github-cd`, and ends with `lint: done.`

#### Scenario: The main checkout named
- **WHEN** `KEYROTATOR_ROOT` names the main checkout while `keyrotator lint` runs in a worktree whose template lacks a target's variable that the main checkout's template has
- **THEN** a finding names the worktree's template and that variable

### Requirement: lint reads no value
`keyrotator lint` SHALL read the table, the templates, the workflows under `.github/workflows/`, the `Makefile` and the files a guardrail's `called_in` names, and ask git which paths it ignores. It SHALL never open a place's value file, a file whose name begins with `.env` or the ledger, read the keychain, call a store or a provider, import or build an entry of `type = "python"`, or need a terminal, so it runs under `uvx` for every table.

#### Scenario: Value files nobody may read
- **WHEN** every place's value file and the ledger exist with mode 000 and the table, templates, workflows and Makefile agree, and `keyrotator lint` runs with standard input not a terminal
- **THEN** stdout ends with `lint: done.`, and the exit status is 0

#### Scenario: A table that names Python
- **WHEN** the store of `places.app` is `{ type = "python", ref = "repo_stores:AppStore" }`, no such module can be imported, the rest of the tree agrees, and `keyrotator lint` runs
- **THEN** stdout ends with `lint: done.`, no line names `uv run keyrotator`, and the exit status is 0

### Requirement: Each finding is one line and lint ends with one
Each finding SHALL be one line `<file>: <sentence>`, the file the finding is in or about, naming the variables, keys, places, workflows or targets involved. lint SHALL end with `lint: done.` and exit 0 when it found nothing, and otherwise with `lint: <n> failed, each named above.` and the remedy, and exit 1. `lint` SHALL take no word and no flag.

#### Scenario: Two findings
- **WHEN** one template lacks a target's variable and one workflow reads a secret outside an environment
- **THEN** stdout holds one line for each, then a line beginning `lint: 2 failed, each named above.`, and the exit status is 1

#### Scenario: A word
- **WHEN** `keyrotator lint github-ci` runs
- **THEN** stderr holds a line beginning `keyrotator: ` that says `lint` takes no word, and the exit status is 1

#### Scenario: A flag
- **WHEN** `keyrotator lint --force` runs
- **THEN** stderr holds `keyrotator: --force is no flag of this command; it takes none`, and the exit status is 1

### Requirement: Every place has its template and every template its place
Every place's template SHALL be a file of the templates directory, and every file of that directory SHALL be the template of a place.

#### Scenario: A template missing
- **WHEN** the place `github-cd` has no `env.example.github.cd` in `env.examples/`
- **THEN** a finding names `env.examples/env.example.github.cd` and the place `github-cd`

#### Scenario: A template of no place
- **WHEN** `env.examples/` holds `env.example.staging` and no place's template is that file
- **THEN** a finding names `env.examples/env.example.staging`

### Requirement: Every line of a key is a line of its template
Every target's `variable`, `ident` and `needs` SHALL be lines of the template of its file, as `NAME=` or `#NAME=`; in a place whose store is a GitHub store, the target's variable SHALL sit under `# secret`.

#### Scenario: A variable the template lacks
- **WHEN** the key `vendor` holds `VENDOR_TOKEN` of `.env.github.ci` and `env.example.github.ci` has no such line
- **THEN** a finding names that template, `VENDOR_TOKEN` and the key `vendor`

#### Scenario: A key kept as a variable
- **WHEN** `VENDOR_TOKEN` sits under `# variable` in `env.example.github.ci`
- **THEN** a finding names that template and `VENDOR_TOKEN` as a key that GitHub would keep as a variable

### Requirement: Every secret a store wants is known to the table
Every line a GitHub store's template wants filled under `# secret` SHALL be the variable, the ident or a need of a target in that place's file.

#### Scenario: A secret no key names
- **WHEN** `env.example.github.ci` wants `OTHER_SECRET` under `# secret` and no target of `.env.github.ci` names it
- **THEN** a finding names that template and `OTHER_SECRET`

### Requirement: A template holds no value
In every template, each target's variable and, for a GitHub store, every `# secret` line SHALL be listed and hold a placeholder (`change-me`, `<...>`) or nothing, and no line of a template SHALL hold a string with the shape of a known key.

#### Scenario: A filled secret
- **WHEN** `env.example.github.ci` has `VENDOR_TOKEN=` followed by a generated string
- **THEN** a finding names that template and `VENDOR_TOKEN`, and the generated string appears nowhere in the output

#### Scenario: A key's shape
- **WHEN** a comment of a template holds a generated string with the shape of an OpenRouter key
- **THEN** a finding names that template and the line's number, and the string appears nowhere in the output

### Requirement: git ignores the value files and the ledger and keeps the templates
git SHALL ignore every place's value file and the ledger, and SHALL ignore no place's template; a value file git tracks SHALL count as not ignored.

#### Scenario: A value file git would commit
- **WHEN** `.gitignore` does not cover `.env.github.cd`
- **THEN** a finding names `.env.github.cd` as a value file git does not ignore

#### Scenario: A template git ignores
- **WHEN** `.gitignore` holds `env.examples/`
- **THEN** a finding names each template as one git ignores

### Requirement: Every name a workflow reads is a line of its store's template
Every `secrets.<NAME>` and `vars.<NAME>` a workflow reads, but `GITHUB_TOKEN`, SHALL be a `# secret` or `# variable` line, as its context says, of the template of the place whose GitHub environment its job names, or of the place of the repository variables.

#### Scenario: A secret the template lacks
- **WHEN** a job with `environment: ci` in `ci.yml` reads `secrets.VENDOR_TOKEN` and `env.example.github.ci` has no `# secret` line `VENDOR_TOKEN`
- **THEN** a finding names `.github/workflows/ci.yml`, the environment `ci` and `VENDOR_TOKEN`

#### Scenario: The token GitHub hands every run
- **WHEN** a job reads `secrets.GITHUB_TOKEN`
- **THEN** lint finds nothing for it

### Requirement: A secret is read from an environment alone
No workflow SHALL read a secret outside a job that names an environment, and the template of the place of the repository variables SHALL hold no `# secret` line. A job whose environment is an expression SHALL be a finding, since lint cannot tell its store.

#### Scenario: A secret of the repository
- **WHEN** a job without `environment` reads `secrets.VENDOR_TOKEN`
- **THEN** a finding names the workflow and `VENDOR_TOKEN` as a secret read outside an environment

#### Scenario: An environment chosen at run time
- **WHEN** a job has `environment: ${{ inputs.target }}`
- **THEN** a finding names the workflow and that job

### Requirement: Every line of a store's template is read
Every `# secret` and `# variable` line of the template of a GitHub environment's place SHALL be read by a job of that environment, and every line of the repository variables' template by some workflow.

#### Scenario: A line nothing reads
- **WHEN** `env.example.github.cd` lists `VENDOR_TOKEN` under `# secret` and no job with `environment: cd` reads it
- **THEN** a finding names that template and `VENDOR_TOKEN`

### Requirement: Every environment of a workflow is a place
Every environment a job names SHALL be the environment of a place's GitHub store.

#### Scenario: An environment of no place
- **WHEN** a job names `environment: staging` and no place's store is the environment `staging`
- **THEN** a finding names the workflow and `staging`

### Requirement: An OpenRouter key and its guardrail say whose they are
Every key under a guardrail SHALL have the guardrail's `name` as its `base`, and that name SHALL begin with the repository's name (`settings.name`) and a hyphen, because an OpenRouter workspace lists the keys and guardrails of every repository in it.

#### Scenario: A guardrail named after another repository
- **WHEN** `settings.name` is `example-sdk` and the guardrail `review` is named `other-sdk-review`
- **THEN** a finding names `keyrotator.toml`, the guardrail `review` and `example-sdk`

#### Scenario: A base apart from its guardrail
- **WHEN** the key `openrouter` has `base = "example-sdk-reviews"` under the guardrail named `example-sdk-review`
- **THEN** a finding names the key `openrouter` and both names

### Requirement: A guardrail names the models its callers call
For a guardrail with `called_in`, every model SHALL be named in one of those files, and every `openrouter/<provider>/<model>` one of them names SHALL be a model of the guardrail.

#### Scenario: A model the reviews call and the guardrail lacks
- **WHEN** `.pr_agent.toml` names `openrouter/vendor/model-d` and the guardrail lists `vendor/model-a` alone
- **THEN** a finding names `.pr_agent.toml`, `vendor/model-d` and the guardrail

#### Scenario: A model nothing calls
- **WHEN** the guardrail lists `vendor/model-b` and no file of its `called_in` names it
- **THEN** a finding names the guardrail and `vendor/model-b`

### Requirement: The key targets of the Makefile are commands
Where the root has a `Makefile`, every target `keys-<word>` SHALL name a command of keyrotator, one of the key tool's thirteen or `lint`, and where the table has a guardrail and the Makefile a `keys-` target, `keys-guardrails` SHALL be one of them. lint SHALL read the Makefile as text, expanding `$(NAME)` from its `NAME :=` and `NAME =` lines, and SHALL never run make.

#### Scenario: A target of no command
- **WHEN** the Makefile's `KEY_TARGETS := keys-list keys-rotate keys-lint keys-renew` stands before a rule `$(KEY_TARGETS):`
- **THEN** a finding names the `Makefile` and `keys-renew`, and no finding names `keys-lint`

#### Scenario: No target for the guardrails
- **WHEN** the table has a guardrail and the Makefile has `keys-` targets but no `keys-guardrails`
- **THEN** a finding names the `Makefile` and `keys-guardrails`

### Requirement: The Makefile sends every GitHub store
Where the Makefile has targets `github-env-<x>`, they SHALL be exactly one for each place named `github-<x>` whose store is a GitHub store.

#### Scenario: A store without its target
- **WHEN** the Makefile has `github-env-ci` and `github-env-cd`, and the table also has the place `github-pr-review` with a GitHub store
- **THEN** a finding names the `Makefile` and `github-env-pr-review`
