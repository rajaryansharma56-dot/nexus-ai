from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.dependencies import get_db
from app.models import (
    User,
    Organization,
    OrganizationMember,
    AIConversation,
    AIMessage,
)
from app.services.ai_service import generate_ai_response


router = APIRouter(prefix="/ai", tags=["AI Assistant"])


class ConversationCreate(BaseModel):
    organization_id: int
    title: str = Field(default="New conversation", max_length=200)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200)


def verify_organization_access(
    db: Session,
    organization_id: int,
    user_id: int,
):
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == organization_id,
        OrganizationMember.user_id == user_id,
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this organization.",
        )


def get_accessible_conversation(
    db: Session,
    conversation_id: int,
    user_id: int,
):
    conversation = db.query(AIConversation).filter(
        AIConversation.id == conversation_id
    ).first()

    if not conversation or conversation.user_id != user_id:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    verify_organization_access(
        db,
        conversation.organization_id,
        user_id,
    )

    return conversation


@router.get("/conversations")
def list_conversations(
    organization_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_organization_access(db, organization_id, current_user.id)

    conversations = (
        db.query(AIConversation)
        .filter(
            AIConversation.organization_id == organization_id,
            AIConversation.user_id == current_user.id,
        )
        .order_by(AIConversation.updated_at.desc())
        .all()
    )

    return [
        {
            "id": item.id,
            "title": item.title,
            "organization_id": item.organization_id,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
        }
        for item in conversations
    ]


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_organization_access(db, data.organization_id, current_user.id)

    conversation = AIConversation(
        organization_id=data.organization_id,
        user_id=current_user.id,
        title=data.title.strip() or "New conversation",
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return {
        "id": conversation.id,
        "title": conversation.title,
        "organization_id": conversation.organization_id,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
    }



@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: int,
    data: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_accessible_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    new_title = data.title.strip()

    if not new_title:
        raise HTTPException(
            status_code=422,
            detail="Conversation title cannot be empty.",
        )

    conversation.title = new_title
    conversation.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(conversation)

    return {
        "id": conversation.id,
        "title": conversation.title,
        "organization_id": conversation.organization_id,
        "updated_at": conversation.updated_at,
    }



@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_accessible_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    db.delete(conversation)
    db.commit()

    return None


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_accessible_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )

    return [
        {
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at,
        }
        for message in messages
    ]


@router.post(
    "/conversations/{conversation_id}/messages",
    status_code=status.HTTP_201_CREATED,
)
def send_conversation_message(
    conversation_id: int,
    data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = get_accessible_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    user_content = data.content.strip()

    if not user_content:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty.",
        )

    previous_messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )

    messages = [
        {
            "role": message.role,
            "content": message.content,
        }
        for message in previous_messages
        if message.role in ("user", "assistant")
    ]

    messages.append({
        "role": "user",
        "content": user_content,
    })

    organization = db.query(Organization).filter(
        Organization.id == conversation.organization_id
    ).first()

    membership = db.query(OrganizationMember).filter(
        OrganizationMember.organization_id == conversation.organization_id,
        OrganizationMember.user_id == current_user.id,
    ).first()

    if not organization or not membership:
        raise HTTPException(
            status_code=403,
            detail="Organization access could not be verified.",
        )

    organization_context = {
        "organization_id": organization.id,
        "organization_name": organization.name,
        "user_role": membership.role,
    }

    try:
        ai_content = generate_ai_response(messages, organization_context)

        if not ai_content or not ai_content.strip():
            raise ValueError("AI returned an empty response.")

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable. Please try again.",
        ) from exc

    if (
        not previous_messages
        and conversation.title == "New conversation"
    ):
        conversation.title = user_content[:60].strip()
    user_message = AIMessage(
        conversation_id=conversation.id,
        role="user",
        content=user_content,
    )

    assistant_message = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=ai_content.strip(),
    )

    conversation.updated_at = datetime.now(timezone.utc)

    db.add_all([user_message, assistant_message])

    try:
        db.commit()
        db.refresh(user_message)
        db.refresh(assistant_message)
        db.refresh(conversation)

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save conversation messages.",
        ) from exc

    return {
        "conversation_id": conversation.id,
        "title": conversation.title,
        "updated_at": conversation.updated_at,
        "user_message": {
            "id": user_message.id,
            "role": user_message.role,
            "content": user_message.content,
            "created_at": user_message.created_at,
        },
        "assistant_message": {
            "id": assistant_message.id,
            "role": assistant_message.role,
            "content": assistant_message.content,
            "created_at": assistant_message.created_at,
        },
    }
