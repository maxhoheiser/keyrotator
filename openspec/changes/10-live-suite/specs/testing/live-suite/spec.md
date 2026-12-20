# Spec Delta

## Purpose

Proves every store and every provider with an API against sandboxes made for it, on demand only, so a call the unit
suite fakes is shown to reach the real API before a release, and no sandbox keeps a name of a run after it.

## ADDED Requirements

### Requirement: Live tests run only when asked for
Every live test SHALL sit under `tests/live/` and carry the marker `live`, and pytest SHALL deselect every `live` test
unless its command line selects them with `-m`. `make test-live` SHALL select the live tests and nothing else.

#### Scenario: A plain run deselects the live tests
- **WHEN** pytest collects `tests/live` with no `-m` on its command line
- **THEN** it deselects every test there and selects none

#### Scenario: make test-live runs the live tests alone
- **WHEN** the pytest command `make test-live` runs is collected
- **THEN** it selects at least one test, and every test it selects lies under `tests/live/`

#### Scenario: A live test without the marker is caught
- **WHEN** a test under `tests/live/` does not carry the marker `live`
- **THEN** the unit suite fails and names that test

### Requirement: Sandbox values come from the environment or .env.live
A live test SHALL take each value by its name in `env.examples/env.example.live`, from the process environment first,
else from `.env.live` at the root of the checkout that runs it, read with keyrotator's own value-file reader. Beside
`.env.live` it SHALL read only the throwaway files under its `tmp_path`: no other value file, no ledger, not the
login keychain, and no line of `.env.live` the template does not name.

#### Scenario: The environment wins over the file
- **WHEN** a name of the template is set in the process environment and filled in `.env.live`
- **THEN** the test uses the value of the environment

#### Scenario: The file fills a name the environment lacks
- **WHEN** a name of the template is not set in the environment and is filled in `.env.live`
- **THEN** the test uses the value of `.env.live`

#### Scenario: A name the template does not list is not read
- **WHEN** `.env.live` holds a line whose name the template does not list
- **THEN** no live test receives that line

### Requirement: A test with missing values skips and names them
A live test whose sandbox values are incomplete SHALL skip with a reason that names its sandbox and every missing name,
SHALL contain no value in that reason, and SHALL leave the tests of the other sandboxes to run.

#### Scenario: A missing key skips one sandbox
- **WHEN** `LIVE_DEPLOYBASE_API_KEY` is neither in the environment nor filled in `.env.live`
- **THEN** the Deploybase test skips with a reason naming the Deploybase sandbox and `LIVE_DEPLOYBASE_API_KEY`
- **AND** the tests of the other sandboxes still run

### Requirement: The live workflow runs only by hand on main
`.github/workflows/live.yml` SHALL start only on `workflow_dispatch`, run its job only for `refs/heads/main`, name the
environment `live`, hold `contents: read` and no other permission, check out without keeping credentials, restore no
cache, and read every secret and variable it uses from that environment in the one step that runs the live tests.

#### Scenario: A pull request starts no live run
- **WHEN** the workflow file is read
- **THEN** its only trigger is `workflow_dispatch`: no `pull_request`, `push`, `schedule` or other event

#### Scenario: A dispatch on another branch runs nothing
- **WHEN** the workflow is dispatched on a branch other than `main`
- **THEN** its job is skipped and no sandbox value reaches a runner

#### Scenario: The sandbox values stay in one step
- **WHEN** the workflow file is read
- **THEN** every `secrets.` and `vars.` reference sits in the `env` of the step that runs the live tests, in the job
  that names the environment `live`

#### Scenario: The job can write nothing and keeps nothing
- **WHEN** the workflow file is read
- **THEN** its permissions and its job's are `contents: read` alone, the checkout sets `persist-credentials: false`, and
  `setup-uv` sets `enable-cache: false`

### Requirement: One live run at a time, never cancelled by another
The live workflow SHALL run one dispatch at a time and SHALL never cancel a running one for a later dispatch, so no
second run cuts a running teardown.

#### Scenario: A second dispatch waits
- **WHEN** the workflow is dispatched while a live run is in progress
- **THEN** the second run waits for the first to finish and neither is cancelled

### Requirement: A skipped or empty live run fails the workflow
The live workflow SHALL fail when its JUnit report holds a skipped test, no test at all, or cannot be read, and SHALL
print each skipped test as `<classname>::<name>: <reason>`. A report in which tests ran and none was skipped SHALL pass.

#### Scenario: One skip fails the run
- **WHEN** the report of a live run holds one skipped test among passed ones
- **THEN** the skip check exits 1 and prints that test with its reason

#### Scenario: An empty report fails the run
- **WHEN** the report holds no test
- **THEN** the skip check exits 1

#### Scenario: A missing report fails the run
- **WHEN** the report file does not exist or is not a JUnit report
- **THEN** the skip check exits 1

#### Scenario: A complete run passes
- **WHEN** the report holds tests and none was skipped
- **THEN** the skip check exits 0 and prints the counts

### Requirement: Each store runs two rounds against its sandbox
For each store (a GitHub environment, a Deploybase project scope, a Scalingo app, a Railway service) a live test SHALL
run two rounds of the cycle on one made-here key whose one target is that store's place. Each round SHALL exit 0, its
push SHALL print the store's restart line where the store restarts something, and round two SHALL end the first key.

#### Scenario: The second round replaces the first key in the environment
- **WHEN** the GitHub store test has run its two rounds on its sandbox environment
- **THEN** both exited 0, and a following `keyrotator verify` exits 0: the environment's secret was set at or after the
  time the files hold the second key

#### Scenario: A store that runs something is restarted
- **WHEN** the Scalingo store test pushes a key to its sandbox app
- **THEN** the push prints the app's label followed by `restarted`, never `nothing restarted`, and the round exits 0
  only after the restart's operation is done

### Requirement: A prune that waits for a restart is retried within a bound
Where a store's restart is not waited for (a Deploybase build, a Railway redeploy), round two SHALL run the cycle's
steps through `verify`, each exiting 0, then `prune` of the key every 30 seconds for at most 15 minutes until it exits 0.
Each earlier `prune` SHALL name only the store's deployment from before the push; any other reason, or the bound, SHALL
fail the test naming the last line.

#### Scenario: The drift clears
- **WHEN** the Deploybase test's `prune` first prints `NOTHING ENDED` naming the live deployment as built before the
  line was set, and a later one exits 0
- **THEN** the round passes

#### Scenario: Another reason fails at once
- **WHEN** an interim `prune` prints `NOTHING ENDED` with a reason that names no deployment of the store
- **THEN** the test fails at once, naming that line, and sends no further `prune`

#### Scenario: The bound fails the test
- **WHEN** `prune` still exits 1 after 15 minutes
- **THEN** the test fails naming the last line `prune` printed

### Requirement: The redeployed Railway service runs on the second key
After round two of the Railway store test settled, the test SHALL read the sandbox service's `/live.json` and require,
under its variable, the SHA-256 of the second key; the first key's digest, none, or a page it cannot read SHALL fail the
test, naming the variable and which it saw, never a value or a digest.

#### Scenario: The service reads the upserted key
- **WHEN** round two has settled and the page gives the SHA-256 of the second key under the test's variable
- **THEN** the test passes

#### Scenario: The service still runs on the first key
- **WHEN** the page gives the SHA-256 of the first key under the test's variable
- **THEN** the test fails naming the variable and that the service runs on the earlier key

### Requirement: The stand-in answers the questions a round asks and no other
The stand-in person SHALL answer each question a live round asks with the answer its test gave for that question,
`yes`, or `no` where the test reads a guardrail back, and a live test SHALL fail when its run asked a question it did
not expect or did not ask one it expected, naming the question.

#### Scenario: The earlier made-here key is ended after a yes
- **WHEN** round two's `prune` of a made-here key asks whether the earlier key is ended
- **THEN** the stand-in answers `yes`, the output says the key is kept and never that the ledger keeps the earlier one

#### Scenario: An unexpected question fails the test
- **WHEN** a round asks a question the test gave no answer for
- **THEN** the test fails naming that question

### Requirement: Each provider runs two rounds against its sandbox
For OpenRouter, the Scalingo token and each provider of the extras `[neon]`, `[logfire]` and `[gemini]`, a live test
SHALL run `keyrotator cycle` twice on one key whose target is a place without a store. Both SHALL exit 0, and a provider
that lists its keys SHALL list the second and not the first afterwards.

#### Scenario: The earlier OpenRouter key is revoked
- **WHEN** the OpenRouter test has run `cycle` twice
- **THEN** both runs exited 0, `check` passed in each, and the sandbox workspace lists the second key and not the first

#### Scenario: A role password is reset twice
- **WHEN** the Neon role-password test has run `cycle` twice on the role made for its run
- **THEN** both runs exited 0, and the second run's `check` signed in with the password of the second reset

### Requirement: The OpenRouter sandbox key is capped at 1 USD
The OpenRouter live test SHALL set its guardrail to at most 1 USD a month and one model, read back what OpenRouter
holds of it, and issue no key unless that is a monthly budget of at most 1 USD naming models.

#### Scenario: A guardrail above 1 USD stops the test
- **WHEN** what OpenRouter holds of the test's guardrail after `guardrails` ran is more than 1 USD a month, no budget,
  or every model
- **THEN** the test fails before any key is issued

### Requirement: Every live test leaves no name of its run behind
Every live test SHALL, whether it passed or failed, revoke every key of its run its provider lists and remove every line
of its run its store holds, then list the sandbox again and fail naming each name of its run still there, never a value.

#### Scenario: A failed round is still cleaned up
- **WHEN** round two of a store test fails after its push
- **THEN** the test removes the lines of its run from the store and revokes the keys of its run before it reports the
  failure

#### Scenario: A leftover is reported by name
- **WHEN** after the teardown the store still holds a name of the run
- **THEN** the test fails and names that variable, never its value

### Requirement: Live names are unique to the run
Every key, store variable and database role a live test creates SHALL carry a name unique to that run and its
attempt, of at most 63 characters, and a teardown SHALL revoke or remove only names of its own run and attempt.

#### Scenario: Another run's key survives a teardown
- **WHEN** the sandbox workspace lists a key whose name belongs to another run
- **THEN** the teardown of this run leaves that key alone

#### Scenario: A second attempt of a run names apart
- **WHEN** the names of a test are made for attempt 1 and for attempt 2 of one workflow run, with the longest run id
- **THEN** no name of attempt 2 equals or continues a name of attempt 1, and none is longer than 63 characters

### Requirement: No sandbox value reaches the output or the report
No line a live test, the `keyrotator` command it runs, a probe or the live workflow prints, and no JUnit report, SHALL
contain a sandbox value, a key the test issued, or the secret part of either (a URL's password, a JSON key's
`private_key`). Every live test SHALL check each command's output for them, its value file read again after the
command, and fail naming the variable, never the value.

#### Scenario: The captured output holds no value
- **WHEN** the OpenRouter test ends
- **THEN** its captured stdout and stderr contain neither the sandbox management key nor either key it issued

#### Scenario: A printed part of a value is found
- **WHEN** a command's output holds the password of the role URL the value file holds, and not the whole URL
- **THEN** the test fails naming the variable of that URL, never the password

#### Scenario: A leak is reported by name alone
- **WHEN** a command's output holds a sandbox value and the test runs with the options of `make test-live`
- **THEN** the test fails naming the variable, and neither the printed report nor the JUnit file holds the value

### Requirement: The template names every sandbox value
`env.examples/env.example.live` SHALL list every name the live suite reads, each under `# secret` or `# variable` and
under a comment naming its sandbox, and SHALL hold no value; `.env.live` SHALL be ignored by git.

#### Scenario: A name outside the template is caught
- **WHEN** a live test reads a name `LIVE_*` that the template does not list
- **THEN** the unit suite fails and names it

#### Scenario: The filled file is never committed
- **WHEN** `git check-ignore .env.live` runs in the checkout
- **THEN** it reports the file as ignored

### Requirement: The probes run apart from the suite and print no value
The Railway probe and the guardrail-policies probe SHALL be scripts a person runs, never collected by pytest, and
SHALL print status lines, field names and the fields they read alone. The policies probe SHALL use a guardrail and
keys of its own run and end them when it ends, and each probe SHALL name by id and name what it made and could not end.

#### Scenario: The probes are not collected
- **WHEN** pytest collects `tests/live` with `-m live`
- **THEN** neither probe is among the collected modules

#### Scenario: A probe prints no value
- **WHEN** a probe's printing function is given an answer holding a generated token
- **THEN** its printed lines name the fields and statuses and hold no part of the token

#### Scenario: The policies probe leaves nothing of its run
- **WHEN** the policies probe ends, after its steps or after a failure in one
- **THEN** it has revoked every key of its base and deleted its guardrail, and its last lines say that the workspace
  lists neither and name by id and name each budget policy the workspace still lists

#### Scenario: What a probe could not end is named
- **WHEN** the delete of a token the Railway probe's `tokens` part made is refused
- **THEN** the probe prints that token's id, its name and the status, and no part of the token
