"""Chat models for conversation handling."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class MessageRole(str, Enum):
    """Message sender role."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatIntent(str, Enum):
    """Detected chat intent."""
    GREETING = "greeting"
    PRODUCT_INFO = "product_info"
    PRICING = "pricing"
    FEATURES = "features"
    REGISTRATION = "registration"
    SUPPORT = "support"
    COMPANY_INFO = "company_info"
    FAQ = "faq"
    UNKNOWN = "unknown"


class ChatMessage(BaseModel):
    """Single chat message."""
    id: UUID = Field(default_factory=uuid4)
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class SuggestionChip(BaseModel):
    """Suggestion chip for quick replies."""
    label: str
    value: str
    icon: Optional[str] = None


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="en")
    metadata: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    session_id: str
    message: str
    agent_name: str
    agent_avatar: Optional[str] = None
    suggestions: List[SuggestionChip] = []
    intent: ChatIntent = ChatIntent.UNKNOWN
    requires_registration: bool = False
    registration_data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationContext(BaseModel):
    """Conversation context for maintaining state."""
    session_id: str
    agent_id: str
    agent_name: str
    messages: List[ChatMessage] = []
    current_intent: Optional[ChatIntent] = None
    registration_state: Optional[Dict[str, Any]] = None
    language: str = "en"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
