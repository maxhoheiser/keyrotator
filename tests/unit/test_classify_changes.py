"""The docs-only classifier ``scripts/ci/classify-changes.sh``, run as the ``Changes`` job runs it, in a git
repository the test builds under its temporary directory. No network and no GitHub: ``origin/main`` is a local ref,
and the user's git configuration is kept out so rename detection is git's default."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ci" / "classify-changes.sh"

DOCS_ONLY = "docs-only: Build Package and Unit Tests skipped"
CODE_CHANGED = "code changed: full run"
NO_FILE_LIST = "no file list (dispatch, first push or diff failed): full run"
NULL_SHA = "0" * 40
RENAMED_FROM = "scripts/post_review.py"
RENAMED_TO = "docs/post_review.py"

DOCS_PATHS = [
    "docs/PLANNING.md",
    "docs/WORKFLOW.md",
    "docs/ARCHITECTURE.md",
    "docs/VENDOR-FACTS.md",
    "openspec/changes/12-x/tasks.md",
    "openspec/schemas/spec-driven-review/schema.yaml",
    "AGENTS.md",
    "CLAUDE.md",
    ".claude/agents/reviewer.md",
    ".claude/skills/pr-review/SKILL.md",
    ".agents/skills/openspec-propose/SKILL.md",
    ".opencode/agents/planner.md",
    "opencode.json",
    ".dmux.defaults.json",
    ".vscode/settings.json",
]

# Each is read by a unit test or the build, or is unknown, so it is code.
CODE_PATHS = [
    "README.md",
    "CHANGELOG.md",
    ".pr_agent.toml",
    ".github/workflows/ci.yml",
    ".github/workflows/cd.yml",
    ".github/workflows/pr_agent.yml",
    "env.examples/env.example.github.pr-review",
    "scripts/validate_specs.py",
    "scripts/ci/classify-changes.sh",
    "tests/unit/test_x.py",
    "tests/unit/fixtures/openspec_validate/clean.json",
    "keyrotator/__init__.py",
    ".claude/hooks/planner-guard.py",
    ".claude/settings.json",
    ".dmux-hooks/pre_merge",
    ".github/pull_request_template.md",
    ".github/dependabot.yml",
    "pyproject.toml",
    "uv.lock",
    "Makefile",
    ".pre-commit-config.yaml",
    "zizmor.yml",
    "LICENSE",
    "notes.txt",
]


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


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, env=git_env(repo.parent), capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository with one commit on ``main``, which ``origin/main`` also names, holding a script long enough for
    git to detect its move as a rename."""
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    script = path / RENAMED_FROM
    script.parent.mkdir(parents=True)
    script.write_text("".join(f"line {number} of the review poster\n" for number in range(40)), encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "Chore: bootstrap the repository")
    git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return path


def commit(repo: Path, *paths: str) -> None:
    for name in paths:
        file = repo / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{name}\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "Docs: change")


def classify(repo: Path, **env: str) -> tuple[str, str]:
    """Runs the script with the job's variables and answers what it wrote to ``GITHUB_OUTPUT`` and to
    ``GITHUB_STEP_SUMMARY``."""
    output, summary = repo.parent / "output", repo.parent / "summary"
    output.write_text("", encoding="utf-8")
    summary.write_text("", encoding="utf-8")
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=repo,
        env={**git_env(repo.parent), "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(summary), **env},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return output.read_text(encoding="utf-8"), summary.read_text(encoding="utf-8")


def pull_request(repo: Path) -> tuple[str, str]:
    return classify(repo, EVENT="pull_request", BASE_REF="main")


@pytest.mark.parametrize("path", DOCS_PATHS)
def test_a_docs_path_alone_skips_the_two_jobs(repo: Path, path: str) -> None:
    commit(repo, path)

    output, summary = pull_request(repo)

    assert output == "code=false\n", path
    assert summary.startswith(f"### Changes: {DOCS_ONLY}\n"), summary
    assert f"- `{path}`" in summary


@pytest.mark.parametrize("path", CODE_PATHS)
def test_a_code_path_alone_runs_everything(repo: Path, path: str) -> None:
    commit(repo, path)

    output, summary = pull_request(repo)

    assert output == "code=true\n", path
    assert summary.startswith(f"### Changes: {CODE_CHANGED}\n"), summary
    assert f"- `{path}`" in summary


def test_one_code_path_among_docs_runs_everything(repo: Path) -> None:
    commit(repo, "docs/PLANNING.md", "openspec/changes/12-x/tasks.md", "pyproject.toml")

    output, summary = pull_request(repo)

    assert output == "code=true\n"
    assert CODE_CHANGED in summary


def test_code_moved_into_the_docs_tree_counts_by_its_old_path(repo: Path) -> None:
    (repo / "docs").mkdir()
    git(repo, "mv", RENAMED_FROM, RENAMED_TO)
    git(repo, "commit", "-q", "-m", "Docs: move the review poster")
    assert git(repo, "diff", "--name-status", "-M", "origin/main...HEAD").startswith("R"), "git saw no rename"

    output, summary = pull_request(repo)

    assert output == "code=true\n"
    assert f"- `{RENAMED_FROM}`" in summary
    assert f"- `{RENAMED_TO}`" in summary


def test_a_docs_only_push_skips_the_two_jobs(repo: Path) -> None:
    before = git(repo, "rev-parse", "HEAD")
    commit(repo, "docs/WORKFLOW.md")

    output, summary = classify(repo, EVENT="push", BEFORE=before, AFTER=git(repo, "rev-parse", "HEAD"))

    assert output == "code=false\n"
    assert DOCS_ONLY in summary


def test_a_code_push_runs_everything(repo: Path) -> None:
    before = git(repo, "rev-parse", "HEAD")
    commit(repo, "keyrotator/__init__.py")

    output, _ = classify(repo, EVENT="push", BEFORE=before, AFTER=git(repo, "rev-parse", "HEAD"))

    assert output == "code=true\n"


@pytest.mark.parametrize(
    "case",
    ["empty diff", "failed diff", "workflow_dispatch", "first push"],
)
def test_without_a_file_list_the_run_is_full(repo: Path, case: str) -> None:
    head = git(repo, "rev-parse", "HEAD")
    env = {
        "empty diff": {"EVENT": "pull_request", "BASE_REF": "main"},
        "failed diff": {"EVENT": "pull_request", "BASE_REF": "no-such-branch"},
        "workflow_dispatch": {"EVENT": "workflow_dispatch"},
        "first push": {"EVENT": "push", "BEFORE": NULL_SHA, "AFTER": head},
    }[case]

    output, summary = classify(repo, **env)

    assert output == "code=true\n", case
    assert summary == f"### Changes: {NO_FILE_LIST}\n\n", summary
