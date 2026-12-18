"""``scripts/validate_specs.py <openspec command...>``: the OpenSpec gate behind ``make specs``.

res-microservices' gate, adapted. It runs ``<command> validate --all --json`` and applies ``--strict``'s rule to
the report: it fails on every ERROR and every WARNING (a requirement over 500 characters included), on a report it
cannot read and on a validator that exits non-zero for a reason the report does not show. INFO is ignored, as strict
ignores it. A repository with no change and no spec yet passes: there is nothing to be wrong.

It also keeps the critic's verdict tied to the plan it read (schema ``spec-driven-review``). The first line of a
change's ``review.md`` records a digest of ``proposal.md``, ``design.md``, ``tasks.md`` (ticks aside) and every file
under ``specs/``; the gate fails when the line is missing, naming the line to add, and when the plan no longer
matches it, so an approval the plan has outgrown cannot reach apply or ``main`` unnoticed.

Standard library only: CI's ``OpenSpec`` job runs it with the runner's ``python3`` and installs nothing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VALIDATE_ARGS = ("validate", "--all", "--json", "--no-interactive")
# The plan a review covers, and the record of it on review.md's first line. A tick is progress, not a revision.
PLAN_FILES = ("proposal.md", "design.md", "tasks.md")
REVIEW_RECORD = re.compile(r"^<!-- reviewed: (sha256:[0-9a-f]{16}) -->$")
TICKED = re.compile(r"^(\s*[-*] )\[[xX]\]", re.M)


@dataclass
class Verdict:
    """What one validator report means for the gate."""

    items: int = 0
    failures: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.failures


def judge(report: object) -> Verdict:
    """Strict validation of a ``validate --all --json`` report."""
    verdict = Verdict()
    if not isinstance(report, dict):
        verdict.failures.append("the validator's report is not a JSON object")
        return verdict
    # An unreadable or unparseable openspec/config.yaml is reported as `status`, with no items at all.
    for status in report.get("status") or []:
        verdict.failures.append(f"{status.get('code', 'error')}: {status.get('message', status)}")
    items = report.get("items")
    if not isinstance(items, list):
        if not verdict.failures:
            verdict.failures.append("the validator's report lists no items")
        return verdict
    for item in items:
        verdict.items += 1
        verdict.failures.extend(_item_failures(item))
    return verdict


def _item_failures(item: dict[str, Any]) -> list[str]:
    name = f"{item.get('type', '?')}/{item.get('id', '?')}"
    failures: list[str] = []
    for issue in item.get("issues") or []:
        level, path, message = issue.get("level"), str(issue.get("path", "")), str(issue.get("message", ""))
        if level != "INFO":  # strict ignores INFO alone; an unknown or misspelt level fails closed
            failures.append(f"{name}: [{level}] {path}: {message}")
    if item.get("valid") is False and not failures:
        failures.append(f"{name}: reported invalid")
    return failures


def plan_digest(change: Path) -> str:
    """A digest of the plan in ``change``: its three files and everything under ``specs/``, tasks unticked."""
    files = [change / name for name in PLAN_FILES] + sorted((change / "specs").rglob("*"))
    digest = hashlib.sha256()
    for path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if path.name == "tasks.md" and path.parent == change:
            text = TICKED.sub(r"\1[ ]", text)
        digest.update(f"{path.relative_to(change).as_posix()}\0{text}\0".encode())
    return f"sha256:{digest.hexdigest()[:16]}"


def review_failures(changes: Path) -> list[str]:
    """Every open change whose ``review.md`` does not record the plan as it is now."""
    failures: list[str] = []
    for change in sorted(path for path in changes.glob("*") if path.is_dir() and path.name != "archive"):
        review = change / "review.md"
        if not review.is_file():
            continue
        current = plan_digest(change)
        first = review.read_text(encoding="utf-8").partition("\n")[0].strip()
        record = REVIEW_RECORD.match(first)
        if record is None:
            failures.append(
                f"change/{change.name}: review.md does not record the plan the critic read; after storing the "
                f"critic's review, make its first line `<!-- reviewed: {current} -->`"
            )
        elif record.group(1) != current:
            failures.append(
                f"change/{change.name}: the plan changed after review.md was written (reviewed {record.group(1)}, "
                f"now {current}); run a new review round"
            )
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="validate_specs.py",
        description="Validate every OpenSpec change and spec, strictly, and every review.md against its plan.",
    )
    parser.add_argument(
        "--changes",
        type=Path,
        default=Path("openspec/changes"),
        help="The folder of the open changes whose review.md is checked (default: openspec/changes)",
    )
    parser.add_argument(
        "command", nargs=argparse.REMAINDER, help="The OpenSpec CLI, e.g. npx -y @fission-ai/openspec@2.3.0"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    command = args.command
    if not command:
        print("validate_specs.py: name the OpenSpec command to run", file=sys.stderr)
        return 2
    run = subprocess.run([*command, *VALIDATE_ARGS], capture_output=True, text=True, check=False)
    try:
        report: object = json.loads(run.stdout)
    except json.JSONDecodeError:
        print(run.stderr.strip() or run.stdout.strip(), file=sys.stderr)
        print(f"OpenSpec: the validator wrote no JSON report (exit {run.returncode})", file=sys.stderr)
        return 1
    verdict = judge(report)
    if run.returncode != 0 and verdict.passed:
        verdict.failures.append(f"the validator exited {run.returncode}: {run.stderr.strip()}")
    verdict.failures.extend(review_failures(args.changes))
    for failure in verdict.failures:
        print(f"FAILED {failure}", file=sys.stderr)
    print(f"OpenSpec: {verdict.items} items, {len(verdict.failures)} failures")
    return 0 if verdict.passed else 1


if __name__ == "__main__":
    sys.exit(main())
