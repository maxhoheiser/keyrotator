#!/usr/bin/env bash
# Classify a CI run as docs-only or code (leikom-sdk's script with res-microservices' --no-renames, as in
# post-dualezustellung-sdk). Pinned by tests/unit/test_classify_changes.py.
#
# ci.yml runs this in the `changes` job with EVENT, BASE_REF, BEFORE and AFTER from the github context. The
# script lists the files the pull request or push touches, appends `code=true` or `code=false` to
# $GITHUB_OUTPUT and the reason plus the file list to $GITHUB_STEP_SUMMARY (both fall back to stdout).
# `build` and `unit-tests` skip when code is false.
#
# Deny by default: a path is docs only when is_docs says so; every other path, an empty or failed file list
# and any event but pull_request and push count as code. --no-renames lists a moved file under its old path
# as well, so code moved into docs/ still runs the tests.
set -u

NULL_SHA=0000000000000000000000000000000000000000

list_files() {
  case "${EVENT:-}" in
    pull_request)
      [ -n "${BASE_REF:-}" ] && git diff --name-only --no-renames "origin/${BASE_REF}...HEAD"
      ;;
    push)
      [ -n "${BEFORE:-}" ] && [ "${BEFORE}" != "${NULL_SHA}" ] && [ -n "${AFTER:-}" ] &&
        git diff --name-only --no-renames "${BEFORE}" "${AFTER}"
      ;;
    *)
      return 1
      ;;
  esac
}

# The docs list. A file a unit test or the build reads is code: README.md (the sdist and test_release_docs.py),
# CHANGELOG.md (test_release_docs.py), .pr_agent.toml, every workflow, the Makefile, the planner guard under
# .claude/hooks/, and the three files test_repo_rules.py reads: .claude/settings.json, the dmux hooks under
# .dmux-hooks/ and .github/pull_request_template.md. The first arm keeps them ahead of the .claude/* and .dmux* arms,
# since a case takes the first arm that matches. The generated OpenSpec skills under .agents/ are read by no test. A
# unit test that starts reading a file listed here moves it to code in the same pull request.
is_docs() {
  case "$1" in
    .claude/hooks/* | .claude/settings.json | .dmux-hooks/*) return 1 ;;
    docs/* | openspec/* | .claude/* | .agents/* | .opencode/* | .vscode/* | .dmux*) return 0 ;;
    AGENTS.md | CLAUDE.md | opencode.json) return 0 ;;
    *) return 1 ;;
  esac
}

files=$(list_files)
if [ $? -ne 0 ] || [ -z "${files}" ]; then
  files=""
  code=true
  heading="no file list (dispatch, first push or diff failed): full run"
else
  code=false
  heading="docs-only: Build Package and Unit Tests skipped"
  while IFS= read -r file; do
    if ! is_docs "${file}"; then
      code=true
      heading="code changed: full run"
      break
    fi
  done <<<"${files}"
fi

printf 'code=%s\n' "${code}" >>"${GITHUB_OUTPUT:-/dev/stdout}"
{
  printf '### Changes: %s\n\n' "${heading}"
  if [ -n "${files}" ]; then
    while IFS= read -r file; do printf -- '- `%s`\n' "${file}"; done <<<"${files}"
  fi
} >>"${GITHUB_STEP_SUMMARY:-/dev/stdout}"
