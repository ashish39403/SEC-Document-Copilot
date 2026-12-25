# Document Copilot — Architecture

## System boundaries

The React SPA owns navigation and presentation. FastAPI owns authorization, retrieval, generation, validation and persistence. Neon PostgreSQL stores document and chunk text, metadata, chats and citation links, and runs full-text search. Qdrant Cloud stores dense vectors and filter payloads. OpenAI receives only the content needed for embedding or generation. Ingestion runs as an operator command independently of chat requests.

```text
SEC filing → Parse → Normalize → Chunk → Embed → Qdrant
                                               ↘ Neon PostgreSQL (text + metadata)
                                                    ↑
React → FastAPI → Authenticate → Retrieve → Generate → Validate
          ↑                                         │
          └──────────── Answer + citations ─────────┘
```

## Ingestion

1. Identify a filing by stable accession number and record its source URL, company, form and fiscal year.
2. Parse text and tables. Preserve section headings, table headers, units and page references when available. Never invent page numbers.
3. Create section-aware chunks with deterministic ordering and useful overlap. Keep table context with rows.
4. Generate embeddings in bounded batches. Retry transient failures with limits and record progress.
5. Store documents and chunks in PostgreSQL, then upsert vectors into Qdrant with stable chunk IDs and filter metadata. Reruns must repair a missing vector index without duplicating relational chunks. A changed parser or embedding model requires an explicit reindex strategy.

## Retrieval

1. Validate the question and apply explicit company, year and form filters where available. Avoid silently guessing restrictive filters.
2. Embed the query with the same model and dimensions used for indexed chunks.
3. Run filtered Qdrant vector similarity and PostgreSQL full-text searches. Index Qdrant payload fields used for company, form and fiscal-year filters; inspect retrieval with representative data.
4. Fuse ranked IDs with RRF, deduplicate and select a bounded evidence set. Include neighboring context or table headers when needed.
5. Record retrieval timing and identifiers for debugging without logging secrets or unnecessary document contents.

## Generation and grounding

Supply numbered source passages to the model as untrusted data. Request a structured answer with references to the supplied IDs and explicit insufficient-evidence behavior. Validate output shape and ensure every cited ID was actually retrieved. Check claim support separately through evaluation and targeted verification; valid IDs alone cannot prove faithfulness. Reject unsupported responses. Verify financial arithmetic and units explicitly where calculations are supported.

## Data model

| Table | Main responsibility |
| --- | --- |
| source_documents | Accession, company, form, year, URL and ingestion version |
| document_chunks | Document ID, ordinal, text, section, optional page, table context and full-text search vector |
| users | Application identity mapped to the selected auth provider |
| chat_threads | Owner, title and timestamps |
| chat_messages | Thread, role, content and timestamps |
| message_citations | Assistant message and source chunk relationships |

Use foreign keys and uniqueness constraints in Neon PostgreSQL. Alembic owns relational schema changes and full-text indexes. Qdrant point IDs match chunk IDs; payloads carry only filter/version metadata and dense vectors. Neon stores no dense embeddings. Ingestion reruns check Qdrant's per-document point count and regenerate vectors only when the index needs repair. Enforce chat ownership in backend queries. Do not expose privileged database or Qdrant credentials to the browser.

## API and UI

Provide health endpoints, thread creation/listing/deletion, message history, question submission and citation context lookup. Return typed JSON with stable source IDs and metadata. Begin with complete responses and visible loading states. Add streaming only with an explicit protocol and failure handling. Authentication must precede private chat access.

## Reliability and operations

Use timeouts, bounded retries for transient external failures, request IDs, structured logs and model usage tracking. Limit input size and concurrency. Keep model credentials server-side. Avoid logging private conversations by default. Use readiness checks for database availability and provide actionable errors without exposing internals. Back up or re-ingest the corpus and verify migrations against a disposable database before deployment.

## Evaluation

Maintain labeled questions with relevant filing/chunk references and expected answer properties. Measure recall at K, MRR, citation correctness, faithfulness, abstention, latency and cost. Include misleading questions, missing evidence, cross-year comparisons and financial tables. Compare changes against the baseline and manually inspect failures.
