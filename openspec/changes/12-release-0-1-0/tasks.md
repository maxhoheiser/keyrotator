# Tasks

Every task needs 03, 04, 09, 10 and 11 on `main` (and so 00, 01, 02, 05–08), and 00 archived, since
`specs/delivery/ci-cd/spec.md` modifies its requirement (design.md D7). Sections 1–3 are one pull request, titled
`Docs: …` and opening with `Closes MAX-16`; its last task is the gate (3.3). Section 4 follows its merge, is the
owner's and changes no file (design.md D1). The gate of every task: `make lint && uv run pytest tests/unit -q && make
specs`.

**Dependency on 01:** the guide's Python try imports `Failure`, `Answer`, `secure`, `refused`, `basic`, `said`, `soon`
and `ask` from `keyrotator` (design.md D10), so 01 exports all eight from `keyrotator/__init__.py` (01 `core/safety`, "A
repository's own try imports its helpers from the package"; 01's
`tests/unit/test_package.py::test_a_repository_s_try_imports_its_helpers_from_keyrotator`). Where 01 merged without
them, task 1.3 is **Blocked:** naming 01 until it exports them.

## 1. The adoption guide

- [ ] 1.1 `scripts/ci/classify-changes.sh`: `docs/ADOPTING.md` is code, matched before `docs/*`, and its comment names
      the test that reads it (design.md D7). `tests/unit/test_classify_changes.py` gains the case: `docs/ADOPTING.md`
      joins `CODE_PATHS`, so a pull request that changes only it sets `code=true`, and `docs/TESTING.md` joins
      `DOCS_PATHS`, so one that changes only it still sets `code=false`. The docs list in the comment at the head of
      `.github/workflows/ci.yml` reads `docs/` but `docs/ADOPTING.md`, with no job or trigger changed, and `AGENTS.md`
      "Writing Tests" item 5 names `docs/ADOPTING.md` as code because `test_adopting.py` reads it.
      Verify: `uv run pytest tests/unit/test_classify_changes.py tests/unit/test_ci_workflows.py -q`, with
      `test_a_code_path_alone_runs_everything[docs/ADOPTING.md]` and
      `test_a_docs_path_alone_skips_the_two_jobs[docs/TESTING.md]` among the cases it runs; `grep -n ADOPTING
      .github/workflows/ci.yml AGENTS.md` finds the comment and item 5; `git diff main -- .github/workflows/ci.yml`
      changes comment lines alone.
- [ ] 1.2 Write `docs/ADOPTING.md` as design.md D6 lays it out: the opening paragraph with the line for a repository
      without the key tool (steps 6 and 8 skipped, and the saving and comparison of steps 2 and 7); the eight steps
      under `## <n>. <title>`; step 2 with the table's place and `[settings] name`; step 3 with the try imports as D10
      gives them (one fenced `python` block with the eight names, `soon(expires, warning_days)` and `ask(url, {header:
      secret}).status`) and the paragraph on `tests/unit/test_key_tries.py` (what it keeps from `scripts.key_tries`,
      what goes to `keyrotator lint` and is dropped with `key_tool.main`, and replacing `ask` in the try's own module);
      step 8 as 04 writes the migration (`PENDING` until `verify all` or `cycle`, version 2 and `<ledger>.v1` at the
      first save, `rotate` naming the pending keys, `mv <ledger>.v1 <ledger>`); `## From the key tool to
      keyrotator.toml` with every row of D6's mapping; `## A worked table` (02's fixture, copied whole); `## Renamed or
      dropped` with every rename of D6; `## Limits` with its four items. Add `tests/unit/test_adopting.py`, reading the
      guide as D7's table says: `test_the_steps_are_in_order` (the eight headings, and the opening paragraph's
      "without the key tool" with steps 2, 6, 7 and 8), `test_the_guide_says_where_the_table_lives` (the root of a git
      checkout, `KEYROTATOR_ROOT` and `[settings] name` in step 2), `test_step_3_states_the_helpers`,
      `test_step_3_says_how_a_try_is_tested`, `test_every_key_tool_name_has_a_row` (D6's list of first-cell names, with
      its synthetic missing row), `test_every_rename_is_listed`, `test_the_ledger_migration_is_stated_as_04_writes_it`,
      `test_each_limit_is_stated` and `test_the_guide_names_no_consumer_value` (D11's allowlist, and three synthetic
      alterations: a URL of `tenant.example.org`, that host bare in a sentence, and a code span `workspace = "acme"`,
      each failing naming the host or the field). `AGENTS.md` "Project Documents" gains the guide's row.
      `docs/TESTING.md` §1: the harness tests that read tracked files name `test_adopting.py` and
      `test_release_docs.py` beside `test_ci_workflows.py` and `test_own_keys.py`, and the commands they run gain
      keyrotator's `envs` and `--help`.
      Verify: `uv run pytest tests/unit/test_adopting.py -q`; `uv run pre-commit run --all-files`; `grep -nE
      '/Users/|/home/|/opt/' docs/ADOPTING.md` prints nothing; `grep -n 'test_adopting.py' docs/TESTING.md` finds §1's
      line.
- [ ] 1.3 Add to `tests/unit/test_adopting.py` the tests that run the package against the guide:
      `test_the_worked_table_is_the_fixture` (the `toml` block equals `tests/unit/fixtures/tables/example-sdk.toml`),
      `test_the_example_table_is_listed` (the block alone under `tmp_path`, `KEYROTATOR_ROOT` and `KEYROTATOR_CONFIG`
      set there, `keyrotator targets` and `envs` run in process through `keyrotator.cli.main(argv, seams=…)` with
      fakes: both exit 0, the shared token in its three files and the review key in its one, the four places),
      `test_every_import_the_guide_shows_resolves` (each `from keyrotator import` line of a `python` block executed: it
      succeeds, the names are exactly the eight of D10, and a synthetic line naming a name the package lacks fails
      naming it) and `test_every_command_the_guide_names_exists` (the guide's commands and `make keys-*` words, read as
      D7 says, against the non-empty list from the one barred word of the usage line `keyrotator --help` prints; a
      synthetic unknown command caught, and `keyrotator --help`, `keyrotator <command>` and `make keys-*` in a code span
      counting as none). Needs 01's exports (dependency note above).
      Verify: `uv run pytest tests/unit/test_adopting.py -q`.
- [ ] 1.4 Step 3 of `docs/ADOPTING.md` gets its third bullet (design.md D6 and D12, the owner's decision of
      2026-12-20): a repository's own checks of its table (a try's `hosts` equal the repository's guard, no place names
      the production file, the templates name the test tenant) are rewritten against `keyrotator.toml` read with
      `tomllib` and against the templates read with the repository's own parser, and a helper they still need comes
      from the eight public names; the drop bullet's "checks of the table" names only what `keyrotator lint` and the
      table's rules cover. `test_step_3_says_how_a_try_is_tested` also asserts the third bullet: `tomllib`,
      `keyrotator.toml` and the repository's own parser in the text of step 3.
      Verify: `uv run pytest tests/unit/test_adopting.py -q -k step_3`; removing the third bullet, tried and
      reverted, makes `test_step_3_says_how_a_try_is_tested` fail.

## 2. The README and the architecture

- [ ] 2.1 `README.md` (design.md D5): the status line names `v0.1.0`; the three install lines (`uvx`, `uv add --dev …
      --tag v0.1.0` and the `[tool.uv.sources]` snippet it writes); a `## Usage` section with the table's place (the
      root of a git checkout, or where `KEYROTATOR_ROOT` names one), one list item per command starting with the code
      span `keyrotator <command>`, the `python` reference under `uv run keyrotator`, the rule that no key is shown,
      `keyrotator lint` for CI, and the link to `docs/ADOPTING.md`. `tests/unit/test_release_docs.py`: `README_TAGS`
      gains the `uv add --dev` line, and `test_readme_pins_a_documented_tag` is parametrized over `[0, 1, 2]` with the
      ids `uv source`, `uvx` and `uv add`; add `test_readme_names_every_command` (against the non-empty list from the
      usage line `keyrotator --help` prints, read as design.md D7 says, and a synthetic README missing one command
      caught) and `test_readme_usage_names_the_table_python_and_the_guide`.
      Verify: `uv run pytest tests/unit/test_release_docs.py -q` runs three cases of
      `test_readme_pins_a_documented_tag`; and, outside the checkout, D4's reading before any tag (uv resolves the
      dependencies and the build backend from PyPI): `git clone <this checkout> <scratch>/kr`, `git -C <scratch>/kr tag
      v0.0.99` (that clone only, never pushed), then in a fresh project under `<scratch>` `uv init`, `uv add --dev
      git+file://<scratch>/kr --tag v0.0.99` and `uv run python -c "import keyrotator; print(keyrotator.__version__)"`
      print `0.0.99`.
- [ ] 2.2 `docs/ARCHITECTURE.md` §10: a Python repository pins the tag as a uv source in its dev group (design.md D4),
      the form the README shows; §12 OQ-6: "documented in docs/ADOPTING.md (Limits); answered in
      post-dualezustellung-sdk's adoption"; §13 gains the row: the date of this pull request, `12-release-0-1-0`, §10,
      "a uv source with a tag replaces the direct reference", and D4's reason (what `uv add --dev … --tag` writes; the
      tag stands as a field; the README's test already pins it).
      Verify: `grep -n 'tool.uv.sources' docs/ARCHITECTURE.md` shows §10's form; `grep -n 'keyrotator @ git+'
      docs/ARCHITECTURE.md` prints nothing; `grep -n '12-release-0-1-0' docs/ARCHITECTURE.md` shows the §13 row.

## 3. The release, pinned before it happens

- [ ] 3.1 Add `tests/unit/test_release_version.py` (design.md D2): a git repository under `tmp_path` with this
      repository's `pyproject.toml`, empty commits with fixed titles, no tag, the `cz` of the running environment, no
      network. `test_features_and_fixes_since_the_bootstrap_make_0_1_0` (`Chore:`, `Feature:`, `Fix:`, `Perf:`,
      `Security:`, `Docs:` → `0.1.0`), `test_a_breaking_title_skips_to_1_0_0` (`Feature!:` added → `1.0.0`),
      `test_housekeeping_alone_releases_nothing` (`Chore:` and `Docs:` → exit 21), and
      `test_the_first_notes_list_every_releasable_subject` (`cz changelog v0.1.0 --dry-run` after a local tag lists the
      `Feature:`, `Fix:`, `Perf:` and `Security:` subjects under their groups and no `Docs:` or `Chore:` one).
      `docs/TESTING.md` §1 names `test_release_version.py` among the harness tests, and `cz` among the commands they
      run (design.md D7).
      Verify: `uv run pytest tests/unit/test_release_version.py -q`; `grep -n 'test_release_version.py'
      docs/TESTING.md` finds §1's line.
- [ ] 3.2 Add `test_the_version_step_holds_while_releases_are_not_enabled` to `tests/unit/test_ci_workflows.py`: CD's
      `Determine release version` step run with `run_step` and `RELEASES_ENABLED` empty prints the hold line, exits 0
      and writes no output. Verify: `uv run pytest tests/unit/test_ci_workflows.py -q`.
- [ ] 3.3 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green.

## 4. The release (🖐, the owner's, after the merge of sections 1–3)

- [ ] 4.1 🖐 Before the variable: 03, 04, 09, 10 and 11 are merged; TESTING §3 holds 10's dated green live run (`grep -n
      'ran green' docs/TESTING.md`); the CI run of this change's merge commit is green; in the main checkout on an
      up-to-date `main`, `uv run cz bump --get-next --yes < /dev/null` prints `0.1.0`. Anything else: stop here and set
      nothing (design.md Risks).
- [ ] 4.2 🖐 Set the repository variable `RELEASES_ENABLED` to `true`: the line in `.env.github.repository` filled and
      `make github-env-repository` (11), or the repository's settings.
- [ ] 4.3 🖐 Run the workflow `CD` on `main` from the Actions tab. Its log shows `Release candidate: v0.1.0`, the proof's
      line that the code was tested, the installed wheel's `keyrotator 0.1.0 imports from the installed wheel`, and the
      release created.
- [ ] 4.4 🖐 `gh release view v0.1.0 --json assets --jq '.assets[].name'` lists exactly
      `keyrotator-0.1.0-py3-none-any.whl` and `keyrotator-0.1.0.tar.gz`: a version with no `.dev` and no local part,
      which hatch-vcs gives only to a build at the tag's commit with a clean tree (design.md, Libraries); and `git
      ls-remote origin refs/tags/v0.1.0` names the merge commit of this change, the commit 4.3's log names as tested.
- [ ] 4.5 🖐 In a new empty directory: `git init`, the guide's worked table written as `keyrotator.toml`, then `uvx
      --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator targets` exits 0 and lists its keys. In a
      scratch project, `uv add --dev git+https://github.com/maxhoheiser/keyrotator --tag v0.1.0` and `uv run python -c
      "import keyrotator; print(keyrotator.__version__)"` print `0.1.0`.
- [ ] 4.6 🖐 Complete the release notes on GitHub with one paragraph that names the README's installs and
      `docs/ADOPTING.md`.

## Hand-back

- Section 4 is the owner's; the implementer names its six 🖐 tasks and MAX-16 ("set In Review") in the hand-back.
- The six adoptions are M3 issues the owner plans in each repository, in ARCHITECTURE D6's order (design.md D9):
  leikom-sdk, idwell-sdk, post-dualezustellung-sdk, leikom-rpa, hausmeister, Georgesbar. Nothing is planned from this
  repository, and the archive waits on none of them.

## Workflow follow-up

- The archive pull request, from `main` after section 4, opens with `Part of MAX-16`: it replaces `## Unreleased` of
  `CHANGELOG.md` with `## v0.1.0 — <date>`, `<date>` the day the release was published (design.md D8), keeping the
  entries under it, and puts a fresh `## Unreleased` with the five empty groups above it. Verify: `uv run pytest
  tests/unit/test_release_docs.py -q`; `test "$(gh release view v0.1.0 --json publishedAt --jq '.publishedAt[:10]')" =
  "$(sed -nE 's/^## v0\.1\.0 — ([0-9]{4}-[0-9]{2}-[0-9]{2})$/\1/p' CHANGELOG.md)"` exits 0.
- Archive the change with `/openspec-archive-change 12-release-0-1-0` in that pull request. The same pull request adds
  the third bullet of task 1.4 to the scenario "The try's tests are stated" of `delivery/releases` in
  `openspec/specs/` (the owner's decision of 2026-12-20, design.md D12).

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| delivery/releases: A release is a tag and a GitHub release, never PyPI | The release workflow publishes nowhere else | `tests/unit/test_ci_workflows.py::test_the_release_never_publishes_to_pypi` | bootstrap |
| delivery/releases: A release is a tag and a GitHub release, never PyPI | The release carries both distributions | `gh release view v0.1.0 --json assets --jq '.assets[].name'` lists exactly the wheel and the sdist of version `0.1.0` with no `.dev` or local part, and `git ls-remote origin refs/tags/v0.1.0` names this change's merge commit | 4.4 |
| delivery/releases: Releases are held until they are enabled | A merge before the first release tags nothing | `tests/unit/test_ci_workflows.py::test_the_version_step_holds_while_releases_are_not_enabled` | 3.2 |
| delivery/releases: The first release is v0.1.0 | Features and fixes since the bootstrap make 0.1.0 | `tests/unit/test_release_version.py::test_features_and_fixes_since_the_bootstrap_make_0_1_0` | 3.1 |
| delivery/releases: The first release is v0.1.0 | A breaking title would skip to 1.0.0 | `tests/unit/test_release_version.py::test_a_breaking_title_skips_to_1_0_0` | 3.1 |
| delivery/releases: The first release is v0.1.0 | Housekeeping alone releases nothing | `tests/unit/test_release_version.py::test_housekeeping_alone_releases_nothing` | 3.1 |
| delivery/releases: The first release is v0.1.0 | The first notes list every releasable subject | `tests/unit/test_release_version.py::test_the_first_notes_list_every_releasable_subject` | 3.1 |
| delivery/releases: Only code a green CI run tested is released | A docs-only head is released on its tested parent's proof | `tests/unit/test_ci_workflows.py::test_the_proof_walks_from_a_docs_only_head_to_its_tested_parent` | bootstrap |
| delivery/releases: Only code a green CI run tested is released | An untested commit is refused | `tests/unit/test_ci_workflows.py::test_the_proof_refuses_a_commit_without_a_successful_run` (exit 1) and `::test_the_proof_runs_after_the_version_and_before_the_build` (nothing built) | bootstrap |
| delivery/releases: The tag is pushed only while its commit heads main | main moved on during the run | `tests/unit/test_ci_workflows.py::test_the_tag_step_hands_over_when_main_moved_on` (no tag, green, the newer commit) and `::test_the_tag_follows_the_check_and_the_release_follows_the_tag` (no release without the tag) | bootstrap |
| delivery/releases: The tag is pushed only while its commit heads main | A tag on another commit is never moved | `tests/unit/test_ci_workflows.py::test_the_tag_step_never_moves_a_tag` | bootstrap |
| delivery/releases: The installed wheel reports the release's version | The wheel is checked outside the checkout | `tests/unit/test_ci_workflows.py::test_the_release_checks_the_installed_wheel_outside_the_checkout` and `::test_the_tag_follows_the_check_and_the_release_follows_the_tag` (before the tag step) | bootstrap |
| delivery/releases: The README installs a released tag two ways | The README pins the first release | `tests/unit/test_release_docs.py::test_readme_pins_a_documented_tag` (three ids: `uv source`, `uvx`, `uv add`) | bootstrap, 2.1 |
| delivery/releases: The README installs a released tag two ways | No install by name | `tests/unit/test_release_docs.py::test_readme_never_offers_pypi` | bootstrap |
| delivery/releases: The README says how to run keyrotator | A command missing from the README is caught | `tests/unit/test_release_docs.py::test_readme_names_every_command` | 2.1 |
| delivery/releases: The README says how to run keyrotator | The table's place, Python and the guide | `tests/unit/test_release_docs.py::test_readme_usage_names_the_table_python_and_the_guide` | 2.1 |
| delivery/releases: The adoption guide walks the steps in order | The steps are there in order | `tests/unit/test_adopting.py::test_the_steps_are_in_order` (the headings and the opening paragraph) | 1.2 |
| delivery/releases: The guide maps every name of the key tool's table to TOML | A name without its row is caught | `tests/unit/test_adopting.py::test_every_key_tool_name_has_a_row` | 1.2 |
| delivery/releases: The guide names what a Python try imports | Every import the guide shows resolves | `tests/unit/test_adopting.py::test_every_import_the_guide_shows_resolves` | 1.3 |
| delivery/releases: The guide names what a Python try imports | The helpers are stated | `tests/unit/test_adopting.py::test_step_3_states_the_helpers` | 1.2 |
| delivery/releases: The guide says how a repository tests its own try | The try's tests are stated | `tests/unit/test_adopting.py::test_step_3_says_how_a_try_is_tested` (the third bullet from 1.4) | 1.2, 1.4 |
| delivery/releases: The guide lists what is renamed or dropped | Each rename is listed | `tests/unit/test_adopting.py::test_every_rename_is_listed` | 1.2 |
| delivery/releases: The guide's table loads and runs | The worked table is the fixture | `tests/unit/test_adopting.py::test_the_worked_table_is_the_fixture` | 1.3 |
| delivery/releases: The guide's table loads and runs | The example table is listed | `tests/unit/test_adopting.py::test_the_example_table_is_listed` | 1.3 |
| delivery/releases: The guide's table loads and runs | The table's place and name are stated | `tests/unit/test_adopting.py::test_the_guide_says_where_the_table_lives` | 1.2 |
| delivery/releases: The guide names only what exists | An unknown command is caught | `tests/unit/test_adopting.py::test_every_command_the_guide_names_exists` | 1.3 |
| delivery/releases: The guide states the ledger's migration as keyrotator does it | The migration is stated | `tests/unit/test_adopting.py::test_the_ledger_migration_is_stated_as_04_writes_it` | 1.2 |
| delivery/releases: The guide states its limits | Each limit is stated | `tests/unit/test_adopting.py::test_each_limit_is_stated` | 1.2 |
| delivery/releases: The guide names no consumer's value | A consumer's value is caught | `tests/unit/test_adopting.py::test_the_guide_names_no_consumer_value` | 1.2 |
| delivery/releases: The first release is dated in the changelog | The archive dates the section | `tests/unit/test_release_docs.py` (the format) and the Workflow follow-up's `test` comparing the heading's date with the release's `publishedAt` | Workflow follow-up |
| delivery/releases: The tag installs the way the README says | uvx runs the tag | `uvx --from git+https://github.com/maxhoheiser/keyrotator@v0.1.0 keyrotator targets` exits 0 in the `git init` directory of 4.5 | 4.5 |
| delivery/releases: The tag installs the way the README says | The uv source installs the tag | the scratch project of 4.5 prints `0.1.0` | 4.5 |
| delivery/releases: v0.1.0 follows a green live run | The record precedes the release | `grep -n 'ran green' docs/TESTING.md` shows the dated line | 4.1 |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | A file a harness test reads | `tests/unit/test_classify_changes.py::test_a_code_path_alone_runs_everything[.claude/settings.json]`, `[.dmux-hooks/pre_merge]` and `[.github/pull_request_template.md]` | 00 |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | The adoption guide | `tests/unit/test_classify_changes.py::test_a_code_path_alone_runs_everything[docs/ADOPTING.md]`; the comment at the head of `ci.yml` and AGENTS.md item 5 name the guide (`grep -n ADOPTING`) | 1.1 |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | A docs-only pull request | `tests/unit/test_classify_changes.py::test_a_docs_path_alone_skips_the_two_jobs` (`[docs/TESTING.md]` among its cases, 1.1) and `tests/unit/test_ci_workflows.py::test_the_build_and_test_jobs_skip_on_a_docs_only_change` | 00, 1.1 |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | Code moved into the docs tree | `tests/unit/test_classify_changes.py::test_code_moved_into_the_docs_tree_counts_by_its_old_path` | bootstrap |
| delivery/ci-cd: A docs-only change skips the build and the unit tests | No file list | `tests/unit/test_classify_changes.py::test_without_a_file_list_the_run_is_full` | bootstrap |
