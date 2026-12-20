# Spec Delta

## Purpose

Neon's credentials as keys keyrotator issues: an API key of one project, an Object Storage key pair of one branch,
and the password of a database role, whose renewal resets it in place and pushes it in the same run. The two library
calls of the pair and the password come with the extra `[neon]`, loaded only where a step proves such a key.

## ADDED Requirements

### Requirement: A Neon type needs its extra only where a step proves it
Where a step proves a `neon-storage-key` or `neon-role-password` key without the `[neon]` extra, it SHALL fail that
key with one line naming the type, `keyrotator[neon]` and its install, before it makes, writes, records or revokes
anything. Loading the table, `lint`, `targets`, `envs`, `validate`, `list`, `verify`, `update`, `align`, and
every step of a `neon-project-key` or the `neon` try SHALL run without it.

#### Scenario: A role password without the extra
- **WHEN** a table names the `neon-role-password` key `db-x`, `psycopg` cannot be imported, and `rotate db-x --force` runs
- **THEN** it exits 1 with a line naming `neon-role-password` and `keyrotator[neon]`, nothing was asked, no command ran and no file or ledger changed

#### Scenario: A storage pair without the extra
- **WHEN** a table names the `neon-storage-key` key `storage-ci`, its branch lists no pair of the key, `boto3` cannot be imported, and `rotate storage-ci` runs
- **THEN** it exits 1 with a line naming `neon-storage-key` and `keyrotator[neon]`, no `neon credentials create` ran, and no file or ledger changed

#### Scenario: Lint, targets and list without the extra
- **WHEN** a table naming all three Neon types, in a tree whose templates, workflows and git rules lint accepts, is checked with `keyrotator lint`, listed with `keyrotator targets`, and `keyrotator list storage-ci` runs at a terminal, while neither `boto3` nor `psycopg` can be imported
- **THEN** lint prints `lint: done.` and exits 0, targets exits 0, list ran `neon credentials list` and exits 0, and no line names the extra

#### Scenario: A project key without the extra
- **WHEN** neither `boto3` nor `psycopg` can be imported and `rotate` makes a `neon-project-key`
- **THEN** the `neon api-keys create` command ran and the key is written into its line

### Requirement: A project key is issued, listed and revoked through the neon CLI
A `neon-project-key` SHALL be issued with `neon api-keys create --name <name> --project-id <project> -o json`, taking
the answer's `key`; listed with `neon api-keys list --org-id <org> -o json`, keeping the keys of its project, the
organisation read once a run from `neon projects get <project> -o json`; and revoked with
`neon api-keys revoke <id> --org-id <org>`.

#### Scenario: A new project key
- **WHEN** `rotate` makes a project key named `github-ci-20261206` for `project-1` and the CLI answers a generated key
- **THEN** exactly that `neon api-keys create` command ran, no command line held the key, and the key is written into its line

#### Scenario: The keys of the project
- **WHEN** the organisation lists one key of `project-1` and one of `project-2`
- **THEN** `list` shows the key of `project-1` alone, and `neon projects get project-1 -o json` ran once

#### Scenario: A project key is revoked by its id
- **WHEN** `prune` ends the project key with the id `key-1`
- **THEN** `neon api-keys revoke key-1 --org-id <org>` ran with the organisation of the project

### Requirement: A new Neon key the answer does not hold is named for revocation
Where Neon's answer to a new project key holds no `key`, or to a new storage pair no `s3_secret_access_key` or no
`token_id`, `rotate` SHALL fail telling the person to revoke the key at Neon by its name, and write nothing.

#### Scenario: A new project key the answer does not hold
- **WHEN** the CLI answers JSON without `key` for `github-ci-20261206`
- **THEN** `rotate` fails telling the person to revoke `github-ci-20261206` at Neon, and no file changed

#### Scenario: A new pair the answer does not hold
- **WHEN** the CLI answers JSON without `s3_secret_access_key` for `github-storybook-preview-20261206`
- **THEN** `rotate` fails telling the person to revoke `github-storybook-preview-20261206` at Neon, and no file changed

### Requirement: A project key is proven by the projects it reaches
`check` SHALL read `GET https://console.neon.tech/api/v2/projects/<project>` with the key as bearer, which SHALL answer
`200`, and the same for each project of `never`, which SHALL answer `404`. Another answer SHALL be named by project
and status, never with the key.

#### Scenario: A key of its own project alone
- **WHEN** `project-1` answers `200` and `project-2` of `never` answers `404`
- **THEN** `check` proves the key

#### Scenario: A key that reaches a project it must not
- **WHEN** `project-2` of `never` answers `200`
- **THEN** `check` fails naming both projects with their statuses and that `200` and `404` are right

### Requirement: A storage pair is issued for one branch with the table's grants
A `neon-storage-key` SHALL be issued with `neon credentials create --name <name> --scope storage:read`, plus
`--scope storage:write` where the table lets it write, then `-o json --project-id <project> --branch <branch>`, and
held as the secret `s3_secret_access_key` with the public half `token_id`.

#### Scenario: A pair that reads and writes its branch
- **WHEN** a pair that writes is made as `github-storybook-preview-20261206`
- **THEN** the command carries both scopes and the branch, and the held key is the answer's `s3_secret_access_key` with its `token_id`

#### Scenario: A pair of a holder that only reads
- **WHEN** a pair with `write = false` is made
- **THEN** the command carries `--scope storage:read` alone

### Requirement: Storage pairs are listed with what each may do
`list` SHALL read `neon credentials list -o json` of the branch, leave revoked pairs out unless deleted ones are asked
for, show each pair by its short id and never by its access key id, carry its scopes, and name a pair whose scopes are
not the table's.

#### Scenario: The credentials of the branch without the revoked ones
- **WHEN** the branch lists one live pair and one with `revoked_at`
- **THEN** `list` shows the live pair alone, and with deleted ones asked for, both

#### Scenario: A listing prints the short id
- **WHEN** a listed pair has `token_id` and `token_id_short`
- **THEN** the output holds the short id and not the `token_id`

#### Scenario: A pair that may do something else than the table says
- **WHEN** a listed pair of a key whose table says reading alone carries `storage:write`
- **THEN** `list` names that pair as allowed more than the table says

### Requirement: A storage pair is revoked by its id
`prune` SHALL end a pair with `neon credentials revoke <token_id> --project-id <project> --branch <branch>`.

#### Scenario: A pair is revoked by its id
- **WHEN** `prune` ends a pair whose `token_id` is generated
- **THEN** exactly that `neon credentials revoke` command ran

### Requirement: A storage pair is proven at its branch and refused elsewhere
`check` SHALL list the buckets at the branch's endpoint with the pair, then at each `foreign` endpoint, which SHALL
refuse it. A refusal at its own endpoint SHALL be named by its error code, with no other endpoint tried; a foreign one
that accepts it or does not answer SHALL be named. No message SHALL hold the pair.

#### Scenario: A pair is proven by listing the buckets of its branch
- **WHEN** the branch's endpoint lists its buckets for the pair and no foreign endpoint is named
- **THEN** `check` proves the pair, the listing was asked once, with the pair's id, its secret, the table's region and the branch's endpoint, and no `neon` command ran

#### Scenario: A pair another project refuses is proven
- **WHEN** the branch's endpoint lists its buckets and the foreign endpoint refuses with `InvalidAccessKeyId`
- **THEN** `check` proves the pair, and the foreign endpoint was asked with the pair's id

#### Scenario: A pair another project accepts is a problem
- **WHEN** the foreign endpoint lists its buckets for the pair
- **THEN** `check` names the object store of another project as listing its buckets for this pair

#### Scenario: A pair its own branch refuses is tried nowhere else
- **WHEN** the branch's endpoint refuses with `InvalidAccessKeyId`
- **THEN** `check` names `InvalidAccessKeyId` and no foreign endpoint is asked

#### Scenario: Another project that does not answer proves nothing
- **WHEN** the foreign endpoint does not answer
- **THEN** `check` names the object store of another project as not answering, without the pair's id or secret

#### Scenario: An object store that is not there
- **WHEN** the branch's endpoint does not answer
- **THEN** `check` names the object store as not answering, without the pair's id or secret

### Requirement: The object store is asked as the application asks it
The listing SHALL use an S3 client at the endpoint with path addressing, the table's region, one attempt, a connect
timeout of 10 seconds and a read timeout of 20, and the pair as its credentials. A listing nothing answers SHALL be
named by the library's error class alone.

#### Scenario: The client of a listing
- **WHEN** the client of a listing is made for a generated pair, `eu-central-1` and an endpoint
- **THEN** it names that region and endpoint, path addressing, one attempt and the two timeouts, and nothing was sent

#### Scenario: A listing at a closed port
- **WHEN** a listing is asked at a closed port of `127.0.0.1` with a generated pair
- **THEN** it answers that nothing answered, naming an error class, and holds neither the id nor the secret

### Requirement: A role password is reset only after a question
`rotate` of a `neon-role-password` key SHALL ask before every reset, whatever flag is given. The question SHALL name the
role, that a new password ends the one in use at once, the stores set and restarted next, and a line that does not sign
in now. A no SHALL reset nothing and ask Neon nothing.

#### Scenario: A no resets nothing
- **WHEN** `rotate --force` of a role password is answered no
- **THEN** no `neon` command ran, no file changed and no ledger was written

#### Scenario: Lines that do not sign in are named in the question
- **WHEN** a line of the key is refused by the database before the reset
- **THEN** the question names that refusal and says that a new password will not sign in either if the password is not why

### Requirement: A reset is Neon's and never on a command line
A reset SHALL run `neon roles reset-password <role> --project-id <project> --branch <branch> --no-wait -o json` and
take the answer's `password`. No password and no statement holding one SHALL be on a command line. An answer without a
password, or a reset command that fails, SHALL write nothing and say that the earlier password may be ended.

#### Scenario: A reset names the role and its branch and hands back Neon's password
- **WHEN** a reset of `role_x` on `br-1` of `project-1` answers a generated password
- **THEN** exactly that `neon roles reset-password` command ran and the provider holds the generated password

#### Scenario: No password on a command line
- **WHEN** a reset of a role with a password runs, and then the first password of a role that never had one
- **THEN** no recorded command line, of either reset or of the owner's `neon psql`, holds the earlier password, a new one or the throwaway

#### Scenario: A reset that answers no password
- **WHEN** the reset answers JSON without `password`
- **THEN** no file changes, the ledger records nothing, and `rotate` fails saying the earlier password may be ended and how to check it

#### Scenario: A reset command that fails
- **WHEN** the reset command fails with a message of its own
- **THEN** no file changes, the ledger records nothing, and `rotate` fails with that message and that the earlier password may be ended

### Requirement: A role that never had a password gets a throwaway first
Where Neon refuses the reset because the role never had a password and the key names `first`, keyrotator SHALL ask,
unless its question already said so, set a throwaway through `neon psql` as the `first` role on its database with the
statement on standard input and the tool's message withheld, and reset again. Without `first` it SHALL fail naming the
role and `first`, setting nothing.

#### Scenario: Rotate makes the first password of a role that never had one
- **WHEN** the role has no password, its line is unfilled, the key names `first`, and the question is answered yes
- **THEN** the owner's `neon psql` read one statement on its standard input, a second reset ran, and the line holds Neon's password

#### Scenario: An owner's psql that fails resets nothing
- **WHEN** the owner's `neon psql` fails
- **THEN** `rotate` fails without naming the statement, and no second reset ran

#### Scenario: A role without a password and no first
- **WHEN** Neon refuses the reset of `role_x` because it never had a password and the key names no `first`
- **THEN** `rotate` fails naming `role_x` and `first`, and no `neon psql` ran

### Requirement: A new password goes into every line, is proven, then pushed
After a reset the password SHALL be written into every line of the key, inside a URL replacing the password alone, then
proven by a sign-in on every line, tried every 10 seconds for up to 180 until the branch applied it, then set in the
key's stores and restarted in the same run. A line not proven SHALL stop the push and name `check` and `push`.

#### Scenario: A new password goes into every line, is proven and then set and restarted
- **WHEN** a reset of a key with a password line and a URL line is answered yes and the database takes the new password
- **THEN** both lines hold it, every other character of the URL unchanged, each signed in, and the store was set once and restarted once

#### Scenario: A new password the branch has not applied goes to no store
- **WHEN** the database refuses the new password for the whole wait
- **THEN** the lines hold the new password, the ledger knows it, no store is set, and the output names `check` and `push` of the key

#### Scenario: The branch is waited for three minutes
- **WHEN** after a reset the password line signs in with the new password and the URL line is refused for the whole wait
- **THEN** the wait paused 18 times for 10 seconds each, and each of the two lines signed in with the new password 19 times, once before the first pause and once after each

### Requirement: A pending role password is not reset again
Where the files hold a pending version of a `neon-role-password` key, `rotate` SHALL ask nothing, run no `neon`
command and sign in nowhere, with or without `--force`. Without it the step SHALL pass naming the version,
`push <key>` and `verify <key>`; with it the step SHALL fail naming `push <key>` and `verify <key>` as the way out,
and naming neither revoking it nor `check <key>`.

#### Scenario: A pending password, then forced
- **WHEN** the files hold a pending version of `db-x`, and `rotate db-x` runs, and then `rotate db-x --force`
- **THEN** nothing is asked, no `neon` command ran and no sign-in happened; the first exits 0 naming the pending version, `push db-x` and `verify db-x`, and the second exits 1 naming `push db-x` and `verify db-x`, and names neither revoking it nor `check db-x`

### Requirement: The ledger is the list of role passwords
A `neon-role-password` SHALL list nothing. A revoke SHALL run nothing and count the password as ended, since the one
that replaced it ended it and a key already gone is ended. `list` SHALL show what the ledger recorded without a `neon`
command. `check` SHALL record a password the ledger does not know once it signs in, and `prune` SHALL forget the
earlier records unasked once every store holds the newest.

#### Scenario: The provider lists nothing and revokes nothing
- **WHEN** the provider is asked for its keys, and to revoke `db-x-20261207`
- **THEN** it answers none, and the revoke runs no command and does not fail

#### Scenario: list shows the ledger and asks Neon nothing
- **WHEN** `list` runs for a role password the ledger knows
- **THEN** it names the key with its scope and its recorded password with the date it is in the files since, and no `neon` command ran

#### Scenario: check records a password the ledger does not know
- **WHEN** `check` runs for a role password whose lines sign in and that the ledger does not know
- **THEN** it signed in on every line, the ledger records it under a name of the key's base and the day, and no `neon` command ran

#### Scenario: prune forgets the earlier record
- **WHEN** `prune` runs after a reset, first while a container of the store started before it held the new password, then after
- **THEN** the first ends nothing and names that container, the second forgets the earlier record unasked, and no `neon` command ran

### Requirement: A role password is renewed by its age or with force
`rotate` SHALL leave a password the ledger knows that is younger than the maximum age, asking nothing and naming its age
and `--force`. A password the ledger does not know SHALL be replaced only with `--force`, the line naming `check` of
the key.

#### Scenario: A password under its age stays and nobody is asked
- **WHEN** the ledger knows the files' password, written one day less than the maximum age ago
- **THEN** `rotate` asks nothing, runs nothing and says the age and that `--force` makes one

#### Scenario: A password the ledger does not know is replaced only with force
- **WHEN** the ledger does not know the files' password and `rotate` runs without `--force`
- **THEN** nothing is asked or reset, and the line names `check` of the key

### Requirement: A role password is proven by a sign-in on every line
`check` SHALL sign in with the password as its file's user, and with each URL as written, under the port and TLS lines
of the file, with `sslmode=require` where the file names none. A refusal SHALL be the server's last word with every
value of the file struck out.

#### Scenario: A sign-in runs on the port and under the TLS lines of the file
- **WHEN** the file names no TLS line, and then `DB_PORT=6543`, `PGSSLMODE=verify-full` and `PGCHANNELBINDING=require`
- **THEN** both sign-ins are first asked with `sslmode` `require` alone, then the password line's with port `6543`, and both with `verify-full` and channel binding `require`

#### Scenario: A database that refuses is a failure without the password
- **WHEN** a sign-in reaches a closed port of `127.0.0.1`, by parts and by URL
- **THEN** each fails naming that the database refuses, without the password

#### Scenario: A URL of any driver is read as libpq reads it
- **WHEN** a line is `postgresql+psycopg://someone:<password>@db.example:5433/app`
- **THEN** the sign-in is asked with user `someone`, host `db.example`, port `5433` and database `app`

### Requirement: A reset names the files a person keeps the password in
Where the key names `elsewhere`, a reset SHALL say that those files still hold the earlier password and that no step
writes them.

#### Scenario: A reset names the files a person keeps the password in
- **WHEN** a key with `elsewhere = "the file of a hand"` is reset
- **THEN** the output names `the file of a hand` as still holding the earlier password

### Requirement: The neon try reads the project of its file
A `neon` try SHALL read `GET https://console.neon.tech/api/v2/projects/<project>` with its role `key` as bearer and
its role `project` as the project, and answer that Neon answers for the project of the file; another status SHALL fail
naming it.

#### Scenario: A Neon key of no table reads the project of its file
- **WHEN** the try runs with a generated key and `project-1`, which answers `200`
- **THEN** it answers that Neon answers for the project of the file, and the request carried the key as bearer

### Requirement: A Neon try that could not be made is unanswered
A project key's `check_active_credentials` SHALL answer an `Unanswered` where a project read it needs got no answer
or a status of 500 or above and no other read refutes the key; so SHALL a storage pair's where a listing got no answer
or an S3 error of 500 or above and none refutes it, and a role password's where no server answered a sign-in. The
`neon` try SHALL fail with one for no answer or 500 and above. Every other failure SHALL be no `Unanswered`.

#### Scenario: A project key Neon does not answer
- **WHEN** the read of `project-1` gets no answer, then `503`, then `project-1` answers `200` and `project-2` of `never` answers `502`, and then `project-1` answers `401`
- **THEN** the first three problems are `Unanswered` naming the project and that Neon did not answer or its status, and the fourth is no `Unanswered`

#### Scenario: The neon try Neon does not answer
- **WHEN** the `neon` try gets no answer, then `502`, then `404`
- **THEN** the first two fail with an `Unanswered` naming that Neon did not answer and `502`, and the third with no `Unanswered`

#### Scenario: A storage listing that could not be made
- **WHEN** the branch's endpoint does not answer, then answers an S3 error of status `503`, then lists its buckets while the foreign endpoint does not answer, and then refuses with `InvalidAccessKeyId`
- **THEN** the first three problems are `Unanswered`, and the fourth is no `Unanswered`

#### Scenario: A sign-in no server answered
- **WHEN** a role password's sign-in reaches a closed port of `127.0.0.1`, and then a server's refusal holds a `FATAL:` line
- **THEN** the first problem is an `Unanswered` without the password, and the second is no `Unanswered`
