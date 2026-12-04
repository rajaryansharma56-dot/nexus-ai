
import logging
from datetime import datetime, timezone
from html import escape

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.dependencies import get_db

from app.models import (
    User,
    Organization,
    OrganizationMember,
    OrganizationInvitation,
)

from app.schemas.user import (
    UserCreate,
    UserPublic,
    UserLogin,
    EmailOTPRequest,
    EmailOTPVerify,
)

from app.schemas.organization import (
    OrganizationCreate,
    OrganizationPublic,
    OrganizationMemberPublic,
    MemberRoleUpdate,
)

from app.schemas.invitation import (
    InvitationCreate,
    InvitationAccept,
)

from app.security import hash_password, verify_password
from app.token import create_access_token
from app.auth import get_current_user

from app.organization_access import (
    get_organization_member,
    get_organization_owner,
    require_organization_permission,
)

from app.permissions import (
    OrganizationPermission,
    has_permission,
)

from app.verification_service import (
    send_verification_otp,
    verify_user_email,
)

from app.invitation_service import (
    create_invitation,
    hash_invitation_token,
)

from app.email_service import send_email

from app.routers.dashboard import router as dashboard_router
from app.routers.ai import router as ai_router


# ==================================================
# LOGGING
# ==================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
def _revoke_pending_invitation(
    db: Session,
    invitation_id: int,
) -> bool:
    """Revoke an invitation only if it remains pending."""

    db.rollback()

    result = db.execute(
        update(OrganizationInvitation)
        .where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
        )
        .values(
            revoked_at=datetime.now(timezone.utc)
        )
        .execution_options(synchronize_session=False)
    )

    db.commit()

    return result.rowcount == 1



# ==================================================
# APPLICATION
# ==================================================

app = FastAPI(
    title="NEXUS AI",
    description="AI-powered Business Automation Platform",
    version="1.0.0",
)


# ==================================================
# CORS CONFIGURATION
# ==================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# ROUTER REGISTRATION
# ==================================================

app.include_router(dashboard_router)
app.include_router(ai_router)


# ==================================================
# HOME AND HEALTH
# ==================================================

@app.get("/")
def home():
    return {"message": "Welcome to NEXUS AI API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ==================================================
# USER REGISTRATION
# ==================================================

@app.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    email = str(user_data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    new_user = User(
        name=user_data.name,
        email=email,
        hashed_password=hash_password(user_data.password),
        email_verified=False,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    except Exception:
        db.rollback()
        logger.exception("USER REGISTRATION FAILED")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed.",
        )

    try:
        send_verification_otp(db, new_user)

    except Exception:
        logger.exception("VERIFICATION EMAIL FAILED")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Account created, but verification email failed. "
                "Request another OTP."
            ),
        )

    return new_user


# ==================================================
# RESEND EMAIL OTP
# ==================================================

@app.post("/auth/send-otp")
def resend_otp(
    request: EmailOTPRequest,
    db: Session = Depends(get_db),
):
    email = str(request.email).lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None or user.email_verified:
        return {
            "message": "If verification is required, an email will be sent."
        }

    try:
        send_verification_otp(db, user)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(error),
        )

    except Exception:
        logger.exception("OTP RESEND FAILED")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification email.",
        )

    return {"message": "Verification email sent successfully."}


# ==================================================
# VERIFY EMAIL
# ==================================================

@app.post("/auth/verify-otp")
def verify_email(
    request: EmailOTPVerify,
    db: Session = Depends(get_db),
):
    email = str(request.email).lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    if user.email_verified:
        return {"message": "Email is already verified."}

    try:
        verified = verify_user_email(db, user, request.otp)

    except Exception:
        logger.exception("EMAIL VERIFICATION FAILED")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email verification failed.",
        )

    if not verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    return {"message": "Email verified successfully."}


# ==================================================
# USER LOGIN
# ==================================================

@app.post("/auth/login")
def login(
    login_data: UserLogin,
    db: Session = Depends(get_db),
):
    email = str(login_data.email).lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if (
        user is None
        or not verify_password(
            login_data.password,
            user.hashed_password,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before logging in.",
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "email_verified": user.email_verified,
        },
    }


# ==================================================
# GET CURRENT USER PROFILE
# ==================================================

@app.get("/auth/me", response_model=UserPublic)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user


# ==================================================
# CREATE ORGANIZATION
# ==================================================

@app.post(
    "/organizations",
    response_model=OrganizationPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_organization(
    organization_data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization_name = organization_data.name.strip()

    if len(organization_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Organization name must contain at least 2 characters.",
        )

    new_organization = Organization(name=organization_name)

    try:
        db.add(new_organization)
        db.flush()

        membership = OrganizationMember(
            organization_id=new_organization.id,
            user_id=current_user.id,
            role="owner",
        )

        db.add(membership)
        db.commit()
        db.refresh(new_organization)

        return {
            "id": new_organization.id,
            "name": new_organization.name,
            "created_at": new_organization.created_at,
            "role": membership.role,
        }

    except Exception:
        db.rollback()
        logger.exception("ORGANIZATION CREATION FAILED")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create organization.",
        )


# ==================================================
# LIST MY ORGANIZATIONS
# ==================================================

@app.get(
    "/organizations",
    response_model=list[OrganizationPublic],
)
def get_my_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = (
        db.query(Organization, OrganizationMember.role)
        .join(
            OrganizationMember,
            Organization.id == OrganizationMember.organization_id,
        )
        .filter(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at.desc())
        .all()
    )

    return [
        {
            "id": organization.id,
            "name": organization.name,
            "created_at": organization.created_at,
            "role": role,
        }
        for organization, role in results
    ]


# ==================================================
# GET ORGANIZATION DETAILS
# ==================================================

@app.get(
    "/organizations/{organization_id}",
    response_model=OrganizationPublic,
)
def get_organization_details(
    organization_id: int,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(get_organization_member),
):
    organization = db.query(Organization).filter(
        Organization.id == organization_id
    ).first()

    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    return {
        "id": organization.id,
        "name": organization.name,
        "created_at": organization.created_at,
        "role": membership.role,
    }


# ==================================================
# LIST ORGANIZATION MEMBERS
# ==================================================

@app.get(
    "/organizations/{organization_id}/members",
    response_model=list[OrganizationMemberPublic],
)
def get_organization_members(
    organization_id: int,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_organization_permission(
            OrganizationPermission.VIEW_MEMBERS
        )
    ),
):
    members = (
        db.query(
            OrganizationMember.user_id,
            User.name,
            User.email,
            OrganizationMember.role,
            OrganizationMember.joined_at,
        )
        .join(User, User.id == OrganizationMember.user_id)
        .filter(
            OrganizationMember.organization_id == organization_id
        )
        .order_by(OrganizationMember.joined_at.asc())
        .all()
    )

    return [
        {
            "user_id": member.user_id,
            "name": member.name,
            "email": member.email,
            "role": member.role,
            "joined_at": member.joined_at,
        }
        for member in members
    ]


# ==================================================
# CREATE ORGANIZATION INVITATION
# ==================================================

@app.post(
    "/organizations/{organization_id}/invitations",
    status_code=status.HTTP_201_CREATED,
)
def invite_organization_member(
    organization_id: int,
    invitation_data: InvitationCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_organization_permission(
            OrganizationPermission.INVITE_MEMBERS
        )
    ),
    current_user: User = Depends(get_current_user),
):
    email = str(invitation_data.email).strip().lower()
    requested_role = invitation_data.role

    if requested_role not in ("admin", "member"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only admin and member roles can be assigned through invitations.",
        )

    if (
        requested_role == "admin"
        and not has_permission(
            membership.role,
            OrganizationPermission.INVITE_ADMINS,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to invite administrators.",
        )

    try:
        invitation, token = create_invitation(
            db=db,
            organization_id=organization_id,
            invited_by_user_id=current_user.id,
            email=email,
            role=requested_role,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

    except Exception:
        logger.exception("INVITATION CREATION FAILED")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create invitation.",
        )

    organization = db.query(Organization).filter(
        Organization.id == organization_id
    ).first()

    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    organization_name = escape(organization.name)

    html_content = f"""
    <h2>You have been invited to NEXUS AI</h2>
    <p>You have been invited to join
    <strong>{organization_name}</strong>.</p>
    <p>Your assigned role is:
    <strong>{escape(invitation.role)}</strong></p>
    <p>Your invitation expires in 7 days.</p>
    <p>Use the following invitation token to accept:</p>
    <p><strong>{escape(token)}</strong></p>
    <p>Sign in to NEXUS AI with this email address before accepting.</p>
    """

    try:
        email_result = send_email(
            to_email=email,
            subject=f"Invitation to join {organization.name} on NEXUS AI",
            html_content=html_content,
        )

    except Exception:
        logger.exception("INVITATION EMAIL DELIVERY FAILED")

        try:
            _revoke_pending_invitation(db, invitation.id)

        except Exception:
            db.rollback()
            logger.exception("FAILED TO REVOKE UNSENT INVITATION")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Invitation email could not be sent.",
        )

    if not isinstance(email_result, dict):
        logger.error("Unexpected email service response")

        try:
            _revoke_pending_invitation(db, invitation.id)
        except Exception:
            db.rollback()
            logger.exception("FAILED TO REVOKE INVALID INVITATION")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email provider returned an unexpected response.",
        )

    if email_result.get("simulated") is True:
        delivery_status = "simulated"

        message = (
            "Invitation created successfully. "
            "Email was simulated locally and not delivered."
        )

    elif (
        email_result.get("mode") == "resend"
        and email_result.get("sent") is True
        and email_result.get("email_id")
    ):
        delivery_status = "accepted_by_provider"

        message = (
            "Invitation created and accepted by the email provider."
        )

    else:
        logger.error("Email service returned an invalid delivery result")

        try:
            _revoke_pending_invitation(db, invitation.id)
        except Exception:
            db.rollback()
            logger.exception("FAILED TO REVOKE INVALID INVITATION")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery could not be confirmed.",
        )

    logger.info(
        "Invitation created: organization=%s inviter=%s role=%s",
        organization_id,
        current_user.id,
        requested_role,
    )

    return {
        "message": message,
        "delivery_status": delivery_status,
        "invitation_id": invitation.id,
        "organization_id": organization_id,
        "email": invitation.email,
        "role": invitation.role,
        "expires_at": invitation.expires_at,
    }


# ==================================================
# LIST ORGANIZATION INVITATIONS
# ==================================================

@app.get("/organizations/{organization_id}/invitations")
def get_organization_invitations(
    organization_id: int,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_organization_permission(
            OrganizationPermission.VIEW_INVITATIONS
        )
    ),
):
    invitations = (
        db.query(OrganizationInvitation)
        .filter(
            OrganizationInvitation.organization_id == organization_id
        )
        .order_by(OrganizationInvitation.id.desc())
        .all()
    )

    now = datetime.now(timezone.utc)
    results = []

    for invitation in invitations:
        if invitation.accepted_at is not None:
            invitation_status = "accepted"

        elif invitation.revoked_at is not None:
            invitation_status = "revoked"

        else:
            expiry = invitation.expires_at

            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)

            if expiry <= now:
                invitation_status = "expired"
            else:
                invitation_status = "pending"

        results.append({
            "id": invitation.id,
            "organization_id": invitation.organization_id,
            "email": invitation.email,
            "role": invitation.role,
            "expires_at": invitation.expires_at,
            "accepted_at": invitation.accepted_at,
            "revoked_at": invitation.revoked_at,
            "status": invitation_status,
        })

    return {
        "organization_id": organization_id,
        "total_invitations": len(results),
        "invitations": results,
    }


# ==================================================
# REVOKE ORGANIZATION INVITATION
# ==================================================

@app.delete(
    "/organizations/{organization_id}/invitations/{invitation_id}"
)
def revoke_organization_invitation(
    organization_id: int,
    invitation_id: int,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_organization_permission(
            OrganizationPermission.REVOKE_INVITATIONS
        )
    ),
):
    invitation = (
        db.query(OrganizationInvitation)
        .filter(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == organization_id,
        )
        .with_for_update()
        .first()
    )

    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found.",
        )

    if invitation.accepted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An accepted invitation cannot be revoked.",
        )

    if invitation.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This invitation has already been revoked.",
        )

    now = datetime.now(timezone.utc)
    expiry = invitation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= now:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An expired invitation cannot be revoked.",
        )

    try:
        invitation.revoked_at = now

        db.commit()
        db.refresh(invitation)

        logger.info(
            "Invitation %s revoked in organization %s",
            invitation_id,
            organization_id,
        )

        return {
            "message": "Invitation revoked successfully.",
            "invitation_id": invitation.id,
            "organization_id": organization_id,
            "email": invitation.email,
            "status": "revoked",
            "revoked_at": invitation.revoked_at,
        }

    except Exception:
        db.rollback()
        logger.exception("INVITATION REVOCATION FAILED")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to revoke invitation.",
        )


# ==================================================
# ACCEPT ORGANIZATION INVITATION
# ==================================================

@app.post("/invitations/accept")
def accept_organization_invitation(
    request: InvitationAccept,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not current_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before accepting invitations.",
        )

    token_hash = hash_invitation_token(request.token)

    invitation = (
        db.query(OrganizationInvitation)
        .filter(OrganizationInvitation.token_hash == token_hash)
        .with_for_update()
        .first()
    )

    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid invitation token.",
        )

    now = datetime.now(timezone.utc)
    expiry = invitation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if invitation.accepted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This invitation has already been accepted.",
        )

    if invitation.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This invitation has been revoked.",
        )

    if expiry <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This invitation has expired.",
        )

    if current_user.email.lower() != invitation.email.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This invitation belongs to a different email address.",
        )

    existing_membership = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == invitation.organization_id,
        OrganizationMember.user_id == current_user.id,
    ).first()

    if existing_membership:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already a member of this organization.",
        )

    try:
        new_membership = OrganizationMember(
            organization_id=invitation.organization_id,
            user_id=current_user.id,
            role=invitation.role,
        )

        db.add(new_membership)
        invitation.accepted_at = now

        db.commit()

        return {
            "message": "Invitation accepted successfully.",
            "organization_id": invitation.organization_id,
            "role": invitation.role,
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already a member of this organization.",
        )

    except Exception:
        db.rollback()
        logger.exception("INVITATION ACCEPTANCE FAILED")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to accept invitation.",
        )


# ==================================================
# OWNER AUTHORIZATION CHECK
# ==================================================

@app.get("/organizations/{organization_id}/owner-check")
def check_organization_owner(
    membership: OrganizationMember = Depends(get_organization_owner),
):
    return {
        "message": "Owner access verified.",
        "organization_id": membership.organization_id,
        "role": membership.role,
    }


# ==================================================
# ==================================================
# UPDATE ORGANIZATION MEMBER ROLE
# ==================================================

@app.patch("/organizations/{organization_id}/members/{user_id}/role")
def update_organization_member_role(
    organization_id: int,
    user_id: int,
    role_data: MemberRoleUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_organization_permission(
            OrganizationPermission.CHANGE_MEMBER_ROLES
        )
    ),
):
    target_membership = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
        .with_for_update()
        .first()
    )

    if target_membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization member not found.",
        )

    if target_membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The organization owner's role cannot be changed.",
        )

    try:
        target_membership.role = role_data.role

        db.commit()
        db.refresh(target_membership)

        return {
            "message": "Member role updated successfully.",
            "user_id": target_membership.user_id,
            "role": target_membership.role,
        }

    except Exception:
        db.rollback()
        logger.exception("MEMBER ROLE UPDATE FAILED")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update member role.",
        )

# DELETE ORGANIZATION
# ==================================================

@app.delete("/organizations/{organization_id}")
def delete_organization(
    organization_id: int,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(get_organization_owner),
):
    organization = db.query(Organization).filter(
        Organization.id == organization_id
    ).first()

    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    try:
        db.delete(organization)
        db.commit()

        return {"message": "Organization deleted successfully."}

    except Exception:
        db.rollback()
        logger.exception("ORGANIZATION DELETION FAILED")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete organization.",
        )

