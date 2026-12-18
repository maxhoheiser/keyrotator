"""``scripts/post_review.py`` without GitHub: the summary from the execution file, the inline block, the posted
text, the summary comment, the refusals and ``previous``.

The execution file is built in each test from the records the workflow reads: ``assistant`` records with
``parent_tool_use_id`` and ``message.content`` text parts, and one ``result`` record. ``subprocess.run`` is
replaced, so no ``git`` or ``gh`` call leaves the process.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).parents[2]
_SPEC = importlib.util.spec_from_file_location("post_review", REPO / "scripts" / "post_review.py")
assert _SPEC and _SPEC.loader
post_review = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = post_review
_SPEC.loader.exec_module(post_review)

HEAD = "0123456789abcdef"
RUN_URL = "https://github.com/maxhoheiser/keyrotator/actions/runs/42"
SUMMARY_URL = "https://github.com/maxhoheiser/keyrotator/pull/36#issuecomment-9"
DIFF = (
    "diff --git a/tests/unit/test_cli.py b/tests/unit/test_cli.py\n"
    "--- a/tests/unit/test_cli.py\n"
    "+++ b/tests/unit/test_cli.py\n"
    "@@ -40,0 +41,3 @@ def test_x():\n"
    "+a\n+b\n+c\n"
    "@@ -60 +64 @@ def test_y():\n"
    "+d\n"
    "diff --git a/keyrotator/cli.py b/keyrotator/cli.py\n"
    "--- a/keyrotator/cli.py\n"
    "+++ b/keyrotator/cli.py\n"
    "@@ -10,2 +10,2 @@\n"
    "+e\n+f\n"
)
SUMMARY = (
    "## Review: changes needed\n"
    "\n"
    "| ⏱️ Estimated effort to review | 2 |\n"
    "| 🏅 Score | 85 |\n"
    "| 🧪 Tests | PR contains tests |\n"
    "| 🔒 Security | No security concerns identified |\n"
    "| ⚡ Findings | 1 Blocking |\n"
    "\n"
    "The pull request adds the file download; one scenario has no test.\n"
    "\n"
    "| # | Severity | Where | Finding |\n"
    "|---|---|---|---|\n"
    "| 1 | Blocking | `keyrotator/cli.py:210` | the origin guard is bypassed |\n"
    "\n"
    "### Not reviewed\n"
    "- `.claude/hooks/planner-guard.py`: the base branch's copy was in the tree\n"
)
IN_DIFF = {"path": "tests/unit/test_cli.py", "line": 41, "body": "**Should fix** · test\n\nNo assert."}
RANGE_IN_DIFF = {"path": "tests/unit/test_cli.py", "line": 43, "start_line": 41, "body": "**Note** · range"}
OUTSIDE = {"path": "keyrotator/cli.py", "line": 210, "body": "**Blocking** · bug\n\nBypassed."}


def _block(entries: object) -> str:
    return f"<!-- pr-review:inline\n{json.dumps(entries)}\n-->\n"


class FakeGh:
    """Records every subprocess call, answers ``git diff``, the comment listing and ``--jq .html_url``."""

    def __init__(self, comments: list[dict[str, object]] | None = None, refuse_review: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.inputs: list[str | None] = []
        self.bodies: dict[Path, str] = {}
        self.comments = comments or []
        self.refuse_review = refuse_review

    def __call__(self, args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        stdin = kwargs.get("input")
        self.inputs.append(stdin if isinstance(stdin, str) else None)
        for arg in args:
            if arg.startswith("body=@"):
                body_file = Path(arg.removeprefix("body=@"))
                self.bodies[body_file] = body_file.read_text(encoding="utf-8")
        if args[:2] == ["git", "diff"]:
            return subprocess.CompletedProcess(args, 0, DIFF, "")
        if args[:3] == ["gh", "api", "--paginate"]:
            lines = [
                json.dumps({"id": c["id"], "login": c["user"], "body": c["body"]}, ensure_ascii=False)
                for c in self.comments
            ]
            return subprocess.CompletedProcess(args, 0, "\n".join(lines) + "\n", "")
        if self.refuse_review and args[-1] == "-" and args[4].endswith("/reviews"):
            raise subprocess.CalledProcessError(1, args, "", "HTTP 422")
        if ".html_url" in args:
            return subprocess.CompletedProcess(args, 0, SUMMARY_URL + "\n", "")
        return subprocess.CompletedProcess(args, 0, "", "")

    def gh(self, *prefix: str) -> list[list[str]]:
        return [call for call in self.calls if call[: len(prefix) + 1] == ["gh", *prefix]]

    def posted(self, call: list[str]) -> str:
        arg = next(arg for arg in call if arg.startswith("body=@"))
        return self.bodies[Path(arg.removeprefix("body=@"))]

    def review_payload(self) -> dict[str, object]:
        (review,) = [call for call in self.gh("api", "-X", "POST") if call[4].endswith("/reviews")]
        return dict(json.loads(self.inputs[self.calls.index(review)] or "{}"))

    def summary_body(self) -> str:
        comment_calls = [call for call in self.gh("api", "-X") if "--jq" in call]
        (call,) = comment_calls
        return self.posted(call)


def _execution(
    tmp_path: Path,
    main_text: str = SUMMARY,
    *,
    reviewer_text: str = "## Review: report nothing\n- file: x",
    is_error: object = False,
    with_result: bool = True,
    duration_ms: int = 240_000,
) -> Path:
    records: list[dict[str, object]] = [
        {"type": "system", "subtype": "init", "model": "z-ai/glm-5.3", "mcp_servers": []},
        {
            "type": "assistant",
            "parent_tool_use_id": None,
            "message": {
                "content": [
                    {"type": "text", "text": "Reading the files the workflow prepared."},
                    {"type": "tool_use", "id": "toolu_1", "name": "Agent", "input": {"subagent": "pr-review-code"}},
                ]
            },
        },
        {
            "type": "assistant",
            "parent_tool_use_id": "toolu_1",
            "message": {"content": [{"type": "text", "text": reviewer_text}]},
        },
        {
            "type": "user",
            "parent_tool_use_id": None,
            "message": {"content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "No findings."}]},
        },
        {
            "type": "assistant",
            "parent_tool_use_id": None,
            "message": {"content": [{"type": "text", "text": main_text}]},
        },
        {"type": "assistant", "parent_tool_use_id": "toolu_2", "message": {"content": [{"type": "text", "text": "x"}]}},
    ]
    if with_result:
        records.append(
            {
                "type": "result",
                "subtype": "success",
                "is_error": is_error,
                "num_turns": 23,
                "duration_ms": duration_ms,
                "result": "the summary",
                "modelUsage": {"z-ai/glm-5.3": {"inputTokens": 61000, "outputTokens": 4100, "costUSD": 0.12}},
            }
        )
    path = tmp_path / "execution.json"
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return path


def _run(
    monkeypatch: pytest.MonkeyPatch,
    execution_file: Path,
    fake: FakeGh,
    *,
    depth: str = "simple",
    summary_id: str = "",
) -> int:
    monkeypatch.setattr(post_review.subprocess, "run", fake)
    argv = [
        "summary",
        "--execution-file",
        str(execution_file),
        "--pr",
        "36",
        "--head",
        HEAD,
        "--depth",
        depth,
        "--base",
        "origin/main",
        "--run-url",
        RUN_URL,
        "--summary-id",
        summary_id,
    ]
    return int(post_review.main(argv))


def test_summary_is_the_last_main_text_from_its_review_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, f"All five reviewers answered.\n\n{SUMMARY}"), fake) == 0

    body = fake.summary_body()
    assert body.startswith("<!-- pr-review -->\n## Review: changes needed\n")
    assert "All five reviewers answered" not in body
    assert "report nothing" not in body
    assert "The pull request adds the file download" in body


@pytest.mark.parametrize(
    ("main_text", "options"),
    [
        ("All five reviewers answered; nothing to add.", {}),
        (SUMMARY, {"is_error": True}),
        (SUMMARY, {"is_error": None}),
        (SUMMARY, {"with_result": False}),
    ],
    ids=["no-review-line", "error-result", "is-error-missing", "no-result-record"],
)
def test_session_without_a_summary_posts_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    main_text: str,
    options: dict[str, object],
) -> None:
    fake = FakeGh()

    execution = _execution(tmp_path, main_text, reviewer_text=SUMMARY, **options)
    assert _run(monkeypatch, execution, fake) == 1

    assert capsys.readouterr().out.splitlines()[-1] == "the review session ended without a summary"
    assert fake.calls == []


def test_missing_execution_file_posts_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, tmp_path / "missing.json", fake) == 1

    assert capsys.readouterr().out.strip() == "the review session ended without a summary"
    assert fake.calls == []


def test_inline_entries_inside_the_diff_become_one_comment_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeGh()
    text = SUMMARY + "\n" + _block([IN_DIFF, OUTSIDE, RANGE_IN_DIFF])

    assert _run(monkeypatch, _execution(tmp_path, text), fake) == 0

    payload = fake.review_payload()
    assert payload["event"] == "COMMENT"
    assert payload["commit_id"] == HEAD
    assert payload["comments"] == [
        {"path": "tests/unit/test_cli.py", "line": 41, "side": "RIGHT", "body": IN_DIFF["body"]},
        {
            "path": "tests/unit/test_cli.py",
            "line": 43,
            "side": "RIGHT",
            "body": "**Note** · range",
            "start_line": 41,
            "start_side": "RIGHT",
        },
    ]
    diff_call = fake.calls[0]
    assert diff_call[:2] == ["git", "diff"] and "origin/main...HEAD" in diff_call and "-U0" in diff_call
    body = fake.summary_body()
    assert "pr-review:inline" not in body and '"path"' not in body
    assert "`keyrotator/cli.py:210`" in body


@pytest.mark.parametrize(
    "entry",
    [OUTSIDE, {**RANGE_IN_DIFF, "line": 45}, {**RANGE_IN_DIFF, "start_line": 39}],
    ids=["outside", "range-ends-outside", "range-starts-outside"],
)
def test_entry_outside_the_diff_creates_no_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, entry: dict[str, object]
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, SUMMARY + _block([entry])), fake) == 0

    assert [call for call in fake.gh("api", "-X", "POST") if call[4].endswith("/reviews")] == []
    assert "`keyrotator/cli.py:210`" in fake.summary_body()


def test_the_last_inline_marker_starts_the_block(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()
    quoted = SUMMARY + "\n```\n<!-- pr-review:inline\n[]\n-->\n```\n\n" + _block([IN_DIFF])

    assert _run(monkeypatch, _execution(tmp_path, quoted), fake) == 0

    comments = fake.review_payload()["comments"]
    assert isinstance(comments, list) and [c["body"] for c in comments] == [IN_DIFF["body"]]
    body = fake.summary_body()
    assert body.count("<!-- pr-review:inline") == 1 and "```\n<!-- pr-review:inline\n[]\n-->\n```" in body


@pytest.mark.parametrize(("depth", "limit"), [("simple", 10), ("complex", 25)])
def test_inline_comments_stop_at_the_depth_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, depth: str, limit: int
) -> None:
    fake = FakeGh()
    entries = [OUTSIDE] + [{**IN_DIFF, "body": f"finding {n}"} for n in range(30)]

    assert _run(monkeypatch, _execution(tmp_path, SUMMARY + _block(entries)), fake, depth=depth) == 0

    comments = fake.review_payload()["comments"]
    assert isinstance(comments, list)
    assert [c["body"] for c in comments] == [f"finding {n}" for n in range(limit)]


@pytest.mark.parametrize(
    "block",
    [
        '<!-- pr-review:inline\n[{"path": "tests/unit/test_cli.py", "line": 41,\n-->\n',
        _block({"path": "tests/unit/test_cli.py", "line": 41, "body": "x"}),
        _block([IN_DIFF, {"path": "tests/unit/test_cli.py", "line": 41}]),
        _block([{**IN_DIFF, "line": "41"}]),
        _block([{**IN_DIFF, "start_line": 43}]),
        "<!-- pr-review:inline\n[" + json.dumps(IN_DIFF) + "]\n",
    ],
    ids=["bad-json", "not-a-list", "entry-without-body", "line-not-a-number", "start-after-line", "no-end"],
)
def test_malformed_block_posts_no_inline_comment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], block: str
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, SUMMARY + "\n" + block), fake) == 0

    assert [call for call in fake.gh("api", "-X", "POST") if call[4].endswith("/reviews")] == []
    assert "the inline block is malformed; its findings stay in the summary" in capsys.readouterr().out
    body = fake.summary_body()
    assert "pr-review:inline" not in body and "### Not reviewed" in body


def test_refused_inline_review_still_posts_the_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FakeGh(refuse_review=True)

    assert _run(monkeypatch, _execution(tmp_path, SUMMARY + _block([IN_DIFF])), fake) == 0

    assert "GitHub refused the inline comments; their findings stay in the summary" in capsys.readouterr().out
    assert fake.summary_body().startswith("<!-- pr-review -->\n")


def test_summary_carries_the_overview_row_and_the_footer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, duration_ms=4 * 60_000 + 10_000), fake) == 0

    lines = fake.summary_body().splitlines()
    assert lines[:5] == [
        "<!-- pr-review -->",
        "## Review: changes needed",
        "",
        "| Review | simple · 4 min · commit `01234567` |",
        "|---|---|",
    ]
    assert lines[5] == "| ⏱️ Estimated effort to review | 2 |"
    assert lines[-4:] == ["<!-- pr-review:footer -->", "", "---", f"<sub>[run]({RUN_URL})</sub>"]


def test_lines_the_poster_adds_name_no_model_cost_or_tokens(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path), fake, depth="complex") == 0

    added = [line for line in fake.summary_body().splitlines() if line not in SUMMARY.splitlines()]
    updated = fake.posted(fake.gh("api", "-X", "POST")[-1])
    for line in [*added, updated]:
        lowered = line.lower()
        assert not any(word in lowered for word in ("glm", "fable", "claude", "$", "token", "🤖")), line
    assert "| Review | complex · 4 min · commit `01234567` |" in added


def test_overview_header_the_session_wrote_is_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()
    copied = SUMMARY.replace("\n\n| ⏱️", "\n\n| Review | simple · 3 min · commit `deadbeef` |\n|---|---|\n| ⏱️", 1)

    assert _run(monkeypatch, _execution(tmp_path, copied), fake) == 0

    body = fake.summary_body()
    assert body.count("| Review |") == 1 and "deadbeef" not in body
    assert body.count("|---|---|\n") == 2


def test_summary_without_an_overview_gets_the_row_under_its_heading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, "## Review: no open findings\n\nNothing is open.\n"), fake) == 0

    assert fake.summary_body().splitlines()[1:6] == [
        "## Review: no open findings",
        "",
        "| Review | simple · 4 min · commit `01234567` |",
        "|---|---|",
        "",
    ]


def test_existing_summary_comment_is_patched_through_a_body_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path), fake, summary_id="5") == 0

    (patch,) = fake.gh("api", "-X", "PATCH")
    assert patch[4] == "repos/{owner}/{repo}/issues/comments/5"
    body_file = Path(next(arg for arg in patch if arg.startswith("body=@")).removeprefix("body=@"))
    assert not body_file.exists()
    assert fake.bodies[body_file].startswith("<!-- pr-review -->\n")
    assert [call[4] for call in fake.gh("api", "-X", "POST")] == ["repos/{owner}/{repo}/issues/36/comments"]


def test_summary_comment_is_posted_when_none_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path), fake) == 0

    assert fake.gh("api", "-X", "PATCH") == []
    summary, updated = fake.gh("api", "-X", "POST")
    assert summary[4] == updated[4] == "repos/{owner}/{repo}/issues/36/comments"
    assert fake.posted(summary).startswith("<!-- pr-review -->\n")


def test_review_updated_comment_links_the_summary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path), fake, summary_id="9") == 0

    (updated,) = fake.gh("api", "-X", "POST")
    assert fake.posted(updated) == (
        f"**Review updated** for commit `01234567` (simple): changes needed. [Read the review]({SUMMARY_URL})"
    )


def test_summary_over_the_comment_limit_is_cut(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()
    long_summary = SUMMARY + "\n".join(f"- observation {n}: " + "x" * 80 for n in range(800)) + "\n"

    assert _run(monkeypatch, _execution(tmp_path, long_summary), fake) == 0

    body = fake.summary_body()
    note = "**Cut here: the summary is over the length GitHub allows for a comment. The inline comments are complete.**"
    assert body.endswith(f"\n\n{note}\n")
    assert len(body) == 60_000 + len(f"\n\n{note}\n")


@pytest.mark.parametrize(
    "text",
    [
        SUMMARY + "\nReviewed in four minutes 🤖\n",
        SUMMARY + "\nCo-Authored-By: someone <x@example.com>\n\nmore\n",
        SUMMARY.replace("one scenario has no test.", "one scenario has no test (generated with Claude Code)."),
        SUMMARY.replace("one scenario has no test.", "this text was written by the model."),
        SUMMARY.replace("one scenario has no test.", "Reviewed using AI."),
        SUMMARY + "\nopenrouter/z-ai/glm-5.3\n",
        SUMMARY + "\n— Fable\n",
        SUMMARY + _block([{**IN_DIFF, "body": "**Note** · x\n\npowered by anthropic"}]),
        SUMMARY + _block([{**IN_DIFF, "body": "🤖 found this"}]),
    ],
    ids=[
        "robot",
        "co-author",
        "generated-with-term",
        "written-by-model",
        "reviewed-using-ai",
        "last-line-provider",
        "last-line-model-name",
        "inline-phrase",
        "inline-robot",
    ],
)
def test_attribution_refuses_to_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path, text), fake) == 1

    out = capsys.readouterr().out.splitlines()
    assert out[1] == "refusing to post: attribution text in the review"
    assert out[2].startswith(("summary: ", "inline comment 1: ")) and " line " in out[2]
    assert fake.calls == []


def test_backtick_quoted_claude_path_on_the_last_line_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()
    text = SUMMARY + "- `.claude/hooks/planner-guard.py` was not reviewed: the base branch's copy was in the tree\n"

    assert _run(monkeypatch, _execution(tmp_path, text), fake) == 0

    assert fake.summary_body().count("`.claude/hooks/planner-guard.py`") == 2


def test_attribution_terms_are_pinned() -> None:
    assert post_review.ATTRIBUTION_TERMS == ("opencode", "openrouter", "claude", "anthropic", "glm", "fable", "kimi")


def test_job_log_prints_the_result_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FakeGh()

    assert _run(monkeypatch, _execution(tmp_path), fake) == 0

    logged = json.loads(capsys.readouterr().out.splitlines()[0])
    assert logged == {
        "is_error": False,
        "num_turns": 23,
        "duration_ms": 240_000,
        "modelUsage": {"z-ai/glm-5.3": {"inputTokens": 61000, "outputTokens": 4100, "costUSD": 0.12}},
    }
    assert not any("glm" in body for body in fake.bodies.values())


def _comment(comment_id: int, body: str, user: str = "github-actions[bot]") -> dict[str, object]:
    return {"id": comment_id, "user": user, "body": body}


def _previous(monkeypatch: pytest.MonkeyPatch, fake: FakeGh, out: Path) -> int:
    monkeypatch.setattr(post_review.subprocess, "run", fake)
    return int(post_review.main(["previous", "--pr", "36", "--out", str(out)]))


def test_previous_writes_the_newest_summary_without_what_the_poster_added(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    posted = post_review.comment_body(SUMMARY, "simple", 4, HEAD, RUN_URL)
    fake = FakeGh(
        [
            _comment(3, "<!-- pr-review -->\n<!-- pr-review:placeholder -->\n## Review: not requested yet\n"),
            _comment(7, posted),
            _comment(5, posted.replace("changes needed", "minor points")),
            _comment(8, "<!-- pr-agent:review --> another bot"),
            _comment(9, "<!-- pr-review -->\n## Review: no open findings\n", user="a-member"),
        ]
    )
    out = tmp_path / "previous-review.md"

    assert _previous(monkeypatch, fake, out) == 0

    assert capsys.readouterr().out == "7\n"
    assert out.read_text(encoding="utf-8") == SUMMARY
    (listing,) = fake.gh("api", "--paginate")
    assert listing[3] == "repos/{owner}/{repo}/issues/36/comments?per_page=100"


def test_previous_writes_nothing_for_the_placeholder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    placeholder = "<!-- pr-review -->\n<!-- pr-review:placeholder -->\n## Review: not requested yet\n"
    fake = FakeGh([_comment(3, placeholder)])
    out = tmp_path / "previous-review.md"

    assert _previous(monkeypatch, fake, out) == 0

    assert capsys.readouterr().out == "3\n"
    assert not out.exists()


def test_previous_without_a_summary_comment_prints_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FakeGh([_comment(1, "a remark", user="a-member"), _comment(2, "<!-- pr-agent:review --> another bot")])
    out = tmp_path / "previous-review.md"

    assert _previous(monkeypatch, fake, out) == 0

    assert capsys.readouterr().out == ""
    assert not out.exists()


def test_diff_lines_cover_right_side_hunks_only(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeGh()
    monkeypatch.setattr(post_review.subprocess, "run", fake)

    assert post_review.diff_lines("origin/main") == {
        "tests/unit/test_cli.py": {41, 42, 43, 64},
        "keyrotator/cli.py": {10, 11},
    }
    assert fake.calls == [["git", "diff", "--no-ext-diff", "--no-textconv", "origin/main...HEAD", "-U0"]]
