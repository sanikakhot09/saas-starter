# Common Project Documentation (`docs/`)

This folder is the **single source of truth** for both **Backend (FastAPI)** and **Frontend (Next.js)** architecture, workflows, API contracts, database design, security, theming, and testing.

It is organized so both developers and AI assistants (**Claude**, **Gemini**, **GitHub Copilot**, and `AGENTS.md`-compatible tools) can locate the exact specification before writing code.

---

## 1. Document Index (Read Before Editing)

| Document | Covers | Read When Working On |
| :--- | :--- | :--- |
| [workflow.md](./workflow.md) | End-to-end Backend ↔ Frontend feature workflow, layer boundaries, schema sync, and verification commands | Any new feature, bugfix, or cross-stack change |
| [architecture-and-database.md](./architecture-and-database.md) | Actual monorepo layout, 4-layer backend, Next.js App Router structure, PostgreSQL tables, Alembic migrations, and seeding | Folder placement, new modules, DB models, migrations, seeders |
| [api-auth-rbac.md](./api-auth-rbac.md) | `/api/v1/*` endpoints, standard JSON envelope, JWT + HttpOnly refresh cookies, sessions, RBAC, security, and file uploads | API routes, auth flows, permissions, uploads, Pydantic/Zod schemas |
| [frontend-and-theming.md](./frontend-and-theming.md) | Next.js 16 rules, routing/guards, TanStack Query + Context state, UI components, forms, and DaisyUI white-label theming | Pages, components, API client, forms, themes, branding |
| [testing-and-deployment.md](./testing-and-deployment.md) | Pytest suite, frontend verification, environment variables, and cloud/production deployment checklist | Writing tests, verifying changes, configuring `.env` or production |

---

## 2. Stack & Current Repository Status

- **Backend (`backend/`)**: Python 3.11+, FastAPI, PostgreSQL, SQLAlchemy 2.0 (Async / `asyncpg` target), Alembic, Pydantic v2, JWT + `bcrypt`, Pytest.
- **Frontend (`frontend/`)**: Next.js `16.5.1` (App Router), React `19.3.1`, TypeScript, Tailwind CSS `4.3.3` + DaisyUI, TanStack Query, React Hook Form + Zod.
- **Current Status**: Track A implementation with modular FastAPI endpoints, async persistence, authentication/session lifecycle, RBAC, profile and admin screens, global branding/themes, migrations/seeding, and a Next.js App Router UI. See the root [README](../README.md) for setup and known production deployment requirements.
- **Next.js 16 Agent Rules**: Always also follow [frontend/AGENTS.md](../frontend/AGENTS.md) when modifying `frontend/`.

---

## 3. Quick Commands

### Backend (run from `backend/`)
```bash
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
pytest -v
```

### Frontend (run from `frontend/`)
```bash
npm run dev
npm run lint
npm run build
```
