import io
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.dependencies import require_role
from app.core.interfaces.storage import FileStorage
from app.core.providers.local_storage import LocalFileStorage
from app.core.responses import success
from app.db.session import get_db
from app.modules.settings.schemas import BrandingUpdate, ThemeUpdate
from app.modules.settings.services import DEFAULT_BRANDING, THEMES, SettingsService
from app.modules.users.models import User

router = APIRouter(prefix="/settings", tags=["settings"])
admin_access = require_role("ADMIN", "SUPER_ADMIN")


@router.get("/public")
async def public_settings(session: AsyncSession = Depends(get_db)):
    return success(await SettingsService(session).public_settings())


@router.get("/branding")
async def get_branding(
    user: User = Depends(admin_access), session: AsyncSession = Depends(get_db)
):
    return success(await SettingsService(session).public_settings())


@router.put("/branding")
async def update_branding(
    payload: BrandingUpdate,
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    return success(
        await SettingsService(session).update_branding(payload.model_dump(), user.id),
        "Branding saved",
    )


@router.get("/themes")
async def get_themes(
    user: User = Depends(admin_access), session: AsyncSession = Depends(get_db)
):
    settings = await SettingsService(session).public_settings()
    return success({"built_in": list(THEMES), "custom_palettes": settings["custom_palettes"]})


@router.put("/theme")
async def set_theme(
    payload: ThemeUpdate,
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    result = await SettingsService(session).update_theme(
        payload.active_theme, payload.custom_palettes, user.id
    )
    return success(result, "Theme saved")


async def _store_image(file: UploadFile, folder: str) -> str:
    content = await file.read(get_settings().max_upload_bytes + 1)
    if len(content) > get_settings().max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Image exceeds the 5 MB limit")
    try:
        image = Image.open(io.BytesIO(content))
        if image.format not in {"JPEG", "PNG", "WEBP", "ICO"}:
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Use a JPEG, PNG, WebP, or ICO image")
        image.verify()
        extension = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "ICO": "ico"}[image.format]
    except UnidentifiedImageError as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Invalid image file") from exc
    return await LocalFileStorage().save(
        content=content, destination_path=f"branding/{folder}-{uuid4().hex}.{extension}",
        content_type=file.content_type or "",
    )


@router.post("/logo")
async def upload_logo(
    file: UploadFile = File(...),
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    path = await _store_image(file, "logo")
    service = SettingsService(session)
    values = await service.public_settings()
    previous_path = values["app_logo"]
    values["app_logo"] = path
    await service.update_branding(values, user.id)
    if isinstance(previous_path, str):
        await LocalFileStorage().delete(previous_path)
    return success({"app_logo": path}, "Logo uploaded")


@router.post("/favicon")
async def upload_favicon(
    file: UploadFile = File(...),
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    path = await _store_image(file, "favicon")
    service = SettingsService(session)
    values = await service.public_settings()
    previous_path = values["app_favicon"]
    values["app_favicon"] = path
    await service.update_branding(values, user.id)
    if isinstance(previous_path, str):
        await LocalFileStorage().delete(previous_path)
    return success({"app_favicon": path}, "Favicon uploaded")


@router.delete("/logo")
async def delete_logo(
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    service = SettingsService(session)
    values = await service.public_settings()
    previous_path = values["app_logo"]
    values["app_logo"] = None
    await service.update_branding(values, user.id)
    if isinstance(previous_path, str):
        await LocalFileStorage().delete(previous_path)
    return success({"app_logo": None}, "Logo deleted")


@router.delete("/favicon")
async def delete_favicon(
    user: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    service = SettingsService(session)
    values = await service.public_settings()
    previous_path = values["app_favicon"]
    values["app_favicon"] = None
    await service.update_branding(values, user.id)
    if isinstance(previous_path, str):
        await LocalFileStorage().delete(previous_path)
    return success({"app_favicon": None}, "Favicon deleted")
