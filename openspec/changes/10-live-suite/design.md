## Context

See proposal.md, Why. What this change builds on, by the change that delivers it:

| Needed | From | ARCHITECTURE |
|---|---|---|
| `keyrotator.cli.main(argv, *, seams) -> int`, `seams` required with no default; `cli.console()`, the console script's entry and the one place that makes the real `Seams(runner=Runner, ask=safety.ask, keychain=default_keychain, clock=SystemClock())`; `table.Seams`, four required fields with no default (`runner`, `ask`, `keychain`, `clock`); `safety.Clock` and `safety.SystemClock()`; `table.parse(text)`, `table.build(table, root, seams) -> Config`; `cycle`, `validate`, `rotate`, `check`, `push`, `verify`, `prune`, `guardrails`, `targets`, `--force`, `--overwrite`, `--config`; `KEYROTATOR_ROOT`; the `http` try | 02 (design Decisions 2, 6, 11, 12) | §2, §4, §5 |
| `Config` with `places` and `keys` (tuples) and `template_of(file)`; `Place.store`, `Key.provider`; `Plan.extra`; the Store and Provider protocols; the `Keychain` protocol (`name`, `password(service, account)`) behind `KeychainConnection`; the made-here and OpenRouter providers, the GitHub store (`GitHubCli(run, root)`), the value-file reader; the stand-in person of the ported tests (`Terminal` of `tests/unit/keytable.py`: a terminal that types the answers it is given, installed on `sys.stdin` and `input`, and records each question) | 01 (design Decisions 2, 3, 4, 10) | §3, §4, §6; TESTING §1 |
| Deploybase store, its `deploybase` connection; "cycle stops at prune right after its build" | 05 | §3 |
| Scalingo store and token, the `scalingo` connection and try, each waiting with the table's clock (02's `Seams.clock`) | 06 | §3, §4 |
| Railway store, which pauses with the table's clock (02's `Seams.clock`, 07 Decision 12), the `railway` connection and try; no token provider (MAX-17, after OQ-4) | 07 | §3, §4 |
| The Neon, Logfire and Gemini providers, the `logfire` connection, the `neon` try; VENDOR-FACTS §8 (Neon), §9 (Logfire), §10 (Google API keys) | 08 | §3, D4 |
| `keyrotator.toml` of this repository, `keyrotator lint` in the gate and in CI's `Key Table` | 11, 02 | §8 |

Four facts of the key tool shape the harness (read in `scripts/key_tool.py` of the consumer repositories, never run):

- Every command that opens a value file refuses without a terminal (`terminal_only`); so does a keychain connection.
- `cycle` runs `validate`, `rotate`, `check`, `push`, `verify`, `prune` and stops at the first that fails (`cycle`,
  `STEPS`). `push` records when it saw each store hold the key before it restarts the store (`ledger.saw`, then
  `restarted`), and prints `<label>: restarted`, or `<label>: nothing restarted: <why>` where nothing runs.
- `push` asks one question a store unless `--overwrite` answers it, never for a store of production (`agreed`).
- `prune` of a key no provider lists (made-here, a role password) ends nothing while a store's `holders` names someone
  (`<key>: NOTHING ENDED: …`, exit 1); otherwise it asks whether a person ended the earlier key where the provider says
  how (`ended_by`), and on anything but `yes` keeps the ledger's record and still exits 0 (`end_by_hand`). `prune` of a
  listed key asks before it revokes and on anything but `yes` revokes nothing and exits 0.

TESTING §1 says a test "never reads `.env*` ... of the checkout" and never calls a network host; TESTING §3 says the
live suite runs by hand against sandboxes. The live suite is the one place where both rules give way, and TESTING §3
says exactly how far (D4).

No store can take a line out today: 01 leaves `remove_secrets` out because no step calls it (01's design, Decision 4),
and 05, 06 and 07 defer it to "the live suite's cleanup (10)". ARCHITECTURE §6 says it arrives with its first caller as
a MODIFIED requirement of `core/model`. This change is that caller (D7).

## Goals / Non-Goals

**Goals:** one command, `make test-live`, and one dispatch, `live`, that prove each store and each issuing provider,
the extras' included, through the command a consumer runs; no name of a run left in any sandbox; no value in any output
or report; a run that skips anything counts as failed; the questions sibling plans hand to the suite answered or handed
back by name.

**Non-Goals:** a live test in a pull request or on a schedule; the by-hand provider (no API to call); the ledger's stages
(04 is no dependency of this change, so every assertion holds for the key tool's ledger and for 04's alike); a step that
removes a line (only the live suite calls `remove_secrets`); the Railway token provider and its live test, which are
MAX-17's once OQ-4 is answered (D13); the owner's own value files, ledger, keychain or stores.

## Decisions

### D1. A throwaway checkout per test, driven through the real command (TESTING §3; ARCHITECTURE §2, §5)

Each test writes under its `tmp_path` a checkout of its own: a `keyrotator.toml` of one place and one key, the place's
template, and its value file (mode 600) filled from the sandbox values. It runs `keyrotator.cli.main([...], seams=…)`
in process with `--config` naming that table and `KEYROTATOR_ROOT` set to that checkout, so the table loader, the
command and the steps a consumer runs are the ones under test, with the seams of D5. The throwaway tables are never
linted: lint's naming rules (a guardrail named after the repository) are this repository's, not a sandbox's.

- *Rejected:* calling the steps with a `Config` built in Python. It skips the table and the command, the two parts a
  consumer meets first.
- *Rejected:* one shared table for the whole suite, or this repository's own `keyrotator.toml`. A failure in one store
  would stop the others, and the owner's value files would hold sandbox values.

### D2. Two rounds, waiting for a restart nobody waits for (ARCHITECTURE §2, §7; 05 Decisions 6, 7; 07 Decisions 4, 7)

Round one issues key A and proves it in the store; its `prune` ends nothing, since the ledger holds one record. Round
two issues key B, proves it and ends A. How a round runs depends on whether the store's restart is waited for:

| Store | Restart | Round one | Round two |
|---|---|---|---|
| GitHub environment | none | `cycle all --force --overwrite` | the same |
| Scalingo app | `POST /restart`, its operation followed until `done` (06) | the same | the same |
| Deploybase project scope `production` | a build, queued, not waited for (05 Decision 6) | the same | the steps of `cycle` through `verify`, each its own command, then `settle` |
| Railway service | a 2-second pause, then `serviceInstanceRedeploy`, not waited for (07 Decision 4) | the same | as Deploybase |

05 states this itself: "cycle stops at prune right after its build", by design. `settle` runs `keyrotator prune <key>`
every 30 seconds for at most 15 minutes until it exits 0. Each earlier run must exit 1 with `<key>: NOTHING ENDED:`, and
every reason after it must be the store's holder sentence: the live deployment as built before the line was set
(05's `holders`), or `deployment <id> of <label> is <STATUS> … before the store held the lines` (07's `holders`); the
phrase each carries is read from the merged store. Any other reason fails the test at once, naming the line; the bound
fails it naming the last line. A provider's place has no store, so its rounds are `cycle` alone. The whole run stays
under the workflow's 90 minutes: two settles of at most 15 minutes, the rest minutes.

07's `holders` also fails, naming no deployment, where Railway's answer is not newest first or, naming no holder,
holds no REMOVED deployment (07 Decision 7, its fail-safe rule). `settle` takes either sentence as another reason and
fails at once, by intent: neither clears by waiting, since a deployment that ended FAILED or SKIPPED stays so, and
each is an answer to 07's Q6 that 7.13 records ("Questions handed to the live suite").

The Deploybase place's scope is `production` (the owner's answer to the critic's Q2), because only a production or
`all` place builds (05); a `preview` place would test no restart and no drift. A production place is a store of
production (05), so `--overwrite` never answers its push question: the stand-in types `yes` there (D3). Whether a
default-branch build goes live without a promote is 05's Q2: the owner answers it on the sandbox before the first run,
with a build queued through `POST /api/v1/deployments` as Q2 asks, not one started from the dashboard (🖐 7.3), and
the passing `settle` shows it again (05 says so). Should a build need a promote, the drift never clears,
`settle` fails at its bound by design, and the answer goes to ARCHITECTURE §12 as a finding against 05, whose follow-up
adds the promote; 3.2's run then waits for it, and this change adds no promote of its own.

- *Rejected:* `cycle` twice for every store. For Deploybase and Railway the second `cycle` stops at `prune` seconds
  after `push`, since `holders` names the deployment that is still live, and exits 1.
- *Rejected:* one round. It never reaches `prune`, the step that ends a key at the vendor and has the most vendor calls
  behind it (revoke, the holders check).
- *Rejected:* waiting a fixed time before `prune`. It hides what `prune` said meanwhile; `settle` checks every line.

### D3. The stand-in's answers are given and counted (01 `Terminal`; the key tool's `confirmed`)

Only the questions a round is known to ask are given an answer, each the answer the test means: `yes` to the push
question of a production place (Deploybase), to the question of an own rotation (Neon role password), to the prune
question of round two (`Is it ended?` for a made-here key, `Revoke 1 key(s) of …?` for a listed one) and to the first
`guardrails`' question, `no` to the second, which only reads the guardrail back (D6, D12). The test then asserts the
stand-in's recorded questions, in order, by their start: a question it did not expect, or one it expected and was not
asked, fails the test. A stand-in that runs out of answers types "" (the ported fake), so an unexpected question would
end in "nothing revoked" and exit 0; counting the questions is what catches it. Each round also asserts its success
line: `keeping` and no `the ledger keeps` for a made-here key, `revoked <A>` for a listed one.

### D4. Values from the environment, else from `.env.live` of the running checkout (TESTING §1, §3)

`tests/live/values.py` reads the names, their kind (`# secret`, `# variable`) and their sandbox from
`env.examples/env.example.live`: each name sits under a comment `# sandbox: <name>` and belongs to that sandbox. For each
name it takes the process environment first, else `.env.live` at the root of the running checkout, read through
keyrotator's own value-file reader (which never prints a value). The root is the parent of `tests/` as the module finds
it from its own path (`Path(__file__).parents[2]`), so a worktree reads its own `.env.live`, which it does not have; a
unit test hands `values()` a root under `tmp_path`. `values.py` never writes a value into `os.environ` and hands each
test only its own sandbox's names.

A test that hands a credential to a command keyrotator runs (`gh`, `neon`, `gcloud`) sets that command's variable
(`GH_TOKEN`, `NEON_API_KEY`) or configuration directory with `monkeypatch` for its own duration, and pytest undoes it
after. In the workflow the step's `env` holds the `LIVE_*` names alone, never `GH_TOKEN` or `NEON_API_KEY`, so no
command of another test sees a credential that is not its own.

- *Rejected:* `uv run --env-file .env.live` or a shell `source`. Both put every value into the process environment, a
  malformed line can be echoed in a warning or an error, and a quoted multi-line value does not survive a shell.
- *Rejected:* the main checkout's `.env.live` (the parent of `git rev-parse --git-common-dir`, as §5.1 finds the table).
  It would let a worktree session reach the owner's sandbox values.

### D5. The real seams, with a keychain of the suite's own (02 Decision 6; 01 Decision 10; TESTING §1)

02 hands every built-in its seams through `table.Seams`, and `cli.main(argv, *, seams)` requires them; only
`cli.console()`, the console script's entry, makes the real ones. The suite calls `cli.main(words, seams=…)` with
`Seams` of 02's four fields: `runner=Runner`, `ask=safety.ask` and `clock=SystemClock()`, the real ones `console`
makes, and `keychain=lambda: SandboxKeychain(items)` in place of `default_keychain`. `SandboxKeychain` is a class of
`tests/live/sandbox.py` that implements 01's `Keychain` protocol (`name = "the live suite's keychain"`,
`password(service, account)`) from a dict of the throwaway table's items and the sandbox's credentials, and answers
`None` for any other item. `KeychainConnection` reads through it as it reads any keychain, after its terminal guard,
which the stand-in passes. Every call to a vendor stays real; the keychain is the seam TESTING §1 lets a test replace.
The same `Seams` go to `table.build` in D6 and to the probes.

- *Rejected:* setting a keyring backend with `keyring.set_keyring`. It is process-wide state put back by a finalizer,
  and it holds only while 01's default keychain is keyring (OQ-2); the seam holds whatever OQ-2 decides.
- *Rejected:* the sandbox credentials in the owner's login keychain. It works on the Mac only, never in the workflow, and
  puts sandbox items beside the owner's own.
- *Rejected:* 05's `from_key` for every connection. It exists for Deploybase alone.

### D6. The objects the fixture uses, and how it lists, removes and reads (the owner's answer to the critic's Q1)

The fixture builds the same `Config` the command builds, from the same throwaway table and seams:
`keyrotator.table.build(keyrotator.table.parse(text), root, seams)` (02, Decision 2). It reaches the store as
`Place.store` of the one entry of `config.places` and the provider as `Key.provider` of the one entry of `config.keys`
(01, Decision 2), and calls only protocol operations (ARCHITECTURE §6):

| Need | Call | Why it answers that |
|---|---|---|
| a store's names | `store.plan({}, template).extra`, `template` the text of `config.template_of(place.file)` | `Plan.extra` is every name the store holds that the file has no line for (01's `Plan`; 05, 06 and 07 list names only the store holds as extra); with no line, every name it holds, GitHub's secrets included (the key tool's `github_plan`) |
| take a store's lines out | `store.remove_secrets(names)` | D7 |
| a provider's keys | `provider.list_credentials()`, each `IssuedKey.name` | 01's protocol |
| end a key | `provider.revoke_credentials(issued)` | 01's protocol; a key already gone counts as ended |
| the guardrail OpenRouter holds | a second `keyrotator guardrails`, answered `no`: it prints `  OpenRouter holds: <limit> USD <interval>, own provider keys <counted>; <models>` for the guardrail and sets nothing | 01's "guardrails sets the table's guardrails after one question" and "A guardrail is told and shown in a person's words" |

The record is restricted to the run's names: the teardown lists the store and keeps the names that match the test's
variable (equal to it or continuing it after `_`, D11), removes them, lists again and fails naming any that is still
there; it lists the provider's keys that match the test's base (after `-`), revokes each one, lists again and fails
naming any that is still listed. Names
of other runs and of the sandbox's standing parts are never touched or compared, so a `make test-live` on the Mac
beside a dispatch cannot fail the other.

- *Rejected:* comparing the whole sandbox with a record made before the test. A parallel run's names would show as
  differences, and the record would add nothing the run's prefix does not already say.
- *Rejected:* reading the guardrail with a request of the suite's own. The command already shows it, in words 01's
  spec fixes.

### D7. `remove_secrets` in the four stores (ARCHITECTURE §6; the owner's answer to the critic's Q1)

`remove_secrets(names)` takes each name the store holds out of it and skips a name it does not hold; it sends no
value, restarts nothing and is called by no step. Each store lists once, then removes:

| Store | Removal | Source |
|---|---|---|
| GitHub | `gh secret delete NAME` for a name `gh secret list` holds, `gh variable delete NAME` for one `gh variable list` holds, each with the store's `--env E` or `--app dependabot` (secrets alone) and `--repo R` | https://cli.github.com/manual/gh_secret_delete, https://cli.github.com/manual/gh_variable_delete (`-e/--env`, `-a/--app`, `-R/--repo`; read for this plan); recorded in VENDOR-FACTS §7 by task 1.1 |
| Deploybase | `DELETE /api/v1/projects/{id}/env/{envVarId}` for the entry of the place's scope alone, its id from the list | VENDOR-FACTS §5 (the endpoint); success is any `2xx` (RFC 9110 §15.3), since §5 states no status for it |
| Scalingo | `DELETE /v1/apps/{app}/variables/{variable_id}` per name, its id from `GET /v1/apps/{app}/variables` | VENDOR-FACTS §4; success is any `2xx` as above, and a `404` counts as removed: the list was read a moment before, so the variable went in between, as a deleted token's `404` counts as ended (06 Decision 10; ARCHITECTURE §6); `403` is the example of a refusal; the bulk `DELETE`'s body is not documented, so it is not used |
| Railway | one `variableDelete(input: VariableDeleteInput!)` per name the place holds, with the place's project, environment and service and the name; no `skipDeploys`; a failure named as 07's "A failed call is named without an error's message" | VENDOR-FACTS §3 names the mutation; its input fields are Infisical's observation, so task 2.4 records them from Railway's collection file first (L5) |

Each removal gets unit tests against the documented answers, through the seams 01 and 02 hand every store (the `gh`
fake, `ask`), with no value on any command line and none in a failure. The protocol and the built-in check of 01
(`test_every_built_in_offers_its_operations_under_their_new_names`) gain `remove_secrets` last, in task 2.5, once all
four stores offer it, so every commit passes the gate. 02's loader refuses a `python` store without a method of its
protocol, so a repository's own store must offer `remove_secrets` from then on (raising a `Failure` that it removes no
line is enough); ARCHITECTURE §5.4 says so (task 2.5).

Each removal is a requirement ADDED to its connector's capability, "A removal takes out the named lines the store
holds", with its own scenarios; the four requirements of 01, 05, 06 and 07 about pushing and scopes stay untouched,
since config.yaml asks one behaviour per requirement. A Deploybase `404` on the removal's path `/env/{envVarId}` is
named as 05's requirement "Deploybase's refusals are named and never retried" names it, the entry id as one Deploybase
no longer has, and stays a failure, as 05's rule fails the call; so only Scalingo counts a `404` as removed.

- *Rejected:* removal folded into MODIFIED copies of the push and scope requirements (round 2 of the critic). The
  archive replaces each with its copy, so an edit 05, 06 or 07 makes before 10 is archived would be reverted unseen,
  and the removal's scenarios would sit under titles about other behaviours.
- *Rejected:* a cleanup client per vendor under `tests/live/` (option (b) of the critic's Q1). It is a second path to
  each vendor beside the store, with its own rules for values and redirects to keep.
- *Rejected:* an optional operation, found with `getattr`. mypy strict cannot check it, and 02's loader would need an
  exception to its rule.
- *Rejected:* choosing the GitHub kind from the template. The store already lists both kinds, and the list is what
  holds the name.

### D8. The workflow (TESTING §3; the hardening of `ci.yml`, `cd.yml`, `tests/unit/test_ci_workflows.py`, `zizmor.yml`)

- `on: workflow_dispatch` with no inputs, so nothing a person types reaches a `run:` script.
- The job runs only `if: github.ref == 'refs/heads/main'`, and the environment `live` allows deployments from `main`
  only (🖐 7.9): a dispatch on a feature branch would otherwise run that branch's test code with the sandbox values.
- `permissions: contents: read` on the workflow and the job, nothing else; `environment: live`; `timeout-minutes: 90`.
- `concurrency: { group: live, cancel-in-progress: false }`: one run at a time, and no second run cuts a running
  teardown. A timeout or a manual cancel still can; the names of such a run carry its prefix (D11) and task 7.10 says
  how to remove them.
- `actions/checkout@v7` with `persist-credentials: false`, `actions/setup-python@v7`, and `astral-sh/setup-uv` at the
  hash and `# v10.3.3` comment every other workflow uses (`test_every_action_names_one_reference_across_the_workflows`),
  with `enable-cache: false`: the job that holds the sandbox values restores nothing another run wrote.
- `uv sync --frozen --group dev`; then the step that puts `neon` and `gcloud` on `PATH` as task 5.1 records it (L3),
  pinned to one version and holding no value; then one step `Run the live suite` whose `env` holds every
  `secrets.LIVE_*` and `vars.LIVE_*` and runs `uv run pytest tests/live -m live` with the report options of D18 and
  `--junitxml="${RUNNER_TEMP}/live.xml"`; no value is interpolated into the script.
- `Fail on a skipped test`, `if: ${{ !cancelled() }}`: `python3 scripts/ci/assert_no_skips.py "${RUNNER_TEMP}/live.xml"`.
  The report is not uploaded. Task 1.6 adds this step with the script it runs, so no commit names a missing script.
- No `zizmor.yml` entry: `workflow_dispatch` is no dangerous trigger, and every finding is fixed in the file.

`test_only_the_reviews_name_an_environment` becomes "only the reviews and the live suite name an environment", with
`live.yml: live` added to its expected mapping.

### D9. The GitHub store reaches the sandbox repository with a token of its own (VENDOR-FACTS §7)

01's GitHub store has no repository field: its `GitHubCli` asks `gh repo view --json nameWithOwner` once and names that
repository with `--repo` (01, `connectors/github-store`). gh's environment manual states that `GH_REPO` names the
repository `[HOST/]OWNER/REPO` "for commands that otherwise operate on a local repository" and that `GH_TOKEN` "takes
precedence over previously stored credentials" (https://cli.github.com/manual/gh_help_environment, read for this plan;
task 1.1 records both in VENDOR-FACTS §7). The GitHub store test sets `GH_REPO` to
`LIVE_GITHUB_OWNER/LIVE_GITHUB_REPOSITORY` and `GH_TOKEN` to `LIVE_GITHUB_TOKEN`, a fine-grained token limited to the
sandbox repository, for that test alone (D4); the real process maker of D5 passes the process environment to `gh`. The
owner's own `gh` login is never used, so the test cannot reach another repository. Should `gh repo view` not honour
`GH_REPO`, task 3.1 makes the throwaway checkout a git repository whose `origin` is the sandbox repository instead and
records which one gh follows. The token's permissions are L1, recorded by task 1.1 before 🖐 7.1.

### D10. A skip fails the workflow through a script, not a hook (post-dualezustellung-sdk, change 10)

`scripts/ci/assert_no_skips.py` sums `tests`, `skipped`, `errors` and `failures` over the report's `<testsuite>`
elements, prints the counts and each skipped `<classname>::<name>: <reason>`, and exits 1 on a skip, on zero tests and
on a missing or unreadable file. It is post-dualezustellung-sdk's script without `--allow-unconfigured`, standard
library only, with its unit tests. A skip reason names a sandbox and names, never a value (D4).

- *Rejected:* a `conftest.py` hook that turns a skip into a failure under an environment flag. The rule would sit where
  a later edit drops it unseen; the script is pinned by its tests and visible in the workflow.

### D11. Unique names per run and attempt (TESTING §3; ARCHITECTURE §6, `list_credentials` under the table's bases)

A run's id is `<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>` in the workflow, so a re-run of a failed run never shares a base
with its first attempt, else 8 hexadecimal characters made once a session; it is at most 24 characters (an int64 of at
most 19 digits, `-`, an attempt of at most 4). Each test has a slug, fixed in one table of `tests/live/values.py`: at
most 8 lower-case letters, none the start of another (`gh`, `deploy`, `scapp`, `rail`, `orkey`, `scatok`, `neonkey`,
`neonpair`, `neonrole`, `logfire`, `gemini`). Each key's base is `keyrotator-live-<run>-<slug>`, each store variable
`KEYROTATOR_LIVE_<RUN>_<SLUG>` and each Neon role `keyrotator_live_<run>_<slug>` (`-` written `_`, upper case in a
variable). The longest is 16 + 24 + 1 + 8 = 49 characters: a key the key tool names `<base>-<YYYYMMDD>`, or
`<base>-<YYYYMMDD>-<n>` for a second of a day (`next_name`), stays within 60, a variable within Scalingo's 64
characters (06's design, VENDOR-FACTS §4), a role within PostgreSQL's 63 bytes (task 1.1 records it in VENDOR-FACTS §8).
`values.py` refuses a name above 63 characters before any call. A teardown matches a name equal to its base or
continuing it after `-` or `_`, so the teardown of one run or attempt never matches a name of another, and a leftover
of a crashed run is recognisable by its prefix.

### D12. The OpenRouter sandbox: a standing guardrail of 1 USD, read back before any key (VENDOR-FACTS §6)

The test's table names a guardrail `keyrotator-live` with `monthly_usd = 1` and one model (`z-ai/glm-5.3`, a model this
repository's review already uses), in 02's guardrail fields. The test runs `keyrotator guardrails` answered `yes`, then
again answered `no` (D6), and `capped` reads the line `OpenRouter holds:` under `keyrotator-live`: it fails the test
before any key is issued unless it reads a budget of at most 1 USD `monthly` and names models (not "no budget", not
"every model"). The guardrail is the sandbox's standing part: the first run creates it, later runs set it to the same
values, no teardown removes it, and no probe edits it (D15). `check` calls `GET /key` and `GET /models/user` with the
issued key, which call no model; it already fails a key whose budget is not the guardrail's (01's "A key is proven by its
own budget"). Once 09 is on `main`, `check` also reads the key's row in its guardrail's key-assignment list, and its
passing case is `managed_by` `legacy` (09), so the recorded run of 7.10 covers 09.

### D13. The Scalingo token and the Railway token (ARCHITECTURE D4, §12 OQ-7 and OQ-4; 06's Q2; MAX-17)

- Scalingo token. The owner answered OQ-7 for 06: option (c), a service account without 2FA owns the deploying tokens
  and its token is rotated by the `scalingo-token` provider, with (b) by hand for an account with 2FA (06 Decision 11).
  The Scalingo sandbox is such a service account, holding the sandbox app alone (🖐 7.5), so the token test runs in the
  workflow. Its `rotate` sends `POST https://auth.scalingo.com/v1/tokens` with the bearer the connection exchanged,
  which answers 06's Q2. Its `never` names an application no account holds (`keyrotator-live-none-<run>`), which
  answers `404`, so the check of `never` runs without a second account.
- Railway token. 07 builds no token provider; it is MAX-17 ("Railway token provider", blocked by MAX-12), planned once
  OQ-4 is answered (07 Decision 10). The `tokens` part of the Railway probe (D19) answers OQ-4 on the sandbox, and task
  7.13 hands the answer to MAX-17 through VENDOR-FACTS §3 and ARCHITECTURE §12. A live test of that provider is
  MAX-17's to plan; this change writes none.

### D14. The extras' sandboxes run their commands apart from the owner's login (08; the owner's answer to the critic's Q3)

08's providers reach their vendors through the `neon` and `gcloud` commands (the table's process maker) and through
HTTPS:

| Test | Key | Credential, and how it reaches the provider |
|---|---|---|
| Neon project key | `neon-project-key` of `LIVE_NEON_PROJECT`, `never` = `LIVE_NEON_OTHER_PROJECT` | `NEON_API_KEY` set to `LIVE_NEON_API_KEY`, a key of a Neon organisation that holds the two sandbox projects alone; `neon` run with a configuration directory under `tmp_path` |
| Neon storage pair | `neon-storage-key` of the sandbox project's branch, its endpoint and region | as above; Object Storage enabled on the project (🖐 7.6) |
| Neon role password | `neon-role-password` of a role made for the run (`keyrotator_live_<run>_neonrole`, D11), its URL in the value file | as above; the role is made with `neon roles create` before round one and dropped with `neon roles delete` in the teardown (L4), so `.env.live` holds no password that a reset would leave stale |
| Logfire key | `logfire` of the sandbox project, `grants = ["send"]` | the `logfire` connection, answered by D5's keychain with `LIVE_LOGFIRE_MANAGEMENT_KEY` |
| Gemini key | `gemini` of `LIVE_GEMINI_PROJECT` | `gcloud` run with `CLOUDSDK_CONFIG` under `tmp_path`, the service account `LIVE_GEMINI_SERVICE_ACCOUNT_KEY` activated there from a file of mode 600 under `tmp_path` (`gcloud auth activate-service-account --key-file`, https://docs.cloud.google.com/sdk/gcloud/reference/auth/activate-service-account) |

Neon's CLI reference states that `NEON_API_KEY` "authenticates non-interactively", comes before the stored
`credentials.json`, and that `--config-dir` moves that file (https://neon.com/docs/reference/neon-cli, read for this
plan); Google's page above states the key file as a path and says nothing of `CLOUDSDK_CONFIG`. Task 5.1 records each
fact in VENDOR-FACTS §8 and §10, with how the runner gets each command (L2, L3); a test whose fact stays unstated is
**Blocked** on it. On the Mac the owner's own `neon` and `gcloud` logins are therefore never read, and no command of
an extra can reach anything but its sandbox. Where 08's own 🖐 sandbox projects (its tasks 1.2, 5.2, 8.2) exist, the
owner reuses them.

- *Rejected:* the extras by `make test-live` alone, outside the workflow. 12 enables `v0.1.0` only after a green run of
  the `live` workflow against every sandbox (`delivery/releases`), and 08 plans on this suite running the storage pair
  before a release.
- *Rejected:* Workload Identity Federation for `gcloud`. It needs `id-token: write` on the job and a pool per repository
  for one sandbox; the service-account key reaches the sandbox project alone (D16).
- *Rejected:* a standing role whose password lives in `.env.live`. The first reset makes the stored password stale, and
  the next run's `rotate` signs in on every line before anything ends (08 Decision 6), so it would fail.

### D15. The guardrail-policies probe runs on a throwaway guardrail (ARCHITECTURE §12 OQ-3, §6; 09 OQ-3b, OQ-3c; the owner's answer to the critic's Q4)

Editing a policy in OpenRouter's dashboard makes a copy that never flows back (VENDOR-FACTS §6), so an edit of the
suite's standing guardrail would fail `check` for every later run once 09 is merged. The probe therefore never touches
`keyrotator-live`: `tests/live/probe_openrouter_policies.py` is one process the owner runs from a terminal (🖐 7.12),
never collected by pytest. It writes a throwaway checkout of its own with the guardrail `keyrotator-live-probe-<run>`
(1 USD a month, one model) and a key of the base `keyrotator-live-probe-<run>`, and:

1. runs `guardrails` and `rotate --force` (the owner types `yes`), and prints the key's row of
   `GET /guardrails/{id}/assignments/keys` (found by `key_hash`; `managed_by`, `legacy_policy_types`, field names) and
   `GET /key`'s budgets (`guardrail_id`, `limit_usd`, `reset_interval`);
2. waits until the owner has edited that guardrail's budget policy in the dashboard and pressed Enter, then prints the
   same again (OQ-3b: whether `GET /key` names the copy's budget), runs `rotate --force` for a second key and prints its
   row (OQ-3c: whether a key made under a copied guardrail gets `policies` at once); where 09 is on `main`, it also runs
   `check` and prints its exit code and whether its line names the policies;
3. waits until the owner has unassigned the copy from the probe's keys in the dashboard, prints both rows again, then
   waits until the owner has deleted the copy and prints them once more (OQ-3c: whether the type returns under its
   guardrail, and by which of the two);
4. in a `finally`, revokes every key of its base, deletes its guardrail with `DELETE /guardrails/{id}`, lists both and
   prints that nothing of the run is left, or the id and name of each key or guardrail it could not end; then lists
   the sandbox workspace's budget policies with `GET /guardrails/policies/budget` (`workspace_id`) and prints the id
   and name of each, since a migrated policy cannot be deleted directly (VENDOR-FACTS §6), so a copy the owner could
   not delete is seen.

Its own calls are `GET /guardrails`, `GET /guardrails/{id}/assignments/keys`, `GET /key`, `GET /keys`,
`DELETE /guardrails/{id}` and, last, the one read `GET /guardrails/policies/budget` (VENDOR-FACTS §6), through
`keyrotator.safety.ask`; nothing is written to the policies API. It prints status lines, field names, ids, names and
those fields alone, never a key. After it, `make test-live -k openrouter` must still pass
(7.12), which proves the standing guardrail untouched. It needs no part of 09 to run: it reads the vendor's rows itself.

### D16. Each sandbox credential reaches its sandbox alone, and each sandbox runs something (VENDOR-FACTS §3–§10)

| Sandbox | Credential | Why it reaches nothing else |
|---|---|---|
| GitHub `maxhoheiser/keyrotator-sandbox` | fine-grained token for that repository | its repository selection (L1) |
| OpenRouter | management key scoped to the sandbox workspace, read/write | "scoped to the organization or to one workspace" (§6) |
| Deploybase | API key of a team that holds only the sandbox project | a key acts with Member permissions in its team (§5) |
| Scalingo | API token of a service account that holds only the sandbox app | tokens have no documented scopes (§4), so the account is the bound |
| Railway | a project token of the sandbox environment | "one environment of one project" (§3) |
| Neon | API key of an organisation holding only the two sandbox projects | the organisation is the bound (task 5.1 records a key's reach) |
| Logfire | API key of an organisation holding only the sandbox project | the organisation is the bound (08's scopes) |
| Google | service-account key with the API keys role on the sandbox project alone | the project's IAM is the bound |

The Railway token is a project token because 07's Q6 asks whether one may call `variables`, `variableCollectionUpsert`,
`serviceInstanceRedeploy` and `deployments`: the store test with it answers that. Where Railway refuses one of those
calls, the owner makes a workspace token of a workspace holding the sandbox alone instead (🖐 7.4), and 7.13 records
the refusal.

The sandbox repository holds a minimal app that every platform builds and runs as one process: `serve.py`, a standard
library HTTP server on `$PORT` that answers `/` with one line and `/live.json` with the name and the SHA-256 (hex) of
the value of each environment variable whose name starts with `KEYROTATOR_LIVE_`, never a value; `Procfile` with
`web: python3 serve.py`; an empty `requirements.txt`; `.python-version` (`3.13`); `index.html` (one line). Deploybase
builds and serves `index.html` from the default branch; the Scalingo app runs the `web` process in one container of the
smallest size, deployed by `git push` to the app's Scalingo remote and linked to no repository, so every push of the
Scalingo test asks the review apps of an application without a repository link (06's Q1); the Railway service runs
`python3 serve.py` (its start command where Railway does not read the `Procfile`) with one replica and a public domain.
Each therefore has a container or a deployment to restart. The Scalingo app stays unlinked whatever 06's Q1 answers:
an answer other than a `200` with a list is a finding against 06, and 3.3's run waits for 06's fix (the owner's answer
to the critic's round-2 Q1). The repository has no workflow, so the GitHub store's
running-jobs check finds no run. Where a platform rejects a file, the owner changes the repository and keeps one
process (🖐 7.1); TESTING §3 describes its contents.

### D17. This repository's table follows the template and the workflow in the same commit (ARCHITECTURE §8; change 11)

11 is on `main` before this change (Linear: MAX-14 blocks MAX-15), so `make lint` runs `keyrotator lint` and CI requires
`Key Table`. Lint requires every template to be a place's, every environment a job names to be a place's GitHub store,
every `# secret` line of that place's template to be a target's variable, ident or need, and every line of the template
to be read by a job of that environment (02, `core/lint`). So:

- Task 1.3 adds, in one commit, `env.example.live` holding no name yet, the place `live` (`.env.live` → GitHub
  environment `live`; template `env.example.live` by §5.3's default; no `github-` prefix, so lint asks for no
  `github-env-live` target) and `live.yml`, whose suite step reads nothing yet. 11's requirement "The table has the two
  GitHub places" becomes "The table has the three GitHub places" (RENAMED and MODIFIED `delivery/own-keys`), and
  `test_the_places_are_the_two_github_stores` becomes `test_the_places_are_the_three_github_stores`. 11's "The
  repository passes its own lint" is not touched: the place keeps it true, and its test (11's task 2.2) stays as it is.
- Each task that adds a sandbox adds, in its own commit, its names to the template, a `by-hand` key with a try for each
  of its `# secret` lines, and its `secrets.`/`vars.` lines to the suite step's `env`, so lint stays green at every
  commit.

The tries, each one read-only call with the key:

| Secret | Try |
|---|---|
| `LIVE_GITHUB_TOKEN` | `http`: `GET https://api.github.com/repos/{owner}/{repository}` with `bearer`, the two needs from `LIVE_GITHUB_OWNER` and `LIVE_GITHUB_REPOSITORY` (task 1.1 records the call) |
| `LIVE_OPENROUTER_MANAGEMENT_KEY` | `http`: `GET https://openrouter.ai/api/v1/keys` with `bearer` (01's list call; VENDOR-FACTS §6); the `openrouter` try refuses a management key |
| `LIVE_DEPLOYBASE_API_KEY` | `http`: `GET https://api.deploybase.eu/api/v1/projects/{project}/env` with `bearer`, the need from `LIVE_DEPLOYBASE_PROJECT` (05's fixture) |
| `LIVE_SCALINGO_TOKEN` | 06's `scalingo` try (the exchange alone) |
| `LIVE_RAILWAY_TOKEN` | 07's `railway` try, with the sandbox's project and environment and `token_type = "project"` (ids, which reach nothing without a token) |
| `LIVE_NEON_API_KEY` | 08's `neon` try, the project from `LIVE_NEON_PROJECT` |
| `LIVE_LOGFIRE_MANAGEMENT_KEY` | `http`: `GET https://api-eu.pydantic.dev/api/v1/api-keys/` with `bearer` (08's list call) |
| `LIVE_GEMINI_SERVICE_ACCOUNT_KEY` | `python` try `tests/live/tries.py:gemini_service_account`: activates the key in a throwaway `gcloud` configuration and lists the project's API keys with 08's Gemini provider (ARCHITECTURE §5.4) |

### D18. No value in any output or report (AGENTS.md; TESTING §1)

The repository is public, so a `live` run's log is public. GitHub masks the environment's secrets but not the keys a run
issues. So:

- `no_value_in(output, values)` runs over each command's captured output right after the command, before any other
  check reads that output. On a find it calls `pytest.fail("<names> found in the output of <command>", pytrace=False)`,
  naming the variables and never the value; it is never wrapped in `assert`, whose rewriting would print its arguments.
- Its values: `command` reads the throwaway value file again after each command, since a rotation has just written a
  new key into it, and hands `no_value_in` the sandbox values and every value the file holds at that point, so a key
  the run issued is checked from the command that made it on.
- Its parts: for each value it also checks a URL's password (`urllib.parse.urlsplit`, the Neon role's URL), a JSON
  object's `private_key` (the Google service-account key), and each line of 16 characters or more of a multi-line
  value or part, so a printed line of a PEM block is found too.
- A live test asserts only on exit codes, names, counts, digests and lines already passed by `no_value_in`, so
  pytest's assertion rewriting never shows a value.
- `make test-live` and the workflow run pytest with `--tb=line --show-capture=no -p no:cacheprovider --no-cov` and
  `-o junit_logging=no`: no traceback with locals, no captured output, no cache file, nothing of the output in the
  JUnit report.
- The sandbox app's `/live.json` holds SHA-256 digests of throwaway made-here keys alone, which exist only while their
  test runs (D16, D20).
- A probe's printing function takes the vendor's answer and prints the fields D15 and D19 name; a unit test feeds it a
  generated answer and finds no generated value in what it printed.

### D19. The Railway probe: OQ-4 for MAX-17, and 07's Q5 and Q6 (ARCHITECTURE §12 OQ-4, §6)

`tests/live/probe_railway.py`, run as `uv run python -m tests.live.probe_railway <part>` by the owner (🖐 7.11), never
collected by pytest, takes the `railway` sandbox's values and D5's seams, and has three parts:

- `tokens` (OQ-4): reads the inputs of `projectTokenCreate` and `apiTokenCreate` by introspection (VENDOR-FACTS §3:
  "Introspection is supported"), then tries to create and at once delete a token named with the run's prefix through
  each mutation, with the sandbox token, and prints the token type it asked with, status lines, error counts and codes,
  and field names. A token whose delete is refused or fails is printed by its id and name with the status, never the
  token, so the owner deletes it in the dashboard.
- `deployments` (07's Q6): sends 07's `deployments` query of the sandbox service with `first` of 1, 100, 101, 500 and
  1000, and prints for each the status, the error count and code, the number of nodes, and whether `createdAt` falls
  from the first node to the last.
- `sealed` (07's Q5): through the store of a throwaway table, sets `KEYROTATOR_LIVE_<RUN>_SEALED` to a generated value,
  waits until the owner has sealed it in the dashboard and pressed Enter, sets it to a second generated value, and
  prints which of four it saw: refused (07's failure line), still sealed (`holds` names it sealed), unsealed with the
  value sent, unsealed with another value; then, in a `finally`, removes it with `remove_secrets` and prints whether
  the store still lists it.

Its own calls are introspection, the token mutations and the `deployments` query on
`https://backboard.railway.com/graphql/v2` (VENDOR-FACTS §3, 07's §3 entries), through `keyrotator.safety.ask`; the
`sealed` part calls the store alone. The third part of Q6, the calls a project token may make, is the Railway store
test itself (D16).

### D20. The redeployed Railway service runs on the second key (ARCHITECTURE §7 `prune`, §6 `holders`; 07's Q4)

07's `prune` rests on the redeploy reading the variables upserted with `skipDeploys: true` (07's Q4, Risks): its
`holders` waits only until the earlier deployment ends. So after round two's `settle`, the Railway store test reads
`https://<LIVE_RAILWAY_DOMAIN>/live.json` through `keyrotator.safety.ask` and requires the digest under its variable to be
the SHA-256 of key B, which it computes from the value file. The digest of key A, none, or an unreadable page fails the
test naming the variable and which it saw, never a value or a digest; 7.13 writes a "no" into ARCHITECTURE §12 as a
finding against 07. The page is the sandbox app's own (D16), no vendor's API.

- *Rejected:* `variablesForServiceDeployment` (VENDOR-FACTS §3). It renders the variables a new deployment would get,
  not those the running one read.

### D21. The blocks copied from 01 and 11 are copied again at apply time (the owner's rule, 2026-12-19; 02 Decision 18)

Two blocks of this change copy a sibling's requirement whole: core/model "The operations of a provider and a store"
(01's, MODIFIED to add `remove_secrets`) and delivery/own-keys "The table has the two GitHub places" (11's, RENAMED and
MODIFIED to three places). The archive replaces each with its copy, and 01 and 11 may still change before 10 is
archived. So task 0.1, before any code, holds each block against the sibling's merged text
(`openspec/specs/<capability>/spec.md` where it is archived, else `openspec/changes/<id>/specs/` on `main`) and carries
any difference in, keeping only this change's edit; it also checks that no merged requirement of 05, 06 or 07 is
already titled "A removal takes out the named lines the store holds". Both blocks were copied from the text on disk
on 2026-12-19. A difference changes the plan, so `make specs` names the stale review record and the critic reviews
the plan again before task 1.1. The task is numbered 0.1 so that the numbers 05, 07 and 11 cite (1.3, 3.4, 6.1, 7.11,
7.13) stay.

- *Rejected:* copying once when the plan is written: 01 and 11 changed after 10 was first planned.

### D22. Four pull requests (AGENTS.md "Branch & Git Workflow")

Each pull request gets one review and opens with `Part of MAX-15`, the last with `Closes MAX-15`:

| PR | Tasks | Why apart |
|---|---|---|
| A | 0.1, sections 1 and 2 | the harness, the workflow and the removals, all unit-tested, no sandbox needed |
| B | sections 3, 4 and 6 | the stores', providers' and probes' modules; every teardown calls `remove_secrets` through the protocol, so B needs 2.5 |
| C | section 5 | the extras, whose tasks wait on 5.1's facts (L2–L4) |
| D | 7.13 and section 8 | the records of the 🖐 runs and the documents that name them |

A **Blocked** 2.4 moves 2.4 and 2.5 to the head of B: 2.5 adds the operation to the protocol only once all four stores
offer it. A **Blocked** task of section 5 stays out of C and lands in its own pull request once its question is
answered; D waits for every module, since 7.10 runs them all.

- *Rejected:* one pull request: section 5 can wait on vendor facts for long, and a review of every module at once
  costs several reviews' budget.

### Questions handed to the live suite

Each question a sibling plan hands to this suite, and its fate:

| Question | From | Fate |
|---|---|---|
| Q2: does a default-branch build queued through `POST /api/v1/deployments` go live without a promote? | 05 | Answered by the owner on the sandbox before the first run, with a build queued through the API (🖐 7.3), and shown again by 3.2's passing `settle`; recorded by 7.13; a "needs promote" is a finding against 05 in ARCHITECTURE §12 (D2) |
| Q3: does a `PATCH` of the value move `updated_at`, and its form? | 05 | Covered by 3.2: round two changes the line round one added, 05's push lists again and fails where `updated_at` did not move, and `verify` reads it |
| Q1: what `GET /v1/apps/{app}/scm_repo_link/review_apps` answers for an app without a repository link | 06 | Covered by 3.3: the sandbox app has no repository link (D16), so every push asks it. An answer other than a `200` with a `review_apps` list fails 3.3 (06 Decision 8) and is a finding against 06, which 7.13 writes into ARCHITECTURE §12 as for 05's Q2 and 07's Q4; the sandbox stays unlinked, and 3.3's run waits for 06's fix (the owner's answer to the critic's round-2 Q1) |
| Q2: does `POST https://auth.scalingo.com/v1/tokens` take the exchanged bearer? | 06 | Covered by 4.2: each `rotate` issues a token with it |
| OQ-7 | 06 | Answered for 06, option (c) with (b); shapes the Scalingo sandbox (D13) |
| OQ-4 | 07 | Probed by 6.1's `tokens` (🖐 7.11), recorded by 7.13, handed to MAX-17 (D13) |
| Q4: does the redeploy read the variables upserted with `skipDeploys: true`? | 07 | Covered by 3.4's check of `/live.json` (D20) |
| Q5: what does an upsert do to a sealed variable? | 07 | Probed by 6.1's `sealed` (🖐 7.11), recorded by 7.13 |
| Q6: the order of `deployments`, its largest `first`, whether a replaced deployment turns REMOVED, the calls a project token may make | 07 | The order and the largest `first`: 6.1's `deployments` (🖐 7.11). A replaced deployment turning REMOVED: shown by 3.4's `settle`, which passes only once `holders` names nothing and the answer holds a REMOVED deployment; a failure at the bound that names a holder from before where the new deployment is SUCCESS (its status as Railway's dashboard shows it, told in 🖐 7.10), or at once on 07's sentence of no REMOVED deployment (D2), means "no", which 7.13 writes into ARCHITECTURE §12 as a finding against 07; a failure at the bound where the new deployment failed or was not live within 15 minutes answers nothing, and the run is repeated. The project token's calls: 3.4 run with a project token (D16). Recorded by 7.13 |
| A fact no page shows, recorded from a sandbox and probed by the suite | 08 | Covered by 5.3–5.7: every provider of 08 through two rounds; a shape a run proved is noted beside its UNVERIFIED mark by 7.13 |
| The storage pair "runs before a release" | 08 | Covered by 5.4 |
| OQ-3b, OQ-3c | 09 | Probed by 6.2 on a throwaway guardrail (🖐 7.12, D15), recorded by 7.13 |
| `v0.1.0` follows a green live run against every sandbox | 12 | Covered by 7.10's dispatch, every module green with no skip, recorded in TESTING §3 by 7.13 |

### Vendor calls

The suite makes the calls of the stores and providers as 01 and 05–08 built them, the removals of D7, the digest page of
D20 and the probes' calls; nothing else:

| Test or tool | Calls | VENDOR-FACTS |
|---|---|---|
| GitHub store | `gh repo view --json nameWithOwner`, `gh secret set NAME --env E --repo R` (stdin), `gh secret list`, `gh variable list`, `gh secret delete NAME --env E --repo R` (D7), `gh run list` for the running-jobs check | §7 |
| OpenRouter key | `POST /api/v1/keys`, `GET /api/v1/keys`, `GET /api/v1/key`, `GET /api/v1/models/user`, `DELETE /api/v1/keys/{hash}`, `GET`/`POST`/`PATCH /api/v1/guardrails`, `POST /api/v1/guardrails/{id}/assignments/keys`; with 09, `GET /api/v1/guardrails/{id}/assignments/keys` | §6 |
| Deploybase store | `GET`/`POST /api/v1/projects/{id}/env`, `PATCH`/`DELETE /api/v1/projects/{id}/env/{envVarId}`, `GET /api/v1/projects/{id}/env/drift`, `GET /api/v1/projects/{id}` and `POST /api/v1/deployments` (05's `restart`) | §5 |
| Scalingo store | `POST https://auth.scalingo.com/v1/tokens/exchange`, `GET`/`PUT /v1/apps/{app}/variables`, `DELETE /v1/apps/{app}/variables/{id}`, `GET /v1/apps/{app}/ps`, `GET /v1/apps/{app}/scm_repo_link/review_apps`, `POST /v1/apps/{app}/restart`, the operation of its `Location` | §4 |
| Scalingo token | `POST`/`GET /tokens`, `DELETE /tokens/{id}` on `https://auth.scalingo.com/v1`; `GET /v1/apps/{app}` | §4 |
| Railway store | `variables`, `variableCollectionUpsert`, `variableDelete` (D7), `serviceInstanceRedeploy`, `deployments`, on `https://backboard.railway.com/graphql/v2`; the sandbox app's `/live.json` (D20, no vendor) | §3 |
| Neon (5.3–5.5) | 08's `neon api-keys`, `neon projects get`, `neon credentials`, `neon roles reset-password`, `neon psql`; the console API's project read; a Postgres sign-in; S3 `ListBuckets`; and `neon roles create`/`delete` for the run's role (L4) | §8 |
| Logfire (5.6) | 08's `POST`/`GET`/`DELETE /api/v1/api-keys/`, `GET /v1/info` | §9 |
| Gemini (5.7) | 08's `gcloud services api-keys create/get-key-string/list/delete`; `GET https://generativelanguage.googleapis.com/v1beta/models?pageSize=1`; `gcloud auth activate-service-account --key-file` | §10 |
| Railway probe (6.1) | introspection of `ProjectTokenCreateInput` and `ApiTokenCreateInput`; `projectTokenCreate`/`projectTokenDelete`, `apiTokenCreate`/`apiTokenDelete`, each token deleted at once; `deployments` with several `first`; the store's calls for `sealed` | §3 "Tokens via the API" (UNVERIFIED inputs, read by introspection first) and 07's entries |
| Policies probe (6.2) | D15's calls, `GET /guardrails/policies/budget` last, beside `guardrails`, `rotate`, `check`, `prune` | §6 |

### Libraries

- pytest: module marker `pytestmark = pytest.mark.live`, `markers` and `addopts` in `[tool.pytest.ini_options]` (the
  configuration's `addopts` come first on the command line and "the last one wins", so `-m live` overrides the default
  `-m "not live"`), `--junitxml`, `junit_logging`, `--tb`, `--show-capture`, `capfd`, `pytest.skip`,
  `pytest.fail(pytrace=False)`, the `pytester` plugin enabled with `-p pytester` and its `runpytest` and
  `assert_outcomes`. Verified with context7 (`/websites/pytest_en_stable`: example/simple.html "How to change command
  line options defaults", how-to/writing_plugins.html "Testing plugins", reference.html `RunResult.assert_outcomes`,
  how-to/mark.html).
- The JUnit format the script reads: the ported script and its tests (post-dualezustellung-sdk
  `scripts/ci/assert_no_skips.py`, `tests/unit/test_assert_no_skips.py`).
- PyYAML for the workflow pins: already in the dev group and used by `test_ci_workflows.py`.
- `hashlib.sha256` and `http.server` of the standard library, for the digests and the sandbox app;
  `urllib.parse.urlsplit` and `json` for the secret parts of D18; `subprocess` with `sys.executable -m pytest` for the
  collection checks of tasks 1.2, 3.1 and 6.1.
- No keyring call: the suite's keychain implements 01's `Keychain` protocol (D5).

## Risks / Trade-offs

- [A teardown that fails, a timeout or a cancel leaves a name behind] → the restricted comparison fails the test naming
  it; names carry the run's prefix (D11); task 7.10 says how to remove them by prefix.
- [Sandboxes cost money and time] → runs by hand only; smallest sizes; free tiers where they exist; no model call;
  the standing cost is recorded per sandbox (7.13).
- [Sandbox credentials in a GitHub environment] → each reaches its sandbox alone (D16); the environment deploys from
  `main` only and the job refuses other refs (D8); values live in one step's `env`.
- [A vendor rate limit stops a run (Scalingo 60/min, Railway per plan, Deploybase 300/min per team, OpenRouter
  UNVERIFIED)] → one key and one place per test, one run at a time, `settle` polls twice a minute; a 429 fails the test
  with the store's message, and the run is repeated by hand.
- [Railway's `variableDelete` may redeploy the sandbox service] → whether it takes `skipDeploys` is UNVERIFIED
  (VENDOR-FACTS §3), so the removal sends none; a teardown may start one redeploy of the sandbox, harmless there.
- [07's Q4 answers no] → 3.4 fails by design, and the finding goes to 07; `prune` would otherwise end a key the running
  service still holds.
- [A repository's own `python` store lacks `remove_secrets`] → 02's loader names its `ref`; nothing is released yet, and
  ARCHITECTURE §5.4 says what to add (D7).
- [Neon's Object Storage credentials are a private beta (08)] → the storage test is the first to show a change; it fails
  with the CLI's line, and the owner decides whether 08's type stays.
- [06's Q1 answered otherwise] → 3.3 fails by design and 06 fixes its `copies`; the sandbox stays unlinked, so the
  fix is proven on the same unlinked app (D16).
- [The suite depends on 01/02/05–08 names not yet merged (the stand-in, `Seams`' fields, the stores' and connections'
  fields, 05's and 07's holder sentences)] → the tasks name the dependency; the implementer reads the merged code, and a
  missing form is reported as **Blocked** naming the sibling.

## Migration Plan

Nothing to migrate: the suite is new, and `remove_secrets` is a new operation no step calls. Rollback is reverting the
change's pull requests; the sandboxes stay with the owner. The first green runs (7.10) are recorded in TESTING §3 with
their date, so 12 can name them. The MODIFIED and RENAMED requirements need 01's and 11's capabilities in
`openspec/specs/`, and the ADDED connector requirements belong beside 05's, 06's and 07's (an archive before them would
make each a spec of one requirement), so this change is archived after 01, 05, 06, 07 and 11.

## Open Questions

- **OQ-3** (ARCHITECTURE §12): 09 decides it; 09's OQ-3b and OQ-3c are probed by task 6.2 (D15).
- **OQ-4**: probed by task 6.1, recorded by 7.13, handed to MAX-17 (D13).
- **OQ-7**: answered for 06; D13 says what it means here.
- New, raised by this change; task 8.2 adds them to ARCHITECTURE §12 under the next free numbers:
  - **L1** Which fine-grained token permissions do `gh secret set --env`, `gh secret delete --env`, `gh secret list`,
    `gh variable list`, `gh run list` and `GET /repos/{owner}/{repo}` need on one repository? Not in VENDOR-FACTS §7;
    task 1.1 records them from GitHub's documentation before 🖐 7.1.
  - **L2** How `neon` and `gcloud` take a sandbox credential and a configuration directory of the test's own, with
    nothing of the person's login read: `NEON_API_KEY` and `--config-dir` (stated by Neon's CLI reference),
    `CLOUDSDK_CONFIG` and `activate-service-account --key-file` (the second stated, the first not on that page). Task
    5.1 records them; 5.3–5.5 and 5.7 are **Blocked** on what stays unstated.
  - **L3** How the runner gets `neon` and `gcloud`: whether GitHub's `ubuntu-24.04` image lists them, else the pinned
    install each vendor documents. Task 5.1 records it; task 5.2 is **Blocked** on it.
  - **L4** `neon roles create` and `neon roles delete`: their flags and what `create` answers (the password, the
    connection URI). Task 5.1 records them from Neon's CLI reference; task 5.5 is **Blocked** on them.
  - **L5** The fields of Railway's `VariableDeleteInput`: VENDOR-FACTS §3 has them from Infisical's source only. Task 2.4
    records them from Railway's collection file, else stays **Blocked**.
