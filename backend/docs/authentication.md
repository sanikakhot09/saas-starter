# Backend Authentication Documentation

## 1. Authentication Strategy

Use JWT-based authentication with access tokens and refresh tokens.

## 2. Password Security

- Hash passwords using bcrypt.
- Never store plain-text passwords.
- Verify current password before changing it.
- Enforce password validation policies.

## 3. Access Token

- Short-lived JWT.
- Contains user ID and session ID.
- Used to access protected APIs.
- Validated on every authenticated request.

## 4. Refresh Token

- Long-lived random token.
- Store only its hash in the database.
- Use an HttpOnly, Secure, SameSite=Lax cookie in production.
- Rotate refresh tokens on successful refresh.
- Detect token reuse and revoke the affected session.

## 5. Login Workflow

1. Receive email and password.
2. Find user by email.
3. Verify password hash.
4. Check account status.
5. Require email verification for public self-registered accounts.
6. Create a user session.
7. Generate access and refresh tokens.
8. Return access token and set refresh cookie.

## 6. Logout Workflow

1. Identify current session.
2. Revoke the session.
3. Invalidate refresh token.
4. Clear refresh cookie.

## 7. Forgot Password

1. Receive email.
2. Generate secure random token.
3. Store token hash.
4. Set 15-minute expiry.
5. Send reset link.
6. Return a generic response to avoid revealing whether the email exists.

## 8. Reset Password

1. Receive reset token and new password.
2. Hash the supplied token.
3. Verify token existence and expiry.
4. Reject previously used tokens.
5. Update password hash.
6. Mark token as used.
7. Revoke existing sessions where appropriate.

## 9. Session Management

Users can:
- View active sessions.
- See device information.
- See last active time.
- Revoke individual sessions.
- Log out from other devices.