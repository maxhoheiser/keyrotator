# Spec Delta

## MODIFIED Requirements

### Requirement: list reads the ledger and no value file
`list` SHALL show per key what its provider issued, or for a key no provider lists what the ledger recorded, and
where each stands: its stage (`PENDING`, `current`, `previous`), in the files, `REPLACED`, `UNKNOWN` or `DUE`,
ending with the counts, pending included. A pending version SHALL never be `DUE`. It SHALL open no value file, SHALL
need no terminal for a key whose provider reads no management credential, and SHALL write nothing.

#### Scenario: Replaced, due and shared
- **WHEN** a key made by hand was renewed once and its renewal verified, its newest is 90 days old, another key holds the same value, and no terminal is there
- **THEN** `list` exits 0 naming the first `REPLACED`, the second `DUE`, "the same value as review", and "1 replaced ... 1 due"

#### Scenario: A pending version
- **WHEN** a key made by hand was renewed once and its renewal is 90 days in the files but not verified
- **THEN** `list` names the renewal `PENDING` with since when, `push api` and `verify api`, never `DUE`, names the first "current until `verify api` makes" the renewal current, and its closing line counts "1 pending"

### Requirement: rotate of a provider that renews in place is the provider's
`rotate` SHALL hand a key whose provider renews in place to that provider's `rotate_credentials` with the Config and
`--force`, once every target file exists and the files hold no pending version of the key; a missing file SHALL be
named first and nothing renewed.

#### Scenario: Own rotation
- **WHEN** `rotate own` runs, and then `rotate own --force`
- **THEN** the provider renews twice, without and with force

#### Scenario: A missing file
- **WHEN** the file of such a key does not exist
- **THEN** `rotate own` exits 1 with "own: FAILED: .env.test does not exist in" and the provider renews nothing

#### Scenario: A pending version
- **WHEN** such a key has a pending version the files hold, and `rotate own` runs, and then `rotate own --force`
- **THEN** the provider renews nothing, the first exits 0 naming the pending version, and the second exits 1 naming `push own` and `verify own`, and neither deleting it nor `check own`

#### Scenario: A missing file beside a pending version
- **WHEN** the file of such a key does not exist and the key has a pending version
- **THEN** `rotate own` exits 1 with "own: FAILED: .env.test does not exist in" and the provider renews nothing

### Requirement: verify proves every store of a key without trying it
`verify` SHALL prove every store of a key by a value it gives back or by a secret's date since the version the files
hold went into them, try no key and record no key, send a key the ledger does not know to `check`, and count a store
that cannot be asked as not proven.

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

### Requirement: prune ends nothing while a store lacks the newest key
`prune` SHALL end no earlier key, ask nothing and fail while the files, a store or a copy of one does not hold the
key it keeps, naming why and when to run it again. The key it keeps SHALL be the newest one the ledger does not hold
as `previous`, so that a version `rotate` gave up is ended as an earlier key: revoked from its provider's list, or
forgotten after `prune`'s question.

#### Scenario: A store that lacks it
- **WHEN** the second store's secret was set before the newest record
- **THEN** `prune api` exits 1 with "NOTHING ENDED" naming that store, asks nothing and keeps both records

#### Scenario: A given-up key newer than the files' key
- **WHEN** `api`, a key of a provider that issues keys, has a current version the files and every store hold and a newer version `rotate` gave up, the provider lists both, and `prune api` gets yes
- **THEN** it keeps the current key, revokes the given-up one, names it as forgotten, the ledger holds the current version alone, and the step exits 0

#### Scenario: A given-up secret
- **WHEN** a secret made here has a current version the files and every store hold and a newer version `rotate` gave up, and `prune` of that key gets yes
- **THEN** it keeps the current secret, asks whether the given-up one is ended, the ledger holds the current version alone, and the step exits 0

## ADDED Requirements

### Requirement: rotate issues no second pending key
While the files hold a key's pending version and `rotate` keeps it, `rotate` SHALL issue, write and renew nothing for
the key, name the pending version and since when it is in the files, name `push <key>` and `verify <key>`, and fail
nothing for that key.

#### Scenario: rotate after a push that was declined
- **WHEN** a key of a provider that issues keys has a pending version the files hold, which that provider lists as made 91 days ago, and `rotate` runs without `--force`
- **THEN** the provider issues nothing, the files are unchanged, the output names the pending version, since when it is in the files, `push` and `verify`, and the step exits 0

### Requirement: rotate --force with a pending version is refused
`rotate --force` of a key whose pending version the files hold and `rotate` keeps SHALL issue, write and renew
nothing for it and fail, naming `push <key>` and `verify <key>` and the way to give the version up its provider
leaves: deleting it at the provider for a key its provider lists, a new key written into the files with
`check <key>` for a key made by hand, none for a secret made here or a key its provider renews in place.

#### Scenario: Forced while pending
- **WHEN** `rotate --force` runs for a key of a provider that issues keys whose pending version that provider still lists
- **THEN** the provider issues nothing, the files are unchanged, the output names the pending version, `push`, `verify` and deleting it at the provider, and the step exits 1

### Requirement: A pending version is given up only when its key is refused
Where a provider that lists its keys does not list a pending version the files hold, `rotate` SHALL try the files'
key once. Where the provider refuses it, it SHALL make the version `previous`, say its provider neither lists nor
accepts it, and go on as for a key without one. Where the key answers or the try could not be made, it SHALL keep it
pending, issue nothing, and name it, with why the try could not be made.

#### Scenario: Not listed and refused, then forced
- **WHEN** a key's pending version is not in its provider's list, the provider refuses the files' key, and `rotate --force` runs
- **THEN** the output names the given-up version, the provider issues one new key, the files hold it, and the ledger holds it as the only pending version and the refused one as `previous`

#### Scenario: Not listed, but its key still answers
- **WHEN** a key is due, its pending version is not in its provider's list, the files' key still answers its try, and `rotate` runs without `--force`
- **THEN** the provider issues nothing, the files are unchanged, the ledger keeps the pending version, the output names it with `push` and `verify`, and the step exits 0

#### Scenario: A try that could not be made
- **WHEN** a key's pending version is not in its provider's list, the provider does not answer the try of the files' key, and `rotate --force` runs
- **THEN** the provider issues nothing, the ledger keeps the pending version, the output names it and that the try could not be made, and the step exits 1

### Requirement: rotate gives up a pending version the files no longer hold
Where the files no longer hold a key's pending version, `rotate` SHALL make it `previous`, say so, and go on as for a
key without one, with or without `--force`, the current one staying current; where a new key ends the earlier by
itself, it SHALL say the files may hold a key its service no longer accepts and name `rotate <key> --force`. If the
target files hold different keys, it SHALL keep it, say so, and fail.

#### Scenario: A listed key whose files hold the current key again
- **WHEN** `api`, a key of a provider that issues keys, has a current version and a pending one made today, the files hold the current key again, and `rotate api` runs without `--force`
- **THEN** the pending version is `previous`, the current one stays `current`, the output names the given-up version, the provider issues nothing, and `check api` then exits 0 naming the current key

#### Scenario: A secret made here whose files hold the current secret again
- **WHEN** a secret made here has a current version and a pending one, the files hold the current secret again, and `rotate --force` runs
- **THEN** the earlier pending version is `previous`, a new secret is written into every target file and recorded as the only pending version, and the step exits 0

#### Scenario: A key renewed in place whose files hold the current key again
- **WHEN** `own`, a key its provider renews in place, has a current version and a pending one, the files hold the current key again, and `rotate own` runs
- **THEN** the pending version is `previous`, and the output names it, says the files may hold a key its service no longer accepts, and names `rotate own --force`

#### Scenario: Files that hold different keys
- **WHEN** a key has a pending version, one target file holds it and the other the current key, and `rotate` runs without `--force`
- **THEN** the version stays `pending`, the output names it and that the files hold different keys, the provider issues nothing, the files are unchanged, and the step exits 1

### Requirement: A store that held a given-up version is proven anew
A store the ledger saw holding another version after the version the files hold went into them SHALL count as
holding the files' key only where it is proven or set after the last such time, in `push`, `verify` and `prune`
alike, so that no key `rotate` gave up is ended while a store holds it. A store proven to hold the files' key again
SHALL be dated on that version from then.

#### Scenario: Pushed, then given up
- **WHEN** `push` set `api`'s pending version in both stores, the files then hold the current key again, and `rotate api` gave the pending version up
- **THEN** `verify api` exits 1 naming both stores, `prune api` revokes nothing, and once `push api` set both stores again `verify api` exits 0

#### Scenario: Proven by its value after a give-up
- **WHEN** `ci`, a store that gives its value back, was seen holding `api`'s current version, then its pending version, which `rotate api` gave up, and holds the current key again when `verify api` runs
- **THEN** `verify api` exits 0, and the ledger dates `ci` on the current version later than on the given-up one

### Requirement: check records a key as current or pending
Where `check` records a key the ledger does not know, it SHALL record it `current` if the key has no version yet, and
`pending` otherwise; a pending version the files no longer hold SHALL then become `previous`. Files that hold a
version the ledger knows other than the one it says they hold (its pending, else its current one) SHALL fail,
naming both, and where that one is pending, `rotate <key>`, which gives it up.

#### Scenario: A first check
- **WHEN** `check api` records the key of the files and the ledger has no version of `api`
- **THEN** that version is `current`

#### Scenario: A renewal by hand
- **WHEN** a person writes a new key into the files of `api` and `check api` records it
- **THEN** the new version is `pending`, the earlier one stays `current`, and the output says it is recorded after the earlier one

#### Scenario: A second renewal before verify
- **WHEN** a person writes yet another key into the files while a pending version exists and `check api` records it
- **THEN** the new version is `pending`, the earlier pending version is `previous`, and the current version stays `current`

#### Scenario: The current version again while one is pending
- **WHEN** `api`, a key made by hand, has a current version and a pending renewal, the files hold the current key again, and `check api` runs
- **THEN** it exits 1 naming the current version as held again, a new one made by hand, and "`rotate api` gives up" the renewal; after `rotate api`, `check api` exits 0

#### Scenario: A version given up in the files
- **WHEN** `api`, a key of a provider that issues keys, has a current version and a later one `rotate api` gave up, the files hold the given-up key, and `check api` runs
- **THEN** it exits 1 naming the given-up version as given up for the current one, and `rotate api --force`

### Requirement: verify makes a pending version current
Where every store of a key and every copy of one is proven to hold its pending version, or the key has no store,
`verify` SHALL make that version `current` and the earlier current one `previous`, and say both on the key's line.
Where a store is not proven, the version SHALL stay pending.

#### Scenario: Every store proven
- **WHEN** both stores of `api` hold its pending version since it went into the files and `verify api` runs
- **THEN** the version is `current`, the earlier one `previous`, the line names both, and the step exits 0

#### Scenario: A store not proven
- **WHEN** one store of `api` was set before its pending version went into the files
- **THEN** `verify api` exits 1 naming that store, and the version stays `pending`

#### Scenario: A key without a store
- **WHEN** a key whose only target is a file of a local run has a pending version and `verify` runs
- **THEN** the version is `current`

### Requirement: prune proves a pending version before it ends anything
Where `prune` has an earlier key to end and the key has a pending version, it SHALL prove that version's stores as
`verify` does before it revokes, asks or forgets anything, make it current where every store and copy is proven, and
otherwise end nothing and fail. Where it has nothing to end, it SHALL say so as before, name `verify <key>`, and
leave the version pending.

#### Scenario: Stores proven, earlier key ended
- **WHEN** both stores hold the pending renewal of a key made by hand, `prune api` runs and the answer is yes
- **THEN** the renewal is `current` and the only version of `api`, and the step exits 0

#### Scenario: A store not proven
- **WHEN** one store lacks the pending version and `prune api` runs
- **THEN** it ends nothing, asks nothing, exits 1, and both versions keep their stages

#### Scenario: Nothing to end
- **WHEN** `api`, a key made by hand, has one version, pending, and `prune api` runs
- **THEN** it says "nothing to end (1 recorded)" and names `verify api`, the version stays `pending`, and the step exits 0

### Requirement: prune forgets a version only once it revoked it
`prune` of a key its provider lists SHALL remove from the ledger a previous version it revoked, naming it as
forgotten, and no other version: one its provider no longer lists SHALL stay, with its stage and store times, on
every run, the run that finds one key issued and revokes nothing included.

#### Scenario: Revoked at the provider
- **WHEN** `prune` revokes the earlier key of a provider that issues keys after a yes
- **THEN** the ledger no longer holds that version and keeps the current one, and the output names the version as forgotten

#### Scenario: No longer listed
- **WHEN** the provider lists only the current key of `api`, the ledger also holds a previous version of it, and `prune api` runs
- **THEN** it says "nothing to revoke (1 key issued)", the ledger still holds the previous version, and the step exits 0

#### Scenario: A pending version it does not list
- **WHEN** the provider lists only the current key of `api`, the files hold a pending version it does not list, and `prune api` runs
- **THEN** it says "nothing to revoke (1 key issued)" and names `verify api`, the version stays `pending`, and the step exits 0

#### Scenario: A pushed, given-up key no longer listed
- **WHEN** `push` set `api`'s pending OpenRouter key in `ci`, its only store, the files then hold the current key again, `rotate api` gave the pending version up, OpenRouter no longer lists it, and `prune api` runs
- **THEN** it says "nothing to revoke (1 key issued)", the ledger keeps the given-up version, and `verify api` then exits 1 naming `ci`

### Requirement: prune names how long a revoked key may still answer
Where a provider answers, for a key `prune` revoked, how many seconds a request with it may still succeed, `prune`
SHALL name that time on the key's line beside the key's name, so the person knows the earlier key can still be served
until then.

#### Scenario: OpenRouter's propagation
- **WHEN** `prune` revokes the earlier key of an OpenRouter key after a yes and the deletion answers `propagation_seconds` 300
- **THEN** the key's line names the revoked key and that requests with it may still succeed for up to 300 seconds, and holds no key

#### Scenario: A provider that says nothing
- **WHEN** `prune` revokes a key whose provider answers no such time
- **THEN** the key's line says only that it was revoked, as before

### Requirement: An interrupted cycle resumes from its stage
A `cycle` run again after it stopped SHALL go on from the stage the ledger records: a pending version is checked,
pushed and verified without a new key, and `cycle --force` with a pending version SHALL stop at `rotate`.

#### Scenario: Stopped at push, run again
- **WHEN** `cycle` ran for a key of a provider that issues keys, stopped at `verify` because `push` was answered no, and `cycle` runs again with yes to every question
- **THEN** the provider has issued one key in both runs, every store holds it, the version is `current`, and the second run prints "cycle: all 6 steps passed."

#### Scenario: Run again with force
- **WHEN** `cycle --force` runs again after such a stop
- **THEN** it prints "cycle: stopped at `rotate`; no later step ran.", and the provider has issued one key
