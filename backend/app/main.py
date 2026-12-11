from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.modules.auth.api import router as auth_router
from app.modules.dashboard.api import router as dashboard_router
from app.modules.roles.api import router as roles_router
from app.modules.sessions.api import router as sessions_router
from app.modules.settings.api import router as settings_router
from app.modules.users.api import router as users_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.environment.lower() == "production":
        if len(settings.secret_key) < 32 or settings.secret_key == "change-this-development-secret-before-deploying":
            raise RuntimeError("Configure a unique SECRET_KEY of at least 32 characters in production.")
        if not settings.secure_cookies:
            raise RuntimeError("SECURE_COOKIES must be enabled in production.")
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "X-Auth-Tab-Id"],
)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={"success": False, "message": str(exc.detail), "errors": []},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError):
    errors = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"success": False, "message": "Validation failed", "errors": errors},
    )

for router in (
    auth_router, users_router, sessions_router, roles_router, settings_router, dashboard_router
):
    app.include_router(router, prefix="/api/v1")


Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok"}