import asyncio
from email.message import EmailMessage
from html import escape
import smtplib

from app.core.config import get_settings
from app.core.interfaces.email import EmailSender


class SMTPEmailSender(EmailSender):
    async def send_email(
        self, *, to_email: str, subject: str, html_body: str, text_body: str | None = None
    ) -> None:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = get_settings().smtp_from_email
        message["To"] = to_email
        message.set_content(text_body or "Please view this message in an HTML-compatible email client.")
        message.add_alternative(html_body, subtype="html")
        await asyncio.to_thread(self._send, message)

    async def send_verification_email(
        self, *, to_email: str, verification_url: str, verification_token: str
    ) -> None:
        safe_url = escape(verification_url, quote=True)
        safe_token = escape(verification_token)
        await self.send_email(
            to_email=to_email,
            subject="Verify your email address",
            text_body=(
                f"Verify your email address: {verification_url}\n\n"
                f"Verification token: {verification_token}\n"
                "This token expires in 15 minutes."
            ),
            html_body=(
                f'<p><a href="{safe_url}">Verify email</a></p>'
                f"<p>Verification token: <code>{safe_token}</code></p>"
                "<p>This token expires in 15 minutes.</p>"
            ),
        )

    @staticmethod
    def _send(message: EmailMessage) -> None:
        settings = get_settings()
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_starttls:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password or "")
            smtp.send_message(message)
