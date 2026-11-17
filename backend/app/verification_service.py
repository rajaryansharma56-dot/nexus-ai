
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import User, EmailVerification
from app.otp import generate_otp, hash_otp, verify_otp
from app.email_service import send_email


OTP_EXPIRY_MINUTES = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
MAX_OTP_ATTEMPTS = 5


def send_verification_otp(db: Session, user: User) -> None:
    """
    Generate, store and email a verification OTP.
    """

    now = datetime.now(timezone.utc)

    # Prevent repeated OTP requests.
    latest_otp = (
        db.query(EmailVerification)
        .filter(EmailVerification.user_id == user.id)
        .order_by(EmailVerification.created_at.desc())
        .first()
    )

    if latest_otp:
        cooldown_end = (
            latest_otp.created_at
            + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS)
        )

        if now < cooldown_end:
            remaining = int((cooldown_end - now).total_seconds()) + 1
            raise ValueError(
                f"Please wait {remaining} seconds before requesting another OTP."
            )

    # Invalidate previous unused OTPs.
    db.query(EmailVerification).filter(
        EmailVerification.user_id == user.id,
        EmailVerification.used_at.is_(None)
    ).update(
        {EmailVerification.used_at: now},
        synchronize_session=False
    )

    # Generate a new OTP.
    otp = generate_otp()
    otp_hash = hash_otp(otp, user.id)

    verification = EmailVerification(
        user_id=user.id,
        otp_hash=otp_hash,
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
        attempts=0
    )

    try:
        db.add(verification)
        db.flush()

        html_content = f"""
        <div style="font-family: Arial, sans-serif;">
            <h2>Welcome to NEXUS AI</h2>
            <p>Your email verification code is:</p>
            <h1 style="letter-spacing: 8px;">{otp}</h1>
            <p>This code expires in 5 minutes.</p>
            <p>If you did not request this code, ignore this email.</p>
        </div>
        """

        send_email(
            to_email=user.email,
            subject="NEXUS AI - Verify Your Email",
            html_content=html_content
        )

        db.commit()

    except Exception:
        db.rollback()
        raise


def verify_user_email(
    db: Session,
    user: User,
    submitted_otp: str
) -> bool:
    """
    Verify the user's OTP and mark the email as verified.
    """

    now = datetime.now(timezone.utc)

    verification = (
        db.query(EmailVerification)
        .filter(
            EmailVerification.user_id == user.id,
            EmailVerification.used_at.is_(None)
        )
        .order_by(EmailVerification.created_at.desc())
        .first()
    )

    if verification is None:
        return False

    if verification.expires_at <= now:
        verification.used_at = now
        db.commit()
        return False

    if verification.attempts >= MAX_OTP_ATTEMPTS:
        verification.used_at = now
        db.commit()
        return False

    if not verify_otp(
        submitted_otp,
        verification.otp_hash,
        user.id
    ):
        verification.attempts += 1

        if verification.attempts >= MAX_OTP_ATTEMPTS:
            verification.used_at = now

        db.commit()
        return False

    # Successful verification.
    verification.used_at = now
    user.email_verified = True

    db.commit()

    return True
