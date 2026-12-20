# Spec Delta

## MODIFIED Requirements

### Requirement: A docs-only change skips the build and the unit tests
`Build Package` and `Unit Tests` SHALL skip when `scripts/ci/classify-changes.sh` finds only docs paths (`docs/` but
`docs/ADOPTING.md`, `openspec/`, `.claude/` but its hooks and `settings.json`, `.agents/`, `.opencode/`, `.vscode/`,
`.dmux*` but `.dmux-hooks/`, `AGENTS.md`, `CLAUDE.md`, `opencode.json`), and SHALL run when any other path changed, a
path moved out of code included, or when no file list exists.

#### Scenario: A file a harness test reads
- **WHEN** a pull request changes only `.claude/settings.json`, `.dmux-hooks/pre_merge` or
  `.github/pull_request_template.md`
- **THEN** the classifier writes `code=true`

#### Scenario: The adoption guide
- **WHEN** a pull request changes only `docs/ADOPTING.md`
- **THEN** the classifier writes `code=true`

#### Scenario: A docs-only pull request
- **WHEN** a pull request changes only a docs path such as `docs/ARCHITECTURE.md` or `openspec/changes/12-x/tasks.md`
- **THEN** the classifier writes `code=false`, and both jobs carry the condition that skips them on it

#### Scenario: Code moved into the docs tree
- **WHEN** a pull request moves `scripts/post_review.py` to `docs/post_review.py`
- **THEN** the classifier writes `code=true`

#### Scenario: No file list
- **WHEN** the run is a dispatch, or the diff cannot be listed
- **THEN** the classifier writes `code=true`
