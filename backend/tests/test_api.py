
import unittest
from unittest.mock import patch

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.dependencies import get_db

from app.models import (
    Base,
    User,
    OrganizationMember,
    OrganizationInvitation,
)

from app.security import hash_password
from app.token import create_access_token

from app.invitation_service import create_invitation

from tests.test_database import (
    test_engine,
    TestingSessionLocal,
    verify_test_database_connection,
)


# ==================================================
# TEST DATABASE DEPENDENCY
# ==================================================

def override_get_db():

    db = TestingSessionLocal()

    try:
        yield db

    finally:
        db.close()


# ==================================================
# API INTEGRATION TESTS
# ==================================================

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

class TestNexusAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        database_name = verify_test_database_connection()

        if database_name != "nexus_ai_test":
            raise RuntimeError(
                "Safety check failed. Refusing to run API tests."
            )

        app.dependency_overrides[get_db] = override_get_db

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):

        cls.client.close()

        app.dependency_overrides.clear()

        test_engine.dispose()

    def setUp(self):

        # Reset ONLY the isolated test database.
        Base.metadata.drop_all(bind=test_engine)

        Base.metadata.create_all(bind=test_engine)

    # --------------------------------------------------
    # TEST HELPERS
    # --------------------------------------------------

    def create_verified_user(self, email):

        db = TestingSessionLocal()

        try:

            user = User(
                name="NEXUS Test User",
                email=email,
                hashed_password=hash_password(
                    "StrongTestPassword123!"
                ),
                email_verified=True,
            )

            db.add(user)
            db.commit()
            db.refresh(user)

            return user.id

        finally:
            db.close()

    def get_auth_headers(self, user_id):

        token = create_access_token(user_id)

        return {
            "Authorization": f"Bearer {token}"
        }

    def create_organization(self, user_id, name):

        response = self.client.post(
            "/organizations",
            json={"name": name},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 201)

        return response.json()["id"]

    def add_organization_member(
        self,
        organization_id,
        user_id,
        role,
    ):

        db = TestingSessionLocal()

        try:

            membership = OrganizationMember(
                organization_id=organization_id,
                user_id=user_id,
                role=role,
            )

            db.add(membership)
            db.commit()

        finally:
            db.close()

    def create_test_invitation(
        self,
        email,
        role="member",
    ):

        owner_id = self.create_verified_user(
            "invitation-test-owner@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Invitation Acceptance Test",
        )

        db = TestingSessionLocal()

        try:

            invitation, token = create_invitation(
                db=db,
                organization_id=organization_id,
                invited_by_user_id=owner_id,
                email=email,
                role=role,
            )

            invitation_id = invitation.id

            return invitation_id, token, organization_id

        finally:
            db.close()

    def get_organization_owner_id(self, organization_id):

        db = TestingSessionLocal()

        try:

            owner = db.query(OrganizationMember).filter(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.role == "owner",
            ).first()

            self.assertIsNotNone(owner)

            return owner.user_id

        finally:
            db.close()

    # --------------------------------------------------
    # HEALTH CHECK
    # --------------------------------------------------

    def test_health_endpoint(self):

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "healthy",
        )

    # --------------------------------------------------
    # ORGANIZATION CREATION
    # --------------------------------------------------

    def test_create_organization(self):

        user_id = self.create_verified_user(
            "owner@example.com"
        )

        response = self.client.post(
            "/organizations",
            json={"name": "NEXUS Test Organization"},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.json()["name"],
            "NEXUS Test Organization",
        )

        self.assertEqual(
            response.json()["role"],
            "owner",
        )

    # --------------------------------------------------
    # ORGANIZATION LIST
    # --------------------------------------------------

    def test_list_my_organizations(self):

        user_id = self.create_verified_user(
            "list@example.com"
        )

        headers = self.get_auth_headers(user_id)

        self.client.post(
            "/organizations",
            json={"name": "Organization One"},
            headers=headers,
        )

        self.client.post(
            "/organizations",
            json={"name": "Organization Two"},
            headers=headers,
        )

        response = self.client.get(
            "/organizations",
            headers=headers,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(len(response.json()), 2)

    # --------------------------------------------------
    # AUTHENTICATION
    # --------------------------------------------------

    def test_organizations_require_authentication(self):

        response = self.client.get("/organizations")

        self.assertIn(response.status_code, (401, 403))

    def test_malformed_jwt_is_rejected(self):

        headers = {
            "Authorization": "Bearer this-is-not-a-valid-jwt"
        }

        response = self.client.get(
            "/organizations",
            headers=headers,
        )

        self.assertEqual(response.status_code, 401)

    def test_invalid_jwt_signature_is_rejected(self):

        user_id = self.create_verified_user(
            "invalid_signature@example.com"
        )

        token = create_access_token(user_id)

        token_parts = token.split(".")
        token_parts[2] = "invalidsignature"

        invalid_token = ".".join(token_parts)

        response = self.client.get(
            "/organizations",
            headers={
                "Authorization": f"Bearer {invalid_token}"
            },
        )

        self.assertEqual(response.status_code, 401)

    def test_expired_jwt_is_rejected(self):

        user_id = self.create_verified_user(
            "expired_token@example.com"
        )

        with patch("app.token.ACCESS_TOKEN_EXPIRE_MINUTES", -1):
            expired_token = create_access_token(user_id)

        response = self.client.get(
            "/organizations",
            headers={
                "Authorization": f"Bearer {expired_token}"
            },
        )

        self.assertEqual(response.status_code, 401)

    def test_jwt_for_nonexistent_user_is_rejected(self):

        token = create_access_token(999999)

        response = self.client.get(
            "/organizations",
            headers={
                "Authorization": f"Bearer {token}"
            },
        )

        self.assertEqual(response.status_code, 401)

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------

    def test_dashboard_overview(self):

        user_id = self.create_verified_user(
            "dashboard@example.com"
        )

        headers = self.get_auth_headers(user_id)

        self.client.post(
            "/organizations",
            json={"name": "Dashboard Organization"},
            headers=headers,
        )

        response = self.client.get(
            "/dashboard/overview",
            headers=headers,
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["statistics"]["total_organizations"],
            1,
        )

        self.assertEqual(
            data["user"]["email"],
            "dashboard@example.com",
        )

    # --------------------------------------------------
    # INVITATION ACCESS CONTROL
    # --------------------------------------------------

    def test_member_cannot_view_invitations(self):

        owner_id = self.create_verified_user(
            "owner@example.com"
        )

        member_id = self.create_verified_user(
            "member@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "RBAC Test Organization",
        )

        self.add_organization_member(
            organization_id,
            member_id,
            "member",
        )

        response = self.client.get(
            f"/organizations/{organization_id}/invitations",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_can_view_invitations(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "view-owner@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        response = self.client.get(
            f"/organizations/{organization_id}/invitations",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["organization_id"],
            organization_id,
        )

        self.assertEqual(
            data["total_invitations"],
            1,
        )

        self.assertEqual(
            len(data["invitations"]),
            1,
        )

        self.assertEqual(
            data["invitations"][0]["id"],
            invitation_id,
        )

    def test_admin_can_view_invitations(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "view-admin@example.com"
            )
        )

        admin_id = self.create_verified_user(
            "invitation-view-admin@example.com"
        )

        self.add_organization_member(
            organization_id,
            admin_id,
            "admin",
        )

        response = self.client.get(
            f"/organizations/{organization_id}/invitations",
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["total_invitations"],
            1,
        )

        self.assertEqual(
            len(data["invitations"]),
            1,
        )

        self.assertEqual(
            data["invitations"][0]["id"],
            invitation_id,
        )

    # --------------------------------------------------
    # CROSS ORGANIZATION SECURITY
    # --------------------------------------------------

    def test_user_cannot_access_another_organizations_invitations(self):

        user_a_id = self.create_verified_user(
            "usera@example.com"
        )

        user_b_id = self.create_verified_user(
            "userb@example.com"
        )

        organization_b_id = self.create_organization(
            user_b_id,
            "Organization B",
        )

        self.create_organization(
            user_a_id,
            "Organization A",
        )

        response = self.client.get(
            f"/organizations/{organization_b_id}/invitations",
            headers=self.get_auth_headers(user_a_id),
        )

        self.assertIn(response.status_code, (403, 404))

    # --------------------------------------------------
    # OWNER INVITATION CREATION
    # --------------------------------------------------

    @patch("app.main.send_email")
    def test_owner_can_invite_member(self, mock_send_email):

        owner_id = self.create_verified_user(
            "invitation-owner@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Invitation Test Organization",
        )

        mock_send_email.return_value = {
            "mode": "console",
            "sent": False,
            "simulated": True,
            "message": "Email simulated locally.",
        }

        response = self.client.post(
            f"/organizations/{organization_id}/invitations",
            json={
                "email": "newmember@example.com",
                "role": "member",
            },
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 201)

        data = response.json()

        self.assertEqual(
            data["delivery_status"],
            "simulated",
        )

        self.assertEqual(
            data["email"],
            "newmember@example.com",
        )

        self.assertEqual(data["role"], "member")

        self.assertIn("invitation_id", data)

        self.assertNotIn("token", data)

        self.assertNotIn("token_hash", data)

        mock_send_email.assert_called_once()

        db = TestingSessionLocal()

        try:

            invitation = (
                db.query(OrganizationInvitation)
                .filter(
                    OrganizationInvitation.id
                    == data["invitation_id"]
                )
                .first()
            )

            self.assertIsNotNone(invitation)

            self.assertEqual(
                invitation.email,
                "newmember@example.com",
            )

            self.assertEqual(
                invitation.organization_id,
                organization_id,
            )

            self.assertEqual(invitation.role, "member")

            self.assertIsNone(invitation.accepted_at)

            self.assertIsNone(invitation.revoked_at)

        finally:
            db.close()

    # --------------------------------------------------
    @patch("app.main.send_email")
    def test_email_failure_does_not_revoke_accepted_invitation(
        self,
        mock_send_email,
    ):
        owner_id = self.create_verified_user("race-owner@example.com")
        recipient_id = self.create_verified_user("race-recipient@example.com")

        organization_id = self.create_organization(
            owner_id,
            "Email Failure Race Organization",
        )

        acceptance_result = {}

        def accept_then_fail(**kwargs):
            html_content = kwargs["html_content"]

            token = (
                html_content
                .split(
                    "Use the following invitation token to accept:</p>"
                )[1]
                .split("<strong>", 1)[1]
                .split("</strong>", 1)[0]
            )

            acceptance_response = self.client.post(
                "/invitations/accept",
                json={"token": token},
                headers=self.get_auth_headers(recipient_id),
            )

            acceptance_result["status_code"] = acceptance_response.status_code

            raise RuntimeError("Simulated email delivery failure")

        mock_send_email.side_effect = accept_then_fail

        response = self.client.post(
            f"/organizations/{organization_id}/invitations",
            json={
                "email": "race-recipient@example.com",
                "role": "member",
            },
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(acceptance_result["status_code"], 200)

        db = TestingSessionLocal()
        try:
            invitation = (
                db.query(OrganizationInvitation)
                .filter(
                    OrganizationInvitation.organization_id == organization_id,
                    OrganizationInvitation.email == "race-recipient@example.com",
                )
                .first()
            )

            self.assertIsNotNone(invitation)
            self.assertIsNotNone(invitation.accepted_at)
            self.assertIsNone(invitation.revoked_at)

            membership = (
                db.query(OrganizationMember)
                .filter(
                    OrganizationMember.organization_id == organization_id,
                    OrganizationMember.user_id == recipient_id,
                )
                .first()
            )

            self.assertIsNotNone(membership)
        finally:
            db.close()
    # ADMIN INVITATION PERMISSIONS
    # --------------------------------------------------

    @patch("app.main.send_email")
    def test_admin_can_invite_member(self, mock_send_email):

        owner_id = self.create_verified_user(
            "admin-owner@example.com"
        )

        admin_id = self.create_verified_user(
            "admin@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Admin Permission Test",
        )

        self.add_organization_member(
            organization_id,
            admin_id,
            "admin",
        )

        mock_send_email.return_value = {
            "mode": "console",
            "sent": False,
            "simulated": True,
            "message": "Email simulated locally.",
        }

        response = self.client.post(
            f"/organizations/{organization_id}/invitations",
            json={
                "email": "admin-invited-member@example.com",
                "role": "member",
            },
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.json()["role"],
            "member",
        )

        mock_send_email.assert_called_once()

    def test_admin_cannot_invite_another_admin(self):

        owner_id = self.create_verified_user(
            "restricted-owner@example.com"
        )

        admin_id = self.create_verified_user(
            "restricted-admin@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Admin Restriction Test",
        )

        self.add_organization_member(
            organization_id,
            admin_id,
            "admin",
        )

        response = self.client.post(
            f"/organizations/{organization_id}/invitations",
            json={
                "email": "another-admin@example.com",
                "role": "admin",
            },
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            response.json()["detail"],
            "You do not have permission to invite administrators.",
        )

    # --------------------------------------------------
    # INVITATION REVOCATION
    # --------------------------------------------------

    def test_owner_can_revoke_pending_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "revoke-owner@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "revoked",
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            self.assertIsNotNone(invitation)

            self.assertIsNotNone(invitation.revoked_at)

        finally:
            db.close()

    def test_admin_can_revoke_pending_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "revoke-admin@example.com"
            )
        )

        admin_id = self.create_verified_user(
            "revoke-test-admin@example.com"
        )

        self.add_organization_member(
            organization_id,
            admin_id,
            "admin",
        )

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "revoked",
        )

    def test_member_cannot_revoke_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "revoke-member@example.com"
            )
        )

        member_id = self.create_verified_user(
            "revoke-test-member@example.com"
        )

        self.add_organization_member(
            organization_id,
            member_id,
            "member",
        )

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_revoked_invitation_cannot_be_accepted_after_api_revocation(self):

        user_id = self.create_verified_user(
            "api-revoked@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "api-revoked@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        revoke_response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(revoke_response.status_code, 200)

        accept_response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(accept_response.status_code, 400)

    def test_cannot_revoke_already_revoked_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "already-revoked@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.revoked_at = datetime.now(timezone.utc)

            db.commit()

        finally:
            db.close()

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 409)

    def test_cannot_revoke_accepted_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "already-accepted@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.accepted_at = datetime.now(timezone.utc)

            db.commit()

        finally:
            db.close()

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 409)

    def test_cannot_revoke_expired_invitation(self):

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "expired-revoke@example.com"
            )
        )

        owner_id = self.get_organization_owner_id(
            organization_id
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.expires_at = (
                datetime.now(timezone.utc) - timedelta(days=1)
            )

            db.commit()

        finally:
            db.close()

        response = self.client.delete(
            f"/organizations/{organization_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 409)

    def test_cannot_revoke_another_organizations_invitation(self):

        invitation_id, token, organization_a_id = (
            self.create_test_invitation(
                "cross-org-revoke@example.com"
            )
        )

        owner_b_id = self.create_verified_user(
            "cross-org-owner-b@example.com"
        )

        organization_b_id = self.create_organization(
            owner_b_id,
            "Cross Organization B",
        )

        response = self.client.delete(
            f"/organizations/{organization_b_id}/invitations/{invitation_id}",
            headers=self.get_auth_headers(owner_b_id),
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # INVITATION ACCEPTANCE
    # --------------------------------------------------

    def test_user_can_accept_invitation(self):

        user_id = self.create_verified_user(
            "newmember@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "newmember@example.com",
                "member",
            )
        )

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(
            data["organization_id"],
            organization_id,
        )

        self.assertEqual(data["role"], "member")

        db = TestingSessionLocal()

        try:

            membership = db.query(OrganizationMember).filter(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == user_id,
            ).first()

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            self.assertIsNotNone(membership)

            self.assertEqual(membership.role, "member")

            self.assertIsNotNone(invitation.accepted_at)

        finally:
            db.close()

    def test_invalid_invitation_token(self):

        user_id = self.create_verified_user(
            "invalid-token@example.com"
        )

        response = self.client.post(
            "/invitations/accept",
            json={"token": "invalid-token-value-123456"},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 400)

    def test_expired_invitation_cannot_be_accepted(self):

        user_id = self.create_verified_user(
            "expired@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "expired@example.com"
            )
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.expires_at = (
                datetime.now(timezone.utc) - timedelta(days=1)
            )

            db.commit()

        finally:
            db.close()

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 400)

    def test_revoked_invitation_cannot_be_accepted(self):

        user_id = self.create_verified_user(
            "revoked@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "revoked@example.com"
            )
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.revoked_at = datetime.now(timezone.utc)

            db.commit()

        finally:
            db.close()

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 400)

    def test_already_accepted_invitation_cannot_be_accepted_again(self):

        user_id = self.create_verified_user(
            "accepted@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "accepted@example.com"
            )
        )

        db = TestingSessionLocal()

        try:

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            invitation.accepted_at = datetime.now(timezone.utc)

            db.commit()

        finally:
            db.close()

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 409)

    def test_different_email_cannot_accept_invitation(self):

        user_id = self.create_verified_user(
            "different-user@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "actual-invitee@example.com"
            )
        )

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_unverified_user_cannot_accept_invitation(self):

        owner_id = self.create_verified_user(
            "unverified-owner@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Unverified Invitation Test",
        )

        db = TestingSessionLocal()

        try:

            invitation, token = create_invitation(
                db=db,
                organization_id=organization_id,
                invited_by_user_id=owner_id,
                email="unverified-user@example.com",
                role="member",
            )

            user = User(
                name="Unverified User",
                email="unverified-user@example.com",
                hashed_password=hash_password(
                    "StrongTestPassword123!"
                ),
                email_verified=False,
            )

            db.add(user)
            db.commit()
            db.refresh(user)

            user_id = user.id

        finally:
            db.close()

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_existing_member_cannot_accept_invitation(self):

        user_id = self.create_verified_user(
            "existing-member@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "existing-member@example.com"
            )
        )

        self.add_organization_member(
            organization_id,
            user_id,
            "member",
        )

        response = self.client.post(
            "/invitations/accept",
            json={"token": token},
            headers=self.get_auth_headers(user_id),
        )

        self.assertEqual(response.status_code, 409)

    # --------------------------------------------------
    # ORGANIZATION OWNER AUTHORIZATION
    # --------------------------------------------------

    def test_owner_can_access_owner_check(self):

        owner_id = self.create_verified_user(
            "owner_check@example.com"
        )

        headers = self.get_auth_headers(owner_id)

        create_response = self.client.post(
            "/organizations",
            json={"name": "Owner Check Organization"},
            headers=headers,
        )

        self.assertEqual(create_response.status_code, 201)

        organization_id = create_response.json()["id"]

        response = self.client.get(
            f"/organizations/{organization_id}/owner-check",
            headers=headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "owner")

    def test_unauthorized_user_cannot_access_owner_check(self):

        owner_id = self.create_verified_user(
            "owner_private@example.com"
        )

        other_user_id = self.create_verified_user(
            "outsider@example.com"
        )

        owner_headers = self.get_auth_headers(owner_id)
        other_headers = self.get_auth_headers(other_user_id)

        create_response = self.client.post(
            "/organizations",
            json={"name": "Private Organization"},
            headers=owner_headers,
        )

        self.assertEqual(create_response.status_code, 201)

        organization_id = create_response.json()["id"]

        response = self.client.get(
            f"/organizations/{organization_id}/owner-check",
            headers=other_headers,
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_can_delete_organization(self):

        owner_id = self.create_verified_user(
            "delete-owner@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Owner Deletion Test"
        )

        response = self.client.delete(
            f"/organizations/{organization_id}",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "Organization deleted successfully.",
        )


    def test_admin_cannot_delete_organization(self):

        owner_id = self.create_verified_user(
            "delete-admin-owner@example.com"
        )

        admin_id = self.create_verified_user(
            "delete-admin@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Admin Deletion Test"
        )

        self.add_organization_member(
            organization_id,
            admin_id,
            "admin",
        )

        response = self.client.delete(
            f"/organizations/{organization_id}",
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 403)

        owner_check = self.client.get(
            f"/organizations/{organization_id}/owner-check",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(owner_check.status_code, 200)


    def test_member_cannot_delete_organization(self):

        owner_id = self.create_verified_user(
            "delete-member-owner@example.com"
        )

        member_id = self.create_verified_user(
            "delete-member@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Member Deletion Test"
        )

        self.add_organization_member(
            organization_id,
            member_id,
            "member",
        )

        response = self.client.delete(
            f"/organizations/{organization_id}",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 403)

        owner_check = self.client.get(
            f"/organizations/{organization_id}/owner-check",
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(owner_check.status_code, 200)

    def test_simultaneous_invitation_acceptance(self):

        user_id = self.create_verified_user(
            "concurrent-member@example.com"
        )

        invitation_id, token, organization_id = (
            self.create_test_invitation(
                "concurrent-member@example.com",
                "member",
            )
        )

        barrier = Barrier(2)

        def accept_invitation():

            with TestClient(app) as client:

                barrier.wait()

                return client.post(
                    "/invitations/accept",
                    json={"token": token},
                    headers=self.get_auth_headers(user_id),
                )

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(accept_invitation),
                executor.submit(accept_invitation),
            ]

            responses = [
                future.result()
                for future in futures
            ]

        status_codes = sorted(
            response.status_code
            for response in responses
        )

        self.assertEqual(status_codes, [200, 409])

        db = TestingSessionLocal()

        try:

            memberships = db.query(OrganizationMember).filter(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == user_id,
            ).all()

            invitation = db.query(OrganizationInvitation).filter(
                OrganizationInvitation.id == invitation_id
            ).first()

            self.assertEqual(len(memberships), 1)
            self.assertIsNotNone(invitation.accepted_at)

        finally:
            db.close()


    # --------------------------------------------------
    # ORGANIZATION MEMBER ROLE UPDATE
    # --------------------------------------------------

    def test_owner_can_update_member_role(self):

        owner_id = self.create_verified_user("role-owner@example.com")
        member_id = self.create_verified_user("role-member@example.com")

        organization_id = self.create_organization(
            owner_id, "Role Update Test"
        )

        self.add_organization_member(organization_id, member_id, "member")

        promote_response = self.client.patch(
            f"/organizations/{organization_id}/members/{member_id}/role",
            json={"role": "admin"},
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(promote_response.status_code, 200)
        self.assertEqual(promote_response.json()["role"], "admin")

        demote_response = self.client.patch(
            f"/organizations/{organization_id}/members/{member_id}/role",
            json={"role": "member"},
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(demote_response.status_code, 200)
        self.assertEqual(demote_response.json()["role"], "member")

    def test_admin_cannot_update_member_role(self):

        owner_id = self.create_verified_user("role-admin-owner@example.com")
        admin_id = self.create_verified_user("role-admin@example.com")
        member_id = self.create_verified_user("role-admin-target@example.com")

        organization_id = self.create_organization(
            owner_id, "Admin Role Restriction Test"
        )

        self.add_organization_member(organization_id, admin_id, "admin")
        self.add_organization_member(organization_id, member_id, "member")

        response = self.client.patch(
            f"/organizations/{organization_id}/members/{member_id}/role",
            json={"role": "admin"},
            headers=self.get_auth_headers(admin_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_member_cannot_update_member_role(self):

        owner_id = self.create_verified_user("role-member-owner@example.com")
        actor_id = self.create_verified_user("role-member-actor@example.com")
        target_id = self.create_verified_user("role-member-target@example.com")

        organization_id = self.create_organization(
            owner_id, "Member Role Restriction Test"
        )

        self.add_organization_member(organization_id, actor_id, "member")
        self.add_organization_member(organization_id, target_id, "member")

        response = self.client.patch(
            f"/organizations/{organization_id}/members/{target_id}/role",
            json={"role": "admin"},
            headers=self.get_auth_headers(actor_id),
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_role_cannot_be_changed(self):

        owner_id = self.create_verified_user("protected-role-owner@example.com")

        organization_id = self.create_organization(
            owner_id, "Protected Owner Role Test"
        )

        response = self.client.patch(
            f"/organizations/{organization_id}/members/{owner_id}/role",
            json={"role": "member"},
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 409)

    def test_role_update_member_not_found(self):

        owner_id = self.create_verified_user("missing-role-owner@example.com")

        organization_id = self.create_organization(
            owner_id, "Missing Member Role Test"
        )

        response = self.client.patch(
            f"/organizations/{organization_id}/members/999999/role",
            json={"role": "admin"},
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 404)

    def test_role_update_rejects_invalid_role(self):

        owner_id = self.create_verified_user("invalid-role-owner@example.com")

        organization_id = self.create_organization(
            owner_id, "Invalid Role Test"
        )

        response = self.client.patch(
            f"/organizations/{organization_id}/members/999999/role",
            json={"role": "superadmin"},
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 422)


    # --------------------------------------------------
    # AI CONVERSATION SECURITY TESTS
    # --------------------------------------------------

    def create_shared_conversation(self):

        owner_id = self.create_verified_user(
            "ai-owner@example.com"
        )

        member_id = self.create_verified_user(
            "ai-member@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "AI Conversation Security Test",
        )

        self.add_organization_member(
            organization_id,
            member_id,
            "member",
        )

        response = self.client.post(
            "/ai/conversations",
            json={
                "organization_id": organization_id,
                "title": "Private Conversation",
            },
            headers=self.get_auth_headers(owner_id),
        )

        self.assertEqual(response.status_code, 201)

        conversation_id = response.json()["id"]

        return owner_id, member_id, organization_id, conversation_id

    def test_conversation_list_only_returns_current_users_conversations(self):

        owner_id, member_id, organization_id, conversation_id = (
            self.create_shared_conversation()
        )

        response = self.client.get(
            f"/ai/conversations?organization_id={organization_id}",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_member_cannot_read_another_users_messages(self):

        owner_id, member_id, organization_id, conversation_id = (
            self.create_shared_conversation()
        )

        response = self.client.get(
            f"/ai/conversations/{conversation_id}/messages",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 404)

    def test_member_cannot_rename_another_users_conversation(self):

        owner_id, member_id, organization_id, conversation_id = (
            self.create_shared_conversation()
        )

        response = self.client.patch(
            f"/ai/conversations/{conversation_id}",
            json={"title": "Unauthorized Rename"},
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 404)

    def test_member_cannot_delete_another_users_conversation(self):

        owner_id, member_id, organization_id, conversation_id = (
            self.create_shared_conversation()
        )

        response = self.client.delete(
            f"/ai/conversations/{conversation_id}",
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 404)

    def test_member_cannot_send_message_to_another_users_conversation(self):

        owner_id, member_id, organization_id, conversation_id = (
            self.create_shared_conversation()
        )

        response = self.client.post(
            f"/ai/conversations/{conversation_id}/messages",
            json={"content": "Unauthorized message"},
            headers=self.get_auth_headers(member_id),
        )

        self.assertEqual(response.status_code, 404)

    def test_non_member_cannot_create_conversation(self):

        owner_id = self.create_verified_user(
            "ai-organization-owner@example.com"
        )

        outsider_id = self.create_verified_user(
            "ai-outsider@example.com"
        )

        organization_id = self.create_organization(
            owner_id,
            "Private AI Organization",
        )

        response = self.client.post(
            "/ai/conversations",
            json={
                "organization_id": organization_id,
                "title": "Unauthorized Conversation",
            },
            headers=self.get_auth_headers(outsider_id),
        )

        self.assertEqual(response.status_code, 403)

if __name__ == "__main__":
    unittest.main(verbosity=2)
