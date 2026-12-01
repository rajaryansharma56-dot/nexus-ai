
from enum import Enum


# ==================================================
# ORGANIZATION ROLES
# ==================================================

class OrganizationRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


# ==================================================
# ORGANIZATION PERMISSIONS
# ==================================================

class OrganizationPermission(str, Enum):

    # Organization access
    VIEW_ORGANIZATION = "view_organization"
    VIEW_MEMBERS = "view_members"
    VIEW_INVITATIONS = "view_invitations"

    # Invitation management
    INVITE_MEMBERS = "invite_members"
    INVITE_ADMINS = "invite_admins"
    REVOKE_INVITATIONS = "revoke_invitations"

    # Member management
    REMOVE_MEMBERS = "remove_members"
    CHANGE_MEMBER_ROLES = "change_member_roles"

    # Workflow management
    MANAGE_WORKFLOWS = "manage_workflows"
    EXECUTE_WORKFLOWS = "execute_workflows"

    # Business modules
    ACCESS_CRM = "access_crm"
    MANAGE_INTEGRATIONS = "manage_integrations"

    # Security and administration
    VIEW_AUDIT_LOGS = "view_audit_logs"
    MANAGE_BILLING = "manage_billing"

    # Organization control
    DELETE_ORGANIZATION = "delete_organization"
    TRANSFER_OWNERSHIP = "transfer_ownership"


# ==================================================
# ROLE PERMISSION MAPPING
# ==================================================

ROLE_PERMISSIONS = {

    OrganizationRole.OWNER: frozenset(
        OrganizationPermission
    ),

    OrganizationRole.ADMIN: frozenset({

        OrganizationPermission.VIEW_ORGANIZATION,
        OrganizationPermission.VIEW_MEMBERS,
        OrganizationPermission.VIEW_INVITATIONS,

        OrganizationPermission.INVITE_MEMBERS,
        OrganizationPermission.REVOKE_INVITATIONS,

        OrganizationPermission.REMOVE_MEMBERS,

        OrganizationPermission.MANAGE_WORKFLOWS,
        OrganizationPermission.EXECUTE_WORKFLOWS,

        OrganizationPermission.ACCESS_CRM,
        OrganizationPermission.MANAGE_INTEGRATIONS,

        OrganizationPermission.VIEW_AUDIT_LOGS,
    }),

    OrganizationRole.MEMBER: frozenset({

        OrganizationPermission.VIEW_ORGANIZATION,
        OrganizationPermission.VIEW_MEMBERS,

        OrganizationPermission.EXECUTE_WORKFLOWS,
        OrganizationPermission.ACCESS_CRM,
    }),
}


# ==================================================
# CHECK PERMISSION
# ==================================================

def has_permission(
    role: str,
    permission: str,
) -> bool:

    """
    Check whether a role has a specific organization permission.
    """

    try:
        organization_role = OrganizationRole(role)
        organization_permission = OrganizationPermission(permission)

    except (ValueError, TypeError):
        return False

    permissions = ROLE_PERMISSIONS.get(
        organization_role,
        frozenset()
    )

    return organization_permission in permissions


# ==================================================
# GET ROLE PERMISSIONS
# ==================================================

def get_role_permissions(
    role: str,
) -> frozenset[OrganizationPermission]:

    """
    Return all permissions assigned to a role.
    """

    try:
        organization_role = OrganizationRole(role)

    except (ValueError, TypeError):
        return frozenset()

    return ROLE_PERMISSIONS.get(
        organization_role,
        frozenset()
    )
