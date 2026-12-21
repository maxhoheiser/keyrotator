# Spec Delta

## ADDED Requirements

### Requirement: The table declares a Scalingo place
A place's `store` with `type = "scalingo"` SHALL take `app` (lowercase letters, digits and hyphens), `region`
(`osc-fr1` or `osc-secnum-fr1`), `connection` (a connection of type `scalingo`) and `production` (false by default).
A missing, unknown or misspelt field, an `app` or `region` of another form, or a connection of another type SHALL fail
before any step, naming its path.

#### Scenario: A Scalingo place loads
- **WHEN** `keyrotator envs` runs on a table whose place `worker` is `{ type = "scalingo", app = "example-app", region = "osc-fr1", connection = "scalingo" }`
- **THEN** it exits 0 and lists `worker` with the store `Scalingo application example-app`

#### Scenario: A region Scalingo does not list
- **WHEN** the place `worker` names `region = "osc-fr2"`
- **THEN** the table does not load, and the line names `places.worker.store.region`

#### Scenario: An application name that is no path segment
- **WHEN** the place `worker` names `app = "example-app/variables"`
- **THEN** the table does not load, and the line names `places.worker.store.app`

#### Scenario: A connection of another type
- **WHEN** the place `worker` names `connection = "openrouter"`, a connection of type `openrouter`
- **THEN** the table does not load, and the line names `places.worker.store.connection`

### Requirement: The table declares a Scalingo connection
`[connections.<name>]` with `type = "scalingo"` SHALL take the keychain item (`service`, `account`) its API token is
read from, in the form every keychain connection takes, and nothing else: neither a region nor `from_key`.

#### Scenario: A field the connection does not take
- **WHEN** the connection `scalingo` names `region = "osc-fr1"`, or `from_key = "scalingo-ci"`
- **THEN** the table does not load, and the line names `connections.scalingo.region`, or `connections.scalingo.from_key`

### Requirement: The table declares a Scalingo token key
A key's `provider` with `type = "scalingo-token"` SHALL take `connection` (a connection of type `scalingo`),
`region` (`osc-fr1` or `osc-secnum-fr1`), `reaches` (at least one application) and `never` (none by default), and
such a key SHALL have no `try`. A missing or unknown field, a region of another form or a connection of another type
SHALL fail before any step, naming its path.

#### Scenario: A token key without the applications it reaches
- **WHEN** the key `scalingo-ci` names `provider = { type = "scalingo-token", connection = "scalingo", region = "osc-fr1" }`
- **THEN** the table does not load, and the line names `keys.scalingo-ci.provider.reaches`

#### Scenario: A token key of another connection or region
- **WHEN** the provider of `scalingo-ci` names `connection = "openrouter"`, a connection of type `openrouter`, or `region = "osc-fr2"`
- **THEN** the table does not load, and the line names `keys.scalingo-ci.provider.connection`, or `keys.scalingo-ci.provider.region`

### Requirement: The table declares the scalingo try
A `try` with `type = "scalingo"` SHALL take no field beyond those every try takes, and SHALL try the value of the role
`token`: on a by-hand key, whose `role` defaults to `token`, or on a probe whose `uses` name `token`.

#### Scenario: A Scalingo token kept by hand
- **WHEN** the key `scalingo-owner` has `provider = { type = "by-hand", service = "Scalingo", issued_by = "the owner makes it in the dashboard" }` and `try = { type = "scalingo" }`
- **THEN** the table loads, and the key's try is the `scalingo` try with the role `token`

#### Scenario: A Scalingo token of no key
- **WHEN** the probe `scalingo-token` has `uses = { token = "SCALINGO_API_TOKEN" }` and `try = { type = "scalingo" }`
- **THEN** the table loads, and the probe's try is the `scalingo` try, given `SCALINGO_API_TOKEN` as its `token`
