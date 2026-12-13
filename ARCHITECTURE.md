# MediRAG Architecture

## Runtime flow

```mermaid
flowchart LR
    U[User] --> S[Streamlit]
    S -->|Bearer API request| F[FastAPI]
    F --> A[Authentication and JWT]
    A --> R[RBAC]
    R --> G[Patient care relationship and grant checks]
    G --> Q[Query parser]
    Q --> D[Structured search]
    Q --> H[Hybrid retrieval]
    D --> C[Authorized context]
    H --> C
    C --> L[No-LLM fallback or configured provider]
    L --> O[Source-attributed response]
    O --> S
    F --> V[Audit log]
```

## Components

- `app/api`: HTTP endpoints
- `app/core`: configuration, database, security dependencies
- `app/models`: SQLAlchemy entities
- `app/schemas`: Pydantic response/request validation
- `app/services`: authorization, documents, embeddings, retrieval, RAG, summaries, audit
- `frontend`: Streamlit API client and role-aware UI
- `migrations`: Alembic history
- `storage`: local uploaded documents and temporary vector index

## Security boundary

The frontend is not trusted. Every protected endpoint validates JWT, role, patient relationship, consent, category, and grant expiration through backend services. Restricted source material is assembled only after authorization.
