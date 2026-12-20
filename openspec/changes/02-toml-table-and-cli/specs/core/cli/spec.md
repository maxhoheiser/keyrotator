# Spec Delta

## Purpose

The `keyrotator` console script runs the key tool's commands and `lint` against a repository's `keyrotator.toml`, with the key tool's words, flags, output lines and exit statuses (ARCHITECTURE §2, §3).

## ADDED Requirements

### Requirement: One console script runs every command
Installing keyrotator SHALL provide the command `keyrotator <command> [<word> ...]`, which hands its words to the dispatcher. Its commands SHALL be the key tool's `targets`, `list`, `validate`, `rotate`, `check` (with `check envs`), `push`, `verify`, `prune`, `cycle`, `envs`, `update`, `align` and `guardrails`, and `lint`. Each of the key tool's commands SHALL take the words, print the lines and return the status of the key tool's command of that name, run on the table's Config.

#### Scenario: The table of keys
- **WHEN** `keyrotator targets` runs on a table whose only key `api` is shared over `.env.test` and `.env.github.ci`, the second the file of a place with the store `{ type = "github", environment = "ci" }`
- **THEN** stdout holds two lines, the first holding `api`, `API_TOKEN`, `.env.test` and `the file alone`, the second `api`, `API_TOKEN`, `.env.github.ci` and `GitHub environment ci`, and the exit status is 0

#### Scenario: The six steps
- **WHEN** `keyrotator cycle api --force` runs at a terminal on a table and value files whose stores accept every question
- **THEN** stdout holds `--- 1/6: validate api` to `--- 6/6: prune api` and ends with `cycle: all 6 steps passed.`, and the exit status is 0

### Requirement: Each command takes its own flags
`rotate` SHALL take `--force`, `push` `--overwrite`, `cycle` both, handing each to its step, and `align` `--drop`; every other command SHALL take no flag. A word beginning `--` that the command does not take SHALL end it with `keyrotator: <flag> is no flag of this command; it takes <its flags, or none>` on stderr and exit 1, before a value file is read.

#### Scenario: A flag of another command
- **WHEN** `keyrotator align --force` runs
- **THEN** stderr holds `keyrotator: --force is no flag of this command; it takes --drop`, and the exit status is 1

#### Scenario: A command without flags
- **WHEN** `keyrotator verify all --overwrite` runs
- **THEN** stderr holds `keyrotator: --overwrite is no flag of this command; it takes none`, and the exit status is 1

### Requirement: Global options come before the command
Before the command, `--config <file>` or `--config=<file>` SHALL name the table; `--help` SHALL print on stdout the usage line, one line per command naming its flags and one per global option, and exit 0; `--version` SHALL print `keyrotator <version>` and exit 0. `--help` and `--version` SHALL find no table and start no process. `--config` without a file SHALL print the usage line on stderr and exit 2.

#### Scenario: Help
- **WHEN** `keyrotator --help` runs outside any checkout
- **THEN** stdout holds the usage line, a line for each command the usage line names, the lines of `rotate`, `push`, `cycle` and `align` naming their flags, and a line for `--config`; no process was started, and the exit status is 0

#### Scenario: The version
- **WHEN** `keyrotator --version` runs
- **THEN** stdout is `keyrotator ` followed by the installed version, and the exit status is 0

#### Scenario: A table option without its file
- **WHEN** `keyrotator --config` runs
- **THEN** stderr holds the usage line, and the exit status is 2

### Requirement: Without a command the usage is printed
Without a command, or with a first word that is no command and no global option, the CLI SHALL print the dispatcher's usage line on stderr and exit 2, having found no table, read no file and started no process.

#### Scenario: No command
- **WHEN** `keyrotator` runs without a word, and then as `keyrotator nothing`, outside any checkout
- **THEN** stderr holds the usage line both times, stdout holds nothing, no process was started, and the exit status is 2

### Requirement: The exit status says how the command ended
A command SHALL exit 0 when it passed, 1 when it failed or its table did not load, and 2 for a usage error. An interrupt from the keyboard SHALL print `keyrotator: interrupted` on stderr, no traceback, and exit 130.

#### Scenario: Interrupted at a question
- **WHEN** the person presses Ctrl-C while `keyrotator push api` waits for a typed `yes`
- **THEN** stderr ends with `keyrotator: interrupted`, holds no `Traceback`, and the exit status is 130

### Requirement: A failure is one line
A failure the command cannot go on from SHALL print one line `keyrotator: <sentence>` on stderr and exit 1. The sentence SHALL name commands, keys, places, stores, steps, paths or line numbers, and never a value.

#### Scenario: A word that names nothing
- **WHEN** `keyrotator check nothing` runs at a terminal
- **THEN** stderr holds one line beginning `keyrotator: name one or more of:`, and the exit status is 1

### Requirement: An unexpected error is named by its class
An exception that is no failure of the tool SHALL print one line `keyrotator: stopped by <class> at <file>:<line> in <function> < ...`, its frames innermost first, and exit 1. Its message, its traceback and its locals SHALL not be printed.

#### Scenario: A try that breaks
- **WHEN** the request of the http try of `api` raises `RuntimeError` with a generated token as its message while `keyrotator check api` runs at a terminal
- **THEN** stderr holds `keyrotator: stopped by RuntimeError at ` followed by its frames, the token appears nowhere in stdout or stderr, and the exit status is 1

### Requirement: Commands that read no value run without a terminal
`targets` and `envs` SHALL run without a terminal on standard input. Every command that opens a value file or the keychain SHALL refuse without one, after its table loaded and before anything else is read, with ``keyrotator: `<command>` runs from a terminal only: nothing was read, made, set or revoked``.

#### Scenario: In a pipeline
- **WHEN** `keyrotator targets` and `keyrotator envs` run with standard input not a terminal
- **THEN** both print their tables, and both exit 0

#### Scenario: A step without a terminal
- **WHEN** `keyrotator push github-ci` runs with standard input not a terminal, while every value file and the ledger exist with mode 000
- **THEN** stderr is the one line ``keyrotator: `push` runs from a terminal only: nothing was read, made, set or revoked``, stdout is empty, and the exit status is 1

### Requirement: targets and envs read the table alone
`targets` and `envs` SHALL open no value file, ledger or keychain and call no store or provider; the one process they may start is `git`, to find the root where `KEYROTATOR_ROOT` is unset.

#### Scenario: The two tables
- **WHEN** `keyrotator targets` and `keyrotator envs` run with `KEYROTATOR_ROOT` unset and no value file in the root
- **THEN** both exit 0, and the only process either started is `git rev-parse --path-format=absolute --git-common-dir`
