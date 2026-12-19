---
title: Expo mobile app for Rich Health
date: 2026-12-19
tags: [changelog, mobile]
---

## What changed

- Added an Expo React Native app in `mobile/`, configured as `com.richhealth.app` in `app.json`.
- Added `eas.json` with two build profiles: `preview`, which builds an APK, and `production`, which builds an AAB for the Google Play Store.
- Added `lib/api.ts`, which uses XHR so that Server-Sent Events streaming works on React Native.
- Added `lib/session.tsx`, which keeps the session in AsyncStorage.
- Built four tabs: `index.tsx` for Appointments, `book.tsx` for booking, `assistant.tsx` for the AI chat, and `documents.tsx` for explaining PDFs and photos.
- Wired the mobile typecheck into `.agents/checks.sh` and documented the mobile and Play Store steps in `README.md`.

## Why

The project now ships a mobile client alongside the web app, so the Appointments, booking, AI chat, and document-explainer flows are reachable from a phone. `eas.json` records how each Play Store and preview build is produced, and the release steps in `README.md` keep that path written down next to the code.

## Files

- `mobile/app.json`
- `mobile/eas.json`
- `mobile/lib/api.ts`
- `mobile/lib/session.tsx`
- `index.tsx` (Appointments tab screen)
- `book.tsx` (Book tab screen)
- `assistant.tsx` (AI chat tab screen)
- `documents.tsx` (document explainer tab screen)
- `.agents/checks.sh`
- `README.md`

## Follow-ups

- No `spec` frontmatter link yet; add it once the matching spec note is known.
