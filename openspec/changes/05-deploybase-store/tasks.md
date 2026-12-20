# Tasks

Every task needs 01 and 02 on `main`. Tests follow docs/TESTING.md: under `tests/unit`, marked `unit`, credential-free,
with values generated in the test. A store test builds `DeploybaseStore` itself, handing it a fake `ask` (its required
`ask` field, 01 Decision 3) that records each request and answers from the fixtures of 2.1, and a `template` path under
`tmp_path`; a step test loads the static-site table through 02's loader with a fake `Seams(runner=…, ask=…,
keychain=…, clock=…)`: that `ask`, a `keychain` making a fake `Keychain` that counts its reads, a `runner` making a run
that fails any process, and the fake clock of `tests/unit/keytable.py` (design.md Decision 9); it runs the commands
with 01's `Terminal` fake. Value files, templates and the ledger are written under `tmp_path`; never a real value file,
the ledger, the keychain or Deploybase, no network, and nothing patched. Every test of a path that handles a value
asserts that the captured output, the log and any exception hold none of the values the test generated. Each task's
Verify names the test classes or node ids it runs, and the Scenario coverage table gives each scenario's test by node
id among them. One commit per task, each passing `make lint && uv run pytest tests/unit -q && make specs`.

**Two pull requests** (design.md Decision 16, the owner's decision). PR 1 is section 1, the connection from a key, and
its description opens with `Part of MAX-10`. PR 2 is sections 2 to 5 (the documented answers, the store, the store
type, the `keychain` form of the connection, the steps on a site and the documents), starts from `main` once PR 1 is
merged, and opens with `Closes MAX-10`. Each gets one review; the change is archived after PR 2.

## 1. PR 1: A connection from a key

- [ ] 1.1 Read a key's files without the `Config` (design.md Decision 8). Add to `keyrotator/files.py` the `Protocol`
      `Checkout` (a read-only `root: Path` and `template_of(file: str) -> Path`) and the frozen dataclass
      `Templates(root, by_file)`, whose `template_of(file)` answers `by_file[file]`. Type the first parameter of
      `text_of`, `read_variable`, `filled_lines`, `read_held` and `apart` as `Checkout` where 01 typed it `Config`,
      their bodies and messages unchanged, so every call in `steps` still hands them the `Config`. Move the one-value
      comparison of `steps.in_files` unchanged into `files.held_in(checkout, targets) -> Held`: every target through
      `apart` and `read_held`, "`<files>` hold different keys" where they differ, the lines a try needs merged.
      `steps.in_files` calls `held_in(config, key.targets)` and keeps the by-hand check.
      Verify: `uv run pytest tests/unit/test_files.py tests/unit/test_steps.py -q` passes, the ported tests unchanged,
      with two new tests in `tests/unit/test_files.py`: `test_held_in_names_the_files_that_hold_different_keys`, and
      `test_held_in_names_the_template_of_a_missing_file_through_templates_as_through_the_config`, which reads a key
      whose `.env.github.ci` is missing once through a `Templates` and once through a `Config` of the same root and
      asserts both failures are equal and end in "; it is filled from env.examples/env.example.github.ci". `make lint`
      passes mypy strict with the `Config` handed where a `Checkout` is typed. `grep -n "hold different keys"
      keyrotator/files.py` finds it and `grep -n "hold different keys" keyrotator/steps.py` finds nothing.
- [ ] 1.2 Add `KeyConnection(name, key, targets, checkout)` to `keyrotator/connections.py` (Decision 8): `secret()`
      reads through `files.held_in(checkout, targets)` once and keeps the value in a field outside `repr` and
      comparison; a failure is wrapped as "the `<name>` is read from the key `<key>`: …". The two-file key of its tests
      is defined in the test (`.env.github.ci` and `.env.github.cd`, with a `Templates` of both files).
      Verify: `uv run pytest tests/unit/test_connections.py::TestKeyConnection -q`: the scenarios "Files that disagree"
      and "One read per run"; neither `repr` nor a failure holds the value.
- [ ] 1.3 Register the `deploybase` connection in its `from_key` form in `keyrotator/table.py` (Decisions 8, 9 and 16):
      `DeploybaseConnectionEntry` as a member of 02's connection union under `type = "deploybase"` with the one field
      `from_key` (the `keychain` form follows in 4.1); pass 2's check that `from_key` names a key of the table whose
      provider is `by-hand`; the two fields of 02's `Context` of Decision 8, `keys` (the table's key entries by name)
      and `templates` (a `files.Templates` of the root and every place's file with its `Place.template_path(folder)`,
      made in step (2)); `targets_of(entry) -> tuple[Target, ...]`, the code with which step (4) builds a key's targets
      moved into that function unchanged and called there; and the `case` of `connection_of`,
      `KeyConnection("Deploybase Member key", entry.from_key, targets_of(context.keys[entry.from_key]),
      context.templates)`.
      Verify: `uv run pytest tests/unit/test_table.py tests/unit/test_consumer_tables.py -q`: 02's tests pass
      unchanged (the targets of listed and shared keys, every consumer table); `tests/unit/test_table.py::TestDeploybase`
      runs the scenarios "A connection from a key the table lacks" and "A connection from a key not made by hand" on a
      table the test writes (`[settings] name`, a GitHub place of `.env.github.ci`, a by-hand key `deploybase` and a
      made-here key `indexnow` with their targets there, and the connection `deploybase`), each refusal naming its path
      and no value, and `test_a_from_key_connection_has_the_targets_and_templates_of_its_key`: that table built with the
      fake `Seams`, the connection's targets equal those of the Config's key `deploybase`, its
      `template_of(".env.github.ci")` equals `config.template_of(".env.github.ci")`, and building it read no value file
      and the fake keychain no item.
- [ ] 1.4 Update the documents PR 1 makes true: ARCHITECTURE §3 (`KeyConnection` in `connections.py`; `Checkout`,
      `Templates` and `held_in` in `files.py`; `targets_of` in `table.py`). PR 1 adds no module, test file or fixture
      to AGENTS.md Code Structure and no line to CHANGELOG: its connection type serves no store before PR 2, which adds
      both (5.1).
      Verify: `grep -n "KeyConnection" docs/ARCHITECTURE.md`, `grep -n "held_in" docs/ARCHITECTURE.md` and
      `grep -n "targets_of" docs/ARCHITECTURE.md` each find the new text.
- [ ] 1.5 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. PR 1 is opened as a draft with
      `Part of MAX-10` as its first line.

## 2. PR 2: Documented answers

- [ ] 2.1 Record in VENDOR-FACTS §5, each with its URL (design.md, Vendor facts used): the PATCH body (`value`,
      `targets`, or both; key and environment fixed); the POST as an upsert by key and environment, its `targets` rule
      and its 200; the list's lack of query parameters and paging fields, and that its example holds `environment` and
      `targets` alone; that no page states a format of `updated_at` (Q3); the drift's sorted, never-null lists;
      `GET /api/v1/projects/{id}`, its `data` and `meta`, and `data.default_branch`, a string the page does not mark
      nullable; the 201 fields and the four 403 codes of `POST /api/v1/deployments`; and the two sentences of
      concepts/deployments. Copy the documented examples into `tests/unit/fixtures/deploybase/` as design.md
      Decision 14 says: `env_drift.json` verbatim and its three edited variants (`env_drift_changed.json`,
      `env_drift_unrecorded.json`, `env_drift_no_deployment.json`), `env_changed.json` (PATCH 200), `env_set.json`
      (POST 200) and `deployment_created.json` (201) verbatim, `env_list.json` and `project.json` with the schema's
      fields added. Identifiers become neutral (`prj_example`, `env_1`, `dpl_live`), names `INDEXNOW_KEY` and
      `OTHER_KEY`. `tests/unit/fixtures/deploybase/README.md` lists each file with its URL, what was edited, and each
      added field as "schema, no example value".
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestFixtures -q`: every file parses; the list's
      entries carry `id`, `key`, `environment`, `targets`, `updated_at` and no `value`; the drift files carry `added`,
      `changed`, `removed`, `deployment_id`, `recorded` under `data`; `project.json` carries `data.default_branch`;
      every file is named in the README. `grep -n "upsert by key+environment" docs/VENDOR-FACTS.md` and `grep -n
      "default_branch" docs/VENDOR-FACTS.md` find the records.

## 3. PR 2: The store, one operation at a time

Each test calls the operation on a `DeploybaseStore` built in the test; no step runs yet.

- [ ] 3.1 Add `keyrotator/stores/deploybase.py` with `DeploybaseStore(project, scope, targets, branch, connection,
      template, member_key, ask)`, its `label`, `restarts`, `production` and empty `copies()` (Decision 1; `template`
      the path of the place's template, read by nothing but the failure of 3.3); its one request path: every call
      through `ask` to `https://api.deploybase.eu/api/v1/…` with the Member key as bearer, an entry id quoted with
      `safe=""`, the refusals of Decision 10 (`401`, `404` naming the method and path, and the entry id on
      `/env/{envVarId}`, `429` with and without a readable `X-RateLimit-Reset`, any other status by itself), no retry,
      no error body read; the read of the list with the field checks of Decision 15; and `holds` and `get_secrets`
      (Decisions 3 and 4) with `ledger.moment`.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestThePlace tests/unit/test_deploybase_store.py::TestHolds -q`:
      `TestThePlace` holds the label, `restarts` with and without a build, `production` for each scope and the empty
      copies; `TestHolds` the scenarios "A list carries the bearer and shows no value", "A redirect is not followed",
      "The same name under all and production", "Production and preview do not overlap", the six of "Verify proves a
      line by the date and the targets Deploybase lists", "A refused key", "An unknown project" and "An unreadable
      list", and one test per other missing field of the list (an entry without `id`, `key`, `environment`, `targets`
      or `updated_at`, `data` that is no array), each naming that field; each refusal sent exactly one request;
      `get_secrets` returns `{}` and sends nothing.
- [ ] 3.2 Add `sync_secrets` (Decisions 2 to 4): one list, the overlap refused before any write, `PATCH` by id or
      `POST` per line with the place's scope and targets, a refused write stopping the rest, the second list and its
      check of each written line, an unreadable second list naming the lines written.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestSyncSecrets -q`: the scenarios "An entry id is
      one path segment", "A name the scope holds is changed in place", "A new name is added to the scope", "A write
      refused partway", "A change that did not move updated_at", "A push meets the name under all", "Over the rate
      limit", "Over the rate limit without a reset time" and "An entry gone since the list", and
      `test_an_unreadable_first_list_sends_no_write` and `test_an_unreadable_second_list_names_the_lines_written` (two
      lines written, the list after them answered `{}`: the failure names `GET /api/v1/projects/prj_example/env`,
      `data` and both lines as written, and no value); no request goes to `/env/bulk`.
- [ ] 3.3 Add `plan` and `apply` (Decision 5): the plan of the scope's entries, the failure without a template naming
      `template.parent.name`, and the refusal of a name it would set that the overlapping scope holds.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestPlan -q`: the scenarios "The plan of a site file",
      "A place without a template" and "A place's plan meets the name under all"; the same failure for a store whose
      template lies under `config/templates` names `templates/`; `apply` of the first plan sends one write each for `A`
      and `E`, none for `B`, `C` or `D`; a name held under `all` that the place would not set (`C` of the first plan
      held under `all` too) fails nothing.
- [ ] 3.4 Add `restart` (Decision 6): for a place that builds production, `GET /api/v1/projects/{id}` with the field
      checks of Decision 15, then one `POST /api/v1/deployments` with `project_id` and `branch` where `default_branch`
      is the place's branch; the reason naming both branches otherwise, or the place's branch and that the project
      names none for a `null`; `NothingRuns` with its reason, and no request, for a runtime-only and a preview place;
      the reasons of `403`, `422` (with `targets = ["runtime"]`) and any other status; the record that this run queued
      a build.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestRestart -q`: the scenarios "A branch that is not
      the default branch", "A project that names no default branch" and "An unreadable project", and tests of the
      request bodies, of both `NothingRuns` reasons and of the three refusals.
- [ ] 3.5 Add `holders` (Decision 7): one drift request for a place that builds production with the field checks of
      Decision 15, the four answers of the table in Decision 7 with their lines, the build this run queued where
      `restart` recorded one, nothing asked for a runtime-only or preview place.
      Verify: `uv run pytest tests/unit/test_deploybase_store.py::TestHolders -q`: the four scenarios of "Prune waits
      for a live deployment built before the push", "An unreadable drift", one test per other missing field of the
      drift (`data`, each of the three arrays, `deployment_id`), each raising and naming that field, and a test that
      names the queued build after `restart`.

## 4. PR 2: The types in the table, and the steps on them

- [ ] 4.1 Register the store type and the `keychain` form in `keyrotator/table.py` (Decision 9):
      `DeploybaseStoreEntry` as a member of 02's store union under `type = "deploybase"`, with the fields of the
      core/table requirement (pass 1: the scope, `targets` not empty and none twice, the `project` pattern); the
      `keychain` form of 1.3's `DeploybaseConnectionEntry`, exactly one of `keychain` and `from_key`; pass 2's `branch`
      rule and a place's connection of type `deploybase`; the `case` of `store_of`
      (`template=place.template_path(folder)` with the templates folder of the `Context`,
      `member_key=context.connections[entry.connection]`, `ask=context.ask`), and in the `case` of `connection_of` the
      `KeychainConnection` with `context.keychain` for the `keychain` form. Add
      `tests/unit/fixtures/tables/static-site.toml` exactly as Decision 13 writes it, `[settings]` included.
      Verify: `uv run pytest tests/unit/test_table.py tests/unit/test_consumer_tables.py -q`: 02's tests and 1.3's pass
      unchanged; `tests/unit/test_table.py::TestDeploybase` runs the nine other scenarios of "The table declares a
      Deploybase place" and "The table declares a Deploybase connection", each refusal naming its path and no value,
      and `test_the_deploybase_store_has_the_template_and_connection_of_its_place`: the static-site table built with
      the fake `Seams`, the store of `site` holds a `template` equal to `config.template_of(".env.site")` and as its
      `member_key` the Config's connection `deploybase` itself, and building it read no value file and the fake
      keychain no item.
- [ ] 4.2 Run the steps on a Deploybase place: `tests/unit/test_deploybase_steps.py` loads the static-site table, or a
      variant of its text the test writes (a second made-here key of `site`; a runtime-only place; a `preview` place
      beside `site` for one key), through 02's loader with the fake `Seams`, and runs 01's commands with the terminal
      fake. It adds no code: every operation exists since section 3.
      Verify: `uv run pytest tests/unit/test_deploybase_steps.py::TestTheStepsOnASite -q`: the scenarios "Verify of a
      place names a secret the scope lacks", "One build after two lines", "Runtime targets alone", "A preview place",
      "A project without a repository", "A cycle right after its build", "Overwrite does not answer for production",
      "Prune waits on an unreadable drift", "The Member key of the site's own key", "No terminal" (run with no
      `.env.github.ci` under `tmp_path`) and "No step reaches the API-key endpoints", with their exit codes; the fake
      keychain counts no read.

## 5. PR 2: Documents and the gate

- [ ] 5.1 Update the documents PR 2 makes true: ARCHITECTURE §3 (the fields of `stores/deploybase.py`, `template`
      among them), §5.2 (a Deploybase place and its `from_key` connection beside the example), §12 (Q1 to Q3 of
      design.md as new open questions, each with how design.md says it is answered: Q1 no probe, the store refuses the
      overlap; Q2 shown by the live suite's bounded retry of `prune`; Q3 probed by the live suite, a PATCH then
      `updated_at`), §13 (the decision-log entry of design.md Decision 14: the list and project fixtures add the
      schema's fields to the documented examples); AGENTS.md Code Structure (`stores/deploybase.py`, the new tests and
      fixtures); CHANGELOG `## Unreleased` / `### Added` (the `deploybase` store and connection types).
      Verify: `grep -n "updated_at" docs/ARCHITECTURE.md` finds the Q3 row; `grep -n "deploybase.py"
      docs/ARCHITECTURE.md`, `grep -n "deploybase.py" AGENTS.md` and `grep -n -i "deploybase" CHANGELOG.md` each find
      the new text; `uv run pytest tests/unit/test_release_docs.py -q` passes.
- [ ] 5.2 Run `make lint`, `uv run pytest tests/unit -q` and `make specs`; all green. PR 2 is opened as a draft with
      `Closes MAX-10` as its first line.

## For change 10 (not tasks of this change)

What 10's planner takes from this change:

- `cycle` of a key on a Deploybase build place stops at `prune` by design (requirement "cycle stops at prune right
  after its build"), so 10's Deploybase test retries `prune` with a bound instead of asserting that the cycle passes;
  10 probes Q3 with a `PATCH` and the list's `updated_at`, and its passing retry shows Q2.
- 10 adds `remove_secrets` (`DELETE /api/v1/projects/{id}/env/{envVarId}`) for its cleanup as a requirement ADDED to
  connectors/deploybase ("A removal takes out the named lines the store holds", 10's design), so 05's requirements stay
  as they are and 10 copies none of them. Its removal reads the list through the field checks of 05's requirement "An
  answer without its documented fields fails the call". A `404` on `/env/{envVarId}`, its `DELETE`'s path, is named
  by 05's refusal rule as an entry Deploybase no longer has, with the method and the path (Decision 10, round 3 N3),
  not as an unknown project; 10 counts it as a failure either way.
- 10's call list of the Deploybase store holds every call this store makes: `GET`/`POST /api/v1/projects/{id}/env`,
  `PATCH /api/v1/projects/{id}/env/{envVarId}` (and 10's `DELETE`), `GET /api/v1/projects/{id}/env/drift`,
  `GET /api/v1/projects/{id}` (the read of `default_branch` before each build) and `POST /api/v1/deployments`.

## Scenario coverage

| Capability: requirement | Scenario | Test or check | Task |
|---|---|---|---|
| connectors/deploybase: Requests carry the connection's key and reach Deploybase alone | A list carries the bearer and shows no value | `tests/unit/test_deploybase_store.py::TestHolds::test_a_list_carries_the_bearer_and_shows_no_value` | 3.1 |
| connectors/deploybase: Requests carry the connection's key and reach Deploybase alone | A redirect is not followed | `tests/unit/test_deploybase_store.py::TestHolds::test_a_redirect_is_not_followed` | 3.1 |
| connectors/deploybase: Requests carry the connection's key and reach Deploybase alone | An entry id is one path segment | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_an_entry_id_is_one_path_segment` | 3.2 |
| connectors/deploybase: A push writes each line into the place's scope | A name the scope holds is changed in place | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_a_name_the_scope_holds_is_changed_in_place` | 3.2 |
| connectors/deploybase: A push writes each line into the place's scope | A new name is added to the scope | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_a_new_name_is_added_to_the_scope` | 3.2 |
| connectors/deploybase: A push writes each line into the place's scope | A write refused partway | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_a_write_refused_partway` | 3.2 |
| connectors/deploybase: A written line is listed again | A change that did not move updated_at | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_a_change_that_did_not_move_updated_at` | 3.2 |
| connectors/deploybase: A name under the other scope of the same builds is refused | A push meets the name under all | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_a_push_meets_the_name_under_all` | 3.2 |
| connectors/deploybase: A name under the other scope of the same builds is refused | The same name under all and production | `tests/unit/test_deploybase_store.py::TestHolds::test_the_same_name_under_all_and_production` | 3.1 |
| connectors/deploybase: A name under the other scope of the same builds is refused | Production and preview do not overlap | `tests/unit/test_deploybase_store.py::TestHolds::test_production_and_preview_do_not_overlap` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | Set after the files held the key | `tests/unit/test_deploybase_store.py::TestHolds::test_set_after_the_files_held_the_key` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | Set before the files held the key | `tests/unit/test_deploybase_store.py::TestHolds::test_set_before_the_files_held_the_key` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | Not set in the scope | `tests/unit/test_deploybase_store.py::TestHolds::test_not_set_in_the_scope` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | No time to hold it against | `tests/unit/test_deploybase_store.py::TestHolds::test_no_time_to_hold_it_against` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | Other targets | `tests/unit/test_deploybase_store.py::TestHolds::test_other_targets` | 3.1 |
| connectors/deploybase: Verify proves a line by the date and the targets Deploybase lists | An updated_at that is no time | `tests/unit/test_deploybase_store.py::TestHolds::test_an_updated_at_that_is_no_time` | 3.1 |
| connectors/deploybase: An update plans the whole file by its template | The plan of a site file | `tests/unit/test_deploybase_store.py::TestPlan::test_the_plan_of_a_site_file` | 3.3 |
| connectors/deploybase: An update plans the whole file by its template | A place without a template | `tests/unit/test_deploybase_store.py::TestPlan::test_a_place_without_a_template` | 3.3 |
| connectors/deploybase: An update plans the whole file by its template | A place's plan meets the name under all | `tests/unit/test_deploybase_store.py::TestPlan::test_a_place_s_plan_meets_the_name_under_all` | 3.3 |
| connectors/deploybase: An update plans the whole file by its template | Verify of a place names a secret the scope lacks | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_verify_of_a_place_names_a_secret_the_scope_lacks` | 4.2 |
| connectors/deploybase: A place that builds production starts a build of its default branch | One build after two lines | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_one_build_after_two_lines` | 4.2 |
| connectors/deploybase: A place that builds production starts a build of its default branch | A branch that is not the default branch | `tests/unit/test_deploybase_store.py::TestRestart::test_a_branch_that_is_not_the_default_branch` | 3.4 |
| connectors/deploybase: A place that builds production starts a build of its default branch | A project that names no default branch | `tests/unit/test_deploybase_store.py::TestRestart::test_a_project_that_names_no_default_branch` | 3.4 |
| connectors/deploybase: A place that builds nothing starts no build | Runtime targets alone | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_runtime_targets_alone_start_no_build` | 4.2 |
| connectors/deploybase: A place that builds nothing starts no build | A preview place | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_a_preview_place_starts_no_build` | 4.2 |
| connectors/deploybase: A refused build is named and fails the push | A project without a repository | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_a_project_without_a_repository` | 4.2 |
| connectors/deploybase: Prune waits for a live deployment built before the push | The live deployment was built with the earlier value | `tests/unit/test_deploybase_store.py::TestHolders::test_the_live_deployment_was_built_with_the_earlier_value` | 3.5 |
| connectors/deploybase: Prune waits for a live deployment built before the push | A live deployment without a snapshot | `tests/unit/test_deploybase_store.py::TestHolders::test_a_live_deployment_without_a_snapshot` | 3.5 |
| connectors/deploybase: Prune waits for a live deployment built before the push | No live deployment | `tests/unit/test_deploybase_store.py::TestHolders::test_no_live_deployment` | 3.5 |
| connectors/deploybase: Prune waits for a live deployment built before the push | A place that builds nothing asks no drift | `tests/unit/test_deploybase_store.py::TestHolders::test_a_place_that_builds_nothing_asks_no_drift` | 3.5 |
| connectors/deploybase: cycle stops at prune right after its build | A cycle right after its build | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_a_cycle_right_after_its_build_stops_at_prune` | 4.2 |
| connectors/deploybase: A place of production scope is a store of production | Overwrite does not answer for production | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_overwrite_does_not_answer_for_production` | 4.2 |
| connectors/deploybase: Deploybase's refusals are named and never retried | A refused key | `tests/unit/test_deploybase_store.py::TestHolds::test_a_refused_key` | 3.1 |
| connectors/deploybase: Deploybase's refusals are named and never retried | Over the rate limit | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_over_the_rate_limit` | 3.2 |
| connectors/deploybase: Deploybase's refusals are named and never retried | Over the rate limit without a reset time | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_over_the_rate_limit_without_a_reset_time` | 3.2 |
| connectors/deploybase: Deploybase's refusals are named and never retried | An unknown project | `tests/unit/test_deploybase_store.py::TestHolds::test_an_unknown_project` | 3.1 |
| connectors/deploybase: Deploybase's refusals are named and never retried | An entry gone since the list | `tests/unit/test_deploybase_store.py::TestSyncSecrets::test_an_entry_gone_since_the_list` | 3.2 |
| connectors/deploybase: An answer without its documented fields fails the call | An unreadable list | `tests/unit/test_deploybase_store.py::TestHolds::test_an_unreadable_list` | 3.1 |
| connectors/deploybase: An answer without its documented fields fails the call | An unreadable drift | `tests/unit/test_deploybase_store.py::TestHolders::test_an_unreadable_drift` | 3.5 |
| connectors/deploybase: An answer without its documented fields fails the call | An unreadable project | `tests/unit/test_deploybase_store.py::TestRestart::test_an_unreadable_project` | 3.4 |
| connectors/deploybase: An answer without its documented fields fails the call | Prune waits on an unreadable drift | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_prune_waits_on_an_unreadable_drift` | 4.2 |
| connectors/deploybase: A connection from a key reads that key's lines | The Member key of the site's own key | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_the_member_key_of_the_site_s_own_key` | 4.2 |
| connectors/deploybase: A connection from a key reads that key's lines | Files that disagree | `tests/unit/test_connections.py::TestKeyConnection::test_files_that_disagree` | 1.2 |
| connectors/deploybase: A connection from a key reads that key's lines | One read per run | `tests/unit/test_connections.py::TestKeyConnection::test_one_read_per_run` | 1.2 |
| connectors/deploybase: A connection from a key reads that key's lines | No terminal | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_no_terminal` | 4.2 |
| connectors/deploybase: keyrotator never manages Deploybase's API keys | No step reaches the API-key endpoints | `tests/unit/test_deploybase_steps.py::TestTheStepsOnASite::test_no_step_reaches_the_api_key_endpoints` | 4.2 |
| core/table: The table declares a Deploybase place | The static-site table loads | `tests/unit/test_table.py::TestDeploybase::test_the_static_site_table_loads` | 4.1 |
| core/table: The table declares a Deploybase place | No targets, or one twice | `tests/unit/test_table.py::TestDeploybase::test_no_targets_or_one_twice` | 4.1 |
| core/table: The table declares a Deploybase place | A scope Deploybase does not have | `tests/unit/test_table.py::TestDeploybase::test_a_scope_deploybase_does_not_have` | 4.1 |
| core/table: The table declares a Deploybase place | A production build without a branch | `tests/unit/test_table.py::TestDeploybase::test_a_production_build_without_a_branch` | 4.1 |
| core/table: The table declares a Deploybase place | A branch where nothing is built | `tests/unit/test_table.py::TestDeploybase::test_a_branch_where_nothing_is_built` | 4.1 |
| core/table: The table declares a Deploybase place | A project that is no path segment | `tests/unit/test_table.py::TestDeploybase::test_a_project_that_is_no_path_segment` | 4.1 |
| core/table: The table declares a Deploybase place | A misspelt field | `tests/unit/test_table.py::TestDeploybase::test_a_misspelt_field` | 4.1 |
| core/table: The table declares a Deploybase connection | A connection from a key the table lacks | `tests/unit/test_table.py::TestDeploybase::test_a_connection_from_a_key_the_table_lacks` | 1.3 |
| core/table: The table declares a Deploybase connection | A connection from a key not made by hand | `tests/unit/test_table.py::TestDeploybase::test_a_connection_from_a_key_not_made_by_hand` | 1.3 |
| core/table: The table declares a Deploybase connection | Both forms of a connection | `tests/unit/test_table.py::TestDeploybase::test_both_forms_of_a_connection` | 4.1 |
| core/table: The table declares a Deploybase connection | A place names a connection of another type | `tests/unit/test_table.py::TestDeploybase::test_a_place_names_a_connection_of_another_type` | 4.1 |
