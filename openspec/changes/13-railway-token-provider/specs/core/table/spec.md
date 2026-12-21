# Spec Delta

## ADDED Requirements

### Requirement: The table declares a Railway token provider
A provider with `type = "railway-token"` SHALL take `connection`, `project` and `environment`, all required; its
connection SHALL be one of type `railway` whose `token_type` is `account` or `workspace`. A missing, unknown or
misspelt field, a connection the table lacks, one of another type, or one of `token_type = "project"` SHALL fail
before any step, naming its path.

#### Scenario: A Railway token key loads
- **WHEN** `keyrotator targets railway-production` runs on a table whose key `railway-production` has `provider = { type = "railway-token", connection = "railway-admin", project = "prj-1", environment = "env-1" }` and whose connection `railway-admin` has `token_type = "workspace"`
- **THEN** it exits 0 and lists the key `railway-production`

#### Scenario: A provider without its environment
- **WHEN** the provider of `railway-production` names no `environment`
- **THEN** the table does not load, and the line names `keys.railway-production.provider.environment`

#### Scenario: A connection that is a project token
- **WHEN** the provider of `railway-production` names the connection `railway-admin`, whose `token_type` is `project`
- **THEN** the table does not load, and the line names `keys.railway-production.provider.connection`

#### Scenario: A connection of another type
- **WHEN** the provider of `railway-production` names `connection = "openrouter"`, a connection of type `openrouter`
- **THEN** the table does not load, and the line names `keys.railway-production.provider.connection`
