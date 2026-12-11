from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.repositories import SettingsRepository

THEMES = ("corporate", "emerald", "synthwave", "cyberpunk", "dracula", "nord")
CUSTOM_THEMES = ("custom-1", "custom-2", "custom-3")
DEFAULT_BRANDING = {
    "app_name": "SaaS Starter",
    "app_tagline": "A calm, capable workspace for your team.",
    "app_logo": None,
    "app_favicon": None,
    "footer_text": "Built for teams that do more.",
    "active_theme": "corporate",
    "custom_palettes": [
        {"name": "Ocean", "primary": "#2563eb", "secondary": "#14b8a6", "accent": "#f59e0b"},
        {"name": "Forest", "primary": "#15803d", "secondary": "#65a30d", "accent": "#d97706"},
        {"name": "Violet", "primary": "#7c3aed", "secondary": "#db2777", "accent": "#0891b2"},
    ],
    "allow_registration": True,
}


class SettingsService:
    def __init__(self, session: AsyncSession):
        self.repository = SettingsRepository(session)

    async def public_settings(self) -> dict:
        stored = await self.repository.values()
        stored.pop("require_email_verification", None)
        return {**DEFAULT_BRANDING, **stored}

    async def update_branding(self, values: dict, user_id: UUID) -> dict:
        active_theme = values["active_theme"]
        if active_theme not in THEMES and active_theme not in CUSTOM_THEMES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unsupported theme")
        palettes = values.get("custom_palettes", [])
        if len(palettes) > 3 or any(
            not all(isinstance(palette.get(key), str) for key in ("name", "primary", "secondary", "accent"))
            for palette in palettes
        ):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid custom palette")
        if active_theme in CUSTOM_THEMES and int(active_theme[-1]) > len(palettes):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Select a configured custom palette")
        for color in (palette[key] for palette in palettes for key in ("primary", "secondary", "accent")):
            if len(color) != 7 or not color.startswith("#") or any(c not in "0123456789abcdefABCDEF" for c in color[1:]):
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Palette colors must be hex values")
        for key, value in values.items():
            await self.repository.set(key, value, user_id)
        await self.repository.audit(user_id=user_id, action="branding.updated", entity_type="settings")
        await self.repository.session.commit()
        return await self.public_settings()

    async def update_theme(self, theme: str, palettes: list[dict], user_id: UUID) -> dict:
        current = await self.public_settings()
        current["active_theme"] = theme
        current["custom_palettes"] = palettes
        return await self.update_branding(current, user_id)
