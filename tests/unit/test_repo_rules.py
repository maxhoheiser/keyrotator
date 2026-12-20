"""The rules of the repository that hold before a pull request exists, read from the committed files or run as the
dmux menu and ``make`` run them.

Each assertion guards a failure nobody sees until it costs: a deny rule dropped from the session settings lets a
session merge or read a value file; an attribution left on signs every commit; a dmux merge hook that no longer
refuses merges into ``main`` without a pull request; a ``.gitignore`` line lost lets ``git add -A`` stage a value file,
the ledger or a key file; a git-secrets setup that registers a pattern again on each run grows the configuration on
every ``make prepare``; a pull-request template that no longer starts with the Linear line leaves the issue
unlinked. Git is asked in a repository the test builds under its temporary directory, with the user's and the
system's git configuration kept out, so only the checkout's ``.gitignore`` answers; the setup script runs against a
stand-in ``git-secrets`` first on ``PATH``.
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
SETUP_GIT_SECRETS = ROOT / "scripts" / "setup_git_secrets.sh"

STAND_IN_GIT_SECRETS = """#!/bin/bash
# A stand-in for git-secrets: `--add -- <pattern>` registers the pattern in the repository's git configuration, as
# git-secrets does without --global. Every call is recorded.
echo "$*" >> "$GIT_SECRETS_CALLS"
if [ "$#" -eq 3 ] && [ "$1" = "--add" ] && [ "$2" = "--" ]; then
  exec git config --add secrets.patterns "$3"
fi
echo "unexpected git-secrets call: $*" >&2
exit 2
"""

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


def test_the_git_secrets_patterns_are_registered_once(repo: Path, tmp_path: Path) -> None:
    """``make git-secrets`` runs on every ``make prepare``: a second run must not register a pattern twice."""
    bin_dir, calls = tmp_path / "bin", tmp_path / "git-secrets-calls"
    bin_dir.mkdir()
    stand_in = bin_dir / "git-secrets"
    stand_in.write_text(STAND_IN_GIT_SECRETS, encoding="utf-8")
    stand_in.chmod(0o755)
    env = git_env(tmp_path) | {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GIT_SECRETS_CALLS": str(calls),
    }

    runs = [
        subprocess.run(["bash", str(SETUP_GIT_SECRETS)], cwd=repo, env=env, capture_output=True, text=True, check=False)
        for _ in range(2)
    ]
    patterns = git(repo, "config", "--local", "--get-all", "secrets.patterns").stdout.splitlines()

    assert [run.returncode for run in runs] == [0, 0], [run.stderr for run in runs]
    assert len(patterns) == 3, patterns
    assert len(set(patterns)) == 3, patterns
    assert len(calls.read_text(encoding="utf-8").splitlines()) == 3


def test_the_pull_request_template_starts_with_the_linear_line() -> None:
    text = TEMPLATE.read_text(encoding="utf-8")

    assert text.splitlines()[0] == "Closes MAX-<n>"
    assert re.findall(r"^## (.+)$", text, re.MULTILINE) == TEMPLATE_HEADINGS
