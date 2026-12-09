# Architecture & Database Design

## 1. Actual Monorepo Structure

Always place new files in the **actual feature-based modular layout** below:

```text
saas-starter/
├── docs/                              # Common full-stack documentation (this folder)
├── AGENTS.md / CLAUDE.md / GEMINI.md  # AI workflow entrypoints
├── .github/copilot-instructions.md    # GitHub Copilot instructions
├── README.md
├── backend/
│   ├── alembic/                       # Async Alembic migrations (env.py + versions/)
│   ├── app/
│   │   ├── main.py                    # FastAPI app entrypoint, CORS, exception handlers, router mounting
│   │   ├── core/
│   │   │   ├── interfaces/            # Selective abstractions (email.py: EmailSender, storage.py: FileStorage)
│   │   │   └── providers/             # Concrete replaceable providers (SMTP/console email, local/S3 storage)
│   │   ├── db/                        # Async engine, session factory, Base, BaseRepository, seed.py
│   │   └── modules/                   # Feature-based modular architecture (layered inside each feature)
│   │       ├── auth/                  # api.py, services.py, repositories.py, models.py, schemas.py
│   │       ├── users/                 # api.py, services.py, repositories.py, models.py, schemas.py
│   │       ├── roles/                 # api.py, services.py, repositories.py, models.py, schemas.py
│   │       ├── sessions/              # api.py, services.py, repositories.py, models.py, schemas.py
│   │       ├── branding/              # api.py, services.py, repositories.py, models.py, schemas.py
│   │       └── settings/              # api.py, services.py, repositories.py, models.py, schemas.py
│   ├── tests/                         # Pytest + pytest-asyncio test suite
│   └── requirements.txt
└── frontend/
    ├── AGENTS.md                      # Next.js 16 agent rules (auto-managed by next dev)
    ├── app/                           # Next.js App Router (layout.tsx, globals.css, page.tsx, auth/, dashboard/)
    ├── components/                    # Reusable UI (common/, forms/, layouts/, ui/)
    ├── features/                      # Feature modules (auth/, branding/, dashboard/, profile/, sessions/, user/)
    ├── hooks/                         # Shared React hooks
    ├── lib/                           # Shared infrastructure (api/, auth/, constants/, utils/)
    ├── providers/                     # Auth, Theme, and TanStack Query providers
    ├── public/                        # Static assets
    └── package.json                   # Next.js 16.5.1, React 19.3.1, Tailwind CSS 4.3.3
```

---

## 2. Backend Feature-Based Modular & Layered Architecture (`backend/app/`)

Each business domain lives in its own module under `backend/app/modules/<feature>/` (`auth`, `users`, `roles`, `sessions`, `branding`, `settings`). Inside every module, keep the 5 layers separated (`api.py -> services.py -> repositories.py -> models.py`, with `schemas.py` for DTOs). Avoid circular imports.

1. **API Layer (`modules/<feature>/api.py`)**: FastAPI router mounted under `/api/v1/<feature>`, request validation, dependency injection, HTTP status codes.
2. **Service Layer (`modules/<feature>/services.py`)**: Pure business logic, orchestration, audit logging, and calls to `core/interfaces/*` (`EmailSender`, `FileStorage`). No HTTP response objects.
3. **Repository Layer (`modules/<feature>/repositories.py`)**: Feature-specific async SQLAlchemy queries extending shared `BaseRepository[ModelType]`.
4. **Models & Schemas (`modules/<feature>/models.py`, `schemas.py`)**: SQLAlchemy 2.0 ORM models and Pydantic v2 request/response DTOs.
5. **Core & Selective Abstractions (`app/core/`, `app/db/`)**:
   - `core/interfaces/`: Abstract classes (`EmailSender`, `FileStorage`) **only** where implementation may swap (e.g. console/SMTP/SES email, local disk/S3 storage).
   - `core/providers/`: Concrete provider implementations wired via FastAPI dependencies.
   - `db/`: Async engine, session factory, declarative `Base`, generic `BaseRepository`, and idempotent `seed.py`.

---

## 3. Frontend Architecture (`frontend/`)

- **App Router (`frontend/app/`)**: Routes, nested layouts, loading states, error boundaries, and metadata.
  - Auth routes: `app/auth/login`, `app/auth/register`, `app/auth/forgot-password`, `app/auth/reset-password` *(see [frontend-and-theming.md](./frontend-and-theming.md) for route conventions)*.
  - Dashboard routes: `app/dashboard`, `app/dashboard/users`, `app/dashboard/profile`, `app/dashboard/sessions`, `app/dashboard/settings/branding`.
- **Feature Modules (`frontend/features/`)**: Feature-specific components, API wrappers, Zod schemas, and hooks for `auth`, `branding`, `dashboard`, `profile`, `sessions`, `user`.
- **Shared UI & Infrastructure**: `components/` (reusable UI), `providers/` (Theme, Auth, QueryClient), `lib/api/` (HTTP client + refresh interceptor), `lib/auth/`, `lib/constants/`, `lib/utils/`.

---

## 4. PostgreSQL Database Design

- **Engine & ORM**: PostgreSQL + SQLAlchemy 2.0 Async + `asyncpg` driver. *(Note: `backend/requirements.txt` currently lists `psycopg2-binary`; ensure `asyncpg` and `pytest-asyncio` are added when implementing the async DB layer.)*
- **Common Conventions**: UUID primary keys, `created_at` / `updated_at` timestamps, foreign keys with explicit cascading, unique constraints, and never storing raw refresh/reset tokens (store hashes only).

### Core Tables
1. **`roles`**: `id` (UUID PK), `name` (unique: `SUPER_ADMIN`, `ADMIN`, `MEMBER`), `description`, `created_at`.
2. **`users`**: `id` (UUID PK), `role_id` (FK -> `roles`), `full_name`, `email` (unique, indexed), `password_hash`, `avatar_url` (nullable), `is_active`, `is_verified`, `created_at`, `updated_at`.
3. **`user_sessions`**: `id` (UUID PK), `user_id` (FK -> `users`, indexed), `refresh_token_hash`, `device_info`, `user_agent`, `ip_address`, `last_active`, `expires_at` (indexed), `revoked_at` (nullable), `created_at`.
4. **`password_reset_tokens`**: `id` (UUID PK), `user_id` (FK -> `users`), `token_hash` (indexed), `expires_at`, `used_at` (nullable), `created_at`.
5. **`email_verification_tokens`**: `id` (UUID PK), `user_id` (FK -> `users`), `token_hash`, `expires_at`, `used_at` (nullable), `created_at`.
6. **`system_settings`**: `id` (UUID PK), `key` (unique, indexed), `value` (JSONB), `description`, `updated_by` (FK -> `users`), `updated_at`.
   - Keys: `app_name`, `app_tagline`, `app_logo`, `app_favicon`, `footer_text`, `active_theme`, `custom_palettes`, `allow_registration`, `require_email_verification`.
7. **`user_preferences`**: `id` (UUID PK), `user_id` (unique FK -> `users`), `theme_mode` (`light` | `dark` | `system`), `created_at`, `updated_at`.
8. **`audit_logs`**: `id` (UUID PK), `user_id` (nullable FK -> `users`), `action`, `entity_type`, `entity_id`, `details` (JSONB), `ip_address`, `created_at` (indexed).

---

## 5. Migrations & Idempotent Seeding

- **Alembic (`backend/alembic/`)**: Configured for async SQLAlchemy. Every schema change requires a reversible migration (`upgrade` and `downgrade`), reviewed before applying. Never edit production schemas manually.
  - Create: `alembic revision --autogenerate -m "<message>"`
  - Apply: `alembic upgrade head`
  - Rollback: `alembic downgrade -1`
- **Seeder (`backend/app/db/seed.py`)**: Run via `python -m app.db.seed`.
  - Creates default roles (`SUPER_ADMIN`, `ADMIN`, `MEMBER`), initial admin (`admin@example.com`, credentials from env—never hardcoded production passwords), 2 sample `MEMBER` accounts, and default `system_settings`.
  - **Idempotent**: Checks existing records before inserting, creates no duplicates if run twice, and never overwrites an existing admin password.
