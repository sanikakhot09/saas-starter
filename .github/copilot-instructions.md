# GitHub Copilot Instructions

Follow [`AGENTS.md`](../AGENTS.md) and the unified documentation in [`docs/`](../docs/README.md) as the single source of truth for both backend and frontend changes.

## Core Rules
- **Backend (`backend/app/`)**: Use feature-based modular architecture under `modules/` (`auth`, `users`, `roles`, `sessions`, `branding`, `settings`), keeping `api.py` -> `services.py` -> `repositories.py` -> `models.py` and `schemas.py` separated inside each module. Use selective abstract interfaces (`core/interfaces/`) only for replaceable components (`EmailSender`, `FileStorage`). Never put SQL in `api.py` or HTTP responses in `services.py`. Enforce RBAC (`SUPER_ADMIN`, `ADMIN`, `MEMBER`) via FastAPI dependencies.
- **Database**: Use async SQLAlchemy 2.0, UUID primary keys, reversible Alembic migrations, and idempotent `app.db.seed`. Store hashes only for passwords, refresh tokens, and reset tokens.
- **Frontend (`frontend/`)**: Files live directly under `frontend/app/`, `frontend/components/`, `frontend/features/`, `frontend/hooks/`, `frontend/lib/`, and `frontend/providers/` (no `src/`). Also follow [`frontend/AGENTS.md`](../frontend/AGENTS.md) for Next.js 16 conventions.
- **Full-Stack Sync**: Match frontend Zod schemas (`react-hook-form`) with backend Pydantic v2 schemas, use TanStack Query for server state, and keep DaisyUI white-label branding (`GET /settings/public`, 6 built-in themes + 3 custom `--p`/`--s`/`--a` presets) hydrated without flicker.
- **Verify Changes**: Run `pytest -v` (`backend/`) and `npm run lint` / `npm run build` (`frontend/`) as applicable. See [`docs/testing-and-deployment.md`](../docs/testing-and-deployment.md).
