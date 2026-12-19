# Spec Delta

## Purpose

How keyrotator reaches its consumers: a git tag and a GitHub release cut by CD from tested code, installed from git by
`uvx` or as a uv source, with a README and an adoption guide that take a repository from the key tool to keyrotator.

## ADDED Requirements

### Requirement: A release is a tag and a GitHub release, never PyPI
A release SHALL be a tag `vX.Y.Z` on `main` and a GitHub release of that tag carrying the wheel and the sdist. Nothing
SHALL be uploaded to PyPI, whose name `keyrotator` belongs to another project.

#### Scenario: The release workflow publishes nowhere else
- **WHEN** `.github/workflows/cd.yml` is read
- **THEN** it holds no `twine upload`, no `pypa/gh-action-pypi-publish`, no `uv publish` and no `id-token` permission

#### Scenario: The release carries both distributions
- **WHEN** CD publishes a release
- **THEN** the GitHub release of the tag carries the wheel and the sdist built from the tagged commit

### Requirement: Releases are held until they are enabled
CD SHALL tag nothing while the repository variable `RELEASES_ENABLED` is not `true`, and SHALL print `Releases are held:
the repository variable RELEASES_ENABLED is not true` instead.

#### Scenario: A merge before the first release tags nothing
- **WHEN** CD's version step runs with `RELEASES_ENABLED` unset
- **THEN** it prints the hold line, exits 0 and writes no version and no tag to its outputs

### Requirement: The first release is v0.1.0
With no `v*` tag reachable, CD SHALL derive `0.1.0` from merged titles that hold at least one `Feature:` and no `!`, and
the notes of that release SHALL list every `Feature`, `Fix`, `Perf` and `Security` subject since the first commit.

#### Scenario: Features and fixes since the bootstrap make 0.1.0
- **WHEN** commitizen with the repository's configuration reads `Chore:`, `Feature:`, `Fix:`, `Perf:`, `Security:` and
  `Docs:` titles and no tag
- **THEN** the next version is `0.1.0`

#### Scenario: A breaking title would skip to 1.0.0
- **WHEN** a `Feature!:` title is among them
- **THEN** the next version is `1.0.0`

#### Scenario: Housekeeping alone releases nothing
- **WHEN** only `Docs:` and `Chore:` titles follow the bootstrap
- **THEN** commitizen reports nothing to release

#### Scenario: The first notes list every releasable subject
- **WHEN** the notes of `v0.1.0` are rendered from those titles
- **THEN** they list each `Feature:`, `Fix:`, `Perf:` and `Security:` subject under its group and no `Docs:` or
  `Chore:` subject

### Requirement: Only code a green CI run tested is released
Before anything is built, CD SHALL walk from the commit it releases back to the last tag and require a successful CI run
in which `Build Package` and `Unit Tests` both succeeded, passing through commits whose run skipped both as docs-only,
and SHALL refuse a commit with no such run, on a dispatch as on a completed CI run.

#### Scenario: A docs-only head is released on its tested parent's proof
- **WHEN** the head's CI run skipped both jobs and its parent's run succeeded in both
- **THEN** the proof prints that the code of the head was tested at the parent and passes

#### Scenario: An untested commit is refused
- **WHEN** no successful CI run exists for the commit
- **THEN** the proof exits 1 and nothing is built

### Requirement: The tag is pushed only while its commit heads main
CD SHALL push the tag only while the commit it tested still heads `main`, hand the release to the CD run of a newer head
otherwise, and never move an existing tag.

#### Scenario: main moved on during the run
- **WHEN** `main` holds a newer commit by the time the tag would be pushed
- **THEN** no tag is pushed, no release is created, and the run ends green naming the newer commit

#### Scenario: A tag on another commit is never moved
- **WHEN** the tag already points at a different commit
- **THEN** the step exits 1 and pushes nothing

### Requirement: The installed wheel reports the release's version
Before the tag, CD SHALL install the built wheel with only the hash-locked runtime dependencies in a clean environment
and SHALL refuse the release when the installed package's `__version__` differs from the release's version.

#### Scenario: The wheel is checked outside the checkout
- **WHEN** CD's release job is read
- **THEN** it installs the wheel with `--no-deps` beside requirements installed with `--require-hashes` and imports the
  package from outside the checkout before the tag step

### Requirement: The README installs a released tag two ways
`README.md` SHALL show `uvx --from git+https://github.com/maxhoheiser/keyrotator@<tag> keyrotator`, and for a project
`uv add --dev git+https://github.com/maxhoheiser/keyrotator --tag <tag>` with the `keyrotator = { git =
"https://github.com/maxhoheiser/keyrotator", tag = "<tag>" }` it writes under `[tool.uv.sources]`, each naming a tag
`CHANGELOG.md` dates, or `v0.1.0` while none is dated, and SHALL offer no install from PyPI.

#### Scenario: The README pins the first release
- **WHEN** `CHANGELOG.md` dates no tag yet
- **THEN** the README's `uvx` line, its `uv add --dev` line and its `[tool.uv.sources]` snippet each name `v0.1.0`

#### Scenario: No install by name
- **WHEN** the README is read
- **THEN** it contains neither `pip install keyrotator` nor `uv add keyrotator` and says the package is never published
  to PyPI

### Requirement: The README says how to run keyrotator
`README.md` SHALL say that `keyrotator.toml` lives at the root of a git checkout or where `KEYROTATOR_ROOT` names one,
name every command of `keyrotator` with what it does in one line, say that a `python` reference in the table needs
`uv run keyrotator`, and link `docs/ADOPTING.md`.

#### Scenario: A command missing from the README is caught
- **WHEN** `keyrotator --help` lists a command the README's usage list does not name
- **THEN** the unit suite fails and names the command

#### Scenario: The table's place, Python and the guide
- **WHEN** the README's `## Usage` section is read
- **THEN** it names `keyrotator.toml`, a git checkout, `KEYROTATOR_ROOT` and `uv run keyrotator`, and links
  `docs/ADOPTING.md`

### Requirement: The adoption guide walks the steps in order
`docs/ADOPTING.md` SHALL take a repository from the key tool to `keyrotator.toml` in eight numbered steps, in this
order: pin a tag; save the old table's `targets` and `envs` and write the table; move the tries; replace the make
targets; run `keyrotator lint` in CI; delete the key tool's scripts and tests; prove the result against the saved
output; let the ledger migrate. It SHALL say where a repository without the key tool starts.

#### Scenario: The steps are there in order
- **WHEN** the guide's numbered step headings and its opening paragraph are read
- **THEN** the headings are the eight steps of the requirement, in that order, and the opening paragraph says that a
  repository without the key tool skips steps 6 and 8 and the saving and comparison of steps 2 and 7

### Requirement: The guide maps every name of the key tool's table to TOML
The guide SHALL map each name of the key tool's table (`Place`, `GitHubStore` with `production`, `Key`, `Target`,
`tool.shared`, `tool.beside_of`, `tool.by_hand`, `ByHand`, `MadeHere`, `OpenRouterKey` with `Guardrail`, `Probe`, a
try, a repository's own `Provider` or `Store` class, `configure`'s `stand_ins`, `not_tried`, `environment` and
`commands`, the module constants, and the project name in `pyproject.toml`) to its form in `keyrotator.toml`, or say
what replaces a name that has none.

#### Scenario: A name without its row is caught
- **WHEN** one of those names has no row in the guide's mapping table
- **THEN** the unit suite fails and names it

### Requirement: The guide names what a Python try imports
The guide SHALL show that a `python` try imports `Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon` and
`ask` from `keyrotator` and nothing else of it, give `soon(expires, warning_days)`, say that `ask` sends the real
request, follows no redirect and answers an `Answer`, and replace the key tool's `status` with `ask(...).status`. Every
import the guide shows SHALL resolve against the package.

#### Scenario: Every import the guide shows resolves
- **WHEN** the `from keyrotator import` lines of the guide's Python examples run against the package
- **THEN** each succeeds, together they import exactly those eight names, and a line naming a name the package lacks
  fails the unit suite naming that name

#### Scenario: The helpers are stated
- **WHEN** the guide's step "Move the tries" is read
- **THEN** it holds `soon(expires, warning_days)`, says that `ask` follows no redirect and answers an `Answer`, and
  gives `ask(...).status` for the key tool's `status`

### Requirement: The guide says how a repository tests its own try
The guide SHALL say that `tests/unit/test_key_tries.py` keeps the tests of the repository's own try functions,
imported from `scripts.key_tries`; that its checks of the table go to `keyrotator lint` and the table's rules, and its
runs of `key_tool.main` and imports of `test_key_tool.py` are dropped; and that a test fakes HTTP by replacing `ask` in
the try's own module with a function that answers an `Answer`.

#### Scenario: The try's tests are stated
- **WHEN** the guide's step "Move the tries" is read
- **THEN** it names `test_key_tries.py` with `scripts.key_tries`, `keyrotator lint` for the table's checks,
  `key_tool.main` as dropped, and replacing `ask` in the try's own module

### Requirement: The guide lists what is renamed or dropped
The guide SHALL list, old to new: `python -m scripts.rotate_keys` to `keyrotator`, whose usage gains `lint` and whose
`--help` names `--config`; `rotate_keys:` to `keyrotator:`; `ROTATE_KEYS_ROOT` to `KEYROTATOR_ROOT`; `configure(…)` to
`keyrotator.toml` without `commands`; `try_*` to an `http` or `python` try; leikom-sdk's 403 sentence to `answers 403`;
idwell-sdk's OAuth word to `said`; `<project>` to `[settings] name`; `test_key_table.py` to `keyrotator lint`; an
interrupt to exit 130.

#### Scenario: Each rename is listed
- **WHEN** the guide's section "Renamed or dropped" is read
- **THEN** it names each old name of the requirement with its new one

### Requirement: The guide's table loads and runs
The guide SHALL show one complete `keyrotator.toml` of the smallest consumer's shape (a by-hand token shared over three
files with an `http` try, an OpenRouter review key under a guardrail): the fixture
`tests/unit/fixtures/tables/example-sdk.toml`, byte for byte, which SHALL load and be listed by `keyrotator targets`
and `envs`. It SHALL say that the table lives at the root of a git checkout or where `KEYROTATOR_ROOT` names one, and
that a table with a guardrail names `[settings] name`.

#### Scenario: The worked table is the fixture
- **WHEN** the guide's worked table is compared with `tests/unit/fixtures/tables/example-sdk.toml`
- **THEN** the two are equal

#### Scenario: The example table is listed
- **WHEN** the guide's table alone is written to a directory `KEYROTATOR_ROOT` names, and `keyrotator targets` and
  `keyrotator envs` run there
- **THEN** both exit 0, `targets` lists the shared token in its three files and the review key in its one, and `envs`
  lists the four places

#### Scenario: The table's place and name are stated
- **WHEN** the guide's step "Save the old table's output and write keyrotator.toml" is read
- **THEN** it says that `keyrotator.toml` goes at the root of a git checkout or where `KEYROTATOR_ROOT` names one, and
  that a table with a guardrail names `[settings] name`

### Requirement: The guide names only what exists
Every `keyrotator <command>` and every `make keys-<command>` the guide's code names SHALL be a command that `keyrotator
--help` lists.

#### Scenario: An unknown command is caught
- **WHEN** the guide names a `keyrotator` command or a `make keys-*` target that `keyrotator --help` does not list
- **THEN** the unit suite fails and names it

### Requirement: The guide states the ledger's migration as keyrotator does it
The guide SHALL say that `list` shows each key of the key tool's ledger `PENDING` and writes nothing; that the first
save, usually by `verify all` or `cycle`, writes version 2 with the same salt, keeps the key tool's file as
`<ledger>.v1` and makes current each key its stores hold; that `rotate` meanwhile names the pending keys and issues
nothing; that the key tool is not run after it; that rollback is `mv <ledger>.v1 <ledger>`; and that a ledger outside
`.env*` needs its `.v1` ignored.

#### Scenario: The migration is stated
- **WHEN** the guide's step "Let the ledger migrate" is read
- **THEN** it names `keyrotator list` with `PENDING`, `keyrotator verify all` and `keyrotator cycle` as the first save,
  version 2, the kept salt, `<ledger>.v1`, `rotate` naming the pending keys, the key tool's refusal, `mv <ledger>.v1
  <ledger>` and the ignore file

### Requirement: The guide states its limits
The guide SHALL say that a try TOML cannot say stays Python behind a `python` reference, run with `uv run keyrotator`,
and from a worktree runs the main checkout's module; that the steps read the main checkout's table while `lint` reads
the working tree's; that a newer tag is a pull request of its own (ARCHITECTURE §10); and that `gh secret set` drops a
value's final line break, which a PEM value in a GitHub secret loses (ARCHITECTURE OQ-6).

#### Scenario: Each limit is stated
- **WHEN** the guide's section "Limits" is read
- **THEN** it states the `python` reference under `uv run` and the main checkout's module, the steps' table against
  `lint`'s working tree, the tag bump in a pull request of its own, and the dropped final line break with its pointer to
  OQ-6

### Requirement: The guide names no consumer's value
`docs/ADOPTING.md` SHALL name no host, in a URL or bare in a sentence, but `github.com`, `example.com` and the
subdomains of `example.com`; no OpenRouter workspace, keychain service, guardrail name or repository name of a table
that does not begin with `example`; no e-mail address outside `example.com`; and no absolute local path.

#### Scenario: A consumer's value is caught
- **WHEN** the guide is checked as it is, and again with each of these added: a URL of a host outside `example.com`
  and `github.com`, such a host bare in a sentence, and a code span `workspace = "<a word not beginning example>"`
- **THEN** the guide passes, and each altered text fails naming the host or the field

### Requirement: The first release is dated in the changelog
Once CD has cut `v0.1.0`, `CHANGELOG.md` SHALL hold a section `## v0.1.0 — YYYY-MM-DD` with the date of that tag's
GitHub release, below a fresh `## Unreleased` with the five empty groups.

#### Scenario: The archive dates the section
- **WHEN** the archive pull request of this change is merged
- **THEN** `CHANGELOG.md` starts with `## Unreleased` and its five groups, followed by `## v0.1.0 — <date>`, where
  `<date>` is the day the GitHub release of `v0.1.0` was published

### Requirement: The tag installs the way the README says
At `v0.1.0`, `uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator targets` SHALL run in an
empty directory made a git checkout with `git init` and holding only the guide's worked table as `keyrotator.toml`, and
a project with the README's uv source SHALL import `keyrotator` at version `0.1.0`.

#### Scenario: uvx runs the tag
- **WHEN** a person runs `git init` in an empty directory, writes the guide's worked table there as `keyrotator.toml`
  and runs that command there
- **THEN** it exits 0 and lists the table's keys

#### Scenario: The uv source installs the tag
- **WHEN** a scratch project adds the README's dev dependency and source and runs `uv run python -c "import keyrotator;
  print(keyrotator.__version__)"`
- **THEN** it prints `0.1.0`

### Requirement: v0.1.0 follows a green live run
Releases SHALL be enabled for `v0.1.0` only after `docs/TESTING.md` §3 records a live run that passed against every
sandbox with no skip.

#### Scenario: The record precedes the release
- **WHEN** the owner is about to set `RELEASES_ENABLED`
- **THEN** TESTING §3 holds the dated line of a green live run of the `live` workflow
