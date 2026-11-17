
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.dependencies import get_db
from app.models import (
    User,
    Organization,
    OrganizationMember,
    OrganizationInvitation,
)


# ==================================================
# LOGGER
# ==================================================

logger = logging.getLogger(__name__)


# ==================================================
# DASHBOARD ROUTER
# ==================================================

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


# ==================================================
# DASHBOARD OVERVIEW
# ==================================================

@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)

    # --------------------------------------------------
    # ORGANIZATIONS ACCESSIBLE TO CURRENT USER
    # --------------------------------------------------

    organization_ids = (
        select(OrganizationMember.organization_id)
        .where(
            OrganizationMember.user_id == current_user.id
        )
    )

    # --------------------------------------------------
    # TOTAL ORGANIZATIONS
    # --------------------------------------------------

    total_organizations = (
        db.query(func.count(Organization.id))
        .filter(
            Organization.id.in_(organization_ids)
        )
        .scalar()
        or 0
    )

    # --------------------------------------------------
    # TOTAL MEMBERS ACROSS USER'S ORGANIZATIONS
    # --------------------------------------------------

    total_members = (
        db.query(func.count(OrganizationMember.id))
        .filter(
            OrganizationMember.organization_id.in_(
                organization_ids
            )
        )
        .scalar()
        or 0
    )

    # --------------------------------------------------
    # PENDING INVITATIONS
    # --------------------------------------------------

    pending_invitations = (
        db.query(func.count(OrganizationInvitation.id))
        .filter(
            OrganizationInvitation.organization_id.in_(
                organization_ids
            ),
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
            OrganizationInvitation.expires_at > now,
        )
        .scalar()
        or 0
    )

    # --------------------------------------------------
    # RECENT ORGANIZATIONS
    # --------------------------------------------------

    recent_organizations = (
        db.query(
            Organization.id,
            Organization.name,
            Organization.created_at,
            OrganizationMember.role,
        )
        .join(
            OrganizationMember,
            OrganizationMember.organization_id
            == Organization.id,
        )
        .filter(
            OrganizationMember.user_id == current_user.id
        )
        .order_by(
            Organization.created_at.desc()
        )
        .limit(5)
        .all()
    )

    # --------------------------------------------------
    # DASHBOARD RESPONSE
    # --------------------------------------------------

    return {
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
        },

        "statistics": {
            "total_organizations": total_organizations,
            "total_members": total_members,
            "pending_invitations": pending_invitations,
        },

        "recent_organizations": [
            {
                "id": organization.id,
                "name": organization.name,
                "role": organization.role,
                "created_at": (
                    organization.created_at.isoformat()
                    if organization.created_at
                    else None
                ),
            }
            for organization in recent_organizations
        ],

        "generated_at": now.isoformat(),
    }
