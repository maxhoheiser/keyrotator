# Spec Delta

## Purpose

Where keyrotator's own management credentials live and how it reads them: an item of the login keychain, read
through keyring or the `security` tool behind one seam, from a terminal only, once, and never shown.

## ADDED Requirements

### Requirement: A management credential is read by service and account, once
A connection SHALL read its credential from the keychain item its service and account name, at the first use and not
again for as long as the connection lives, and SHALL show it in no output, failure or `repr`.

#### Scenario: Two lists, one read
- **WHEN** the keys of OpenRouter are listed twice with one connection
- **THEN** the keychain is read once and both lists carry the management key

#### Scenario: Never shown
- **WHEN** a connection has read its generated credential
- **THEN** neither its `repr` nor a failure it raises holds the credential

### Requirement: keyring reads the item
The keyring keychain SHALL read an item by service and account with keyring's `get_password`, and take a missing item
as no credential.

#### Scenario: An item and none
- **WHEN** a keyring backend holds a generated password under one service and account and is asked for it and for another account
- **THEN** it answers the password for the first and nothing for the second

### Requirement: security reads the item by service and account
The `security` keychain SHALL run `security find-generic-password -s <service> -a <account> -w`, with the message of
a failure withheld, take its output without the line break, and take a failure as no credential.

#### Scenario: The call and a failure
- **WHEN** the `security` keychain is asked for an item, once while the tool answers and once while it fails
- **THEN** it ran `security find-generic-password -s <service> -a <account> -w` with its message withheld, answered the password, and then nothing

### Requirement: A keychain error is named by its class
An error of the keychain library SHALL become a failure that names its class alone, never its message.

#### Scenario: A locked keychain
- **WHEN** the keyring backend raises a locked-keychain error whose message holds a generated value
- **THEN** reading the credential fails naming the error's class, and the value is not in the failure

### Requirement: Without a terminal the keychain is not read
A connection SHALL refuse to read the keychain without a terminal on standard input, naming what it reads through
(`security find-generic-password` or `keyring`), before anything is read or sent.

#### Scenario: No terminal
- **WHEN** a key of OpenRouter is listed while standard input is no terminal
- **THEN** it fails with "`security find-generic-password` runs from a terminal only" for the `security` keychain, nothing is read and nothing is sent

### Requirement: A missing item says how one is stored
Where the keychain gives no credential, the failure SHALL say so and say where a person makes one and how it is
stored, with the service and account of the connection.

#### Scenario: An empty keychain
- **WHEN** the keychain holds no item for an OpenRouter connection of the workspace `example-workspace` and the service `example-management`
- **THEN** it fails with "the login keychain gives no OpenRouter management key; make one in the workspace `example-workspace` at OpenRouter (Keys, Management keys) with an end date, and store it with `security add-generic-password -U -s example-management -a openrouter -w`, which asks for it", and nothing is sent

### Requirement: keyring is the default keychain
`default_keychain()`, the keychain a table's connections are made with, SHALL answer the keyring keychain over
keyring's active backend and read no item, until the answer to OQ-2 says otherwise.

#### Scenario: The default keychain
- **WHEN** `PYTHON_KEYRING_BACKEND` names keyring's fail backend, whose every read raises, and `default_keychain()` is called
- **THEN** it answers a keyring keychain over that backend without raising, and a read through it fails naming `NoKeyringError`
