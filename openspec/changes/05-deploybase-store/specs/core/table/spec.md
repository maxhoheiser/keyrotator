# Spec Delta

## ADDED Requirements

### Requirement: The table declares a Deploybase place
A place's `store` with `type = "deploybase"` SHALL take `project` (letters, digits, `_` and `-`), `scope`
(`production`, `preview` or `all`), `targets` (`build`, `runtime` or both, none twice; both by default), `branch` and
`connection`. `branch` SHALL be required where the scope is not `preview` and the targets hold `build`, and refused
elsewhere. A missing, unknown or misspelt field SHALL fail before any step, naming its path.

#### Scenario: The static-site table loads
- **WHEN** `keyrotator envs` runs on `tests/unit/fixtures/tables/static-site.toml`, whose place `site` is a Deploybase production scope of `prj_example` with the branch `main`
- **THEN** it exits 0 and lists the place `site` with its file and the store `Deploybase project prj_example (production)`, reading no value file

#### Scenario: No targets, or one twice
- **WHEN** the place `site` names `targets = []`, and in a second table `targets = ["build", "build"]`
- **THEN** neither table loads, and each line names `places.site.store.targets`

#### Scenario: A scope Deploybase does not have
- **WHEN** the table's place `site` names `scope = "staging"`
- **THEN** the table does not load, and the line names `places.site.store.scope`

#### Scenario: A production build without a branch
- **WHEN** the place `site` has scope `production`, targets `["build"]` and no `branch`
- **THEN** the table does not load, and the line names `places.site.store.branch`

#### Scenario: A branch where nothing is built
- **WHEN** the place `site` has scope `preview` and names `branch = "main"`
- **THEN** the table does not load, and the line names `places.site.store.branch`

#### Scenario: A project that is no path segment
- **WHEN** the place `site` names `project = "prj_example/../api-keys"`
- **THEN** the table does not load, and the line names `places.site.store.project` and not the text

#### Scenario: A misspelt field
- **WHEN** the place `site` names `target = ["build"]`
- **THEN** the table does not load, and the line names `places.site.store.target`

### Requirement: The table declares a Deploybase connection
`[connections.<name>]` with `type = "deploybase"` SHALL take exactly one of `keychain` (`service`, `account`) and
`from_key`, the name of a `by-hand` key of the table whose lines hold the Member API key (ARCHITECTURE §2). A Deploybase
place SHALL name a connection of this type.

#### Scenario: A connection from a key the table lacks
- **WHEN** the connection `deploybase` names `from_key = "deploy"` and the table has no key `deploy`
- **THEN** the table does not load, and the line names `connections.deploybase.from_key`

#### Scenario: A connection from a key not made by hand
- **WHEN** the connection `deploybase` names `from_key = "indexnow"`, a `made-here` key
- **THEN** the table does not load, and the line names `connections.deploybase.from_key` and that the key is not `by-hand`

#### Scenario: Both forms of a connection
- **WHEN** the connection `deploybase` names both `keychain` and `from_key`
- **THEN** the table does not load, and the line names the connection `connections.deploybase`

#### Scenario: A place names a connection of another type
- **WHEN** the place `site` names `connection = "openrouter"`, a connection of type `openrouter`
- **THEN** the table does not load, and the line names `places.site.store.connection` and the type it needs
