# Role-Based Access Control Documentation

## 1. Roles

### SUPER_ADMIN
- Full system access.
- Manage administrators.
- Manage members.
- Manage global settings.
- Manage branding.
- Access audit logs.
- Manage system configuration.

### ADMIN
- View dashboard.
- Manage standard users.
- Activate/deactivate members.
- Change member roles within permitted limits.
- Update global branding.
- View audit logs.

### MEMBER
- Access personal dashboard.
- View and update own profile.
- Change own password.
- Manage own sessions.
- Change personal theme preference.

## 2. Authorization Rules

- Every protected API must validate authentication.
- Admin operations must validate roles.
- Members cannot update global branding.
- Members cannot manage other users.
- Admins cannot modify SUPER_ADMIN accounts.
- Users cannot assign themselves higher privileges.
- SUPER_ADMIN privileges must not be assigned through public registration.

## 3. Implementation

Use reusable FastAPI dependencies:

`get_current_user`

`require_role("ADMIN")`

`require_role("SUPER_ADMIN")`

Validate authorization on the backend, not only in the frontend.

## 4. Frontend Coordination

Frontend route guards improve navigation and user experience but are not a replacement for backend authorization.