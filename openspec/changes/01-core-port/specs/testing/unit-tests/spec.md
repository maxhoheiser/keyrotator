# Spec Delta

## Purpose

The unit suite that proves the package: the key tool's tests ported by module under their names, every test marked,
credential-free, without network, and run against fakes of the three seams instead of patches of the package.

## ADDED Requirements

### Requirement: Every unit test carries the unit marker
Every test module under `tests/unit` SHALL mark its tests `unit`, and pytest SHALL refuse a marker it does not know.

#### Scenario: The modules and the markers
- **WHEN** the test modules under `tests/unit` are read and pytest's configuration is read
- **THEN** each module sets `pytestmark = pytest.mark.unit`, and `unit` and `live` are the registered markers under `--strict-markers`

### Requirement: No unit test mocks or patches the package
No unit test SHALL use `unittest.mock` or patch a name of the package: a test hands a fake of a process runner, an HTTP
call or a keychain to the part that uses it instead.

#### Scenario: A search of the tests
- **WHEN** the unit tests are searched for `unittest.mock`, `MagicMock` and a `monkeypatch.setattr` of the package
- **THEN** none is found

#### Scenario: A planted patch
- **WHEN** the search reads a test that patches `safety.ask` after `from keyrotator import safety`, one that patches `keyrotator.steps.say`, one that patches the string `"keyrotator.safety.ask"`, and one that replaces `sys.stdin`
- **THEN** it finds the first three and not the fourth

### Requirement: Every test of the key tool is ported under its name
The port list SHALL name each of the 174 tests of the key tool once. Each SHALL be a test function of the unit suite
under its own name in the file the port list names, but the one the list gives to change 02 and the one it renames,
which SHALL be a test function under its new name.

#### Scenario: The port list
- **WHEN** the rows of `tests/unit/fixtures/key_tool_tests.tsv` are held against the test functions under `tests/unit`
- **THEN** there are 174 rows of 174 distinct names, exactly one given to change 02 and exactly one renamed, and every other name and the new name is a test function of the file its row names

### Requirement: No value is committed
No test SHALL hold a real or made-up credential: every key, password or token a test needs SHALL be generated when it
runs, and the secret scan of the repository SHALL pass over every test file.

#### Scenario: The secret scan
- **WHEN** the repository's secret scan runs over all files
- **THEN** it finds nothing in `tests/`
