# Frontend Architecture, State, Components & Dynamic Theming

## 1. Next.js 16 & App Router Rules

- Read [frontend/AGENTS.md](../frontend/AGENTS.md) and the installed Next.js guides in `frontend/node_modules/next/dist/docs/` before modifying Next.js files (`frontend/package.json` uses Next.js `16.5.1`, React `19.3.1`, Tailwind CSS `4.3.3`).
- Keep routing/layouts in `frontend/app/`, feature logic in `frontend/features/`, reusable UI in `frontend/components/`, and shared API/auth helpers in `frontend/lib/`.

---

## 2. Routing, Pages & Role-Based Navigation

| Route Area | Purpose | Access |
| :--- | :--- | :--- |
| `/` | Home or auth redirect | Public |
| `/auth/login`, `/auth/register`, `/auth/verify-email`, `/auth/forgot-password`, `/auth/reset-password` | Login, registration and email verification, email-based password recovery, and reset-link flow | Public; authenticated users are redirected away from login/register to `/dashboard` (admins) or `/dashboard/profile` (members) |
| `/dashboard` | Overview metrics (`StatCard`, total users, the signed-in admin's active sessions, current theme, recent audit activity) | `ADMIN`, `SUPER_ADMIN` |
| `/dashboard/profile` | Profile details, avatar upload, personal theme mode | Authenticated |
| `/dashboard/sessions` | Active sessions list, revoke device, logout other devices | Authenticated |
| `/dashboard/audit` | Recent workspace audit events; clear all logs with a retained clear-action record | Read: `ADMIN`, `SUPER_ADMIN`; clear: `SUPER_ADMIN` |
| `/dashboard/users` | Searchable, paginated user table and account creation; admins can deactivate/reactivate or delete members, while only super admins can change roles or send reset links to admin accounts | `ADMIN`, `SUPER_ADMIN` |
| `/dashboard/roles` | List roles; create, update, and delete custom roles (super-admin mutations only) | `ADMIN`, `SUPER_ADMIN` |
| `/dashboard/settings/branding` | White-label branding, feature toggles, DaisyUI theme & custom palette editor | `ADMIN`, `SUPER_ADMIN` |

- **Dashboard Shell**: Collapsible `Sidebar` (hide unauthorized links per role), `Navbar` (brand logo/name, `ThemeSwitcher`, `UserDropdown`), and `Breadcrumbs`. Members are sent to their profile after login and cannot access the admin overview.
- **Guards**: `AuthGate` refreshes and verifies client auth state before rendering `/dashboard/*`, then redirects unauthenticated users and members away from admin-only routes. The HttpOnly refresh cookie is scoped to the API refresh endpoint, so it is unavailable to a Next.js proxy guarding frontend routes. Every protected API route still validates the access token and role with FastAPI dependencies.
- **Auth entry pages**: Login and registration wait for session refresh to finish and redirect authenticated users to their role-appropriate dashboard, preventing signed-in users from reopening either page.

---

## 3. API Integration, State Management & Forms

### API Client (`frontend/lib/api/`)
- Centralized client configured with `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`.
- Handles JSON serialization, `Authorization: Bearer <accessToken>`, single-flight refresh on `401`, typed responses, and standardized error mapping (`400`, `401`, `403`, `404`, `409`, `422`, `500`).
- Feature API modules: `auth.api.ts`, `users.api.ts`, `profile.api.ts`, `settings.api.ts`, `dashboard.api.ts`, `sessions.api.ts`.

### State Layers
1. **Server State (TanStack Query)**: Current user, user list, dashboard overview, branding settings, active sessions, audit logs. Invalidate/refetch queries after mutations.
2. **Global UI State (React Context / `frontend/providers/`)**: In-memory access token, auth status/role, sidebar collapse state, global brand palette, personal theme mode.
3. **Local Component State**: Modal open/close, dropdowns, search input, pagination controls, temporary theme previews.

### Forms & Reusable Components
- **Forms**: React Hook Form + Zod schemas matching backend Pydantic rules, field-level errors, and duplicate-submit prevention.
- **Component Standards (`frontend/components/`)**: Strict TypeScript props, separate UI from feature business logic, accessible controls, and consistent loading (`LoadingSpinner`), `EmptyState`, `ErrorMessage`, `Modal`, `DataTable`, `SearchInput`, and `Pagination` components.

---

## 4. Dynamic White-Label Branding & DaisyUI Theme Engine

- **Public Hydration (`GET /settings/public`)**: Loads `app_name`, `app_tagline`, `app_logo`, `app_favicon`, `footer_text`, `active_theme`, and `custom_palettes` before rendering so `<title>`, Navbar, Login screen, and `<html data-theme="...">` hydrate without theme flicker (with a safe fallback if unavailable).
- **6 Built-in DaisyUI Themes**: `corporate`, `emerald`, `synthwave`, `cyberpunk`, `dracula`, `nord`.
- **3 Custom Brand Palettes**: Runtime CSS variable overrides for `--p` (primary), `--s` (secondary), and `--a` (accent).
- **Live Preview vs Persistence**:
  - Clicking a swatch applies `data-theme` / CSS variables on `<html>` immediately without reload.
  - Saving persists the global palette to PostgreSQL and invalidates the shared branding cache for all users.
- **Personal User Theme Mode**: Users can pick `light`, `dark`, or `system` (`user_preferences`); this never overwrites the global brand configuration.
