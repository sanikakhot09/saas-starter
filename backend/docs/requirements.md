# Backend Requirements Documentation

## 1. Project Overview

The backend provides REST APIs for a reusable multi-user SaaS Starter Kit.

It manages authentication, authorization, user accounts, sessions, password recovery, application settings, dynamic branding, and dashboard metrics.

## 2. Technology Stack

- Python 3.11+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.0 (Async)
- asyncpg
- Alembic
- Pydantic v2
- JWT Authentication
- bcrypt password hashing
- Pytest
- pytest-asyncio

## 3. Core Modules

### Authentication
- User registration
- User login
- Access token generation
- Refresh token rotation
- User logout
- Logout from all other devices
- Forgot password
- Reset password
- Email verification

### User Management
- Create users
- View user details
- Update user profiles
- Change user roles
- Activate/deactivate accounts
- Search and paginate users
- Manage user sessions

### Role Management
- SUPER_ADMIN
- ADMIN
- MEMBER
- Role-based API authorization

### System Settings
- Application name
- Application tagline
- Logo URL
- Favicon URL
- Footer text
- Active theme
- Custom color palettes
- Registration toggle
- Email verification toggle

### Dashboard
- Total users
- Active sessions
- Current branding information
- Current theme
- Recent audit logs

## 4. Architecture Requirements

Follow a four-layer architecture:

1. API Layer: Handles HTTP requests and responses.
2. Service Layer: Contains business logic.
3. Repository Layer: Handles database operations.
4. Model and Schema Layer: Defines database models and API DTOs.

Routes must not contain direct SQL queries.

## 5. Database Requirements

- Use PostgreSQL.
- Use asynchronous SQLAlchemy.
- Use UUID primary keys.
- Use Alembic migrations.
- Use database constraints and indexes.
- Store passwords as secure hashes.
- Store refresh tokens securely as hashes.
- Maintain created_at and updated_at timestamps.

## 6. Development Standards

- Use type hints.
- Use Pydantic validation.
- Follow REST API conventions.
- Centralize exception handling.
- Use environment variables for secrets.
- Maintain automated tests.
- Use structured logging.

## 7. Expected Result

A reusable backend that can support multiple users, role-based access, configurable branding, authentication, and dashboard functionality.