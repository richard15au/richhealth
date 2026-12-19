# RichHealth

Clinic & patient appointment portal. **Frontend:** Next.js (fork of `adrianhajdin/healthcare`, rebranded, Appwrite/Twilio/Sentry removed). **Backend:** FastAPI + PostgreSQL/pgvector + Google Gemini (`google-genai`).

## Quick start ($0)
```bash
docker compose up -d                       # Postgres + pgvector
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # or: uv venv && uv pip install -r requirements.txt
cp .env.example .env                       # add free GEMINI_API_KEY from aistudio.google.com
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed --rag         # synthetic doctors/patients/appointments + embed clinic_docs
.venv/bin/uvicorn app.main:app --reload    # http://localhost:8000/docs
cd ../frontend && cp .env.example .env.local && npm install && npm run dev   # http://localhost:3000
```
Vertex AI: set `USE_VERTEX_AI=true`, `GCP_PROJECT_ID`, `GCP_LOCATION` (no code change).

## Features
| Phase | What | Where |
|---|---|---|
| 1 | Booking + admin via REST | `backend/app/routers/core.py`, `frontend/lib/actions/*` |
| 2 | SSE chat + widget | `routers/chat.py`, `frontend/components/ChatWidget.tsx` |
| 3 | Tools: find_doctors, get_my_appointments, book_appointment, cancel_appointment (patient_id enforced server-side) | `ai/tools.py` |
| 4 | Lab report / prescription → Pydantic structured output | `ai/documents.py`, `/patients/<id>/documents` (sample: `backend/samples/sample-lab-report.pdf`) |
| 5 | pgvector RAG with citations; emergency detector; PII scrubbing | `ai/rag.py`, `ai/guardrails.py`, `backend/clinic_docs/` |

## Mobile app & Google Play Store (`mobile/`)
Expo (React Native + Expo Router) app sharing the same FastAPI backend (`com.richhealth.app`):
```bash
cd mobile && cp .env.example .env && npm install
npx expo start                             # scan QR with Expo Go on Android/iOS
```
Build an Android `.aab` for Google Play Store using [EAS Build](https://expo.dev/eas):
```bash
npm install -g eas-cli && eas login
cd mobile
eas build -p android --profile preview     # installable .apk for phone testing
eas build -p android --profile production  # Play Store .aab (upload to Google Play Console)
```
Before publishing to Google Play:
- Host `backend/` on HTTPS and set `EXPO_PUBLIC_API_URL` in EAS environment variables.
- Complete the **Health Apps declaration** and **Privacy Policy URL** in Google Play Console.
- Keep synthetic data / non-diagnostic disclaimers clear (real patient PHI requires full HIPAA/APP compliance & real auth).

## Notes
- Synthetic data only. `.env` is gitignored. Demo has no auth: the chat trusts the `patient_id` in the URL.
- Admin passkey: `NEXT_PUBLIC_ADMIN_PASSKEY` (demo only). ID-document upload on registration is not stored.
- Token-saving (RichPlugin): `.agents/plugins/rich-plugin`; chat sends the last 10 messages + top-3 RAG chunks, capped at 800 output tokens.
- Tests: `cd backend && .venv/bin/python -m pytest`.

## Credits
Frontend UI based on [adrianhajdin/healthcare](https://github.com/adrianhajdin/healthcare) (CarePulse) by Adrian Hajdin, modified for RichHealth. Check the original repo for its licence terms before redistributing.
