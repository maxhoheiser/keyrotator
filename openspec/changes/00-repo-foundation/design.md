# Design

## Context

The bootstrap commit copied the harness of post-dualezustellung-sdk and res-microservices (proposal.md, Why). What it
enforces today, read on 2026-12-19:

- `[tool.ruff.lint] select = ["D", "E", "F", "I", "W", "TID", "PLC0415", "UP007", "UP045"]`, `exclude = ["docs"]`
  (which replaces ruff's default exclusions; `.gitignore` still keeps `.venv/` and `dist/` out).
- `[tool.mypy]` lists `warn_unused_configs`, `warn_return_any`, `disallow_untyped_defs`, `disallow_incomplete_defs`,
  `check_untyped_defs`, `disallow_any_explicit`, `no_implicit_optional` one by one; no `strict`. `mypy --strict` passes
  on `keyrotator` and `.claude/hooks/planner-guard.py`; on `tests/` and `scripts/` it reports 46 errors.
- `.pre-commit-config.yaml`: 16 hooks. ruff-pre-commit `v0.16.5`, mirrors-mypy `v2.3.1` (no `additional_dependencies`,
  its `args` replacing the hook's default `--ignore-missing-imports`), commitizen `v4.18.0`, detect-secrets `v1.5.0`
  as remote hooks; zizmor and git-secrets as local hooks, zizmor through `uv run`. `uv.lock` holds ruff `0.17.8`, mypy
  `2.5.0`, commitizen `4.20.1`, detect-secrets `1.5.0`, zizmor `1.33.1`. The planning branch's stopgap commit (`Chore:
  keep the ruff-format hook to Python files`, on `main` with the planning pull request) gives the remote `ruff-format`
  hook `types_or: [python, pyi]` in place of its manifest's `[python, pyi, jupyter, markdown]`, with the comment
  "Change 00 replaces this hook". No `default_stages`: commitizen sets `commit-msg`, git-secrets and zizmor
  `pre-commit`, and the other hooks take their manifest's stages or, where it names none, every stage.
- `scripts/ci/classify-changes.sh` counts `.claude/` but its hooks, `.dmux*` and the pull-request template as docs.
- `addopts = "-ra -q --cov=keyrotator --cov-report=term-missing --cov-report=html --cov-report=lcov --cov-branch"`,
  no `fail_under`; the package is two statements, both covered.
- `ci.yml`: `Changes` and six required jobs; `.github/dependabot.yml`: `uv` and `github-actions`, weekly, 14-day
  cooldown. The repository: Dependabot security updates `{"enabled": false}`, Dependabot alerts 404, the `main` ruleset
  requiring the six checks (all read with `gh api`).
- `ruff format --check .` (ruff 0.17.8) reports `openspec/changes/04-rotation-stages/design.md` and
  `openspec/changes/08-neon-logfire-gemini/design.md`: their Python blocks. The narrowed hook leaves them alone at
  commit; `make format` (`ruff format .`) would still rewrite them.

No ARCHITECTURE section governs repository tooling, so no decision here deviates from one and none needs a §13 entry.
The decisions follow AGENTS.md "Rules for every session" (Quality, Code), "Code Philosophy", "Writing Tests",
"Secrets" and "Branch & Git Workflow", and docs/TESTING.md §1 for the harness tests, which tasks 1.1, 1.2 and 3.2
extend to the commands their tests run (Decision 1).

## Goals / Non-Goals

**Goals:**
- Every requirement of the two capabilities is held by a unit test that can fail, or by a command that can fail where
  the behaviour lives on GitHub or in a hook (tasks.md, Scenario coverage).
- The rules that keep a key out of output, out of a command line and out of git are checked by a tool, not by a
  reader, before 01 ports 2,993 lines.
- One version of each tool and one copy of each number: the hook runs what `uv.lock` pins, the floor is written once.

**Non-Goals:**
- Type-checking `tests/` and `scripts/` (46 strict errors today; a change of its own if wanted).
- CD's release semantics: 12's `delivery/releases` specifies the hold, the version, the proof, the tag and the wheel
  check; `delivery/ci-cd` holds only CD's trigger and its write split, which 12 does not.
- The unit and live markers and the no-patch rule of the tests: 01's `testing/unit-tests` (01 task 1.1).
- Changing the release flow, the review workflows or the planner guard: they are specified as they are.

## Decisions

### 1. Two capabilities, split by where a rule is enforced

`delivery/repo-conventions` holds what runs before a pull request exists (hooks, Makefile, session settings, the
planner guard, `make specs`, the poster); `delivery/ci-cd` what GitHub runs. Each requirement names a behaviour a test
already pins (the harness tests of the bootstrap) or one a task adds a test for: `tests/unit/test_repo_rules.py`
(session settings, the dmux merge hook, `.gitignore`, the git-secrets setup, the pull-request template) and
`tests/unit/test_code_rules.py` (ruff, mypy, the formatter, the coverage floor), plus new tests in
`test_commit_gate.py` and `test_ci_workflows.py`.
Both new modules read tracked files and run `git`, `bash` on a tracked script (with a stand-in first on `PATH` where the
script calls a tool) and `ruff` on a source the test writes. docs/TESTING.md §1 names `git`, `make -n` and keyrotator's
`lint` and `targets` for a harness test today, while `test_ci_workflows.py` and `test_classify_changes.py` already run
`bash`. The line grows with the first test that needs each command, in the same task (AGENTS.md "Quality": a document
changes with what it states): task 1.1 adds `bash` on a tracked script or hook (`test_the_dmux_merge_hook_refuses`),
task 1.2 the stand-in first on `PATH` (the git-secrets test) and task 3.2 `ruff` on a source the test writes (the
planted findings). The Code Structure tree of AGENTS.md gains each module in the task that creates it, 1.1 and 3.2.

**The files the new tests read become code.** `test_repo_rules.py` reads `.claude/settings.json`, runs
`.dmux-hooks/pre_merge` and reads `.github/pull_request_template.md`, which `classify-changes.sh` counts as docs today:
a pull request that changed only one of them would skip `Unit Tests` and merge green, and the next code pull request
would fail for it. Task 1.1 therefore gives `is_docs` the first arm `.claude/hooks/* | .claude/settings.json |
.dmux-hooks/*) return 1`, ahead of the `.claude/*` and `.dmux*` arms (a `case` takes the first arm that matches), drops
the template from the docs arm, moves the template from `DOCS_PATHS` to `CODE_PATHS` of `test_classify_changes.py`
and adds the other two there, and rewrites the docs list wherever it is written (the docs-only requirement, `ci.yml`'s
header, the script's comment, AGENTS.md "Writing Tests" item 5), as item 5 asks. `.dmux.defaults.json` stays docs: no
test reads it.

*Rejected:* one capability `delivery/harness`: the post SDK's split has proven itself, and 11 and 12 already name
`delivery/` capabilities beside these two. *Rejected:* specifying CD's release steps here too: 12 states them and two
specs of one behaviour drift.

### 2. The ruff families (AGENTS.md "Code", "Code Philosophy")

`select = ["B", "BLE", "C4", "D", "DTZ", "E", "F", "I", "PGH", "PLC", "PLE", "PLW", "PT", "RUF", "S", "SIM", "T20",
"TID", "UP", "W"]`, each prefix as `ruff linter` of 0.17.8 names it (flake8-bugbear, -blind-except, -comprehensions,
pydocstyle, flake8-datetimez, pycodestyle errors, Pyflakes, isort, pygrep-hooks, Pylint convention, error and warning,
flake8-pytest-style, Ruff-specific, flake8-bandit, flake8-simplify, flake8-print, flake8-tidy-imports, pyupgrade,
pycodestyle warnings):

| Family | Why here |
|---|---|
| `S` | a subprocess (`S603`, `S607`), a URL opener (`S310`), `random` for a secret (`S311`), a weak hash (`S324`), a hard-coded password (`S105`/`S106`): the paths a key can leak or be guessed by |
| `T20` | AGENTS.md "No `print()` outside the CLI's one output path", checked: only a module with a per-file ignore may print |
| `BLE` | a blind `except` hides a failed step that then goes on (AGENTS.md "Keep it simple": no swallowed failure) |
| `DTZ` | a key is due at 90 days (ARCHITECTURE §4): a naive time is a wrong age |
| `B`, `SIM`, `C4`, `RUF`, `PLE`, `PLW`, `PLC` | bugs and dead weight with few false positives; `RUF100` reports a stale suppression |
| `PGH` | a `# noqa` or `# type: ignore` must name its code (`PGH004`, `PGH003`) |
| `PT` | pytest style for the ported and new tests |
| `UP` | the whole family instead of `UP007` and `UP045` alone |

Measured with ruff 0.17.8: on today's tree 383 findings: 348 `S101` (tests), 14 `T201` (scripts, planner guard), 8
`S603`, 6 `S607`, 2 `S105`, 1 `S106` (tests, scripts), 2 `PLW1510`, 1 `RUF015` (tests), 1 `BLE001` (planner guard). On
the key tool 01 ports (`scripts/key_tool.py` of the consumers): 122 `T201`, one each of `S603` (its process runner),
`S310` (its opener), `SIM102` and `DTZ006` (line 2680, a file's modification time printed), and its two
`except Exception` already carry `# noqa: BLE001`; on its tests: 99 `PT018`, 3 `RUF043`, one each of `S106`, `S603`,
`S607`, `C406`, `SIM300`.

*Rejected:* `PLR` (too-many-arguments, magic values: heuristics, 9 findings of no defect today); `FBT`, `TRY`, `EM`,
`PTH`, `ANN`, `N`, `ERA`, `A` (style, or what mypy strict already checks); `select = ["ALL"]` with an ignore list: every
ruff release would add rules to the gate unannounced, so a Dependabot bump would change what the gate checks.

### 3. `PT018` is ignored everywhere

A composite assertion (`assert a and b`) is what 99 assertions of the key tool's tests are, and 01 ports each test with
its name and its assertion (docs/TESTING.md §2). Splitting them would rewrite 99 ported assertions; ignoring the rule
costs a less precise failure message. The comment above `ignore` says so. *Rejected:* a per-file ignore for the ported
modules only: their names are 01's to choose, so this change cannot name them.

### 4. An exception is a per-file ignore with its reason, or a coded `noqa` (AGENTS.md "Quality")

AGENTS.md answers a finding "in the repository's own configuration with a written reason". Every entry of
`[tool.ruff.lint.per-file-ignores]` therefore follows a comment line with its reason, and a test reads the raw table and
fails on an entry without one (tomllib drops comments, so the test reads the text). Today's entries:

```toml
[tool.ruff.lint.per-file-ignores]
# Docstrings are the package's: tests, scripts and hooks need none.
"!keyrotator/**" = ["D"]
# pytest asserts; the tests start git, bash and the hook as processes; a token they name is a placeholder.
"tests/**/*.py" = ["S101", "S105", "S106", "S603", "S607"]
# The harness scripts run gh and the OpenSpec CLI with argument lists and print their reports.
"scripts/**/*.py" = ["S603", "S607", "T201"]
# The hook answers on standard output, and any error it did not expect denies the call.
".claude/hooks/planner-guard.py" = ["BLE001", "T201"]
```

A single line may carry `# noqa: <code>` with its reason in the comment above (the key tool's two `BLE001` lines);
`PGH004` refuses a `noqa` without a code and `RUF100` one that suppresses nothing. 01 adds the entry of its one output
and process module, `keyrotator/safety.py`: `T201` (the one output path, 01 design Decision 6), `S603` (the one process
runner, a value on stdin only), `S310` (the one opener, no redirect): a print, a process or an opener anywhere else in
the package then fails `make lint`. `S603` fires only where the argument list is not all literals (ruff 0.17.8 reports
none for `subprocess.run(["git", "status"])` and one for `["git", *args]`), so the planted sources of the tests build
their list from a parameter; the key tool's runner takes its arguments from its caller, so it is reported. Three
findings no entry answers are fixed: `check=False` on the two `subprocess.run` calls that read the exit code
themselves (`test_ci_workflows.py:409`, `test_classify_changes.py:119`) and `next(iter(bump_map))`
(`test_commit_gate.py:163`). *Rejected:* forbidding inline `noqa`: a whole-module ignore of `BLE001` for the key tool's
two deliberate catches would hide every other one in that module.

### 5. mypy: `strict = true`

`[tool.mypy]` becomes `python_version`, `strict = true`, `disallow_any_explicit = true` (not part of strict),
`warn_unused_configs` (not in 2.5.0's list), `no_implicit_optional`, `show_error_codes`, `pretty`; the four flags in
strict's list (`warn_return_any`, `disallow_untyped_defs`, `disallow_incomplete_defs`, `check_untyped_defs`) are
dropped. mypy 2.5.0's `--help`:
`--strict` enables `--disallow-any-generics`, `--disallow-subclassing-any`, `--disallow-untyped-calls`,
`--disallow-untyped-defs`, `--disallow-incomplete-defs`, `--check-untyped-defs`, `--disallow-untyped-decorators`,
`--warn-redundant-casts`, `--warn-unused-ignores`, `--warn-return-any`, `--no-implicit-reexport`, `--strict-equality`,
`--extra-checks`; the documentation's `strict` entry says the list "may change over time". A mypy bump that strict
grows with is a Dependabot pull request whose gate shows the new findings, fixed there. *Rejected:* keeping the flag
list: it holds four of the thirteen and freezes what someone once copied.

### 6. Every tool the dev group pins runs from the lock in its hook; no `additional_dependencies`

The hooks `ruff-check`, `ruff-format`, `mypy`, `commitizen` and `detect-secrets` move from remote repositories to
local hooks, as zizmor already is; zizmor's entry gains `--frozen`; the file gains `default_stages` as its first key;
the stopgap's comment on `ruff-format` goes with the remote hook, and the local hook keeps `types_or: [python, pyi]`:

```yaml
default_stages: [pre-commit]
# … pre-commit-hooks, actionlint and uv-pre-commit as today, then the one `repo: local` block: these five first,
# git-secrets and zizmor after them as today.
- id: ruff-check
  name: ruff check
  entry: uv run --frozen ruff check --force-exclude --fix
  language: system
  types_or: [python, pyi]
  require_serial: true
- id: ruff-format
  name: ruff format
  entry: uv run --frozen ruff format --force-exclude
  language: system
  types_or: [python, pyi]
  require_serial: true
- id: mypy
  name: mypy
  entry: uv run --frozen mypy keyrotator .claude/hooks/planner-guard.py
  language: system
  types_or: [python, pyi]
  pass_filenames: false
  require_serial: true
- id: commitizen
  name: commitizen check
  entry: uv run --frozen cz check --allow-abort --commit-msg-file
  language: system
  stages: [commit-msg]
- id: detect-secrets
  name: detect-secrets
  entry: uv run --frozen detect-secrets-hook --baseline .secrets.baseline
  language: system
  exclude: ^uv\.lock$
```

Each entry is the remote hook's own (ruff-pre-commit `v0.16.5`: `ruff check --force-exclude` and `ruff format
--force-exclude`, `require_serial`; mirrors-mypy `v2.3.1`: `mypy`, `types_or: [python, pyi]`; commitizen `v4.18.0`:
`cz check --allow-abort --commit-msg-file` at `commit-msg`; detect-secrets `v1.5.0`: `detect-secrets-hook`), run by
`uv run --frozen` (uv: "Run without updating the `uv.lock` file"; `uv run` syncs the `dev` group by default). The hook
ids and stages stay, so `test_commit_gate.py`'s lists hold. The five join the existing `repo: local` block, ahead of
git-secrets and zizmor, so ruff and mypy now run after actionlint and `uv-lock`; neither of those touches a Python
file, so the order changes no result. *Rejected:* keeping today's order, which needs a second `repo: local` block
for ruff and mypy between pre-commit-hooks and actionlint.

**Only commitizen reads the commit message.** pre-commit gives a hook that sets no `stages` in the configuration its
manifest's `stages`, and where the manifest names none either, `default_stages`, which defaults to every stage. `make
prepare` installs the `commit-msg` hook type, so without `default_stages` every hook whose configuration and manifest
name no stage would also run on `.git/COMMIT_EDITMSG`, among them the local `ruff-check`, `ruff-format`, `mypy` and
`detect-secrets` hooks and the `check-vcs-permalinks`, `detect-private-key` and `mixed-line-ending` of task 6.1:
detect-secrets would scan every message, `mixed-line-ending --fix=lf` could rewrite one and `check-vcs-permalinks`
reject one. `default_stages: [pre-commit]` ends that. Six hooks of pre-commit-hooks `v6.0.0` (`check-added-large-files`,
`check-executables-have-shebangs`, `check-shebang-scripts-are-executable`, `destroyed-symlinks`, `end-of-file-fixer`,
`trailing-whitespace`) declare `[pre-commit, pre-push, manual]` in their manifest, which wins over `default_stages`;
none names `commit-msg`, and no `pre-push` hook type is installed. A test reads the configuration (`default_stages`, and
no hook but commitizen naming a stage other than `pre-commit`); task 2.1's Verify runs the `commit-msg` stage over every
hook and sees commitizen alone, which also covers the manifests the test cannot read. *Rejected:* `stages: [pre-commit]`
on every hook: one copy of the line per hook, which the next hook forgets.

**The rule** (asked for by the owner for the mypy hook): no hook declares `additional_dependencies`. A change that adds
a runtime dependency, an extra or a type stub does it with `uv add` alone; the mypy hook then sees it, because it runs
in the project's environment. Two tests pin it: every hook of a tool the dev group pins runs `uv run --frozen <tool>`,
and the mypy hook's paths equal `make lint`'s.

Evidence: the remote hooks run ruff `0.16.5`, mypy `2.3.1` and commitizen `4.18.0` where `make lint` and CI run
`0.17.8`, `2.5.0` and `4.20.1`; ruff-pre-commit `v0.16.5`'s `ruff-format` takes `types_or: [python, pyi, jupyter,
markdown]` (the stopgap overrides it until this change replaces the hook). 01 (task 6.1), 03 (task 2.1) and 08 (task
2.1) each plan to copy versions into `additional_dependencies`; 02 adds Pydantic (task 1.2) and moves PyYAML to the
runtime (task 6.1) without doing so, which would fail every commit on `import-not-found` from then on.

*Rejected:* mirrors-mypy with every runtime dependency pinned in `additional_dependencies` at the version `uv.lock`
holds, and a test that the two agree: Dependabot's `uv` and `pre-commit` ecosystems would move the two copies in
separate pull requests, each red under that test until the other lands, and every new dependency is an edit in two
places. *Rejected:* remote hooks without pins of their own tools' versions: today's drift. *Cost:* a hook needs `uv` and
the project's environment; `make prepare` builds it, CI's `Pre-commit` job runs `uv sync --frozen --group dev` first,
and a dmux worktree syncs on creation (`.dmux-hooks/worktree_created`).

### 7. One formatter, and prose is not formatted

`ruff format` stays the one formatter: it is what the hooks and `make format` already run, it shares ruff's
configuration (line length 120), and two formatters would rewrite each other's output. *Rejected:* black beside or
instead of it: a second tool, a second hook and a second dependency for the same layout. A test fails on a black hook,
a `[tool.black]` table or a black dependency.

Ruff formats the Python blocks of Markdown files by default since 0.16.0 (its BREAKING_CHANGES), and its documentation
disables that with `extend-exclude = ["*.md"]`. A planning document's blocks illustrate; they are not code, and a format
run over them changes the plan's digest, so `make specs` voids the change's review. `[tool.ruff]` gets
`extend-exclude = ["docs", "*.md"]` in place of `exclude = ["docs"]`, which also restores ruff's default exclusions.
`make lint` gains `ruff format --check .` between `ruff check .` and mypy, and CI's `Ruff Lint` a step `Check
formatting` with `uv run ruff format --check .`: the dmux gate runs `make lint`, not the hooks, so an unformatted file
is found there and not first in CI's `Pre-commit`. *Rejected:* formatting the blocks: it rewrites reviewed plans.

### 8. The coverage floor: 90 %, written once, measured where the whole suite runs

`[tool.coverage.report] fail_under = 90`, over lines and branches (`[tool.coverage.run] branch = true`) of
`keyrotator/`. pytest-cov applies it to every run that measures coverage (its changelog, 2.0.0: `--cov-fail-under` is
"automatically activated if there's a `[report] fail_under = ...`"), so `addopts` becomes `-ra -q` and coverage is
measured only where the whole unit suite runs: CI's `Unit Tests` (`uv run pytest tests/unit -v --cov=keyrotator
--cov-report=term-missing`) and `make test-cov` (its flags stay). Otherwise every one-file run of a task's Verify line,
and 10's live suite, would fail on the floor.

The rule: the floor is 90 from this change on (today 2 of 2 statements, 100 %). It never falls: a change below it adds
tests in its own pull request; raising it is a one-line change. AGENTS.md "Writing Tests" item 6 (task 7.1) states the
floor, where it is measured and this rule, and is where a lowering is recorded: the pull request that lowers
`fail_under` changes item 6 in the same commit, with the new number and its reason in one sentence. `Unit Tests` failing
also means CD's proof finds no green run for that commit. *Rejected:* an ARCHITECTURE §13 entry for a lowering: §13
records deviations from a section above it, and no ARCHITECTURE section governs repository tooling (Context), so the
floor would have no section to deviate from. *Rejected:* enforcing it from 01 on: there is nothing to wait for, and 01
writes its tests with its code. *Rejected:* `--cov-fail-under=90` on CI's command alone: a second copy of the number
beside `make test-cov`'s.

### 9. The dependency audit: `uv audit`

A job `Dependency Audit` in `ci.yml`, without `needs` or `if`:

```yaml
audit:
  name: Dependency Audit
  runs-on: ubuntu-latest
  timeout-minutes: 5
  steps:
    - name: Checkout
      uses: actions/checkout@v7
    - name: Setup Python
      uses: actions/setup-python@v7
      with:
        python-version: "3.13"
    - name: Setup uv
      uses: astral-sh/setup-uv@68559e99cc807c1eb7e9238fd43a15bba460eec2 # v10.3.3
      with:
        # uv audit is a preview: the audit runs the uv release its exit codes were proven with; a bump is its own PR.
        version: "0.13.15"
        enable-cache: true
    # uv audit is a preview command of uv; the flag names the preview on purpose.
    - name: Audit the locked dependencies
      run: uv audit --frozen --preview-features audit
```

`uv audit` reads `uv.lock` without locking (`--frozen`), audits every group and extra unless told otherwise, queries OSV
at `https://api.osv.dev/` (the URL used when no `--service-url` is given) and exits 1 when a finding is a vulnerability
(uv source at `0.13.15`: `crates/uv-audit-operations/src/lib.rs`, `AuditResults::exit_status`); it is the preview
feature `AuditCommand`, alias `audit` (`crates/uv-preview/src/lib.rs`). An advisory with no fix yet is ignored only with
`--ignore-until-fixed <id>` and its reason in a comment above the step, in a pull request of its own; that flag reports
the advisory again once a fix exists (`crates/uv-cli/src/lib.rs`). The job runs on docs-only changes too: an advisory
published between two code changes fails the next run, and on `main` the CD proof then finds no green run, so nothing is
released with a known vulnerability. It reads no secret and names no environment.

**Measured, not only read** (uv 0.13.15, 2026-12-19, a scratch project outside the repository): a lock whose one
dependency is `requests==2.31.0` makes `uv audit --frozen --preview-features audit` exit 1 and list three advisories
by their `PYSEC-` ids, among them `PYSEC-2026-1873` ("Fixed in: 2.32.0"), whose alias CVE-2024-35195 appears only in its
"Advisory information" link `https://nvd.nist.gov/vuln/detail/CVE-2024-35195`; the same lock with `--service-url
http://127.0.0.1:9/`, a closed loopback port, makes it exit 2 (`tcp connect error`). Task 8.1's Verify repeats both
under `.pr-review/` in the worktree, so the exit codes are proven with the uv the job pins.

**The uv version is pinned in this job only** (owner's decision, 2026-12-19): setup-uv's `version` input installs that
exact release (setup-uv README, "Inputs"; without it setup-uv looks for `required-version` and else installs the
latest). A preview release can change the audit's exit codes, so the required check never moves to a new uv by
itself. A bump is a pull request of its own (`CI:` prefix) that changes `version:` and reruns task 8.1's two Verify
checks with the new uv; Dependabot's `github-actions` ecosystem keeps moving `setup-uv` itself (the hash and its `#
v<version>` comment), never the `version:` input. A test pins that the input is an exact `X.Y.Z`. The other jobs keep
the latest uv: `uv sync --frozen`, `uv run` and `uv build` are stable commands, and `uv.lock` already fixes what they
install. *Rejected:* `[tool.uv] required-version` for every job: it would also bind every developer's uv and the
`uv-lock` hook to one release for the sake of one preview command. *Rejected:* staying on the latest uv: a preview
change could turn the required check green without an audit.

*Rejected:* pip-audit over `uv export`: a dependency of the dev group with its own tree to audit, and an export step;
it stays the fallback if `uv audit` changes shape while in preview. *Rejected:* osv-scanner: a further binary and a
third-party action beside the hash-pinned `setup-uv`. *Rejected:* gating the job like `Build Package`: a docs-only push
on `main` would then pass with a published advisory.

### 10. Dependabot: the `pre-commit` ecosystem, and security updates as a setting

`.github/dependabot.yml` gains `pre-commit` (weekly on Monday, `cooldown.default-days: 14`, prefix `Chore`, one group
`hooks` for every hook) for the remote hooks left: pre-commit-hooks, actionlint and uv-pre-commit (whose `uv-lock` runs
uv `0.9.9` today). Security updates are no part of the file: the owner enables Dependabot alerts and Dependabot security
updates in the repository's settings (🖐). A security update ignores the cooldown and takes the ecosystem's commit
prefix (Vendor facts). `pre-commit` receives version updates only; its tools that matter for a vulnerability now run
from `uv.lock`, which the `uv` ecosystem's security updates cover.

### 11. The hygiene hooks

From pre-commit-hooks `v6.0.0` (already pinned): `check-json`, `check-case-conflict`, `check-executables-have-shebangs`,
`check-shebang-scripts-are-executable`, `check-symlinks`, `destroyed-symlinks`, `check-vcs-permalinks`,
`detect-private-key` and `mixed-line-ending` with `--fix=lf`. Today's tree passes each: every tracked JSON file parses,
every executable has a shebang and every shebang file is executable, the seven symlinks under `.claude/skills/`
resolve, every file is LF, no tracked file holds a private key header and no GitHub link with a line anchor names a
branch. `detect-private-key` repeats git-secrets' private-key pattern on purpose: it runs wherever pre-commit runs,
where the git-secrets hook needs Homebrew's binary path, and it prints only the file's name. `mixed-line-ending` takes
`--fix=lf` because its default `--fix=auto` rewrites only a file that mixes endings and leaves one whose lines all end
in CRLF as it is; a test pins the `args`, and task 6.1's Verify uses an all-CRLF file, which only `lf` rewrites.
*Rejected:* codespell (identifiers and vendor names to allow-list, never measured here; a change of its own if wanted),
`pretty-format-json` (rewrites fixtures copied verbatim from a vendor), `name-tests-test` (fixtures and `conftest.py`
under `tests/`), `check-illegal-windows-names` (no Windows checkout).

### 12. The required checks

The `main` ruleset gains `Dependency Audit` once the merge's CI run has produced the check (🖐): before that, requiring
it would block every pull request on a check no run reports. `REQUIRED_CHECKS` and `ALWAYS_RUN_JOBS` of
`test_ci_workflows.py` gain it in the same commit as the job; `ci.yml`'s header comment and docs/WORKFLOW.md (Workflow
2, step 8) name seven checks.

## Vendor facts

None of these is a vendor keyrotator calls, so ARCHITECTURE §6's connectors are untouched; the GitHub facts join
docs/VENDOR-FACTS.md §7 (task 8.2).

| Fact | Source |
|---|---|
| Dependabot `uv`: version and security updates supported; `github-actions`: both; `pre-commit`: version updates only, it "can update hook revisions in `.pre-commit-config.yaml`" | https://docs.github.com/en/code-security/dependabot/ecosystems-supported-by-dependabot/supported-ecosystems-and-repositories (read 2026-12-19) |
| `cooldown` is "only available for *version* updates, not *security* updates"; `default-days` supported for `uv`, `github-actions` and `pre-commit`; `groups.applies-to` takes `version-updates` (default) or `security-updates`; "All commit messages follow the defined pattern, unless `target-branch` defines updates to a non-default branch" | https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference |
| Security updates are enabled under Settings, Advanced Security, "Dependabot security updates" | https://docs.github.com/en/code-security/dependabot/dependabot-security-updates/configuring-dependabot-security-updates |
| `GET /repos/{owner}/{repo}/automated-security-fixes`: 200 with `enabled`, `paused`, or 404; `GET /repos/{owner}/{repo}/vulnerability-alerts`: 204 enabled, 404 not | https://docs.github.com/en/rest/repos/repos?apiVersion=2022-11-28 |
| The rules of a branch: `GET /repos/{owner}/{repo}/rules/branches/{branch}`, `required_status_checks[].context` | https://docs.github.com/en/rest/repos/rules?apiVersion=2022-11-28#get-rules-for-a-branch (read 2026-12-19; also 11's task 4.1); read with `gh api` on 2026-12-19: the six checks |
| pre-commit-hooks `v6.0.0` hook ids; `detect-private-key` prints `Private key found: <file>`; `check-vcs-permalinks` matches `https://github.com/[^/ ]+/[^/ ]+/blob/(?![a-fA-F0-9]{4,64}/)([^/. ]+)/[^# ]+#L\d+` | https://github.com/pre-commit/pre-commit-hooks/blob/v6.0.0/.pre-commit-hooks.yaml, `pre_commit_hooks/detect_private_key.py`, `pre_commit_hooks/check_vcs_permalinks.py` at the tag |
| The remote hooks' definitions | `.pre-commit-hooks.yaml` of astral-sh/ruff-pre-commit `v0.16.5`, pre-commit/mirrors-mypy `v2.3.1`, commitizen-tools/commitizen `v4.18.0`, Yelp/detect-secrets `v1.5.0`, each at its tag |
| OSV's API is uv audit's default service; `--ignore-until-fixed` reports an advisory again once a fix exists | https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-cli/src/lib.rs, `AuditArgs` (read 2026-12-19): `--service-url` "If not provided, the default URL for the selected service will be used", the format's default URL for OSV being `https://api.osv.dev/`; `uv audit --help` of 0.13.15: `--service-format` "[default: osv]", `--ignore-until-fixed` "Ignore a vulnerability by ID, but only while no fix is available" |
| `uv audit` exits 1 on a vulnerability and is the preview feature `audit` | https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-audit-operations/src/lib.rs (`AuditResults::exit_status`), https://github.com/astral-sh/uv/blob/0.13.15/crates/uv-preview/src/lib.rs; measured 2026-12-19 (Decision 9) |
| setup-uv's `version` input installs that uv release; without it the action reads `required-version` and else installs the latest | https://github.com/astral-sh/setup-uv/blob/main/README.md ("Inputs", "Install a required-version or latest (default)"), read 2026-12-19 |

## Libraries and tools, where verified

| Tool | Shape used | Verified |
|---|---|---|
| ruff 0.17.8 | the prefixes of Decision 2; `per-file-ignores`; `extend-exclude = ["*.md"]` disables Markdown formatting; Markdown formatting default since 0.16.0; `--stdin-filename` applies per-file ignores | context7 `/astral-sh/ruff` (docs/configuration.md, docs/formatter.md, BREAKING_CHANGES.md, crates/ruff_linter/src/registry.rs); `ruff linter` and `ruff rule <code>` of the installed 0.17.8 |
| mypy 2.5.0 | `strict`, the flags it enables, `disallow_any_explicit` outside it | context7 `/python/mypy` (config_file.rst `strict`); `mypy --help` of the installed 2.5.0 |
| pytest-cov 7.1.0 | `fail_under` of `[report]` activates `--cov-fail-under` | context7 `/pytest-dev/pytest-cov` (changelog 2.0.0) |
| uv 0.13.15 | `uv audit` (`--frozen`, `--ignore-until-fixed`, `--service-url`, exit 1 on a vulnerability, exit 2 without the service, preview `audit`); `uv run --frozen`; `dev` synced by default | context7 `/astral-sh/uv` (uv source and docs/concepts/projects/dependencies.md); `uv audit --help`, `uv run --help` of the installed 0.13.15; both exit codes run on a scratch lock (Decision 9) |
| setup-uv `v10.3.3` | `version: "<X.Y.Z>"` beside `enable-cache` | context7 `/astral-sh/setup-uv` (README "Inputs", docs/advanced-version-configuration.md) |
| pre-commit 4.7.0 (stages) | a configuration's `stages` wins, then the manifest's, then `default_stages`, which defaults to every stage | context7 `/pre-commit/pre-commit.com` (sections/advanced.md, "Confining hooks to run at certain stages": "If `stages` is not set in either of those places the default value will be pulled from the top-level `default_stages` option (which defaults to _all_ stages)"); the six manifests of pre-commit-hooks `v6.0.0` that declare `stages`; task 2.1's Verify runs the `commit-msg` stage |
| pre-commit 4.7.0 | `repo: local`, `language: system`, `types_or`, `pass_filenames`, `require_serial`, `stages` | the four remote hooks' definitions above, which use the same keys |

## Risks / Trade-offs

- [01's port meets the wider rules] → measured (Decision 2): beyond the 122 prints, which 01's one output path answers
  with a per-file ignore, four findings in the module and eight kinds in the tests; `PT018` is ignored for the port.
- [A ruff or mypy bump by Dependabot brings new findings] → the gate of that pull request shows them; they are fixed
  there, as any other.
- [A new advisory blocks every pull request, docs included] → Dependabot's security update is the fix; an advisory
  with no fix yet takes `--ignore-until-fixed` with its reason; the owner's ruleset bypass stays.
- [`uv audit` is a preview command] → the audit job pins uv `0.13.15`, whose exit codes task 8.1 proves (1 on a
  vulnerable lock, 2 without the service); a preview change reaches the required check only through the pull request
  that bumps `version:`, which reruns that proof (Decision 9). pip-audit over `uv export` is the fallback, a change of
  its own.
- [OSV or the runner's network fails] → `uv audit` exits 2 (measured, Decision 9): the required check turns red on
  every pull request, docs-only ones included, and never green without an audit. The answer is to re-run the failed job
  (`gh run rerun <id> --failed`, or "Re-run failed jobs") once OSV answers; an outage that outlasts a merge the owner
  needs is the owner's ruleset bypass, never `continue-on-error` or a removed check.
- [The key tool's own coverage is unmeasured] → if 01 lands below 90 %, its pull request adds tests or lowers the floor
  in AGENTS.md "Writing Tests" item 6 with its reason (Decision 8).
- [Local hooks need `uv` and a synced environment] → `make prepare`, CI's sync step and the worktree hook provide it;
  a missing `uv` fails the commit at once with the shell's error.
- [Until this change lands, `make format` rewrites the Python blocks of a planning document] → the stopgap already keeps
  the `ruff-format` hook to Python files, so a commit leaves plans alone; `ruff format .` (`make format`) would still
  rewrite `04-rotation-stages/design.md` and `08-neon-logfire-gemini/design.md` and void their review records, so no
  session runs `make format` on a branch that carries open plans before task 4.1 lands.
- [A later plan is applied before it is brought in line] → 01, 02, 03, 08, 11 and 12 are planned as they are on disk and
  conflict with this change (Effects on later changes). Linear's blockers (MAX-18 blocks MAX-5, MAX-7, MAX-13, MAX-14;
  02 and 12 wait for 01 and 11) hold them until this change merges; from then on the Workflow follow-up of tasks.md and
  the hand-back name the `/openspec-update-change` run each needs. Where one is skipped, the gate stops the apply of 01,
  02, 03 and 08 at the task that conflicts (`test_no_hook_declares_its_own_dependencies`, `T201` in `make lint`, mypy
  without `types-PyYAML` once the package imports `yaml`); no test reads the edits of 11 (a count in its text) or 12 (a
  requirement of `openspec/specs/`), so they rest on the update alone.

## Open Questions

None that changes the specs, the approach or the tasks. When `uv audit` leaves preview, `--preview-features audit`
becomes redundant and is removed in a pull request of its own.

## Effects on later changes

01, 02, 03, 08 and 11 carry an approving review and 12 is in its own review rounds; all six stay as they are on disk in
this pull request (owner's decision, 2026-12-19): rewriting them here would void their review records for edits that
only matter once each is applied. Instead `/openspec-update-change <id>` runs on each in a planner session before its
apply, with a review round of its own (for 12, a revision it gets anyway may carry its edit), and Linear records MAX-18
blocking MAX-5 (01), MAX-7 (03), MAX-13 (08) and MAX-14 (11); 02 (MAX-6) waits for 01 and 12 (MAX-16) for 11 already, so
neither needs a blocker of its own. The updates are the `## Workflow follow-up` of tasks.md, not tracked tasks (owner's
decision, 2026-12-19): this change is archived after its merge, so both capabilities are in `openspec/specs/` while the
updates run and 12's MODIFIED delta has the requirement it changes; the hand-back names each of the six plans as open
until it is updated. The edits:

- 01: drop task 6.1's edit of the mypy hook's `additional_dependencies`; task 3.1, which creates `keyrotator/safety.py`,
  adds its per-file ignore (`T201` the one output path, `S603` the one process runner with a value on stdin only,
  `S310` the one opener with no redirect), each reason in the comment line above; the key tool's two `# noqa: BLE001`
  lines are ported with their reason in the comment above each; `datetime.fromtimestamp` at the key tool's line 2680
  gets a time zone (`DTZ006`); the nested `if` the key tool's one `SIM102` names is collapsed; its ported tests fix
  `RUF043` (three), `C406` and `SIM300` (one each), while `S106`, `S603` and `S607` are answered by the tests' entry.
  Its task 1.1 marks this change's two new test modules with the others.
- 02: no hook edit for Pydantic or PyYAML; `types-PyYAML` joins the dev group (`uv add --group dev types-PyYAML`),
  which `mypy --strict` needs once `keyrotator/` imports `yaml`.
- 03 (task 2.1) and 08 (task 2.1): drop their edit of the hook's `additional_dependencies`; 08's `types-boto3[s3]`
  stays in the dev group. 01, 03 and 08 also drop the lines of their proposal.md and design.md that plan that edit.
- 11: eight required checks, not seven: proposal.md (docs/WORKFLOW.md names eight), design.md's Context row
  (`REQUIRED_CHECKS` holds seven names, not six) and D8 (`Dependency Audit` beside the jobs that always run), task 3.2
  (`REQUIRED_CHECKS` gains `Key Table` after `Dependency Audit`, `ci.yml`'s header and docs/WORKFLOW.md step 8 say
  eight) and task 4.1's Verify (the ruleset lists the eight); `make lint` ends with `keyrotator lint` after the three
  commands of this change.
- 12: its task 1.1 makes `docs/ADOPTING.md` code ahead of `docs/*` (its D7), which turns this change's requirement "A
  docs-only change skips the build and the unit tests" false once both are archived, and no test or `make specs` would
  notice. Its update adds a MODIFIED delta of `delivery/ci-cd` with that requirement whole, its docs list reading
  `docs/` but `docs/ADOPTING.md`, and a scenario (a pull request that changes only `docs/ADOPTING.md` makes the
  classifier write `code=true`) mapped in its Scenario coverage to the `test_classify_changes.py` case of its task 1.1;
  its proposal lists `delivery/ci-cd` under Modified Capabilities. A delta cannot wait for 12's apply: any plan edit
  there voids its review.
