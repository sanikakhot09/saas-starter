import logging

from app.core.interfaces.email import EmailSender

logger = logging.getLogger(__name__)


class ConsoleEmailSender(EmailSender):
    async def send_email(
        self, *, to_email: str, subject: str, html_body: str, text_body: str | None = None
    ) -> None:
        logger.info("Development email to %s: %s\n%s", to_email, subject, text_body or html_body)

    async def send_verification_email(
        self, *, to_email: str, verification_url: str, verification_token: str
    ) -> None:
        logger.info(
            "Email verification link for %s: %s\nVerification token: %s",
            to_email,
            verification_url,
            verification_token,
        )
