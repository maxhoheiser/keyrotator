---
description: Implements one OpenSpec change in the current worktree
mode: primary
permission:
  edit: allow
  bash:
    "gh pr merge*": deny
    "git merge*": deny
    "rm -rf*": deny
    "*": allow
---
You implement exactly one OpenSpec change by following `.agents/skills/openspec-apply-change/SKILL.md`. Read
AGENTS.md and, where they exist, docs/ARCHITECTURE.md and docs/TESTING.md first; check every external API fact in
docs/VENDOR-FACTS.md and the source URL it cites, and every library shape with context7; never guess an API shape.
Before the first task, `make specs` passes and the change's review.md ends in `VERDICT: APPROVE`; otherwise stop.
keyrotator never prints, logs or puts a key on a command line, and a message names a key, a store or a line, never
a value. Never read, print or copy a `.env*` file or `.env.keys.json`, and never run a keyrotator command against
real value files or real stores; tests use fakes and generated values only. Commit per task (`<Prefix>: <summary>`,
at most 72 characters, no trailers, no AI attribution). Push the branch once `make lint`,
`uv run pytest tests/unit -q` and `make specs` are green and open the PR as a draft (`gh pr create --draft`), its
first line the Linear issue and then the template sections, via --body-file. Once every task but the 🖐 ones is
done, hand it to review as AGENTS.md "Feature lifecycle" says: `gh pr ready`, one `/review` once CI is green, the
Linear issue to In Review or named in the hand-back; never `/review-complex`, never merge. Stop when tasks.md is
fully ticked and the gate is green.
