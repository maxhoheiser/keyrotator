# Spec Delta

## Purpose

A key of OpenRouter made, listed, proven and deleted under a guardrail the table names, through OpenRouter's
management API with the management key of a connection; the `guardrails` command; and the try of an OpenRouter key
that is in no table.

## ADDED Requirements

### Requirement: A key is made under its guardrail
`issue_credentials` SHALL find the one guardrail of the table's name, `POST /keys` with the key's name and assign the
new key to the guardrail by its hash, all with the management key, and answer the key. `rotate` SHALL write it into
its files and print neither the key, its hash nor the management key.

#### Scenario: A new key
- **WHEN** the guardrail is listed, the key is made with 201 and the assignment counts 1
- **THEN** the requests are the guardrail list, `POST /keys` with `{"name": <name>}`, and `POST /guardrails/<id>/assignments/keys` with the hash

#### Scenario: Through rotate
- **WHEN** `rotate` makes such a key for a file that holds another line
- **THEN** the file holds that line and the key, the ledger records a name `<base>-<day>`, and nothing printed holds the key, the hash or the management key

### Requirement: No key is made without its one guardrail
`issue_credentials` SHALL make no key, sending nothing but lists, where OpenRouter holds no guardrail of the table's
name, or more than one.

#### Scenario: No guardrail
- **WHEN** the guardrail of the key is not in the list
- **THEN** it fails with "OpenRouter has no guardrail named the-repository-review: `guardrails` makes it, and no key is made without it"

#### Scenario: Two of one name
- **WHEN** two guardrails carry the name
- **THEN** it fails with "holds 2 guardrails named the-repository-review: delete all but one"

### Requirement: A key that did not come under its guardrail is deleted again
A key that was made and not assigned SHALL be deleted again by its hash; where that fails, or the answer to the make
lacks the key or its hash, the failure SHALL say in capitals to delete it at OpenRouter under its name. A refused make
SHALL be named by its status.

#### Scenario: Not assigned
- **WHEN** the assignment answers 400, or 200 with a count of 0
- **THEN** the key is deleted by its hash and the failure ends "; it is deleted again"

#### Scenario: The delete fails too
- **WHEN** the assignment and the delete both answer 500
- **THEN** the failure ends "DELETE IT AT OPENROUTER, where it is named <name>: no guardrail holds it" and holds neither key nor hash

#### Scenario: An answer without the key
- **WHEN** a 201 lacks the hash or the key
- **THEN** the failure is "OpenRouter made a key and its answer does not hold it; DELETE IT AT OPENROUTER, ..."

#### Scenario: A refused make
- **WHEN** `POST /keys` answers 400
- **THEN** the failure is "OpenRouter, asked for a new key, answers 400"

### Requirement: A list is read page after page
A list of the management API SHALL be read by `offset` page after page, up to its `total_count` where it gives one
and to its first empty page otherwise. Keys SHALL be listed with the disabled ones, by hash, name and date, never by
their label.

#### Scenario: A list with a total
- **WHEN** the guardrails come as a page of 2 and a page of 1 with a total of 3
- **THEN** two pages are asked for, at offsets 0 and 2

#### Scenario: The keys
- **WHEN** the keys come as a page of 2, a page of 1 and an empty page
- **THEN** pages at offsets 0, 2 and 3 are asked for and each key is listed by hash, name, date and the hash's first 12 characters

### Requirement: A key belongs to its base
An issued key SHALL be one of a table's key where its name is the key's base, or the base with `-<day>` and a
counter; every other key of the workspace SHALL be no key of the table, and `list` SHALL say once that the
workspace's list holds the keys of other repositories.

#### Scenario: Names of the workspace
- **WHEN** names of this repository, of another repository, of another base and one made by hand are held against a key
- **THEN** only the first belongs to it

#### Scenario: The list of the workspace
- **WHEN** `list` shows three keys of one workspace and an issued key of another repository
- **THEN** it names that key "NOT IN THE TABLE (OpenRouter)", says once that the workspace lists other repositories' keys, and lists the workspace once

### Requirement: A key is deleted by its hash
`revoke_credentials` SHALL `DELETE /keys/<hash>` with the management key and fail, naming the key and the status,
for any answer but 200.

#### Scenario: Deleted and not found
- **WHEN** one key is deleted with 200 and another answers 404
- **THEN** the first sends one `DELETE`, the second fails with "asked to delete the key another, answers 404"

### Requirement: A key is proven by its own budget
`check_active_credentials` SHALL ask `GET /key` with the key itself, refuse a management key, and refuse a key without
a budget of scope `api_key` of the guardrail's limit a month, before anything else is asked.

#### Scenario: No budget
- **WHEN** `GET /key` lists no budget for the key
- **THEN** it says "OpenRouter holds it under no guardrail of 40 USD a month (the guardrail the-repository-review, which `guardrails` sets)" after one request

#### Scenario: A budget of another layer, amount or interval
- **WHEN** the key's budget is the key's own limit, a member's, another amount or a weekly one
- **THEN** it says "OpenRouter holds it under no guardrail of 40 USD a month"

#### Scenario: A management key in a value file
- **WHEN** `GET /key` says the key is a management key
- **THEN** it says "OpenRouter takes it as a management key" after one request

#### Scenario: A refused key
- **WHEN** `GET /key` answers 401
- **THEN** it says "OpenRouter answers 401"

### Requirement: A key is proven by the models it may call
`check_active_credentials` SHALL then ask `GET /models/user?limit=20` with the key, take each model id without its
variant, and require exactly the guardrail's models, naming at most three differences and counting the rest; a list
that is refused or cannot be read SHALL prove nothing.

#### Scenario: The guardrail's models
- **WHEN** the budget is right and the list holds the guardrail's models, one also as `:batch`
- **THEN** the key is proven with two requests, both with the key, and the keychain is not read

#### Scenario: Another model
- **WHEN** the list holds the guardrail's models and one more
- **THEN** it says "it may call c-lab/another (the guardrail the-repository-review names a-lab/model-one, a-lab/model-two, b-lab/model-three: `guardrails` sets it)"

#### Scenario: A missing model
- **WHEN** the list lacks a model of the guardrail
- **THEN** it says "it may not call b-lab/model-three (the guardrail the-repository-review ..."

#### Scenario: Every model
- **WHEN** the list holds twenty other models
- **THEN** it names three of the differences and "and 20 more differ"

#### Scenario: No list
- **WHEN** the models answer 200 without a list, or 403 with the right models
- **THEN** it says "OpenRouter, asked for the models the key may call, answers <status> and no list of them"

#### Scenario: Through check
- **WHEN** `check` meets a key of a file under no guardrail
- **THEN** it fails naming the file and the missing budget, prints no key and reads no keychain

### Requirement: A refused management key is named as one to store anew
Where the management API answers 401 or 403, the failure SHALL say that OpenRouter refuses the management key of the
keychain, that it ended or is no management key, and how a new one is made and stored, never the key.

#### Scenario: 401 and 403
- **WHEN** the list of keys answers 401, and then 403
- **THEN** each failure starts "OpenRouter refuses the management key of the keychain (<status>): it ended, or it is no management key; make one in the workspace `example-workspace` at OpenRouter" and holds no key

### Requirement: guardrails sets the table's guardrails after one question
`guardrails` SHALL show each guardrail of the table beside what OpenRouter holds of its name, ask once, and on `yes`
make a missing one with `POST /guardrails` and set one that is there whole with `PATCH`, each with its models, budget a
month and own provider keys counted. It SHALL take no word and stop at a refusal.

#### Scenario: Make one, set one
- **WHEN** one guardrail is missing, the other is held with another budget and slug, and the answer is yes
- **THEN** the first is made with its description, the second patched whole, both shown beside the held state, and it ends "guardrails: done. `check openrouter` holds each key to its own."

#### Scenario: Anything but yes
- **WHEN** the answer is `y`
- **THEN** nothing but lists is sent and it ends "guardrails: nothing set."

#### Scenario: A refusal
- **WHEN** OpenRouter answers 400 to the first make
- **THEN** it exits 1 with "keyrotator: OpenRouter, asked to set the guardrail the-repository-app, answers 400" and makes nothing more

#### Scenario: One guardrail
- **WHEN** the table has one guardrail
- **THEN** the question is "Set this one at OpenRouter as the table says? Every key under one follows at once. Type yes: "

#### Scenario: A word
- **WHEN** `guardrails` gets a word
- **THEN** it fails with "`guardrails` takes no word: it sets every guardrail of the table" before the keychain is read

#### Scenario: No key of OpenRouter
- **WHEN** the table has no key of OpenRouter
- **THEN** it fails with "no key of the table is under a guardrail of OpenRouter: nothing to set", sending and asking nothing

### Requirement: guardrails sets each guardrail through the connection of its first key
`guardrails` SHALL list, make and set each guardrail with the connection and the HTTP call of the first key under it
in the table's order, and list the guardrails of each connection once. Keys under one guardrail with different
connections SHALL be refused, naming both, before the keychain is read and with nothing sent.

#### Scenario: Two guardrails through two connections
- **WHEN** two keys are under two guardrails through two connections and the answer is yes
- **THEN** each connection's guardrails are listed once with its own management key, and each guardrail is set with the management key of its key's connection

#### Scenario: One guardrail, two connections
- **WHEN** the keys `review` and `second` are under one guardrail through different connections
- **THEN** `guardrails` exits 1 with "the keys review and second are under the guardrail the-repository-review through different connections: give them one", reads no keychain and sends nothing

### Requirement: A guardrail is told and shown in a person's words
A guardrail SHALL be told as its budget a month with own provider keys counted and its models; what OpenRouter holds
SHALL be shown as its budget and interval, whether own keys count, and its models or "every model".

#### Scenario: Told and sent
- **WHEN** a guardrail of 5 USD and one model is told and its body is built
- **THEN** it reads "5 USD a month, own provider keys counted; a-lab/model-small", and the body holds that model, 5, `monthly` and own keys counted

#### Scenario: Held
- **WHEN** a held guardrail without budget or models is shown, and one of 5 USD a day with own keys counted or not
- **THEN** they read "no budget; every model" and "5 USD daily, own provider keys counted" or "NOT counted"

#### Scenario: The table's guardrails
- **WHEN** a table holds keys under two guardrails, one of them twice
- **THEN** its guardrails are each named once, in the table's order

### Requirement: An OpenRouter key outside the table is tried by itself
The try of an OpenRouter key SHALL ask `GET /key` with the key, say that OpenRouter takes it with its limit and what is
left, and its end date with a warning within the warning days the try is made with, never its label; a management
key and any answer but 200 SHALL be refused.

#### Scenario: Limit and label
- **WHEN** OpenRouter answers a label, a limit of 20 and 12.5 left
- **THEN** the try answers "OpenRouter takes it; its limit is 20, 12.5 of it left" without the label

#### Scenario: An end soon
- **WHEN** the key ends in 3 days, and another in 60
- **THEN** the first answer ends ": RENEW IT, 2 day(s) are left", the second has no warning

#### Scenario: Another warning
- **WHEN** the try is made with a warning of 30 days and the key ends in 20
- **THEN** the answer ends ": RENEW IT, 19 day(s) are left"

#### Scenario: A management key
- **WHEN** OpenRouter says the key is a management or provisioning key
- **THEN** the try fails with "a management key, which makes and deletes keys"

#### Scenario: Any other answer
- **WHEN** OpenRouter answers 401, or nothing
- **THEN** the try fails with exactly "OpenRouter answers 401" or "OpenRouter did not answer", without the key
