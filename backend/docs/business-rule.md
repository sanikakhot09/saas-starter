# Backend Business Rules

## 1. Registration

- Registration is allowed only when the global registration toggle is enabled.
- Email addresses must be unique.
- New users receive the MEMBER role.
- Users cannot select their own role during registration.
- Passwords must satisfy security validation.

## 2. Login

- Inactive users cannot log in.
- Invalid credentials must return a generic error.
- Session creation must be recorded.
- Each browser/device has an independent session.

## 3. Session Management

- Refresh tokens must be rotated.
- Revoked sessions cannot refresh access.
- Expired sessions must be rejected.
- Logout from other devices must preserve the current session.

## 4. Password Recovery

- Send reset links only to the registered email address and use a generic response for unknown addresses.
- Reset tokens expire after 15 minutes.
- Tokens are single-use.
- Store token hashes.
- Password reset must invalidate previous reset tokens.
- New password and confirmation must match.

## 5. User Management

- Email addresses cannot be duplicated.
- Only permitted roles can be assigned.
- Users cannot deactivate protected system accounts.
- Prevent unauthorized self-role escalation.

## 6. Global Branding

- Only authorized administrators can update branding.
- Global theme changes apply to all users.
- Public branding settings must not expose sensitive configuration.
- Theme changes must be persisted in PostgreSQL.

## 7. User Preferences

- Personal theme mode supports light, dark, and system.
- Personal theme mode must not modify the global brand palette.

## 8. Audit Logging

Record important operations:
- Login and logout.
- Failed authentication events.
- User creation and deletion.
- Role changes.
- Account activation changes.
- Branding updates.
- Password changes.
- Session revocation.