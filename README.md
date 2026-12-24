# Document Copilot

A financial filing research assistant with source-grounded answers and a React chat interface.

## Project origin

This V1 is a substantially modified continuation of the [Document Copilot project](https://github.com/daveebbelaar/document-copilot). The current implementation and product direction are maintained by Ashish.

## Setup

Use Python 3.12+, uv, Node.js, npm and Docker. The local database container
`document-copilot-db` runs PostgreSQL with pgvector on port 5433. Start it with
`docker start document-copilot-db` if it is stopped.

Copy `backend/.env.example` to `backend/.env` and fill in the database URL,
OpenAI-compatible API key and base URL, and a random JWT secret of at least 32 characters. Keep secrets
outside Git. Set `frontend/.env` from its example.

```powershell
cd backend
uv sync --frozen --extra ingest
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

In another terminal

```powershell
cd frontend
npm install
npm run dev
```

Check `/health` and `/health/ready` on port 8000. pgAdmin can connect to
`localhost:5433` using the container credentials. The Windows PostgreSQL server
on port 5432 can remain installed.

The PostgreSQL baseline targets fresh databases. Existing databases using the
old Supabase migration history need a separately reviewed migration.

## Ingestion

SEC HTML files and their manifest belong in `data/downloads/`. From `backend/`

```powershell
uv run python -m ingest.load_source_documents --accession 0000320193-25-000079
uv run python -m ingest.chunk_and_embed --accession 0000320193-25-000079 --dry-run
uv run python -m ingest.chunk_and_embed --accession 0000320193-25-000079
```

The last command calls the configured provider and may incur usage charges. Set
`OPENAI_BASE_URL` to its API root, usually ending in `/v1`. Omit `--accession`
when loading metadata for all filings, then use `--all` for ingestion after
reviewing cost. Unchanged filings are skipped. `--force` reindexes only when
no chat citations reference the existing chunks.

## Verification

```powershell
uv run pytest -m "not integration"
uv run pytest tests/chat/test_postgres.py -m integration
uv run ruff check .
```

The PostgreSQL integration test uses a rolled-back transaction against the
local Docker database. Frontend checks use `npm run lint` and `npm run build`.

## Documents

- [Product requirements](docs/PRD.md)
- [Technology stack](docs/TECH_STACK.md)
- [Architecture](docs/architecture.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
