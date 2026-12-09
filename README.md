# Engineering Task: Production-Ready Full-Stack SaaS Starter Kit (Auth, RBAC, Dynamic Theming & White-Label Branding)

**Objective:** Architect and build a reusable, production-grade full-stack SaaS boilerplate application. Unlike a simple CRUD app, this codebase must establish clean architectural boundaries (layered backend, database migrations, seeders, typed API clients) and provide core multi-user capabilities: full authentication lifecycle, user profile management, dynamic runtime color palettes (DaisyUI), and white-label system branding controlled from a central configuration panel.

Developers may choose **one** of the two approved frontend tracks paired with the standardized Python backend:
* **Track A:** **FastAPI** + **Next.js (App Router, TypeScript)** + **PostgreSQL** + **Tailwind CSS & DaisyUI**
* **Track B:** **FastAPI** + **React.js (Vite, TypeScript)** + **PostgreSQL** + **Tailwind CSS & DaisyUI**

---

## 1. System Architecture & Engineering Standards

The codebase must enforce separation of concerns and strict typing across both layers:

### Backend Architecture (`/backend`)
Follow a clean 4-layer architecture—never put SQL queries directly inside route handlers:
1. **API / Routers (`app/api/v1/`):** Request validation, dependency injection, HTTP status codes.
2. **Services (`app/services/`):** Business logic (auth flows, password reset tokens, branding overrides).
3. **Repositories (`app/repositories/`):** Abstracted data access layer (`BaseRepository[ModelType]`) handling generic CRUD operations via async SQLAlchemy.
4. **Models & Schemas (`app/models/`, `app/schemas/`):** SQLAlchemy 2.0 ORM models and Pydantic v2 request/response DTOs.

### Database, Migrations & Seeders
* **PostgreSQL + Async SQLAlchemy (`asyncpg`):** All database operations must be asynchronous.
* **Alembic (`alembic/`):** Configured for async migrations. Every schema change must have a clean, reversible migration (`upgrade` and `downgrade`).
* **Database Seeder (`app/db/seed.py`):** An idempotent CLI script (`python -m app.db.seed`) that populates:
  * Default Roles (`SUPER_ADMIN`, `ADMIN`, `MEMBER`).
  * Initial Super Admin user (`admin@example.com`) and 2 sample standard users.
  * Default System Settings (App Name, Logo URL, Active Color Palette, Registration Toggle).

---

## 2. Core Functional Requirements

### A. Complete Authentication & Multi-User Session Lifecycle
* **Registration & Login:** Email/password signup and login using `bcrypt` hashing.
* **Token Strategy:** Short-lived **JWT Access Token** + long-lived **Refresh Token** (stored in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie or rotated via `/auth/refresh`) so multiple users can stay logged in across browsers/devices cleanly.
* **Multi-Session Management:** Track active user sessions (`user_sessions` table storing device/user-agent, IP, and `last_active`), allowing a user to view active logins and click **"Log out of other devices"**.
* **Forgot & Reset Password Flow:**
  * `POST /auth/forgot-password`: Generates a cryptographically secure, time-limited token (15-minute expiry, stored hashed in DB) and sends a reset link (use a local SMTP catcher like Mailpit/aiosmtpd or log the clickable reset URL clearly to the console in dev mode).
  * `POST /auth/reset-password`: Validates token expiry/single-use status and updates the password.
* **Role-Based Access Control (RBAC):** Protect admin-only routes (User Management & Global Branding) using FastAPI dependencies (`require_role("ADMIN")`) and frontend route guards.

### B. User Profile & Personal Preferences
* **Profile Management (`/dashboard/profile`):** Update Full Name, Avatar upload (saved locally in `/uploads` or S3-compatible storage and served cleanly), and Email.
* **Security Settings:** Change password (requires current password verification) and manage active login sessions.
* **User-Level Theme Override:** Each user can choose their personal UI theme mode (Light / Dark / System) stored in their user preferences.

### C. Dynamic Theme, Color Palette & White-Label Branding Engine
Build a central **Appearance & Branding Settings** module (`/dashboard/settings/branding` — Admin only) backed by a `system_settings` table:
* **Configurable Branding Settings:**
  * Application Name (updates `<title>`, Navbar header, and Login screen dynamically).
  * Tagline / Footer Text.
  * Primary Logo & Favicon upload/URL (with instant live preview).
  * Feature Toggles: Enable/Disable public self-registration, Enforce email verification.
* **On-the-Go Color Palette & DaisyUI Theme Switcher:**
  * Configure at least **6 built-in DaisyUI themes** (e.g., `corporate`, `emerald`, `synthwave`, `cyberpunk`, `dracula`, `nord`) plus **3 custom brand color presets** (overriding CSS variables `--p`, `--s`, `--a` at runtime).
  * Clicking a palette swatch in the Settings UI immediately applies the theme across the entire app (`data-theme="..."` on `<html>`) without a page reload, and persists the choice to PostgreSQL so all users see the updated brand palette on next load.

### D. Dashboard & Admin User Management
* **Responsive Dashboard Shell:** Collapsible sidebar, top navbar with user avatar dropdown, theme quick-switcher, and breadcrumbs (built with DaisyUI `drawer`, `navbar`, `card`, and `stats` components).
* **Overview Metrics:** Live cards showing Total Users, Active Sessions, Current Theme/Brand Config, and Recent Audit Logs.
* **User Management Table (Admin):** Searchable/paginated list of users with actions to create a user, change roles, or activate/deactivate accounts.

---

## 3. Frontend Track Specifications (Choose Track A or Track B)

| Requirement | Track A: Next.js (App Router) | Track B: React.js (Vite) |
| :--- | :--- | :--- |
| **Routing & Guards** | Next.js `middleware.ts` protecting `/dashboard/*` routes + App Router layouts | `react-router-dom` v6+ with `<ProtectedRoute>` and `<RoleGuard>` wrappers |
| **Server State & API** | Typed Fetch / TanStack Query + Server Components for initial branding/theme fetch (zero flash of unstyled theme) | Axios instance with automatic 401 token-refresh interceptors + TanStack Query |
| **Theme Hydration** | Inject saved `data-theme` on root `<html>` during SSR so there is no theme flicker | Load `/api/v1/settings/public` in a `ThemeProvider` before rendering routes |
| **Forms & Validation** | `react-hook-form` + `zod` schemas matching backend Pydantic models | `react-hook-form` + `zod` schemas matching backend Pydantic models |

---

## 4. Testing & Verification Criteria

1. **Backend Pytest Suite (`pytest` + `pytest-asyncio`):**
   * Test complete auth flow: Register → Login → Access Protected Route → Refresh Token → Logout.
   * Test Forgot/Reset password: Verify expired tokens and already-used tokens are rejected (`400 Bad Request`).
   * Test RBAC: Verify a `MEMBER` user receives `403 Forbidden` when attempting to update global branding or delete another user.
   * Test Seeder idempotency: Running `python -m app.db.seed` twice does not duplicate roles or admin accounts.
2. **Frontend Verification:**
   * Verify changing the color palette or app logo in Branding Settings updates the Login screen and Dashboard immediately and survives a hard browser refresh.
   * Verify logging in as two different users in two separate browsers maintains independent sessions.

---

## 5. Deliverables & Repository Structure

Submit a clean monorepo containing `/backend`, `/frontend`, `.env.example` files for both, and a comprehensive `README.md` with step-by-step local setup instructions (PostgreSQL setup, `alembic upgrade head`, `python -m app.db.seed`, and running dev servers):

```text
saas-starter/
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   └── env.py
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── users.py
│   │   │       └── settings.py
│   │   ├── core/          # Config, security, JWT, dependencies
│   │   ├── db/            # Async session, base repository, seed.py
│   │   ├── models/        # User, Role, UserSession, PasswordResetToken, SystemSetting
│   │   ├── repositories/  # BaseRepository & domain repositories
│   │   ├── schemas/       # Pydantic v2 DTOs
│   │   └── services/      # Business logic layer
│   ├── tests/
│   ├── alembic.ini
│   ├── .env.example
│   └── requirements.txt
├── frontend/              # Next.js (Track A) OR Vite React (Track B)
│   ├── src/
│   ├── .env.example
│   └── package.json
└── README.md
```

---

## 6. Common Documentation & Multi-AI Workflow

Unified full-stack documentation for both **Backend** and **Frontend** lives in [`docs/`](./docs/README.md):

* [`docs/README.md`](./docs/README.md) — Documentation index & quick commands
* [`docs/workflow.md`](./docs/workflow.md) — End-to-end Backend ↔ Frontend development workflow
* [`docs/architecture-and-database.md`](./docs/architecture-and-database.md) — Actual monorepo structure, 4-layer backend, PostgreSQL schema, migrations & seeding
* [`docs/api-auth-rbac.md`](./docs/api-auth-rbac.md) — API endpoints, JWT/refresh session lifecycle, RBAC, security & uploads
* [`docs/frontend-and-theming.md`](./docs/frontend-and-theming.md) — Next.js App Router, state, forms & DaisyUI white-label theming
* [`docs/testing-and-deployment.md`](./docs/testing-and-deployment.md) — Testing, `.env` rules & cloud/production checklist

AI coding assistants automatically load the shared instructions via [`AGENTS.md`](./AGENTS.md), [`CLAUDE.md`](./CLAUDE.md), [`GEMINI.md`](./GEMINI.md), and [`.github/copilot-instructions.md`](./.github/copilot-instructions.md) (plus [`frontend/AGENTS.md`](./frontend/AGENTS.md) for Next.js 16 rules).