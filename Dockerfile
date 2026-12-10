# Bot 3 — Maintenance Triage, Docker, free only.
# Use this only if a host asks for a Docker image. Render does not need it.
# No key in this file. GEMINI_API_KEY comes from the host dashboard only.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
