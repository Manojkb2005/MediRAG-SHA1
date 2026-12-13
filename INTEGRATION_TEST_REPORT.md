# Integration Test Report

## Scope

Integration validation covers authentication, patient authorization, record retrieval, RAG, summary fallback, audit logging, document handling, and revoked grants against a clean SQLite database.

## Scenario results

| Scenario | Result |
|---|---|
| Doctor login and authorized patient retrieval | Passed |
| Authorized laboratory RAG retrieval | Passed |
| Unauthorized doctor patient access | Passed |
| Pharmacist medication summary | Passed with prescription-only sources |
| Insurance provider clinical denial | Covered by role/category authorization tests |
| TXT/DOCX document ingestion | Passed |
| Unauthorized document download | Passed |
| No-LLM RAG/search | Passed |
| No-LLM summary fallback | Passed |
| Revoked grant | Passed |
| Expired grant | Passed |
| Prompt-injection context | Passed |

## Complete live doctor smoke test

Against a clean migrated SQLite database seeded by `scripts/seed_data.py`:

- Backend `/health`: `{"status":"ok"}`
- Doctor demo login: successful
- Authorized patient count: 1
- Authorized patient reference: `P1001`
- RAG query: one laboratory source returned
- Provider status: `NO_LLM_CONFIGURED`

## Frontend

The backend and Streamlit frontend health endpoints were previously verified. Phase 6 did not alter frontend authorization behavior.

## Known integration gaps

- PostgreSQL/pgvector integration was not live-tested.
- Ollama inference was not live-tested.
- A cloud provider was not live-tested.
- PDF end-to-end browser upload was not live-tested in this environment.
