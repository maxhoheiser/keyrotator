<!-- reviewed: sha256:31512beff3a80dd2 -->
# Review: 02-toml-table-and-cli, round 3
Reviewed: /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/02-toml-table-and-cli/ proposal.md (116), design.md (722), tasks.md (443), specs/core/table/spec.md (329), specs/core/cli/spec.md (91), specs/core/lint/spec.md (172), specs/core/steps/spec.md (18), specs/testing/unit-tests/spec.md (13), .openspec.yaml (3), review.md of round 2 (95). Context: AGENTS.md (315), openspec/config.yaml (61), docs/TESTING.md (46), docs/ARCHITECTURE.md (lines 26-313), docs/VENDOR-FACTS.md (headings), pyproject.toml (158), scripts/validate_specs.py (158), tests/unit/test_package.py, a grep of tests/; openspec/changes/01-core-port/ design.md (lines 95-144, 170-199, 290-330), specs/testing/unit-tests/spec.md (45), specs/core/steps/spec.md (grep), tasks.md (grep); 06, 07, 08, 10, 11 and 12 (grep for `cli.main`, `Seams`, `Clock`); the key tool and test_key_table.py in /Users/max/Documents/3_code_repository_local/RES/post-dualezustellung-sdk (excerpts); hausmeister's scripts/rotate_keys.py and Makefile (grep).
Prior round: REVISE with 3 Majors (port-list `02` row, `cli.main(seams=None)`, the `scripts` package collision) and 6 Nits.

## Findings
### N1 [Nit] The `http` try can still print a value of the file that has no known key shape
Where: design.md Decision 8 "The answer" (lines 317-324) and Risks (lines 687-688), against core/table "The http try's answer" (spec line 220: "No message SHALL hold a value of a file").
Problem: The `KEY_SHAPES` mask fixes round 2's N5 as offered. But the Risks entry accepts that "any other text is printed as the service gave it". So a service that echoes the submitted token in `error` would print it whenever the token's shape is outside `KEY_SHAPES`. A leikom token or a Browserbase key (`bb_live_…`) is outside it. The requirement's last sentence promises more than the design delivers.
Required change: The try holds every value it was called with. Either replace each of those values in what `said` returns with `[key]` (one line and one scenario), or narrow the requirement's sentence to what `KEY_SHAPES` covers.

### N2 [Nit] "A table named on the command line": the root half of its THEN is not observed
Where: core/table spec lines 16-18; tasks.md coverage row at line 321 (`test_cli.py::test_a_table_named_on_the_command_line_wins`, task 2.2).
Problem: `envs` prints a place's name, file and store, but never the root. Consider an implementation that runs `git` and then takes the root from `other.toml`'s directory, which design.md Decision 11 explicitly rejects. Its output through `cli.main` would be identical, so "the root is still the main checkout" can pass vacuously.
Required change: State how the test sees the root. Options: assert `table.find(...)` answers `Found(root=<main>, path=other.toml)`, or use a command or error line whose output depends on the root.

### N3 [Nit] Two shape rules of the `http` try have no task check and no scenario
Where: core/table "The http try sends one request" (spec line 171: "at most one of `bearer`, `header` and `basic`", "for POST alone, a `form`"); design.md lines 300-302; tasks.md 2.3 (lines 87-92) and 2.5 (lines 119-127).
Problem: No task names either refusal, and no test pins them. A table with `bearer` and `basic`, or a GET with a `form`, could load and send something unexpected.
Required change: Name both refusals in 2.3 (entry model) or 2.5 (pass 2), and give each a test. One scenario covering both is enough.

### N4 [Nit] The workflow follow-up leaves out 07 and 11, which still describe the old seams
Where: tasks.md "Workflow follow-up" (lines 430-442).
Problem: Two dependent plans still describe the old seams:
- /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/11-own-review-key/design.md lines 18-19, 263 and 267, and its tasks.md line 12: `cli.main(argv=None, *, seams=None)` makes the real seams, and `Seams` has three required fields.
- /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/07-railway/design.md lines 11, 299 and 311, and its tasks.md line 42: `cli.main` fills `SystemClock()`.

The follow-up lists 05, 06 and 10 only.
Required change: Add `/openspec-update-change 11-own-review-key` and `07-railway` to the follow-up, with the same note given for 10.

### N5 [Nit] lint's failure line has no remedy of its own
Where: design.md Decision 13 (lines 462-463, `closing("lint", …, onward=False)`); core/lint spec line 32 ("and the remedy").
Problem: The key tool's `closing` (/Users/max/Documents/3_code_repository_local/RES/post-dualezustellung-sdk/scripts/key_tool.py:2642-2651) has no `REMEDY` entry for `lint`. With no words it prints ``lint: 2 failed, each named above. Fix it, then `lint ` again.``, which has a stray space inside the backticks.
Required change: Name lint's remedy, for example a `REMEDY["lint"]` such as "Fix each, then `keyrotator lint` again.".

### N6 [Nit] Archive order: 02 cannot be archived before 01
Where: tasks.md line 442; design.md Decision 18 (lines 642-643).
Problem: 02's `core/steps` and `testing/unit-tests` deltas hold only MODIFIED blocks, and those modify requirements that 01's archive creates. If 01 is merged but not yet archived, archiving 02 fails.
Required change: Make the last follow-up item say "after PR 2 is merged and 01 is archived".

### N7 [Nit] `--help` hard-codes 90 days
Where: design.md line 435 (`rotate [--force]  a new key where the newest is 90 days old, or with --force`).
Problem: `--help` loads no table, but `settings.max_age_days` is configurable. A table with another age gets a wrong help line.
Required change: Word it without the number, for example "a new key once the newest is due, or with --force".

## Previous findings
- M1 (round 2): fixed. Task 2.2 (lines 75-77) changes the port-list test to no `02` row, 174 rows in files and one rename. The MODIFIED delta specs/testing/unit-tests/spec.md matches 01's text apart from that edit. The proposal lists the capability (lines 79-80).
- M2 (round 2): fixed. The signature is now `main(argv, *, seams)` with `seams` required. `cli.console` alone makes the real `Seams` (Decision 6 lines 250-258, Decision 12, task 2.2), and 2.2's Verify greps that no test calls `console(`.
- M3 (round 2): fixed. Tests and scenarios use the module names `repo_tries` and `repo_stores` (Decision 16, tasks preamble, 3.1, 4.2 with a `scripts\.` grep). The rejected alternative is recorded.
- N1 (round 2): fixed. Decision 3 now names the four tomllib messages and masks the decoder's line. The scenario "A key in the decoder's sentence" was added (2.2).
- N2 (round 2): fixed. 2.4's Verify runs `test_http_try.py`.
- N3 (round 2): fixed. The scenario and 6.5's Verify give the main checkout no `github-cd` template, and assert `--show-toplevel` and no `--git-common-dir`.
- N4 (round 2): fixed. Decision 13 calls `flagged` first. core/lint "A flag" pins the exact sentence (6.2).
- N5 (round 2): fixed. `KEY_SHAPES` is masked in what `said` returns, with a scenario and a risk entry. The remaining free-text echo is the new N1.
- N6 (round 2): fixed. Task 5.1 amends TESTING §1 (the four seams, the committed fixtures) and greps both.

## Summary
All 109 scenarios have exactly one row in the Scenario coverage table: 63 in core/table, 14 in core/cli, 2 in core/steps, 1 in testing/unit-tests and 29 in core/lint. Each row names a test in a file its task's Verify runs, and every `-k` filter matches its tests. Every scenario with a stderr line or an exit status sits at task 2.2 or later. Every row can fail, except the root half of "A table named on the command line" (N2). The round-2 Majors are closed: the seams are required at every entry, the real ones are made only in `cli.console`, and the port list and the Python-reference tests no longer collide with 01 or with the repository's `scripts` package. The biggest remaining risk is small: the `http` try's echo of free-text `error` strings (N1).

VERDICT: APPROVE
