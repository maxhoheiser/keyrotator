## Context

See proposal.md, Why. **The release machinery is the bootstrap's `cd.yml`; this change alters none of it.**

| Job | Shown as | Steps |
|---|---|---|
| `version` | `Determine and Build the Release` (read-only, no environment) | `Determine release version` (the hold, then `uv run cz bump --get-next --yes`; exit 21 = nothing to release), `Require a green CI run for the code of this commit`, `Render release notes` (`cz changelog <tag> --dry-run`), `Build package`, `Validate package metadata`, `Upload the release files` |
| `release` | `Test and Publish` (`contents: write`) | `Create clean environment and install wheel` (`--require-hashes`, wheel `--no-deps`), `Check the installed package` (from `$RUNNER_TEMP`), `Push the tag while this commit heads main`, `Create GitHub Release` (`dist/*`) |

`tests/unit/test_ci_workflows.py` already pins the proof and the tag step by running them in a git repository under
`tmp_path` with a stand-in `gh`, the job layout, the installed-wheel check and the absence of PyPI. Nothing pins the hold.
`tests/unit/test_release_docs.py` pins `CHANGELOG.md`'s format and the README's two install snippets (a uv source with
`tag = "…"` and the `uvx --from git+…@<tag> keyrotator` line), allowing `v0.1.0` while no tag is dated.

`pyproject.toml`: commitizen with `version_provider = "scm"`, `tag_format = "v$version"`, `major_version_zero = false`,
`bump_pattern = "^((Feature|Fix|Perf|Security)(!)?):"`, `"^.+!$" = "MAJOR"`, `Feature` minor, `Fix`/`Perf`/`Security`
patch; hatch-vcs takes the version from the tag.

**The contradiction.** ARCHITECTURE §10 tells a Python repository to add `keyrotator @
git+https://github.com/maxhoheiser/keyrotator@vX.Y.Z` to its dev group; the README and `test_release_docs.py` pin
`[tool.uv.sources] keyrotator = { git = "https://github.com/maxhoheiser/keyrotator", tag = "v0.1.0" }`. D4 settles it.

**The definition of done** (the Linear planning document §2): every command from `keyrotator.toml` (02); the ported and
new unit tests, `keyrotator lint` covering `test_key_table.py` (01, 02); the live suite green against every sandbox
(10); the smallest consumer's table in TOML with nothing left in Python, which the owner decided is met by the neutral
worked table (D6): it is 02's fixture `tests/unit/fixtures/tables/example-sdk.toml`, which 02's
`test_consumer_tables.py::test_the_example_sdk_table_loads_into_the_config_python_builds` proves equal to the `Config`
leikom-sdk's Python builds; the tag, and `uvx --from git+…@v0.1.0 keyrotator targets` in an empty git checkout with
that table (task 4.5).

**What the guide must carry from other changes.** Siblings are cited by requirement or test name, since their
decisions and tasks are renumbered while they are revised.

- 04 hands it the ledger's migration (04 `core/ledger`, "A ledger of the key tool is migrated keeping its salt" and "A
  migration is written once and the key tool's file stays beside it"; 04 `core/steps`, "rotate issues no second
  pending key" and "verify makes a pending version current"; 04 design's Migration Plan and Risks): `list` shows every
  key `PENDING` and writes nothing; the first save, usually `verify all` or `cycle`, writes version 2 with the same salt,
  keeps the key tool's file as `<ledger>.v1` and makes current each key its stores hold; until then `rotate` names the
  pending keys and issues nothing; the key tool is not run after that save; rollback is `mv <ledger>.v1 <ledger>`; a
  ledger named outside `.env*` needs its copy in the ignore file.
- 02 hands it the renames (02 design, "What is renamed or dropped against the key tool"), among them `[settings]
  name` for the review key's `<project>`, required wherever a table has a guardrail (02 `core/table`, "Settings take
  their defaults"); and two limits from its Risks: a `python` try in a worktree runs the main checkout's module (02
  `core/table`, "A table may name Python of the repository": the root first on the import path), and the steps read
  the main checkout's table while `lint` reads the working tree's (02 `core/table`, "The table of the steps is found at
  the root of the main checkout"; 02 `core/lint`, "lint reads the working tree it runs in").
- 01 exports what a `python` try imports (01 `core/safety`, "A repository's own try imports its helpers from the
  package"), the answer to 02's Q4, which the owner decided for this change (D10).
- 03 hands it OQ-6's limit (03 design, "OQ-6 and `gh variable set`: documented limits").

## Goals / Non-Goals

**Goals:** `v0.1.0` cut by CD from tested code with the wheel and the sdist; a README a consumer installs and runs from;
an adoption guide whose table, imports, commands and targets are proven by tests and which names no consumer's value;
the public names a Python try imports, fixed for `v0.1.0`; the first changelog section.

**Non-Goals:** a change of `cd.yml`, of the jobs or triggers of `ci.yml` (the comment at its head changes, D7), of
`pyproject.toml` or of any module of `keyrotator/` (01 exports the names of D10); a `!` title or a major version; PyPI; editing a consumer repository or planning its adoption (D9); answering OQ-6.

## Decisions

### D1. `v0.1.0` is cut by the owner's two steps, on this change's merge commit (ARCHITECTURE §10; AGENTS.md "Releases")

The pull request of this change merges under a title that releases nothing (`Docs:`), and its CI run is a full one
because it changes tests and a script. Then the owner checks `main` (D2), sets `RELEASES_ENABLED` to `true` and
dispatches CD on `main`. CD derives `0.1.0`, proves that the code of the merge commit was tested, builds, checks the
installed wheel, tags the merge commit and publishes the release. The tagged README therefore already documents
`v0.1.0` and the guide.

The gate is the last task of the pull request (task 3.3). Section 4 is the owner's after the merge and changes no file,
so `openspec/config.yaml`'s rule that the gate is the last task holds for every task an implementer does.

- *Rejected:* waiting for the next push after setting the variable. It ties the release to an unrelated merge; the
  dispatch is proven the same way (the proof step runs on a dispatch as on a completed CI run).
- *Rejected:* changing `cd.yml` to cut the first tag by an input. The bootstrap built the hold for exactly this step.

### D2. Why the version is `0.1.0`, and how the owner checks it (commitizen; `pyproject.toml`)

With no reachable `v*` tag, the `scm` provider's current version is `0.0.0` and the bump is the largest increment among
all commits back to the root: any `Feature:` makes it a minor bump, `0.1.0`. `major_version_zero = false` maps a `!` to
a major bump, so the first release stays `v0.1.0` only while no `!` reaches `main` (AGENTS.md, Feature lifecycle
step 4). commitizen reads `bump_pattern` against the subject and the body of each commit ("Regex to extract information
from commit (subject and body)", `docs/customization/python_class.md`, read through context7
`/commitizen-tools/commitizen`), so a line of a squash body can count as a title would.

`tests/unit/test_release_version.py` runs the `cz` of the dev group in a git repository under `tmp_path` holding this
repository's `pyproject.toml` and empty commits, and proves the three outcomes and the first notes with all four
releasable prefixes. Before setting the variable the owner runs the command CD runs, on an up-to-date `main` in the main
checkout: `uv run cz bump --get-next --yes < /dev/null` prints `0.1.0` (task 4.1). It reads no secret and calls no
host, and it sees subjects and bodies exactly as CD will.

- *Rejected:* a `git log --format=%s` grep for `!:` titles. It reads subjects only and is a stand-in for the tool that
  decides.

### D3. The release waits for its dependencies and the live record

`v0.1.0` releases the whole of ARCHITECTURE §2–§9: 03 (value files), 04 (stages and the ledger's migration the guide
describes), 09 (Guardrail Policies) and 11 (this repository's table) on `main`, and 10's two green runs dated in TESTING
§3 (the definition of done). The 🖐 task 4.1 checks each before the variable is set.

### D4. The README's uv install is a source with a tag; ARCHITECTURE §10 follows (uv documentation)

`uv add --dev git+https://github.com/maxhoheiser/keyrotator --tag v0.1.0` writes `keyrotator` into `[dependency-groups]
dev` and `keyrotator = { git = "https://github.com/maxhoheiser/keyrotator", tag = "v0.1.0" }` into `[tool.uv.sources]`;
uv locks the commit the tag names. `uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator` runs it
without a project. Sources, read through context7 (`/astral-sh/uv`): `docs/concepts/projects/dependencies.md` ("Add Git
dependency with a specific tag", "--dev"), `docs/guides/tools.md` (`uvx --from git+…@<tag>`); uv fetches the tag's ref,
so hatch-vcs sees the tag and the installed version is `0.1.0` (`crates/uv-git/src/git.rs`, as context7 quotes it).
Task 2.1 proves that reading before anything is tagged: a scratch clone with a throwaway local tag, added with `uv add
--dev git+file://…`, reports that tag's version. That check resolves keyrotator's dependencies and its build backend
from PyPI (proposal.md, External systems); no test does.

This deviates from ARCHITECTURE §10, so task 2.2 corrects §10 and adds the §13 row (the date, change 12, §10, "a uv
source with a tag replaces the direct reference", this decision's reason).

- *Rejected:* §10's direct reference in the dev group. It is not what `uv add` writes, the tag hides inside a URL, and
  the README test already pins the source form.

### D5. The README's usage

The README shows three install lines, each pinned by `test_release_docs.py`: the `uvx` line, the `uv add --dev … --tag
v0.1.0` line and the `[tool.uv.sources]` snippet it writes (`test_readme_pins_a_documented_tag`, today parametrized
over two snippets, takes a third id). Below them a `## Usage` section: `keyrotator.toml` lives at the root of a git
checkout (the main checkout's, ARCHITECTURE §5.1) or where `KEYROTATOR_ROOT` names one, and `--config` or
`KEYROTATOR_CONFIG` name another file; one list item per command, each starting with the code span `keyrotator
<command>` and saying in one line what it does (§2); a `python` reference loads only under `uv run keyrotator` (§5.4);
a key is never printed, logged or put on a command line; `keyrotator lint` is the one command for CI; the link to
`docs/ADOPTING.md`. The status line names `v0.1.0`. The list is checked against the commands `keyrotator --help` lists
(D7), so a new command fails the test until the README names it.

### D6. The adoption guide (`docs/ADOPTING.md`)

An opening paragraph says what the guide covers and that a repository without the key tool (Georgesbar) starts at
step 1, writes its table from the worked table and ARCHITECTURE §5, and skips the saving in step 2, step 6, the
comparison in step 7 and step 8. Then eight numbered steps, in the order a repository makes them (ARCHITECTURE §11,
last paragraph):

1. **Pin a tag**: the uv source (Python repository) or `uvx --from git+…@vX.Y.Z` (no Python); a newer tag is a pull
   request of its own that moves the pin (ARCHITECTURE §10).
2. **Save the old table's output and write `keyrotator.toml`**: first `python -m scripts.rotate_keys targets` and
   `envs` into two files outside the checkout (both read no value file); then the table, from `scripts/rotate_keys.py`
   line by line with the mapping table below and the worked table. `keyrotator.toml` goes at the root of a git checkout
   (the main checkout's, ARCHITECTURE §5.1) or where `KEYROTATOR_ROOT` names one; outside both, every command ends
   with the one line that names `KEYROTATOR_ROOT` (02 `core/table`, "The table of the steps is found at the root of
   the main checkout"). `[settings] name` is the repository's name, which the key tool's `test_key_table.py` read from
   `pyproject.toml`: a table with a guardrail names it or does not load, naming `settings.name` (02 `core/table`,
   "Settings take their defaults"), and the guardrail's `name` and its key's `base` begin with it and a hyphen (02
   `core/lint`, "An OpenRouter key and its guardrail say whose they are").
3. **Move the tries**: a try that one request with the key proves becomes the built-in `http` try; one TOML cannot say
   (a TLS context built from a PEM pair, as in post-dualezustellung-sdk; a browser sign-in, as in leikom-rpa) moves
   from `scripts/rotate_keys.py` into `scripts/key_tries.py`, which the table names by `type = "python"`, `ref =
   "scripts.key_tries:<function>"`. It imports from `keyrotator` as D10 says, in one fenced `python` block with the
   eight names, `soon(expires, warning_days)` and `ask(url, {header: secret}).status` for the key tool's `status`; it
   is loaded only under `uv run keyrotator` (§5.4). `tests/unit/test_key_tries.py` changes with it:
   - **It keeps** the tests of the repository's own try functions, now imported from `scripts.key_tries` (in
     post-dualezustellung-sdk, the tests that call `try_client` with a generated certificate and key).
   - **It drops** what keyrotator now does: its checks of the table that `keyrotator lint` and the table's rules cover
     (a key's provider, role and targets, a template's kinds, the guardrail's name); its runs of
     `key_tool.main([...])` and its imports of `Ledger`, `rotate_keys`, `key_tool` and of `GitHub` or `Terminal` from
     `test_key_tool.py` go with step 6, since the steps are keyrotator's and tested there.
   - **It rewrites** the repository's own checks of its table, which lint cannot know (a try's `hosts` equal the
     repository's guard, no place names the production file, the templates name the test tenant), against
     `keyrotator.toml` read with `tomllib` and the templates read with the repository's own parser; a helper they
     still need comes from the eight names (D12).
   - **It fakes HTTP** by replacing `ask` in the try's own module (`monkeypatch.setattr(key_tries, "ask", fake)`),
     where a fake answers an `Answer` built from `status`, `body` and `headers`, as leikom-rpa's test replaces
     `key_tool.ask` today. `from keyrotator import ask` binds the name in `scripts.key_tries`, so replacing
     `keyrotator.ask` reaches no try.
4. **Replace the make targets**: post-dualezustellung-sdk's targets, each calling `keyrotator` (this repository's
   Makefile, change 11, is the model), with `KEYROTATOR` as `uv run keyrotator` or the `uvx` line.
5. **Run `keyrotator lint` in CI** as a job of its own, and add it to the `main` ruleset's required checks after the
   merge. It reads the table, templates and workflows of the working tree it runs in, the branch of the pull request,
   as `test_key_table.py` read its own checkout (02 `core/lint`, "lint reads the working tree it runs in").
6. **Delete the key tool**: `scripts/key_tool.py`, `scripts/rotate_keys.py`, `tests/unit/test_key_tool.py` and
   `tests/unit/test_key_table.py`; what `test_key_tries.py` imported from them is gone by step 3.
7. **Prove it**: `keyrotator targets` and `keyrotator envs` list the same keys, variables, files and stores as the two
   files saved in step 2; `keyrotator lint` exits 0.
8. **Let the ledger migrate** (04 `core/ledger` and `core/steps`, the requirements named in Context; 04's Migration
   Plan): nothing is done by hand for the migration itself. `keyrotator list` reads the key tool's ledger, asks no
   store, shows each key's last record `PENDING` and writes nothing. The owner then runs `keyrotator verify all` (or
   `keyrotator cycle` without `--force`), which in the usual case is the first step that saves the ledger: it writes
   version 2 with the same salt, so every digest stays valid, keeps the key tool's file beside it as `<ledger>.v1`
   (mode 600, never overwritten), and makes current each key whose every store it proves holds it; a key a store does
   not hold stays pending, and `verify` names that store. `check` saves the ledger only where it records a key the
   ledger lacks, which after the key tool's own `check` is rarely so. Until a key is current, `rotate` names it with
   `push` and `verify` and issues nothing for it, and `rotate --force` and `cycle --force` stop at it. The key tool
   refuses version 2 ("is not what this module wrote"), so it is not run after that save. Rollback is `mv <ledger>.v1
   <ledger>`, a move and not a copy: a `.v1` left behind keeps the next migration from writing a fresh one. What
   happened since (a rotation, a store dated) is not in it, and `check` records the files' key again. A ledger named
   outside `.env*` has a copy the consumers' ignore rule `.env.*` does not cover: add `<ledger>.v1` to `.gitignore`.

**From the key tool to `keyrotator.toml`**, a table with the key tool's name in a code span in its first column and its
form in the field names of 02's `core/table` as merged:

| Key tool | `keyrotator.toml` |
|---|---|
| `Place`, `GitHubStore` | `[places.<name>]` with `file` and a `github` store naming `environment`, nothing (the repository's variables) or `app = "dependabot"` (02 `core/table`, "The GitHub store") |
| `production` of `GitHubStore` | `production = true` on the store: its question no flag answers |
| `Key`, `Target` | `[keys.<name>]` with `base`, `provider` and `targets`, each target with `ident`, `needs`, `also`, `beside`, `user`, `copied`, `abroad` |
| `tool.shared` | `shared` |
| `tool.beside_of` | `needs` |
| `tool.by_hand` | no form of its own: one `[keys.<name>-<holder>]` per holder (02's design, Non-Goals) |
| `ByHand` | `by-hand`: `service`, `issued_by`, `ended_by`, and the key's `try` |
| `MadeHere` | `made-here`: `owner`, `min_length`, `cost`, `ended_by` |
| `OpenRouterKey`, `Guardrail` | an `openrouter` provider and connection; `[guardrails.<id>]` with `name`, `monthly_usd`, `models`, `called_in` |
| `Probe` | `[probes.<name>]` |
| `try_*` | an `http`, `openrouter` or `python` try |
| `Provider`, `Store` (a repository's own class) | `type = "python"`, `ref = "<module>:<Class>"`, imported when the table is built, so every command but `lint` needs `uv run keyrotator` (02 `core/table`, "A table may name Python of the repository" and "Python that cannot be imported fails with one line") |
| `configure`'s `stand_ins`, `not_tried`, `environment`, `commands` | `[stand_ins]`, `[not_tried]`, `[environment]`; `commands` dropped |
| `MAX_AGE_DAYS`, `EXPIRY_WARNING_DAYS`, `LEDGER`, `TEMPLATES`, `EXTRA_PATHS` | `[settings]` |
| `OPENROUTER_WORKSPACE`, `OPENROUTER_KEYCHAIN`, `OPENROUTER_STORE` | `[connections.openrouter]` |
| `[project] name` of `pyproject.toml` | `[settings] name` |

The guide's rows say the same in its own words. The test reads only the first cells (D7) and looks in them for these
code spans: `Place`, `GitHubStore`, `production`, `Key`, `Target`, `tool.shared`, `tool.beside_of`, `tool.by_hand`,
`ByHand`, `MadeHere`, `OpenRouterKey`, `Guardrail`, `Probe`, `try_*`, `Provider`, `Store`, `stand_ins`, `not_tried`,
`environment`, `commands`, the eight module constants and `[project] name`.

**A worked table**: 02's fixture `tests/unit/fixtures/tables/example-sdk.toml` (02 design, "The four tables in TOML"),
shown whole in one fenced `toml` block: `[settings] name`, four places (`.env.test` and the environments `ci`, `cd`,
`pr-review`), a by-hand token shared over three files with an `http` try, an OpenRouter review key under a guardrail,
in neutral names. The guide names the template each place needs under `env.examples/` and says that `keyrotator lint`
checks them; it shows none, since `targets` and `envs` read no template and 02's
`test_consumer_tables.py::test_the_whole_repository_passes_lint_with_unreadable_value_files` proves `lint` around the
same table.

**Renamed or dropped** (02 design, "What is renamed or dropped against the key tool"): `python -m scripts.rotate_keys` →
`keyrotator`, whose usage line gains `lint` and whose `--help` names `--config`; the prefix `rotate_keys:` →
`keyrotator:`; `ROTATE_KEYS_ROOT` → `KEYROTATOR_ROOT`; `configure(…)` → `keyrotator.toml`, without `commands`; a
repository's `try_*` function → an `http` try or a `python` reference; the 403 sentence of leikom-sdk's try → `answers
403`; idwell-sdk's OAuth word pattern → `said` (D10); the review key's `<project>` from `pyproject.toml` → `[settings]
name`; `test_key_table.py` on its own checkout → `keyrotator lint` on the working tree; an interrupt → one line and
exit 130; the key tool's helpers outside D10 → not public (the table, a built-in provider of 05–08, or the repository's
own code replaces them).

**Limits**:
- A try TOML cannot say stays Python behind a `python` reference, run with `uv run keyrotator`, and from a worktree it
  runs the main checkout's module, because the table and its Python come from one checkout, the root (02 `core/table`,
  "A table may name Python of the repository"; 02's Risks).
- The steps read the main checkout's table, value files and ledger, whichever checkout runs them; `keyrotator lint`
  reads the table, templates and workflows of the working tree it runs in. A pull request's table is linted on its
  branch, and the steps act on it once the main checkout holds it (02 `core/table`, "The table of the steps is found at
  the root of the main checkout"; 02 `core/lint`, "lint reads the working tree it runs in"; 02's Risks).
- A newer tag is a pull request of its own that moves the pin (ARCHITECTURE §10).
- OQ-6: `gh secret set` trims the final line break of its stdin (VENDOR-FACTS §7), so a PEM value in a GitHub secret
  lacks the line break its value file holds, and a repository whose suite reads such a value checks that it still loads
  (post-dualezustellung-sdk's adoption answers OQ-6).

The guide states no fact about Dependabot: no entry of VENDOR-FACTS says whether Dependabot moves the tag of a uv git
source, so the tag bump is stated through ARCHITECTURE §10 alone.

### D7. The guide is code for the docs-only gate, and how its tests read it (AGENTS.md "Writing Tests", 5)

`tests/unit/test_adopting.py` reads `docs/ADOPTING.md` and parses only what D6 lays out, so a sentence in prose never
counts:

| What | Where the test reads it |
|---|---|
| The opening paragraph | the text before the first `## ` heading: it says "without the key tool" and names steps 2, 6, 7 and 8 |
| The steps | headings `## <n>. <title>`, `<n>` from 1 to 8 |
| The table's place and name | the text of step 2 |
| The try's helpers and tests | the text of step 3 |
| The ledger | the text of step 8 |
| The mapping | the Markdown table under `## From the key tool to keyrotator.toml`: a name has a row whose first cell holds it in a code span |
| The worked table | the one fenced `toml` block under `## A worked table` |
| The imports | the `from keyrotator import …` lines of the fenced `python` blocks |
| The renames, the limits | the list items of `## Renamed or dropped` and of `## Limits` |
| The commands | code spans whose text begins `keyrotator `, `uv run keyrotator ` or `uvx `, and the lines of fenced `bash` blocks: the first word after the word `keyrotator` that starts with neither `--` nor `<` (past `--config <file>`), and the `<word>` of every `make keys-<word>` whose word is lowercase letters, so `make keys-*` names none |
| The commands that exist | the one word of the usage line `keyrotator --help` prints (run in process) that holds bars and does not start with `[`, split at each bar |

So `from keyrotator import Failure` (a `python` block), "keyrotator reads the table" (prose), `keyrotator --help`,
`keyrotator <command>` and `make keys-*` (a flag, a placeholder, a glob) name no command, and the `[<key>|<place> ...]`
of the usage line adds none. Each test that says something "is caught" (a command, a mapping row, an import, a host or a field; the README's
command in `test_release_docs.py` likewise) also runs its checker on a synthetic text with one item missing or one
added, as `test_an_undocumented_readme_tag_is_caught` does, and asserts that the list it compares against is not
empty, so a parser that finds nothing fails.

`test_the_example_table_is_listed` writes the worked table alone under `tmp_path`, sets `KEYROTATOR_ROOT` and
`KEYROTATOR_CONFIG` there and runs `keyrotator targets` and `envs` in process: they read no value file, no template and
no ledger, and start no process while `KEYROTATOR_ROOT` is set (02 `core/cli`, "targets and envs read the table
alone"). It does not run `lint`, which needs templates, workflows and git around the table; 02's
`test_the_whole_repository_passes_lint_with_unreadable_value_files` proves that.

`test_adopting.py`, `test_release_docs.py` and `test_release_version.py` read tracked files (the guide, the README,
`CHANGELOG.md`, `pyproject.toml`) and run `keyrotator --help`, `targets`, `envs`, `git` and `cz`, none of which reads a
value. TESTING §1 allows that only to the harness tests it names, so tasks 1.2 and 3.1 add the three to its list.

A pull request that changes only the guide must therefore run `Unit Tests`: `scripts/ci/classify-changes.sh` lists
`docs/ADOPTING.md` as code ahead of `docs/*`, and `tests/unit/test_classify_changes.py` gains the case. 00's
`delivery/ci-cd` requirement "A docs-only change skips the build and the unit tests" names `docs/` among the docs paths
and would turn false, with no test or `make specs` to notice, so this change modifies it whole: `docs/` but
`docs/ADOPTING.md`, and the scenario "The adoption guide" held by task 1.1's case (00's design, "Effects on later
changes"). The delta needs 00 archived first. The two other places 00 writes the docs list, the comment at the head of
`ci.yml` and AGENTS.md "Writing Tests" item 5, name `docs/ADOPTING.md` as code in the same task; no job or trigger of
`ci.yml` changes.

- *Rejected:* `grep` checks in the tasks only. They prove the guide once, at this change; the tests keep proving it
  while 02's table and commands and 01's exports move.

### D8. The changelog is dated in the archive pull request (AGENTS.md "Feature lifecycle", step 6)

The date is the release's, known only after the owner's release: the day GitHub published the release of `v0.1.0`
(`gh release view v0.1.0 --json publishedAt`, in UTC). CD tags with a lightweight tag on the merge commit, which may
be older than the dispatch, so the merge commit's date is not it. The archive pull request of this change replaces
`## Unreleased` with `## v0.1.0 — <date>` (keeping the entries earlier changes added under it) and puts a fresh
`## Unreleased` with the five empty groups above it; `test_release_docs.py` checks the format and the Workflow
follow-up compares the date with the release's. The pull request of this change opens with `Closes MAX-16`; the
archive pull request with `Part of MAX-16` (docs/WORKFLOW.md, step 9), so the issue is Done at the merge and the 🖐
release follows the same day.

### D9. M3 is the owner's, in each repository (ARCHITECTURE D6, §11)

The six adoptions are M3 issues the owner plans in each repository, with their issues on that repository's board, in
D6's order: leikom-sdk, idwell-sdk, post-dualezustellung-sdk (OQ-6), leikom-rpa, hausmeister (Scalingo now, Railway
after its move), Georgesbar (`uvx`, Deploybase, made-here). They are no task of this change, so its archive waits on
none of them; the hand-back section of tasks.md names them.

### D10. What a `python` try imports: v0.1.0's public API for tries (the owner's decisions; 02's Q4)

A repository's try imports from `keyrotator` itself, and only these eight names, which 01 exports from
`keyrotator/__init__.py` (01 `core/safety`, "A repository's own try imports its helpers from the package", proven by
01's `test_package.py::test_a_repository_s_try_imports_its_helpers_from_keyrotator`; their behaviour is 01's
`core/safety` and the key tool's). `Answer` is the eighth, also the owner's decision: it is the type `ask` answers and
`refused` and `said` take, and a consumer's test builds one as the answer of its fake `ask`.

| Name | What a try uses it for |
|---|---|
| `Failure(message)` | what went wrong, in a sentence that names no value; raised to refuse the key |
| `Answer` | what `ask` answers: `status` (`None` where nothing answered), `body` (the fields of a JSON object) and `headers`; what `refused` and `said` take, and what a consumer's fake `ask` answers |
| `secure(base, hosts=())` | the base URL a file names, rebuilt from its host and path; refused unless https without a user, and outside `hosts` where the table names them |
| `ask(url, headers, form=None, *, body=None, method=None)` | one request, answered as an `Answer`; it follows no redirect and sends `User-Agent: keyrotator`. 01 adds the keyword `opener`, which a try leaves at its default |
| `refused(answer, what)` | the `Failure` for no answer or a wrong status: `<what> did not answer` or `<what> answers <status>` |
| `basic(user, password)` | the value of a Basic `Authorization` header |
| `said(answer)` | the OAuth error word and Microsoft's error numbers of a refused token request, which name no value |
| `soon(expires, warning_days)` | the warning to add once the date a service ends a credential at is fewer than `warning_days` away; empty otherwise (01's `test_safety.py::test_soon_warns_within_the_days_it_is_given`) |

How a try reaches HTTP: it calls `ask` directly, the real request through the no-redirect opener; nothing hands it a
seam. keyrotator's own tests never patch it: `test_adopting.py` only resolves the guide's imports. A consumer tests its
try in its own `test_key_tries.py` by replacing `ask` in the try's module (D6, step 3), since the name a try module
bound at import is the one it calls. `soon` takes the warning from its caller, because 02 hands a `python` try only its
roles and the table's `args` (02 `core/table`, "A table may name Python of the repository"; 02's Q4): the try passes a
literal or an `args` entry of its table line (`args = { warning_days = 14 }`); `[settings] expiry_warning_days` does
not reach it. The key tool's `status(url, header, secret)` becomes `ask(url, {header: secret}).status`. Every other
helper of the key tool's module (`run`, `by_hand`, `shared`, `beside_of`, `age_days`, `confirmed`, `terminal_only`, …)
is not part of the API: the table says what `shared`, `beside_of` and `by_hand` said, and what hausmeister's providers
ran is a built-in of 05 to 08.

Any other name under `keyrotator.safety` may change without a `!`; these eight change only with one, as
ARCHITECTURE §2's contract does. The guide shows them in step 3 with `tool.status`'s replacement, and
`test_every_import_the_guide_shows_resolves` holds them, not `test_every_key_tool_name_has_a_row`: they are no names
of a table, and running the import proves more than a row would.

- *Rejected:* declaring `keyrotator.safety` public: it holds `Runner`, `Tries`, `terminal_only` and the constants,
  which would then all be contract. *Rejected:* letting consumers copy the helpers: six copies of `secure` is the
  drift keyrotator exists to end. *Rejected:* keeping `Answer` private and letting a consumer's test build its own
  answer: `refused` and `said` read its fields, so a stand-in type would have to copy them and drift with them.

### D11. The guide names no consumer's value, checked by an allowlist (ARCHITECTURE preamble, D2)

The guide is written from the consumers' tables, which hold tenant hosts, the key tool's OpenRouter workspace and its
keychain item. `test_the_guide_names_no_consumer_value` holds the whole guide, prose and code alike, to an allowlist:

- **Hosts.** Every URL's host, every entry of a `hosts` array, and every bare word shaped like a domain (labels of
  letters, digits and hyphens joined by dots, the last one of the top-level labels `com`, `net`, `org`, `io`, `ai`,
  `app`, `dev`, `tech`, `cloud`, `at`, `de` or `eu`) is `github.com`, `example.com` or a subdomain of `example.com`.
  The list leaves out the file suffixes the guide names (`toml`, `py`, `md`, `yml`, `json`, `ci`, `cd`, `test`, `v1`),
  so `keyrotator.toml` and `env.example.github.ci` are no hosts; a host under another top-level label is left to
  review.
- **Names.** In the TOML block, `connections.<n>.workspace`, `connections.<n>.keychain.service`, `guardrails.<n>.name`
  and `settings.name` begin with `example`. In a code span or a line of any other fenced block, so is every quoted
  value after `workspace =`, after `service =` inside `keychain = { … }`, after `name =` outside `header = { … }`, and
  the word after `-s` of a `security` command.
- **Other.** No e-mail address outside `example.com` (an address needs a letter top-level label, so a pin
  `…keyrotator@v0.1.0` is none); no string starting `/Users/`, `/home/` or `/opt/` (01's local-path prefixes).

A host the guide needs later is added to the allowlist in the pull request that needs it, with its reason. The test
runs its checker on synthetic texts too: a URL of `tenant.example.org`, that host bare in a sentence, and a code span
`workspace = "acme"`, each failing naming the host or the field. A workspace or keychain name written bare in a
sentence, outside any code span, is not caught: it has no shape a test can tell from a word, and review reads for it.

- *Rejected:* reusing 01's list from `test_the_package_holds_no_owner_s_constant_or_local_path`. That list holds the
  constants' names (`OPENROUTER_WORKSPACE`, …), which the mapping table must name on its left side.
- *Rejected:* a list of the consumers' hosts and items in the test. The test is public too: it would publish the
  values it guards, and a leak can only be removed by rewriting history.
- *Rejected:* every dotted word as a host. Module paths (`scripts.key_tries`, `keyrotator.safety`) and file names fill
  the guide, and a check that fails on them is switched off rather than read.

### D12. A consumer reads its own table with `tomllib`; no ninth public name (the owner's decision, 2026-12-20)

An adopter's `test_key_tries.py` also holds its table to the repository's own safety facts, which `keyrotator lint`
cannot know. leikom-sdk's `TestTheTestTenant` checks that the hosts a key is tried at equal its tenant guard's, that
production's `.env` is no place, and that every template names the test tenant. Such tests read `KEYS`, `PLACES` and
`ALLOWED_HOSTS` of `scripts/rotate_keys.py`, which step 6 deletes, and `key_tool.assignments`, `template_of` and
`value`, which D10 leaves out of the API. After adoption a check of this kind reads `keyrotator.toml` with `tomllib`,
whose format (02 `core/table`) is the contract, and the templates with the repository's own parser; a helper it still
needs comes from the eight names of D10 (`secure`). Step 3 of the guide says so in its third bullet (D6; task 1.4), and
its drop bullet names only the checks `keyrotator lint` and the table's rules cover.

- *Rejected:* a public read-only table loader. It would be a ninth name of D10 and of 01's exports, where the table's
  format already is the contract.
- *Rejected:* dropping such checks with the rest. They keep production hosts and files out of rotation and tries.

### External calls (the owner's steps and task 2.1's check; no test reaches a network host)

| Step | Call | Source |
|---|---|---|
| Check the version | `uv run cz bump --get-next --yes < /dev/null` on an up-to-date `main` | commitizen (D2); no host |
| Enable releases | `make github-env-repository` (11), which runs `gh variable set RELEASES_ENABLED` with the value on stdin; or the repository's settings | VENDOR-FACTS §7 `gh variable set` |
| Cut the release | the Actions tab's "Run workflow" on `CD`, branch `main` | `cd.yml` `workflow_dispatch` |
| Check the assets and the tag | `gh release view v0.1.0 --json assets,publishedAt`; `git ls-remote origin refs/tags/v0.1.0` | https://cli.github.com/manual/gh_release_view (a person's check; no code of the package calls it) |
| Prove the installs | `git init`, then `uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator targets`; `uv add --dev git+https://github.com/maxhoheiser/keyrotator --tag v0.1.0` | uv documentation (D4) |
| Prove the tag's version before the tag (task 2.1) | `uv add --dev git+file://<scratch clone> --tag <throwaway tag>` in a scratch project; the tag exists only in the clone; uv resolves the dependencies and hatchling and hatch-vcs from PyPI | uv documentation (D4) |

### Libraries

- commitizen `cz bump --get-next --yes`, `cz changelog <tag> --dry-run`, and `bump_pattern` read against subject and
  body: context7 `/commitizen-tools/commitizen`; the behaviour this change relies on is proven by
  `test_release_version.py` and, on `main`, by task 4.1.
- uv's git sources and `uvx --from`: context7 `/astral-sh/uv` (D4).
- hatch-vcs through setuptools-scm: a build at a tag's commit with a clean tree is versioned `{tag}`; a distance or a
  changed tree adds a `.devN` part and a local part (context7 `/pypa/setuptools-scm`, `docs/usage.md`, "Default
  versioning scheme"). So assets named `0.1.0` and no more were built at the tagged commit (task 4.4).
- 02's table loader, `keyrotator --help` and `keyrotator.cli.main(argv, *, seams)` (02 `core/cli`) for the README and
  guide tests; 01's exports (D10) for the import test.

## Risks / Trade-offs

- [commitizen computes another first version than D2 says] → `test_release_version.py` fails in this change's pull
  request, before the variable is set.
- [A `!` reaches `main` before the release, in a title or a body line] → task 4.1's `cz bump --get-next` prints
  `1.0.0`: the owner stops before setting the variable, and nothing is tagged while the hold stands. No fix exists
  within this change's decisions: a revert leaves the commit in the history commitizen reads back to the root. Every
  way out (for example a baseline tag on that commit, or a first release under `major_version_zero = true`) is a new
  decision with its decision-log entry and its own check of what commitizen then derives, planned at that time.
- [01 merges without exporting the eight names of D10] → `test_every_import_the_guide_shows_resolves` fails; task 1.3
  is **Blocked:** naming 01 until 01 exports them.
- [The README or the guide drifts from 02's table or commands, 04's migration, or 02's fixture] → both are tested
  against the package and the fixture, and the guide's step texts against the words 04 and 02 hand over (D5, D7).
- [The guide names a consumer's value] → the allowlist test fails before the merge for a host in any form and for a
  name in code (D11); a name in plain prose is left to review.
- [The tag's README describes a status the archive changes later] → only `CHANGELOG.md` changes after the tag; the README
  names `v0.1.0`, which is true from the tag on.
- [A consumer's PEM value loses its final line break in a GitHub secret (OQ-6)] → stated in the guide; answered in
  post-dualezustellung-sdk's adoption.
- [An adopter replaces `keyrotator.ask` in its try's tests and the fake never runs] → the guide says to replace it in
  the try's own module and why (D6, step 3).

## Migration Plan

1. This change's pull request merges (`Docs:`); CI is green.
2. 🖐 The owner's checks, `cz bump --get-next` printing `0.1.0` among them (4.1), `RELEASES_ENABLED=true` (4.2), the
   dispatch (4.3); CD cuts `v0.1.0`.
3. 🖐 The assets, the tag, the two installs and the notes (4.4–4.6).
4. The archive pull request dates `CHANGELOG.md` with the release's day.

Rollback before the tag: unset the variable. After the tag: a tag is never moved (`cd.yml`); a fault is fixed by a
`Fix:` merge, which CD releases as `v0.1.1`.

## Open Questions

- **OQ-6** (ARCHITECTURE §12): documented in the guide (D6), answered in post-dualezustellung-sdk's adoption.
- None new. 02's Q4 is answered by the owner (D10), `Answer` included.
