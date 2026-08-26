# CareGate

**Healthcare coordination, finally connected.**

CareGate is a demonstration platform that connects patients, providers, diagnostic labs, and insurers in one coordinated workflow, with **advisory-only** AI grounded in retrieved documents.

This is not a clinical product. It uses synthetic demo data only.

## Architecture

```
React (Vite)  →  FastAPI  →  JWT / RBAC  →  Services  →  PostgreSQL
```

AI path:

```
Documents → extraction → chunking → embeddings → vector retrieval
  → RAG context → LLM provider → source-grounded advisory response → audit log
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the five roles and service layout.

```
caregate/
├── client/          React + Vite + TypeScript + Tailwind
├── server/          Python FastAPI + SQLAlchemy + PostgreSQL
├── shared/          Shared TypeScript types
├── docs/            Architecture and demo guides
└── docker-compose.yml
```

## Technology stack

| Layer | Stack |
| --- | --- |
| Frontend | React 19, Vite, TypeScript, Tailwind |
| Backend | FastAPI, SQLAlchemy 2, Alembic |
| Database | PostgreSQL 16 |
| Auth | JWT (HS256), bcrypt, role-based access |
| AI | Provider abstraction (mock or OpenAI-compatible), JSON cosine RAG |
| Deploy | Docker Compose (db, api, web) |

## Environment variables

Copy `.env.example` to `.env`. Never commit secrets.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Signing secret (required strong value when `ENVIRONMENT=production`) |
| `JWT_ALGORITHM` | Default `HS256` |
| `JWT_EXPIRATION_MINUTES` | Access token lifetime |
| `ENVIRONMENT` | `development` or `production` |
| `DEBUG` | Verbose API errors in development only |
| `CLIENT_URL` | Primary SPA origin |
| `CORS_ORIGINS` | Extra comma-separated origins (no `*`) |
| `AI_PROVIDER` | `mock` (default) or `openai` |
| `AI_API_KEY` | LLM key; backend only; never sent to the React app |
| `AI_MODEL` | Model name for the active provider |
| `AI_API_BASE_URL` | OpenAI-compatible base URL |
| `VITE_API_BASE_URL` | Frontend API origin (client `.env` only) |

If `AI_PROVIDER=openai` but `AI_API_KEY` is empty, CareGate uses the **mock** provider.

Production (`ENVIRONMENT=production`) refuses to start with a missing or weak `JWT_SECRET`.

## Local development setup

Prerequisites: Node.js 20+, Python 3.12+, Docker (for PostgreSQL).

```bash
npm install
cp .env.example .env
```

Optional frontend API override:

```bash
cp client/.env.example client/.env
```

## PostgreSQL setup

```bash
docker compose up -d db
```

Default local URL: `postgresql://postgres:postgres@localhost:5432/caregate`

## Docker setup (full stack)

```bash
docker compose up --build
```

- UI: http://localhost:8080 (nginx proxies `/api` to the API)
- API: http://localhost:8001
- Postgres: localhost:5432

Database-only (existing local Python + Vite workflow):

```bash
docker compose up -d db
```

## Database migrations

Tables can be created with SQLAlchemy `create_all` (used by `python -m app.db.init_db`) or Alembic.

```bash
cd server
python -m app.db.init_db          # create tables + seed if empty (does not wipe data)
alembic upgrade head              # apply versioned migrations on a fresh database
```

`init_db` is additive. It does not drop existing development data. Seed users are created only when the user table is empty.

## Backend startup

```bash
cd server
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
python -m app.db.init_db
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

- API: http://127.0.0.1:8001
- Docs: http://127.0.0.1:8001/docs
- Health: http://127.0.0.1:8001/api/health

From the repo root: `npm run dev:server`

## Frontend startup

```bash
npm run dev:client
```

UI: http://localhost:5173  
`VITE_API_BASE_URL` should point at `http://127.0.0.1:8001` for local Vite (see `client/.env.example`).

## Test commands

```bash
cd server
pytest                            # mock AI; no paid API key required

cd client
npm run build                     # TypeScript + Vite production build
```

Repo root: `npm run test:server` and `npm run build`.

## AI configuration

AI is **advisory only**. It does not diagnose, prescribe, or approve/deny insurance.

- Tests and CI: `AI_PROVIDER=mock`
- Optional production LLM: set `AI_PROVIDER=openai`, `AI_API_KEY`, and `AI_MODEL` on the **server** only
- Embeddings default to a deterministic hash vector (stable for tests)
- Vector index is JSON embeddings in PostgreSQL with in-process cosine similarity (not pgvector)

## Production deployment notes

1. Set `ENVIRONMENT=production`, `DEBUG=false`
2. Set a strong `JWT_SECRET` (≥ 32 characters)
3. Set `DATABASE_URL` to the managed Postgres instance
4. Set `CLIENT_URL` and `CORS_ORIGINS` to the real HTTPS origin(s)
5. Put `AI_API_KEY` only in server secrets; never in Vite `VITE_*` variables
6. Prefer `docker compose up --build` or equivalent container hosting
7. Confirm `/api/health` returns `database: true` before demo

The SPA production image calls `/api` on the same origin; nginx in `client/nginx.conf` proxies to the API container.

## Demo accounts (synthetic only)

Password for all: `demo1234`

| Portal | Email | Backend role |
| --- | --- | --- |
| Patient | patient@caregate.demo | PATIENT |
| Provider | doctor@caregate.demo | PROVIDER |
| Lab | lab@caregate.demo | LAB |
| Insurer | insurer@caregate.demo | INSURER |
| Admin | admin@caregate.demo | ADMIN |

Walkthrough: [docs/DEMO.md](docs/DEMO.md)

## Security notes

- Passwords are bcrypt-hashed
- JWT is required on protected routes; invalid and expired tokens are rejected
- Logout clears the browser token (`localStorage`); it is not placed in URLs
- Production CORS is explicit origins only (no wildcard with credentials)
- Production error responses do not include stack traces or secrets
- Report uploads are size-limited, type-checked, and stored under a sanitized name
- Use synthetic data only; do not load real patient records

## Known limitations

Intentionally not implemented in this phase:

- `GET /api/users`
- `GET /api/visits`
- `GET /api/policies`
- Forgot-password API
- Insurer diagnostic file download
- Real platform uptime metrics
- Global search API
- pgvector / dedicated vector database
- OCR for image-only lab reports
- Autonomous clinical or coverage agents
