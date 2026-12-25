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

## Observability and evaluation

The API logs retrieval duration, answer-generation duration, grounding
validation duration, and exceptions with tracebacks. Application log messages
do not intentionally include the analyst's question or answer text. Each chat
turn uses one hybrid retrieval pass, one structured answer-generation call, and
citation grounding validation. There is no account-level question-count limit
or agent tool-loop cap.

Langfuse tracing is enabled when both `LANGFUSE_PUBLIC_KEY` and
`LANGFUSE_SECRET_KEY` are set in `backend/.env`. Answer-generation spans are
recorded for trace-based debugging.
Set `LANGFUSE_BASE_URL` for your Cloud region or self-hosted instance. The API
flushes pending traces on shutdown.

Run the labeled retrieval benchmark against the local PostgreSQL corpus:

```powershell
uv run python scripts/evaluate_retrieval.py --k 5
uv run python scripts/evaluate_retrieval.py --k 5 --output reports/retrieval.json
```

The report includes hit rate, precision, recall, NDCG, MRR and per-case latency.
Current manual labels cover Apple 2025 10-K only, so scores are a smoke benchmark,
not a broad-corpus quality claim.

Run one live answer-and-grounding evaluation case when the database and model API
are configured:

```powershell
uv run python scripts/evaluate_rag.py --case apple-2025
uv run python scripts/evaluate_rag.py --case nvidia-2025
uv run python scripts/evaluate_rag.py --case unsupported-company
```

Live evaluation calls the configured chat model and, for cited answers, the
grounding judge. It can incur API charges. The script returns a non-zero exit
code when grounding validation fails, expected abstention differs, or a model
request errors. With Langfuse configured, it records the run and the
`grounding_valid`, `abstention_correct`, and `rag_case_passed` trace scores.
