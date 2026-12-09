# Project AI Instructions (`saas-starter`)

This repository is a **Full-Stack SaaS Starter Kit** combining a **FastAPI + PostgreSQL** backend (`backend/`) and a **Next.js App Router + TypeScript + Tailwind/DaisyUI** frontend (`frontend/`).

All unified human + AI documentation lives in [`docs/`](./docs/README.md). Read the relevant file in `docs/` before implementing or modifying code.

---

## 1. Common Documentation Map (`docs/`)

| Task Area | Read First |
| :--- | :--- |
| Overview & quick commands | [`docs/README.md`](./docs/README.md) |
| Adding features / Backend ↔ Frontend flow | [`docs/workflow.md`](./docs/workflow.md) |
| Folder layout, 4-layer backend, DB tables, Alembic, seeding | [`docs/architecture-and-database.md`](./docs/architecture-and-database.md) |
| API endpoints, JWT/refresh cookies, sessions, RBAC, uploads | [`docs/api-auth-rbac.md`](./docs/api-auth-rbac.md) |
| Next.js App Router, state, forms, DaisyUI themes & branding | [`docs/frontend-and-theming.md`](./docs/frontend-and-theming.md) |
| Pytest, frontend lint/build, `.env`, cloud/production checklist | [`docs/testing-and-deployment.md`](./docs/testing-and-deployment.md) |
| Next.js 16 specific rules (when editing `frontend/`) | [`frontend/AGENTS.md`](./frontend/AGENTS.md) |

---

## 2. Actual Directory Locations (Important)

Use the **actual repository folders**:
- **Backend (`backend/app/`)**: Feature-based modular architecture under `modules/` (`auth`, `users`, `roles`, `sessions`, `branding`, `settings`), with each module separating `api.py`, `services.py`, `repositories.py`, `models.py`, and `schemas.py`; shared infrastructure in `core/` (including selective abstractions in `core/interfaces/` and implementations in `core/providers/`) and `db/`.
- **Frontend (`frontend/`)**: `app/`, `components/`, `features/`, `hooks/`, `lib/`, `providers/` directly under `frontend/` (there is **no** `src/` folder).

---

## 3. Non-Negotiable Engineering Rules

1. **Feature-Based Modular & Layered Backend**: Organize backend code by feature (`backend/app/modules/<feature>/`) and enforce strict layering inside each module: `api.py -> services.py -> repositories.py -> models.py/DB`. Never write SQL queries in `api.py`, and never put HTTP response handling inside `services.py`.
2. **Selective Abstraction**: Use abstract classes/interfaces (`backend/app/core/interfaces/`) only for replaceable external/infrastructure components such as `EmailSender` and `FileStorage`; avoid unnecessary interfaces around standard repositories/services.
3. **Backend-Enforced RBAC**: Always protect admin/privileged endpoints with FastAPI dependencies (`get_current_user`, `require_role("ADMIN")`, `require_role("SUPER_ADMIN")`). Frontend route guards are UX only.
4. **Auth & Token Security**: Hash passwords with `bcrypt`, store only hashed refresh/reset tokens in PostgreSQL, rotate refresh tokens via `HttpOnly` cookies, and never persist refresh tokens in `localStorage`.
5. **Schema Alignment**: Keep backend Pydantic v2 DTOs (`backend/app/modules/<feature>/schemas.py`) and frontend Zod schemas (`frontend/features/*`) in sync.
6. **Next.js 16 Discipline**: Before editing `frontend/`, consult `frontend/node_modules/next/dist/docs/` per [`frontend/AGENTS.md`](./frontend/AGENTS.md).
7. **Migrations & Seeding**: Every DB model change needs a reversible Alembic migration (`upgrade` + `downgrade`), and `app.db.seed` must remain idempotent.
8. **Verification Before Finishing**: Run `pytest -v` in `backend/` and `npm run lint` / `npm run build` in `frontend/` for any affected layer, and update `docs/` if contracts or env vars change.
