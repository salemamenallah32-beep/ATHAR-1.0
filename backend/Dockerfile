# ATHAR platform API (FastAPI + SQLModel) with the NAJDA ML/DL model mounted at /ml.
# Build context = repository root:  docker build -f backend/Dockerfile -t athar-backend .
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NAJDA_ML_DIR=/srv/ml
COPY backend/requirements.txt backend-requirements.txt
COPY ml/requirements.txt ml-requirements.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu torch \
 && pip install --no-cache-dir -r backend-requirements.txt -r ml-requirements.txt
COPY ml/ ./ml/
COPY backend/ ./backend/
WORKDIR /srv/backend
EXPOSE 8000
# seeds a fresh synthetic database at start, then serves the API
CMD ["sh", "-c", "python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
