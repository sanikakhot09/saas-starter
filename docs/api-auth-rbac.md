# API Contract, Authentication, RBAC & Security

## 1. API Base Configuration & Response Format

- **Base URL**: `http://localhost:8000/api/v1` (`NEXT_PUBLIC_API_URL` on frontend)
- **OpenAPI Docs**: `/docs` (Swagger UI) and `/redoc`

### Standard JSON Envelopes
```json
// Success
{ "success": true, "message": "Operation successful", "data": {} }

// Error
{ "success": false, "message": "Validation failed", "errors": [] }
```
Standard HTTP codes: `200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`, `500`.

---

## 2. Endpoint Inventory (`/api/v1`)

| Domain | Endpoints | Access |
| :--- | :--- | :--- |
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/logout-all`, `GET /auth/me`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/verify-email` | Public (login/register/refresh/forgot/reset/verify) & Authenticated (`/auth/me`, `/auth/logout`, `/auth/logout-all`) |
| **Profile (Self)** | `GET /users/me`, `PUT /users/me`, `POST /users/me/avatar`, `PUT /users/me/password` | Authenticated (`MEMBER`, `ADMIN`, `SUPER_ADMIN`) |
| **Users (Admin)** | `GET /users`, `POST /users`, `GET /users/{id}`, `PUT /users/{id}`, `PATCH /users/{id}/role`, `PATCH /users/{id}/status`, `DELETE /users/{id}` | `ADMIN`, `SUPER_ADMIN` |
| **Sessions** | `GET /sessions`, `DELETE /sessions/{id}`, `POST /sessions/logout-others` | Authenticated (own sessions) |
| **Settings & Branding** | `GET /settings/public` (Public); `GET /settings/branding`, `PUT /settings/branding`, `POST /settings/logo`, `POST /settings/favicon`, `GET /settings/themes`, `PUT /settings/theme` | `GET /settings/public` is Public; branding/theme updates require `ADMIN` or `SUPER_ADMIN` |
| **Dashboard** | `GET /dashboard/overview`, `GET /dashboard/audit-logs` | Authenticated / Admin for audit logs & global metrics |

---

## 3. End-to-End Authentication & Session Lifecycle

1. **Passwords**: Hashed with `bcrypt`; never stored or logged in plaintext. Password changes require verifying the current password.
2. **Access Token**: Short-lived JWT containing user ID and session ID. Stored in frontend memory (not `localStorage` for refresh tokens).
3. **Refresh Token**: Long-lived cryptographically random token; only its hash is stored in `user_sessions`. Sent via `HttpOnly`, `Secure` (in prod), `SameSite=Lax` cookie.
   - **Rotation & Reuse Detection**: Every `POST /auth/refresh` rotates the refresh token. Reuse of an old token revokes the affected session.
   - **Frontend 401 Interceptor**: On `401`, trigger a single `POST /auth/refresh` call (deduplicating concurrent 401s), update the in-memory access token, and retry the original request once. If refresh fails, clear auth state and redirect to login.
4. **Multi-Session Support**: Each login creates an independent `user_sessions` record (`device_info`, `user_agent`, `ip_address`, `last_active`). Users can revoke a single session or log out of all other devices while keeping the current session active.
5. **Forgot / Reset Password**:
   - `POST /auth/forgot-password`: Stores token hash with 15-minute expiry, logs/sends reset link (dev console or local SMTP catcher), and always returns a generic response (no email enumeration).
   - `POST /auth/reset-password`: Validates hash, expiry, and single-use (`used_at is None`), updates password hash, invalidates prior reset tokens, and revokes existing sessions where appropriate.

---

## 4. Role-Based Access Control (RBAC) & Business Rules

### Roles
- **`SUPER_ADMIN`**: Full system access, manages `ADMIN` and `MEMBER` accounts, critical system config, branding, and audit logs.
- **`ADMIN`**: Views dashboard & audit logs, manages `MEMBER` accounts (create/edit/activate/deactivate/permitted role changes), updates global branding. **Cannot modify `SUPER_ADMIN` accounts.**
- **`MEMBER`**: Accesses personal dashboard, updates own profile/avatar/password, manages own sessions, sets personal theme (`light` | `dark` | `system`). Cannot update branding or manage other users.

### Core Business & Security Rules
- Public self-registration works only when `allow_registration` is enabled, always assigns `MEMBER`, and never allows role selection or `SUPER_ADMIN` self-escalation.
- Inactive users cannot log in; invalid login returns a generic error message.
- Apply rate limiting and brute-force protection on auth endpoints, configure CORS for trusted frontend origins, enforce CSRF protections for cookie-authenticated endpoints, and never log passwords or raw tokens.
- Record audit logs for login/logout, failed auth, user create/delete, role/status changes, branding updates, password changes, and session revocations.

---

## 5. File Uploads & Validation Alignment

- **Upload Endpoints**: `POST /users/me/avatar`, `POST /settings/logo`, `POST /settings/favicon`.
- **Dev Storage**: `backend/uploads/avatars/` and `backend/uploads/branding/` (store relative path or public URL in PostgreSQL; use S3-compatible storage in production).
- **Security Checks**: Validate extension, MIME type, and file signature (`JPEG`, `PNG`, `WebP`; sanitized `SVG` only where explicitly permitted for branding), enforce size limits, generate safe server-side filenames, prevent path traversal, and never store uploads in executable directories.
- **Validation Sync**: Frontend uses React Hook Form + Zod (`frontend/features/*`) for immediate UX feedback; backend Pydantic v2 validation remains authoritative.
