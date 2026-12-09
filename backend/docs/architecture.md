# Backend Architecture Documentation

## 1. Architecture Overview

The backend follows a layered architecture using FastAPI and asynchronous SQLAlchemy.

Request flow:

Client → API Router → Service → Repository → Database

Response flow:

Database → Repository → Service → API Router → Client

## 2. API Layer

Location: `app/api/v1/`

Responsibilities:
- Define API endpoints.
- Validate request data.
- Inject dependencies.
- Call service methods.
- Return HTTP responses.
- Handle status codes.

Files:
- auth.py
- users.py
- settings.py
- dashboard.py
- sessions.py

## 3. Service Layer

Location: `app/services/`

Responsibilities:
- Authentication business logic.
- Password reset workflows.
- User management.
- Session management.
- Branding configuration.
- Dashboard calculations.
- Audit logging.

Services must not contain HTTP-specific response handling.

## 4. Repository Layer

Location: `app/repositories/`

Responsibilities:
- Database queries.
- CRUD operations.
- Filtering.
- Searching.
- Pagination.
- Database record retrieval.

Implement a generic BaseRepository using SQLAlchemy 2.0 async sessions.

## 5. Models Layer

Location: `app/models/`

Contains SQLAlchemy models:

- User
- Role
- UserSession
- PasswordResetToken
- EmailVerificationToken
- SystemSetting
- AuditLog
- UserPreference

## 6. Schemas Layer

Location: `app/schemas/`

Contains Pydantic v2 schemas for:

- Authentication
- Users
- Roles
- Sessions
- Settings
- Branding
- Dashboard
- Common pagination

## 7. Core Layer

Location: `app/core/`

Contains:
- Application configuration.
- Security utilities.
- JWT management.
- Password hashing.
- Authorization dependencies.
- Exception handling.
- Logging configuration.

## 8. Database Layer

Location: `app/db/`

Contains:
- Async database engine.
- Async session factory.
- Declarative base.
- Database seeder.

## 9. Dependency Rules

- API depends on services.
- Services depend on repositories.
- Repositories depend on database sessions and models.
- Schemas define data exchange.
- Core provides shared infrastructure.

Avoid circular imports.