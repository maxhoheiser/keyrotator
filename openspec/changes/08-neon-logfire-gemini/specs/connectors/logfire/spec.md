# Spec Delta

## Purpose

Logfire API keys as keys keyrotator issues: each key belongs to one project and may send telemetry or query it, made,
listed and revoked with a management key of the organisation, and proven by the call its holder makes.

## ADDED Requirements

### Requirement: Logfire's management calls carry the connection's key
Every call that makes, lists or revokes a key SHALL go to `https://api-eu.pydantic.dev/api/v1/api-keys/` with the
management key of its `logfire` connection as bearer. A `401` or `403` SHALL fail naming that the management key was
revoked or lacks a scope, and what a person makes and where they store it; no key SHALL be shown.

#### Scenario: A refused management key says which one to make and where to store it
- **WHEN** a new key and then the list of keys are each answered `401`, and again `403`
- **THEN** each fails naming the status, an API key of the organisation with the scopes to make, read and write API keys and to pass on `project:write_otlp` and `project:read_otlp`, and the connection's keychain item, and no message holds the management key

#### Scenario: Without a terminal the keychain is not read
- **WHEN** the Logfire provider lists its keys while standard input is no terminal
- **THEN** it fails naming the keychain as read from a terminal only, before the keychain is read and before any request

#### Scenario: A keychain without the management key says how to store one
- **WHEN** the connection's keychain item holds nothing and the provider lists its keys
- **THEN** it fails saying the keychain gives no Logfire management key and how to make and store one, and no request was sent

### Requirement: A new key is made for one project and its scopes
`rotate` SHALL send `POST /api-keys/` with `name`, the scopes of the key's grants (`send` is `project:write_otlp`,
`query` is `project:read_otlp`) and the table's `project_id`, and take the `201` answer's `token`.

#### Scenario: A new key is asked for one project and one scope
- **WHEN** the provider makes a key that sends, named `example-sdk-logfire-ci-20261209`, and the answer is `201` with a generated token
- **THEN** one `POST` names that key, `["project:write_otlp"]` and the table's `project_id`, and the provider holds the token

#### Scenario: Rotate makes the first key of a holder
- **WHEN** `rotate` runs for a Logfire key whose line is unfilled, Logfire lists an empty list of keys, makes the key and takes it for the table's project
- **THEN** the token is written into its line, the ledger records the name the `POST` sent, and the output holds neither the token nor the management key

### Requirement: A key Logfire made otherwise than asked is revoked again
Where the `201` answer names another project or other scopes than asked for, the provider SHALL revoke the key at once
and fail saying so. Where that revoke answers anything but `204`, a `404` included, or the answer holds no key, it
SHALL fail telling the person to revoke it at Logfire by its name.

#### Scenario: A key Logfire made with other scopes is revoked again
- **WHEN** the answer's `api_key` carries other scopes than asked for, more or fewer, and the `DELETE` answers `204`
- **THEN** one `DELETE` of that key's id follows, and the provider fails saying the key is revoked again

#### Scenario: A key Logfire made for another project is revoked again
- **WHEN** the answer's `api_key` names another `project_id` and the `DELETE` answers `204`
- **THEN** one `DELETE` of that key's id follows, and the provider fails saying the key is revoked again

#### Scenario: A key Logfire would not revoke again is named for a person
- **WHEN** the answer's `api_key` names another `project_id` and the `DELETE` answers `404`
- **THEN** the provider fails telling the person to revoke the key at Logfire by its name

#### Scenario: An answer without the key names the key to revoke
- **WHEN** the `201` answer holds no `token`
- **THEN** the provider fails telling the person to revoke the key at Logfire by its name

### Requirement: Keys are listed with what each may do
`list` SHALL read `GET /api-keys/`, a JSON list of up to 1 MiB, keep the keys of the table's project, leave out the
inactive ones unless deleted ones are asked for, show what each may do in the table's words and any other scope by its
own, and name a key whose scopes are not the table's. An answer that is no list SHALL fail.

#### Scenario: The keys of a project are listed with what each may do
- **WHEN** the list holds three keys of the project, one of another project, one of no project and an inactive one of the project
- **THEN** the provider lists the three with their grants in the table's words, any other scope by its own, and the inactive one too where deleted ones are asked for

#### Scenario: A listing says where a key may do something else than the table
- **WHEN** a listed key of a key that sends carries `project:read_otlp`
- **THEN** `list` names that key as allowed something else than the table says

#### Scenario: An answer that is no list lists nothing
- **WHEN** the list is answered `200` with a JSON object, and then with text that is no JSON
- **THEN** each fails naming that Logfire did not answer with a list

### Requirement: A Logfire key is revoked by its id
`prune` SHALL end a key with `DELETE /api-keys/<id>/`: `204` ends it, `404` counts as ended because a key already gone
is ended, and any other status SHALL fail naming the key's name and the status.

#### Scenario: A key is revoked by its id
- **WHEN** the provider ends the key with the id `one` and the answer is `204`
- **THEN** one `DELETE` reached `/api/v1/api-keys/one/`, and nothing fails

#### Scenario: A key already gone
- **WHEN** the `DELETE` of the key with the id `gone` is answered `404`
- **THEN** the key counts as ended, and nothing fails

#### Scenario: A revoke Logfire refuses
- **WHEN** the `DELETE` of a key named `example-sdk-logfire-ci-20261101` is answered `500`
- **THEN** the revoke fails naming `example-sdk-logfire-ci-20261101` and `500`

### Requirement: A Logfire key is proven by the call its holder makes
`check` SHALL prove a key that sends by `GET <host>/v1/info` with the bare token, whose `project_name` SHALL be the
table's project, and a key that queries by one `POST <host>/v2/query` of a count over the last minute, without asking
for the project. A refusal SHALL be named by its status.

#### Scenario: A key that sends is proven by the project Logfire takes it for
- **WHEN** `/v1/info` answers `project_name` equal to the table's project
- **THEN** `check` proves the key, and the request carried the token bare as `Authorization`

#### Scenario: A key Logfire takes for another project is not proven
- **WHEN** `/v1/info` answers a `project_name` other than the table's project
- **THEN** `check` fails naming that Logfire takes it for another project than the table's

#### Scenario: A key that queries is proven by one query
- **WHEN** a key that queries is checked and `/v2/query` answers `200`
- **THEN** `check` proves it and no request reached `/v1/info`

#### Scenario: A key Logfire refuses is not proven
- **WHEN** `/v1/info` answers `401`
- **THEN** `check` fails naming `401`

### Requirement: A Logfire try that could not be made is unanswered
Where `/v1/info` or `/v2/query` got no answer or a status of 500 or above, a Logfire key's `check_active_credentials`
SHALL answer an `Unanswered`, in the words it uses for that answer, and the `logfire` and `logfire-query` tries
SHALL fail with one. Every other failure SHALL be no `Unanswered`.

#### Scenario: A Logfire key Logfire does not answer
- **WHEN** `/v1/info` of a key that sends gets no answer, then `502`, then `401`, and `/v2/query` of a key that queries answers `503`
- **THEN** the problems of no answer, `502` and `503` are `Unanswered`, and that of `401` is not

#### Scenario: A Logfire try Logfire does not answer
- **WHEN** the `logfire` try gets no answer, the `logfire-query` try is answered `500`, and each is then answered `401`
- **THEN** the first two fail with an `Unanswered`, and the two answered `401` with no `Unanswered`

### Requirement: A token's region decides its host
The host of a token SHALL be `https://logfire-<region>.pydantic.dev` for the region its prefix `pylf_v<n>_<region>_`
names, the US host for a token without that prefix, and a region other than `eu` and `us` SHALL be refused before
anything is sent.

#### Scenario: A Logfire token names its region
- **WHEN** a token starts with `pylf_v1_eu_`
- **THEN** its host is `https://logfire-eu.pydantic.dev`

#### Scenario: A Logfire token without a region is the US
- **WHEN** a token has no `pylf_v<n>_<region>_` prefix
- **THEN** its host is `https://logfire-us.pydantic.dev`

#### Scenario: A Logfire region nobody knows is refused
- **WHEN** a token starts with `pylf_v1_ap_`
- **THEN** the call fails naming the region `ap` and that nothing was sent

### Requirement: The logfire tries ask what a holder asks
A `logfire` try SHALL send `GET <host>/v1/info` with the bare token and answer the project Logfire takes it for; a
`logfire-query` try SHALL send one `POST <host>/v2/query` of `SELECT count(*) AS points FROM metrics` since one minute
ago with `Accept: text/csv`. Another status SHALL fail naming it.

#### Scenario: Logfire gets the bare token at the host of its region
- **WHEN** the `logfire` try runs on an `eu` token and `/v1/info` answers a project name
- **THEN** it answers that Logfire takes it for that project, and the token went bare to the `eu` host

#### Scenario: Logfire is asked for one count of the last minute
- **WHEN** the `logfire-query` try runs and `/v2/query` answers `200` with text
- **THEN** the body sent holds exactly `sql` and `min_timestamp`, the latter within the last two minutes, and the try answers that Logfire answers a query

### Requirement: The Logfire types need no extra package
The `logfire` provider, connection and tries SHALL run with the core's dependencies alone, and the `[logfire]` extra
SHALL install nothing more.

#### Scenario: The logfire extra installs nothing
- **WHEN** `pyproject.toml` is read
- **THEN** the extra `logfire` lists no requirement, and `keyrotator/providers/logfire.py` imports nothing outside the standard library and the package
