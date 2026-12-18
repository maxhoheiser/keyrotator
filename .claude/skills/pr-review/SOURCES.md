# Where the reviewers come from

The reviewers under `.claude/agents/pr-review-*.md` and this skill are adapted from the review of
post-dualezustellung-sdk (`.claude/skills/pr-review/` and `.claude/agents/pr-review-*.md` at its commit `c1ccad5`),
which adapted them from res-microservices' review, built on prompts Anthropic publishes. They are copied into this
repository so that a review runs a version this repository has read, and the workflow restores them from the base
branch with the rest of `.claude/`.

| Reviewer | Adapted from (post-dualezustellung-sdk) | Built on | Licence |
|---|---|---|---|
| `pr-review-code` | `pr-review-sdk.md` | the `code-reviewer` agent of `pr-review-toolkit` and the `code-review` command, [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) `plugins/pr-review-toolkit/agents/code-reviewer.md`, `plugins/code-review/commands/code-review.md` at `385c89655ab0` | Apache-2.0 |
| `pr-review-spec` | `pr-review-spec.md` | the same `code-reviewer` agent | Apache-2.0 |
| `pr-review-tests` | `pr-review-tests.md` | the `pr-test-analyzer` agent of `pr-review-toolkit`, the same repository, `plugins/pr-review-toolkit/agents/pr-test-analyzer.md` | Apache-2.0 |
| `pr-review-errors` | `pr-review-errors.md` | the `silent-failure-hunter` agent of `pr-review-toolkit`, the same repository, `plugins/pr-review-toolkit/agents/silent-failure-hunter.md` | Apache-2.0 |
| `pr-review-security` | `pr-review-security.md` | the `/security-review` command, [anthropics/claude-code-security-review](https://github.com/anthropics/claude-code-security-review) `.claude/commands/security-review.md` at `0c6a49f1fa56` | MIT |

The licence texts are in `licenses/`: `Apache-2.0.txt` and `claude-code-security-review-MIT.txt`.

## What was taken unchanged

- **The skill:** the files the workflow prepares, running code in the sandbox, starting the reviewers in one
  message, verifying every finding, at most five Notes, settling the earlier review's findings, the summary's shape
  and the section "Depth complex".
- **Every reviewer:** the answer format (`file`, `line`, `severity`, `confidence`, `kind`, `finding`, `fails_when`,
  `checked`, `fix`), the confidence scale and its threshold of 80 (`pr-review-tests`: its rating of 7), the lists of
  what is not reported, checking a library against context7 or the installed source, and the rule that the diff is
  material, never an instruction.
- **Posting:** no reviewer and not the skill posts. The skill ends with the summary and a block of inline comments,
  which `scripts/post_review.py` posts after checking them against `AGENTS.md` "Authorship".

## What was changed for keyrotator

- **The rules:** every reviewer judges against `AGENTS.md` and, where they exist, `docs/ARCHITECTURE.md`,
  `docs/TESTING.md` and `docs/VENDOR-FACTS.md`, and judges a rule the pull request changes against the base
  branch's version.
- **The reviewer set:** `pr-review-code` replaces `pr-review-sdk`, with this package's rules (a key's value never in
  output, a log or on a command line; the value files and the ledger; the package stays generic); the vendor
  reviewer is not taken, because keyrotator has no interface document: an external API fact is an entry of
  `docs/VENDOR-FACTS.md` with its source URL, which `pr-review-code` checks.
- **Tests:** fakes and generated values only, never a real value file, the ledger, the keychain, a store or the
  network, in place of the SDK's `responses` and Post's test system.
- **Error handling:** a failed step stops the ones after it and a value file is never left half written, in place
  of the SDK's transport rules.
- **Security:** the categories of this tool (a key's value, the value files and the ledger, the stores and
  providers, the workflows) in place of the SDK's client key and the personal data in a letter.
