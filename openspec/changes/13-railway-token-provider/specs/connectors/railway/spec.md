# Spec Delta

## ADDED Requirements

### Requirement: The Railway store and the railway try send no token mutation
No call the `railway` store or the `railway` try makes SHALL send `projectTokenCreate`, `projectTokenDelete`,
`apiTokenCreate` or `apiTokenDelete`: a Railway token kept as a `by-hand` key is tried with the `railway` try alone,
and only the `railway-token` provider makes or deletes a project token.

#### Scenario: A by-hand Railway token through its life
- **WHEN** `check`, `rotate`, `push`, `verify` and `prune` run in turn for a `by-hand` key whose line `RAILWAY_TOKEN` is filled in a file without a store, with a `railway` try of `token_type = "project"` that `projectToken` answers with the try's project and environment
- **THEN** each exits 0, `check` having sent exactly one request, `projectToken`, and no request names `projectTokenCreate`, `projectTokenDelete`, `apiTokenCreate` or `apiTokenDelete`

## REMOVED Requirements

### Requirement: keyrotator issues no Railway token
**Reason**: The `railway-token` provider (`connectors/railway-token`) makes project tokens with `projectTokenCreate`
and deletes them with `projectTokenDelete`, so keyrotator issues Railway tokens.
**Migration**: Nothing to do: a Railway token kept as a `by-hand` key with the `railway` try works as before, and what
stays true of the store and the try is the ADDED requirement "The Railway store and the railway try send no token
mutation".
