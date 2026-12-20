# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: The table has the two GitHub places`
- TO: `### Requirement: The table has the three GitHub places`

## MODIFIED Requirements

### Requirement: The table has the three GitHub places
The table SHALL have exactly three places: `github-pr-review`, whose store is the GitHub environment `pr-review`,
`github-repository`, whose store is the repository's variables, and `live`, whose store is the GitHub environment
`live` and whose file is `.env.live`.

#### Scenario: The places are the three GitHub stores
- **WHEN** the table is loaded from the repository root
- **THEN** its places are exactly `github-pr-review`, whose store is the GitHub environment `pr-review`,
  `github-repository`, whose store is the repository's variables, and `live`, whose store is the GitHub environment
  `live` and whose file is `.env.live`
