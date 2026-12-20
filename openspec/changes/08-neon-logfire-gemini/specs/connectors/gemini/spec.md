# Spec Delta

## Purpose

Google AI Studio keys for the Gemini API as keys keyrotator issues: one Google project per key, limited to the Gemini
API and, where the table says so, to some callers' addresses, made through the `gcloud` CLI and proven by where they
answer.

## ADDED Requirements

### Requirement: A Gemini key is made for one project and the Gemini API alone
A `gemini` key SHALL be created with `gcloud services api-keys create --project=<project> --key-id=<name>
--display-name=<name> --api-target=service=generativelanguage.googleapis.com`, with `--allowed-ips=` the table's
addresses where it names any, and its string read with `gcloud services api-keys get-key-string <name>
--project=<project> --location=global --format=json`.

#### Scenario: A key limited to addresses
- **WHEN** `rotate` makes the key `gemini-prod-20261206` of `example-project` whose table names two addresses
- **THEN** the create command carries `--allowed-ips=` with both, the key string is read with `get-key-string`, no command line holds the key, and its line holds the answer's `keyString`

#### Scenario: A key without addresses
- **WHEN** the table names no address
- **THEN** the create command carries no `--allowed-ips`

### Requirement: A Gemini key whose string cannot be read is named for deletion
Where `get-key-string` fails, or answers no `keyString`, after the key was created, `rotate` SHALL fail telling the
person to delete the key at Google by its name, and write nothing.

#### Scenario: A key whose string cannot be read
- **WHEN** the key `gemini-prod-20261206` is created and `get-key-string` fails, and then answers JSON without `keyString`
- **THEN** each `rotate` fails telling the person to delete `gemini-prod-20261206` at Google, and no file changed

### Requirement: Gemini keys are listed by id, name and creation
`list` SHALL read `gcloud services api-keys list --project=<project> --format=json`, with `--show-deleted` where deleted
keys are asked for, and show each key by the last part of its `name`, its `displayName` and its `createTime`.

#### Scenario: The keys of the project
- **WHEN** the list answers one key named `projects/1/locations/global/keys/gemini-prod-20261206`
- **THEN** `list` shows `gemini-prod-20261206` with its display name and creation time

### Requirement: A Gemini key is deleted by its id
`prune` SHALL end a key with `gcloud services api-keys delete <id> --project=<project> --location=global`.

#### Scenario: A key is deleted by its id
- **WHEN** `prune` ends the key `gemini-prod-20261101`
- **THEN** exactly that `gcloud services api-keys delete` command ran

### Requirement: A Gemini key is proven by where it answers
`check` SHALL read `GET https://generativelanguage.googleapis.com/v1beta/models?pageSize=1` with the key as
`x-goog-api-key`: `200` proves a key with no addresses; a `403` whose reason is the one Google gives a caller outside
a key's allowed addresses (VENDOR-FACTS §10) proves one limited to other callers' addresses. Another answer, a `403`
of another reason or of none included, SHALL be named with its status, its reason where it has one, and what is right.

#### Scenario: A key without addresses answers here
- **WHEN** a key whose table names no address is answered `200`
- **THEN** `check` proves it

#### Scenario: A key limited to addresses is refused here
- **WHEN** a key whose table names addresses is answered `403` with the reason of a caller outside its allowed addresses
- **THEN** `check` proves it

#### Scenario: A limited key that answers here
- **WHEN** a key whose table names addresses is answered `200`
- **THEN** `check` fails naming `200`, that `403` is right, and that it should answer its application's addresses alone

#### Scenario: A limited key refused for another reason
- **WHEN** a key whose table names addresses is answered `403` with another reason, and then `403` with no reason
- **THEN** `check` proves it neither time, and each line names `403`, the reason Google gave or that it gave none, and the address block as what is right

### Requirement: The gemini try answers from this machine
A `gemini` try SHALL read the models with the line's key and answer that the Gemini API answers from this machine on
`200`; a `403` with the reason of a caller outside a key's allowed addresses SHALL fail as a key limited to other
addresses does, and another status or reason SHALL fail naming it.

#### Scenario: A Gemini key of no table has to answer from this machine
- **WHEN** the try runs and the models answer `403` with the reason of a caller outside the key's allowed addresses, then `200`
- **THEN** the first fails as a key limited to other addresses does, the second answers that the Gemini API answers from this machine, and the key went as `x-goog-api-key`

#### Scenario: A 403 of the try without the address block
- **WHEN** the try runs and the models answer `403` with another reason
- **THEN** it fails naming `403` and that reason, and not as a key limited to other addresses

### Requirement: A Gemini try that could not be made is unanswered
Where the models got no answer or a status of 500 or above, a Gemini key's `check_active_credentials` SHALL answer
an `Unanswered`, in the words it uses for that answer, and the `gemini` try SHALL fail with one. Every other
failure SHALL be no `Unanswered`.

#### Scenario: Google does not answer a check or the try
- **WHEN** `check` of a key and the `gemini` try each get no answer, then `503`, then `400`
- **THEN** each of the four answers to no answer and `503` is an `Unanswered`, and the two answers to `400` are not

### Requirement: The Gemini types need no extra package
The `gemini` provider and try SHALL run with the core's dependencies and the `gcloud` CLI, and the `[gemini]` extra
SHALL install nothing more. A missing `gcloud` SHALL be named by the process runner before anything is sent.

#### Scenario: The gemini extra installs nothing
- **WHEN** `pyproject.toml` is read
- **THEN** the extra `gemini` lists no requirement, and `keyrotator/providers/gemini.py` imports nothing outside the standard library and the package

#### Scenario: No gcloud on the PATH
- **WHEN** `rotate` makes a Gemini key and `gcloud` is not on the `PATH`
- **THEN** it fails naming `gcloud` as not installed or not on the `PATH`, and nothing was written
