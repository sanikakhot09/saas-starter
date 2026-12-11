# Production-Ready Full-Stack SaaS Starter Kit

A full-stack SaaS foundation with authentication, role-based access control, user and session management, dynamic DaisyUI themes, and centrally managed white-label branding.

## Stack (Track A)

- **Backend:** FastAPI, Python 3.11+, Pydantic v2, async SQLAlchemy 2.0
- **Database:** PostgreSQL, `asyncpg`, Alembic migrations
- **Frontend:** Next.js 16 App Router, React, TypeScript, Tailwind CSS 4, DaisyUI
- **Client state and forms:** TanStack Query, React Hook Form, Zod

This repository implements **Track A only**. There is no Vite/React frontend.

## Features

- Email/password registration and login, bcrypt password hashing, short-lived JWT access tokens, and rotating HttpOnly refresh cookies
- Multi-device sessions, sign-out from individual or other devices, password reset and optional email verification
- `SUPER_ADMIN`, `ADMIN`, and `MEMBER` permissions enforced by FastAPI
- Profile and avatar management, password updates, and user-level light/dark/system preference
- Admin user management, searchable/paginated lists, role and account status controls
- Admin-managed app identity, logo/favicon, registration policy, six built-in themes and three custom palettes
- SSR branding/theme initialization to avoid a default-theme flash
- Dashboard metrics and audit events
- Async PostgreSQL persistence, reversible Alembic migration, idempotent seeding, and API tests

## Repository layout

```text
backend/
  alembic/                 # Async Alembic environment and migrations
  app/
    core/                  # Settings, security, dependencies, providers
    db/                    # Async SQLAlchemy and idempotent seeder
    modules/               # auth, users, roles, sessions, settings, dashboard
  tests/
frontend/
  app/                     # Next.js App Router routes and layouts
  components/              # Shared UI and layouts
  features/                # Feature schemas and API helpers
  hooks/
  lib/                     # Typed API client and shared utilities
  providers/               # Auth, theme, and TanStack Query
docs/                      # Architecture, API, workflow, and operations
```

## Local setup (Windows PowerShell)

### 1. Prerequisites

Install Python 3.11+, Node.js 20+, and Docker Desktop (or a local PostgreSQL 16+ server).

### 2. Configure environment variables

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

Edit `backend\.env`. Set unique values for `SECRET_KEY`, `SEED_ADMIN_PASSWORD`, and `SEED_SAMPLE_PASSWORD` before starting. The sample values in `.env.example` are development placeholders, not production credentials.

### 3. Start PostgreSQL

From the repository root:

```powershell
docker compose up -d db
```

Or create an empty PostgreSQL database and update `DATABASE_URL` in `backend\.env`.

### 4. Install backend dependencies and initialize the database

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
alembic upgrade head
python -m app.db.seed
```

The seed command creates the three roles, the configured super-admin, two sample members, and default branding settings. It is safe to run more than once.

Start the API in a second terminal:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs). Health check: [http://localhost:8000/health](http://localhost:8000/health).

### 5. Install and start the frontend

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Sign in with the super-admin email and password configured in `backend\.env`.

### 6. Run checks

```powershell
# backend
Set-Location backend
pytest -v

# frontend
Set-Location frontend
npm run lint
npm run build
```

## API overview

All application endpoints are under `/api/v1`:

| Area | Routes |
|---|---|
| Auth | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/logout-all`, `/auth/me`, `/auth/forgot-password`, `/auth/users`, `/auth/users/{id}`, `/auth/reset-password`, `/auth/verify-email` |
| Users | `/users/me`, `/users/me/password`, `/users/me/avatar`, `/users/me/theme`; admin `/users`, `/users/{id}` (update/status/role/delete) |
| Sessions | `/sessions`, `/sessions/{id}`, `/sessions/logout-others` |
| Settings | Public `/settings/public`; admin `/settings/branding`, `/settings/themes`, `/settings/theme`, `/settings/logo`, `/settings/favicon` |
| Dashboard | `/dashboard/overview`; admin `/dashboard/audit-logs` |

Successful responses use `{ "success": true, "message": "...", "data": ... }`. Protected API routes require a bearer access token; the refresh token is only held in an HttpOnly cookie.

## Security and production configuration

- Use a unique random `SECRET_KEY`, strong seed passwords, HTTPS, and `SECURE_COOKIES=true` in production.
- Configure SMTP (`SMTP_HOST`, `SMTP_FROM_EMAIL`, and credentials as needed) for verification mail. Password reset links are issued by workspace administrators and are never emailed.
- Restrict `FRONTEND_ORIGIN` to the deployed frontend origin. Do not use wildcard credentialed CORS.
- Local uploads are for a single-instance deployment; use an S3-compatible `FileStorage` implementation for horizontally scaled deployments.
- Use a shared rate limiter and centralized secrets in multi-worker/cloud production deployments.
- Never commit `.env` files or store raw refresh/reset tokens.

See [docs/](./docs/README.md) for the architecture, API contracts, feature workflow, and deployment/testing guidance.
