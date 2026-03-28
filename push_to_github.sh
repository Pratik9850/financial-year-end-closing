#!/bin/bash
# ============================================================
# Push this project to a new GitHub repository
# Usage: ./push_to_github.sh
# Prerequisites: gh CLI installed and authenticated
# ============================================================

set -e

REPO_NAME="financial-year-end-closing"
DESCRIPTION="Financial Year-End Closing System - FastAPI + PostgreSQL"

echo "🚀 Creating GitHub repository: $REPO_NAME"

# Create repo on GitHub (public — change to --private if needed)
gh repo create "$REPO_NAME" \
  --description "$DESCRIPTION" \
  --public \
  --source=. \
  --remote=origin \
  --push

echo ""
echo "✅ Done! Your repo is live at:"
echo "   https://github.com/$(gh api user --jq .login)/$REPO_NAME"
echo ""
echo "   Swagger UI (after local setup): http://localhost:8000/docs"
