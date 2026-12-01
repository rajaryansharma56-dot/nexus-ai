
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.dependencies import get_db
from app.models import User, OrganizationMember

from app.permissions import (
    OrganizationPermission,
    OrganizationRole,
    has_permission,
)


def get_organization_member(
    organization_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationMember:
    """
    Verify that the authenticated user belongs to the organization.
    """

    membership = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == current_user.id,
        )
        .first()
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this organization.",
        )

    return membership


def require_organization_permission(
    permission: OrganizationPermission,
):
    """
    Create a reusable dependency that checks an organization permission.
    """

    def permission_checker(
        membership: OrganizationMember = Depends(
            get_organization_member
        ),
    ) -> OrganizationMember:

        if not has_permission(
            membership.role,
            permission,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

        return membership

    return permission_checker


def get_organization_owner(
    membership: OrganizationMember = Depends(
        get_organization_member
    ),
) -> OrganizationMember:
    """
    Require the organization owner role.
    """

    if membership.role != OrganizationRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organization owner can perform this action.",
        )

    return membership
