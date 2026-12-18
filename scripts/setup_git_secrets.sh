#!/usr/bin/env bash
# Registers the git-secrets patterns of this repository in its local git config (make git-secrets, make prepare).
# A key keyrotator handles is never committed: a private key block, a 1Password share link and an OpenRouter key.
set -euo pipefail

PATTERNS=(
  'BEGIN[[:space:]]([A-Z]+[[:space:]])?PRIVATE[[:space:]]KEY-----'
  'share\.1password\.com/s#'
  'sk-or-v1-[0-9a-f]{16,}'
)

is_registered() {
  git config --get-all secrets.patterns 2>/dev/null | grep -qxF -- "$1"
}

for pattern in "${PATTERNS[@]}"; do
  is_registered "$pattern" || git secrets --add -- "$pattern"
done

echo "git-secrets patterns registered:"
git config --get-all secrets.patterns
