# Implementation Plan

Adapt the existing repository incrementally. Preserve working code and review each module before replacing it. The target architecture is documented in [architecture.md](architecture.md). Check off work only after verifying it in the target setup.

## Phase 1 — Local foundation

- [x] Inspect Git status and create the `document-copilot-v1` working branch. Existing uncommitted changes remain on the working tree.
- [x] Run PostgreSQL 18 with pgvector in the local `document-copilot-db` Docker container on port 5433.
- [x] Configure the backend database URL and OpenAI settings through one settings module.
- [x] Verify the database connection, vector distance query and both API health endpoints.

The local vector extension is enabled. Schema migrations and application persistence still need the Phase 2 review. The original Windows PostgreSQL instance on port 5432 remains untouched.

## Phase 2 — Database and API foundation

- [x] Review SQLAlchemy models for documents, chunks, users, threads, messages and citations.
- [x] Create PostgreSQL Alembic migrations, including vector and full-text indexes.
- [x] Replace Supabase persistence with SQLAlchemy transactions and implement FastAPI JWT authentication.
- [x] Verify migrations, registration, login and chat ownership on the local Docker database.

JWT access tokens expire after 30 minutes by default. Email verification, password recovery, token revocation and distributed rate limiting remain deployment tasks.

## Phase 3 — Reliable ingestion

- [x] Spot-check extracted financial values against the original filing.
- [x] Implement section-aware chunks with source locations and table context.
- [x] Batch embeddings with bounded retries and atomic per-filing writes.
- [x] Verify an unchanged filing is skipped and protect cited chunks from reindexing.
- [x] Verify live embeddings through the configured OpenAI-compatible provider.
- [x] Test interrupted reindexing and preservation of cited chunks in PostgreSQL.

Apple's 2025 filing produced 609 chunks and 44 tables. The iPhone sales row was checked against the source HTML. Embeddings are now stored only in Qdrant; the PostgreSQL embedding column is removed by the Qdrant-only migration.

## Phase 4 — Hybrid retrieval

- [x] Implement filtered vector and full-text queries with matching embedding dimensions.
- [x] Fuse results with RRF and include necessary surrounding context.
- [x] Inspect query plans and test ranking, filters and empty results.
- [x] Establish labeled retrieval questions and record recall at K and MRR.

Initial evaluation is in `backend/scripts/evaluate_retrieval.py`. Its two manually labeled
questions cover the currently ingested Apple 2025 10-K and returned recall@5 = 1.00,
MRR = 0.67. This is a smoke baseline, not a broad corpus quality claim; expand the labeled
set as more filings are ingested. On the current 609-chunk corpus PostgreSQL chose a
sequential scan for vector search (about 7.5 ms) and used the GIN full-text index (about
0.7 ms), which is expected for a small table.

Qdrant Cloud is the only dense-vector store. The initial PostgreSQL vector baseline above is historical. The Qdrant path, payload filters and Neon-backed hybrid retrieval still need live validation before deployment.

## Phase 5 — Grounded answers

- [ ] Replace the PydanticAI agent with a bounded custom OpenAI SDK workflow.
- [ ] Generate structured answers from retrieved evidence and validate cited IDs.
- [ ] Handle insufficient evidence, unsupported claims and calculation errors.
- [ ] Test prompt injection in source text, invalid citations and model failures.

## Phase 6 — Product APIs and authentication

- [x] Select FastAPI JWT authentication and document the token verification approach.
- [x] Enforce authentication and thread ownership on private endpoints.
- [x] Persist messages and citation links atomically, with clear failure handling.
- [x] Return typed JSON answers and source context through FastAPI.

Swagger can exercise the JSON path at `POST /chat/answer` and load citation detail at
`GET /chat/citations/{chunk_id}/context`. The existing `POST /chat/stream` remains the
React streaming path. Both require a bearer token and an owned thread.

## Phase 7 — React integration

- [x] Adapt existing routes, chat sidebar and source viewer to the FastAPI API.
- [x] Replace Supabase authentication with the FastAPI JWT client and adapt SSE chat streaming.
- [ ] Manually verify responsive layout, loading, errors, keyboard navigation and session handling in the browser.
- [x] Run TypeScript, lint and production build checks.

The Silver Liquid Glass UI is implemented across sign-in, sign-up, conversation list,
chat, composer and citation context. Manual end-to-end browser review is the remaining
check before treating frontend integration as complete.

## Phase 8 — Evaluation and deployment readiness

- [ ] Expand the sample to five companies and annual filings for 2021–2025.
- [ ] Evaluate multi-year tables, citations, unsupported questions and abstention.
- [ ] Track latency, token usage and cost; review failures against the baseline.
- [ ] Verify timeouts, retry limits, rate limits, logs and secret handling.
- [ ] Test migrations and retrieval on Neon, then document deployment and recovery.

## Verification

Run backend unit tests without network access. Mark live database and OpenAI checks as integration tests. Keep a small repeatable smoke test for ingestion, retrieval and a grounded answer. Record unverified checks and their prerequisites.
