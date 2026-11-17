
import os
import hmac
import hashlib
import secrets
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load dedicated OTP secret
OTP_SECRET_KEY = os.getenv("OTP_SECRET_KEY")

if not OTP_SECRET_KEY:
    raise RuntimeError("OTP_SECRET_KEY is missing from .env")


def generate_otp() -> str:
    """
    Generate a cryptographically secure six-digit OTP.
    """
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str, user_id: int) -> str:
    """
    Generate an HMAC-SHA256 hash of the OTP.

    The user ID is included to bind the hash to its owner.
    """
    message = f"{user_id}:{otp}".encode("utf-8")

    return hmac.new(
        OTP_SECRET_KEY.encode("utf-8"),
        message,
        hashlib.sha256
    ).hexdigest()


def verify_otp(
    submitted_otp: str,
    stored_hash: str,
    user_id: int
) -> bool:
    """
    Verify an OTP using constant-time comparison.
    """
    if not isinstance(submitted_otp, str):
        return False

    if len(submitted_otp) != 6 or not submitted_otp.isdigit():
        return False

    calculated_hash = hash_otp(submitted_otp, user_id)

    return hmac.compare_digest(calculated_hash, stored_hash)
