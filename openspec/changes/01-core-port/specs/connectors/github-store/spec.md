# Spec Delta

## Purpose

GitHub as a store: an environment, the repository's variables or the Dependabot secrets, written through `gh` as the
person signed in to it with every value on standard input, and proven by a variable's value or a secret's date.

## ADDED Requirements

### Requirement: A store is one place GitHub keeps values
A GitHub store SHALL be an environment (`--env <name>`), the Dependabot secrets (`--app dependabot`) or the
repository's variables (no flag), each call naming `--repo` with the repository of the Config's root. `gh` SHALL be
asked for that repository once per table, in the root, whatever the process's working directory.

#### Scenario: An environment and the repository
- **WHEN** an environment store lists its secrets and the repository store its variables
- **THEN** `gh repo view --json nameWithOwner -q .nameWithOwner` runs once, then the two lists with `--env ci` and with no flag, both with `--repo owner/name`, and the labels are "GitHub environment ci" and "the repository variables"

#### Scenario: The repository of the root
- **WHEN** the process works in another directory than the Config's root and an environment store lists its secrets
- **THEN** `gh repo view` runs in the root, and the list names `--repo` with what it answered there

#### Scenario: The Dependabot secrets
- **WHEN** the Dependabot store lists its variables and sets a secret
- **THEN** it lists no variable without calling `gh`, sets the secret with `--app dependabot`, and is labelled "the Dependabot secrets"

### Requirement: An environment GitHub does not know is named with the call that creates it
Where `gh` answers HTTP 404 for an environment, the failure SHALL say that the environment does not exist or the
login may not see it and name the `gh api -X PUT` call that creates it empty; any other failure SHALL stay as `gh`
gave it.

#### Scenario: 404 and another refusal
- **WHEN** listing the secrets of `ci` fails first with an HTTP 404 and then with another message
- **THEN** the first failure names "`gh api -X PUT repos/owner/name/environments/ci` creates it empty", the second is "`gh ...` failed: the store refuses"

### Requirement: The repository's variables take no secret
The repository store SHALL refuse, before anything is sent, a line its template calls a secret, since a secret there
is handed to every job of every workflow.

#### Scenario: A secret for the repository
- **WHEN** the repository store is asked to set a variable and a secret, and to plan them
- **THEN** both refuse naming the secret as one that belongs to an environment, nothing is set, and the variable alone is set when asked alone

### Requirement: A line goes to the store as its template says
A line SHALL be set as a secret or a variable as the store's template says, which is the template of its place's
value file, with `gh secret set` or `gh variable set`, the value on standard input and never among the arguments.

#### Scenario: A secret and a variable
- **WHEN** an environment store is given `API_TOKEN` and `SITE_USERNAME`
- **THEN** `API_TOKEN` is set as a secret and `SITE_USERNAME` as a variable

#### Scenario: A place that names its template
- **WHEN** the place of `.env.github.ci` names a template that calls `API_TOKEN` a variable, while `env.example.github.ci` calls it a secret
- **THEN** the store's template is the Config's template of `.env.github.ci`, and `API_TOKEN` is set as a variable

#### Scenario: No value on a command line
- **WHEN** `push api` has set a key in two stores
- **THEN** no argument of any `gh` call holds the key

### Requirement: A store gives back its variables alone
`get_secrets` SHALL answer, of the names it is asked for, the values the store gives back: the variables an
environment or the repository holds, never a secret and nothing for a name the store lacks.

#### Scenario: Asked for three names
- **WHEN** an environment that holds the variable `SITE_USERNAME` and the secret `API_TOKEN` is asked for those two and for `MISSING`
- **THEN** it answers `SITE_USERNAME` with its value and nothing else

### Requirement: A variable is proven by its value and a secret by its date
A store SHALL hold a variable where it gives back the file's value, and a secret where it was set at or after the
second since when the files hold the key; with no such time it SHALL say that GitHub gives the secret back to nobody.

#### Scenario: Value, date and no date
- **WHEN** a variable holds the file's value or another, and a secret was set at the time of the record, a second before it, or no time is known
- **THEN** the store holds the first and the third, names "holds another SITE_USERNAME", "before the files held it", and "gives API_TOKEN back to nobody"

### Requirement: A whole file needs the store's template
Planning a whole file for an environment or the repository SHALL need the store's template, since only it says which
line is a secret, and its failure SHALL name the templates folder; the plan SHALL never set a name the store keeps as
the other kind.

#### Scenario: No template
- **WHEN** an environment store plans a file without a template
- **THEN** it fails with "has no template in env.examples/: nothing says which line is a secret"

### Requirement: A run from before a secret was set may still hold the earlier one
A store SHALL name, as one who may still hold a key's earlier value, every workflow run that is queued, in progress,
waiting, requested, pending or awaiting approval and was created at or before the time the newest of the key's lines
was set.

#### Scenario: An unfinished run from before
- **WHEN** a run in one of those states was created before the secret was set
- **THEN** `prune` exits 1 with "1 workflow run(s) from before API_TOKEN was set in GitHub environment ci are still going" and asks nothing

#### Scenario: A run from after
- **WHEN** the only unfinished run was created after the secret was set
- **THEN** `prune` goes on to its question
