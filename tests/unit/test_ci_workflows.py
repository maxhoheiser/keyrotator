"""The workflows under ``.github/workflows/``, pinned by the gate instead of by a reviewer's eye
(post-dualezustellung-sdk's ``tests/unit/test_ci_workflows.py``, adapted).

Every failure here is one that shows only on GitHub, and late: a required check no run produces blocks every merge
for ever; a path filter leaves the checks pending; a docs-only gate lost runs the build and the tests for nothing; a
secret read without an environment reaches every job; a tool resolved at run time runs beside the write token; a
renamed job makes CD refuse every release. The files are parsed with PyYAML and their raw
lines are read for the comments of ``uses:``. CD's proof and tag steps are run as written, with ``bash -e``, in a git
repository built under the test's temporary directory, a bare repository standing in for ``origin`` and a stand-in
``gh`` first on ``PATH``, so neither GitHub's CLI nor the network is reached.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
from collections import defaultdict
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
WORKFLOW_FILES = sorted(path.name for path in WORKFLOWS.glob("*.yml"))

# The seven required checks of the `main` ruleset: every job of ci.yml but `changes`.
REQUIRED_CHECKS = ["Build Package", "Ruff Lint", "Mypy", "Unit Tests", "OpenSpec", "Pre-commit", "Dependency Audit"]
GATED_JOBS = ["build", "unit-tests"]
ALWAYS_RUN_JOBS = ["lint", "typecheck", "specs", "pre-commit", "audit"]
GATE = "${{ !cancelled() && needs.changes.outputs.code != 'false' }}"
REF_PINNED = ("actions/",)
ZIZMOR_POLICIES = {"actions/*": "ref-pin", "*": "hash-pin"}
# A secret a job reads from a store. GITHUB_TOKEN is no line of any store: GitHub makes one for each run.
STORED_SECRET = re.compile(r"\bsecrets\.(?!GITHUB_TOKEN\b)[A-Z][A-Z0-9_]*")
USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(?P<action>[^@\s]+)@(?P<ref>\S+)(?:\s+#\s*(?P<comment>.*?))?\s*$")
HASH = re.compile(r"^[0-9a-f]{40}$")
EXACT_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
BARE_IGNORE = re.compile(r"--ignore(?![-\w])")
VERSION_COMMENT = re.compile(r"^v\d+(\.\d+)*$")

PROOF_STEP = "Require a green CI run for the code of this commit"
INSTALL_STEP = "Create clean environment and install wheel"
CHECK_STEP = "Check the installed package"
TAG_STEP = "Push the tag while this commit heads main"
RELEASE_STEP = "Create GitHub Release"

Job = Mapping[str, Any]
Step = Mapping[str, Any]


def workflow(file_name: str) -> dict[str, Any]:
    parsed: dict[str, Any] = yaml.safe_load((WORKFLOWS / file_name).read_text(encoding="utf-8"))
    return parsed


def triggers(parsed: Mapping[str, Any]) -> dict[str, Any]:
    """The ``on:`` key. PyYAML reads YAML 1.1, where an unquoted ``on`` is the boolean ``True``."""
    on: dict[str, Any] = parsed["on"] if "on" in parsed else parsed[True]
    return on


def jobs(file_name: str) -> dict[str, Job]:
    found: dict[str, Job] = workflow(file_name)["jobs"]
    return found


def all_jobs() -> Iterator[tuple[str, str, Job]]:
    for file_name in WORKFLOW_FILES:
        for job_id, job in jobs(file_name).items():
            yield file_name, job_id, job


def steps(file_name: str, job_id: str) -> list[Step]:
    found: list[Step] = jobs(file_name)[job_id]["steps"]
    return found


def step_named(file_name: str, job_id: str, name: str) -> Step:
    for step in steps(file_name, job_id):
        if step.get("name") == name:
            return step
    raise AssertionError(f"{file_name}: {job_id} has no step {name!r}")


def step_index(file_name: str, job_id: str, name: str) -> int:
    return [step.get("name") for step in steps(file_name, job_id)].index(name)


def commands(step: Step) -> list[str]:
    """The step's ``run:`` text as commands, backslash continuations joined."""
    return [line.strip() for line in str(step.get("run", "")).replace("\\\n", " ").splitlines() if line.strip()]


def unlocked(command: str) -> str | None:
    """Why ``command`` would run a tool that uv.lock does not pin, or ``None``."""
    if re.search(r"\buvx\b", command):
        return "uvx"
    if "uv pip install" in command:
        if "--require-hashes" in command or "--no-deps" in command:
            return None
        return "uv pip install without --require-hashes or --no-deps"
    for tool in ("pip install", "python -m build", "uv build"):
        if tool in command:
            return tool
    return None


def uses_lines() -> Iterator[tuple[str, int, re.Match[str]]]:
    for file_name in WORKFLOW_FILES:
        for number, line in enumerate((WORKFLOWS / file_name).read_text(encoding="utf-8").splitlines(), start=1):
            if match := USES.match(line):
                yield file_name, number, match


def test_every_required_check_is_exactly_one_job_of_ci() -> None:
    names = [job.get("name") for job in jobs("ci.yml").values()]

    for check in REQUIRED_CHECKS:
        assert names.count(check) == 1, f"{check} is required but {names.count(check)} jobs of ci.yml carry the name"


def test_every_job_of_ci_but_changes_is_required() -> None:
    ci = jobs("ci.yml")
    names = {job.get("name") for job_id, job in ci.items() if job_id != "changes"}

    assert names == set(REQUIRED_CHECKS), {
        "in ci.yml but not required": sorted(names - set(REQUIRED_CHECKS), key=str),
        "required but not a job": sorted(set(REQUIRED_CHECKS) - names),
    }
    assert ci["changes"]["name"] == "Changes"


def test_no_job_of_ci_declares_a_strategy() -> None:
    """A matrix turns one check name into one per leg, and the ruleset requires the bare name, which no run then
    produces."""
    with_strategy = [job_id for job_id, job in jobs("ci.yml").items() if "strategy" in job]

    assert not with_strategy, f"jobs of ci.yml with a strategy: {with_strategy}"


def test_ci_carries_no_path_filter() -> None:
    """A workflow skipped by a path filter produces no check run at all, so its required checks stay pending and
    block the merge, while a job skipped by its `if` reports `skipped`, which the ruleset counts as passing."""
    for event, spec in triggers(workflow("ci.yml")).items():
        if isinstance(spec, dict):
            assert "paths" not in spec, f"on.{event}.paths"
            assert "paths-ignore" not in spec, f"on.{event}.paths-ignore"


@pytest.mark.parametrize("file_name", WORKFLOW_FILES)
def test_every_job_declares_its_runner(file_name: str) -> None:
    """Without `runs-on` GitHub refuses the whole file and no job of it reports anything."""
    missing = [job_id for job_id, job in jobs(file_name).items() if "runs-on" not in job]

    assert not missing, f"{file_name}: {missing}"


@pytest.mark.parametrize("job_id", GATED_JOBS)
def test_the_build_and_test_jobs_skip_on_a_docs_only_change(job_id: str) -> None:
    job = jobs("ci.yml")[job_id]

    assert job.get("needs") == "changes", f"{job_id}: needs {job.get('needs')!r}"
    assert job.get("if") == GATE, f"{job_id}: if {job.get('if')!r}"


@pytest.mark.parametrize("job_id", ALWAYS_RUN_JOBS)
def test_the_other_required_jobs_always_run(job_id: str) -> None:
    job = jobs("ci.yml")[job_id]

    assert "needs" not in job, f"{job_id} waits for {job['needs']!r}"
    assert "if" not in job, f"{job_id} has the condition {job['if']!r}"


@pytest.mark.parametrize(
    ("job_id", "expected"),
    [
        ("lint", ["uv run ruff check .", "uv run ruff format --check ."]),
        ("typecheck", ["uv run mypy keyrotator .claude/hooks/planner-guard.py"]),
    ],
)
def test_the_lint_and_type_jobs_run_the_gate_commands(job_id: str, expected: list[str]) -> None:
    """The two jobs run what `make lint` runs, in the environment uv.lock describes."""
    runs = [commands(step) for step in steps("ci.yml", job_id)]
    synced = runs.index(["uv sync --frozen --group dev"])

    assert runs[synced + 1 :] == [[command] for command in expected], runs


def test_unit_tests_measure_coverage_against_the_floor() -> None:
    """pytest's addopts measure nothing, so only this run applies fail_under, and CD's proof needs it green."""
    assert commands(step_named("ci.yml", "unit-tests", "Run unit tests")) == [
        "uv run pytest tests/unit -v --cov=keyrotator --cov-report=term-missing"
    ]


def test_the_pre_commit_job_runs_every_hook_and_checks_the_commits() -> None:
    """git-secrets prints the whole matching line, so it runs in a silent step of its own; every other hook runs with
    `--all-files`; and `pre-commit run` leaves out the commit-msg stage, so the commits get a check of their own."""
    secrets = commands(step_named("ci.yml", "pre-commit", "Run git-secrets"))
    hooks = step_named("ci.yml", "pre-commit", "Run the other pre-commit hooks")
    messages = step_named("ci.yml", "pre-commit", "Check the commit messages")

    assert secrets[0] == "if ! git secrets --pre_commit_hook > /dev/null 2>&1; then", secrets
    assert hooks["env"] == {"SKIP": "git-secrets"}
    assert commands(hooks) == ["uv run pre-commit run --all-files"]
    assert messages["if"] == "github.event_name == 'pull_request'"
    assert any("cz check --rev-range" in command for command in commands(messages)), commands(messages)


def test_the_audit_runs_uv_audit_over_the_lock() -> None:
    """`uv audit` is a preview command: the job pins the uv release whose exit codes were proven (1 on a known
    vulnerability, 2 without the service), and an advisory is ignored only until a fix exists."""
    audit = jobs("ci.yml")["audit"]
    setup_uv = step_named("ci.yml", "audit", "Setup uv")
    bare = [command for step in audit["steps"] for command in commands(step) if BARE_IGNORE.search(command)]

    assert EXACT_VERSION.match(str(setup_uv["with"]["version"])), setup_uv["with"]
    assert commands(audit["steps"][-1]) == ["uv audit --frozen --preview-features audit"]
    assert not bare, f"commands that ignore an advisory for good: {bare}"
    assert "environment" not in audit


def test_dependabot_updates_each_ecosystem_weekly_after_the_cooldown() -> None:
    """A version update waits two weeks after its release; a security update is the repository's setting and waits
    for nothing."""
    config = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    updates = {update["package-ecosystem"]: update for update in config["updates"]}

    assert list(updates) == ["uv", "github-actions", "pre-commit"]
    for ecosystem, update in updates.items():
        assert update["schedule"] == {"interval": "weekly", "day": "monday"}, ecosystem
        assert update["cooldown"] == {"default-days": 14}, ecosystem
    assert [update["commit-message"]["prefix"] for update in updates.values()] == ["Chore", "CI", "Chore"]
    assert updates["uv"]["groups"] == {"dev-tools": {"dependency-type": "development"}}
    assert updates["github-actions"]["groups"] == {"actions": {"patterns": ["*"]}}
    assert updates["pre-commit"]["groups"] == {"hooks": {"patterns": ["*"]}}


def test_the_classifier_runs_with_the_event_values_from_env() -> None:
    changes = jobs("ci.yml")["changes"]

    assert changes["env"] == {
        "EVENT": "${{ github.event_name }}",
        "BASE_REF": "${{ github.base_ref }}",
        "BEFORE": "${{ github.event.before }}",
        "AFTER": "${{ github.sha }}",
    }
    assert changes["outputs"] == {"code": "${{ steps.classify.outputs.code }}"}
    assert step_named("ci.yml", "changes", "Classify the changed files")["run"] == "bash scripts/ci/classify-changes.sh"
    assert step_named("ci.yml", "changes", "Checkout")["with"] == {"fetch-depth": 0}


def test_a_secret_is_read_from_an_environment_and_never_from_the_repository() -> None:
    """A secret of the repository or of the organisation is handed to every job of every workflow; a secret of an
    environment only to the jobs that name it."""
    bare = [
        f"{file_name}: {job_id}"
        for file_name, job_id, job in all_jobs()
        if "environment" not in job and STORED_SECRET.search(yaml.safe_dump(dict(job)))
    ]
    outside = [
        file_name
        for file_name in WORKFLOW_FILES
        if STORED_SECRET.search(yaml.safe_dump(workflow(file_name) | {"jobs": {}}))
    ]

    assert not bare, f"jobs that read a secret and name no environment: {bare}"
    assert not outside, f"workflows that read a secret outside a job: {outside}"


def test_only_the_reviews_name_an_environment() -> None:
    """No job of CI or CD reads a secret; the one environment is the reviews' `pr-review`, which holds their key."""
    named = {
        f"{file_name}: {job_id}": job["environment"] for file_name, job_id, job in all_jobs() if "environment" in job
    }

    assert named == {"pr_agent.yml: pr_agent": "pr-review", "review.yml: review": "pr-review"}, named


def test_the_cd_version_job_cannot_write_and_only_the_release_job_can() -> None:
    cd = jobs("cd.yml")

    assert workflow("cd.yml")["permissions"] == {"contents": "read"}
    assert cd["version"]["permissions"] == {"contents": "read", "actions": "read"}
    assert cd["release"]["permissions"] == {"contents": "write"}
    assert step_named("cd.yml", "version", "Checkout")["with"]["persist-credentials"] is False


def test_no_step_runs_uvx() -> None:
    found = [
        f"{file_name}: {job_id}: {step.get('name')}"
        for file_name, job_id, job in all_jobs()
        for step in job.get("steps", [])
        if any(re.search(r"\buvx\b", command) for command in commands(step))
    ]

    assert not found, f"steps that run uvx: {found}"


def test_no_unlocked_tool_runs_beside_the_write_token() -> None:
    found = {
        f"{step.get('name')}: {command}": reason
        for step in steps("cd.yml", "release")
        for command in commands(step)
        if (reason := unlocked(command))
    }

    assert not found, f"cd.yml: release runs tools uv.lock does not pin: {found}"


def test_the_release_never_publishes_to_pypi() -> None:
    """The name `keyrotator` on PyPI belongs to another project: a release is a tag and a GitHub release only."""
    text = (WORKFLOWS / "cd.yml").read_text(encoding="utf-8")

    assert "twine upload" not in text
    assert "pypa/gh-action-pypi-publish" not in text
    assert "uv publish" not in text
    assert "id-token" not in text


def test_the_proof_step_names_the_three_gated_jobs_of_ci() -> None:
    """The names are read out of ci.yml, so a renamed job fails here instead of refusing every release."""
    gated = [jobs("ci.yml")[job_id]["name"] for job_id in GATED_JOBS]
    text = str(step_named("cd.yml", "version", PROOF_STEP)["run"])
    loop = re.search(r"^\s*for job in (.+); do$", text, re.MULTILINE)

    assert loop, "the proof step has no `for job in …; do` loop"
    assert shlex.split(loop.group(1)) == gated, (
        f"the proof step reads {shlex.split(loop.group(1))}, ci.yml gates {gated}"
    )
    assert f"{gated[0]} and {gated[1]}" in text


def test_the_proof_runs_after_the_version_and_before_the_build() -> None:
    names = [step.get("name") for step in steps("cd.yml", "version")]

    assert names.index("Determine release version") < names.index(PROOF_STEP) < names.index("Render release notes")
    assert names.index(PROOF_STEP) < names.index("Build package")


def test_the_release_checks_the_installed_wheel_outside_the_checkout() -> None:
    install = commands(step_named("cd.yml", "release", INSTALL_STEP))
    check = step_named("cd.yml", "release", CHECK_STEP)

    assert any("--require-hashes" in command for command in install)
    assert any("--no-deps dist/*.whl" in command for command in install)
    assert commands(check)[0] == 'cd "${RUNNER_TEMP}"', "the import must not resolve to the source tree"
    assert "keyrotator.__version__" in str(check["run"])
    assert check["env"] == {"RELEASE_VERSION": "${{ needs.version.outputs.new_version }}"}
    assert step_index("cd.yml", "release", CHECK_STEP) == step_index("cd.yml", "release", INSTALL_STEP) + 1


def test_cd_runs_only_for_a_green_push_run_on_main_or_a_dispatch_there() -> None:
    on = triggers(workflow("cd.yml"))

    assert on["workflow_run"] == {"workflows": ["CI"], "types": ["completed"], "branches": ["main"]}
    assert "workflow_dispatch" in on
    assert " ".join(jobs("cd.yml")["version"]["if"].split()) == (
        "github.actor != 'github-actions[bot]' && "
        "((github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main') || "
        "(github.event.workflow_run.event == 'push' && github.event.workflow_run.conclusion == 'success'))"
    )


def test_nothing_after_the_version_runs_without_a_tag() -> None:
    """A held release or a Chore merge outputs no tag: then the proof asks the runs API nothing, nothing is built and
    `Test and Publish` is skipped ("Held release", "Chore merge")."""
    names = [step.get("name") for step in steps("cd.yml", "version")]
    after = names[names.index("Determine release version") + 1 :]
    release = jobs("cd.yml")["release"]

    assert after == [
        PROOF_STEP,
        "Render release notes",
        "Build package",
        "Validate package metadata",
        "Upload the release files",
    ]
    ungated = {name: step_named("cd.yml", "version", name).get("if") for name in after}
    assert all(condition == "steps.version.outputs.new_tag != ''" for condition in ungated.values()), ungated
    assert jobs("cd.yml")["version"]["outputs"]["new_tag"] == "${{ steps.version.outputs.new_tag }}"
    assert release["needs"] == "version"
    assert release["if"] == "needs.version.outputs.new_tag != ''"


def test_the_tag_follows_the_check_and_the_release_follows_the_tag() -> None:
    assert step_index("cd.yml", "release", TAG_STEP) == step_index("cd.yml", "release", CHECK_STEP) + 1
    assert step_named("cd.yml", "release", TAG_STEP)["id"] == "tag"
    assert step_named("cd.yml", "release", RELEASE_STEP)["if"] == "steps.tag.outputs.released == 'true'"


@pytest.mark.parametrize(("job_id", "name"), [("version", PROOF_STEP), ("release", TAG_STEP)])
def test_the_proof_and_tag_steps_take_every_value_from_env(job_id: str, name: str) -> None:
    step = step_named("cd.yml", job_id, name)

    assert "${{" not in str(step["run"]), f"{name} interpolates into its script"
    assert (
        step["env"]
        == {
            PROOF_STEP: {"GH_TOKEN": "${{ github.token }}"},
            TAG_STEP: {"RELEASE_TAG": "${{ needs.version.outputs.new_tag }}"},
        }[name]
    )


def test_every_action_follows_the_pin_policy() -> None:
    """Outside `actions/*` an action is pinned to a commit hash, and every hash carries the
    release it is as `# v<version>`, so Dependabot moves the two together."""
    problems = []
    for file_name, number, match in uses_lines():
        action, ref, comment = match.group("action"), match.group("ref"), match.group("comment")
        if HASH.match(ref):
            if not (comment and VERSION_COMMENT.match(comment)):
                problems.append(f"{file_name}:{number}: {action}@{ref[:7]}… has no `# v<version>` comment")
        elif not action.startswith(REF_PINNED):
            problems.append(f"{file_name}:{number}: {action}@{ref} is not pinned to a commit hash")

    assert not problems, problems


def test_every_action_names_one_reference_across_the_workflows() -> None:
    references: dict[str, set[str]] = defaultdict(set)
    for _, _, match in uses_lines():
        references[match.group("action")].add(f"{match.group('ref')} {match.group('comment') or ''}".strip())

    drifted = {action: sorted(refs) for action, refs in references.items() if len(refs) > 1}
    assert not drifted, f"actions pinned at more than one reference: {drifted}"


def test_zizmor_names_exactly_the_three_policies() -> None:
    config = yaml.safe_load((ROOT / "zizmor.yml").read_text(encoding="utf-8"))

    assert config["rules"]["unpinned-uses"]["config"]["policies"] == ZIZMOR_POLICIES


def git_env(home: Path) -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, env=git_env(cwd), capture_output=True, text=True, check=True)
    return result.stdout.strip()


def commit(repo: Path, subject: str) -> str:
    git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    return git(repo, "rev-parse", "HEAD")


def run_step(
    step: Step, tmp_path: Path, cwd: Path, *, path: str | None = None, **env: str
) -> tuple[int, str, str, dict[str, str]]:
    """Runs a step's ``run:`` text as the runner runs a step without ``shell:``, ``bash -e`` on a file, with the git
    identity, the two runner files and ``env``. Answers the exit code, stdout, stderr and the output lines."""
    script, output, summary = tmp_path / "step.sh", tmp_path / "output", tmp_path / "summary"
    script.write_text(str(step["run"]), encoding="utf-8")
    output.write_text("", encoding="utf-8")
    summary.write_text("", encoding="utf-8")
    base = git_env(tmp_path)
    if path:
        base["PATH"] = f"{path}{os.pathsep}{base['PATH']}"
    result = subprocess.run(
        ["bash", "-e", str(script)],
        cwd=cwd,
        env={**base, "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(summary), **env},
        capture_output=True,
        text=True,
        check=False,
    )
    outputs = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
    return result.returncode, result.stdout, result.stderr, outputs


STAND_IN_GH = """#!/bin/bash
# A stand-in for GitHub's CLI: `run list … --commit <sha>` prints the run id stored for <sha>, `run view <id>` the
# job lines stored for <id>, both as the step's --jq expressions would print them. Every call is recorded.
echo "$*" >> "$GH_STATE/calls"
if [ "$1 $2" = "run list" ]; then
  while [ "$#" -gt 0 ]; do
    if [ "$1" = "--commit" ]; then sha="$2"; fi
    shift
  done
  if [ -f "$GH_STATE/runs/$sha" ]; then cat "$GH_STATE/runs/$sha"; fi
  exit 0
fi
if [ "$1 $2" = "run view" ]; then
  cat "$GH_STATE/jobs/$3"
  exit 0
fi
echo "unexpected gh call: $*" >&2
exit 2
"""


def ci_run(github: Path, sha: str, build: str, unit: str) -> int:
    """Stores one successful CI run for ``sha`` with the two gated jobs' conclusions, the other six succeeded."""
    run_id = 1000 + len(list((github / "jobs").iterdir()))
    (github / "runs" / sha).write_text(f"{run_id}\n", encoding="utf-8")
    lines = [
        "Changes=success",
        f"Build Package={build}",
        "Ruff Lint=success",
        "Mypy=success",
        f"Unit Tests={unit}",
        "OpenSpec=success",
        "Pre-commit=success",
        "Dependency Audit=success",
    ]
    (github / "jobs" / str(run_id)).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return run_id


def gh_calls(github: Path) -> list[str]:
    calls = github / "calls"
    return calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []


@pytest.fixture
def github(tmp_path: Path) -> Path:
    """The stand-in ``gh`` under ``bin/`` and the state it answers from, with no run stored yet."""
    state = tmp_path / "gh-state"
    (state / "runs").mkdir(parents=True)
    (state / "jobs").mkdir()
    (state / "bin").mkdir()
    gh = state / "bin" / "gh"
    gh.write_text(STAND_IN_GH, encoding="utf-8")
    gh.chmod(0o755)
    return state


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    return path


def prove(github: Path, repo: Path, tmp_path: Path) -> tuple[int, str, str]:
    code, out, err, _ = run_step(
        step_named("cd.yml", "version", PROOF_STEP),
        tmp_path,
        repo,
        path=str(github / "bin"),
        GH_STATE=str(github),
        GH_TOKEN="placeholder",
    )
    return code, out, err


def test_the_proof_walks_from_a_docs_only_head_to_its_tested_parent(github: Path, repo: Path, tmp_path: Path) -> None:
    feature = commit(repo, "Feature: add the check command (#5)")
    docs = commit(repo, "Docs: describe the release (#6)")
    ci_run(github, feature, "success", "success")
    ci_run(github, docs, "skipped", "skipped")

    code, out, err = prove(github, repo, tmp_path)

    assert code == 0, err
    assert (
        f"{docs[:7]} is docs-only (Build Package and Unit Tests skipped): its code is its parent's, checking the parent"
    ) in out.splitlines()
    assert out.splitlines()[-1] == f"code of {docs[:7]} was tested at {feature[:7]}"
    assert all("--workflow ci.yml" in call for call in gh_calls(github) if call.startswith("run list"))


def test_the_proof_refuses_a_commit_without_a_successful_run(github: Path, repo: Path, tmp_path: Path) -> None:
    head = commit(repo, "Feature: add the check command (#5)")

    code, _, err = prove(github, repo, tmp_path)

    assert code == 1
    assert err == f"no successful CI run for {head}: a release needs one\n"


def test_the_proof_refuses_a_partly_skipped_run(github: Path, repo: Path, tmp_path: Path) -> None:
    run_id = ci_run(github, commit(repo, "Feature: add x"), "success", "skipped")

    code, _, err = prove(github, repo, tmp_path)

    assert code == 1
    assert err == f"CI run {run_id} ran one of Build Package and Unit Tests and skipped the other: refusing\n"


def test_the_proof_refuses_a_job_that_neither_succeeded_nor_skipped(github: Path, repo: Path, tmp_path: Path) -> None:
    run_id = ci_run(github, commit(repo, "Feature: add x"), "success", "cancelled")

    code, _, err = prove(github, repo, tmp_path)

    assert code == 1
    assert err == f"Unit Tests did not succeed in CI run {run_id}: a releasable merge must be fully tested\n"


def test_the_proof_stops_at_the_last_tag(github: Path, repo: Path, tmp_path: Path) -> None:
    ci_run(github, commit(repo, "Feature: add x"), "success", "success")
    git(repo, "tag", "v0.1.0")
    head = commit(repo, "Docs: describe x")
    ci_run(github, head, "skipped", "skipped")

    code, _, err = prove(github, repo, tmp_path)

    assert code == 1
    assert err == f"no fully tested commit between v0.1.0 and {head[:7]}: refusing\n"


@pytest.fixture
def origin(tmp_path: Path) -> tuple[Path, Path]:
    """A bare ``origin`` and a clone of it whose ``main`` holds two commits, the tested one on top."""
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(bare), str(clone))
    commit(clone, "Chore: bootstrap the repository")
    commit(clone, "Feature: add the check command (#5)")
    git(clone, "push", "-q", "origin", "main")
    return bare, clone


def tag(clone: Path, tmp_path: Path, release_tag: str) -> tuple[int, str, str, dict[str, str]]:
    return run_step(step_named("cd.yml", "release", TAG_STEP), tmp_path, clone, RELEASE_TAG=release_tag)


def test_the_tag_is_pushed_while_the_tested_commit_heads_main(origin: tuple[Path, Path], tmp_path: Path) -> None:
    bare, clone = origin

    code, _, err, outputs = tag(clone, tmp_path, "v0.1.0")

    assert code == 0, err
    assert outputs == {"released": "true"}
    assert git(bare, "rev-parse", "v0.1.0") == git(clone, "rev-parse", "HEAD")


def test_the_tag_step_hands_over_when_main_moved_on(origin: tuple[Path, Path], tmp_path: Path) -> None:
    bare, clone = origin
    tested = git(clone, "rev-parse", "HEAD")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(bare), str(other))
    newer = commit(other, "Docs: describe the release (#13)")
    git(other, "push", "-q", "origin", "main")

    code, out, err, outputs = tag(clone, tmp_path, "v0.1.0")

    assert code == 0, err
    assert (
        out == f"main moved on to {newer[:7]} while this run tested {tested[:7]}: the CD run of that commit releases\n"
    )
    assert outputs == {"released": "false"}
    assert git(bare, "tag", "--list") == ""


def test_the_tag_step_never_moves_a_tag(origin: tuple[Path, Path], tmp_path: Path) -> None:
    bare, clone = origin
    git(clone, "tag", "v0.1.1", "HEAD~1")

    code, _, err, outputs = tag(clone, tmp_path, "v0.1.1")

    assert code == 1
    assert "a tag is never moved" in err
    assert outputs == {}
    assert git(bare, "tag", "--list") == ""
