import io
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.dependencies import get_current_user, require_role
from app.core.interfaces.storage import FileStorage
from app.core.providers.local_storage import LocalFileStorage
from app.core.responses import success
from app.db.session import get_db
from app.modules.sessions.repositories import SessionRepository
from app.modules.settings.repositories import SettingsRepository
from app.modules.users.models import User
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import (
    AdminUserUpdate, PasswordChange, RoleUpdate, StatusUpdate,
    ThemePreferenceUpdate, UserUpdate,
)
from app.modules.users.services import UserService

router = APIRouter(prefix="/users", tags=["users"])
admin_access = require_role("ADMIN", "SUPER_ADMIN")


def _user_data(user: User) -> dict:
    return {
        "id": str(user.id), "username": user.username, "full_name": user.full_name, "email": user.email,
        "role": user.role, "avatar_url": user.avatar_url,
        "is_active": user.is_active, "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat(),
    }


@router.get("/me")
async def profile(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    preference = await UserRepository(session).get_preference(user.username)
    return success({"user": _user_data(user), "theme_mode": preference.theme_mode if preference else "system"})


@router.put("/me")
async def update_profile(
    payload: UserUpdate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    values = payload.model_dump(exclude_unset=True)
    if "email" in values:
        existing = await UserRepository(session).get_by_email(str(values["email"]))
        if existing and existing.id != user.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
        user.email = str(values["email"]).lower()
        user.is_verified = False
    if "full_name" in values and values["full_name"] is not None:
        user.full_name = values["full_name"].strip()
    await SettingsRepository(session).audit(user_id=user.id, action="user.profile_updated")
    await session.commit()
    return success({"user": _user_data(user)}, "Profile updated")


@router.put("/me/password")
async def change_password(
    payload: PasswordChange, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    await UserService(session).change_password(user, payload.current_password, payload.new_password)
    return success(message="Password updated")


@router.put("/me/theme")
async def update_theme(
    payload: ThemePreferenceUpdate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    theme = await UserService(session).set_theme(user, payload.theme_mode)
    return success({"theme_mode": theme})


@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    content = await file.read(get_settings().max_upload_bytes + 1)
    if len(content) > get_settings().max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Avatar exceeds the 5 MB limit")
    try:
        image = Image.open(io.BytesIO(content))
        if image.format not in {"JPEG", "PNG", "WEBP"}:
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Use a JPEG, PNG, or WebP image")
        image.verify()
    except UnidentifiedImageError as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Invalid image file") from exc
    ext = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}[image.format]
    storage: FileStorage = LocalFileStorage()
    stored_url = await storage.save(
        content=content, destination_path=f"avatars/{uuid4().hex}.{ext}", content_type=file.content_type or ""
    )
    await UserService(session).set_avatar(user, stored_url, storage)
    return success({"avatar_url": stored_url}, "Avatar updated")


@router.delete("/me/avatar")
async def delete_avatar(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await UserService(session).delete_avatar(user, LocalFileStorage())
    return success({"avatar_url": None}, "Avatar deleted")


@router.get("")
async def list_users(
    search: str = Query(default="", max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    users, total = await UserRepository(session).list(
        search=search, offset=(page - 1) * page_size, limit=page_size,
        exclude_roles=("SUPER_ADMIN", "ADMIN") if actor.role == "ADMIN" else (),
    )
    return success({"items": [_user_data(item) for item in users], "total": total, "page": page, "page_size": page_size})


@router.put("/{user_id}")
async def update_user(
    user_id: UUID, payload: AdminUserUpdate,
    actor: User = Depends(admin_access), session: AsyncSession = Depends(get_db),
):
    target = await UserRepository(session).get(user_id)
    if target is None or (actor.role == "ADMIN" and target.role != "MEMBER"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    values = payload.model_dump(exclude_unset=True)
    if "email" in values and values["email"]:
        existing = await UserRepository(session).get_by_email(str(values["email"]))
        if existing and existing.id != target.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
        target.email = str(values["email"]).lower()
    if values.get("full_name") is not None:
        target.full_name = values["full_name"].strip()
    if values.get("is_active") is not None:
        target.is_active = values["is_active"]
    await SettingsRepository(session).audit(user_id=actor.id, action="user.updated", entity_type="user", entity_id=str(target.id))
    await session.commit()
    return success({"user": _user_data(target)}, "User updated")


@router.patch("/{user_id}/role")
async def update_role(
    user_id: UUID, payload: RoleUpdate,
    actor: User = Depends(admin_access), session: AsyncSession = Depends(get_db),
):
    target = await UserRepository(session).get(user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    updated = await UserService(session).update_role(target, payload.role, actor)
    return success({"user": _user_data(updated)}, "Role updated")


@router.patch("/{user_id}/status")
async def update_status(
    user_id: UUID, payload: StatusUpdate,
    actor: User = Depends(admin_access), session: AsyncSession = Depends(get_db),
):
    target = await UserRepository(session).get(user_id)
    if target is None or target.role == "SUPER_ADMIN" or (
        actor.role == "ADMIN" and target.role != "MEMBER"
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    target.is_active = payload.is_active
    await SettingsRepository(session).audit(user_id=actor.id, action="user.status_changed", entity_type="user", entity_id=str(target.id))
    await session.commit()
    return success({"user": _user_data(target)}, "Status updated")


@router.delete("/{user_id}")
async def delete_user(user_id: UUID, actor: User = Depends(admin_access), session: AsyncSession = Depends(get_db)):
    target = await UserRepository(session).get(user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    await UserService(session).delete_user(target, actor)
    return success(message="User deleted")
