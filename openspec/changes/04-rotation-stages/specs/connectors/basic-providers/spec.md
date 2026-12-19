# Spec Delta

## MODIFIED Requirements

### Requirement: rotate of a key made by hand names what a person does
`rotate` of a key made by hand SHALL make and write nothing. Unless the files hold its pending version, it SHALL
name the key as due with where the next is made and every line it goes into once it is the settings' maximum age in
the files or with `--force`, name a line never filled with where its first is made, and send a key the ledger does
not know to `check`. Otherwise it SHALL name that version as `rotate` names one.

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

#### Scenario: A renewal by hand not yet verified
- **WHEN** a person's renewal of `api` was recorded by `check` and is pending, the files hold it, and `rotate api` runs, and then `rotate api --force`
- **THEN** neither names "TO RENEW BY HAND"; the first names the pending version, `push api` and `verify api` and exits 0; the second names `push api` and `verify api`, then "or write a new key into the files, then `check api`", and exits 1

### Requirement: A secret is made here
`rotate` of a secret made here SHALL make a random URL-safe secret of 64 characters, write it into every target file
and record it, print its name and that nothing runs on it before `push` with the provider's cost, and print no secret.
A known secret under the maximum age SHALL not be made again without `--force`, and none while the files hold a
pending one.

#### Scenario: A first secret
- **WHEN** `rotate` runs for a secret made here whose line is not filled
- **THEN** every target file holds one new 64-character secret, the ledger records it, no store is set, and the output names it without the secret

#### Scenario: A known secret under the maximum age
- **WHEN** the recorded secret is current and younger than the maximum age, without and then with `--force`
- **THEN** without `--force` none is made and the output says so, with `--force` a new one is written

#### Scenario: A pending secret
- **WHEN** `rotate` made a secret that no store holds yet, and `rotate --force` runs again
- **THEN** no secret is made, the files are unchanged, and the step exits 1 naming the pending version, `push` and `verify`, and neither deleting it nor `check`

### Requirement: prune of a key made by hand asks whether the earlier one is ended
`prune` of a key made by hand SHALL end nothing itself: once every store holds the key it keeps, the version the
files hold, it SHALL ask whether the others are ended where the provider says and forget them on a yes, keep them
otherwise, and forget them unasked where a new key ends the earlier by itself.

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

#### Scenario: A given-up renewal
- **WHEN** `api` has a current version the files and both stores hold and a later renewal `rotate api` gave up, and the answer is yes
- **THEN** it asks "<renewal>: end it there. Is it ended?", says it keeps the current one, the ledger holds the current version alone, and the step exits 0
