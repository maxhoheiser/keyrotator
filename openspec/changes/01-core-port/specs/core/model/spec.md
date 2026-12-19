# Spec Delta

## Purpose

The data every step works on: the Config that carries one repository's table and settings to every step, the lines
a target becomes, and the operations every provider and store offers under their Infisical names.

## ADDED Requirements

### Requirement: One Config carries a table to every step
Every step SHALL take a Config that holds the root, the places, keys, probes, connections, stand-ins, untried
patterns, the tools' environment and the settings. No module of the package SHALL keep a table or a setting in a
global, so two Configs SHALL run one after the other in one process, each on its own files.

#### Scenario: A Config made with its root alone
- **WHEN** a Config is made with a root and nothing else
- **THEN** it holds no place, key, probe or connection, and its stand-ins, untried patterns and environment are empty

#### Scenario: Two tables in one process
- **WHEN** `validate` runs on one Config and then on a second Config with another root and other places
- **THEN** each run prints only the places of its own Config and reads only the value files under its own root

### Requirement: Settings and their defaults
The settings SHALL default to a maximum age of 90 days, an expiry warning of 14 days, the templates folder
`env.examples`, the ledger `.env.keys.json` and no extra paths. Every step SHALL read the maximum age, the templates
folder (under the root unless it is absolute) and the ledger from the Config's settings; the process runner and the
OpenRouter try SHALL use the extra paths and the warning they are made with.

#### Scenario: The defaults
- **WHEN** settings are made without an argument
- **THEN** they hold 90 days, 14 days, `env.examples`, `.env.keys.json` and no extra path

#### Scenario: Another maximum age
- **WHEN** the settings say 30 days and the ledger records a key made by hand 31 days ago
- **THEN** `rotate` names that key `TO RENEW BY HAND` without `--force`

#### Scenario: Another templates folder
- **WHEN** the settings name the templates folder `config/templates`, and then an absolute folder `templates` outside the root, and the value file of one place is missing
- **THEN** `validate` reads each template from that folder, and the missing file's failure says "it is filled from templates/env.example.github.pr-review"

### Requirement: The lines one key becomes
A target SHALL give the lines its key is written as: the secret under its variable, and the public half under its
second variable where the key is a pair. Where the key is the password inside a connection URL the line SHALL be the
whole URL, and a URL without a password SHALL be refused naming its variable and its file, never its text.

#### Scenario: A pair
- **WHEN** a target with a second variable is given a key with a public half
- **THEN** its lines are the public half under the second variable and the secret under the first

#### Scenario: A password inside a URL
- **WHEN** a target that signs in as a user reads a connection URL with a password
- **THEN** the key is the password and its line is the whole URL as the file holds it

#### Scenario: A URL without a password
- **WHEN** such a target reads a URL that has no password
- **THEN** it raises a failure naming the variable and the file, and the failure holds no part of the URL

### Requirement: The operations of a provider and a store
A provider SHALL offer `scope`, `issue_credentials`, `revoke_credentials`, `check_active_credentials` and
`list_credentials`, and one that renews in place `rotate_credentials`. A store SHALL offer `label`, `restarts`,
`production`, `sync_secrets`, `get_secrets`, `holds`, `copies`, `restart`, `holders`, `plan` and `apply`. No
built-in SHALL keep a key tool name for an operation.

#### Scenario: The built-ins under their new names
- **WHEN** each built-in provider and store of the package is checked against its protocol
- **THEN** it offers every operation of the protocol and none of `create`, `issued`, `revoke`, `probe` or `push`

### Requirement: A built-in is made with what it calls out through
Every built-in that runs a tool, sends a request or reads a keychain SHALL take its process runner (for a GitHub
store, the table's `gh`), its HTTP call or its keychain as a field without a default, so that one made without it
fails when it is made, before anything is run, sent or read.

#### Scenario: Made without a seam
- **WHEN** the `gh` of a table, a GitHub store, an OpenRouter key, the OpenRouter try, the `security` keychain, the keyring keychain and a keychain connection are each made without their runner, `gh`, HTTP call, keyring backend or keychain
- **THEN** each raises a `TypeError` when it is made, and no tool runs, no request is sent and no keychain is read

### Requirement: The package holds no owner's value
No module of the package SHALL define the key tool's owner constants `OPENROUTER_WORKSPACE`, `OPENROUTER_KEYCHAIN`,
`EXTRA_PATHS`, `TEMPLATES`, `LEDGER`, `MAX_AGE_DAYS` or `EXPIRY_WARNING_DAYS`, or hold an absolute local path: what
one repository holds comes from its Config.

#### Scenario: A search of the package
- **WHEN** the package's modules are searched for those constant names and for a string that starts with `/Users/`,
  `/home/` or `/opt/`
- **THEN** none is found
