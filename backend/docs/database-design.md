# Backend Database Design

## 1. Database

Database: PostgreSQL

ORM: SQLAlchemy 2.0 Async

Driver: asyncpg

## 2. Database Tables

### roles
- id: UUID, Primary Key
- name: VARCHAR, Unique
- description: TEXT
- created_at: TIMESTAMP

Default roles:
- SUPER_ADMIN
- ADMIN
- MEMBER

### users
- id: UUID, Primary Key
- role_id: UUID, Foreign Key
- full_name: VARCHAR
- email: VARCHAR, Unique
- password_hash: VARCHAR
- avatar_url: VARCHAR, Nullable
- is_active: BOOLEAN
- is_verified: BOOLEAN
- created_at: TIMESTAMP
- updated_at: TIMESTAMP

### user_sessions
- id: UUID, Primary Key
- user_id: UUID, Foreign Key
- refresh_token_hash: VARCHAR
- device_info: TEXT
- user_agent: TEXT
- ip_address: VARCHAR
- last_active: TIMESTAMP
- expires_at: TIMESTAMP
- revoked_at: TIMESTAMP, Nullable
- created_at: TIMESTAMP

### password_reset_tokens
- id: UUID, Primary Key
- user_id: UUID, Foreign Key
- token_hash: VARCHAR
- expires_at: TIMESTAMP
- used_at: TIMESTAMP, Nullable
- created_at: TIMESTAMP

### email_verification_tokens
- id: UUID, Primary Key
- user_id: UUID, Foreign Key
- token_hash: VARCHAR
- expires_at: TIMESTAMP
- used_at: TIMESTAMP, Nullable
- created_at: TIMESTAMP

### system_settings
- id: UUID, Primary Key
- key: VARCHAR, Unique
- value: JSONB
- description: TEXT
- updated_by: UUID, Foreign Key
- updated_at: TIMESTAMP

Suggested setting keys:
- app_name
- app_tagline
- app_logo
- app_favicon
- footer_text
- active_theme
- custom_palettes
- allow_registration
- require_email_verification

### user_preferences
- id: UUID, Primary Key
- user_id: UUID, Foreign Key, Unique
- theme_mode: VARCHAR
- created_at: TIMESTAMP
- updated_at: TIMESTAMP

Theme modes:
- light
- dark
- system

### audit_logs
- id: UUID, Primary Key
- user_id: UUID, Nullable, Foreign Key
- action: VARCHAR
- entity_type: VARCHAR
- entity_id: VARCHAR
- details: JSONB
- ip_address: VARCHAR
- created_at: TIMESTAMP

## 3. Relationships

- One Role has many Users.
- One User has many Sessions.
- One User has many Password Reset Tokens.
- One User has many Email Verification Tokens.
- One User has one User Preference.
- One User can have many Audit Logs.

## 4. Database Constraints

- Email must be unique.
- Role name must be unique.
- Each user must have a valid role.
- Each user must have one preference record.
- Each system setting key must be unique.
- Token hashes must be stored instead of raw tokens.

## 5. Indexes

Recommended indexes:
- users.email
- users.role_id
- users.is_active
- user_sessions.user_id
- user_sessions.expires_at
- password_reset_tokens.token_hash
- audit_logs.created_at
- system_settings.key

## 6. Data Integrity

Use foreign keys, unique constraints, appropriate cascading rules, and database transactions.