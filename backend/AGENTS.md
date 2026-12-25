# Backend Agent Instructions

Read the root [AGENTS.md](../AGENTS.md) and target architecture first. Persistence uses PostgreSQL and authentication uses FastAPI JWT. PydanticAI remains in the answer-generation path until Phase 5.

## Stack and boundaries

- Use FastAPI, Pydantic, SQLAlchemy, psycopg, Alembic and the OpenAI SDK.
- Keep RAG orchestration in focused Python modules. Use Qdrant for dense vector search and PostgreSQL full-text search with RRF.
- Centralize configuration in `app/config.py`. Do not use `load_dotenv` or scattered environment reads.
- Use async routes and avoid blocking network or database work on the event loop. Keep ingestion separate from request handling.
- Validate external inputs and model outputs. Check ownership before accessing private chats.

## Database and tests

- Manage schema changes through reviewed Alembic migrations. Include PostgreSQL extensions and indexes explicitly.
- Test ingestion idempotency, retrieval, grounding and ownership with offline unit tests where possible.
- Mark live database and OpenAI tests as integration tests. Run `uv run pytest -m "not integration"` and `uv run ruff check .` from `backend/`.
- Preserve source locations and table units. A valid citation ID alone does not establish factual support.
