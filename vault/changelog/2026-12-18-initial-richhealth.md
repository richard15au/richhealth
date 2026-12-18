---
title: Initial RichHealth scaffold
date: 2026-12-18
tags: [changelog, richhealth, backend, frontend, ai]
---

# Initial RichHealth scaffold

## What changed

- Created the FastAPI backend in `backend/app`, with REST booking endpoints in `routers/core.py`, a streaming chat endpoint in `routers/chat.py` that delivers responses over SSE, and document endpoints in `routers/documents.py`.
- Added the AI layer under `backend/app/ai`: `client.py` talks to Gemini through `google-genai` and can run against either AI Studio or Vertex, `tools.py` defines the four tools the model may call, `rag.py` retrieves context from Postgres with pgvector, `guardrails.py` detects emergency situations and scrubs PII before content leaves the service, and `documents.py` requests structured output from the model.
- Added the Next.js frontend in `frontend/`, including a `ChatWidget` for conversational chat and a `DocumentExplainer` that walks a user through a document. The interface is based on the `adrianhajdin/healthcare` project.
- Added a `docker-compose` setup that runs Postgres with the pgvector extension, and seeded it with synthetic data so the booking, chat, and document flows can be exercised end to end without real patient data.

## Why

This is the first commit of the RichHealth project, so it establishes the whole shape of the system rather than changing something that already existed: a FastAPI service for bookings, chat, and document explanation, an AI layer with its tools, retrieval, and guardrails, and a Next.js client on top of it. The spec note for this work is not linked below yet; see Follow-ups.

## Files

- `backend/app/routers/core.py`
- `backend/app/routers/chat.py`
- `backend/app/routers/documents.py`
- `backend/app/ai/client.py`
- `backend/app/ai/tools.py`
- `backend/app/ai/rag.py`
- `backend/app/ai/guardrails.py`
- `backend/app/ai/documents.py`
- `frontend/` — `ChatWidget`, `DocumentExplainer`
- `docker-compose.yml`

## Follow-ups

- The frontmatter has no `spec:` link yet, because the spec note for this task was not available when this entry was written. Add the link once the spec file name is known.
