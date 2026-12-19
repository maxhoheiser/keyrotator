# Spec Delta

## ADDED Requirements

### Requirement: A removal takes out the named lines the store holds
`remove_secrets` SHALL take out each name the store lists, with `gh secret delete` for a secret and
`gh variable delete` for a variable, each with the store's `--env` or `--app dependabot` and `--repo`, SHALL send
nothing on standard input and SHALL skip a name it does not list.

#### Scenario: A secret and a variable are taken out
- **WHEN** the environment store of `ci` lists the secret `API_TOKEN` and the variable `SITE_USERNAME`, and is asked to
  remove both and `MISSING`
- **THEN** `gh secret delete API_TOKEN --env ci --repo owner/name` and `gh variable delete SITE_USERNAME --env ci --repo
  owner/name` run, no `gh` call names `MISSING`, and nothing is sent on standard input

#### Scenario: A Dependabot secret is taken out
- **WHEN** the Dependabot store lists the secret `API_TOKEN` and is asked to remove it
- **THEN** `gh secret delete API_TOKEN --app dependabot --repo owner/name` runs and no `gh variable` call is made
