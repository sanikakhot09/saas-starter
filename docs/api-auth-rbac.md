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
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh/{tab_id}` (plus legacy `POST /auth/refresh`), `POST /auth/logout`, `POST /auth/logout-all`, `GET /auth/me`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/verify-email`, `POST /auth/users`, `GET /auth/users/{id}` | Public member creation and password-reset requests; authentication required to create admins; admin required for user details |
| **Profile (Self)** | `GET /users/me`, `PUT /users/me`, `POST /users/me/avatar`, `DELETE /users/me/avatar`, `PUT /users/me/password` | Authenticated (`MEMBER`, `ADMIN`, `SUPER_ADMIN`) |
| **Users (Admin)** | `GET /users`, `PUT /users/{id}`, `PATCH /users/{id}/role`, `PATCH /users/{id}/status`, `DELETE /users/{id}` | `ADMIN`, `SUPER_ADMIN` |
| **Sessions** | `GET /sessions`, `DELETE /sessions/{id}`, `POST /sessions/logout-others` | Authenticated (own sessions) |
| **Settings & Branding** | `GET /settings/public` (Public); `GET /settings/branding`, `PUT /settings/branding`, `POST /settings/logo`, `DELETE /settings/logo`, `POST /settings/favicon`, `DELETE /settings/favicon`, `GET /settings/themes`, `PUT /settings/theme` | `GET /settings/public` is Public; branding/theme updates require `ADMIN` or `SUPER_ADMIN` |
| **Dashboard** | `GET /dashboard/overview`, `GET /dashboard/audit-logs`, `DELETE /dashboard/audit-logs` | Read: `ADMIN`, `SUPER_ADMIN`; clear: `SUPER_ADMIN` |
| **Roles** | `GET /roles`, `GET /roles/dropdown`, `POST /roles`, `PATCH /roles/{role_id}`, `DELETE /roles/{role_id}` | Listing/dropdown: `ADMIN`, `SUPER_ADMIN`; mutations: `SUPER_ADMIN` |

---

## 3. End-to-End Authentication & Session Lifecycle

1. **Passwords**: Hashed with `bcrypt`; never stored or logged in plaintext. Password changes require verifying the current password.
2. **Access Token**: Short-lived JWT containing user ID and session ID. Stored in frontend memory, not browser persistent storage.
3. **Refresh Token**: Long-lived signed token distinct from the access token; only hashes are stored in `user_sessions` and `refresh_token_records`. Returned alongside the access token and also set via an `HttpOnly`, `Secure` (in prod), `SameSite=Lax` cookie. The frontend uses a per-tab cookie, selected using a non-secret tab ID in `sessionStorage`, so different accounts can remain signed in in separate tabs. The raw refresh token is never persisted in browser storage.
   - **Rotation & Reuse Detection**: Every `POST /auth/refresh` rotates the refresh token. Reuse of a previously used token revokes the affected session.
   - **Frontend 401 Interceptor**: On `401`, trigger a single `POST /auth/refresh` call (deduplicating concurrent 401s), update the in-memory access token, and retry the original request once. If refresh fails, clear auth state and redirect to login.
4. **Multi-Session Support**: Each login creates an independent `user_sessions` record (`device_info`, `user_agent`, `ip_address`, `last_active`). Users can revoke a single session or call `POST /sessions/logout-others` to revoke other devices while keeping the current session active. `POST /auth/logout-all` revokes every session, including the current one.
5. **Email Verification**:
   - `POST /auth/register` always sends a 15-minute, single-use verification link and a copyable verification token before public self-registered members can sign in. In development without SMTP, both are logged by the console email provider.
   - `ADMIN` and `SUPER_ADMIN` accounts may sign in without email verification. Accounts created by an administrator are marked verified; if an unverified member is promoted to an admin role, the role-based exemption applies.
   - `POST /auth/verify-email` accepts the link token, marks the account verified, and rejects expired or already-used tokens. The frontend then redirects to login and confirms that registration succeeded. Publicly registered members cannot sign in until verification.
6. **Password Reset**:
   - `POST /auth/forgot-password` accepts an email and sends a 15-minute, single-use reset link to the registered address when the account exists. It returns the same response for known and unknown emails.
   - The reset form requires a new password and confirmation; both frontend and API reject mismatches. Only the token hash is stored in PostgreSQL.
   - `POST /auth/reset-password`: Validates the token, expiry, and single-use (`used_at is None`), updates the password hash, invalidates outstanding reset tokens, and revokes existing sessions.

---

## 4. Role-Based Access Control (RBAC) & Business Rules

### Roles
- **`SUPER_ADMIN`**: Full system access, manages `ADMIN` and `MEMBER` accounts, critical system config, branding, and audit logs.
- **`ADMIN`**: Views dashboard & audit logs, creates `MEMBER` accounts, deactivates/reactivates or deletes members, and updates global branding. The user-management panel does not offer role-change or password-reset-link controls to admins. **Cannot modify `ADMIN` or `SUPER_ADMIN` accounts.**
- **`MEMBER`**: Updates own profile/avatar/password, manages own sessions, and sets personal theme (`light` | `dark` | `system`). Cannot access the global dashboard overview, update branding, or manage other users.

### Core Business & Security Rules
- `POST /auth/register` accepts `full_name`, `email`, `password`, and `confirm_password`. The API rejects mismatches and uses the confirmation only for validation; it is never stored.
- Newly set account passwords require at least 8 characters for registration, admin-created accounts, password reset, and password change.
- Audit-log responses include `user_name` for display; their `user_id` is the actor's username, matching the database foreign key.
- Public self-registration works only when `allow_registration` is enabled, always assigns `MEMBER`, and never allows role selection or `SUPER_ADMIN` self-escalation.
- Role management supports custom role records, but authorization policies currently recognize only `SUPER_ADMIN`, `ADMIN`, and `MEMBER`. Built-in roles cannot be changed or deleted; custom roles assigned to users cannot be renamed or deleted.
- `GET /roles/dropdown` returns assignable options as `{ "value": role_name, "label": display_name }`, including custom roles but excluding `SUPER_ADMIN`.
- Password-reset requests use a generic response to avoid revealing whether an email address has an account.
- User responses include a stable username generated from the normalized display name; duplicate names receive a numeric suffix. UUID `id` remains the authentication and route identifier. User-reference columns in preferences, sessions, reset/verification tokens, audit logs, and setting attribution store usernames.
- `POST /auth/users` accepts `username`, `email`, `password`, and optional `isadmin` (default `false`). The input `username` is the display name (`full_name`) used to generate the account's stable username; email remains the login identifier. Without authentication, only MEMBER accounts can be created. Authenticated ADMIN/SUPER_ADMIN users may create members; only a SUPER_ADMIN can set `isadmin: true` to assign the ADMIN role. `GET /auth/users/{id}` requires ADMIN/SUPER_ADMIN; ADMIN users can view MEMBER details only.
- Inactive users cannot log in; incorrect passwords return a generic error. Login with an unregistered email prompts the user to register first.
- Auth routes have in-process per-IP request limits. For multi-worker or multi-instance production deployments, replace this with a shared rate-limit store. Configure CORS for trusted frontend origins, keep cookie-authenticated refresh requests same-site, and never log passwords or raw tokens.
- Record audit logs for login/logout, failed auth, user create/delete, role/status changes, branding updates, password changes, and session revocations.
- `DELETE /dashboard/audit-logs` is restricted to `SUPER_ADMIN`. It deletes existing audit entries and records `audit_logs.cleared` with the number deleted so the clearing action remains auditable.

---

## 5. File Uploads & Validation Alignment

- **Upload Endpoints**: `POST /users/me/avatar`, `POST /settings/logo`, `POST /settings/favicon`.
- **Brand Asset Management**: Uploading a logo or favicon replaces the previous asset and removes the old local file. `DELETE /settings/logo` and `DELETE /settings/favicon` clear their setting and remove the stored file.
- **Dev Storage**: `backend/uploads/avatars/` and `backend/uploads/branding/` (store relative path or public URL in PostgreSQL; use S3-compatible storage in production).
- **Security Checks**: Validate extension, MIME type, and file signature (`JPEG`, `PNG`, `WebP`; sanitized `SVG` only where explicitly permitted for branding), enforce size limits, generate safe server-side filenames, prevent path traversal, and never store uploads in executable directories.
- **Validation Sync**: Frontend uses React Hook Form + Zod (`frontend/features/*`) for immediate UX feedback; backend Pydantic v2 validation remains authoritative.
