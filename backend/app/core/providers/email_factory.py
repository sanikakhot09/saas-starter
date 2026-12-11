from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.interfaces.email import EmailSender
from app.core.providers.console_email import ConsoleEmailSender
from app.core.providers.smtp_email import SMTPEmailSender


def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.smtp_host:
        return SMTPEmailSender()
    if settings.environment == "development":
        return ConsoleEmailSender()
    raise HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "Email delivery is not configured",
    )
