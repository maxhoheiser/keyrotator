# Spec Delta

## Purpose

The rules that keep a key out of sight and on its host: one output path, the terminal guard, requests that follow no
redirect, base URLs rebuilt from their host, tools that get a value on standard input, one try per credential,
errors named without their message, and the helpers a repository's own try imports.

## ADDED Requirements

### Requirement: A request follows no redirect
A request SHALL treat a redirect as its answer and SHALL never send a second request to the host a redirect names.

#### Scenario: A redirect
- **WHEN** a host answers a request with a redirect
- **THEN** the answer is that redirect and no request follows it

### Requirement: A credential travels in a header
A request SHALL carry a credential in a header, send `keyrotator` as its user agent and be a `GET`. A form SHALL make
it a `POST` of the form, a JSON body a `POST` with `Content-Type: application/json`, and a named method SHALL be sent
as named.

#### Scenario: A header and a form
- **WHEN** one request carries a bearer header and another a form
- **THEN** the first is a `GET` with the header and the user agent, the second a `POST` of the encoded form

#### Scenario: A JSON body and another method
- **WHEN** a request carries a JSON body, another names `DELETE`, a third a JSON body and `PATCH`
- **THEN** they are a JSON `POST`, a `DELETE` without a body and a `PATCH` of the JSON

#### Scenario: The user agent
- **WHEN** a request is sent with headers that name no user agent
- **THEN** its `User-Agent` header is exactly `keyrotator`

### Requirement: A refusal is an answer
An HTTP error SHALL be an answer with its status, and with its body only where the body is a JSON object; a host that
does not answer, or answers something that is not HTTP, SHALL give an answer without a status.

#### Scenario: A refusal
- **WHEN** a host answers 401 with a JSON object, with HTML or with a JSON list
- **THEN** each is an answer of status 401, with the object as its body in the first case and an empty body otherwise

#### Scenario: No answer
- **WHEN** the request times out, or the host answers no status line or breaks off
- **THEN** the answer has no status

### Requirement: A base URL is rebuilt from its host and its path
A base URL a file names SHALL be refused, with nothing sent, unless it is https without a user; it SHALL be rebuilt
from its host and path without query, fragment or last slash. Where a repository names its hosts, any other host, a
port included, SHALL be refused.

#### Scenario: An allowed host
- **WHEN** `https://API.test/v2/?next=https://other.test#there` is checked against the hosts `api.test` and `demo.test`
- **THEN** it becomes `https://api.test/v2`

#### Scenario: Another host or plain http
- **WHEN** the base is `http://api.test/v2`, `https://other.test\@api.test/v2` or `https://api.test:8443/v2`
- **THEN** it is refused, plain http as "its base URL is not https, so nothing was sent" and the others as naming another host

#### Scenario: No hosts named
- **WHEN** no host is named and the base names a user, or is no URL
- **THEN** it is refused as "its base URL names a user before its host, so nothing was sent" or "its base URL is no URL, so nothing was sent"

### Requirement: A tool gets a value on standard input
A tool SHALL be run with every value on its standard input and none among its arguments. A tool that is not on the
path SHALL be named as such. A failure SHALL name the first three words of the call and the last lines of its error
output with every key shape masked, or withhold that output where the caller asks.

#### Scenario: A value in, a failure out
- **WHEN** a tool echoes its standard input reversed, and another fails printing a text shaped like an OpenRouter key
- **THEN** the first answers the reversed value, and the second's failure holds `[key]`, neither the key nor its fourth word

#### Scenario: A missing tool
- **WHEN** a tool that is not installed is run
- **THEN** the failure says "<tool> is not installed or not on the PATH"

#### Scenario: A withheld message
- **WHEN** a tool whose message is to be withheld fails printing a generated value
- **THEN** the failure says "failed with status <n>; its message is withheld" and holds no part of what the tool printed

### Requirement: A tool runs with the table's environment
A tool SHALL run with the shell's own environment, the environment its runner is made with for every name the shell
does not set, and the runner's extra paths after the shell's `PATH`. It SHALL run in the directory the call names,
or else in the process's own.

#### Scenario: Shell and table
- **WHEN** the runner is made with two variables, the shell sets one of them, and the runner names an extra path
- **THEN** the tool gets the shell's value for the one, the table's for the other, and a `PATH` ending in the extra path

#### Scenario: A directory
- **WHEN** a tool that prints its working directory is run with a directory named, and then without one
- **THEN** it prints that directory, and then the process's own

### Requirement: An id and a secret make one Basic header
A client's id and secret SHALL make one `Basic` header that reads back as `<id>:<secret>`.

#### Scenario: A client
- **WHEN** a header is made of an id and a generated secret
- **THEN** it starts with `Basic `, does not hold the secret in clear, and decodes to `<id>:<secret>`

### Requirement: A repository's own try imports its helpers from the package
`keyrotator` SHALL export `Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon` and `ask` for a
repository's own try; `ask` SHALL be the request that follows no redirect and answer an `Answer`, the type `refused`
and `said` take. `soon(expires, warning_days)` SHALL answer `: RENEW IT, <n> day(s) are left` where fewer than
`warning_days` whole days are left before the date `expires` names, and nothing for a later date or a text it cannot
read as a date.

#### Scenario: The names a try imports
- **WHEN** a module runs `from keyrotator import Failure, Answer, secure, refused, basic, said, soon, ask`
- **THEN** every name resolves to the one of the package, `Answer` is the type `ask` answers, and `ask` sends through the opener that follows no redirect unless it is handed another

#### Scenario: An end date
- **WHEN** `soon` is given a date 3 days ahead with 14 days, a date 20 days ahead with 14 and with 30 days, and a text that is no date
- **THEN** it answers ": RENEW IT, 2 day(s) are left", nothing, ": RENEW IT, 19 day(s) are left", and nothing

### Requirement: A command that opens a value file runs from a terminal only
`validate`, `rotate`, `check`, `push`, `verify`, `prune`, `cycle`, `update`, `align` and `guardrails`, and every read
of the keychain, SHALL refuse to run without a terminal on standard input, before opening any file, reading the
keychain or printing a line on standard output.

#### Scenario: No terminal
- **WHEN** each of `validate`, `rotate`, `check`, `push`, `verify`, `prune`, `cycle`, `update` and `align` runs with standard input that is no terminal
- **THEN** it exits 1 and says "`<command>` runs from a terminal only: nothing was read, made, set or revoked" on standard error

#### Scenario: Nothing opened before the refusal
- **WHEN** each of those nine commands runs without a terminal on a table whose value files and templates are all written
- **THEN** none opens a file under the root or prints a line on standard output, while `validate` run from a terminal under the same record opens the value files

#### Scenario: guardrails without a terminal
- **WHEN** `guardrails` runs with standard input that is no terminal
- **THEN** it exits 1 with the same sentence for `guardrails`, the keychain is not read and nothing is sent

### Requirement: A credential is tried once
A credential SHALL be tried at most once for one table, however many keys and steps ask: the answer, or the refusal,
is given again. A try that does something beside answering SHALL be asked for first; anything but `yes` SHALL leave
it untried, neither proven nor refused.

#### Scenario: Two checks
- **WHEN** `check api` runs twice on one table
- **THEN** the service is asked once and the ledger holds one record

#### Scenario: A try that costs something
- **WHEN** a try that ends a session is due and the answer is not yes
- **THEN** the question names what the try does, the service is not called, and the key is "not tried, as you chose: nothing recorded"

### Requirement: A failure is one line and an unexpected error is named by its class
A failure SHALL end the command with exit 1 and one line `keyrotator: <message>` on standard error. Any other error
SHALL be named as `keyrotator: stopped by <Class> at <file:line in function> < ...`, with neither its message nor a
local value.

#### Scenario: A failure and an error
- **WHEN** `check nothing` runs, and then `check api` on a table whose try raises an unexpected error holding a value
- **THEN** the first prints `keyrotator: name one or more of:`, the second `keyrotator: stopped by` with the frames, and the value appears nowhere

### Requirement: Output takes one path
Every line the package prints SHALL go through one output function of `safety`, so a test that captures it sees
everything; no other module SHALL call `print`.

#### Scenario: A search of the package
- **WHEN** the package's modules are searched for `print(`
- **THEN** it is found only in the output functions of `safety`
