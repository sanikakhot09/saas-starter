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
    async def send_verification_email(
        self,
        *,
        to_email: str,
        verification_url: str,
        verification_token: str,
    ) -> None:
        """Send a verification link and copyable token to the user."""
