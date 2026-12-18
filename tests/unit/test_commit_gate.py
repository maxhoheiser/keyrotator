"""The commit gate and the make targets, read from the committed files without starting a process
(post-dualezustellung-sdk's ``tests/unit/test_commit_gate.py``, after res-microservices', adapted).

Each assertion guards a failure that is invisible locally: a hook dropped from ``.pre-commit-config.yaml`` stops
checking every commit without a word; a hook moved to another stage stops running at commit time; a ``make prepare``
without ``install-hooks`` stalls the first workflow commit on actionlint downloading a Go toolchain; a make target the
documents name fails only when somebody runs it; and a commitizen pattern that accepts ``Refactor!:`` lets a break merge
without a release.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PRE_COMMIT_CONFIG = ROOT / ".pre-commit-config.yaml"
PYPROJECT = ROOT / "pyproject.toml"
MAKEFILE = ROOT / "Makefile"
CI = ROOT / ".github" / "workflows" / "ci.yml"

EXPECTED_HOOKS = {
    "trailing-whitespace",
    "end-of-file-fixer",
    "check-yaml",
    "check-toml",
    "check-added-large-files",
    "check-merge-conflict",
    "debug-statements",
    "ruff-check",
    "ruff-format",
    "mypy",
    "actionlint",
    "uv-lock",
    "commitizen",
    "detect-secrets",
    "git-secrets",
    "zizmor",
}
EXPECTED_TARGETS = [
    "install",
    "prepare",
    "git-secrets",
    "test",
    "test-cov",
    "format",
    "lint",
    "specs",
    "build",
    "test-installed",
    "publish",
    "publish-test",
    "clean",
    "lint-workflows",
]
ZIZMOR_ENTRY = "uv run zizmor --offline --min-severity high --config zizmor.yml"


def hooks() -> dict[str, dict[str, Any]]:
    config = yaml.safe_load(PRE_COMMIT_CONFIG.read_text(encoding="utf-8"))
    return {hook["id"]: hook for repo in config["repos"] for hook in repo["hooks"]}


def commitizen() -> dict[str, Any]:
    settings: dict[str, Any] = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["tool"]["commitizen"]
    return settings


def makefile() -> str:
    return MAKEFILE.read_text(encoding="utf-8")


def recipe(target: str) -> str:
    """The recipe lines of ``target``, up to the next blank line."""
    match = re.search(rf"^{re.escape(target)}:.*\n((?:\t.*\n?)*)", makefile(), re.MULTILINE)
    assert match, f"the Makefile has no target {target}"
    return match.group(1)


def test_the_gate_carries_exactly_its_hooks() -> None:
    found = set(hooks())

    assert found == EXPECTED_HOOKS, {
        "missing": sorted(EXPECTED_HOOKS - found),
        "not expected": sorted(found - EXPECTED_HOOKS),
    }


@pytest.mark.parametrize(
    ("hook_id", "stages"),
    [("commitizen", ["commit-msg"]), ("git-secrets", ["pre-commit"]), ("zizmor", ["pre-commit"])],
)
def test_each_hook_runs_at_its_stage(hook_id: str, stages: list[str]) -> None:
    assert hooks()[hook_id].get("stages") == stages, f"{hook_id} runs at {hooks()[hook_id].get('stages')}"


def test_the_workflow_audit_runs_offline_from_the_lock_with_its_configuration() -> None:
    zizmor = hooks()["zizmor"]

    assert zizmor["entry"] == ZIZMOR_ENTRY, f"zizmor runs {zizmor['entry']!r}"
    assert zizmor["files"] == r"^\.github/workflows/", f"zizmor reads {zizmor['files']!r}"
    assert (ROOT / "zizmor.yml").is_file()
    assert (ROOT / ".github" / "actionlint.yaml").is_file()


def test_prepare_installs_both_stages_and_builds_every_hook_environment() -> None:
    steps = recipe("prepare")

    assert "pre-commit install --hook-type pre-commit --hook-type commit-msg" in steps, "make prepare: the stages"
    assert "pre-commit install-hooks" in steps, "make prepare does not build the hook environments"
    assert steps.index("--hook-type commit-msg") < steps.index("install-hooks")


def test_every_target_the_documents_name_exists() -> None:
    targets = set(re.findall(r"^([A-Za-z][\w-]*):", makefile(), re.MULTILINE))
    phony = re.search(r"^\.PHONY:(.*)$", makefile(), re.MULTILINE)

    assert [target for target in EXPECTED_TARGETS if target not in targets] == [], "targets missing from the Makefile"
    assert phony and set(EXPECTED_TARGETS) <= set(phony.group(1).split()), "targets missing from .PHONY"


def test_lint_workflows_runs_both_audits_and_is_no_ci_check() -> None:
    steps = recipe("lint-workflows")

    assert "pre-commit run actionlint --all-files" in steps
    assert "pre-commit run zizmor --all-files" in steps
    assert "make lint-workflows" not in CI.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("message", "accepted"),
    [
        ("Feature!: x", True),
        ("Fix!: y", True),
        ("Docs: x", True),
        ("Chore: bootstrap the repository", True),
        ("Refactor!: x", False),
        ("Docs!: x", False),
        ("update stuff", False),
        ("feature: x", False),
    ],
)
def test_the_commit_scheme_takes_the_breaking_marker_only_after_a_releasable_prefix(
    message: str, accepted: bool
) -> None:
    pattern = commitizen()["customize"]["schema_pattern"]

    assert bool(re.match(pattern, message)) is accepted, f"schema_pattern {pattern!r} on {message!r}"


def test_a_breaking_marker_bumps_the_major_version() -> None:
    settings = commitizen()
    bump_map = settings["customize"]["bump_map"]

    assert settings["major_version_zero"] is False
    assert settings["update_changelog_on_bump"] is False
    assert bump_map["^.+!$"] == "MAJOR"
    assert list(bump_map)[0] == "^.+!$", "the MAJOR rule must be read before the prefix rules"
