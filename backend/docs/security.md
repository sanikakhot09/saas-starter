# Backend Security Documentation

## 1. Authentication Security

- Use bcrypt password hashing.
- Use short-lived access tokens.
- Use rotating refresh tokens.
- Store refresh token hashes.
- Store reset token hashes.
- Use cryptographically secure random tokens.

## 2. API Security

- Validate all request data.
- Use role-based authorization.
- Apply rate limits to authentication endpoints.
- Configure CORS for trusted frontend origins.
- Use HTTPS in production.
- Protect against brute-force login attempts.

## 3. Cookie Security

Production refresh cookie:
- HttpOnly: true
- Secure: true
- SameSite: Lax
- Path: appropriate authentication path

Implement CSRF protection where cookie-based authentication is used.

## 4. File Upload Security

- Validate file extensions and MIME types.
- Enforce upload size limits.
- Generate safe server-side filenames.
- Store uploads outside executable directories.
- Never trust the original filename.
- Restrict allowed file types.

## 5. Environment Security

- Keep secrets in environment variables.
- Never commit `.env`.
- Use strong JWT secrets.
- Separate development and production configurations.

## 6. Authorization

- Enforce authorization in backend services and API dependencies.
- Prevent privilege escalation.
- Protect super-admin accounts.
- Record sensitive administrative operations.

## 7. Logging

- Never log passwords.
- Never log raw refresh tokens.
- Never log password reset tokens.
- Avoid exposing sensitive personal information.