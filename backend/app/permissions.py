from enum import Enum


class OrganizationRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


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


def has_permission(
    role: str,
    permission: OrganizationPermission,
) -> bool:
    """
    Check whether a role has a specific organization permission.
    """

    try:
        organization_role = OrganizationRole(role)
    except ValueError:
        return False

    return permission in ROLE_PERMISSIONS[organization_role]


def get_role_permissions(
    role: str,
) -> frozenset[OrganizationPermission]:
    """
    Return all permissions assigned to a role.
    """

    try:
        organization_role = OrganizationRole(role)
    except ValueError:
        return frozenset()

    return ROLE_PERMISSIONS[organization_role]