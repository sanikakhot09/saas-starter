# Testing, Environment & Deployment Guide

## 1. Backend Testing (`backend/tests/`)

- **Stack**: `pytest`, `pytest-asyncio`, `httpx`, and an isolated test PostgreSQL database (never run destructive tests against production).
- **Required Coverage**:
  1. **Auth Lifecycle**: Register, verify email, reject login before verification, login, invalid password, duplicate email, access token validation, refresh token rotation & reuse rejection, logout, logout from other devices.
  2. **Password Recovery**: Forgot password generic response, valid reset token, expired token (`400`), already-used token (`400`), invalid token.
  3. **RBAC**: `MEMBER` receives `403 Forbidden` on dashboard overview, branding updates, or deleting another user; `ADMIN` manages permitted users but cannot modify protected `SUPER_ADMIN` accounts.
  4. **Active Sessions**: Dashboard's signed-in user's session count matches their session list and excludes expired or revoked sessions.
  5. **Audit Logs**: Only `SUPER_ADMIN` can clear audit logs; the endpoint removes existing entries and leaves an `audit_logs.cleared` record with the deletion count.
  6. **Seeder Idempotency**: Running `python -m app.db.seed` twice creates roles, initial admin, and default settings without duplicates or overwriting existing admin passwords.
  7. **Branding**: Update app name, logo, global theme, custom palettes, and verify `GET /settings/public`.

### Commands (from `backend/`)
```bash
pytest -v
pytest tests/test_auth.py -v
pytest --cov=app
```

---

## 2. Frontend Verification (`frontend/`)

- **Suggested Tools**: Vitest, React Testing Library, Playwright, plus Next.js lint/build checks.
- **Required Verification**:
  1. **Auth & Routing**: Login/register Zod validation, token refresh on `401`, protected route redirects, role-based access & navigation hiding.
  2. **Branding & Themes**: Update app name/logo/favicon/palette in Branding Settings, verify Login & Dashboard update immediately, and confirm persistence after a hard browser refresh (no theme flicker across 6 built-in + 3 custom presets + Light/Dark/System modes).
  3. **Multi-Session & User Management**: Two separate browsers maintain independent sessions; search, pagination, create user, role change, and activation toggle work properly.
  4. **Responsive Layout**: Verify Desktop, Tablet, and Mobile views.

### Commands (from `frontend/`)
```bash
npm run lint
npm run build
npm run test
```

---

## 3. Environment Variables & Cloud / Production Checklist

- **Never commit `.env`**; keep `backend/.env.example` and `frontend/.env.example` up to date.
- **Backend Env Essentials**: PostgreSQL async connection string, strong JWT secret, token expiry settings, CORS allowed frontend origins, initial seed admin credentials, SMTP/dev email settings, and upload/S3 config.
- **Frontend Env Essentials**: `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` (or deployed HTTPS API URL).
- **Verification Email Delivery**: Configure the backend `.env` with a real SMTP server. For Gmail, use `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_STARTTLS=true`, the Gmail address for `SMTP_USERNAME` and `SMTP_FROM_EMAIL`, and a Google App Password for `SMTP_PASSWORD` (not the normal account password). Set `VERIFICATION_LINK_BASE_URL` to the frontend's `/auth/verify-email` URL; the default localhost URL is only suitable for local development. Start the backend from `backend/` so its `.env` file is loaded.
  - If `SMTP_HOST` is unset in development, verification links are logged in the backend console instead of being emailed. If it is set to a placeholder or invalid host, the SMTP sender is selected and email delivery will fail; it does not fall back to console delivery.
- The included auth request limiter is process-local. Configure a shared Redis/gateway limiter before deploying multiple API workers or instances.
- **Production / Cloud Hardening**:
  - Serve both frontend and backend over **HTTPS** with `HttpOnly`, `Secure`, `SameSite=Lax` refresh cookies and strict CORS origins.
  - Move local `backend/uploads/` storage to S3-compatible object storage when deploying across stateless/cloud instances.
  - Run `alembic upgrade head` in deployment pipelines before starting `uvicorn` workers; never alter production database schemas manually.
  - Enable structured logging with sensitive-field scrubbing (never log passwords, reset tokens, or raw refresh tokens).
