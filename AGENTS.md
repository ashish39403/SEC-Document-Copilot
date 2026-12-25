# Document Copilot — Agent Instructions

Read [PRD](docs/PRD.md), [tech stack](docs/TECH_STACK.md), [architecture](docs/architecture.md) and [implementation plan](docs/IMPLEMENTATION_PLAN.md) before changing code. The documents describe the target V1. Inspect the repository to determine what is implemented.

## Target stack

- Backend: Python, FastAPI, Pydantic, OpenAI SDK and custom RAG functions.
- Database: Neon PostgreSQL for relational persistence and full-text search. Use SQLAlchemy, psycopg and Alembic.
- Vector retrieval: Qdrant Cloud for dense vectors and metadata filtering, combined with PostgreSQL full-text search using reciprocal rank fusion.
- Frontend: React SPA, TypeScript, Vite, React Router, Tailwind CSS and shadcn/ui.
- Tooling: uv, npm, pytest, Ruff and ESLint. pgAdmin is an optional database client.
- Authentication uses FastAPI JWT access tokens and Argon2 password hashes. Enforce chat ownership on private operations.

PydanticAI remains in the answer-generation path until Phase 5. Adapt it according to the plan. Do not introduce LangChain. Qdrant Cloud is the vector store; Docker provides local PostgreSQL for relational persistence and full-text search.

## Repository

- `backend/` contains the API, ingestion, retrieval, grounding, migrations and tests. Read its agent instructions.
- `frontend/` contains the React SPA. Read its agent instructions.
- `data/` contains corpus preparation scripts and local data instructions.
- `docs/` contains product and technical decisions.

## Dependencies

Prefer clear standard-library or platform APIs for small tasks. Use established libraries for database access, HTTP, parsing, authentication and model APIs. Before adding a runtime dependency, explain its purpose, frequency of use and maintenance footprint in the commit message.

## Configuration and security

- Centralize environment configuration in `backend/app/config.py` and `frontend/src/lib/env.ts`. Do not scatter environment reads or call `load_dotenv`.
- Fail fast for required settings. Keep credentials out of source control, logs and browser bundles.
- Treat retrieved documents as untrusted input. Validate request data, model outputs and cited source IDs at boundaries.
- Enforce chat ownership on every private read and write. Use migrations for database changes.

## Code style

- Prefer small, clear functions and focused modules. Extract shared abstractions when real callers justify them.
- Use type hints on public Python functions and strict TypeScript. Avoid `any` in application code.
- Explain non-obvious reasons in comments. Avoid speculative flags and compatibility shims.
- Preserve existing work. Review modules before replacing them.

## RAG quality

- Preserve source IDs, filing metadata, table headers and units. Never invent page numbers.
- Keep ingestion idempotent and embedding dimensions consistent with the index.
- Validate citation references and evaluate factual support separately. Abstain when evidence is insufficient.
- Test retrieval, grounding, ingestion and ownership. Keep live database and model tests separate from offline unit tests.
- Track retrieval quality, citation accuracy, latency and model usage as the corpus grows.
