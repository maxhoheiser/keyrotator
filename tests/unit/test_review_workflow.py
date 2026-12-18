"""The contract of the review on request (``.github/workflows/review.yml``): who starts a review, which run may
cancel one, where the reviewer and the poster come from, which step holds the model key, what the session may do,
and the texts the workflow posts itself; and of PR Agent (``.github/workflows/pr_agent.yml``, ``.pr_agent.toml``),
which only describes on its own and leaves ``/review`` to the review.

The workflows are read with PyYAML, which reads the key ``on`` as ``True`` (YAML 1.1), and ``.pr_agent.toml`` with
``tomllib``. Nothing else is read and no process starts. Job names of ``ci.yml``, hook stages and action pins are
not pinned here.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"
REVIEW = WORKFLOWS / "review.yml"
PR_AGENT = WORKFLOWS / "pr_agent.yml"
PR_AGENT_CONFIG = REPO / ".pr_agent.toml"

ADMISSION = (
    "github.event_name == 'issue_comment'",
    "github.event.issue.pull_request",
    "github.event.comment.user.type != 'Bot'",
    "startsWith(github.event.comment.body, '/review')",
    """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association)""",
)
_SECRETS = re.compile(r"\bsecrets\b")
GROUP_TAIL = "&& format('pr-review-{0}', github.event.issue.number) || format('pr-review-run-{0}', github.run_id) }}"
TERMS = ("opencode", "openrouter", "claude", "anthropic", "glm", "fable", "kimi", "🤖")
PLACEHOLDER_TOKEN = "held-by-the-proxy"
SANDBOX_SETTINGS = {
    "skillOverrides": {"code-review": "off", "security-review": "off"},
    "sandbox": {
        "enabled": True,
        "failIfUnavailable": True,
        "allowUnsandboxedCommands": False,
        "network": {"allowedDomains": [], "strictAllowlist": True},
        "credentials": {
            "envVars": [{"name": "GITHUB_TOKEN", "mode": "deny"}, {"name": "GH_TOKEN", "mode": "deny"}],
        },
    },
}
ALLOWED_TOOLS = {
    "Bash",
    "Read",
    "Grep",
    "Glob",
    "mcp__github_ci__get_ci_status",
    "mcp__context7__resolve-library-id",
    "mcp__context7__query-docs",
}
DISALLOWED_TOOLS = {
    "Edit",
    "Write",
    "NotebookEdit",
    "WebFetch",
    "WebSearch",
    "mcp__github_inline_comment__create_inline_comment",
}
CHECKOUT = "Checkout the pull request's head"
RESTORE = "Restore the reviewer from the base branch"
COLLECT = "Collect the diff"
INSTALL = "Install the project"
PROXY = "Start the proxy that holds the OpenRouter key"
SESSION = "Review the pull request"
POST = "Post the review"
FAILED = "Say that the review failed"


def _load(path: Path) -> dict[Any, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _flat(text: str) -> str:
    return " ".join(text.split())


def _heredoc(script: str) -> list[str]:
    """The lines of the first ``<<'EOF'`` document in a ``run:`` script."""
    lines = script.splitlines()
    start = next(i for i, line in enumerate(lines) if "<<'EOF'" in line)
    end = lines.index("EOF", start)
    return lines[start + 1 : end]


@pytest.fixture(scope="module")
def workflow() -> dict[Any, Any]:
    return _load(REVIEW)


@pytest.fixture(scope="module")
def job(workflow: dict[Any, Any]) -> dict[str, Any]:
    review: dict[str, Any] = workflow["jobs"]["review"]
    return review


def _names(job: dict[str, Any]) -> list[str]:
    return [step["name"] for step in job["steps"]]


def _step(job: dict[str, Any], name: str) -> dict[str, Any]:
    (step,) = [step for step in job["steps"] if step["name"] == name]
    return dict(step)


def test_a_review_starts_on_a_comment_and_the_placeholder_on_opened(workflow: dict[Any, Any]) -> None:
    assert workflow[True] == {"issue_comment": {"types": ["created"]}, "pull_request": {"types": ["opened"]}}
    assert workflow["name"] == "Review"
    assert set(workflow["jobs"]) == {"placeholder", "review"}


def test_a_run_that_starts_no_review_gets_a_group_of_its_own(workflow: dict[Any, Any]) -> None:
    group = _flat(workflow["concurrency"]["group"])
    assert group == "${{ (" + " && ".join(ADMISSION) + ") " + GROUP_TAIL, f"concurrency group: {group}"
    assert workflow["concurrency"]["cancel-in-progress"] is True


def test_the_review_job_admits_exactly_a_members_review_comment(job: dict[str, Any]) -> None:
    assert _flat(job["if"]) == " && ".join(ADMISSION), f"the review job's if: {job['if']}"


def test_permissions(workflow: dict[Any, Any], job: dict[str, Any]) -> None:
    assert workflow["permissions"] == {"contents": "read"}
    assert workflow["jobs"]["placeholder"]["permissions"] == {"pull-requests": "write"}
    assert job["permissions"] == {"contents": "read", "pull-requests": "write", "actions": "read"}


def test_the_placeholder_reads_nothing_and_posts_the_marker(workflow: dict[Any, Any]) -> None:
    placeholder = workflow["jobs"]["placeholder"]
    assert _flat(placeholder["if"]) == (
        "github.event_name == 'pull_request' && github.event.pull_request.user.login != 'dependabot[bot]'"
    )
    (step,) = placeholder["steps"]
    assert "uses" not in step
    text = _heredoc(step["run"])
    assert text[:3] == ["<!-- pr-review -->", "<!-- pr-review:placeholder -->", "## Review: not requested yet"]
    body = "\n".join(text)
    assert "`/review`" in body and "replaces this text" in body
    assert not any(term in body.lower() for term in TERMS)


def test_the_reviewer_is_restored_from_the_base_branch_before_the_tree_is_read(job: dict[str, Any]) -> None:
    names = _names(job)
    assert names.index(CHECKOUT) < names.index(RESTORE) < names.index(COLLECT) < names.index(SESSION), (
        f"{RESTORE!r} must follow the checkout and come before everything that reads the tree: {names}"
    )
    script = [line.strip() for line in _step(job, RESTORE)["run"].splitlines()]
    assert script == [
        'git restore --source "origin/${BASE_REF}" --staged --worktree --no-overlay -- .claude CLAUDE.md AGENTS.md',
        'git diff -z --name-only --no-renames "origin/${BASE_REF}" HEAD -- \\',
        "':(glob)**/CLAUDE.md' ':(glob)**/CLAUDE.local.md' ':(glob)**/.claude/**' |",
        "while IFS= read -r -d '' path; do",
        'if git cat-file -e "origin/${BASE_REF}:${path}" 2> /dev/null; then',
        'git restore --source "origin/${BASE_REF}" --staged --worktree -- "${path}"',
        "else",
        'git rm -q -f --ignore-unmatch -- "${path}"',
        "fi",
        "done",
        "rm -f .mcp.json",
        'git show "origin/${BASE_REF}:scripts/post_review.py" > "${RUNNER_TEMP}/post_review.py"',
    ]
    assert _step(job, RESTORE)["env"] == {"BASE_REF": "${{ steps.pr.outputs.base_ref }}"}


@pytest.mark.parametrize("name", [COLLECT, POST])
def test_the_posting_steps_run_the_base_branch_copy(job: dict[str, Any], name: str) -> None:
    script = _step(job, name)["run"]
    assert 'python3 "${RUNNER_TEMP}/post_review.py"' in script
    assert "scripts/post_review.py" not in script


def test_no_step_runs_the_heads_poster(job: dict[str, Any]) -> None:
    for step in job["steps"]:
        if step["name"] != RESTORE:
            assert "scripts/post_review.py" not in str(step.get("run", "")), step["name"]


def test_the_key_is_in_one_step_after_the_install(job: dict[str, Any]) -> None:
    names = _names(job)
    holders = [step["name"] for step in job["steps"] if _SECRETS.search(json.dumps(step))]
    assert holders == [PROXY], f"steps that reference a secret: {holders}"
    assert _step(job, PROXY)["env"] == {"OPENROUTER_KEY": "${{ secrets.OPENROUTER_KEY }}"}
    for before in (CHECKOUT, RESTORE, COLLECT, INSTALL):
        assert names.index(before) < names.index(PROXY), f"{PROXY!r} must come after {before!r}"
    assert names.index(PROXY) < names.index(SESSION)


def test_the_workflow_references_no_other_secret() -> None:
    text = REVIEW.read_text(encoding="utf-8")
    assert len(_SECRETS.findall(text)) == text.count("secrets.OPENROUTER_KEY") == 1


def test_the_session_knows_only_the_placeholder(job: dict[str, Any]) -> None:
    session = _step(job, SESSION)
    assert not _SECRETS.search(json.dumps(session)), f"{SESSION!r} references a secret"
    assert session["env"]["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:8787/api"
    assert session["env"]["ANTHROPIC_AUTH_TOKEN"] == PLACEHOLDER_TOKEN
    assert session["with"]["anthropic_api_key"] == PLACEHOLDER_TOKEN
    assert session["with"]["github_token"] == "${{ github.token }}"
    assert session["with"]["classify_inline_comments"] == "false"


def test_the_session_runs_in_the_sandbox(job: dict[str, Any]) -> None:
    assert json.loads(_step(job, SESSION)["with"]["settings"]) == SANDBOX_SETTINGS
    script = _step(job, "Install the sandbox")["run"]
    assert "sudo apt-get install -y --no-install-recommends bubblewrap socat" in script
    assert script.splitlines()[-1] == "bwrap --ro-bind / / --unshare-net --unshare-pid --proc /proc true"
    names = _names(job)
    assert names.index("Install the sandbox") < names.index(SESSION)


def _tool_list(claude_args: str, flag: str) -> set[str]:
    (line,) = [line for line in claude_args.splitlines() if line.startswith(flag + " ")]
    return set(line.removeprefix(flag + " ").strip('"').split(","))


def test_the_session_has_no_tool_that_writes(job: dict[str, Any]) -> None:
    claude_args = _step(job, SESSION)["with"]["claude_args"]
    assert _tool_list(claude_args, "--allowedTools") == ALLOWED_TOOLS
    assert _tool_list(claude_args, "--disallowedTools") == DISALLOWED_TOOLS


def test_every_step_after_the_resolve_skips_a_fork(job: dict[str, Any]) -> None:
    names = _names(job)
    assert names[:2] == ["Acknowledge the comment", "Resolve the pull request"]
    assert 'echo "A pull request from a fork is not reviewed."' in _step(job, "Resolve the pull request")["run"]
    for step in job["steps"][2:]:
        if step["name"] == FAILED:
            assert step["if"] == "failure()"
        else:
            assert "steps.pr.outputs.fork == 'false'" in step["if"], step["name"]


def test_the_review_depths(job: dict[str, Any]) -> None:
    env = job["env"]
    complex_ = "${{ startsWith(github.event.comment.body, '/review-complex') && "
    assert env["REVIEW_DEPTH"] == complex_ + "'complex' || 'simple' }}"
    assert env["REVIEW_MODEL"] == complex_ + "'anthropic/claude-fable-5.2' || 'z-ai/glm-5.3' }}"
    assert env["REVIEW_MAX_TURNS"] == complex_ + "'250' || '120' }}"
    session_env = _step(job, SESSION)["env"]
    for name in (
        "ANTHROPIC_DEFAULT_HAIKU_MODEL",
        "ANTHROPIC_DEFAULT_SONNET_MODEL",
        "ANTHROPIC_DEFAULT_OPUS_MODEL",
        "ANTHROPIC_DEFAULT_FABLE_MODEL",
        "CLAUDE_CODE_SUBAGENT_MODEL",
    ):
        assert session_env[name] == "${{ env.REVIEW_MODEL }}", name
    assert session_env["CLAUDE_CODE_SUBAGENT_MODEL_FORCE"] == "1"
    assert session_env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] == "1"
    assert session_env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "32000"
    assert (job["runs-on"], job["timeout-minutes"]) == ("ubuntu-24.04", 30)


def test_the_comment_gets_eyes_and_then_rocket(job: dict[str, Any]) -> None:
    assert "-f content=eyes" in _step(job, "Acknowledge the comment")["run"]
    assert "-f content=rocket" in _step(job, "Mark the comment as done")["run"]
    names = _names(job)
    assert names.index(POST) < names.index("Mark the comment as done") < names.index(FAILED)


def test_the_failure_comment_names_the_retry_and_no_tool(job: dict[str, Any]) -> None:
    script = _step(job, FAILED)["run"]
    assert "⚠️ The review failed: [run](" in script and "to try again." in script and "/review" in script
    assert not any(term in script.lower() for term in TERMS)


@pytest.fixture(scope="module")
def pr_agent() -> dict[str, Any]:
    job: dict[str, Any] = _load(PR_AGENT)["jobs"]["pr_agent"]
    return job


@pytest.fixture(scope="module")
def pr_agent_config() -> dict[str, Any]:
    return tomllib.loads(PR_AGENT_CONFIG.read_text(encoding="utf-8"))


def test_pr_agent_starts_when_a_pull_request_opens_or_gets_ready() -> None:
    assert _load(PR_AGENT)[True]["pull_request"] == {"types": ["opened", "ready_for_review"]}


def test_pr_agent_skips_bots_drafts_outsiders_and_review_comments(pr_agent: dict[str, Any]) -> None:
    assert _flat(pr_agent["if"]) == (
        "github.event.sender.type != 'Bot' && ( ( github.event_name == 'pull_request' && "
        "github.event.pull_request.draft == false ) || ( (github.event_name == 'issue_comment' || "
        "github.event_name == 'pull_request_review_comment') && "
        """contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.comment.author_association) && """
        "!startsWith(github.event.comment.body, '/review') ) )"
    ), f"pr_agent's if: {pr_agent['if']}"


def test_pr_agent_only_describes_on_its_own(pr_agent: dict[str, Any]) -> None:
    assert pr_agent["permissions"] == {"contents": "read", "issues": "write", "pull-requests": "write"}
    (step,) = pr_agent["steps"]
    env = step["env"]
    assert env["github_action_config.auto_describe"] == "true"
    assert env["github_action_config.auto_review"] == "false"
    assert env["github_action_config.auto_improve"] == "false"
    assert json.loads(env["github_action_config.pr_actions"]) == ["opened", "ready_for_review"]


def test_the_two_jobs_that_read_the_key_name_its_environment(
    workflow: dict[Any, Any], job: dict[str, Any], pr_agent: dict[str, Any]
) -> None:
    assert job["environment"] == pr_agent["environment"] == "pr-review"
    assert "environment" not in workflow["jobs"]["placeholder"], "the placeholder reads no secret"


def test_pr_agent_has_no_reviewer_table(pr_agent_config: dict[str, Any]) -> None:
    assert "pr_reviewer" not in pr_agent_config


@pytest.mark.parametrize(
    "rule",
    [
        "Never write a Closes or Part of line: it is the first line of the author's description and stays there.",
        "The whole title stays within 72 characters.",
        "Never put an sp-<n> tag or a MAX-<n> key into the title",
        "## Milestone & Change",
    ],
)
def test_pr_description_leaves_the_linear_line_to_the_author(pr_agent_config: dict[str, Any], rule: str) -> None:
    description = pr_agent_config["pr_description"]
    assert description["add_original_user_description"] is True, "pr_description must keep the author's text"
    assert rule in description["extra_instructions"], f"pr_description.extra_instructions lack {rule!r}"
