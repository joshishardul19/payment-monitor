#!/usr/bin/env bash
# Regenerate the API contract. Run it after changing the API's shapes or URLs.
#   ./scripts/generate-api.sh
# 1. backend code   -> openapi.json
# 2. openapi.json   -> frontend/src/api-schema.ts
# Commit both files. The checks fail if either one is out of date.

# Stop at the first error: step 2 is pointless if step 1 failed.
set -euo pipefail

# Work from the repo root, wherever the script is called from.
cd "$(dirname "$0")/.."

(cd backend && uv run payment-monitor openapi)
(cd frontend && npm run api:types)
