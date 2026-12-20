"""The code rules of ``pyproject.toml``: the ruff families, their exceptions and where they hold.

Each assertion guards a rule nobody reads again once it is configured: a family dropped from ``select`` stops checking
the package without a word; a per-file ignore without its reason is an exception nobody can judge; a print, a process
or a blind ``except`` in the package is the path a key leaks by. The planted findings run ruff on a short source the
test writes, read from standard input under a file name inside the package or the tests, so ruff applies the
per-file ignores of that path and nothing is written to the checkout.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PYPROJECT = ROOT / "pyproject.toml"
MAKEFILE = ROOT / "Makefile"
PRE_COMMIT_CONFIG = ROOT / ".pre-commit-config.yaml"
LOCK = ROOT / "uv.lock"
REQUIREMENT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*")

FAMILIES = {
    "B",
    "BLE",
    "C4",
    "D",
    "DTZ",
    "E",
    "F",
    "I",
    "PGH",
    "PLC",
    "PLE",
    "PLW",
    "PT",
    "RUF",
    "S",
    "SIM",
    "T20",
    "TID",
    "UP",
    "W",
}
IGNORED_EVERYWHERE = ["D105", "D107", "PT018"]

PROCESS = """import subprocess


def run(args: list[str]) -> None:
    subprocess.run(["git", *args], check=True)
"""
PLANTED = {
    "S603": PROCESS,
    "T201": 'print("a line")\n',
    "BLE001": """def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as file:
            return file.read()
    except Exception:
        return ""
""",
    "DTZ005": "import datetime\n\nNOW = datetime.datetime.now()\n",
    "PGH004": "VALUE = 1  # noqa\n",
}


def pyproject() -> dict[str, Any]:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def ruff() -> dict[str, Any]:
    settings: dict[str, Any] = pyproject()["tool"]["ruff"]
    return settings


def requirements() -> list[str]:
    """The names of every requirement of the project: its dependencies, its extras and its dependency groups."""
    project = pyproject()
    found = list(project["project"].get("dependencies", []))
    for extra in project["project"].get("optional-dependencies", {}).values():
        found += extra
    for group in project.get("dependency-groups", {}).values():
        found += [entry for entry in group if isinstance(entry, str)]
    return [match.group(0).lower() for entry in found if (match := REQUIREMENT_NAME.match(entry))]


def findings(source: str, file_name: str) -> set[str]:
    """The rule codes ruff reports for ``source`` read as ``file_name``, with the checkout's configuration."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--output-format",
            "concise",
            "--stdin-filename",
            file_name,
            "-",
        ],
        cwd=ROOT,
        input=source,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode in (0, 1), result.stderr
    return set(re.findall(rf"^{re.escape(file_name)}:\d+:\d+: ([A-Z]+[0-9]+) ", result.stdout, re.MULTILINE))


def test_ruff_selects_the_families() -> None:
    settings = ruff()

    assert set(settings["lint"]["select"]) == FAMILIES
    assert settings["lint"]["ignore"] == IGNORED_EVERYWHERE
    assert settings["line-length"] == 120
    assert settings["target-version"] == "py313"


def test_every_per_file_ignore_carries_its_reason() -> None:
    """tomllib drops comments, so the table is read as text: every entry follows a comment line."""
    text = PYPROJECT.read_text(encoding="utf-8")
    table = re.search(r"^\[tool\.ruff\.lint\.per-file-ignores\]\n(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    assert table, "pyproject.toml has no [tool.ruff.lint.per-file-ignores]"
    lines = table.group(1).splitlines()

    entries = [(number, line) for number, line in enumerate(lines) if line.strip() and not line.startswith("#")]
    without_reason = [line for number, line in entries if number == 0 or not lines[number - 1].startswith("#")]

    assert entries, "the per-file ignores hold no entry"
    assert not without_reason, f"per-file ignores without a comment line above them: {without_reason}"


def test_ruff_is_the_only_formatter() -> None:
    """Two formatters rewrite each other's output; black would also be a second tool and a second hook."""
    config = yaml.safe_load(PRE_COMMIT_CONFIG.read_text(encoding="utf-8"))
    hooks = [f"{hook['id']} {hook.get('entry', '')}" for repo in config["repos"] for hook in repo["hooks"]]
    locked = {package["name"] for package in tomllib.loads(LOCK.read_text(encoding="utf-8"))["package"]}

    assert [hook for hook in hooks if "black" in hook] == []
    assert "black" not in pyproject()["tool"]
    assert "black" not in requirements()
    assert "black" not in locked


def test_ruff_leaves_markdown_and_docs_alone() -> None:
    """A format run over the Python blocks of a planning document changes its digest and voids its review."""
    settings = ruff()

    assert {"docs", "*.md"} <= set(settings["extend-exclude"])
    assert "exclude" not in settings, "exclude replaces ruff's default exclusions: extend them instead"


def test_mypy_is_strict() -> None:
    mypy = pyproject()["tool"]["mypy"]

    assert mypy["strict"] is True
    assert mypy["disallow_any_explicit"] is True


def test_the_coverage_floor_is_set_once_and_never_measured_by_default() -> None:
    """One number, read by every run that measures; a run that does not measure never fails on it."""
    project = pyproject()
    coverage = project["tool"]["coverage"]
    test_cov = re.search(r"^test-cov:.*\n((?:\t.*\n?)*)", MAKEFILE.read_text(encoding="utf-8"), re.MULTILINE)

    assert coverage["report"]["fail_under"] == 90
    assert coverage["run"]["branch"] is True
    assert coverage["run"]["source"] == ["keyrotator"]
    assert "--cov" not in project["tool"]["pytest"]["ini_options"]["addopts"]
    assert test_cov, "the Makefile has no target test-cov"
    assert "--cov=keyrotator" in test_cov.group(1)


@pytest.mark.parametrize("code", PLANTED)
def test_a_planted_finding_fails_in_the_package(code: str) -> None:
    assert code in findings(PLANTED[code], "keyrotator/_planted.py")


def test_the_tests_may_assert_and_start_processes_but_not_print() -> None:
    source = PROCESS + "\n\ndef test_it() -> None:\n    assert run\n"

    assert findings(source, "tests/unit/_planted.py") & {"S101", "S603", "S607"} == set()
    assert "T201" in findings('print("a line")\n', "tests/unit/_planted.py")
