# Spec Delta

## ADDED Requirements

### Requirement: A removal takes out the named lines the store holds
`remove_secrets` SHALL read the application's variables once and send `DELETE /v1/apps/{app}/variables/{id}` for each
named variable it holds, the id read from that list, and SHALL skip a name it does not hold. It SHALL restart nothing
and start no process. A `404` SHALL count as removed; any other status outside `2xx` SHALL fail naming the variable,
the application and the status, and hold no value.

#### Scenario: A variable is taken out by its id
- **WHEN** `example-app` holds `EXAMPLE_TOKEN` with the id `var_1`, and a removal names `EXAMPLE_TOKEN` and `MISSING`
- **THEN** exactly one `DELETE` reaches `/v1/apps/example-app/variables/var_1`, no request names `MISSING`, no request
  reaches `/restart`, and no process is started

#### Scenario: A refused removal is named
- **WHEN** that `DELETE` is answered `403`
- **THEN** the removal fails naming `EXAMPLE_TOKEN`, the application and the status `403`, and holds no value

#### Scenario: A variable gone since the list counts as removed
- **WHEN** that `DELETE` is answered `404`
- **THEN** the removal ends without a failure, and no second `DELETE` is sent
