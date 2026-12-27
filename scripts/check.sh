#!/usr/bin/env bash
# Run every check that CI runs, locally. Use it before you push.
#   ./scripts/check.sh
# It runs all checks (it does not stop at the first failure), prints a
# summary, and exits with 1 if any check failed.

set -uo pipefail

# Work from the repo root, wherever the script is called from.
cd "$(dirname "$0")/.."

failed=()

run() {
  local dir="$1"
  shift
  echo
  echo "▶ ($dir) $*"
  if ! (cd "$dir" && "$@"); then
    failed+=("($dir) $*")
  fi
}

# Backend: same steps as the backend job in .github/workflows/ci.yml
run backend uv run ruff check
run backend uv run ruff format --check
run backend uv run pyright
run backend uv run pytest

# Frontend: same steps as the frontend job
run frontend npm run api:check
run frontend npm run lint
run frontend npm run format:check
run frontend npm test
run frontend npm run build

echo
if [ ${#failed[@]} -eq 0 ]; then
  echo "✅ All checks passed."
  exit 0
fi

echo "❌ ${#failed[@]} check(s) failed:"
for check in "${failed[@]}"; do
  echo "   - $check"
done
exit 1
