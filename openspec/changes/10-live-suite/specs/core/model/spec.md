# Spec Delta

## MODIFIED Requirements

### Requirement: The operations of a provider and a store
A provider SHALL offer `scope`, `issue_credentials`, `revoke_credentials`, `check_active_credentials` and
`list_credentials`, and one that renews in place `rotate_credentials`. A store SHALL offer `label`, `restarts`,
`production`, `sync_secrets`, `get_secrets`, `remove_secrets`, `holds`, `copies`, `restart`, `holders`, `plan` and
`apply`. No built-in SHALL keep a key tool name for an operation, and no step SHALL call `remove_secrets`.

#### Scenario: The built-ins under their new names
- **WHEN** each built-in provider and store of the package is checked against its protocol
- **THEN** it offers every operation of the protocol and none of `create`, `issued`, `revoke`, `probe` or `push`

#### Scenario: Every built-in store takes lines out
- **WHEN** the GitHub, Deploybase, Scalingo and Railway stores are checked against the store protocol
- **THEN** each offers `remove_secrets`

#### Scenario: No step removes a line
- **WHEN** `push`, `update` and `cycle` run for a key and a place whose store records every call it gets
- **THEN** the store records no call of `remove_secrets`
