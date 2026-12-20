# Spec Delta

## Purpose

The ledger beside the value files records which issued key the files hold, per key of the table, and since when each
store is known to hold it: a name, a time and a salted digest, never a key, in the format the key tool writes.

## ADDED Requirements

### Requirement: The ledger holds a digest and never the key
The ledger SHALL record per key the name the key was issued under, the time it went into the files and a digest of
it: an HMAC-SHA256 under the ledger's own salt, cut to 16 hex characters. It SHALL hold no key, be written with mode
600 and replace its earlier file in one step.

#### Scenario: A record
- **WHEN** a record of a generated key is noted
- **THEN** the file holds its name, time and a 16-character digest under `keys`, has mode 600, and holds no part of the key

### Requirement: A digest tells keys apart within one ledger
The digest of one key SHALL be the same each time the same ledger is opened, differ between two keys, and differ
between two ledgers, since each has its own salt.

#### Scenario: Two keys, the same ledger again
- **WHEN** a ledger is saved and opened again
- **THEN** one key has the same digest in both, and another key has another digest

#### Scenario: Two ledgers
- **WHEN** two ledgers are opened in two folders
- **THEN** one key has a different digest in each

### Requirement: A ledger of another shape is refused
A ledger file that is not JSON or lacks a hex salt, the keys or the records' fields SHALL be refused with a failure
that names the file and says to move it away so that `check` records again.

#### Scenario: Files the ledger did not write
- **WHEN** the ledger file holds `not json`, `{}`, a salt that is not hex, or a record without fields
- **THEN** opening it fails with "is not what this module wrote"

### Requirement: The ledger keeps the key tool's format
The ledger SHALL be the JSON object `salt`, `keys` and `seen` the key tool writes. A ledger the key tool wrote SHALL
open unchanged, keep its salt and so every digest, and be written back with the same three fields, so that the key
tool and keyrotator read each other's file.

#### Scenario: A ledger of the key tool
- **WHEN** a ledger written in the key tool's format with a record and a store seen is opened, noted once more and saved
- **THEN** the file still has exactly `salt`, `keys` and `seen`, the salt is unchanged, and the earlier record is kept

### Requirement: The ledger is the file the settings name
Every step SHALL read and write the ledger under the name the settings give, beside the value files of the root.

#### Scenario: Another name
- **WHEN** the settings name the ledger `.keys.json` and `check` records a key
- **THEN** the record is in `.keys.json` under the root and no `.env.keys.json` exists
