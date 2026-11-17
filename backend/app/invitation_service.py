
import secrets
import hashlib

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import (
    User,
    Organization,
    OrganizationMember,
    OrganizationInvitation
)


INVITATION_EXPIRY_DAYS = 7


def generate_invitation_token() -> str:
    return secrets.token_urlsafe(32)


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_invitation(
    db: Session,
    organization_id: int,
    invited_by_user_id: int,
    email: str,
    role: str
):
    email = email.strip().lower()

    if role not in ("admin", "member"):
        raise ValueError("Role must be admin or member.")

    try:

        # ==============================================
        # LOCK ORGANIZATION TO PREVENT RACE CONDITIONS
        # ==============================================

        organization = (
            db.query(Organization)
            .filter(Organization.id == organization_id)
            .with_for_update()
            .first()
        )

        if not organization:
            raise ValueError("Organization does not exist.")

        # ==============================================
        # CHECK WHETHER USER ALREADY EXISTS
        # ==============================================

        existing_user = (
            db.query(User)
            .filter(func.lower(User.email) == email)
            .first()
        )

        if existing_user:

            existing_membership = (
                db.query(OrganizationMember)
                .filter(
                    OrganizationMember.organization_id == organization_id,
                    OrganizationMember.user_id == existing_user.id
                )
                .first()
            )

            if existing_membership:
                raise ValueError(
                    "This user is already an organization member."
                )

        # ==============================================
        # CHECK EXISTING ACTIVE INVITATION
        # ==============================================

        now = datetime.now(timezone.utc)

        pending_invitation = (
            db.query(OrganizationInvitation)
            .filter(
                OrganizationInvitation.organization_id == organization_id,
                func.lower(OrganizationInvitation.email) == email,
                OrganizationInvitation.accepted_at.is_(None),
                OrganizationInvitation.revoked_at.is_(None),
                OrganizationInvitation.expires_at > now
            )
            .first()
        )

        if pending_invitation:
            raise ValueError(
                "An active invitation already exists for this email."
            )

        # ==============================================
        # GENERATE SECURE INVITATION TOKEN
        # ==============================================

        token = generate_invitation_token()

        invitation = OrganizationInvitation(
            organization_id=organization_id,
            email=email,
            invited_by_user_id=invited_by_user_id,
            role=role,
            token_hash=hash_invitation_token(token),
            expires_at=now + timedelta(days=INVITATION_EXPIRY_DAYS),
            created_at=now
        )

        # ==============================================
        # SAVE INVITATION
        # ==============================================

        db.add(invitation)

        db.commit()

        db.refresh(invitation)

        return invitation, token

    except Exception:
        db.rollback()
        raise
