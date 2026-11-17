import unittest

from app.permissions import (
    OrganizationRole,
    OrganizationPermission,
    has_permission,
)


class TestOrganizationPermissions(unittest.TestCase):

    def test_owner_permissions(self):
        self.assertTrue(
            has_permission(
                OrganizationRole.OWNER,
                OrganizationPermission.VIEW_INVITATIONS,
            )
        )

        self.assertTrue(
            has_permission(
                OrganizationRole.OWNER,
                OrganizationPermission.DELETE_ORGANIZATION,
            )
        )

    def test_admin_permissions(self):
        self.assertTrue(
            has_permission(
                OrganizationRole.ADMIN,
                OrganizationPermission.VIEW_INVITATIONS,
            )
        )

        self.assertTrue(
            has_permission(
                OrganizationRole.ADMIN,
                OrganizationPermission.REVOKE_INVITATIONS,
            )
        )

        self.assertFalse(
            has_permission(
                OrganizationRole.ADMIN,
                OrganizationPermission.INVITE_ADMINS,
            )
        )

        self.assertFalse(
            has_permission(
                OrganizationRole.ADMIN,
                OrganizationPermission.DELETE_ORGANIZATION,
            )
        )

    def test_member_permissions(self):
        self.assertTrue(
            has_permission(
                OrganizationRole.MEMBER,
                OrganizationPermission.VIEW_ORGANIZATION,
            )
        )

        self.assertFalse(
            has_permission(
                OrganizationRole.MEMBER,
                OrganizationPermission.VIEW_INVITATIONS,
            )
        )

        self.assertFalse(
            has_permission(
                OrganizationRole.MEMBER,
                OrganizationPermission.REVOKE_INVITATIONS,
            )
        )

    def test_invalid_role(self):
        self.assertFalse(
            has_permission(
                "invalid_role",
                OrganizationPermission.VIEW_ORGANIZATION,
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)