"""The package as a consumer imports it: its version, its type marker, and nothing that pretends to work.

The package holds no product code yet; the planned changes add it (AGENTS.md "Project documents").
"""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

import keyrotator

PACKAGE = Path(keyrotator.__file__).parent


def test_version_is_the_installed_distributions() -> None:
    assert isinstance(keyrotator.__version__, str)
    assert keyrotator.__version__
    assert keyrotator.__version__ == version("keyrotator")


def test_the_package_carries_its_type_marker() -> None:
    assert (PACKAGE / "py.typed").is_file()


def test_package_holds_no_placeholder() -> None:
    assert [path.name for path in PACKAGE.rglob("*.py") if "NotImplementedError" in path.read_text()] == []
