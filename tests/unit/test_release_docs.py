"""``CHANGELOG.md`` and the README install tags, pinned without a process or a connection (post-dualezustellung-sdk's
``tests/unit/test_release_docs.py``, after leikom-sdk's, adapted to the two ways keyrotator is installed: a uv
source pin and ``uvx --from git+…@<tag>``; releases are GitHub tags only, never PyPI).

The changelog is hand-maintained: a standing ``## Unreleased`` on top with the five commitizen groups, then, newest
first, one section headed ``## vX.Y.Z — YYYY-MM-DD`` for ``v0.1.0`` and every tag with a breaking change, its groups
in the same fixed order. Every tag the README names is one the changelog names, or ``v0.1.0`` while the changelog
names none.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHANGELOG = ROOT / "CHANGELOG.md"
README = ROOT / "README.md"

GROUPS = ["Breaking", "Added", "Fixed", "Performance", "Security"]
FIRST_RELEASE = "v0.1.0"
TAG_HEADING = re.compile(r"^(v\d+\.\d+\.\d+) — \d{4}-\d{2}-\d{2}$")
README_TAGS = (
    re.compile(r'keyrotator = \{ git = "https://github\.com/maxhoheiser/keyrotator", tag = "(v[^"]+)" \}'),
    re.compile(r"uvx --from git\+https://github\.com/maxhoheiser/keyrotator@(v\S+) keyrotator"),
)

Sections = list[tuple[str, list[str]]]


def sections(text: str) -> Sections:
    """``(heading, [group, …])`` for every ``## `` section, in file order, repeated headings kept."""
    result: Sections = []
    for line in text.splitlines():
        if line.startswith("## "):
            result.append((line[3:], []))
        elif line.startswith("### ") and result:
            result[-1][1].append(line[4:])
    return result


def group_problem(groups: list[str]) -> str | None:
    """Why ``groups`` break the fixed order, or ``None`` when they keep it."""
    if unknown := sorted(set(groups) - set(GROUPS)):
        return f"unknown group {unknown}"
    if len(groups) != len(set(groups)):
        return "a group repeats"
    if groups != [group for group in GROUPS if group in groups]:
        return f"groups out of order {groups}"
    return None


def dated_tags(parsed: Sections) -> list[str]:
    return [match.group(1) for heading, _ in parsed if (match := TAG_HEADING.match(heading))]


def pinned_tags(readme: str) -> list[str]:
    """The tag of each README install snippet: the uv source pin and the uvx line."""
    tags = []
    for pattern in README_TAGS:
        match = pattern.search(readme)
        assert match, f"the README has no install snippet matching {pattern.pattern}"
        tags.append(match.group(1))
    return tags


def pins_a_documented_tag(tag: str, parsed: Sections) -> bool:
    """A dated section names ``tag``, or no section is dated yet and ``tag`` is the first release."""
    tags = dated_tags(parsed)
    return tag in tags if tags else tag == FIRST_RELEASE


@pytest.fixture(scope="module")
def changelog() -> Sections:
    return sections(CHANGELOG.read_text(encoding="utf-8"))


def test_unreleased_comes_first_with_every_group(changelog: Sections) -> None:
    heading, groups = changelog[0]

    assert heading == "Unreleased", heading
    assert groups == GROUPS, groups


def test_every_other_heading_is_a_dated_tag(changelog: Sections) -> None:
    undated = [heading for heading, _ in changelog[1:] if not TAG_HEADING.match(heading)]

    assert not undated, f"CHANGELOG.md headings that are not `vX.Y.Z — YYYY-MM-DD`: {undated}"


def test_tags_are_newest_first_and_never_repeat(changelog: Sections) -> None:
    versions = [tuple(int(part) for part in tag[1:].split(".")) for tag in dated_tags(changelog)]

    assert versions == sorted(set(versions), reverse=True), dated_tags(changelog)


def test_groups_keep_the_order_and_never_repeat(changelog: Sections) -> None:
    problems = {heading: problem for heading, groups in changelog if (problem := group_problem(groups))}

    assert not problems, problems


def test_readme_links_the_changelog() -> None:
    assert "[CHANGELOG.md](CHANGELOG.md)" in README.read_text(encoding="utf-8")


def test_readme_states_the_major_rule() -> None:
    assert "bumps the major version" in README.read_text(encoding="utf-8")


@pytest.mark.parametrize("snippet", [0, 1], ids=["uv source", "uvx"])
def test_readme_pins_a_documented_tag(changelog: Sections, snippet: int) -> None:
    tag = pinned_tags(README.read_text(encoding="utf-8"))[snippet]

    assert pins_a_documented_tag(tag, changelog), (
        f"README.md pins {tag}, which no dated section of CHANGELOG.md names"
        if dated_tags(changelog)
        else f"README.md pins {tag} while CHANGELOG.md names no tag; only {FIRST_RELEASE} is allowed then"
    )


def test_readme_never_offers_pypi() -> None:
    """The name `keyrotator` on PyPI belongs to another project: installing it by name would install that one."""
    readme = README.read_text(encoding="utf-8")

    assert "pip install keyrotator" not in readme
    assert "uv add keyrotator" not in readme
    assert "never published there" in readme


@pytest.mark.parametrize(
    ("heading", "problem"),
    [
        ("v0.1.0", "a tag heading without its date"),
        ("0.1.0 — 2026-12-01", "a tag heading without the v prefix"),
        ("v0.1 — 2026-12-01", "a two-part version"),
        ("v0.1.0 - 2026-12-01", "a hyphen instead of the dash"),
    ],
)
def test_a_malformed_heading_is_caught(heading: str, problem: str) -> None:
    assert not TAG_HEADING.match(heading), problem


def test_groups_out_of_order_are_caught() -> None:
    parsed = sections("## Unreleased\n### Added\n### Breaking\n")

    assert group_problem(parsed[0][1]) == "groups out of order ['Added', 'Breaking']"
    assert group_problem(["Added", "Added"]) == "a group repeats"
    assert group_problem(["Changed"]) == "unknown group ['Changed']"


def test_an_undocumented_readme_tag_is_caught() -> None:
    released = sections("## Unreleased\n## v0.1.0 — 2026-12-01\n### Added\n")
    unreleased = sections("## Unreleased\n### Breaking\n")

    assert pins_a_documented_tag("v0.1.0", released)
    assert not pins_a_documented_tag("v0.1.1", released)
    assert pins_a_documented_tag(FIRST_RELEASE, unreleased)
    assert not pins_a_documented_tag("v0.1.1", unreleased)
