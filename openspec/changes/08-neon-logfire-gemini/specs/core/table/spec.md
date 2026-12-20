# Spec Delta

## ADDED Requirements

### Requirement: The table declares Neon's project keys and storage pairs
A provider SHALL take `type = "neon-project-key"` with `project` and `never` (default none), or
`type = "neon-storage-key"` with `project`, `branch`, `endpoint` (an https URL), `region`, `write` (default true) and
`foreign` (default none). A field with no default is required; a missing or unknown one SHALL fail at its path.

#### Scenario: A storage pair without its endpoint
- **WHEN** the key `storage-ci` names `provider = { type = "neon-storage-key", project = "project-1", branch = "br-1", region = "eu-central-1" }`
- **THEN** the table does not load, and the line names `keys.storage-ci.provider.endpoint`

#### Scenario: A project key that loads
- **WHEN** the key `neon-ci` names `provider = { type = "neon-project-key", project = "project-1", never = ["project-2"] }`
- **THEN** `keyrotator targets neon-ci` exits 0 and prints its lines

### Requirement: The neon try is given its project
A try `type = "neon"` SHALL take its key as the role `key` by default, with no field but `role` and `cost`, and SHALL be
given the role `project`: for a key, by one of the `needs` of every target; for a probe, by one of its `uses`. A neon
try whose key or probe does not give `project` SHALL fail naming the `needs` or the `uses` that lacks it.

#### Scenario: A probe of a Neon key
- **WHEN** the probe `neon-local` has `uses = { key = "NEON_API_KEY", project = "NEON_PROJECT_ID" }` and `try = { type = "neon" }`
- **THEN** the table loads, and `keyrotator envs` exits 0

#### Scenario: A Neon probe without its project
- **WHEN** the probe `neon-local` has `uses = { key = "NEON_API_KEY" }` and `try = { type = "neon" }`
- **THEN** the table does not load, and the line names `probes.neon-local.uses`

### Requirement: The table declares a role password
A provider SHALL take `type = "neon-role-password"` with `project`, `branch`, `role`, `first` (default none; where
given, both its `role` and its `database`) and `elsewhere` (default empty). A field with no default here is required;
a missing or unknown field SHALL fail naming its path.

#### Scenario: A role password with a misspelt field
- **WHEN** the key `db-worker` names `provider = { type = "neon-role-password", project = "project-1", branch = "br-1", role = "role_x", owner = "x" }`
- **THEN** the table does not load, and the line names `keys.db-worker.provider.owner`

#### Scenario: A first role without its database
- **WHEN** the key `db-worker` names `first = { role = "owner_x" }`
- **THEN** the table does not load, and the line names `keys.db-worker.provider.first.database`

### Requirement: A database role is a plain identifier
`role` and `first.role` of a `neon-role-password` SHALL each be a lowercase identifier of at most 63 characters, a
letter or underscore followed by letters, digits and underscores, so a statement names the role unquoted and nothing
else. Any other text SHALL fail at that path, and no output SHALL hold that text.

#### Scenario: A role that would end a statement
- **WHEN** the key `db-worker` names `role = "role_x; DROP ROLE app"` and `keyrotator rotate db-worker` runs
- **THEN** the exit status is 1, the line names `keys.db-worker.provider.role`, and no output holds `role_x; DROP ROLE app` or `DROP ROLE`

#### Scenario: A first role with a capital letter
- **WHEN** the key `db-worker` names `first = { role = "Owner", database = "app" }`
- **THEN** the table does not load, and the line names `keys.db-worker.provider.first.role`

### Requirement: The targets of a role password have one of two shapes
A target of a `neon-role-password` key SHALL be a password line: `needs` exactly `host`, `database` and `user`,
`beside` mapping the variable of `user` to the key's `role`, `also` of `port`, `sslmode` and `channel_binding` at
most, no `user`. Or a URL line: `user` the key's `role`, no `needs` or `beside`, `also` of `sslmode` and
`channel_binding` at most. Both SHALL say `copied = false`; any other target fails at its path.

#### Scenario: A password line and a URL line
- **WHEN** the key `db-worker` has a password line and a URL line of those shapes in `.env.worker`
- **THEN** the table loads, and `keyrotator targets db-worker` prints both lines

#### Scenario: A password line without its host
- **WHEN** the first target of `db-worker` has `needs = { database = "DB_NAME", user = "DB_USER" }`
- **THEN** the table does not load, and the line names `keys.db-worker.targets.0.needs`

#### Scenario: A URL line of another user
- **WHEN** the second target of `db-worker`, a URL line, has `user = "someone_else"` while the role is `role_x`
- **THEN** the table does not load, and the line names `keys.db-worker.targets.1.user`

#### Scenario: A line the copies of a store would get
- **WHEN** the second target of `db-worker`, a URL line, leaves `copied` out
- **THEN** the table does not load, and the line names `keys.db-worker.targets.1.copied`

### Requirement: The table declares the Logfire types
A connection `type = "logfire"` SHALL take its management key's `keychain` item (`service`, `account`) and `region`
(`eu`, the default and only value). A provider `type = "logfire"` SHALL take `connection`, naming a `logfire`
connection of the table, `project`, `project_id` (a UUID) and `grants` (`send`, `query`; at least one, none twice). A
missing or unknown field SHALL fail naming its path.

#### Scenario: A grant Logfire's keys do not have
- **WHEN** the key `logfire-ci` names `grants = ["write"]`
- **THEN** the table does not load, and the line names `keys.logfire-ci.provider.grants`

#### Scenario: A Logfire key loads
- **WHEN** the key `logfire-ci` names `provider = { type = "logfire", connection = "logfire", project = "example-test", project_id = "00000000-0000-4000-8000-000000000000", grants = ["send"] }` and the table has `[connections.logfire]` of type `logfire`
- **THEN** `keyrotator targets` exits 0 and lists `logfire-ci`

#### Scenario: A connection of another type
- **WHEN** the Logfire provider of `logfire-ci` names `connection = "openrouter"`, a connection of type `openrouter`
- **THEN** the table does not load, and the line names `keys.logfire-ci.provider.connection`

### Requirement: The table declares the Logfire and Gemini tries
A try SHALL take `type = "logfire"` or `type = "logfire-query"`, whose key is the role `token` by default, or
`type = "gemini"`, whose key is the role `key` by default, with no field but `role` and `cost`, which a probe's try
leaves out. A probe SHALL give that role in its `uses`.

#### Scenario: A probe of a Logfire token
- **WHEN** the probe `logfire-local` has `uses = { token = "LOGFIRE_TOKEN" }` and `try = { type = "logfire" }`
- **THEN** the table loads, and `keyrotator envs` exits 0

#### Scenario: A try with a field it does not take
- **WHEN** the probe `gemini-local` has `try = { type = "gemini", url = "https://example.com" }`
- **THEN** the table does not load, and the line names `probes.gemini-local.try.url`

### Requirement: The table declares the Gemini type
A provider `type = "gemini"` SHALL take `project` and `allowed_addresses` (none by default). A missing or unknown
field SHALL fail naming its path.

#### Scenario: A Gemini key without its project
- **WHEN** the key `gemini-prod` names `provider = { type = "gemini" }`
- **THEN** the table does not load, and the line names `keys.gemini-prod.provider.project`
