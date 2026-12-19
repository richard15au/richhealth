#!/bin/sh
# Project checks for RichHealth. Called from .agents/stack.json so the OmniRoute
# worker (which runs commands without a shell) can use cd/&& style checks.
# Usage: sh .agents/checks.sh <typecheck|lint|test>
set -eu

cd "$(dirname "$0")/.."

case "${1:-}" in
  typecheck)
    (cd frontend && npm run typecheck)
    (cd mobile && npm run typecheck)
    ;;
  lint)
    (cd backend && .venv/bin/ruff check app tests --select E,F,I --ignore E501)
    (cd frontend && npm run lint)
    ;;
  test)
    cd backend && .venv/bin/python -m pytest -q
    ;;
  *)
    echo "usage: sh .agents/checks.sh <typecheck|lint|test>" >&2
    exit 64
    ;;
esac
