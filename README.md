# SEC Document Copilot

A source-grounded research assistant for exploring SEC filings. Ask a question in a responsive chat interface, review the retrieved filing evidence, and open citations to inspect their source passages.

> **V1 status** — A local development and internship project. It is not a hosted public service and has not completed the security work required for a public launch.

## What it does

- Stores filing text, metadata, conversations and citations in PostgreSQL; stores dense embeddings in Qdrant Cloud.
- Combines Qdrant vector search and PostgreSQL full-text search, then fuses results with reciprocal rank fusion (RRF).
- Streams answer progress and responses from a FastAPI backend to a React client.
- Grounds answers in retrieved filing evidence, validates citations, and abstains when the corpus does not support an answer.
- Stores private chat threads and messages, with JWT authentication and ownership checks.
- Supports repeatable filing ingestion by SEC accession number, with dry-run and reindex controls.

The sample ingestion script is configured for annual 10-K filings for Apple, Microsoft, NVIDIA, Amazon, and Alphabet. Filing data is downloaded locally and is excluded from Git.

The current demo index contains 14 annual filings: Apple and Microsoft FY2021–FY2025, plus NVIDIA FY2022–FY2025. The interface's suggested questions match this indexed coverage.

## Architecture

```mermaid
flowchart LR
    SEC[SEC EDGAR filings] --> INGEST[Parse, normalize, chunk, embed]
    INGEST --> DB[(Neon PostgreSQL)]
    INGEST --> QDRANT[(Qdrant Cloud)]
    WEB[React + TypeScript] --> API[FastAPI]
    API --> AUTH[JWT authentication]
    API --> RETRIEVE[Vector + full-text retrieval]
    RETRIEVE --> DB
    RETRIEVE --> QDRANT
    RETRIEVE --> LLM[OpenAI-compatible model API]
    LLM --> GROUND[Validate answer and citations]
    GROUND --> DB
    GROUND --> WEB
```

### Stack

| Area | Technology |
| --- | --- |
| Web application | React, TypeScript, Vite, Tailwind CSS, shadcn/ui components |
| API | Python 3.12+, FastAPI, Pydantic |
| Answer generation | PydanticAI with an OpenAI-compatible model provider |
| Embeddings | OpenAI-compatible embeddings API |
| Relational database and keyword search | Neon PostgreSQL, PostgreSQL full-text search |
| Vector database | Qdrant Cloud |
| Persistence and migrations | SQLAlchemy, psycopg, Alembic |
| Authentication | JWT access tokens and Argon2 password hashing |
| Development tools | uv, npm, pytest, Ruff, ESLint, Docker |

## Quick start

### Prerequisites

- Windows, macOS, or Linux
- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- Node.js and npm
- Docker Desktop or Docker Engine
- An API key and compatible base URL for embeddings and answer generation

### 1. Start local PostgreSQL

Create the local database container once:

```powershell
docker run --name document-copilot-db `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=replace-with-a-local-password `
  -e POSTGRES_DB=document_copilot `
  -p 127.0.0.1:5433:5432 `
  -d pgvector/pgvector:pg18
```

If the container already exists, start it with `docker start document-copilot-db`. pgAdmin can connect to `127.0.0.1:5433`.

### 2. Configure the backend

From the repository root, create local environment files:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

For local development, set `DATABASE_URL` to the Docker PostgreSQL URL. For Neon, use the pooled URL as `DATABASE_URL` and the direct URL as `DATABASE_URL_UNPOOLED`. Set `QDRANT_URL` and `QDRANT_API_KEY` from your Qdrant Cloud cluster, plus the OpenAI-compatible API key and base URL. Keep all credentials in `backend/.env`; never put them in the frontend env file. Neon stores filing/chunk text and relational metadata; dense embeddings and vector search live in Qdrant.

Generate a JWT secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the result into `JWT_SECRET`. It must be at least 32 characters. The frontend example points to `http://localhost:8000` and is suitable for local development.

### 3. Install backend dependencies and migrate the database

```powershell
cd backend
uv sync --frozen --extra ingest
uv run alembic upgrade head
```

### 4. Start the API

In a backend terminal:

```powershell
cd backend
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is available at `http://localhost:8000`. Interactive API docs are at [`http://localhost:8000/docs`](http://localhost:8000/docs). `/health/ready` checks PostgreSQL and the configured Qdrant collection; ingestion creates the collection when it does not exist.

### 5. Start the web application

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open [`http://localhost:5173`](http://localhost:5173), create an account, and start a conversation. `npm run build` creates the production assets in `frontend/dist`.

## SEC filing ingestion

Raw filings and generated manifests live in `data/downloads/`, which is gitignored. The downloader script currently uses a placeholder SEC User-Agent and clears its download folder by default. Before running it, set a valid contact email in `data/download.py` and review `CLEAR_OUTPUT_DIR` so existing downloads are not removed unexpectedly. From the repository root, download the configured sample corpus with:

```powershell
uv run data/download.py
```

After downloading filings, inspect `data/downloads/manifest.json` and choose an accession number. Run ingestion commands from `backend/`:

```powershell
uv run python -m ingest.load_source_documents --accession 0000320193-25-000079
uv run python -m ingest.chunk_and_embed --accession 0000320193-25-000079 --dry-run
uv run python -m ingest.chunk_and_embed --accession 0000320193-25-000079
```

Replace the example accession with one present in your manifest. To load all document metadata, omit `--accession` from `load_source_documents`. To index every eligible filing, use `--all` with `chunk_and_embed` after reviewing expected model usage. Embedding and generation requests may incur provider charges. Unchanged filings are skipped. `--force` reindexes a filing when it is safe to replace its existing chunks.

## API overview

Private endpoints require the bearer token returned by registration or login.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/auth/register` | Create an account and return an access token |
| `POST` | `/auth/login` | Sign in and return an access token |
| `GET` | `/auth/me` | Get the authenticated account |
| `GET`, `POST` | `/chat/threads` | List or create conversations |
| `GET` | `/chat/threads/{thread_id}/messages` | Load conversation history |
| `POST` | `/chat/stream` | Stream progress and answer events |
| `POST` | `/chat/answer` | Return a non-streaming answer |
| `GET` | `/chat/citations/{chunk_id}/context` | Load the cited filing passage and context |
| `DELETE` | `/chat/threads/{thread_id}` | Delete an owned conversation |

Use Swagger at `/docs` to inspect request and response schemas.

## Development checks

Run backend commands from `backend/`:

```powershell
uv run pytest -m "not integration"
uv run pytest tests/chat/test_postgres.py -m integration
uv run ruff check .
```

Run frontend checks from `frontend/`:

```powershell
npm run lint
npm run build
```

The PostgreSQL integration tests require the local database. Model-backed requests require valid provider credentials and may incur usage charges.

## Scope and security notes

- The V1 corpus is a small, curated set of annual filings. It is not comprehensive SEC coverage.
- Answers are research aids, not investment advice. Verify important figures against the linked filing.
- There is no rate limiting, email verification, account recovery, or production deployment configuration yet.
- Keep `.env` files, API credentials, downloaded filings, and user data out of Git. Never place model or database credentials in the frontend environment.
- Existing databases from earlier Supabase migrations may need a reviewed migration path. The current baseline is intended for a fresh local database.

## Repository layout

```text
backend/   FastAPI API, authentication, RAG, ingestion, migrations, tests
frontend/  React and TypeScript application
data/      SEC download and conversion scripts; downloaded data is ignored
docs/      Product requirements, architecture, stack, and implementation plan
```

## Project origin

This V1 is a substantially modified continuation of the [Document Copilot project](https://github.com/daveebbelaar/document-copilot). The current implementation and product direction are maintained by Ashish.

## Project documents

- [Product requirements](docs/PRD.md)
- [Technology stack](docs/TECH_STACK.md)
- [Architecture](docs/architecture.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
