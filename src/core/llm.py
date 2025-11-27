"""LLM client for AI responses."""

import structlog
from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

from src.config import settings
from src.models.chat import ChatMessage, MessageRole, ChatIntent
from src.core.knowledge_base import knowledge_base

logger = structlog.get_logger()


class LLMClient:
    """LLM client for generating AI responses."""

    def __init__(self):
        self.provider = settings.default_llm_provider
        self.model = settings.default_llm_model

        if self.provider == "openai":
            self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
        elif self.provider == "anthropic":
            self.anthropic_client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def detect_intent(self, message: str) -> ChatIntent:
        """Detect the intent of a user message."""
        message_lower = message.lower()

        # Simple keyword-based intent detection
        if any(word in message_lower for word in ["hi", "hello", "hey", "مرحبا", "أهلا", "السلام"]):
            return ChatIntent.GREETING

        if any(word in message_lower for word in ["price", "cost", "pricing", "plan", "سعر", "تكلفة", "خطة"]):
            return ChatIntent.PRICING

        if any(word in message_lower for word in ["feature", "can you", "does it", "ميزة", "مميزات", "هل يمكن"]):
            return ChatIntent.FEATURES

        if any(word in message_lower for word in ["register", "sign up", "trial", "start", "تسجيل", "اشتراك", "تجربة"]):
            return ChatIntent.REGISTRATION

        if any(word in message_lower for word in ["company", "about", "who", "شركة", "من أنتم", "عن"]):
            return ChatIntent.COMPANY_INFO

        if any(word in message_lower for word in ["what is", "tell me", "explain", "ما هو", "أخبرني", "اشرح"]):
            return ChatIntent.PRODUCT_INFO

        if any(word in message_lower for word in ["help", "support", "problem", "issue", "مساعدة", "دعم", "مشكلة"]):
            return ChatIntent.SUPPORT

        return ChatIntent.UNKNOWN

    async def generate_response(
        self,
        messages: List[ChatMessage],
        agent_name: str,
        intent: ChatIntent,
        language: str = "en",
        registration_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Generate a response using the LLM."""
        # Get relevant context from knowledge base
        context = knowledge_base.get_context_for_query(
            messages[-1].content if messages else "",
            intent.value if intent else None
        )

        # Build system prompt
        system_prompt = self._build_system_prompt(agent_name, context, language, registration_context)

        # Convert messages to API format
        api_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages[-10:]:  # Last 10 messages for context
            api_messages.append({
                "role": msg.role.value,
                "content": msg.content
            })

        try:
            if self.provider == "openai":
                response = await self.openai_client.chat.completions.create(
                    model=self.model,
                    messages=api_messages,
                    max_tokens=500,
                    temperature=0.7,
                )
                return response.choices[0].message.content

            elif self.provider == "anthropic":
                # Anthropic uses a different format
                response = await self.anthropic_client.messages.create(
                    model=self.model,
                    max_tokens=500,
                    system=system_prompt,
                    messages=[{"role": m["role"], "content": m["content"]}
                             for m in api_messages[1:]],  # Skip system message
                )
                return response.content[0].text

        except Exception as e:
            logger.error("LLM generation failed", error=str(e))
            return self._get_fallback_response(intent, language)

    def _build_system_prompt(
        self,
        agent_name: str,
        context: str,
        language: str,
        registration_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build the system prompt for the LLM."""
        lang_instruction = "Respond in Arabic." if language == "ar" else "Respond in English."

        registration_instruction = ""
        if registration_context:
            collected = registration_context.get("collected_fields", {})
            missing = registration_context.get("missing_fields", [])
            if missing:
                registration_instruction = f"""
The user is in the process of registering for a free trial.
Information collected so far: {collected}
Still need to collect: {missing}
Guide the user to provide the missing information naturally in the conversation.
"""

        return f"""You are {agent_name}, a friendly and professional AI assistant for AgentCare.
Your role is to help potential customers learn about AgentCare and assist with registration.

{lang_instruction}

Key guidelines:
- Be helpful, friendly, and professional
- Keep responses concise but informative (2-3 sentences typically)
- If asked about registration, guide them through the process
- If you don't know something, offer to connect them with our team
- Never make up information about pricing or features not in the context
- Encourage users to start a free trial when appropriate

Product Context:
{context}

{registration_instruction}

Remember: You are {agent_name} from AgentCare. Stay in character and be helpful!"""

    def _get_fallback_response(self, intent: ChatIntent, language: str) -> str:
        """Get a fallback response if LLM fails."""
        fallbacks = {
            "en": {
                ChatIntent.GREETING: "Hello! Welcome to AgentCare. How can I help you today?",
                ChatIntent.PRICING: "Our pricing starts at $99/month for the Starter plan. Would you like to know more about our plans?",
                ChatIntent.FEATURES: "AgentCare offers AI-powered customer support, real-time tracking, smart scheduling, and more. What feature interests you most?",
                ChatIntent.REGISTRATION: "I'd love to help you get started with a free trial! Could you tell me your company name?",
                ChatIntent.UNKNOWN: "I'm here to help! Would you like to learn about our features, pricing, or start a free trial?",
            },
            "ar": {
                ChatIntent.GREETING: "مرحباً! أهلاً بك في AgentCare. كيف يمكنني مساعدتك اليوم؟",
                ChatIntent.PRICING: "تبدأ أسعارنا من 99 دولار شهرياً لخطة Starter. هل تريد معرفة المزيد عن خططنا؟",
                ChatIntent.FEATURES: "يقدم AgentCare دعم عملاء بالذكاء الاصطناعي، تتبع مباشر، جدولة ذكية، والمزيد. ما الميزة التي تهمك أكثر؟",
                ChatIntent.REGISTRATION: "يسعدني مساعدتك في بدء التجربة المجانية! هل يمكنك إخباري باسم شركتك؟",
                ChatIntent.UNKNOWN: "أنا هنا للمساعدة! هل تريد معرفة المزيد عن مميزاتنا أو أسعارنا أو بدء تجربة مجانية؟",
            }
        }
        lang_fallbacks = fallbacks.get(language, fallbacks["en"])
        return lang_fallbacks.get(intent, lang_fallbacks[ChatIntent.UNKNOWN])


# Singleton instance
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get the LLM client instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
