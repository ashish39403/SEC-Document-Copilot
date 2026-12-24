# Technology Stack

## Decisions

| Layer | Choice | Reason |
| --- | --- | --- |
| API | Python, FastAPI, Pydantic | Typed request boundaries and a small HTTP service |
| RAG | Custom Python functions | Explicit control over ingestion, retrieval, ranking and validation |
| Models | OpenAI SDK | Embeddings and structured answer generation |
| Database | Local PostgreSQL, later Neon | One relational store for documents and conversations |
| Retrieval | pgvector, PostgreSQL full-text search, RRF | Semantic similarity plus exact-term matching |
| Persistence | SQLAlchemy, Alembic, psycopg | Typed models, versioned schema and PostgreSQL access |
| Web | React, TypeScript, Vite | SPA with a separate API |
| UI | Tailwind CSS, shadcn/ui, React Router | Consistent components and navigation |
| Tooling | uv, pnpm, pytest, Ruff, ESLint | Reproducible dependencies and checks |
| Authentication | FastAPI, PyJWT, Argon2 | Short-lived bearer tokens and password hashing |
| Local database | Docker, pgvector image, pgAdmin | Run and inspect PostgreSQL locally |

## Deployment path

Use the same PostgreSQL schema and migrations locally and on Neon. The local Docker image includes pgvector, and the baseline migration enables the extension. pgAdmin connects to the server as a client.

OpenAI calls require network access and may incur charges even while the database is local. Configure models, dimensions, limits and credentials through backend settings. Keep secrets out of source control and browser bundles.

## Scope decisions

LangChain, PydanticAI and Qdrant are excluded from the target V1. PydanticAI and streaming remain in the inherited answer path until Phase 5. JWT access tokens expire after 30 minutes by default. Add rate limiting, email verification and account recovery before public deployment.

## Existing code

PostgreSQL persistence and FastAPI JWT authentication have replaced the previous hosted auth and database integration. Existing retrieval, grounding and UI code are being adapted incrementally.
