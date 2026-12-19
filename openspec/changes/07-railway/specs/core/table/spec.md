# Spec Delta

## ADDED Requirements

### Requirement: The table declares a Railway place
A place's `store` with `type = "railway"` SHALL take `project`, `environment` and `service`, all required,
`connection` (a connection of type `railway`) and `production` (false by default). A missing, unknown or misspelt
field, or a connection of another type, SHALL fail before any step, naming its path.

#### Scenario: A Railway place loads
- **WHEN** `keyrotator envs` runs on a table whose place `api` is `{ type = "railway", project = "prj-1", environment = "env-1", service = "svc-1", connection = "railway" }`
- **THEN** it exits 0 and lists `api` with the store `Railway prj-1/env-1/svc-1`

#### Scenario: A place without its service
- **WHEN** the place `api` names no `service`
- **THEN** the table does not load, and the line names `places.api.store.service`

#### Scenario: A place names a connection of another type
- **WHEN** the place `api` names `connection = "openrouter"`, a connection of type `openrouter`
- **THEN** the table does not load, and the line names `places.api.store.connection`

### Requirement: The table declares a Railway connection
`[connections.<name>]` with `type = "railway"` SHALL take the keychain item of a token in the form every keychain
connection takes and `token_type` (`account`, `workspace` or `project`). A missing or unknown field, or another token
type, SHALL fail before any step, naming its path.

#### Scenario: A token type Railway does not document
- **WHEN** the connection `railway` names `token_type = "team"`
- **THEN** the table does not load, and the line names `connections.railway.token_type`

### Requirement: The table declares a Railway try
A `try` with `type = "railway"` SHALL take `project` and `token_type`, and `environment` where the token type is
`project` and nowhere else; its key is the role `token`. A missing or unknown field, an `environment` of an account or
workspace try, or another token type SHALL fail before any step, naming its path.

#### Scenario: A by-hand Railway token with its try
- **WHEN** a key `railway` is `by-hand` with `try = { type = "railway", project = "prj-1", environment = "env-1", token_type = "project" }`
- **THEN** the table loads and `targets` lists the key

#### Scenario: A project try without its environment
- **WHEN** the key `railway` names `try = { type = "railway", project = "prj-1", token_type = "project" }`
- **THEN** the table does not load, and the line names `keys.railway.try.environment`

#### Scenario: A workspace try that names an environment
- **WHEN** the key `railway` names `try = { type = "railway", project = "prj-1", environment = "env-1", token_type = "workspace" }`
- **THEN** the table does not load, and the line names `keys.railway.try.environment`
