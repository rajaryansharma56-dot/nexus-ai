
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.dependencies import get_db
from app.models import User
from app.schemas.user import (
    UserCreate,
    UserPublic,
    UserLogin,
    EmailOTPRequest,
    EmailOTPVerify
)
from app.security import hash_password, verify_password
from app.verification_service import (
    send_verification_otp,
    verify_user_email
)


app = FastAPI(
    title="NEXUS AI",
    description="AI-powered Business Automation Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to NEXUS AI",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "NEXUS AI Backend"
    }


# USER REGISTRATION

@app.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered."
        )

    new_user = User(
        name=user_data.name,
        email=email,
        hashed_password=hash_password(user_data.password),
        email_verified=False
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered."
        )

    try:
        send_verification_otp(db, new_user)

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Account created but verification email could not "
                "be sent. Please request another OTP."
            )
        )

    return new_user


# RESEND OTP

@app.post("/auth/send-otp")
def resend_otp(
    request: EmailOTPRequest,
    db: Session = Depends(get_db)
):
    email = str(request.email).lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if user is None or user.email_verified:
        return {
            "message": "If the account is eligible, an OTP will be sent."
        }

    try:
        send_verification_otp(db, user)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification email. Try again later."
        )

    return {
        "message": "If the account is eligible, an OTP will be sent."
    }


# VERIFY EMAIL

@app.post("/auth/verify-otp")
def verify_email(
    request: EmailOTPVerify,
    db: Session = Depends(get_db)
):
    email = str(request.email).lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code."
        )

    if user.email_verified:
        return {
            "message": "Email is already verified."
        }

    is_verified = verify_user_email(
        db,
        user,
        request.otp
    )

    if not is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code."
        )

    return {
        "message": "Email verified successfully."
    }


# USER LOGIN

@app.post(
    "/auth/login",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK
)
def login_user(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    email = str(login_data.email).lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if user is None or not verify_password(
        login_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before logging in."
        )

    return user
