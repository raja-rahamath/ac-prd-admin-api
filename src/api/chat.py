"""Chat endpoints for public AI assistant."""

import structlog
from fastapi import APIRouter, HTTPException
from datetime import datetime

from src.models.chat import (
    ChatRequest,
    ChatResponse,
    ChatMessage,
    MessageRole,
    SuggestionChip,
)
from src.models.agent import Agent
from src.core.session_manager import session_manager
from src.core.llm import get_llm_client
from src.core.knowledge_base import knowledge_base
from src.services.registration_handler import registration_handler
from src.services.email_service import email_service
from pydantic import BaseModel, EmailStr

router = APIRouter()


class EmailTranscriptRequest(BaseModel):
    """Request to email chat transcript."""
    session_id: str
    email: EmailStr
    name: str = "Valued Customer"


logger = structlog.get_logger()


@router.post("/start")
async def start_chat(language: str = "en"):
    """Start a new chat session and get initial greeting."""
    # Create new session with random agent
    context = await session_manager.create_session(language)
    agent = Agent.get_by_id(context.agent_id)

    if not agent:
        raise HTTPException(status_code=500, detail="Failed to assign agent")

    # Get greeting based on language
    greeting = agent.greeting_ar if language == "ar" else agent.greeting_en

    # Get initial suggestions
    suggestions = knowledge_base.get_suggestions_for_intent("greeting", language)

    return ChatResponse(
        session_id=context.session_id,
        message=greeting,
        agent_name=agent.name_ar if language == "ar" else agent.name,
        agent_avatar=agent.avatar_url,
        suggestions=[SuggestionChip(**s) for s in suggestions],
        intent="greeting",
    )


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """Send a message and get a response."""
    logger.info("Chat message received", session_id=request.session_id, message=request.message[:50])

    # Get or create session
    if request.session_id:
        context = await session_manager.get_session(request.session_id)
        if not context:
            # Session expired, create new one
            context = await session_manager.create_session(request.language)
    else:
        context = await session_manager.create_session(request.language)

    agent = Agent.get_by_id(context.agent_id)
    if not agent:
        raise HTTPException(status_code=500, detail="Agent not found")

    # Add user message to context
    user_message = ChatMessage(
        role=MessageRole.USER,
        content=request.message,
    )
    await session_manager.add_message(context.session_id, user_message)

    # Get LLM client
    llm = get_llm_client()

    # Detect intent
    intent = await llm.detect_intent(request.message)
    logger.info("Intent detected", intent=intent.value)

    # Check if this is a registration flow
    requires_registration = False
    registration_data = None

    if intent.value == "registration" or context.registration_state:
        # Handle registration flow
        reg_result = await registration_handler.process_message(
            message=request.message,
            session_id=context.session_id,
            current_state=context.registration_state,
            language=request.language,
        )

        if reg_result.get("complete"):
            # Registration data is complete
            registration_data = reg_result.get("data")
            requires_registration = True
            response_text = reg_result.get("message", "Great! I have all the information needed.")
        else:
            # Update registration state
            await session_manager.update_registration_state(
                context.session_id,
                reg_result.get("state", {})
            )
            response_text = reg_result.get("message", "")

            if not response_text:
                # Generate response with registration context
                context = await session_manager.get_session(context.session_id)
                response_text = await llm.generate_response(
                    messages=context.messages,
                    agent_name=agent.name,
                    intent=intent,
                    language=request.language,
                    registration_context=reg_result.get("state"),
                )
    else:
        # Generate normal response
        context = await session_manager.get_session(context.session_id)
        response_text = await llm.generate_response(
            messages=context.messages,
            agent_name=agent.name,
            intent=intent,
            language=request.language,
        )

    # Add assistant message to context
    assistant_message = ChatMessage(
        role=MessageRole.ASSISTANT,
        content=response_text,
    )
    await session_manager.add_message(context.session_id, assistant_message)

    # Get suggestions based on intent
    suggestions = knowledge_base.get_suggestions_for_intent(intent.value, request.language)

    return ChatResponse(
        session_id=context.session_id,
        message=response_text,
        agent_name=agent.name_ar if request.language == "ar" else agent.name,
        agent_avatar=agent.avatar_url,
        suggestions=[SuggestionChip(**s) for s in suggestions],
        intent=intent,
        requires_registration=requires_registration,
        registration_data=registration_data,
    )


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """Get session information."""
    context = await session_manager.get_session(session_id)
    if not context:
        raise HTTPException(status_code=404, detail="Session not found")

    agent = Agent.get_by_id(context.agent_id)

    return {
        "session_id": context.session_id,
        "agent_id": context.agent_id,
        "agent_name": agent.name if agent else "Unknown",
        "message_count": len(context.messages),
        "language": context.language,
        "created_at": context.created_at.isoformat(),
        "last_activity": context.last_activity.isoformat(),
    }


@router.post("/transcript/email")
async def email_transcript(request: EmailTranscriptRequest):
    """Send chat transcript via email."""
    logger.info("Email transcript requested", session_id=request.session_id, email=request.email)

    # Get session
    context = await session_manager.get_session(request.session_id)
    if not context:
        raise HTTPException(status_code=404, detail="Session not found or expired")

    # Get agent info
    agent = Agent.get_by_id(context.agent_id)
    agent_name = agent.name if agent else "AgentCare Assistant"

    # Format messages for email
    messages = []
    for msg in context.messages:
        messages.append({
            "role": msg.role.value if hasattr(msg.role, 'value') else msg.role,
            "content": msg.content,
            "timestamp": msg.timestamp.strftime("%H:%M") if hasattr(msg, 'timestamp') and msg.timestamp else "",
        })

    # Send email
    await email_service.send_chat_transcript_email(
        to_email=request.email,
        to_name=request.name,
        session_id=request.session_id,
        messages=messages,
        agent_name=agent_name,
    )

    return {
        "success": True,
        "message": "Chat transcript has been sent to your email",
        "email": request.email,
    }
