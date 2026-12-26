# GramJob Backend (Standalone FastAPI Service)

This folder is completely separated from the frontend (`../GramJob`) and the AI/ML module (`../gramjob-ai`) so you can run and deploy the backend independently.

## Folder Layout
- `app/main.py` — FastAPI routes (`/api/health`, `/api/auth/*`, `/api/jobs`, `/api/candidates`, `/api/matches/*`, `/api/admin/stats`, `/api/government/portals`, `/api/voice/*`)
- `app/database.py` — SQLite (default) and optional Oracle Database adapter
- `app/auth_utils.py` — PBKDF2-SHA256 password/PIN hashing & HMAC bearer tokens
- `app/schemas_api.py` — Pydantic request/response schemas
- `app/config.py` — Resolves `GRAMJOB_AI_DIR` (`../gramjob-ai` by default) and SQLite path (`data/gramjob_dev.db`)
- `app/oracle_schema.sql` — Optional Oracle DDL kept ready for future migration
- `data/gramjob_dev.db` — Local SQLite database
- `tests/test_backend_api.py` — Backend API integration tests
- `Dockerfile` & `Procfile` — Ready for Docker / Render / Railway / Fly.io deployment

## Run Locally (Zero `PYTHONPATH` Setup)
```powershell
cd gramjob-backend
uvicorn app.main:app --reload --port 8000
```

## Run Tests
```powershell
pytest gramjob-backend/tests/test_backend_api.py -v
```

## Demo Accounts (4-Digit PIN: `1234`)
- Job Seeker: `9876543210`
- Employer: `9876543211`
- Admin / e-Sevai: `9876543212`

## Deploy With Docker (from repo root)
```bash
docker build -f gramjob-backend/Dockerfile -t gramjob-backend .
docker run -p 8000:8000 -e GRAMJOB_CORS_ORIGINS=https://your-frontend.example.com gramjob-backend
```
