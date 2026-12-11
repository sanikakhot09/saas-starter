from pydantic import BaseModel, Field


class BrandingUpdate(BaseModel):
    app_name: str = Field(min_length=1, max_length=100)
    app_tagline: str = Field(default="", max_length=200)
    app_logo: str | None = None
    app_favicon: str | None = None
    footer_text: str = Field(default="", max_length=300)
    active_theme: str
    custom_palettes: list[dict[str, str]] = Field(default_factory=list, max_length=3)
    allow_registration: bool


class ThemeUpdate(BaseModel):
    active_theme: str
    custom_palettes: list[dict[str, str]] = Field(default_factory=list, max_length=3)
