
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

    def test_invalid_permission(self):
        self.assertFalse(
            has_permission(
                OrganizationRole.MEMBER,
                "invalid_permission",
            )
        )


    def test_owner_has_all_defined_permissions(self):
        from app.permissions import get_role_permissions

        self.assertEqual(
            get_role_permissions(OrganizationRole.OWNER),
            frozenset(OrganizationPermission)
        )

    def test_invalid_role_returns_no_permissions(self):
        from app.permissions import get_role_permissions

        self.assertEqual(
            get_role_permissions("unknown_role"),
            frozenset()
        )

    def test_invalid_input_types_fail_safely(self):
        self.assertFalse(
            has_permission(None, OrganizationPermission.VIEW_ORGANIZATION)
        )

        self.assertFalse(
            has_permission(OrganizationRole.MEMBER, None)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
