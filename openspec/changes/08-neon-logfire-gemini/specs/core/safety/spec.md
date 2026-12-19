# Spec Delta

## ADDED Requirements

### Requirement: An answer carries a JSON list read whole within its limit
A request SHALL read at most the limit its caller names, 64 KiB unless it names another. Where the body read whole is
one JSON array, the answer SHALL carry its objects as rows, whatever its status, any other item left out. Where the
body is no JSON array, or is longer than the limit, the answer SHALL carry no rows, told apart from an empty list, and
a body longer than the limit SHALL give no JSON object either.

#### Scenario: A list
- **WHEN** a host answers `200` with a JSON list of two objects and a number
- **THEN** the answer's rows are the two objects, and its body is empty

#### Scenario: An empty list
- **WHEN** a host answers `200` with `[]`
- **THEN** the answer's rows are an empty list, not none

#### Scenario: No list
- **WHEN** a host answers `200` with a JSON object, then with text that is no JSON, then `401` with a JSON list
- **THEN** the first two answers carry no rows, the first with the object as its body, and the third carries the list as rows with an empty body

#### Scenario: A list longer than the limit
- **WHEN** a JSON list of 2,048 bytes is asked for with a limit of 1,024 bytes, and again with a limit of 4,096
- **THEN** the first answer carries no rows and an empty body, the second the whole list as rows
