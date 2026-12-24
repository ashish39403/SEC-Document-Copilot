# Document Copilot — Product Requirements

## Purpose

Build an internal financial research assistant that answers questions using a curated collection of SEC filings. Analysts need to find evidence quickly and verify answers against the original filing.

## Users and scope

The primary user is an equity analyst researching public companies. V1 targets a small internal pilot using annual filings for Apple, Microsoft, NVIDIA, Amazon and Alphabet for 2021–2025. Start with one filing for end-to-end verification, then expand to the sample corpus. Quarterly filings can be added after the annual-filing workflow is validated.

## Core journeys

1. An analyst signs in, opens a new conversation and asks a question about a company or reporting period.
2. The system retrieves relevant passages and financial table context, generates an evidence-grounded answer and attaches verifiable source references.
3. The analyst opens a citation to inspect the passage and filing link.
4. The analyst returns to their own conversation history or deletes a conversation.
5. An operator ingests a filing, sees progress and can safely rerun a failed or completed import.

## Functional requirements

- Support company, filing year and section metadata, with filtering when the question or user supplies those constraints.
- Ingest filings with stable source identifiers, deduplicate imports and preserve text, table labels, units and source locations where available.
- Combine vector and PostgreSQL full-text retrieval using reciprocal rank fusion (RRF).
- Generate structured answers using retrieved evidence. Cite factual claims and abstain when evidence is insufficient.
- Show filing references and source passages. Display page numbers only when reliably available.
- Persist conversations, messages and citation links. Enforce ownership on every user-scoped operation.
- Provide a responsive React chat interface with loading, empty and failure states.

## Quality and acceptance

- A curated evaluation set covers single-filing questions, multi-year comparisons, tables, exact terms and unanswerable questions.
- Track retrieval recall at K and ranking quality, answer faithfulness, citation correctness, latency and model usage. Review failures before corpus expansion.
- Reject invalid citation references and unsupported answers; distinguish reference validation from factual support verification.
- Rerunning ingestion must not duplicate records. Failed imports must be diagnosable and safely retryable.
- Protect secrets, validate external input and use authenticated ownership checks before accessing private chats.

## Boundaries

V1 excludes trading recommendations, external news, autonomous trading, billing, multi-tenancy and mobile apps. Broad S&P 500 coverage is outside the pilot. A public launch requires completed authentication and security checks. Authentication provider and hosting platform remain open decisions.
