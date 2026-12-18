# RichHealth: Agent Rules

Clinic & patient appointment portal.
- **Frontend:** Next.js (`frontend/`)
- **Backend:** FastAPI + PostgreSQL/pgvector + Google Gemini (`backend/`)
- **Specs/notes:** `vault/` (specs are human-owned)
- Full overview: `README.md`

## Commands (source of truth: `.agents/stack.json`)
- typecheck: `cd frontend && npm run typecheck`
- lint: `cd backend && .venv/bin/ruff check app tests --select E,F,I --ignore E501 && cd ../frontend && npm run lint`
- test: `cd backend && .venv/bin/python -m pytest -q`

Run typecheck, lint and test before calling any change finished. If a command can't run in your environment (e.g. no Docker/venv/npm), say so and list what the user must run.

## Rules
- Never read, print or send `.env`, API keys, credentials, or real user data. Data in this repo is synthetic only.
- `vault/specs/` is human-owned: never edit specs, except ticking checkboxes in a spec's `## Tasks` section.
- Never run destructive data commands (`DROP DATABASE`, migration resets, force-push to `main`).
- Use Conventional Commits on a feature branch. Never push directly to `main`. Current branch: `feat/initial-richhealth`.
- Keep token use low: read only the files you need. The chat endpoint sends the last 10 messages + top-3 RAG chunks, capped at 800 output tokens. Don't change these without asking.

## Workflow notes
- Specs live in `vault/specs/<name>.md`. Implement one spec at a time and record notes in `vault/changelog/` and `vault/architecture/`.
- Small changes (≤2 files, ≤60 lines): do directly. Larger work: plan first, then implement in steps.
- The Antigravity plugin (`.agents/plugins/rich-plugin/`) holds the original orchestrator rules and worker roles (builder/qa/docs). Its skills and `omniroute_worker.py` delegation are Antigravity-specific; in OpenCode just do the work directly and follow the same roles' intent.
