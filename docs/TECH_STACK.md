# Technology Stack

## Decisions

| Layer | Choice | Reason |
| --- | --- | --- |
| API | Python, FastAPI, Pydantic | Typed request boundaries and a small HTTP service |
| RAG | Custom Python functions | Explicit control over ingestion, retrieval, ranking and validation |
| Models | OpenAI SDK | Embeddings and structured answer generation |
| Relational database | Neon PostgreSQL | Documents, chunks, authentication, conversations, citations and full-text search |
| Vector database | Qdrant Cloud | Dense embeddings and indexed metadata filters |
| Retrieval | Qdrant, PostgreSQL full-text search, RRF | Semantic similarity plus exact-term matching |
| Persistence | SQLAlchemy, Alembic, psycopg | Typed models, versioned schema and PostgreSQL access |
| Web | React, TypeScript, Vite | SPA with a separate API |
| UI | Tailwind CSS, shadcn/ui, React Router | Consistent components and navigation |
| Tooling | uv, npm, pytest, Ruff, ESLint | Reproducible dependencies and checks |
| Authentication | FastAPI, PyJWT, Argon2 | Short-lived bearer tokens and password hashing |
| Local database | Docker, pgvector image, pgAdmin | Run and inspect PostgreSQL locally |

## Deployment path

Use Neon PostgreSQL for the hosted relational database and Qdrant Cloud for vector search. Keep `DATABASE_URL` pooled for API traffic and `DATABASE_URL_UNPOOLED` direct for Alembic. The local PostgreSQL image remains available for development and includes the existing pgvector schema until the Qdrant cutover is verified. pgAdmin connects to local PostgreSQL as a client.

OpenAI calls require network access and may incur charges even while the database is local. Configure models, dimensions, limits and credentials through backend settings. Keep secrets out of source control and browser bundles.

## Scope decisions

LangChain is excluded from the target V1. Qdrant Cloud owns dense vector search; Neon PostgreSQL owns relational data and full-text search. PydanticAI and streaming remain in the inherited answer path until Phase 5. JWT access tokens expire after 30 minutes by default. Add rate limiting, email verification and account recovery before public deployment.

## Existing code

PostgreSQL persistence and FastAPI JWT authentication have replaced the previous hosted auth and database integration. Existing retrieval, grounding and UI code are being adapted incrementally.
