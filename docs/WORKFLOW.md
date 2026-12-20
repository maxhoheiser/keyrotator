# Workflow — plan a change, implement it in a worktree

Two loops. **Workflow 1** writes or revises the spec of one change. **Workflow 2** implements it in its own dmux worktree and takes it through PR, review, merge and archive. Rules: [AGENTS.md](../AGENTS.md) "Spec-driven workflow"; the board: the Linear [planning document](https://linear.app/maxhoh/document/planning-scope-milestones-and-board-ac3cdbf36fd8) of the project [keyrotator](https://linear.app/maxhoh/project/keyrotator-f499c545a1b1).

## Setup (once per machine)

```bash
brew install tmux jq git-secrets                   # tmux ≥ 3; jq (optional) puts the gate output on the pane badge
npm i -g @fission-ai/openspec@2.3.0 dmux           # OpenSpec 2.3.0, the version of the skills in .agents/skills/; dmux ≥ 5.11
claude                                             # log in; accept the trust dialog for this repo
gh auth login && gh auth setup-git                 # git reads the private factory-plugins repo through gh's credential
claude plugin marketplace add maxhoheiser/factory-plugins && claude plugin install factory-core@factory   # the critic of the review gate, for every project
make prepare                                       # uv env + pre-commit hooks + git-secrets patterns (main checkout)
```

The critic is installed at user scope on purpose, not in `.claude/settings.json`: a git marketplace named there is registered only after the trust dialog and still needs the install in every clone. `claude plugin list` shows `factory-core@factory` enabled once it worked.

Claude Code shows the trust dialog once per directory, so also once per new dmux worktree. Accept it, otherwise the repo's permission rules and hooks are ignored. Do not set `permissionMode`, `enableAutopilotByDefault` or `enableGoalModeByDefault` in `~/.dmux.global.json`: global values silently override the committed `.dmux.defaults.json`.

Vocabulary: a **change** is `openspec/changes/<id>/` (`proposal.md` why, `specs/<capability>/spec.md` what, `design.md` how, `tasks.md` steps ending in the Scenario coverage table, `review.md` the critic's verdict on them). A **capability** is `openspec/specs/<capability>/spec.md`, the merged truth after archiving. The **board** is the planning document in Linear (AGENTS.md "Linear"), and a step's status is its issue's; a change id carries its board number as a two-digit prefix (`01-check-command`), and its issue is titled `01 · …`.

## Workflow 1 — create or update a spec

Run as the planner. It can write only under `openspec/` and run only `openspec`, `make specs` and read-only git.

```bash
claude --agent planner          # OpenCode: opencode, then /plan <description> (Tab → planner for follow-ups)
```

| Step | Command | Result |
|---|---|---|
| 1. Explore (optional) | `/openspec-explore <topic>` | thinking only, no files: options, trade-offs, questions against AGENTS.md and the documents it names |
| 2a. Create a change | `/openspec-propose <description>` | new `openspec/changes/<id>/` with its five artifacts: proposal, specs, design, tasks (ending in the Scenario coverage table) and `review.md`, the critic's review, written by `factory-core:critic` in a fresh read-only context and ending in `VERDICT: APPROVE` or `VERDICT: REVISE` |
| 2b. Update a change | `/openspec-update-change <id>` + what to change | artifacts revised and kept coherent; a reviewed change gets a new review round |
| 3. Validate | `make specs` | the planner runs it; run it yourself after hand edits. It is `openspec validate --all` of 2.3.0, strict, plus the check that every `review.md` still records the plan it reviewed (`scripts/validate_specs.py`) |
| 4. Read | `openspec show <id>`, `openspec view` | one change; the dashboard |

Hand edits are fine, the files are markdown. Keep the shape: `### Requirement:` with SHALL, `#### Scenario:` with `- **WHEN**` / `- **THEN**`, tasks as `- [ ] 1.1 …` that say how they are verified. Any edit to proposal, specs, design or tasks after the review (a ticked box aside) voids the verdict: `make specs` fails until a new round. An external API fact comes from `docs/VENDOR-FACTS.md` with its source URL; one no source states is listed as an open question, not answered, and the tasks that need it are marked **Blocked**.

Where the spec lands:

- **Implementing it now** → do steps 1–3 inside the feature worktree of Workflow 2 (plain-terminal pane, `claude --agent planner`). Spec and code ship in one PR.
- **Planning ahead** → branch `docs/plan-<id>`, commit `Docs: plan <id>`, PR to `main` whose first line is `Part of MAX-<n>`; add the row to the board and create the issue (label `Spec`, its milestone), both in Linear.

Steering: `openspec/config.yaml` (`context`, `rules`, `operations.*.guidance`) shapes every future artifact for every agent; `openspec/schemas/spec-driven-review/` defines the artifacts themselves and the review gate. After archiving, small corrections go straight into `openspec/specs/<capability>/spec.md`; behaviour changes go through a new change with `## MODIFIED Requirements`.

## Workflow 2 — implement in a dmux worktree, PR, review, merge

Inside tmux, in the main checkout:

```bash
dmux
```

| Step | Action | What happens |
|---|---|---|
| 1. Start | `n` → prompt `/openspec-apply-change <id>` → agent `claude` → branch `<prefix>/<id>` (`feature/01-check-command`) | worktree `.dmux/worktrees/<id>` on its own branch; `worktree_created` runs `uv sync --frozen --group dev`; accept the trust dialog. The implementer starts only on `VERDICT: APPROVE` |
| 2. Spec still open? | `m` → Add Terminal to Worktree → `claude --agent planner` → `/openspec-update-change <id>` | revise before code exists, then a new review round |
| 3. Implement | let the agent work through `tasks.md` | one commit per task (`<Prefix>: <summary>`), boxes ticked; the agent pushes the branch once the gate is green. When it pauses, answer or say "update the artifacts" |
| 4. Gate | `m` → Run Tests | `run_test` hook: `make lint`, `uv run pytest tests/unit -q`, `make specs`; badge green or red. Fix until green |
| 5. Local review (optional) | `m` → Add Terminal to Worktree → `claude --agent reviewer` → "review the diff against openspec/changes/<id>" (OpenCode: `/review <id>`) | runs locally, not the `/review` comment of row 6; Blocking / Should fix / Note; fix with more commits |
| 6. PR | the agent opens a draft PR titled `<Prefix>: …` with the template sections, its first line `Closes MAX-<n>` (`gh pr create --draft --base main --body-file <file>`); or you: `m` → Create GitHub PR, then fill the template | once fully finished, the agent marks it ready (`gh pr ready <n>`), waits for CI to be green, comments `/review` once and moves the Linear issue to In Review (a worktree session names the issue and "set In Review" in its hand-back): PR Agent writes the description, the review on request (`.github/workflows/review.yml`, the skill `.claude/skills/pr-review/`) posts its inline comments and the summary comment |
| 7. Address review | more commits in the same pane, from the review's summary comment; no new `/review` for them, a review costs money. After a major rework: `/review` again (you: `/review-complex` for the deeper read, many times the price) | a second review updates the one summary comment and links it from a new one. Reply in each thread; resolving a thread without a fix dismisses its finding |
| 8. Merge | on GitHub (squash) when the seven required checks (`Build Package`, `Ruff Lint`, `Mypy`, `Unit Tests`, `OpenSpec`, `Pre-commit`, `Dependency Audit`) are green; on a docs-only pull request `Build Package` and `Unit Tests` show skipped, which counts as passing | never "Merge" in dmux, `pre_merge` refuses; `gh pr merge` is denied for agents |
| 9. Archive | main checkout: `git pull`, `claude`, `/openspec-archive-change <id>` | deltas merge into `openspec/specs/`; commit on `chore/archive-<id>`, PR whose first line is `Part of MAX-<n>`; the issue is already Done from the merge |
| 10. Clean up | `m` → Close and remove worktree | pane and worktree gone |

After a merge, CD runs on `main` but holds every release while the repository variable `RELEASES_ENABLED` is not `true`: its log says `Releases are held: the repository variable RELEASES_ENABLED is not true` and nothing is tagged. The owner sets it once, to release `v0.1.0`. From then on `Determine and Build the Release` derives the version with commitizen, proves that a green CI run tested the code of the commit (walking back through docs-only commits) and builds the distributions; `Test and Publish` installs the wheel in a clean environment, checks that it reports the release's version, pushes the tag while the tested commit still heads `main` and creates the GitHub release with the wheel and the sdist. Nothing is published to PyPI.

Parallel work: one pane per change, as long as the board's dependencies allow it. Conflicts appear at PR rebase time, where you want them.

## Do not

- Edit `.agents/skills/openspec*/` (or their links in `.claude/skills/`); `openspec update` replaces them. Custom behaviour lives in `.claude/agents/`, `.claude/hooks/`, `.claude/settings.json`, `.claude/skills/pr-review/`, `.opencode/agents/`, `.opencode/commands/`, `openspec/config.yaml`, `openspec/schemas/`.
- Apply a change whose `review.md` does not end in `VERDICT: APPROVE`, or write a review in the context that wrote the plan.
- Merge from an agent or in dmux; agents commit, push and open the draft PR, humans merge.
- Skip the gate: the badge and CI are the proof, not the agent's summary.
- Put a value file or the ledger into a worktree, or run keyrotator against real value files or stores from one; that is the owner's, from a terminal.
