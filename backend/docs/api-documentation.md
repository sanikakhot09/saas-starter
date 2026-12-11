# Backend API Documentation

## 1. API Configuration

Base URL:

`http://localhost:8000/api/v1`

API Documentation:
- `/docs`
- `/redoc`

## 2. Authentication APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register user |
| POST | /auth/login | Login user |
| POST | /auth/forgot-password | Send a reset link to the registered email |
| POST | /auth/refresh | Refresh access token |
| POST | /auth/logout | Logout current session |
| POST | /auth/logout-all | Logout all sessions |
| GET  | /auth/me | Get logged-in user |
| POST | /auth/users | Create member publicly or create account with admin auth |
| GET | /auth/users/{id} | Get user details (admin only) |
| POST | /auth/reset-password | Reset password |
| POST | /auth/verify-email | Verify email |

## 3. User APIs

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /users/me | Get own profile |
| PUT | /users/me | Update own profile |
| POST | /users/me/avatar | Upload avatar |
| PUT | /users/me/password | Change password |
| GET | /users | List users |
| PUT | /users/{id} | Update user |
| PATCH | /users/{id}/role | Change user role |
| PATCH | /users/{id}/status | Activate/deactivate user |
| DELETE | /users/{id} | Delete user |

## 4. Session APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | /sessions | Get active sessions |
| DELETE | /sessions/{id} | Revoke session |
| POST | /sessions/logout-others | Revoke other sessions |

## 5. Settings and Branding APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | /settings/public | Get public branding |
| GET | /settings/branding | Get branding settings |
| PUT | /settings/branding | Update branding |
| POST | /settings/logo | Upload logo |
| POST | /settings/favicon | Upload favicon |
| GET | /settings/themes | Get available themes |
| PUT | /settings/theme | Update global theme |

## 6. Dashboard APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | /dashboard/overview | Get dashboard metrics |
| GET | /dashboard/audit-logs | Get recent audit logs |

## 7. Authorization

Public:
- Register (when enabled)
- Login
- Refresh
- Forgot password
- Reset password
- Public settings

Authenticated:
- Own profile
- Own sessions
- Change own password

ADMIN:
- User management
- Global branding
- Dashboard metrics
- Audit logs

SUPER_ADMIN:
- All administrative operations
- Super-admin management
- Critical system configuration

## 8. Response Standards

Success response:

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {}
}
```

Error response:

```json
{
  "success": false,
  "message": "Validation failed",
  "errors": []
}
```

## 9. HTTP Status Codes

- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 409: Conflict
- 422: Validation Error
- 500: Internal Server Error