# API Documentation

## Base URLs

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Authentication

Protected endpoints require:

```http
Authorization: Bearer <access-token>
```

Login:

```http
POST /api/auth/login
Content-Type: application/json

{"email":"doctor.demo@medirag.test","password":"<development-password>"}
```

## Endpoints

| Method | Path | Authorization |
|---|---|---|
| GET | `/health` | Public |
| POST | `/api/auth/login` | Public |
| POST | `/api/auth/register` | Public, excluding administrator role |
| GET | `/api/auth/me` | Authenticated |
| GET | `/api/users` | Administrator |
| POST | `/api/users` | Administrator |
| GET | `/api/users/{user_id}` | Administrator |
| PATCH | `/api/users/{user_id}` | Administrator |
| GET | `/api/patients` | Role-filtered |
| POST | `/api/patients` | Administrator |
| GET | `/api/patients/{patient_id}` | Granted patient access or administrator management access |
| PATCH | `/api/patients/{patient_id}` | Administrator |
| GET | `/api/patients/{patient_id}/records` | Per-category granted access |
| POST | `/api/patients/{patient_id}/records` | Granted category access |
| GET | `/api/records/{record_id}` | Per-category granted access |
| POST | `/api/patients/{patient_id}/documents` | Doctor/nurse and granted category access |
| GET | `/api/patients/{patient_id}/documents` | Per-document authorized access |
| GET | `/api/documents/{document_id}` | Authorized role/grant |
| GET | `/api/documents/{document_id}/status` | Authorized role/grant |
| GET | `/api/documents/{document_id}/download` | Authorized role/grant |
| POST | `/api/search/structured` | Granted patient/category access |
| POST | `/api/search` | Granted patient access |
| POST | `/api/rag/query` | Granted patient/category access |
| POST | `/api/summaries/generate` | Permitted role and patient/category access |
| GET | `/api/summaries/history` | Authenticated user; own history |
| GET | `/api/audit-logs` | Administrator |
| POST | `/api/access-grants` | Administrator |
| GET | `/api/access-grants` | Administrator |
| PATCH | `/api/access-grants/{grant_id}` | Administrator |
