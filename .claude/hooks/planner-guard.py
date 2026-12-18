#!/usr/bin/env python3
# PreToolUse guard for the planner agent: edits only under openspec/, bash only for openspec,
# make specs and read-only git, parsed as argv (no shell operators, no redirection).
# Permitted calls are answered with an explicit allow so the planner runs without prompts under
# permissionMode "default"; everything else is denied (exit 2). Malformed input is denied too.
import json
import os
import shlex
import sys
from typing import NoReturn

SHELL_OPERATORS = (";", "&", "|", "`", "$(", ">", "<", "\n")
READ_ONLY_GIT = (["git", "status"], ["git", "diff"], ["git", "log"])
# git flags that write files, run configured external commands or print arbitrary files (`git diff --no-index`)
GIT_WRITE_FLAGS = ("--output", "--ext-diff", "--textconv", "--no-index")
GIT_WRITE_REASON = (
    "git --output, --ext-diff, --textconv and --no-index (or an abbreviation) write or print files; read-only git only"
)
# openspec subcommands the planning workflows use; they write only under openspec/
OPENSPEC_SUBCOMMANDS = {
    "new",
    "status",
    "instructions",
    "validate",
    "show",
    "list",
    "view",
    "context",
    "schemas",
    "templates",
    "doctor",
    "spec",
    "change",
}
# read-only tools that pass without a decision unless they name an environment file; every other tool name is denied
PASS_THROUGH_TOOLS = {"Read", "Grep", "Glob"}


def is_env_file(path: str) -> bool:
    """True for ``.env`` and ``.env.<anything>`` except the committed ``.env.example``."""
    name = os.path.basename(path.rstrip("/"))
    return name.startswith(".env") and name != ".env.example"


def is_git_write_flag(arg: str) -> bool:
    """True for a write flag or an abbreviation git would expand to one (``--ext`` for ``--ext-diff``)."""
    name = arg.split("=", 1)[0]
    return name.startswith("--") and len(name) > 2 and any(flag.startswith(name) for flag in GIT_WRITE_FLAGS)


def decide(decision: str, reason: str) -> NoReturn:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    sys.exit(2 if decision == "deny" else 0)


def main() -> NoReturn:
    """Read the hook input and print one permission decision; every path ends in ``decide`` or ``sys.exit``."""
    try:
        d: dict[str, object] = json.load(sys.stdin)
        tool = str(d.get("tool_name") or "")
        raw = d.get("tool_input") or {}
        cwd = d.get("cwd")
        if not isinstance(raw, dict):
            raise TypeError("tool_input must be an object")
        inp: dict[str, object] = raw
        root = os.path.realpath(cwd if isinstance(cwd, str) and cwd else os.getcwd())
    except (json.JSONDecodeError, AttributeError, TypeError):
        decide("deny", "planner-guard: malformed hook input")

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        p = str(inp.get("file_path") or inp.get("notebook_path") or "")
        full = os.path.realpath(p if os.path.isabs(p) else os.path.join(root, p))
        if not full.startswith(os.path.join(root, "openspec") + os.sep):
            decide("deny", f"planner may edit only openspec/**, not {p}")
        decide("allow", "planner edit under openspec/")
    elif tool == "Bash":
        cmd = str(inp.get("command") or "").strip()
        if any(op in cmd for op in SHELL_OPERATORS):
            decide("deny", "planner bash commands may not use shell operators or redirection")
        try:
            argv = shlex.split(cmd)
        except ValueError:
            argv = []
        if argv[:2] in READ_ONLY_GIT and any(is_git_write_flag(a) for a in argv[2:]):
            decide("deny", GIT_WRITE_REASON)
        openspec_ok = argv[:1] == ["openspec"] and len(argv) > 1 and argv[1] in OPENSPEC_SUBCOMMANDS
        if openspec_ok or argv[:2] in READ_ONLY_GIT or argv == ["make", "specs"]:
            decide("allow", "planner command on the allowlist")
        decide("deny", "planner may run only openspec (planning subcommands), git status/diff/log and make specs")
    elif tool in PASS_THROUGH_TOOLS:
        targets = (str(inp.get(key) or "") for key in ("file_path", "path", "glob", "pattern"))
        if any(is_env_file(target) or ".env" in target.replace(".env.example", "") for target in targets):
            decide("deny", "planner may not read environment files")
        sys.exit(0)
    decide("deny", f"planner may not use the {tool or 'unnamed'} tool")


try:
    main()
except SystemExit:
    raise
except Exception:
    decide("deny", "planner-guard: unexpected error")
