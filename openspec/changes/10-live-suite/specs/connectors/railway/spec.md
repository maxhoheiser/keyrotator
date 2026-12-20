# Spec Delta

## ADDED Requirements

### Requirement: A removal takes out the named lines the store holds
`remove_secrets` SHALL read the place's variables once and send one `variableDelete` for each named variable the place
holds, naming the place's project, environment and service and the variable, and SHALL skip a name it does not hold.
A refusal SHALL be named as every failed call of the store is, never with an error's message.

#### Scenario: A variable is taken out
- **WHEN** the place's `variables` query answers `EXAMPLE_TOKEN`, and a removal names `EXAMPLE_TOKEN` and `MISSING`
- **THEN** exactly one `variableDelete` is sent, naming `EXAMPLE_TOKEN` with the place's project, environment and
  service, and no request names `MISSING`

#### Scenario: A refused removal is named without the error's message
- **WHEN** the `variableDelete` is answered `200` with one error whose `extensions.code` is `EXAMPLE_CODE`
- **THEN** the removal names "Railway answered variableDelete with status 200 and 1 error(s) (code EXAMPLE_CODE), using
  the connection railway", and no part of the error's message appears in the output
