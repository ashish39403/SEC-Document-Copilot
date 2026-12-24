# Backend

Run commands from `backend/`. See the [root README](../README.md) for local setup.

```powershell
uv sync --frozen --extra ingest
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
uv run pytest -m "not integration"
uv run ruff check .
```

Configuration lives in `app/config.py` and `.env`. Authentication uses
`/auth/register`, `/auth/login` and bearer JWTs for private endpoints.
Open Swagger at `http://localhost:8000/docs`. Register or log in, click
**Authorize**, enter the returned access token, then create a thread with
`POST /chat/threads`. Ask a question with `POST /chat/answer`; it returns a typed
JSON answer and citation list. Load a citation's surrounding filing text with
`GET /chat/citations/{chunk_id}/context`. `/chat/stream` is the streaming route
used by the React client.
The local PostgreSQL integration test is `tests/chat/test_postgres.py`.
Ingestion commands and cost notes are in the root README.
