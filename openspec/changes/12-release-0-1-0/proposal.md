## Why

Every adoption pins a tag (ARCHITECTURE §10, §11), and none exists: `cd.yml` holds every release while the repository
variable `RELEASES_ENABLED` is not `true`, and the README says "Status: planned … nothing is released yet". The six
adoptions of milestone M3 (D6: leikom-sdk, idwell-sdk, post-dualezustellung-sdk, leikom-rpa, hausmeister, Georgesbar)
wait for `v0.1.0` and for a way to get there: each repository holds the key tool's 2,993-line `scripts/key_tool.py`, its
`tests/unit/test_key_tool.py` (174 tests) and `test_key_table.py`, and a table in Python (`scripts/rotate_keys.py`, 95
to 1,928 lines), and nothing says how a `Place`, a `Key`, a `ByHand` or an `OpenRouterKey` line becomes TOML, which
files go, what happens to the ledger, or what a repository's own `tests/unit/test_key_tries.py` keeps once the modules
it imports are deleted. The definition of done of `v0.1.0` (the Linear planning document §2) asks for the tag, a green
live run, the smallest consumer's table in TOML with nothing left in Python (the owner decided the neutral worked table
meets it), and `uvx --from git+…@v0.1.0 keyrotator targets` working in an empty directory with a table. A Python try
(post-dualezustellung-sdk's, leikom-rpa's) still has to import something once `scripts/key_tool.py` is gone: 02 asked
which helpers (its Q4), and the owner decided for this change. And ARCHITECTURE §10 names the dependency as a direct
reference (`keyrotator @ git+…@vX.Y.Z`) where the README and `tests/unit/test_release_docs.py` pin a uv source with a
`tag`: the two disagree.

Board step **12** (`12-release-0-1-0`, Linear **MAX-16** "12 · Release 0.1.0", milestone **M2 Release**). It depends on
**03** (MAX-7), **04** (MAX-8), **09** (MAX-9), **10** (MAX-15, with its green runs recorded) and **11** (MAX-14) on
`main`, and through them on 00, 01, 02 and 05–08; 01 must export the eight names of design.md D10, and 00 must be
archived, since this change modifies its `delivery/ci-cd`. It unblocks M3, whose
six adoptions are issues the owner plans in their own repositories.

## What Changes

- `README.md`: the status names `v0.1.0`; three install lines, `uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0
  keyrotator` for a repository without Python, and for one with Python `uv add --dev
  git+https://github.com/maxhoheiser/keyrotator --tag v0.1.0` with the `[tool.uv.sources] keyrotator = { git = …,
  tag = "v0.1.0" }` it writes; a `## Usage` section: `keyrotator.toml` at the root of a git checkout or where
  `KEYROTATOR_ROOT` names one, every command in one line, a `python` reference needs `uv run`, nothing is ever printed
  of a key, `keyrotator lint` in CI, and a link to the adoption guide. The `## Releases` section stays.
- `docs/ADOPTING.md`: from the key tool to keyrotator in eight steps: pin the tag; save the old table's `targets` and
  `envs`, then write `keyrotator.toml` from `scripts/rotate_keys.py` with `[settings] name` and a mapping of every name
  of the key tool's table and a worked table (02's neutral fixture `example-sdk.toml`, the smallest consumer's shape);
  move the tries, a try TOML cannot say into `scripts/key_tries.py` importing `Failure`, `Answer`, `secure`, `refused`,
  `basic`, `said`, `soon` and `ask` from `keyrotator`, with what `test_key_tries.py` keeps, what it drops, how it
  rewrites its own checks of the table against `keyrotator.toml` read with `tomllib` (no ninth public name), and how it
  fakes `ask`; replace the `make keys-*` targets; run `keyrotator lint` in CI as a required check; delete
  `scripts/key_tool.py`, `scripts/rotate_keys.py`, `tests/unit/test_key_tool.py` and `tests/unit/test_key_table.py`;
  prove the result against the saved output; let the ledger migrate as 04 does it (`list` shows every key `PENDING`
  and writes nothing; the first save, usually `verify all`, writes version 2 and keeps the key tool's file as
  `<ledger>.v1`; rollback is `mv <ledger>.v1 <ledger>`; the key tool is not run again). Also what 02 renamed or
  dropped, the limits (Python under `uv run` and from the main checkout, the steps' table against `lint`'s working
  tree, the tag bump by hand, OQ-6's line break), and where a repository without the key tool starts.
- The eight names a `python` try imports become v0.1.0's public API for tries (the owner's decisions, answering 02's
  Q4, `Answer` the eighth); 01 exports them from `keyrotator/__init__.py`.
- `tests/unit/test_adopting.py`: the guide's opening, steps, mapping rows, renames, step texts (the table's place and
  name, the try's helpers and tests, the ledger) and limits are there; its worked table is 02's fixture, loads, and
  `keyrotator targets` and `envs` list it; every import it shows resolves to exactly the eight names; every command and
  `make keys-*` target it names exists; it names no host but `github.com` and `example.com` (in a URL or bare), no
  workspace, keychain item or table name in code outside `example…`, no e-mail address and no local path.
  `docs/ADOPTING.md` therefore counts as code for the docs-only gate (`scripts/ci/classify-changes.sh`,
  `tests/unit/test_classify_changes.py`), and 00's requirement on that gate names it as the one file of `docs/` that
  is code.
- `tests/unit/test_release_version.py`: commitizen with this repository's configuration, in a git repository under
  `tmp_path`, derives `0.1.0` from merged titles with a `Feature:` and no tag, `1.0.0` once a `!` is among them, and
  nothing from `Docs:` and `Chore:` alone; the first notes list every `Feature`, `Fix`, `Perf` and `Security` subject.
- `tests/unit/test_ci_workflows.py`: the release hold is pinned by running CD's version step with the variable unset.
  `tests/unit/test_release_docs.py`: the README's three install lines, every command, the table's place, Python under
  `uv run` and the guide's link.
- `docs/ARCHITECTURE.md` §10 takes the uv source form, with its §13 decision-log row; §12 OQ-6 points to the guide.
  `docs/TESTING.md` §1 names `test_adopting.py`, `test_release_docs.py` and `test_release_version.py` among the
  harness tests that read tracked files.
- 🖐 The release: the owner checks the dependencies, 10's green runs and the CI run of the merge commit, runs `uv run cz
  bump --get-next --yes` on `main` and sees `0.1.0`, sets `RELEASES_ENABLED` to `true`, dispatches CD on `main`; CD cuts
  `v0.1.0` on the merge commit of this change with the wheel and the sdist. The owner checks the assets and the tag,
  proves the two installs (the `uvx` one in a fresh `git init` directory) and completes the notes.
- The archive pull request turns `## Unreleased` of `CHANGELOG.md` into `## v0.1.0 — <date>`, the day the release was
  published, and opens a fresh `## Unreleased` above it.
- Not **BREAKING**: nothing is released yet, so no consumer pins anything this changes; no title carries `!`.

## Capabilities

### New Capabilities
- `delivery/releases`: how keyrotator is released and installed: a tag and a GitHub release only, never PyPI; the hold
  until releases are enabled; `v0.1.0` as the first version; only code a green CI run tested; the tag pushed only while
  its commit heads `main`; the installed wheel's version; the README's installs and usage; the adoption guide, the names
  a Python try imports, how a repository tests its own try and the guide's freedom from consumers' values; the dated
  changelog section; the two installs working at the tag.

### Modified Capabilities
- `delivery/ci-cd` (00): "A docs-only change skips the build and the unit tests" lists `docs/` but `docs/ADOPTING.md`
  among the docs paths, with a scenario for a pull request that changes only the guide.

## Impact

- New: `docs/ADOPTING.md`, `tests/unit/test_adopting.py`, `tests/unit/test_release_version.py`. Changed: `README.md`,
  `scripts/ci/classify-changes.sh`, `tests/unit/test_classify_changes.py`, `tests/unit/test_ci_workflows.py`,
  `tests/unit/test_release_docs.py`, `docs/ARCHITECTURE.md` §10, §12 and §13, `docs/TESTING.md` §1, `AGENTS.md`
  (Project Documents, "Writing Tests" item 5), the comment at the head of `ci.yml`, and in the archive pull request
  `CHANGELOG.md`. Unchanged: every module of `keyrotator/` (the eight exports are 01's), `cd.yml`, the jobs and
  triggers of `ci.yml`, `pyproject.toml`.
- Public API: `Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon(expires, warning_days)` and `ask`,
  imported from `keyrotator`, are the contract of a `python` try from `v0.1.0` on; changing one takes a `!` release.
- External systems: GitHub alone, by the owner: the repository variable `RELEASES_ENABLED` (set to `true` once and for
  good), one CD dispatch, the tag and the release; `uvx` and `uv` installing from `github.com/maxhoheiser/keyrotator` in
  the 🖐 checks. Task 2.1's check before any tag runs in a scratch directory, and its `uv add` resolves keyrotator's
  dependencies and its build backend (hatchling, hatch-vcs) from PyPI. No test reaches a network host.
- After the release every releasable merge to `main` is released at once: `Feature:` a minor version, `Fix:`, `Perf:`
  and `Security:` a patch version, a `!` after one of these four a major version.
- Open questions: **OQ-6** (ARCHITECTURE §12) is documented here, not answered; post-dualezustellung-sdk's adoption
  answers it. None of OQ-1 to OQ-5 and OQ-7 is touched; this change waits for their changes. 02's Q4 (what a Python
  try imports) is answered by the owner (design.md D10).
- Linear: the pull request opens with `Closes MAX-16`; the archive pull request with `Part of MAX-16`.
