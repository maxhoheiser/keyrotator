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
import shlex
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
    "check-json",
    "check-case-conflict",
    "check-executables-have-shebangs",
    "check-shebang-scripts-are-executable",
    "check-symlinks",
    "destroyed-symlinks",
    "check-vcs-permalinks",
    "detect-private-key",
    "mixed-line-ending",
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
ZIZMOR_ENTRY = "uv run --frozen zizmor --offline --min-severity high --config zizmor.yml"
# The hooks of the tools the dev group pins, each with the tool its entry runs from uv.lock.
LOCKED_TOOLS = [
    ("ruff-check", "ruff"),
    ("ruff-format", "ruff"),
    ("mypy", "mypy"),
    ("commitizen", "cz"),
    ("detect-secrets", "detect-secrets-hook"),
    ("zizmor", "zizmor"),
]
FROM_THE_LOCK = ["uv", "run", "--frozen"]


def config() -> dict[str, Any]:
    parsed: dict[str, Any] = yaml.safe_load(PRE_COMMIT_CONFIG.read_text(encoding="utf-8"))
    return parsed


def hooks() -> dict[str, dict[str, Any]]:
    return {hook["id"]: hook for repo in config()["repos"] for hook in repo["hooks"]}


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


def test_line_endings_are_rewritten_to_lf() -> None:
    """Without `--fix=lf` the hook leaves a file whose every line ends in CRLF as it is."""
    assert hooks()["mixed-line-ending"].get("args") == ["--fix=lf"]


def test_the_workflow_audit_runs_offline_from_the_lock_with_its_configuration() -> None:
    zizmor = hooks()["zizmor"]

    assert zizmor["entry"] == ZIZMOR_ENTRY, f"zizmor runs {zizmor['entry']!r}"
    assert zizmor["files"] == r"^\.github/workflows/", f"zizmor reads {zizmor['files']!r}"
    assert (ROOT / "zizmor.yml").is_file()
    assert (ROOT / ".github" / "actionlint.yaml").is_file()


@pytest.mark.parametrize(("hook_id", "tool"), LOCKED_TOOLS)
def test_every_dev_tool_hook_runs_from_the_lock(hook_id: str, tool: str) -> None:
    """A remote hook installs its own copy of the tool, at the hook's version, without the package's dependencies."""
    hook = hooks()[hook_id]
    entry = shlex.split(hook["entry"])

    assert hook["language"] == "system", f"{hook_id} has the language {hook['language']!r}"
    assert entry[:4] == [*FROM_THE_LOCK, tool], f"{hook_id} runs {hook['entry']!r}"


def test_no_hook_declares_its_own_dependencies() -> None:
    """A dependency, an extra or a type stub is added with `uv add`, where the hooks running from the lock see it."""
    declaring = [hook_id for hook_id, hook in hooks().items() if "additional_dependencies" in hook]

    assert not declaring, f"hooks that declare additional_dependencies: {declaring}"


def test_the_mypy_hook_checks_what_make_lint_checks() -> None:
    entry = shlex.split(hooks()["mypy"]["entry"])
    lint = next(shlex.split(line) for line in recipe("lint").splitlines() if " mypy " in line)

    assert entry[entry.index("mypy") + 1 :] == lint[lint.index("mypy") + 1 :], (entry, lint)


def test_only_commitizen_reads_the_commit_message() -> None:
    """Without `default_stages`, a hook whose configuration and manifest name no stage runs at every installed stage,
    `commit-msg` included, where it would scan, rewrite or reject the message."""
    others = {
        hook_id: hook["stages"]
        for hook_id, hook in hooks().items()
        if hook_id != "commitizen" and hook.get("stages", ["pre-commit"]) != ["pre-commit"]
    }

    assert config()["default_stages"] == ["pre-commit"]
    assert hooks()["commitizen"]["stages"] == ["commit-msg"]
    assert not others, f"hooks at a stage other than pre-commit: {others}"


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


def recipe_commands(target: str) -> list[str]:
    """The commands of ``target``'s recipe, without the ``@uv run --python …`` prefix and the ``echo`` lines."""
    prefix = "uv run --python $(PYTHON_VERSION) "
    lines = [line.strip().removeprefix("@") for line in recipe(target).splitlines() if line.strip()]
    return [line.removeprefix(prefix) for line in lines if not line.startswith("echo")]


def test_lint_checks_the_rules_the_format_and_the_types() -> None:
    """The dmux gate runs `make lint`, not the hooks: an unformatted file must fail there, not first in CI."""
    mypy = "mypy keyrotator .claude/hooks/planner-guard.py"

    assert recipe_commands("lint")[:3] == ["ruff check .", "ruff format --check .", mypy], recipe_commands("lint")
    assert recipe_commands("format") == ["ruff format .", "ruff check --fix .", mypy], recipe_commands("format")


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
    assert next(iter(bump_map)) == "^.+!$", "the MAJOR rule must be read before the prefix rules"
