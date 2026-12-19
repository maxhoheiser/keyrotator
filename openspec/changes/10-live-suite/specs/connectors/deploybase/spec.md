# Spec Delta

## ADDED Requirements

### Requirement: A removal takes out the named lines the store holds
`remove_secrets` SHALL list the project's variables once and send `DELETE /api/v1/projects/{id}/env/{envVarId}` for
each named entry whose `environment` is the place's scope, its id read from that list, and SHALL skip a name the scope
does not hold, an entry under another scope included. It SHALL start no build. A status outside `2xx` SHALL fail
naming the variable, the store and the status, and hold no value.

#### Scenario: A removal takes out the place's entry alone
- **WHEN** the list holds `INDEXNOW_KEY` under `production` with the id `env_1` and under `all` with the id `env_2`, and
  `remove_secrets` of the production place names `INDEXNOW_KEY` and `MISSING`
- **THEN** exactly one `DELETE` reaches `/api/v1/projects/prj_example/env/env_1`, no request names `env_2` or
  `MISSING`, and no deployment is requested

#### Scenario: A refused removal is named
- **WHEN** the `DELETE` of `env_1` is answered `403`
- **THEN** the removal fails naming `INDEXNOW_KEY`, the store and the status `403`, and holds no value
