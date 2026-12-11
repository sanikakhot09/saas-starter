from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RoleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=32, pattern=r"^[A-Z][A-Z0-9_]*$")
    description: str = Field(default="", max_length=255)


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=32, pattern=r"^[A-Z][A-Z0-9_]*$")
    description: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one role field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Role fields cannot be null")
        return self


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str


class RoleDropdownOption(BaseModel):
    value: str
    label: str
