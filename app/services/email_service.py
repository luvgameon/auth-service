import asyncio
import smtplib

from email.message import EmailMessage

from app.core.config import settings


class EmailService:

    @staticmethod
    def _send_email(
        recipient: str,
        subject: str,
        body: str,
    ) -> None:

        message = EmailMessage()

        message["From"] = settings.SMTP_FROM_EMAIL
        message["To"] = recipient
        message["Subject"] = subject

        message.set_content(body)

        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=10,
        ) as smtp:

            smtp.starttls()

            smtp.login(
                settings.SMTP_USERNAME,
                settings.SMTP_PASSWORD,
            )

            smtp.send_message(message)

    @staticmethod
    async def send_password_reset_email(
        recipient: str,
        reset_link: str,
    ) -> None:

        body = f"""
Hello,

We received a request to reset your password.

Open the following link to set a new password:

{reset_link}

This link expires in 15 minutes.

If you did not request this change, you can ignore this email.

Enterprise IAM Security Team
"""

        await asyncio.to_thread(
            EmailService._send_email,
            recipient,
            "Reset your Enterprise IAM password",
            body,
        )
