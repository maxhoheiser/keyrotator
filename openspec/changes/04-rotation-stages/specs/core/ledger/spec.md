# Spec Delta

## MODIFIED Requirements

### Requirement: The ledger holds a digest and never the key
The ledger SHALL record per key every version it knows: the name the key was issued under, its stage, the time it
went into the files, a digest of it (an HMAC-SHA256 under the ledger's own salt, cut to 16 hex characters) and, per
store, since when that store is known to hold it. It SHALL hold no key, be written with mode 600 and replace its
earlier file in one step.

#### Scenario: A record
- **WHEN** a version of a generated key is noted
- **THEN** the file holds `"version": 2`, and under `keys` the version's name, stage, time, a 16-character digest and its `seen`, has mode 600, and holds no part of the key

### Requirement: A ledger of another shape is refused
A ledger file that is neither the key tool's format nor version 2 SHALL be refused, unchanged, with a failure that
names the file and says to move it away so that `check` records again: not JSON, no hex salt, no keys, a version
missing a field, a stage outside the three, two pending or two current versions of one key, a pending version not
last. A later version SHALL be refused naming it, neither written nor moved.

#### Scenario: Files the ledger did not write
- **WHEN** the ledger file holds `not json`, `{}`, a salt that is not hex, or a record without fields
- **THEN** opening it fails with "is not what this module wrote"

#### Scenario: A version 2 ledger of another shape
- **WHEN** a version 2 ledger holds, for one key, a stage `retired`, two current versions, two pending versions, a pending version before a previous one, or a version without `seen`
- **THEN** opening each fails with "is not what this module wrote", and the file is unchanged

#### Scenario: A later version
- **WHEN** the ledger file holds `"version": 3`
- **THEN** opening it fails naming version 3 and saying a later keyrotator wrote it, and the file is unchanged

## REMOVED Requirements

### Requirement: The ledger keeps the key tool's format
**Reason**: Stages (ARCHITECTURE D9, §7) need a stage and per-store times on every version, which the key tool's
`{"salt", "keys", "seen"}` cannot hold: its `seen` is one map per key, dropped at every new record.
**Migration**: A ledger the key tool wrote is read as version 2 and rewritten at the first save, keeping its salt and
every digest; the key tool's file stays beside it as `<ledger>.v1` (the two migration requirements below).

## ADDED Requirements

### Requirement: The ledger keeps every version of a key by stage
A key SHALL have at most one `pending` and at most one `current` version, kept oldest first with a pending one last;
every other version SHALL be `previous`. The version the files hold SHALL be the pending one where there is one,
else the current one.

#### Scenario: A rotation half done
- **WHEN** a key has a current version and `rotate` adds a pending one
- **THEN** the ledger holds the current version and after it the pending one, and the version the files hold is the pending one

#### Scenario: Per-store times stay with their version
- **WHEN** two stores were seen holding the current version and a pending version is added
- **THEN** the current version keeps both stores' times and the pending version has none

### Requirement: A ledger of the key tool is migrated keeping its salt
A ledger in the key tool's format SHALL be read as version 2 without asking any store: each key's last record
`pending` with the times of that key's `seen`, every earlier record `previous` with no times. The salt and every
name, time and digest SHALL be kept. A migrated pending version SHALL become `current` as any other does, by `verify`.

#### Scenario: Two records
- **WHEN** a key tool ledger holds two records of `api` and its `seen` names both stores of `api`'s targets
- **THEN** the first record is `previous`, the second `pending` with both stores' times, and a generated key has the same digest before and after

#### Scenario: A store whose copies cannot be read
- **WHEN** every store fails each call of its `copies`, and `list` and then `check api` run on a key tool ledger that records `review` alone
- **THEN** `list` exits 0, `check api` writes version 2 with `review`'s last record `pending` and `api`'s key recorded, and no `copies` was called

#### Scenario: The first verify decides
- **WHEN** `verify api` runs on a migrated ledger and both stores hold `api`'s key since its last record went into the files
- **THEN** that version is `current`, the earlier one `previous`, and the step exits 0

### Requirement: A migration is written once and the key tool's file stays beside it
A migrated ledger SHALL be written at the first step that saves the ledger, and the file as the key tool wrote it
SHALL stay beside it as `<ledger>.v1`, mode 600, never overwritten. A step that only reads the ledger SHALL migrate
in memory and write nothing.

#### Scenario: list reads a key tool ledger
- **WHEN** `list` runs on a ledger in the key tool's format
- **THEN** it names each key's last record `PENDING`, and the ledger file is unchanged and no `.v1` file exists

#### Scenario: check saves a migrated ledger
- **WHEN** `check api` records a key on a ledger in the key tool's format
- **THEN** the ledger holds version 2 with the same salt, `.env.keys.json.v1` holds the key tool's file byte for byte, and both have mode 600

#### Scenario: A later save
- **WHEN** another step saves the version 2 ledger after that
- **THEN** `.env.keys.json.v1` is unchanged
