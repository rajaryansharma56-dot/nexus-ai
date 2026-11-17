
import os
import logging

import resend
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

EMAIL_MODE = os.getenv("EMAIL_MODE", "resend").strip().lower()

RESEND_API_KEY = os.getenv("RESEND_API_KEY")

EMAIL_FROM = "onboarding@resend.dev"


def send_email(to_email: str, subject: str, html_content: str):

    if EMAIL_MODE == "console":

        logger.info("Simulating email delivery")

        print("\n" + "=" * 60)
        print("NEXUS AI - LOCAL EMAIL SIMULATION")
        print("=" * 60)

        print(f"To: {to_email}")
        print(f"Subject: {subject}")

        print("\nEMAIL CONTENT:")
        print(html_content)

        print("=" * 60)
        print("SIMULATED EMAIL - NOT ACTUALLY SENT")
        print("=" * 60 + "\n")

        return {
            "mode": "console",
            "sent": False,
            "simulated": True,
            "message": "Email simulated locally."
        }

    if EMAIL_MODE == "resend":

        if not RESEND_API_KEY:
            raise RuntimeError(
                "RESEND_API_KEY is missing from .env"
            )

        resend.api_key = RESEND_API_KEY

        params = {
            "from": EMAIL_FROM,
            "to": [to_email],
            "subject": subject,
            "html": html_content
        }

        response = resend.Emails.send(params)

        email_id = (
            response.get("id")
            if isinstance(response, dict)
            else getattr(response, "id", None)
        )

        if not email_id:
            raise RuntimeError(
                "Resend did not return an email ID."
            )

        logger.info("Email accepted by Resend. ID: %s", email_id)

        return {
            "mode": "resend",
            "sent": True,
            "simulated": False,
            "email_id": email_id
        }

    raise ValueError(
        f"Unsupported EMAIL_MODE: {EMAIL_MODE}"
    )
