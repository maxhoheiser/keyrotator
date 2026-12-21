# Spec Delta

## MODIFIED Requirements

### Requirement: Every test of the key tool is ported under its name
The port list SHALL name each of the 174 tests of the key tool once. Each SHALL be a test function of the unit suite
under its own name in the file the port list names, but the one it renames, which SHALL be a test function under its
new name.

#### Scenario: The port list
- **WHEN** the rows of `tests/unit/fixtures/key_tool_tests.tsv` are held against the test functions under `tests/unit`
- **THEN** there are 174 rows of 174 distinct names, none given to change 02 and exactly one renamed, and every other name and the new name is a test function of the file its row names
