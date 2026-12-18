"""``scripts/validate_specs.py``: ``make specs`` is strict, and every ``review.md`` still covers the plan it reviewed.

The reports under ``fixtures/openspec_validate/`` are what ``openspec validate --all --json`` of OpenSpec 2.3.0
printed: ``empty.json`` for this repository with no change and no spec, ``clean.json`` for a throwaway project with
one valid change and one valid spec, the others (res-microservices' fixtures, their ids renamed) for changes made
wrong on purpose. ``main`` is given a command that prints such a report and exits with a chosen code, in place of the
OpenSpec CLI the Makefile names: the script's interface is "run this validator", so no code is patched. The stand-in
answers only the arguments ``make specs`` must pass, so a script that validates less (no ``--all``, no ``--json``)
fails the tests of ``main``.

``TestTheReviewRecord`` builds change folders under ``tmp_path``: the first line of a ``review.md`` records the plan
the critic read, and ``make specs`` fails once the plan no longer matches it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

from scripts.validate_specs import judge, main, plan_digest, review_failures

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures" / "openspec_validate"
VALIDATE_ARGS = ["validate", "--all", "--json", "--no-interactive"]


def report(name: str) -> object:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def validator(name: str, exit_code: int = 0) -> list[str]:
    """A stand-in CLI: asked for ``VALIDATE_ARGS``, it prints the fixture report and exits with ``exit_code``.

    Asked for anything else, it prints nothing and exits 97, which ``main`` reports as a failure.
    """
    code = (
        "import sys\n"
        f"if sys.argv[3:] != {VALIDATE_ARGS!r}: sys.exit(97)\n"
        "sys.stdout.write(open(sys.argv[1], encoding='utf-8').read())\n"
        "sys.exit(int(sys.argv[2]))"
    )
    return [sys.executable, "-c", code, str(FIXTURES / f"{name}.json"), str(exit_code)]


def item(*issues: tuple[str | None, str]) -> dict[str, object]:
    listed = [{"level": level, "path": "requirements[0]", "message": message} for level, message in issues]
    return {"items": [{"id": "x", "type": "spec", "valid": True, "issues": listed}]}


class TestTheVerdict:
    def test_a_clean_report_passes_and_counts_its_items(self) -> None:
        verdict = judge(report("clean"))

        assert verdict.passed
        assert verdict.items == 2

    def test_a_repository_with_nothing_to_validate_passes(self) -> None:
        verdict = judge(report("empty"))

        assert verdict.passed
        assert verdict.items == 0

    def test_an_error_fails_and_names_its_item(self) -> None:
        verdict = judge(report("error"))

        assert not verdict.passed
        assert verdict.failures[0] == (
            'change/zz-bad: [ERROR] cli/check/spec.md: ADDED "Gate test" must include at least one scenario'
        )

    def test_any_warning_fails(self) -> None:
        verdict = judge(report("other_warning"))

        assert not verdict.passed
        assert "is missing a THEN step" in verdict.failures[0]

    def test_a_requirement_over_500_characters_fails(self) -> None:
        """No requirement of this repository was written before the rule, so strict holds without an exception."""
        verdict = judge(report("long_requirements"))

        assert len(verdict.failures) == 3
        assert all("Requirement text is very long (>500 characters)" in failure for failure in verdict.failures)

    def test_an_unparseable_config_fails(self) -> None:
        verdict = judge(report("unparseable_config"))

        assert len(verdict.failures) == 1
        assert verdict.failures[0].startswith("unparseable_config: Could not parse")

    def test_a_report_without_an_item_list_fails(self) -> None:
        assert not judge({}).passed
        assert not judge([]).passed
        assert not judge({"items": "none"}).passed

    def test_info_is_ignored_as_strict_ignores_it(self) -> None:
        assert judge(item(("INFO", "Anything at all"))).passed

    @pytest.mark.parametrize("level", ["warning", "FATAL", "", None])
    def test_a_level_the_gate_does_not_know_fails(self, level: str | None) -> None:
        """INFO is the one level strict ignores; a level a later CLI adds or spells differently fails closed."""
        assert not judge(item((level, "Anything at all"))).passed

    def test_an_item_reported_invalid_without_an_issue_fails(self) -> None:
        assert not judge({"items": [{"id": "x", "type": "change", "valid": False, "issues": []}]}).passed


def gate(changes: Path, command: list[str]) -> int:
    """``main`` over ``command``, checking the review records of the changes under ``changes`` only."""
    return main(["--changes", str(changes), *command])


class TestTheCommand:
    def test_a_clean_report_exits_zero_with_one_line(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert gate(tmp_path, validator("clean")) == 0

        out = capsys.readouterr()
        assert out.out.strip().splitlines() == ["OpenSpec: 2 items, 0 failures"]
        assert out.err == ""

    def test_an_empty_repository_exits_zero(self, tmp_path: Path) -> None:
        assert gate(tmp_path, validator("empty")) == 0

    def test_an_error_exits_one_and_prints_it(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert gate(tmp_path, validator("error", exit_code=1)) == 1

        assert "FAILED change/zz-bad: [ERROR]" in capsys.readouterr().err

    def test_a_warning_exits_one(self, tmp_path: Path) -> None:
        assert gate(tmp_path, validator("other_warning")) == 1

    def test_a_validator_that_fails_for_a_reason_the_report_hides_exits_one(self, tmp_path: Path) -> None:
        assert gate(tmp_path, validator("clean", exit_code=3)) == 1

    def test_no_json_exits_one_even_when_the_validator_exits_zero(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert gate(tmp_path, [sys.executable, "-c", "print('not json')"]) == 1

        assert "no JSON report (exit 0)" in capsys.readouterr().err

    def test_no_command_is_a_usage_error(self) -> None:
        assert main([]) == 2


def change(root: Path, name: str = "01-x", review: str | None = None) -> Path:
    """A change folder of the shape the schema spec-driven-review writes, with ``review.md`` when given."""
    folder = root / name
    (folder / "specs" / "cli" / "check").mkdir(parents=True)
    (folder / "proposal.md").write_text("## Why\n\nBecause.\n", encoding="utf-8")
    (folder / "design.md").write_text("## Decisions\n\nOne.\n", encoding="utf-8")
    (folder / "tasks.md").write_text("## 1. Work\n\n- [ ] 1.1 Do it\n", encoding="utf-8")
    (folder / "specs" / "cli" / "check" / "spec.md").write_text("## ADDED Requirements\n", encoding="utf-8")
    if review is not None:
        (folder / "review.md").write_text(review, encoding="utf-8")
    return folder


def recorded(folder: Path) -> str:
    return f"<!-- reviewed: {plan_digest(folder)} -->\n# Review: 01-x, round 1\n\nVERDICT: APPROVE\n"


class TestTheReviewRecord:
    def test_a_change_without_review_md_is_not_checked(self, tmp_path: Path) -> None:
        change(tmp_path)

        assert review_failures(tmp_path) == []

    def test_a_review_that_records_the_current_plan_passes(self, tmp_path: Path) -> None:
        folder = change(tmp_path)
        (folder / "review.md").write_text(recorded(folder), encoding="utf-8")

        assert review_failures(tmp_path) == []

    def test_a_review_without_the_record_fails_and_names_the_line_to_add(self, tmp_path: Path) -> None:
        folder = change(tmp_path, review="# Review: 01-x, round 1\n\nVERDICT: APPROVE\n")

        [failure] = review_failures(tmp_path)

        assert failure.startswith("change/01-x: review.md does not record the plan the critic read")
        assert f"`<!-- reviewed: {plan_digest(folder)} -->`" in failure

    @pytest.mark.parametrize(
        "artifact", ["proposal.md", "design.md", "tasks.md", "specs/cli/check/spec.md", "specs/cli/push/spec.md"]
    )
    def test_any_edit_to_the_plan_after_the_review_fails(self, tmp_path: Path, artifact: str) -> None:
        """A fix of a finding the approval listed is an edit too: it needs a new round."""
        folder = change(tmp_path)
        (folder / "review.md").write_text(recorded(folder), encoding="utf-8")
        (folder / artifact).parent.mkdir(parents=True, exist_ok=True)
        with (folder / artifact).open("a", encoding="utf-8") as file:
            file.write("One more line.\n")

        [failure] = review_failures(tmp_path)

        assert failure.startswith("change/01-x: the plan changed after review.md was written")
        assert "run a new review round" in failure

    def test_ticking_a_task_keeps_the_review(self, tmp_path: Path) -> None:
        folder = change(tmp_path)
        (folder / "review.md").write_text(recorded(folder), encoding="utf-8")
        (folder / "tasks.md").write_text("## 1. Work\n\n- [x] 1.1 Do it\n", encoding="utf-8")

        assert review_failures(tmp_path) == []

    def test_archived_changes_are_not_checked(self, tmp_path: Path) -> None:
        change(tmp_path / "archive", "2026-12-01-00-y", review="VERDICT: APPROVE\n")

        assert review_failures(tmp_path) == []

    def test_main_fails_on_a_stale_review(self, tmp_path: Path) -> None:
        folder = change(tmp_path)
        (folder / "review.md").write_text(recorded(folder), encoding="utf-8")
        (folder / "proposal.md").write_text("## Why\n\nBecause, revised.\n", encoding="utf-8")

        assert gate(tmp_path, validator("clean")) == 1


def test_make_specs_runs_the_script_with_the_pinned_cli() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")

    assert re.search(r"^OPENSPEC := npx -y @fission-ai/openspec@\d+\.\d+\.\d+$", makefile, re.M)
    recipe = makefile.split("\nspecs:\n", 1)[1].split("\n\n", 1)[0]
    assert recipe.strip() == "@python3 scripts/validate_specs.py $(OPENSPEC)"
