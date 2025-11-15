# Automania Jarvis (Backend + Presets)

Rotas:
- GET /health
- POST /builder/start
- POST /builder/ingest
- GET /builder/state
- GET /builder/export
- GET /builder/export/zip
- GET /config/openwebui/presets

Dev local:
  python -m venv .venv && .\.venv\Scripts\activate
  pip install -r requirements.txt
  uvicorn backend.main:app --host 0.0.0.0 --port 8765

Docker:
  docker build -t automania-jarvis:latest .
  docker run -d --name automania-jarvis -p 8765:8765 --env-file .env automania-jarvis:latest

Railway:
  Defina OPENAI_API_KEY, JARVIS_API_KEY, REDIS_URL, PORT=8765
