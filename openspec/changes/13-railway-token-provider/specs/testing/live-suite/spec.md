# Spec Delta

## ADDED Requirements

### Requirement: The Railway token provider runs two rounds against its sandbox
A live test SHALL run `cycle all --force --overwrite` twice on one `railway-token` key of the Railway sandbox's project
and environment, whose one target is a place without a store, with a sandbox management token of the kind VENDOR-FACTS
§3 records as the one to make. Each round SHALL exit 0, and round two's `prune`, answered `yes`, SHALL revoke the first
token.

#### Scenario: The earlier Railway token is revoked
- **WHEN** the Railway token test has run its two rounds on its sandbox
- **THEN** both exited 0, round two's output names the first token revoked, and the provider lists the second token of the run's base and not the first
