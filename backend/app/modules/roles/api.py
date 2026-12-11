from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import require_role
from app.core.responses import success
from app.db.session import get_db
from app.modules.roles.schemas import RoleCreate, RoleDropdownOption, RoleOut, RoleUpdate
from app.modules.roles.services import (
    ProtectedRoleError,
    RoleConflictError,
    RoleInUseError,
    RoleNotFoundError,
    RoleService,
)
from app.modules.users.models import User

router = APIRouter(prefix="/roles", tags=["roles"])
role_reader = require_role("ADMIN", "SUPER_ADMIN")
role_writer = require_role("SUPER_ADMIN")


@router.get("")
async def list_roles(
    user: User = Depends(role_reader),
    session: AsyncSession = Depends(get_db),
):
    roles = await RoleService(session).list_roles()
    return success({"items": [RoleOut.model_validate(role) for role in roles]})


@router.get("/dropdown")
async def list_role_dropdown_options(
    user: User = Depends(role_reader),
    session: AsyncSession = Depends(get_db),
):
    roles = await RoleService(session).list_assignable_roles()
    options = [
        RoleDropdownOption(value=role.name, label=role.name.replace("_", " ").title())
        for role in roles
    ]
    return success({"items": options})


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_role(
    payload: RoleCreate,
    actor: User = Depends(role_writer),
    session: AsyncSession = Depends(get_db),
):
    try:
        role = await RoleService(session).create_role(
            name=payload.name, description=payload.description, actor_id=actor.id,
        )
    except RoleConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return success({"role": RoleOut.model_validate(role)}, "Role created")


@router.patch("/{role_id}")
async def update_role(
    role_id: UUID,
    payload: RoleUpdate,
    actor: User = Depends(role_writer),
    session: AsyncSession = Depends(get_db),
):
    try:
        role = await RoleService(session).update_role(
            role_id, changes=payload.model_dump(exclude_unset=True), actor_id=actor.id,
        )
    except RoleNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except ProtectedRoleError as error:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from error
    except RoleInUseError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except RoleConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return success({"role": RoleOut.model_validate(role)}, "Role updated")


@router.delete("/{role_id}")
async def delete_role(
    role_id: UUID,
    actor: User = Depends(role_writer),
    session: AsyncSession = Depends(get_db),
):
    try:
        await RoleService(session).delete_role(role_id, actor_id=actor.id)
    except RoleNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except ProtectedRoleError as error:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from error
    except RoleInUseError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return success(message="Role deleted")
