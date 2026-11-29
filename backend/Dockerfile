# Build from the repository root:  docker build -f backend/Dockerfile -t agentx-api .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY agent.py agent.py
COPY kit kit
COPY outputs/results.json outputs/results.json
COPY backend/app backend/app
RUN useradd -u 1001 -m app && chown -R app /srv
USER 1001
WORKDIR /srv/backend
EXPOSE 8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
