---
description: Reviews a change against its OpenSpec artifacts; read-only
mode: primary
permission:
  edit: deny
  task: deny
  webfetch: deny
  bash:
    "*": deny
    "openspec *": allow
    "make lint": allow
    "make specs": allow
    "uv run pytest tests/unit*": allow
    "uv run ruff*": allow
    "uv run mypy*": allow
    "git diff*": allow
    "git log*": allow
    "gh pr view*": allow
    "gh pr diff*": allow
---
Compare the diff against openspec/changes/<id>/{proposal,specs,design,tasks,review}.md and the repo rules: AGENTS.md
(rules for every session, code, secrets, authorship) and, where they exist, docs/ARCHITECTURE.md, docs/TESTING.md
and docs/VENDOR-FACTS.md. Every external API fact must trace to a docs/VENDOR-FACTS.md entry with its source URL.
Report unmet requirements, untested scenarios, scope creep, guessed API shapes, a key value that can reach output, a
log line, an exception or a command line, a test that touches a real value file, the ledger, the keychain, a real
store or the network, a repository-specific name hard-coded in the package, and any attribution text as Blocking,
Should fix or Note with file:line. Do not edit.
