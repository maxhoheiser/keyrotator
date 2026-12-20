# Spec Delta

## MODIFIED Requirements

### Requirement: A key is deleted by its hash
`revoke_credentials` SHALL `DELETE /keys/<hash>` with the management key and fail, naming the key and the status,
for any answer but 200. On 200 it SHALL answer the `propagation_seconds` OpenRouter gives, the seconds a request with
the deleted key may still succeed (VENDOR-FACTS §6), or nothing where the answer holds no such number.

#### Scenario: Deleted and not found
- **WHEN** one key is deleted with 200 and another answers 404
- **THEN** the first sends one `DELETE`, the second fails with "asked to delete the key another, answers 404"

#### Scenario: The time a deletion takes to reach every request
- **WHEN** a key is deleted with 200 and the documented body `{"deleted": true, "propagation_seconds": 300}`, and another with 200 and that body without `propagation_seconds`
- **THEN** the first answers 300 seconds and the second answers nothing

## ADDED Requirements

### Requirement: A try that could not be made says so
`check_active_credentials` SHALL answer a try that could not be made as `Unanswered`, in the same words as before: no
answer, or a status of 408, 429 or 500 and above, on `GET /key` or on `GET /models/user`, and on `GET /models/user`,
which follows a `GET /key` that took the key, also 403 or a 200 without a list. Every other failure SHALL be a refusal
of the key.

#### Scenario: Not answered
- **WHEN** `GET /key` gets no answer, or answers 503, 429 or 408, or the models answer 200 without a list, 403, 503 or 429
- **THEN** each answer is an `Unanswered` saying "OpenRouter did not answer", "OpenRouter answers <status>", or "OpenRouter, asked for the models the key may call, answers <status> and no list of them"

#### Scenario: Refused
- **WHEN** `GET /key` answers 401 or 403, or lists no budget for the key, or the models list names another model
- **THEN** the answer says "OpenRouter answers <status>", names the missing guardrail or names the model, and is no `Unanswered`
