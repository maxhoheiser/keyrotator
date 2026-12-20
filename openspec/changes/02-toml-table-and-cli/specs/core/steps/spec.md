# Spec Delta

## MODIFIED Requirements

### Requirement: The commands are run by their word
The dispatcher SHALL run `targets`, `list`, `validate`, `rotate`, `check`, `push`, `verify`, `prune`, `cycle`, `envs`,
`update`, `align`, `guardrails` or `lint` with the words after it, and SHALL exit 2 naming them all on standard error
where the first word is none of them or missing, before it loads a Config or a table. `lint` SHALL run on the table
alone and load no Config.

#### Scenario: No command
- **WHEN** the dispatcher gets no word, and then the word `nothing`
- **THEN** it exits 2 both times and prints `usage: keyrotator targets|list|validate|rotate|check|push|verify|prune|cycle|envs|update|align|guardrails|lint [<key>|<place> ...]` on standard error, having loaded no Config and run no lint

#### Scenario: lint loads no Config
- **WHEN** the dispatcher gets `lint` and the word `github-ci`
- **THEN** it runs the lint it was handed with `github-ci` and loads no Config
