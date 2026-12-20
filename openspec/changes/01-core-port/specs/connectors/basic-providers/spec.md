# Spec Delta

## Purpose

The two providers no service API backs: a key a person makes and ends by hand, tried with the call its holder signs in
with, and a random secret keyrotator makes itself; for both the ledger is the only list of their keys.

## ADDED Requirements

### Requirement: A key made by hand is tried with the call its holder signs in with
`check` of a key made by hand SHALL read it and the lines its try needs from its files, try it with the key under its
role and each other line under its argument, a line of `also` only where the file fills it, record it under its base
and the day, and print the service's answer, never the key.

#### Scenario: Tried and recorded
- **WHEN** `check api` runs on three files that hold one token and its base URL
- **THEN** the service is called once with the token and the base, the ledger records `api-<day>`, and the output says "api: ok, the files hold api-<day>; the service answers" without the token

#### Scenario: A line the try takes where a file fills it
- **WHEN** the file fills `API_OPTION`, and later does not
- **THEN** the first try gets `option`, the second does not

#### Scenario: A key over lines
- **WHEN** the token is a quoted value over three lines
- **THEN** it is tried and recorded whole, and no line of it is printed

#### Scenario: Refused
- **WHEN** the service refuses the token
- **THEN** `check api` exits 1 naming the refusal, records nothing and prints no token

### Requirement: A shared key is one value in every file
A key shared by several files SHALL be one value in all of them, with the same lines beside it that its try reads; a
file that differs SHALL be named, and nothing tried or recorded.

#### Scenario: Another token in one file
- **WHEN** `.env.github.cd` holds another token
- **THEN** `check api` exits 1 with ".env.test and .env.github.ci and .env.github.cd hold different keys"

#### Scenario: Another base in one file
- **WHEN** one file holds another `API_BASE_URL`
- **THEN** `check api` exits 1 with "differ in API_BASE_URL, which the key is tried with"

### Requirement: A new key by hand is the next record
A key made by hand that the ledger does not know SHALL be recorded as the next of its name, `-2` after the day where
the day is taken; an earlier key in the files again SHALL be refused, naming where a new one is made.

#### Scenario: Renewed, then the earlier one again
- **WHEN** a second token replaces the first and is checked, and then the first is written back
- **THEN** the second record is `<first>-2` "after <first>", and the next check fails with "the files hold <first> again, which <second> replaced; a new one is made by hand: made there"

### Requirement: rotate of a key made by hand names what a person does
`rotate` of a key made by hand SHALL make and write nothing. It SHALL name the key as due with where the next is made
and every line it goes into once it is the settings' maximum age in the files or with `--force`, name a line never
filled with where its first is made, and send a key the ledger does not know to `check`.

#### Scenario: Not due
- **WHEN** the recorded key is 0 days in the files
- **THEN** `rotate api` says "is 0 day(s) in the files, under 90: none due" and names `check api` next

#### Scenario: Due
- **WHEN** the recorded key is older than 90 days
- **THEN** `rotate api` names "TO RENEW BY HAND", the three lines it goes into and `check api`, and ends "1 to make or renew by hand"

#### Scenario: Forced
- **WHEN** `rotate api --force` runs for a key that is not due
- **THEN** it names "TO RENEW BY HAND"

#### Scenario: Never filled
- **WHEN** one file holds the placeholder
- **THEN** `rotate api` says "TO MAKE BY HAND, API_TOKEN of .env.github.ci is not filled: made there."

#### Scenario: Unknown to the ledger
- **WHEN** no key is recorded
- **THEN** `rotate api` sends the key to `check api` and counts nothing to make by hand

#### Scenario: Nothing written
- **WHEN** `rotate all --force` runs
- **THEN** no file changes, the service is not called and `gh` is not called

### Requirement: push of a key made by hand takes the ledger's word
`push` of a key made by hand SHALL try nothing and send only a key the ledger records; one it does not know SHALL be
named with `check` and sent nowhere.

#### Scenario: Not recorded
- **WHEN** `push api` runs before `check api`
- **THEN** it exits 1 with "NOT PUSHED to GitHub environment ci: the ledger does not know the key of the files; `check api` records it", sets nothing and asks nothing

### Requirement: prune of a key made by hand asks whether the earlier one is ended
`prune` of a key made by hand SHALL end nothing itself: once every store holds the newest it SHALL ask whether the
earlier one is ended where the provider says and forget it on a yes, keep it otherwise, and forget it unasked where a
new key ends the earlier by itself.

#### Scenario: One record
- **WHEN** one key is recorded
- **THEN** `prune api` says "nothing to end (1 recorded)" and names `list api`

#### Scenario: A yes
- **WHEN** two keys are recorded, both stores hold the newest and the answer is yes
- **THEN** it asks "<first>: end it there. Is it ended?", says it keeps the second, and the ledger holds the second alone

#### Scenario: A no
- **WHEN** the answer is not yes
- **THEN** it says "the ledger keeps <first>: `prune api` asks again", exits 0 and both records stay

#### Scenario: Ended by its successor
- **WHEN** the provider of a password says nothing about ending the earlier one
- **THEN** `prune site-ci` says "ended by the one that replaced it; the ledger forgets it" without a question

### Requirement: A line not filled waits
A key made by hand whose line is not filled SHALL be named as waiting with where its key is made, and fail no step.

#### Scenario: A placeholder in one file
- **WHEN** `.env.github.cd` holds `change-me`
- **THEN** `check api` exits 0 with "api: waits: API_TOKEN of .env.github.cd is not filled; `rotate api` says ..." and tries nothing

### Requirement: One key per file that holds a variable
The helper for keys a person makes per holder SHALL give one key per file, named after the key and the holder, each
with one target, so each holder is tried, recorded and sent alone.

#### Scenario: Two holders
- **WHEN** a variable is held by two files under two holder names
- **THEN** there are two keys `<name>-<holder>`, each with the one target of its file

### Requirement: A secret is made here
`rotate` of a secret made here SHALL make a random URL-safe secret of 64 characters, write it into every target file
and record it, print its name and that nothing runs on it before `push` with the provider's cost, and print no secret.
A known secret under the maximum age SHALL not be made again without `--force`.

#### Scenario: A first secret
- **WHEN** `rotate` runs for a secret made here whose line is not filled
- **THEN** every target file holds one new 64-character secret, the ledger records it, no store is set, and the output names it without the secret

#### Scenario: A known secret under the maximum age
- **WHEN** the recorded secret is younger than the maximum age, with and then without `--force`
- **THEN** without `--force` none is made and the output says so, with `--force` a new one is written

### Requirement: A secret made here is held to its length
`check` of a secret made here SHALL hold it to the provider's least length, saying how long it is and that no service
can try it, and fail a shorter one.

#### Scenario: Long and short
- **WHEN** the file holds a secret of 64 characters and the least is 32, and then one of 8
- **THEN** the first is recorded with "64 characters, which <owner> starts with; no service can try it", the second fails with "it has 8 characters"

### Requirement: A provider says itself that nothing lists its keys
A provider SHALL be one whose keys the ledger lists where it says so itself; a key made by hand and a secret made here
SHALL be such keys.

#### Scenario: Listed and not
- **WHEN** a provider that says nothing lists its keys, one made by hand, and one that says it lists them are asked
- **THEN** the first two are unlisted and the third is listed
