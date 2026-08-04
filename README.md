# URL Shortener API

A production-oriented URL shortener backend built with FastAPI, SQLAlchemy 2.0, and MySQL. Built as a learning project for Python backend engineering.

## Features

- User registration, login, and JWT authentication (bcrypt password hashing)
- Create short URLs (random base62 codes or custom aliases)
- Redirect via `/{short_code}` (307), public
- Expiration dates (410 Gone when expired)
- Atomic click counter
- Ownership-scoped list/delete
- Rate limiting (login brute-force and URL-creation abuse)
- Versioned database migrations (Alembic)

## Architecture

```
Client → FastAPI Routers → Service Layer → Repository Layer → SQLAlchemy → MySQL
```

```
app/
├── api/v1/       HTTP layer: routers + auth dependencies
├── core/         config, security, rate limiting
├── db/           engine, session, Base
├── models/       SQLAlchemy models
├── repositories/ DB access
├── schemas/      Pydantic request/response contracts
├── services/     business rules
├── utils/        short-code generator
└── main.py       app composition root
tests/
```

## Setup

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and set real values (MySQL credentials, `JWT_SECRET_KEY`, `PUBLIC_BASE_URL`).

## Run

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

## Database migrations

```powershell
.venv\Scripts\python.exe -m alembic revision --autogenerate -m "describe change"
.venv\Scripts\python.exe -m alembic upgrade head
```

Review generated migrations before applying; never run autogenerate against production.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest
```

Tests run against a dedicated `urlshort_test` database with rate limiting disabled.
