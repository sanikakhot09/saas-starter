# Database Migrations and Seeding

## 1. Alembic Configuration

Use Alembic with asynchronous SQLAlchemy.

Location:

`backend/alembic/`

## 2. Migration Rules

- Every database schema change requires a migration.
- Migrations must support upgrade and downgrade.
- Review generated migrations before applying.
- Never modify production database schemas manually.

## 3. Generate Migration

```bash
alembic revision --autogenerate -m "create users table"
```

## 4. Apply Migration

```bash
alembic upgrade head
```

## 5. Rollback Migration

```bash
alembic downgrade -1
```

## 6. Seeder

Seeder location:

`app/db/seed.py`

Run:

```bash
python -m app.db.seed
```

## 7. Default Data

### Roles
- SUPER_ADMIN
- ADMIN
- MEMBER

### Initial Accounts

- admin@example.com
- Two sample MEMBER accounts

Use environment-provided initial admin credentials rather than hardcoded production passwords.

## 8. Default System Settings

- Application Name
- Application Tagline
- Logo URL
- Favicon URL
- Footer Text
- Active Color Palette
- Registration Toggle
- Email Verification Toggle

## 9. Idempotency

The seeder must:
- Check existing roles.
- Check existing users.
- Check existing settings.
- Insert only missing records.
- Avoid duplicate records when executed repeatedly.

## 10. Important

Never reset or overwrite existing administrator passwords during normal seeding.