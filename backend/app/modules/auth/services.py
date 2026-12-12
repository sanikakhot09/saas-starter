from datetime import datetime, timedelta, timezone
from html import escape
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.interfaces.email import EmailSender
from app.core.security import (
    create_access_token, create_refresh_token, decode_refresh_token, hash_password, hash_token, new_opaque_token,
    verify_password,
)
from app.modules.auth.models import EmailVerificationToken, PasswordResetToken
from app.modules.auth.repositories import AuthTokenRepository
from app.modules.roles.models import Role
from app.modules.sessions.models import RefreshTokenRecord, UserSession
from app.modules.sessions.repositories import SessionRepository
from app.modules.settings.repositories import SettingsRepository
from app.modules.users.models import User, UserPreference
from app.modules.users.repositories import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession, email_sender: EmailSender | None = None):
        self.session = session
        self.email_sender = email_sender
        self.users = UserRepository(session)
        self.sessions = SessionRepository(session)
        self.tokens = AuthTokenRepository(session)
        self.settings = SettingsRepository(session)

    async def register(self, *, full_name: str, email: str, password: str) -> tuple[User, bool]:
        registration = await self.settings.get("allow_registration")
        if registration is not None and not registration.value:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Registration is currently disabled")
        if await self.users.get_by_email(email):
            raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
        role = await self.session.scalar(select(Role).where(Role.name == "MEMBER"))
        if role is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Initial setup is incomplete")
        user = User(
            username=await self.users.unique_username(full_name),
            full_name=full_name.strip(), email=email.lower(), password_hash=hash_password(password),
            role=role.name, is_active=True,
        )
        self.session.add(user)
        await self.session.flush()
        self.session.add(UserPreference(user_id=user.username, theme_mode="system"))
        verification_required = True
        if self.email_sender is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Email delivery is not configured")
        token = new_opaque_token()
        self.session.add(EmailVerificationToken(
            user_id=user.username, token_hash=hash_token(token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        ))
        await self.email_sender.send_verification_email(
            to_email=user.email,
            verification_url=f"{get_settings().verification_link_base_url}?token={token}",
            verification_token=token,
        )
        await self.settings.audit(user_id=user.id, action="user.registered", entity_type="user", entity_id=str(user.id))
        await self.session.commit()
        return await self.users.get(user.id), verification_required

    async def login(
        self, *, email: str, password: str, user_agent: str, ip_address: str
    ) -> tuple[User, str, str, UUID]:
        user = await self.users.get_by_email(email)
        if user is None:
            await self.settings.audit(user_id=None, action="auth.login_failed", ip_address=ip_address)
            await self.session.commit()
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "No account found for this email. Please register first.")
        if not verify_password(password, user.password_hash) or not user.is_active:
            await self.settings.audit(user_id=user.id, action="auth.login_failed", ip_address=ip_address)
            await self.session.commit()
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
        if not user.is_verified and user.role not in {"ADMIN", "SUPER_ADMIN"}:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Please verify your email using the link sent to your inbox before signing in.",
            )
        now = datetime.now(timezone.utc)
        session_id = uuid4()
        raw_refresh = create_refresh_token(user.id, session_id)
        session_row = UserSession(
            id=session_id,
            user_id=user.username, refresh_token_hash=hash_token(raw_refresh),
            device_info=(user_agent[:250] or "Unknown device"), user_agent=user_agent[:512],
            ip_address=ip_address[:64], last_active=now,
            expires_at=now + timedelta(days=get_settings().refresh_token_days),
        )
        self.session.add(session_row)
        await self.session.flush()
        self.session.add(RefreshTokenRecord(
            session_id=session_row.id, token_hash=hash_token(raw_refresh), expires_at=session_row.expires_at
        ))
        await self.settings.audit(user_id=user.id, action="auth.login", ip_address=ip_address)
        await self.session.commit()
        return user, create_access_token(user.id, session_row.id), raw_refresh, session_row.id

    async def refresh(self, raw_token: str) -> tuple[User, str, str, UUID]:
        decoded = decode_refresh_token(raw_token)
        if decoded is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
        token_user_id, token_session_id = decoded
        token_hash = hash_token(raw_token)
        record = await self.sessions.token_record(token_hash)
        if record is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
        session_row = await self.sessions.get(record.session_id)
        if session_row is None or session_row.id != token_session_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
        user = await self.users.get_by_username(session_row.user_id)
        if user is None or user.id != token_user_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
        if record.used_at is not None:
            await self.sessions.revoke(session_row)
            await self.session.commit()
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token reuse detected")
        now = datetime.now(timezone.utc)
        expires_at = _aware(record.expires_at)
        if session_row.revoked_at is not None or expires_at <= now:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token expired")
        if not user.is_active:
            await self.sessions.revoke(session_row)
            await self.session.commit()
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account is unavailable")
        record.used_at = now
        raw_refresh = create_refresh_token(user.id, session_row.id)
        session_row.refresh_token_hash = hash_token(raw_refresh)
        session_row.last_active = now
        session_row.expires_at = now + timedelta(days=get_settings().refresh_token_days)
        self.session.add(RefreshTokenRecord(
            session_id=session_row.id, token_hash=hash_token(raw_refresh), expires_at=session_row.expires_at
        ))
        await self.session.commit()
        return user, create_access_token(user.id, session_row.id), raw_refresh, session_row.id

    async def logout(self, user: User, session_id: UUID | None) -> None:
        if session_id is not None:
            row = await self.sessions.get(session_id)
            if row is not None and row.user_id == user.username:
                await self.sessions.revoke(row)
        await self.settings.audit(user_id=user.id, action="auth.logout")
        await self.session.commit()

    async def logout_all(self, user: User, keep_session_id: UUID | None = None) -> None:
        for row in await self.sessions.active_for_user(user.username):
            if row.id != keep_session_id:
                await self.sessions.revoke(row)
        await self.settings.audit(user_id=user.id, action="auth.logout_all")
        await self.session.commit()

    async def request_password_reset(self, email: str) -> None:
        target = await self.users.get_by_email(email)
        if target is not None:
            await self._send_password_reset_email(target)

    async def _send_password_reset_email(self, target: User) -> None:
        if self.email_sender is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Email delivery is not configured")
        now = datetime.now(timezone.utc)
        await self.tokens.invalidate_resets(target.username, now)
        raw_token = new_opaque_token()
        self.session.add(PasswordResetToken(
            user_id=target.username,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(minutes=15),
        ))
        await self.settings.audit(
            user_id=target.id,
            action="auth.password_reset_requested",
            entity_type="user",
            entity_id=str(target.id),
        )
        await self.session.commit()
        reset_url = f"{get_settings().reset_link_base_url}?token={raw_token}"
        safe_reset_url = escape(reset_url, quote=True)
        await self.email_sender.send_email(
            to_email=target.email,
            subject="Reset your password",
            text_body=(
                f"Reset your password using this link:\n{reset_url}\n"
                "This link expires in 15 minutes and can only be used once."
            ),
            html_body=(
                "<p>Use the link below to reset your password.</p>"
                f'<p><a href="{safe_reset_url}">Reset your password</a></p>'
                "<p>This link expires in 15 minutes and can only be used once.</p>"
            ),
        )

    async def reset_password(self, raw_token: str, password: str) -> None:
        token = await self.tokens.reset_by_hash(hash_token(raw_token))
        now = datetime.now(timezone.utc)
        if token is None or token.used_at is not None or _aware(token.expires_at) <= now:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Reset token is invalid or expired")
        user = await self.users.get_by_username(token.user_id)
        if user is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Reset token is invalid or expired")
        await self.tokens.invalidate_resets(user.username, now)
        user.password_hash = hash_password(password)
        for session_row in await self.sessions.active_for_user(user.username):
            await self.sessions.revoke(session_row)
        await self.session.commit()

    async def verify_email(self, raw_token: str) -> None:
        token = await self.tokens.verification_by_hash(hash_token(raw_token))
        now = datetime.now(timezone.utc)
        if token is None or token.used_at is not None or _aware(token.expires_at) <= now:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Verification token is invalid or expired")
        user = await self.users.get_by_username(token.user_id)
        if user is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Verification token is invalid or expired")
        token.used_at = now
        user.is_verified = True
        await self.session.commit()


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
