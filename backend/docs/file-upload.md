# Backend File Upload Documentation

## 1. Purpose

Manage user avatars, application logos, and favicons.

## 2. Upload Locations

Development:

`backend/uploads/avatars/`

`backend/uploads/branding/`

## 3. Supported Files

- JPEG
- PNG
- WebP
- SVG only when safely sanitized and explicitly supported for branding

## 4. Upload Validation

- Validate MIME type and file signature.
- Enforce file-size limits.
- Generate unique filenames.
- Prevent path traversal.
- Do not execute uploaded files.

## 5. API Endpoints

- POST /users/me/avatar
- POST /settings/logo
- POST /settings/favicon

## 6. Storage

Store the relative file path or public URL in PostgreSQL.

## 7. Production

Use S3-compatible object storage or another managed file-storage service when required.