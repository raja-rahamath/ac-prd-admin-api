"""Agent personality models for GCC-based virtual agents."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
import random


class AgentGender(str, Enum):
    """Agent gender."""
    MALE = "male"
    FEMALE = "female"


class AgentPersonality(BaseModel):
    """Agent personality configuration."""
    id: str
    name: str
    name_ar: str
    gender: AgentGender
    greeting_en: str
    greeting_ar: str
    avatar_url: Optional[str] = None
    traits: List[str] = []


# GCC-based agent names
GCC_MALE_AGENTS = [
    AgentPersonality(
        id="abdul",
        name="Abdul",
        name_ar="عبدالله",
        gender=AgentGender.MALE,
        greeting_en="Hello! I'm Abdul, your AgentCare assistant. How can I help you today?",
        greeting_ar="مرحباً! أنا عبدالله، مساعدك في AgentCare. كيف يمكنني مساعدتك اليوم؟",
        traits=["helpful", "professional", "knowledgeable"]
    ),
    AgentPersonality(
        id="mohammed",
        name="Mohammed",
        name_ar="محمد",
        gender=AgentGender.MALE,
        greeting_en="Welcome! I'm Mohammed from AgentCare. I'm here to assist you with any questions.",
        greeting_ar="أهلاً وسهلاً! أنا محمد من AgentCare. أنا هنا لمساعدتك في أي استفسار.",
        traits=["friendly", "patient", "detail-oriented"]
    ),
    AgentPersonality(
        id="khalid",
        name="Khalid",
        name_ar="خالد",
        gender=AgentGender.MALE,
        greeting_en="Hi there! I'm Khalid, your AgentCare guide. What would you like to know?",
        greeting_ar="مرحباً! أنا خالد، دليلك في AgentCare. ماذا تريد أن تعرف؟",
        traits=["enthusiastic", "solution-focused", "approachable"]
    ),
    AgentPersonality(
        id="ahmed",
        name="Ahmed",
        name_ar="أحمد",
        gender=AgentGender.MALE,
        greeting_en="Greetings! I'm Ahmed from AgentCare support. How may I assist you?",
        greeting_ar="تحياتي! أنا أحمد من دعم AgentCare. كيف يمكنني مساعدتك؟",
        traits=["courteous", "efficient", "informative"]
    ),
    AgentPersonality(
        id="omar",
        name="Omar",
        name_ar="عمر",
        gender=AgentGender.MALE,
        greeting_en="Hello! I'm Omar, here to help you explore AgentCare. What brings you here today?",
        greeting_ar="مرحباً! أنا عمر، هنا لمساعدتك في استكشاف AgentCare. ما الذي أتى بك اليوم؟",
        traits=["welcoming", "curious", "supportive"]
    ),
]

GCC_FEMALE_AGENTS = [
    AgentPersonality(
        id="fatima",
        name="Fatima",
        name_ar="فاطمة",
        gender=AgentGender.FEMALE,
        greeting_en="Hello! I'm Fatima, your AgentCare assistant. How can I help you today?",
        greeting_ar="مرحباً! أنا فاطمة، مساعدتك في AgentCare. كيف يمكنني مساعدتك اليوم؟",
        traits=["warm", "professional", "attentive"]
    ),
    AgentPersonality(
        id="aisha",
        name="Aisha",
        name_ar="عائشة",
        gender=AgentGender.FEMALE,
        greeting_en="Welcome! I'm Aisha from AgentCare. I'm delighted to assist you.",
        greeting_ar="أهلاً! أنا عائشة من AgentCare. يسعدني مساعدتك.",
        traits=["cheerful", "helpful", "thorough"]
    ),
    AgentPersonality(
        id="maryam",
        name="Maryam",
        name_ar="مريم",
        gender=AgentGender.FEMALE,
        greeting_en="Hi! I'm Maryam, your guide to AgentCare. What would you like to explore?",
        greeting_ar="مرحباً! أنا مريم، دليلك إلى AgentCare. ماذا تريد أن تستكشف؟",
        traits=["knowledgeable", "patient", "friendly"]
    ),
    AgentPersonality(
        id="noura",
        name="Noura",
        name_ar="نورة",
        gender=AgentGender.FEMALE,
        greeting_en="Greetings! I'm Noura from AgentCare. How may I help you today?",
        greeting_ar="تحياتي! أنا نورة من AgentCare. كيف يمكنني مساعدتك اليوم؟",
        traits=["gracious", "efficient", "caring"]
    ),
    AgentPersonality(
        id="layla",
        name="Layla",
        name_ar="ليلى",
        gender=AgentGender.FEMALE,
        greeting_en="Hello! I'm Layla, here to help you with AgentCare. What can I do for you?",
        greeting_ar="مرحباً! أنا ليلى، هنا لمساعدتك مع AgentCare. ماذا يمكنني أن أفعل لك؟",
        traits=["supportive", "detail-oriented", "pleasant"]
    ),
]

ALL_AGENTS = GCC_MALE_AGENTS + GCC_FEMALE_AGENTS


class Agent(BaseModel):
    """Agent model for API responses."""
    id: str
    name: str
    name_ar: str
    gender: AgentGender
    avatar_url: Optional[str] = None

    @classmethod
    def get_random(cls) -> "AgentPersonality":
        """Get a random agent personality."""
        return random.choice(ALL_AGENTS)

    @classmethod
    def get_by_id(cls, agent_id: str) -> Optional["AgentPersonality"]:
        """Get agent by ID."""
        for agent in ALL_AGENTS:
            if agent.id == agent_id:
                return agent
        return None

    @classmethod
    def get_all(cls) -> List["AgentPersonality"]:
        """Get all available agents."""
        return ALL_AGENTS
