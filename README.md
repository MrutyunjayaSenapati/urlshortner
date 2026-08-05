# URL Shortener API

A production-oriented URL shortener backend built with FastAPI, SQLAlchemy 2.0, and MySQL (AWS RDS). Layered with routers → services → repositories and managed with `uv`.

## Features

- User registration, login, and JWT authentication (bcrypt password hashing)
- Create short URLs (random base62 codes or custom aliases)
- Redirect via `/{short_code}` (307), public
- Expiration dates (410 Gone when expired)
- Atomic click counter
- Ownership-scoped list/delete
- Rate limiting (login brute-force and URL-creation abuse)
- Versioned database migrations (Alembic)
- JSON structured logging + request logging middleware
- `/health` (liveness) and `/ready` (readiness, checks the DB)
- Production containerization: Docker multi-stage build, gunicorn + uvicorn workers, non-root user, nginx reverse proxy

## Architecture

```
Client → ALB/Nginx → FastAPI (gunicorn/uvicorn) → Service Layer → Repository Layer → SQLAlchemy → AWS RDS (MySQL)
```

```
app/
├── api/         HTTP layer: routers, health, auth dependencies
├── core/        config, security, rate limiting, logging, middleware
├── db/          engine, session, Base
├── models/      SQLAlchemy models
├── repositories/ DB access
├── schemas/     Pydantic request/response contracts
├── services/    business rules
└── utils/       short-code generator
tests/
```

## Prerequisites

- Python 3.13+ and `uv` (https://docs.astral.sh/uv/)
- MySQL (local dev) or an AWS RDS MySQL instance
- Docker (for containerized runs)

## Environment Variables

Copy `.env.example` to `.env` and set real values. The app reads everything from environment variables — no hardcoded secrets.

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | — | `mysql+pymysql://USER:PASSWORD@HOST:PORT/DB` |
| `JWT_SECRET_KEY` | — | JWT signing key. Generate: `uv run python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Base URL used to build returned short links |
| `APP_ENV` | `development` | `production` disables `/docs`/`/redoc` and enables HSTS |
| `LOG_LEVEL` | `INFO` | Application log level |
| `CORS_ORIGINS` | localhost origins | JSON array, e.g. `["https://app.example.com"]` |
| `TRUSTED_HOSTS` | localhost + testserver | JSON array of allowed Host headers |
| `RATE_LIMIT_ENABLED` | `true` | Set `false` to disable rate limiting (used by tests) |

## Local Development

```powershell
uv sync                                  # install runtime + dev dependencies
uv run migrate                           # apply Alembic migrations
uv run dev                               # dev server with auto-reload
```

Interactive docs: http://127.0.0.1:8000/docs
Health checks: http://127.0.0.1:8000/health and http://127.0.0.1:8000/ready

## uv Commands

```powershell
uv sync                     # install everything from uv.lock
uv run dev                  # start dev server (uvicorn --reload)
uv run migrate              # apply DB migrations (alembic upgrade head)
uv run pytest               # run the test suite
uv run uvicorn app.main:app --reload    # verbose equivalent of `dev`
uv lock                     # refresh uv.lock after editing pyproject.toml
```

## Docker Development

Build and run the full stack (fastapi + nginx) against your RDS database. The app connects to AWS RDS — no MySQL container is included.

```powershell
docker compose -f docker/docker-compose.yml up -d --build
```

- nginx listens on http://localhost (ports 80)
- fastapi is internal-only, reachable through nginx
- Environment comes from your `.env` (`env_file`)

View logs:

```powershell
docker compose -f docker/docker-compose.yml logs -f
```

## Docker Production

The production image uses a multi-stage build: Python 3.13 slim, `uv` with the frozen lockfile, gunicorn with 4 uvicorn workers, a non-root user, and a `HEALTHCHECK` against `/ready`.

```powershell
docker build -f docker/Dockerfile -t urlshort-api .
docker run --rm -p 8000:8000 --env-file .env urlshort-api
```

Run migrations against the production database (image includes `alembic`):

```powershell
docker run --rm --env-file .env urlshort-api uv run alembic upgrade head
```

## AWS Deployment

### 1. RDS

The application requires a MySQL database that already exists (the app only creates tables, never the database):

```sql
CREATE DATABASE urlshort CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Recommended production setup:
- Private subnets, reachable only from the application tier (no public port 3306)
- Multi-AZ for high availability
- Automated backups enabled (snapshots + PITR)
- A dedicated least-privilege user scoped to `urlshort.*` instead of the master user
- TLS: download `global-bundle.pem` and set
  `DATABASE_URL=mysql+pymysql://USER:PASS@HOST:3306/urlshort?ssl_ca=/path/global-bundle.pem`

Set these env vars on your compute tier:

```
DATABASE_URL=mysql+pymysql://APP_USER:APP_PASS@YOUR-RDS-ENDPOINT:3306/urlshort
PUBLIC_BASE_URL=https://your-api-domain
APP_ENV=production
LOG_LEVEL=INFO
TRUSTED_HOSTS=["your-api-domain"]
JWT_SECRET_KEY=<long-random-value>
```

### 2. Compute + load balancing

Deploy the image on EC2, ECS/Fargate, or EKS. Place a load balancer (ALB) in front:

- ALB target group health check → path `/health` (or `/ready`), expect HTTP 200
- ALB listener on 443 with an ACM certificate, forward to the app/nginx
- Set `--forwarded-allow-ips`/proxy headers so the app sees real client IPs (the gunicorn CMD already enables `--forwarded-allow-ips *`)

### 3. DNS

Point your domain at the ALB via Route53 (A/AAAA alias record).

### 4. Security

- Store secrets in AWS Secrets Manager / Parameter Store and inject as env vars — never in the image
- WAF + Shield for internet-facing endpoints (optional)
- Keep `TRUSTED_HOSTS` limited to your real domains

## Alembic Migration

```powershell
uv run alembic revision --autogenerate -m "describe change"   # create a migration
uv run migrate                                                 # apply to head
```

Review generated migrations before applying; never run autogenerate against production.

## Tests

```powershell
uv run pytest
```

Tests run against a dedicated `urlshort_test` database with rate limiting disabled (see `tests/conftest.py`).

## Smoke test

```powershell
uv run dev        # terminal 1
uv run python scripts/smoke_test.py    # terminal 2
```
