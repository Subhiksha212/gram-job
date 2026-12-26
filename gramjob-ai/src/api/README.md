# Backend Moved

The standalone FastAPI backend now lives in [`gramjob-backend/`](../../../gramjob-backend) so it can be deployed independently from the frontend (`GramJob/`) and the AI/ML module (`gramjob-ai/`).

Run the backend with:

```powershell
cd gramjob-backend
uvicorn app.main:app --reload --port 8000
```
