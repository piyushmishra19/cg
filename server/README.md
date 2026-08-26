# CareGate Python API (FastAPI)

Healthcare coordination backend with PostgreSQL, JWT auth, and role-based access control.

## Setup

```bash
cd server
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy environment variables from the repo root:

```bash
cp ../.env.example ../.env
```

Create the PostgreSQL database (Docker from the repo root):

```bash
docker compose up -d db
```

Or create it yourself:

```sql
CREATE DATABASE caregate;
```

Initialize tables and demo seed data:

```bash
python -m app.db.init_db
```

Or use Alembic migrations:

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
python -m app.db.init_db   # seeds roles + demo data if empty
```

## Run

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

From repo root:

```bash
npm run dev:server
```

API docs: http://localhost:8000/docs

## Demo accounts

| Role | Email | Password |
|------|-------|----------|
| Patient | patient@caregate.demo | demo1234 |
| Provider | doctor@caregate.demo | demo1234 |
| Laboratory | lab@caregate.demo | demo1234 |
| Insurer | insurer@caregate.demo | demo1234 |
| Admin | admin@caregate.demo | demo1234 |

## Tests

```bash
pytest
```

## Legacy Node server

The previous Express/Prisma backend is preserved in `../server-node/`.
