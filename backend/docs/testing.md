# Backend Testing Documentation

## 1. Testing Stack

- pytest
- pytest-asyncio
- httpx
- Test PostgreSQL database

## 2. Authentication Tests

- Registration.
- Login.
- Invalid password.
- Duplicate email.
- Access token validation.
- Refresh token rotation.
- Logout.
- Logout from other devices.

## 3. Password Recovery Tests

- Forgot password.
- Valid reset token.
- Expired reset token.
- Already-used reset token.
- Invalid reset token.
- Reset password confirmation mismatch.
- Unknown email gets the same forgot-password response as a registered email.

## 4. RBAC Tests

- MEMBER cannot update branding.
- MEMBER cannot delete another user.
- ADMIN can manage permitted users.
- ADMIN cannot manage protected SUPER_ADMIN accounts.

## 5. Seeder Tests

- Roles are created.
- Initial administrator is created.
- Default settings are created.
- Running the seeder twice creates no duplicates.

## 6. Branding Tests

- Update application name.
- Update logo.
- Change global theme.
- Update custom palettes.
- Verify public settings response.

## 7. Execution

```bash
pytest -v
```

```bash
pytest tests/test_auth.py -v
```

```bash
pytest --cov=app
```

## 8. Test Environment

Use a separate test database and never execute destructive test operations against production data.