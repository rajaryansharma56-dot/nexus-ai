
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Index,
    false
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


# ==================================================
# USER
# ==================================================

class User(Base):
    """Database model for NEXUS AI users."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    email_verified = Column(
        Boolean,
        default=False,
        server_default=false(),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    organization_memberships = relationship(
        "OrganizationMember",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# ==================================================
# EMAIL VERIFICATION
# ==================================================

class EmailVerification(Base):
    """Database model for email OTP verification."""

    __tablename__ = "email_verifications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    otp_hash = Column(String(255), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    attempts = Column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    used_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


# ==================================================
# ORGANIZATION
# ==================================================

class Organization(Base):
    """A business workspace in NEXUS AI."""

    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    members = relationship(
        "OrganizationMember",
        back_populates="organization",
        cascade="all, delete-orphan"
    )

    invitations = relationship(
        "OrganizationInvitation",
        back_populates="organization",
        cascade="all, delete-orphan"
    )


# ==================================================
# ORGANIZATION MEMBERS
# ==================================================

class OrganizationMember(Base):
    """Connects a user to an organization with a role."""

    __tablename__ = "organization_members"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "user_id",
            name="uq_organization_user"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    role = Column(
        String(20),
        nullable=False,
        default="member",
        server_default="member"
    )

    joined_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    organization = relationship(
        "Organization",
        back_populates="members"
    )

    user = relationship(
        "User",
        back_populates="organization_memberships"
    )


# ==================================================
# ORGANIZATION INVITATIONS
# ==================================================

class OrganizationInvitation(Base):
    """Stores invitations to join an organization."""

    __tablename__ = "organization_invitations"

    __table_args__ = (
        Index(
            "ix_invitation_organization_email",
            "organization_id",
            "email"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    organization_id = Column(
        Integer,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    email = Column(
        String(255),
        nullable=False,
        index=True
    )

    invited_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    role = Column(
        String(20),
        nullable=False,
        default="member",
        server_default="member"
    )

    # Store only a cryptographic hash of the invitation token.
    token_hash = Column(
        String(64),
        unique=True,
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    accepted_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    revoked_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    organization = relationship(
        "Organization",
        back_populates="invitations"
    )
