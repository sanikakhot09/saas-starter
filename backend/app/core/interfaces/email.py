"""Email sender abstraction for replaceable email providers (Console, SMTP, SES, Resend)."""

from abc import ABC, abstractmethod


class EmailSender(ABC):
    """Contract for outbound transactional emails."""

    @abstractmethod
    async def send_email(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str | None = None,
    ) -> None:
        """Send an email message to the target recipient."""

    @abstractmethod
    async def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
    ) -> None:
        """Send a password reset link to the user."""

    @abstractmethod
    async def send_verification_email(
        self,
        *,
        to_email: str,
        verification_url: str,
    ) -> None:
        """Send an email verification link to the user."""
