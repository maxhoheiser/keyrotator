<!-- reviewed: sha256:d7ed2046523bf40b -->
# Review: 02-toml-table-and-cli, round 4
Reviewed: /Users/max/Documents/3_code_repository_local/max/keyrotator/openspec/changes/02-toml-table-and-cli/ proposal.md (116), design.md (726), tasks.md (449), specs/** (5 files, requirement and scenario headings; git status shows them unchanged since round 3), review.md of round 3 (60), the revision's diff /private/tmp/claude-501/s/949664490911/scratchpad/plan/diff-02-toml-table-and-cli.patch (112). Context: openspec/changes/00-repo-foundation/design.md (471) and tasks.md (lines 1-259, plus a grep), openspec/changes/01-core-port/tasks.md (grep), pyproject.toml (157), docs/TESTING.md (45), /Users/max/Documents/3_code_repository_local/RES/hausmeister/pyproject.toml (lines 195-234), a grep of the RES pyproject.toml files.
Prior round: APPROVE with 7 Nits (N1 to N7) and no Major.

## Findings
### M1 [Major] Task 6.1's `grep -n pyyaml` prints two lines once `types-PyYAML` is added
Where: tasks.md 6.1 Verify (lines 223-225).
Problem: uv writes a dependency under its normalized, lowercase name. The evidence:
- This repository's own `"pyyaml>=6.0.3"` (pyproject.toml:45).
- hausmeister's `"types-pyyaml>=6.0.12"` (/Users/max/Documents/3_code_repository_local/RES/hausmeister/pyproject.toml:221).
- The lowercase `jinja2`, `pillow`, `pyjwt[crypto]`, `pymupdf`, `sqlalchemy` and `weasyprint` lines in that same file.

So `uv add --group dev types-PyYAML` adds `"types-pyyaml>=…"`, which contains `pyyaml`. The Verify's case-sensitive `grep -n pyyaml pyproject.toml` then prints the runtime line and the stub line, not "one line, under `dependencies`". Before this revision the grep could only match the runtime line; the revision added the second match. A correct 6.1 therefore fails its own Verify. Fixing the line means editing the plan, which makes the review record stale in the middle of PR 2 and forces another critic round.
Required change: anchor the first grep on the opening quote, for example: `grep -n '"pyyaml' pyproject.toml` prints one line, under `dependencies`, and `grep -ni '"types-pyyaml' pyproject.toml` prints one line, under the dev group.

### N1 [Nit] Wrong decision cited for the format check, and the `--help` output path is not named
Where: design.md Context lines 73-77; Decision 12 line 411 ("`--help` and `--version` print and return 0").
Problem: The Context cites 00's Decisions 2, 5, 6 and 8, but `ruff format --check .` in `make lint` comes from 00's Decision 7. Also, 00 selects `T20`, and 01 adds `"keyrotator/safety.py" = ["T201", …]` (01 tasks.md line 82), so `print` is allowed only in safety.py. Decision 12 says only "print", and a literal `print` in `cli.py` fails `make lint`.
Required change: cite Decision 7. In Decision 12, name `safety.say` as the output path for `--help` and `--version`.

### N2 [Nit] The plan now depends on 00 but names only 01 as a prerequisite
Where: tasks.md line 3 ("Every task needs 01 (`01-core-port`) on `main`") and line 448; proposal.md line 115.
Problem: The revision ties the gate to 00's rules: the 90 % floor in 5.2 and 8.2, `T20`, hooks run from the lock, and `uv add` alone. 00 reaches `main` before 01 only through Linear (MAX-18 blocks MAX-5). Nothing in 02 states that dependency.
Required change: write "Every task needs 00 and 01 on `main`", or add a clause saying that 00 comes before 01 through MAX-18.

## Previous findings
- N1 (round 3), `http` try echoes free-text `error`: still open (design.md Risks lines 692-693; spec line 220 unchanged).
- N2 (round 3), root half of "A table named on the command line": still open.
- N3 (round 3), the at-most-one-auth and form-only-for-POST refusals have no task or test: still open.
- N4 (round 3), the follow-up leaves out 07 and 11: still open (tasks.md lines 440-447 still list 05, 06 and 10 only).
- N5 (round 3), lint's remedy: still open (design.md line 467).
- N6 (round 3), archive after 01's archive: still open (tasks.md line 449).
- N7 (round 3), `--help` hard-codes 90 days: still open (design.md line 439).

## Summary
On every point it states, the revision matches what 00 delivers:
- 00's twenty ruff families, including `PLC0415` and `T20`.
- mypy with `strict = true` and `disallow_any_explicit`.
- Hooks run ruff and mypy from `uv.lock`, so a dependency or type stub is added with `uv add` alone and `.pre-commit-config.yaml` is never edited.
- `types-PyYAML` joins the dev group in 6.1, ahead of the first `import yaml` in 6.5. This matches 00's "Effects on later changes", and 00's follow-up grep finds it.
- The 90 % floor is checked by `--cov=keyrotator` in 5.2 and 8.2, while the per-task Verify runs stay free of the floor.

Nothing round 3 approved is broken. The specs are unchanged, and the Scenario coverage table still has exactly one row per scenario: 109 scenarios and 109 rows (63 core/table, 14 core/cli, 2 core/steps, 1 testing/unit-tests, 29 core/lint), with identical names. The one defect is the new 6.1 grep, which a correct implementation fails. It is a one-line fix.

ESCALATE: human
VERDICT: REVISE
