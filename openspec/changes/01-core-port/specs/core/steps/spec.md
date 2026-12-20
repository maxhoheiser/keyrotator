# Spec Delta

## Purpose

The life of a key as commands on a Config: the six steps `validate`, `rotate`, `check`, `push`, `verify` and `prune`,
`cycle`, and beside them `targets`, `envs`, `list`, `check envs` and `update`, each ending with one line that says what
happened and what comes next, and the dispatcher that runs a command by its word.

## ADDED Requirements

### Requirement: The commands are run by their word
The dispatcher SHALL run `targets`, `list`, `validate`, `rotate`, `check`, `push`, `verify`, `prune`, `cycle`, `envs`,
`update`, `align` or `guardrails` with the words after it, and SHALL exit 2 naming them all on standard error where
the first word is none of them or missing.

#### Scenario: No command
- **WHEN** the dispatcher gets no word, and then the word `nothing`
- **THEN** it exits 2 both times and prints `usage: keyrotator targets|list|validate|rotate|check|push|verify|prune|cycle|envs|update|align|guardrails` on standard error

### Requirement: The words name keys and places
A word SHALL name keys as `all`, a kind (the first word of a key's name), a key's name or a place by its name or its
file, which names the keys of its file. A word that names nothing, or no word, SHALL be refused naming what can be
named. A step on files SHALL take a place for its whole file and not for its keys.

#### Scenario: Words that name keys
- **WHEN** the words are `all`, `site`, `github-ci`, `.env.github.ci`, and `review` with `github-cd`
- **THEN** they name every key, `site-ci`, the keys of `.env.github.ci` twice, and `api` with `review`

#### Scenario: A word that names nothing
- **WHEN** the words are none, `nothing`, or `api` with `nothing`
- **THEN** each is refused with "name one or more of: all, api, review, site, site-ci; or a place"

#### Scenario: A step on files
- **WHEN** a step on files gets `github-ci` and `review`
- **THEN** it takes the place `github-ci` as a file and `review` as a key, and `github-ci` alone names no key

### Requirement: A flag a command does not take is refused
A command SHALL refuse a word that starts with `--` and is no flag of it, naming the flags it takes or that it takes
none.

#### Scenario: A wrong flag
- **WHEN** a command that takes `--force` gets `--overwrite`, and a command that takes no flag gets `--force`
- **THEN** the first fails with "--overwrite is no flag of this command; it takes --force" and the second with "it takes none"

### Requirement: A step ends with one line
A step SHALL end with one line: `<step>: done.` and the next command with the same words, or for a step that failed
`<step>: <n> failed, each named above.` and its remedy, exiting 1 and naming no next step.

#### Scenario: Done
- **WHEN** `validate local-test` passes
- **THEN** its last line is "validate: done. Next: `rotate local-test`." and it exits 0

#### Scenario: Failed
- **WHEN** `validate local-test` finds a name the template lacks
- **THEN** it prints "validate: 1 failed" and exits 1

### Requirement: validate compares names and never a value
`validate` SHALL compare each value file's names with its template's and print a name of the template or a line
number, never a value: a missing name, a name the template lacks and an unreadable line fail; a placeholder is named
and fails nothing; a file without a template passes.

#### Scenario: A file that differs
- **WHEN** the file lacks `API_TOKEN`, or holds a third name, or `export A=1`, or a quote no line closes
- **THEN** `validate` exits 1 naming "MISSING ...: API_TOKEN", "NOT IN THE TEMPLATE ...: line: 3" or "UNREADABLE ...: line: ..."

#### Scenario: A piece of a value on a line of its own
- **WHEN** two lines of the file hold a piece of a broken value where a name belongs
- **THEN** `validate` names them as "line: 3, 4" and prints neither piece nor the key

#### Scenario: A quoted value over lines
- **WHEN** `API_TOKEN` is a quoted value over three lines
- **THEN** `validate` passes and prints no line of it

#### Scenario: A placeholder
- **WHEN** `API_TOKEN` holds `change-me`
- **THEN** `validate` exits 0 and prints "not filled, a placeholder or nothing: API_TOKEN"

### Requirement: A file a machine lacks fails only where it was asked for
A step on every place SHALL name a value file this machine lacks and fail only where the words named its place, the
failure naming the template it is filled from.

#### Scenario: Every place and one place
- **WHEN** `validate` runs with no word while `.env.github.pr-review` is missing, and then `validate github-pr-review`
- **THEN** the first exits 0 naming the missing file, the second exits 1 saying "it is filled from env.examples/env.example.github.pr-review"

### Requirement: check proves the key of the files and records it
`check` SHALL read a key from every file of its targets, prove it the way its provider says and record it in the
ledger where the ledger does not know it, printing `ok, the files hold <name>`. A place SHALL be checked for the keys
of its file; a line the try reads and the file lacks SHALL fail.

#### Scenario: A place
- **WHEN** `check github-pr-review` runs on a filled `.env.github.pr-review`
- **THEN** the key of that file is tried and recorded

#### Scenario: A line the try needs is missing
- **WHEN** `.env.test` lacks `API_BASE_URL`, which the try reads
- **THEN** `check api` fails with "api: .env.test holds no API_BASE_URL" and nothing is tried

### Requirement: check envs tries every credential of every file
`check envs` SHALL try every credential of every value file once: a key of the table as its provider says, any other
by the first probe whose variables the file fills. It SHALL name each line that looks like a credential and is not
tried, with its reason, and the stand-ins, and print no value.

#### Scenario: Keys, a probe and what is left alone
- **WHEN** a file holds a key of the table, a credential a probe knows, a stand-in, a name an untried pattern covers and an unknown token
- **THEN** the first two print `ok`, the others `not tried` with their reasons, a missing file is named, and no value is printed

### Requirement: rotate of a provider that renews in place is the provider's
`rotate` SHALL hand a key whose provider renews in place to that provider's `rotate_credentials` with the Config and
`--force`, once every target file exists; a missing file SHALL be named first and nothing renewed.

#### Scenario: Own rotation
- **WHEN** `rotate own` runs, and then `rotate own --force`
- **THEN** the provider renews twice, without and with force

#### Scenario: A missing file
- **WHEN** the file of such a key does not exist
- **THEN** `rotate own` exits 1 with "own: FAILED: .env.test does not exist in" and the provider renews nothing

### Requirement: push sends a recorded key to every store that lacks it
`push` SHALL leave alone a store proven to hold a key, name per store what it would set and why, set it after one
typed `yes` for a store and its copies, and count a store that refuses without stopping another.

#### Scenario: Two stores
- **WHEN** `push api` runs for a recorded key no store holds, with two yeses
- **THEN** it asks once per environment, sets `API_TOKEN` in each with the value on standard input, and ends "Next: `verify api`."

#### Scenario: A no
- **WHEN** the first question gets `no` and the second `yes`
- **THEN** the first store is not set and says "nothing set", the second is set

#### Scenario: A store set since the files hold the key
- **WHEN** one store's secret was set after the ledger's record and the other's before
- **THEN** the first is "already holds API_TOKEN: nothing set" and only the second is set

#### Scenario: Two keys of one store
- **WHEN** `push api site` runs for two recorded keys of the store `ci`
- **THEN** `ci` is asked once and gets both secrets

#### Scenario: A store that refuses
- **WHEN** one store refuses the write
- **THEN** it prints "NOT SET" with the refusal, the other store is set, and the step ends "push: 1 failed"

### Requirement: overwrite never answers for production
`--overwrite` SHALL answer the question of every store but one marked production, which is always asked.

#### Scenario: A production store
- **WHEN** `push api --overwrite` runs and the store of `cd` is marked production
- **THEN** `ci` is set unasked and `cd` is asked

### Requirement: A restart after a store was set is named
After a store was set, what runs on it SHALL be restarted and named; a restart that did not happen SHALL be named and
fail; a restart that found nothing running SHALL say why and fail nothing.

#### Scenario: Restarted
- **WHEN** the restart of a store succeeds
- **THEN** it prints "<label>: restarted"

#### Scenario: Not restarted
- **WHEN** the restart reports a container from before
- **THEN** it prints "SET, BUT NOT RESTARTED" with the reason and that what runs still holds the earlier values, and fails

#### Scenario: Nothing runs
- **WHEN** the restart finds nothing running
- **THEN** it prints "nothing restarted" with why, and fails nothing

### Requirement: verify proves every store of a key without trying it
`verify` SHALL prove every store of a key by a value it gives back or by a secret's date since the ledger's record,
try no key and record none, send a key the ledger does not know to `check`, and count a store that cannot be asked as
not proven.

#### Scenario: Both stores proven
- **WHEN** both secrets were set after the ledger's record
- **THEN** `verify api` prints "ok, held by GitHub environment ci and GitHub environment cd" and names `prune api`

#### Scenario: Set before, or never
- **WHEN** one secret was set before the record and the other never
- **THEN** `verify api` exits 1 naming both, and the remedy names `push api`

#### Scenario: A key the ledger does not know
- **WHEN** no key is recorded
- **THEN** `verify api` exits 1 with "the ledger does not know the key of the files; `check api` records it", having tried and set nothing

#### Scenario: A store that cannot be asked
- **WHEN** one store refuses to be read
- **THEN** `verify api` exits 1 naming the refusal for that file

### Requirement: verify of a place holds its file against its store by name
`verify <place>` SHALL hold the place's whole file against its store by name and print names, never a value: another
value, secrets the store lacks, names never sent and names the store holds alone. A file of a local run SHALL go to no
store.

#### Scenario: A place
- **WHEN** `verify github-cd` meets another variable value, a missing secret, an extra name in the file and one in the store
- **THEN** it exits 1 naming each by name or count and printing no value

#### Scenario: A variable only the store holds
- **WHEN** the store of `github-cd` holds a variable that `.env.github.cd` has no line of
- **THEN** `verify github-cd` names it as "in the store with no line in the file" and prints not its value

#### Scenario: A local file
- **WHEN** `verify local-test` runs
- **THEN** it says ".env.test goes to no store: a local run reads it"

### Requirement: prune ends nothing while a store lacks the newest key
`prune` SHALL end no earlier key, ask nothing and fail while the files, a store or a copy of one does not hold the
newest key, naming why and when to run it again.

#### Scenario: A store that lacks it
- **WHEN** the second store's secret was set before the newest record
- **THEN** `prune api` exits 1 with "NOTHING ENDED" naming that store, asks nothing and keeps both records

### Requirement: A key that waits fails no step
A key whose line is not filled, or that no key was made for yet, SHALL be named as waiting by `check`, `push`,
`verify` and `prune` and fail none of them.

#### Scenario: A line not filled
- **WHEN** the one line of a key no provider lists holds a placeholder
- **THEN** `check`, `push` and `verify` each exit 0 and print "own: waits, no key made yet: OWN_SECRET of .env.test is not filled"

#### Scenario: Nothing recorded
- **WHEN** `prune own` runs for a key the ledger has no record of
- **THEN** it exits 0 with "own: nothing to end (0 recorded)"

### Requirement: update sends a place's file to its store after a yes
`update <place>` and `push <place>` SHALL show by name what the store lacks or holds with another value, set it only
after a typed `yes`, never remove a name, never send a placeholder or a name the template lacks, and refuse a name the
store keeps as the other of secret and variable.

#### Scenario: The names first
- **WHEN** `update github-ci` runs without a yes
- **THEN** it names the secret and the variable to set, the same, unfilled, unknown and extra names, asks once and sets nothing

#### Scenario: A yes
- **WHEN** `push github-ci` gets a yes
- **THEN** every filled secret and every variable that differs is set, each value on standard input

#### Scenario: Named lines
- **WHEN** `update github-ci SITE_USERNAME` gets a yes
- **THEN** only that variable is set

#### Scenario: Refused words
- **WHEN** `update github-cd MISSING` and `update local-test` run
- **THEN** both fail, naming the missing line and the file that goes to no store

#### Scenario: A name kept as the other kind
- **WHEN** the store keeps `API_TOKEN` as a variable and the template says secret
- **THEN** `update github-ci API_TOKEN` exits 1 naming it, asks nothing, and `verify` of the place names it too

### Requirement: update without a place shows every file and asks which
`update` without a place SHALL print every place with how far its file is filled and when it changed, no name and no
value, and ask which place; a word that is neither a place nor a name SHALL be refused.

#### Scenario: No place
- **WHEN** `update` runs with no word
- **THEN** it prints each place with "4 filled, 1 open, changed ..." or "no file" and asks "Which place?"

#### Scenario: Wrong words
- **WHEN** `update github-ci not-a-name` and `update API_TOKEN` run
- **THEN** both exit 1, naming the places and asking for the place of the line

### Requirement: targets and envs read nothing
`targets` SHALL print the table of keys and `envs` the table of places, opening no file and calling no tool.

#### Scenario: The two tables
- **WHEN** `targets` and `envs` run
- **THEN** they print each key's variable, file and store and each place's file and store, and `gh` is never called

#### Scenario: No file opened
- **WHEN** `targets` and `envs` run on a table whose value files and templates are all written
- **THEN** neither opens a file under the root

### Requirement: list reads the ledger and no value file
`list` SHALL show per key what its provider issued, or for a key no provider lists what the ledger recorded, and
where each stands: in the files, `REPLACED`, `UNKNOWN` or `DUE`, ending with the counts. It SHALL open no value file,
and SHALL need no terminal for a key whose provider reads no management credential.

#### Scenario: Replaced, due and shared
- **WHEN** a key made by hand was renewed once, its newest is 90 days old, another key holds the same value, and no terminal is there
- **THEN** `list` exits 0 naming the first `REPLACED`, the second `DUE`, "the same value as review", and "1 replaced ... 1 due"

### Requirement: What an issued key may do is held against the table
Where a provider says what an issued key may do, `list` SHALL name it and SHALL name what the table says where that
is something else.

#### Scenario: Narrower and wider
- **WHEN** an issued key may read, or may read and write while the provider says read, or says nothing
- **THEN** it is named ", may read", ", may read and write: THE TABLE SAYS read", or nothing

### Requirement: cycle runs the six steps in order
`cycle` SHALL run `validate`, `rotate`, `check`, `push`, `verify` and `prune` in that order with its words, hand each
its flags, and stop at the first step that fails.

#### Scenario: Stopped
- **WHEN** `cycle api` runs and both questions of `push` get `no`
- **THEN** it runs steps 1 to 5 and prints "cycle: stopped at `verify`; no later step ran."

#### Scenario: Passed
- **WHEN** `cycle api --force` runs and both questions get `yes`
- **THEN** it prints "cycle: all 6 steps passed." and both stores hold the key
