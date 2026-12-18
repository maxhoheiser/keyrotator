"""Post a pull request's review: its one summary comment and the inline comments of one review.

``.github/workflows/review.yml`` runs the base branch's copy of this script, never the pull request's.

    python3 post_review.py previous --pr 36 --out .pr-review/previous-review.md
    python3 post_review.py summary --execution-file <file> --pr 36 --head <sha> --depth simple \\
        --base origin/main --run-url <url> [--summary-id <id>]

``previous`` prints the id of the pull request's summary comment and writes the earlier review into ``--out``
without what ``summary`` added to it (nothing for the placeholder). ``summary`` reads the review session's execution
file, refuses text that discloses how it was produced, posts the entries of its inline block that lie in the diff as
one ``COMMENT`` review, writes the summary into the summary comment and posts a short comment that links it.
Standard library only; every GitHub call goes through ``gh``.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MARKER = "<!-- pr-review -->"
PLACEHOLDER = "<!-- pr-review:placeholder -->"
FOOTER = "<!-- pr-review:footer -->"
INLINE_START = "<!-- pr-review:inline"
INLINE_END = "-->"
SUMMARY_AUTHOR = "github-actions[bot]"
SUMMARY_HEADING = "## Review"
OVERVIEW_ROW = "| Review |"
OVERVIEW_SEPARATOR = "|---|---|"
ATTRIBUTION_TERMS = ("opencode", "openrouter", "claude", "anthropic", "glm", "fable", "kimi")
REFUSAL = "refusing to post: attribution text in the review"
NO_SUMMARY = "the review session ended without a summary"
INLINE_LIMITS = {"simple": 10, "complex": 25}
COMMENT_LIMIT = 65000
CUT_AT = 60000
CUT_NOTE = "**Cut here: the summary is over the length GitHub allows for a comment. The inline comments are complete.**"
ROBOT = "\U0001f916"

_TERMS = "|".join(re.escape(term) for term in ATTRIBUTION_TERMS)
_PHRASE = re.compile(
    rf"\b(?:generated|written|created|produced|reviewed|powered)\s+(?:by|with|using)\b.*?"
    rf"(?:{_TERMS}|\bmodel\b|\bassistant\b|\bAI\b)",
    re.IGNORECASE,
)
_CO_AUTHOR = re.compile(r"^\s*co-authored-by:", re.IGNORECASE)
_CODE_SPAN = re.compile(r"`[^`]*`")
_SEPARATOR = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+\s*$")
_VERDICT = re.compile(r"^## Review[^:]*:\s*(?P<verdict>.*)$")
_FILE = re.compile(r"^\+\+\+ b/(?P<path>.+)$")
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,(?P<count>\d+))? @@")


@dataclass(frozen=True)
class InlineComment:
    path: str
    line: int
    body: str
    start_line: int | None = None

    def lines(self) -> range:
        return range(self.start_line or self.line, self.line + 1)


def _gh(*args: str, stdin: str | None = None) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, input=stdin).stdout


def _with_body_file(body: str, *args: str) -> str:
    """Run ``gh <args> -F body=@<file>`` with ``body`` in a temporary file, deleted afterwards."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as handle:
        handle.write(body)
        path = handle.name
    try:
        return _gh(*args, "-F", f"body=@{path}")
    finally:
        Path(path).unlink(missing_ok=True)


def attribution(text: str) -> str | None:
    """The first sign in ``text`` that it names how it was produced, as ``<rule> on line <n>``, or None."""
    lines = text.splitlines()
    for number, line in enumerate(lines, start=1):
        if ROBOT in line:
            return f"robot emoji on line {number}"
        if _CO_AUTHOR.match(line):
            return f"co-author line on line {number}"
        if _PHRASE.search(line):
            return f"production phrase on line {number}"
    for number in range(len(lines), 0, -1):
        if lines[number - 1].strip():
            bare = _CODE_SPAN.sub("", lines[number - 1]).lower()
            if any(term in bare for term in ATTRIBUTION_TERMS):
                return f"term on the last line, line {number}"
            break
    return None


def read_session(execution_file: Path) -> tuple[dict[str, object] | None, str]:
    """The last ``result`` record and the last text of the main conversation (``""`` when there is none)."""
    try:
        records = json.loads(execution_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, ""
    if not isinstance(records, list):
        return None, ""
    result: dict[str, object] | None = None
    text = ""
    for record in records:
        if not isinstance(record, dict):
            continue
        if record.get("type") == "result":
            result = record
        elif record.get("type") == "assistant" and record.get("parent_tool_use_id") is None:
            message = record.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            parts = [
                part["text"]
                for part in content or []
                if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str)
            ]
            joined = "\n\n".join(parts)
            if joined:
                text = joined
    return result, text


def summary_from(text: str) -> str | None:
    """``text`` from its first line starting with ``## Review`` to its end, or None."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith(SUMMARY_HEADING):
            return "\n".join(lines[index:]).rstrip() + "\n"
    return None


def _inline_entry(raw: object) -> InlineComment | None:
    if not isinstance(raw, dict):
        return None
    path, line, body, start = raw.get("path"), raw.get("line"), raw.get("body"), raw.get("start_line")
    if not isinstance(path, str) or not path or not isinstance(body, str) or not body.strip():
        return None
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        return None
    if start is None or start == line:
        return InlineComment(path, line, body)
    if not isinstance(start, int) or isinstance(start, bool) or not 1 <= start < line:
        return None
    return InlineComment(path, line, body, start)


def split_inline(summary: str) -> tuple[str, list[InlineComment] | None]:
    """The summary without its inline block, and the block's entries; None for a malformed block.

    The block ends the session's message, so the last marker line starts it: a finding may quote the marker.
    """
    lines = summary.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip().startswith(INLINE_START)]
    start = starts[-1] if starts else None
    if start is None:
        return summary, []
    first = lines[start].strip()[len(INLINE_START) :]
    if first.endswith(INLINE_END):
        end, raw = start, first[: -len(INLINE_END)]
    else:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].strip() == INLINE_END), len(lines))
        raw = "\n".join([first, *lines[start + 1 : end]])
    rest = "\n".join(lines[:start] + lines[end + 1 :]).rstrip() + "\n"
    if end == len(lines):
        return rest, None
    try:
        entries = json.loads(raw)
    except json.JSONDecodeError:
        return rest, None
    if not isinstance(entries, list):
        return rest, None
    comments = [_inline_entry(entry) for entry in entries]
    if any(comment is None for comment in comments):
        return rest, None
    return rest, [comment for comment in comments if comment is not None]


def diff_lines(base: str) -> dict[str, set[int]]:
    """RIGHT-side line numbers per path of ``git diff <base>...HEAD -U0``."""
    # The review session could write into .git/config; no external diff or textconv command it set may run here,
    # outside its sandbox and with the job's token in the environment.
    out = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--no-textconv", f"{base}...HEAD", "-U0"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    lines: dict[str, set[int]] = {}
    path: str | None = None
    for line in out.splitlines():
        file_match = _FILE.match(line)
        if file_match:
            path = file_match.group("path")
            lines.setdefault(path, set())
            continue
        hunk = _HUNK.match(line)
        if hunk and path is not None:
            start = int(hunk.group("start"))
            count = int(hunk.group("count") or 1)
            lines[path].update(range(start, start + count))
    return lines


def comment_body(summary: str, depth: str, minutes: int, head: str, run_url: str) -> str:
    """The summary comment: the marker, the summary with the overview's first row, and the footer."""
    lines = summary.rstrip().splitlines()
    row = f"{OVERVIEW_ROW} {depth} · {minutes} min · commit `{head[:8]}` |"
    first = next((i for i in range(1, len(lines)) if lines[i].strip()), len(lines))
    if first < len(lines) and lines[first].startswith("|"):
        end = first
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        rows = [line for line in lines[first:end] if not _SEPARATOR.match(line) and not line.startswith(OVERVIEW_ROW)]
        lines = [*lines[:first], row, OVERVIEW_SEPARATOR, *rows, *lines[end:]]
    else:
        lines = [*lines[:1], "", row, OVERVIEW_SEPARATOR, *lines[1:]]
    body = "\n".join([MARKER, *lines, "", FOOTER, "", "---", f"<sub>[run]({run_url})</sub>"]) + "\n"
    if len(body) > COMMENT_LIMIT:
        body = f"{body[:CUT_AT]}\n\n{CUT_NOTE}\n"
    return body


def strip_posted(body: str) -> str:
    """The summary inside a summary comment: without the marker, the overview's first row and the footer."""
    lines = body.splitlines()
    if lines and lines[0] == MARKER:
        lines = lines[1:]
    for index, line in enumerate(lines):
        if line.startswith(OVERVIEW_ROW):
            drop = 2 if index + 1 < len(lines) and _SEPARATOR.match(lines[index + 1]) else 1
            lines = lines[:index] + lines[index + drop :]
            break
    if FOOTER in lines:
        lines = lines[: lines.index(FOOTER)]
    return "\n".join(lines).rstrip() + "\n"


def summary_comment(pr: int) -> tuple[int, str] | None:
    """Id and body of the newest comment of ``github-actions[bot]`` that starts with the marker, or None."""
    raw = _gh(
        "api",
        "--paginate",
        f"repos/{{owner}}/{{repo}}/issues/{pr}/comments?per_page=100",
        "--jq",
        ".[] | {id, login: .user.login, body}",
    )
    newest: tuple[int, str] | None = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        comment = json.loads(line)
        comment_id, body = comment.get("id"), comment.get("body")
        if comment.get("login") != SUMMARY_AUTHOR or not isinstance(body, str) or not body.startswith(MARKER):
            continue
        if isinstance(comment_id, int) and (newest is None or comment_id > newest[0]):
            newest = (comment_id, body)
    return newest


def run_previous(pr: int, out: Path) -> int:
    comment = summary_comment(pr)
    if comment is None:
        return 0
    comment_id, body = comment
    print(comment_id)
    if PLACEHOLDER not in body.splitlines()[:2]:
        out.write_text(strip_posted(body), encoding="utf-8")
    return 0


def post_inline_review(pr: int, head: str, comments: list[InlineComment]) -> None:
    payload_comments: list[dict[str, object]] = []
    for comment in comments:
        entry: dict[str, object] = {"path": comment.path, "line": comment.line, "side": "RIGHT", "body": comment.body}
        if comment.start_line is not None:
            entry.update(start_line=comment.start_line, start_side="RIGHT")
        payload_comments.append(entry)
    payload = {
        "commit_id": head,
        "event": "COMMENT",
        "body": f"Findings of the review of commit `{head[:8]}` on their lines; the summary comment lists them all.",
        "comments": payload_comments,
    }
    _gh("api", "-X", "POST", f"repos/{{owner}}/{{repo}}/pulls/{pr}/reviews", "--input", "-", stdin=json.dumps(payload))


def run_summary(args: argparse.Namespace) -> int:
    result, text = read_session(args.execution_file)
    if result is not None:
        print(json.dumps({key: result.get(key) for key in ("is_error", "num_turns", "duration_ms", "modelUsage")}))
    summary = summary_from(text)
    if result is None or result.get("is_error") is not False or summary is None:
        print(NO_SUMMARY)
        return 1

    summary, comments = split_inline(summary)
    texts = [("summary", summary)] + [(f"inline comment {n}", c.body) for n, c in enumerate(comments or [], 1)]
    for where, content in texts:
        rule = attribution(content)
        if rule:
            print(REFUSAL)
            print(f"{where}: {rule}")
            return 1

    if comments is None:
        print("the inline block is malformed; its findings stay in the summary")
        comments = []
    changed = diff_lines(args.base)
    inline = [c for c in comments if all(n in changed.get(c.path, set()) for n in c.lines())]
    inline = inline[: INLINE_LIMITS[args.depth]]
    if inline:
        try:
            post_inline_review(args.pr, args.head, inline)
        except subprocess.CalledProcessError:
            print("GitHub refused the inline comments; their findings stay in the summary")
            inline = []

    duration = result.get("duration_ms")
    minutes = max(1, int((duration if isinstance(duration, (int, float)) else 0) / 60000 + 0.5))
    body = comment_body(summary, args.depth, minutes, args.head, args.run_url)
    if args.summary_id:
        target = ("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/issues/comments/{args.summary_id}")
    else:
        target = ("api", "-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{args.pr}/comments")
    url = _with_body_file(body, *target, "--jq", ".html_url").strip()

    verdict_match = _VERDICT.match(summary.splitlines()[0])
    verdict = (verdict_match.group("verdict").strip() if verdict_match else "") or "see the summary"
    updated = f"**Review updated** for commit `{args.head[:8]}` ({args.depth}): {verdict}. [Read the review]({url})"
    _with_body_file(updated, "api", "-X", "POST", f"repos/{{owner}}/{{repo}}/issues/{args.pr}/comments", "--silent")
    print(f"posted the summary and {len(inline)} of {len(comments)} inline comment(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    previous = commands.add_parser("previous", help="print the summary comment's id and write the earlier review")
    previous.add_argument("--pr", type=int, required=True, help="pull request number")
    previous.add_argument("--out", type=Path, required=True, help="file for the earlier review's summary")

    summary = commands.add_parser("summary", help="post the review of the session's execution file")
    summary.add_argument("--execution-file", type=Path, required=True, help="the review session's execution file")
    summary.add_argument("--pr", type=int, required=True, help="pull request number")
    summary.add_argument("--head", required=True, help="head SHA the review ran on")
    summary.add_argument("--depth", choices=sorted(INLINE_LIMITS), required=True, help="review depth")
    summary.add_argument("--base", required=True, help="diff base, e.g. origin/main")
    summary.add_argument("--run-url", required=True, help="URL of the workflow run")
    summary.add_argument("--summary-id", default="", help="id of the summary comment to edit; empty posts one")

    args = parser.parse_args(argv)
    if args.command == "previous":
        return run_previous(args.pr, args.out)
    return run_summary(args)


if __name__ == "__main__":
    sys.exit(main())
