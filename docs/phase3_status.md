# Phase 3 status

## Implemented

- Deterministic query parsing for patient references, categories, date ranges, and request type
- Structured record search
- Natural-language and RAG search endpoints
- Authorized structured record retrieval
- Hybrid record ranking using keyword, metadata, and recency signals
- Local embedding and JSON vector retrieval for document chunks
- Keyword scoring for document chunks
- Authorized context construction
- Source records with title, category, date, excerpt, page, and section
- RAG audit logging
- Explicit no-LLM retrieval fallback

## Authorization boundary

Retrieval checks the authenticated role, active care relationship, granted consent, expiration, and permitted category before adding any record or chunk to results or context. Ambiguous missing-patient requests are rejected rather than guessed.

## Current limitations

- Semantic ranking uses the temporary local hash embedding fallback unless sentence-transformers is available.
- Pgvector/PostgreSQL full-text search is not claimed.
- The RAG endpoint does not send context to an LLM until Phase 4.
