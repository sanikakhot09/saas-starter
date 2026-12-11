# Full-Stack Development Workflow (Backend + Frontend)

This document defines the step-by-step workflow connecting the **FastAPI backend** and **Next.js frontend** so features stay cleanly layered, strongly typed, and consistent across both sides.

---

## 1. End-to-End Request & Data Flow

```text
Browser / Next.js Page
  -> Feature Component (frontend/features/*)
  -> Hook / TanStack Query (frontend/hooks/* or features/*/hooks)
  -> Centralized API Client (frontend/lib/api/*)
  -> Feature Module API (backend/app/modules/<feature>/api.py)          [Validation, DI, HTTP codes]
  -> Feature Module Service (backend/app/modules/<feature>/services.py) [Business rules, core/interfaces/*]
  -> Feature Module Repository (backend/app/modules/<feature>/repositories.py) [Async SQLAlchemy queries]
  -> Feature Module Models (backend/app/modules/<feature>/models.py) -> PostgreSQL Database
```

### Hard Architectural Rules
1. **Feature-Based Modular & Layered Separation**: Organize backend modules by feature (`auth`, `users`, `roles`, `sessions`, `branding`, `settings`) and keep `api.py`, `services.py`, `repositories.py`, `models.py`, and `schemas.py` strictly separated inside each module.
2. **Never put SQL queries in `api.py`.** Routers only validate inputs, inject dependencies (`get_current_user`, `require_role(...)`), call services, and return responses.
3. **Never put HTTP-specific response objects inside `services.py`.** Services contain pure business logic and raise domain/application exceptions handled centrally.
4. **Selective Abstraction**: Introduce abstract classes/interfaces (`backend/app/core/interfaces/`) only for replaceable components (such as `EmailSender` and `FileStorage`). Keep feature repositories and services concrete unless multiple runtime implementations are needed.
5. **Never rely on frontend route guards for security.** Frontend guards improve UX; FastAPI dependencies enforce actual authorization on every protected endpoint.
6. **Keep Pydantic (`modules/<feature>/schemas.py`) and Zod (`frontend/features/*`) schemas aligned.** Whenever an API payload or validation rule changes, update both schemas together.

---

## 2. Step-by-Step Workflow to Add or Update a Feature

Follow this order so backend contracts exist before frontend wiring:

### Phase A — Backend (`backend/app/modules/<feature>/`)
1. **Database Model (`models.py`)**: Define/update SQLAlchemy 2.0 ORM models with UUID primary keys, timestamps, constraints, and indexes.
2. **Migration (`backend/alembic/`)**:
   - Generate: `alembic revision --autogenerate -m "<short_description>"`
   - Review the generated `upgrade()` and `downgrade()` functions.
   - Apply: `alembic upgrade head`
   - Update `backend/app/db/seed.py` if default roles/settings/accounts are needed (must remain idempotent).
3. **Repository (`repositories.py`)**: Add/extend async CRUD, search, filtering, and pagination queries using `BaseRepository[ModelType]`.
4. **Schemas (`schemas.py`)**: Create/update Pydantic v2 request/response DTOs matching the standard JSON response envelope.
5. **Service (`services.py`)**: Implement business rules, token/session handling, RBAC checks, and audit logging; inject `EmailSender` or `FileStorage` interfaces from `app/core/interfaces/` when sending emails or storing files.
6. **API Router (`api.py`)**: Expose versioned REST endpoints under `/api/v1/<feature>`, attach `get_current_user` / `require_role(...)`, and mount the router in `backend/app/main.py`.
7. **Backend Tests (`backend/tests/`)**: Add `pytest` + `pytest-asyncio` tests covering success paths, validation errors, expired/invalid tokens, and `403 Forbidden` RBAC rules.

### Phase B — Frontend (`frontend/`)
1. **Types & Zod Schemas (`frontend/features/<feature>/` or `frontend/lib/`)**: Mirror backend Pydantic DTOs and validation rules.
2. **API Client Module (`frontend/lib/api/`)**: Add typed endpoint calls using the centralized client (with bearer access token header + single-flight 401 refresh interceptor).
3. **Hooks & Server State (`frontend/features/<feature>/` & `frontend/hooks/`)**: Wrap API calls in TanStack Query queries/mutations and invalidate affected query keys (`currentUser`, `users`, `branding`, `sessions`, `dashboard`) after mutations.
4. **UI & Pages (`frontend/components/` & `frontend/app/`)**:
   - Read `frontend/node_modules/next/dist/docs/` before writing Next.js 16 code (per [frontend/AGENTS.md](../frontend/AGENTS.md)).
   - Build forms with React Hook Form + Zod, display loading/empty/error states, and enforce responsive Desktop/Tablet/Mobile layout with Tailwind CSS + DaisyUI.
5. **Guards & Navigation**: Use the frontend `AuthGate` to refresh and verify client auth state before rendering protected pages. Do not rely on a Next.js proxy to check the refresh cookie: it is scoped to the API refresh endpoint and is not sent with frontend page requests. Hide unauthorized navigation items by role (`SUPER_ADMIN`, `ADMIN`, `MEMBER`); backend FastAPI dependencies remain the security boundary.

### Phase C — Cross-Stack Verification
1. Run backend tests (`pytest -v` in `backend/`).
2. Run frontend checks (`npm run lint` and `npm run build` in `frontend/`).
3. Verify the live flow end-to-end (Auth refresh, RBAC `403` handling, branding/theme persistence across hard refresh).

---

## 3. Repository & Documentation Hygiene Rules

- **Actual Paths Over Old Docs**: Several older files in `backend/docs/` and `frontend/docs/` reference `app/models/` or `src/app/`. Always use the actual repo structure documented in [architecture-and-database.md](./architecture-and-database.md).
- **Secrets & Environment**: Never commit `.env` files, JWT secrets, or raw tokens. Update `.env.example` whenever new environment variables are introduced.
- **Sync Docs on Contract Changes**: If you add an endpoint, database table, role permission, or env var, update the matching file in `docs/` in the same change.
