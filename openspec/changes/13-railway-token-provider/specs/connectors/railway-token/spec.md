# Spec Delta

## Purpose

Railway project tokens as keys keyrotator makes: one token per Railway environment, made with `projectTokenCreate`,
listed with `projectTokens`, tried with `projectToken` and deleted with `projectTokenDelete` once nothing may still
hold it, its value never shown (VENDOR-FACTS §3).

## ADDED Requirements

### Requirement: A token is made for the provider's environment
`issue_credentials` SHALL send one `projectTokenCreate` whose input holds the provider's `projectId` and
`environmentId` and the new key's name, with the connection's token as `Authorization: Bearer`, and answer the string
Railway answers as the new token. It SHALL never send the mutation a second time for one name.

#### Scenario: Through rotate
- **WHEN** `rotate railway-production --force` runs for a key whose provider names `prj-1` and `env-1`, and `projectTokenCreate` answers a generated token that `projectToken` answers with `prj-1` and `env-1`
- **THEN** exactly one `projectTokenCreate` is sent, naming `prj-1`, `env-1` and `deploy-production-` followed by the UTC day, with the connection's token as `Authorization: Bearer`; the target file holds the generated token, and `rotate` exits 0

### Requirement: A refused create changes nothing
A `projectTokenCreate` answered with a status from 400 to 499, or with a status below 500 and `errors`, SHALL fail
`rotate` with 07's failure line for that answer. No target file and no ledger record SHALL change, and no second
`projectTokenCreate` SHALL be sent.

#### Scenario: Railway refuses the create
- **WHEN** `projectTokenCreate` is answered `200` with one error whose `extensions.code` is `EXAMPLE_CODE`
- **THEN** `rotate` names "Railway answered projectTokenCreate with status 200 and 1 error(s) (code EXAMPLE_CODE), using the connection railway-admin", exactly one `projectTokenCreate` was sent, no target file and no ledger record changes, and it exits 1

### Requirement: A create without a readable answer names the token that may exist
Where `projectTokenCreate` gets no HTTP answer, a status of 500 or above, or a `2xx` answer without errors whose
`projectTokenCreate` is no non-empty string, `rotate` SHALL fail with 07's line for that answer followed by the new
key's name as a token that may exist in the project's environment and how to find and delete it. It SHALL write
nothing and send no second `projectTokenCreate`.

#### Scenario: No answer to the create
- **WHEN** `projectTokenCreate` gets no HTTP answer
- **THEN** `rotate` names "Railway did not answer projectTokenCreate: a token named deploy-production-<day> may exist in prj-1/env-1; `list railway-production` shows it, delete it on the project's settings, Tokens", exactly one `projectTokenCreate` was sent, no target file changes, and it exits 1

#### Scenario: A gateway error
- **WHEN** `projectTokenCreate` is answered `502` without `errors`
- **THEN** `rotate` names "Railway answered projectTokenCreate with status 502 and 0 error(s), using the connection railway-admin: a token named deploy-production-<day> may exist in prj-1/env-1; `list railway-production` shows it, delete it on the project's settings, Tokens", exactly one `projectTokenCreate` was sent, no target file changes, and it exits 1

#### Scenario: An empty token
- **WHEN** `projectTokenCreate` is answered `200` with an empty string
- **THEN** `rotate` names "Railway's answer to projectTokenCreate cannot be read: a token named deploy-production-<day> may exist in prj-1/env-1", no target file changes, and it exits 1

### Requirement: A token is proven by the project and environment Railway names for it
`check_active_credentials` SHALL send `projectToken { projectId environmentId }` with the held token as
`Project-Access-Token` and no `Authorization`, and prove it only where both equal the provider's project and
environment. It SHALL send no other request.

#### Scenario: A token of its environment
- **WHEN** `check railway-production` runs on a file whose line holds a generated token the ledger records, and `projectToken` answers `prj-1` and `env-1`
- **THEN** `check` names "Railway takes it as a token of prj-1/env-1", its one request carried the token as `Project-Access-Token` and no `Authorization`, and it exits 0

#### Scenario: A token of another environment
- **WHEN** `projectToken` answers `prj-1` and `env-2`
- **THEN** `check` names "Railway takes it as a token of another project or environment" and exits 1

### Requirement: Only the tokens of the provider's environment are listed
`list_credentials` SHALL read `projectTokens` of the provider's project and answer each token whose `environmentId` is
the provider's environment, by its id, its name and its creation time. No request SHALL select `displayToken`.

#### Scenario: Tokens of two environments
- **WHEN** `projectTokens` answers `deploy-production-20261201` of `env-1` and `deploy-production-20261202` of `env-2`
- **THEN** `list railway-production` names `deploy-production-20261201` and not `deploy-production-20261202`, and no request selects `displayToken`

### Requirement: Every page of the tokens is read
`list_credentials` SHALL ask for the page after the last one Railway answered for as long as Railway names a further
page, and answer the tokens of every page.

#### Scenario: Two pages
- **WHEN** the first answer of `projectTokens` holds one token of `env-1` and names a further page, and the second answer holds another token of `env-1` and names none
- **THEN** exactly two `projectTokens` requests are sent, the second asking for the page after the first, and both tokens are listed

### Requirement: A list of tokens it cannot read fails
An answer to `projectTokens` without a list of tokens, or with a token that lacks an id, a name, an environment or a
creation time that reads as a UTC time, SHALL fail naming `projectTokens`, and SHALL never be read as a shorter list.

#### Scenario: A token without a creation time
- **WHEN** `prune railway-production` runs and `projectTokens` answers a token without its creation time
- **THEN** `prune` names "Railway's answer to projectTokens cannot be read", sends no `projectTokenDelete`, and exits 1

#### Scenario: An answer without its tokens
- **WHEN** `projectTokens` is answered `200` with a `projectTokens` that holds no list of tokens
- **THEN** `list railway-production` names "Railway's answer to projectTokens cannot be read" and exits 1

### Requirement: A token is deleted by its id
`revoke_credentials` SHALL send one `projectTokenDelete` with the issued token's id and the connection's token as
`Authorization: Bearer`; an answer `true` ends the token.

#### Scenario: Prune ends the earlier token
- **WHEN** `prune railway-production` runs, `projectTokens` lists `deploy-production-20261201` and the newer `deploy-production-20261221` of `env-1`, the file holds the newer one, the key has no store, and the person types `yes`
- **THEN** exactly one `projectTokenDelete` is sent, naming the id of `deploy-production-20261201`, the output names that token as revoked, and `prune` exits 0

### Requirement: A token the list no longer holds counts as ended
Where `projectTokenDelete` fails, answers `false` or answers without its field, the provider SHALL read
`projectTokens` once more and count the token as ended where no token of its id is listed; where one still is,
`prune` SHALL fail naming the token's name and id and that a person deletes it on the project's settings, Tokens.

#### Scenario: Gone since the list
- **WHEN** the `projectTokenDelete` of `deploy-production-20261201` is answered `200` with one error, and the next `projectTokens` no longer lists its id
- **THEN** the output names `deploy-production-20261201` as revoked, no second `projectTokenDelete` is sent, and `prune` exits 0

#### Scenario: Still listed
- **WHEN** the `projectTokenDelete` of `deploy-production-20261201`, id `tok-1`, is answered `false`, and the next `projectTokens` still lists `tok-1`
- **THEN** `prune` names "deploy-production-20261201 (id tok-1) is still listed in prj-1/env-1: delete it on the project's settings, Tokens", and exits 1

### Requirement: No token is deleted while a store or a run may hold the earlier one
`prune` SHALL send no `projectTokenDelete` while the files, a store or a copy of one lack the newest token, or while a
run that started before a store held the newest token may still be running.

#### Scenario: A run from before
- **WHEN** `prune railway-production` runs for a key whose target is the GitHub environment `production`, which holds the newest token since `2026-12-21T10:00:00Z`, and a run of that environment started at `2026-12-21T09:58:00Z` is still running
- **THEN** `prune` prints `NOTHING REVOKED` with "1 workflow run(s) from before RAILWAY_TOKEN was set in GitHub environment production are still going", sends no `projectTokenDelete`, and exits 1

#### Scenario: A store without the newest token
- **WHEN** the file holds the newest token, and the secret of the GitHub environment `production` was set before that token went into the file
- **THEN** `prune` prints `NOTHING REVOKED` naming the environment, sends no `projectTokenDelete`, and exits 1

### Requirement: Neither a new token nor the connection's token is shown
No output, log line, exception, `repr` or command line SHALL hold a token Railway answers or the connection's token,
and the provider SHALL start no process.

#### Scenario: Two cycles with generated tokens
- **WHEN** `cycle railway-production --force` runs twice for a key whose one target is a file without a store, with a generated connection token and a generated token in each `projectTokenCreate` answer, the second `prune` answered `yes`
- **THEN** the captured output, the log and every exception hold none of the three tokens, the second `prune` sent one `projectTokenDelete`, and no process was started
