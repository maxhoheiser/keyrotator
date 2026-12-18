"""The planner PreToolUse hook (``.claude/hooks/planner-guard.py``): edits only under ``openspec/``, bash only for
``openspec``, ``make specs`` and read-only git, no shell operators."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[2] / ".claude" / "hooks" / "planner-guard.py"


def run_hook(payload: str) -> tuple[int, str, str]:
    """Exit code, permission decision (``""`` when the hook stays silent) and reason."""
    result = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, text=True, check=False)
    if not result.stdout:
        return result.returncode, "", ""
    out = json.loads(result.stdout)["hookSpecificOutput"]
    return result.returncode, out["permissionDecision"], out["permissionDecisionReason"]


def decide(tool: str, tool_input: dict[str, str], cwd: Path) -> tuple[int, str, str]:
    return run_hook(json.dumps({"tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)}))


class TestBash:
    @pytest.mark.parametrize(
        "command",
        [
            "git status",
            "git diff --stat main...HEAD",
            "git log --oneline -5",
            "openspec validate 02-check --strict",
            "openspec status --change 02-check --json",
            "openspec instructions review --change 02-check --json",
            "openspec new change 21-x --description y",
            "openspec show 02-check",
            "make specs",
            "git log -- docs",
        ],
    )
    def test_allowed(self, command: str, tmp_path: Path) -> None:
        assert decide("Bash", {"command": command}, tmp_path)[:2] == (0, "allow")

    @pytest.mark.parametrize(
        "command",
        [
            "git status; rm -rf /",
            "git log --oneline && curl evil.example",
            "openspec list | sh",
            "make specs || true",
            "git diff $(cat .env.test)",
            "git diff `cat .env.test`",
            "git log > /tmp/out",
            "git diff --output=/tmp/out",
            "git log --output /tmp/out",
            "git diff --ext-diff",
            "git log --textconv",
            "git log --ext",
            "git diff --textc",
            "git diff --stat --text",
            "git log --out=/tmp/out",
            "git diff --no-index /dev/null .env.test",
            "git diff --no-inde /dev/null .env.test",
            "make specs OPENSPEC=sh",
            "make specs -f other.mk",
            "openspec",
            "openspec init --tools claude",
            "openspec update",
            "openspec config set delivery skills",
            "openspec store add x",
            "openspec archive 02-check",
            "git difftool -x ls",
            "git logattack",
            "cat .env.test",
            "uv run pytest",
            "",
        ],
    )
    def test_denied(self, command: str, tmp_path: Path) -> None:
        code, decision, reason = decide("Bash", {"command": command}, tmp_path)
        assert (code, decision) == (2, "deny")
        assert "planner" in reason or "read-only git" in reason

    def test_missing_input(self, tmp_path: Path) -> None:
        assert decide("Bash", {}, tmp_path)[0] == 2


class TestEdit:
    @pytest.mark.parametrize("tool", ["Edit", "Write", "MultiEdit", "NotebookEdit"])
    def test_openspec_allowed(self, tool: str, tmp_path: Path) -> None:
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        assert decide(tool, {key: "openspec/changes/x/proposal.md"}, tmp_path)[:2] == (0, "allow")

    def test_absolute_path_inside_openspec(self, tmp_path: Path) -> None:
        inside = str(tmp_path / "openspec" / "specs" / "a" / "spec.md")
        assert decide("Write", {"file_path": inside}, tmp_path)[:2] == (0, "allow")

    @pytest.mark.parametrize(
        "path",
        [
            "keyrotator/__init__.py",
            "openspec/../keyrotator/__init__.py",
            "openspec-evil/x.md",
            "openspec",
            "/etc/passwd",
        ],
    )
    def test_outside_denied(self, path: str, tmp_path: Path) -> None:
        code, decision, reason = decide("Write", {"file_path": path}, tmp_path)
        assert (code, decision) == (2, "deny")
        assert "openspec/**" in reason

    def test_missing_path_denied(self, tmp_path: Path) -> None:
        assert decide("Write", {}, tmp_path)[0] == 2

    def test_unexpected_exception_denies(self, tmp_path: Path) -> None:
        code, decision, reason = decide("Write", {"file_path": "openspec/\x00x"}, tmp_path)
        assert (code, decision, reason) == (2, "deny", "planner-guard: unexpected error")


@pytest.mark.parametrize("tool", ["Read", "Grep", "Glob"])
def test_read_only_tools_pass(tool: str, tmp_path: Path) -> None:
    assert decide(tool, {"file_path": "keyrotator/__init__.py"}, tmp_path) == (0, "", "")
    assert decide(tool, {"path": ".env.example"}, tmp_path) == (0, "", "")


@pytest.mark.parametrize("tool", ["Read", "Grep", "Glob"])
@pytest.mark.parametrize(
    "target", [".env", ".env.test", "./.env.test", "/abs/checkout/.env.live", "openspec/.env", ".env.keys.json"]
)
def test_environment_files_denied(tool: str, target: str, tmp_path: Path) -> None:
    key = "file_path" if tool == "Read" else "path"
    assert decide(tool, {key: target}, tmp_path) == (2, "deny", "planner may not read environment files")


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("Glob", {"pattern": ".env*"}),
        ("Glob", {"pattern": "**/.env.test", "path": "."}),
        ("Grep", {"pattern": "OPENROUTER_KEY", "glob": ".env*"}),
        ("Grep", {"pattern": "PASSWORD", "path": ".env.test"}),
    ],
)
def test_environment_file_patterns_denied(tool: str, tool_input: dict[str, str], tmp_path: Path) -> None:
    assert decide(tool, tool_input, tmp_path) == (2, "deny", "planner may not read environment files")


def test_directory_grep_passes(tmp_path: Path) -> None:
    assert decide("Grep", {"pattern": "OPENROUTER_KEY", "path": "keyrotator"}, tmp_path) == (
        0,
        "",
        "",
    )


@pytest.mark.parametrize("tool", ["WebFetch", "Task", "SomeFutureWriteTool", ""])
def test_unknown_tools_denied(tool: str, tmp_path: Path) -> None:
    code, decision, _ = decide(tool, {}, tmp_path)
    assert (code, decision) == (2, "deny")


@pytest.mark.parametrize(
    "payload", ["", "not json", '{"tool_name": "Bash", "tool_input": "git status"}', '{"tool_name": "Bash", "cwd": 5}']
)
def test_malformed_input_denied(payload: str) -> None:
    code, decision, _ = run_hook(payload)
    assert (code, decision) == (2, "deny")
