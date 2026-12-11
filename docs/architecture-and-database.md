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
│   │       ├── dashboard/             # api.py, services.py, repositories.py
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

Each business domain lives in its own module under `backend/app/modules/<feature>/` (`auth`, `users`, `roles`, `sessions`, `dashboard`, `settings`). Inside data-owning modules, keep the layers separated (`api.py -> services.py -> repositories.py -> models.py`, with `schemas.py` for DTOs). Avoid circular imports.

1. **API Layer (`modules/<feature>/api.py`)**: FastAPI router mounted under `/api/v1/<feature>`, request validation, dependency injection, HTTP status codes.
2. **Service Layer (`modules/<feature>/services.py`)**: Pure business logic, orchestration, audit logging, and calls to `core/interfaces/*` (`EmailSender`, `FileStorage`). No HTTP response objects.
3. **Repository Layer (`modules/<feature>/repositories.py`)**: Feature-specific async SQLAlchemy queries extending shared `BaseRepository[ModelType]`.
4. **Models & Schemas (`modules/<feature>/models.py`, `schemas.py`)**: SQLAlchemy 2.0 ORM models and Pydantic v2 request/response DTOs. Dashboard reads aggregate data from existing feature models.
5. **Core & Selective Abstractions (`app/core/`, `app/db/`)**:
   - `core/interfaces/`: Abstract classes (`EmailSender`, `FileStorage`) **only** where implementation may swap (e.g. console/SMTP/SES email, local disk/S3 storage).
   - `core/providers/`: Concrete provider implementations wired via FastAPI dependencies.
   - `db/`: Async engine, session factory, declarative `Base`, generic `BaseRepository`, and idempotent `seed.py`.

---

## 3. Frontend Architecture (`frontend/`)

- **App Router (`frontend/app/`)**: Routes, nested layouts, loading states, error boundaries, and metadata.
  - Auth routes: `app/auth/login`, `app/auth/register`, `app/auth/forgot-password`, `app/auth/reset-password`, `app/auth/verify-email` *(see [frontend-and-theming.md](./frontend-and-theming.md) for route conventions)*.
  - Dashboard routes: `app/dashboard`, `app/dashboard/users`, `app/dashboard/profile`, `app/dashboard/sessions`, `app/dashboard/audit`, `app/dashboard/settings/branding`.
- **Feature Modules (`frontend/features/`)**: Feature-specific components, API wrappers, Zod schemas, and hooks for `auth`, `branding`, `dashboard`, `profile`, `sessions`, `user`.
- **Shared UI & Infrastructure**: `components/` (reusable UI), `providers/` (Theme, Auth, QueryClient), `lib/api/` (HTTP client + refresh interceptor), `lib/auth/`, `lib/constants/`, `lib/utils/`.

---

## 4. PostgreSQL Database Design

- **Engine & ORM**: PostgreSQL + SQLAlchemy 2.0 Async + `asyncpg` driver. SQLite + `aiosqlite` is used only for isolated tests.
- **Common Conventions**: UUID primary keys, `created_at` / `updated_at` timestamps, foreign keys with explicit cascading, unique constraints, and never storing raw refresh/reset tokens (store hashes only).
- **PostgreSQL schemas**: `identity` contains roles, refresh-token records, and password/email verification tokens; `user_data` contains users, preferences, and sessions; `configuration` contains system settings; `audit` contains audit logs. Alembic creates these schemas and places each model table in its declared schema.

### Core Tables
1. **`roles`**: `id` (UUID PK), `name` (unique: `SUPER_ADMIN`, `ADMIN`, `MEMBER`), `description`, `created_at`.
2. **`users`**: `id` (UUID PK), `username` (unique normalized name, FK target), `role` (role-name string, FK -> `roles.name`), `full_name`, `email` (unique, indexed), `password_hash`, `avatar_url` (nullable), `is_active`, `is_verified`, `created_at`, `updated_at`.
   - UUID `id` remains the authentication and API identity. Usernames are generated from the normalized full name and suffixed when needed; changing `full_name` does not change the username. Email remains the unique login identifier.
3. **`user_sessions`**: `id` (UUID PK), `user_id` (username FK -> `users.username`, indexed), current `refresh_token_hash`, `device_info`, `user_agent`, `ip_address`, `last_active`, `expires_at` (indexed), `revoked_at` (nullable), `created_at`.
4. **`refresh_token_records`**: `id` (UUID PK), `session_id` (FK -> `user_sessions`), `token_hash` (unique), `expires_at`, `used_at` (nullable), `created_at`; enables rotation and reuse detection without storing raw refresh tokens.
5. **`password_reset_tokens`**: `id` (UUID PK), `user_id` (username FK -> `users.username`), `token_hash` (indexed), `expires_at`, `used_at` (nullable), `created_at`.
6. **`email_verification_tokens`**: `id` (UUID PK), `user_id` (username FK -> `users.username`), `token_hash`, `expires_at`, `used_at` (nullable), `created_at`.
7. **`system_settings`**: `id` (UUID PK), `key` (unique, indexed), `value` (JSONB), `description`, `updated_by` (nullable username FK -> `users.username`), `updated_at`.
   - Keys: `app_name`, `app_tagline`, `app_logo`, `app_favicon`, `footer_text`, `active_theme`, `custom_palettes`, `allow_registration`.
8. **`user_preferences`**: `id` (UUID PK), `user_id` (unique username FK -> `users.username`), `theme_mode` (`light` | `dark` | `system`), `created_at`, `updated_at`.
9. **`audit_logs`**: `id` (UUID PK), `user_id` (nullable username FK -> `users.username`), `action`, `entity_type`, `entity_id`, `details` (JSONB), `ip_address`, `created_at` (indexed).

Migration `0004_username_references` backfills unique usernames from existing display names and converts these foreign-key columns reversibly. Apply it with `alembic upgrade head` before deploying code that reads username references.

---

## 5. Migrations & Idempotent Seeding

- **Alembic (`backend/alembic/`)**: Configured for async SQLAlchemy. Every schema change requires a reversible migration (`upgrade` and `downgrade`), reviewed before applying. Never edit production schemas manually.
  - Create: `alembic revision --autogenerate -m "<message>"`
  - Apply: `alembic upgrade head`
  - Rollback: `alembic downgrade -1`
- **Seeder (`backend/app/db/seed.py`)**: Run via `python -m app.db.seed`.
  - Creates default roles (`SUPER_ADMIN`, `ADMIN`, `MEMBER`), initial admin (`admin@example.com`, credentials from env—never hardcoded production passwords), 2 sample `MEMBER` accounts, and default `system_settings`.
  - **Idempotent**: Checks existing records before inserting, creates no duplicates if run twice, and never overwrites an existing admin password.
