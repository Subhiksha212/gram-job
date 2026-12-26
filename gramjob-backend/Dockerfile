FROM python:3.11-slim

WORKDIR /srv/gramjob

# Install backend dependencies
COPY gramjob-backend/requirements.txt /srv/gramjob/gramjob-backend/requirements.txt
RUN pip install --no-cache-dir -r /srv/gramjob/gramjob-backend/requirements.txt

# Copy standalone backend and AI module (for matching, taxonomy, models & voice)
COPY gramjob-ai /srv/gramjob/gramjob-ai
COPY gramjob-backend /srv/gramjob/gramjob-backend

WORKDIR /srv/gramjob/gramjob-backend
ENV GRAMJOB_AI_DIR=/srv/gramjob/gramjob-ai
ENV GRAMJOB_DB_BACKEND=sqlite
ENV GRAMJOB_SQLITE_PATH=/srv/gramjob/gramjob-backend/data/gramjob_dev.db
ENV PORT=8000

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
