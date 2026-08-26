# CareGate architecture

CareGate is a five-portal healthcare **coordination** demonstration. It is not an EHR replacement and not an autonomous clinical system.

## Request path

```
Frontend (React + Vite)
        ↓  HTTPS / JSON, Authorization: Bearer <JWT>
FastAPI
        ↓
Authentication / RBAC  (PATIENT, PROVIDER, LAB, INSURER, ADMIN)
        ↓
Domain services  (patients, diagnostics, reports, authorizations, notifications, audit, AI)
        ↓
PostgreSQL  (SQLAlchemy models; Alembic migrations available)
```

## Roles

| Portal (UI) | Backend role | Typical work |
| --- | --- | --- |
| Patient | PATIENT | Orders, reports, notifications, own AI summary |
| Provider / Doctor | PROVIDER | Orders, report review, prior auth, diagnostic/auth AI |
| Lab | LAB | QR session, test workflow, report upload |
| Insurer | INSURER | Authorization queue, evidence review, auth AI |
| Admin | ADMIN | Audit logs, cross-role AI retrieve, platform view |

Frontend labels `DOCTOR` / `DIAGNOSTIC_STAFF` / `PAYER_STAFF` map to PROVIDER / LAB / INSURER.

## AI / RAG path

```
Documents (notes, report text, policy excerpts, uploaded PDF text)
        ↓
Extraction  (UTF-8 / PDF literals; images have no OCR)
        ↓
Chunking
        ↓
Embeddings  (deterministic hash by default; optional OpenAI embeddings)
        ↓
Vector storage  (JSON columns on the existing Postgres database)
        ↓
Semantic retrieval  (cosine similarity; ChunkStore / VectorStore protocol)
        ↓
RAG context construction  (title, type, excerpt, score, document id)
        ↓
AI provider  (mock or OpenAI-compatible; API key never leaves the backend)
        ↓
Source-grounded advisory response  + advisory notice
        ↓
Audit log
```

pgvector is **not** enabled. Tests run on SQLite; introducing a Postgres-only vector type would require a breaking migration. Retrieval APIs are unchanged.

## Safety model

Outputs are advisory. The model must not diagnose, prescribe, or auto-approve/deny coverage. Insufficient retrieved evidence yields an insufficient-evidence response. Fabricated clinical evidence is out of policy; the mock provider only restates retrieved excerpts.

## Configuration

Secrets (`DATABASE_URL`, `JWT_SECRET`, `AI_API_KEY`) are server environment variables. The Vite bundle may contain `VITE_API_BASE_URL` only.
