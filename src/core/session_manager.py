"""Session manager for chat conversations."""

import structlog
from datetime import datetime, timedelta
from typing import Dict, Optional
from uuid import uuid4
import json

from src.config import settings
from src.models.chat import ConversationContext, ChatMessage
from src.models.agent import Agent, AgentPersonality

logger = structlog.get_logger()

# Try to import redis, fall back to in-memory storage
try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using in-memory session storage")


class SessionManager:
    """Manages chat sessions and conversation context."""

    def __init__(self):
        self._redis_client: Optional[redis.Redis] = None
        self._memory_store: Dict[str, ConversationContext] = {}
        self._session_ttl = 3600  # 1 hour

    async def _get_redis(self) -> Optional[redis.Redis]:
        """Get Redis client if available."""
        if not REDIS_AVAILABLE:
            return None

        if self._redis_client is None:
            try:
                self._redis_client = redis.from_url(
                    settings.redis_url,
                    encoding="utf-8",
                    decode_responses=True
                )
                await self._redis_client.ping()
            except Exception as e:
                logger.warning("Redis connection failed, using memory storage", error=str(e))
                return None

        return self._redis_client

    async def create_session(self, language: str = "en") -> ConversationContext:
        """Create a new chat session with a random agent."""
        session_id = str(uuid4())
        agent = Agent.get_random()

        context = ConversationContext(
            session_id=session_id,
            agent_id=agent.id,
            agent_name=agent.name,
            messages=[],
            language=language,
        )

        await self._save_session(context)
        logger.info("Created new session", session_id=session_id, agent=agent.name)

        return context

    async def get_session(self, session_id: str) -> Optional[ConversationContext]:
        """Get an existing session."""
        redis_client = await self._get_redis()

        if redis_client:
            try:
                data = await redis_client.get(f"session:{session_id}")
                if data:
                    return ConversationContext.model_validate_json(data)
            except Exception as e:
                logger.error("Redis get failed", error=str(e))

        # Fall back to memory store
        return self._memory_store.get(session_id)

    async def _save_session(self, context: ConversationContext):
        """Save session to storage."""
        redis_client = await self._get_redis()

        if redis_client:
            try:
                await redis_client.setex(
                    f"session:{context.session_id}",
                    self._session_ttl,
                    context.model_dump_json()
                )
                return
            except Exception as e:
                logger.error("Redis save failed", error=str(e))

        # Fall back to memory store
        self._memory_store[context.session_id] = context
        self._cleanup_old_sessions()

    async def add_message(
        self,
        session_id: str,
        message: ChatMessage
    ) -> Optional[ConversationContext]:
        """Add a message to a session."""
        context = await self.get_session(session_id)
        if not context:
            return None

        context.messages.append(message)
        context.last_activity = datetime.utcnow()
        await self._save_session(context)

        return context

    async def update_registration_state(
        self,
        session_id: str,
        registration_state: Dict
    ) -> Optional[ConversationContext]:
        """Update the registration state for a session."""
        context = await self.get_session(session_id)
        if not context:
            return None

        context.registration_state = registration_state
        context.last_activity = datetime.utcnow()
        await self._save_session(context)

        return context

    async def get_agent(self, session_id: str) -> Optional[AgentPersonality]:
        """Get the agent for a session."""
        context = await self.get_session(session_id)
        if not context:
            return None
        return Agent.get_by_id(context.agent_id)

    def _cleanup_old_sessions(self):
        """Clean up old sessions from memory store."""
        cutoff = datetime.utcnow() - timedelta(seconds=self._session_ttl)
        old_sessions = [
            sid for sid, ctx in self._memory_store.items()
            if ctx.last_activity < cutoff
        ]
        for sid in old_sessions:
            del self._memory_store[sid]


# Singleton instance
session_manager = SessionManager()
