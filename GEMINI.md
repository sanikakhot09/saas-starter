# Gemini Instructions

Read [`AGENTS.md`](./AGENTS.md) first for the core repository rules and documentation map.

## Common Documentation Workflow
- Unified Backend + Frontend docs live in [`docs/`](./docs/README.md).
- Follow the end-to-end feature workflow in [`docs/workflow.md`](./docs/workflow.md):
  - Backend (`backend/app/modules/<feature>/`): `api.py` -> `services.py` -> `repositories.py` -> `models.py` + `alembic/` (with `schemas.py` DTOs and selective interfaces in `core/interfaces/`)
  - Frontend: `app/` -> `features/` + `components/` -> `lib/api/` + TanStack Query + React Hook Form/Zod
- Always use actual paths (`backend/app/modules/{auth,users,roles,sessions,branding,settings}/`, `frontend/app/*` with no `src/`).
- For Next.js 16 work in `frontend/`, also follow [`frontend/AGENTS.md`](./frontend/AGENTS.md).
