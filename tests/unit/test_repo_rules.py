"""The rules of the repository that hold before a pull request exists, read from the committed files or run as the
dmux menu and ``make`` run them.

Each assertion guards a failure nobody sees until it costs: a deny rule dropped from the session settings lets a
session merge or read a value file; an attribution left on signs every commit; a dmux merge hook that no longer
refuses merges into ``main`` without a pull request; a ``.gitignore`` line lost lets ``git add -A`` stage a value file,
the ledger or a key file; a pull-request template that no longer starts with the Linear line leaves the issue
unlinked. The ignore rules are asked of git in a repository the test builds under its temporary directory, with the
user's and the system's git configuration kept out, so only the checkout's ``.gitignore`` answers.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / ".claude" / "settings.json"
PRE_MERGE = ROOT / ".dmux-hooks" / "pre_merge"
GITIGNORE = ROOT / ".gitignore"
TEMPLATE = ROOT / ".github" / "pull_request_template.md"

DENIED = [
    "Bash(gh pr merge *)",
    "Bash(gh api */merge*)",
    "Bash(gh api *mergePullRequest*)",
    "Bash(gh api *enablePullRequestAutoMerge*)",
    "Bash(git merge *)",
    "Bash(rm -rf *)",
    "Read(.env)",
    "Read(.env.*)",
]
IGNORED = [
    ".env",
    ".env.test",
    ".env.github.ci",
    ".env.keys.json",
    "keyrotator.local.toml",
    "client.pem",
    "client.key",
    "bundle.p12",
    "bundle.pfx",
]
NOT_IGNORED = ["env.examples/env.example.github.pr-review"]
TEMPLATE_HEADINGS = ["Milestone & Change", "Why", "What", "Changes", "Testing"]


def git_env(home: Path) -> dict[str, str]:
    """No global, system or XDG configuration of the user: their excludes file would answer for the checkout."""
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo, env=git_env(repo.parent), capture_output=True, text=True, check=False
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """An empty repository whose one ignore file is a copy of the checkout's ``.gitignore``."""
    path = tmp_path / "repo"
    path.mkdir()
    assert git(path, "init", "-q").returncode == 0
    shutil.copyfile(GITIGNORE, path / ".gitignore")
    return path


def test_the_session_settings_deny_merges_and_value_files_and_drop_attribution() -> None:
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    deny = settings["permissions"]["deny"]

    assert [rule for rule in DENIED if rule not in deny] == [], "deny rules missing from .claude/settings.json"
    assert settings["attribution"]["commit"] == ""
    assert settings["attribution"]["pr"] == ""


def test_the_dmux_merge_hook_refuses() -> None:
    result = subprocess.run(["bash", str(PRE_MERGE)], cwd=ROOT, capture_output=True, text=True, check=False)

    assert result.returncode == 1
    assert "Nothing reaches main except through a PR" in result.stderr, result.stderr


def test_value_files_the_ledger_and_key_files_are_ignored(repo: Path) -> None:
    answers = {path: git(repo, "check-ignore", "-q", path).returncode for path in IGNORED + NOT_IGNORED}

    assert answers == {path: 0 for path in IGNORED} | {path: 1 for path in NOT_IGNORED}, answers


def test_the_pull_request_template_starts_with_the_linear_line() -> None:
    text = TEMPLATE.read_text(encoding="utf-8")

    assert text.splitlines()[0] == "Closes MAX-<n>"
    assert re.findall(r"^## (.+)$", text, re.MULTILINE) == TEMPLATE_HEADINGS
