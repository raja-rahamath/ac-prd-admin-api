"""Knowledge base for product information using RAG."""

import structlog
from pathlib import Path
from typing import List, Optional, Dict, Any
import json

from src.config import settings

logger = structlog.get_logger()


class KnowledgeBase:
    """Knowledge base for AgentCare product information."""

    def __init__(self):
        self.knowledge_path = Path(settings.knowledge_base_path)
        self.product_info: Dict[str, Any] = {}
        self.faqs: List[Dict[str, str]] = []
        self.pricing: Dict[str, Any] = {}
        self.features: List[Dict[str, Any]] = []
        self.company_info: Dict[str, Any] = {}
        self._loaded = False

    async def load(self):
        """Load knowledge base from files."""
        try:
            # Ensure knowledge base directory exists
            self.knowledge_path.mkdir(parents=True, exist_ok=True)

            # Load or create default knowledge base files
            await self._load_product_info()
            await self._load_faqs()
            await self._load_pricing()
            await self._load_features()
            await self._load_company_info()

            self._loaded = True
            logger.info("Knowledge base loaded successfully")
        except Exception as e:
            logger.error("Failed to load knowledge base", error=str(e))
            # Use default knowledge
            self._use_defaults()
            self._loaded = True

    def _use_defaults(self):
        """Use default knowledge if files not found."""
        self.product_info = DEFAULT_PRODUCT_INFO
        self.faqs = DEFAULT_FAQS
        self.pricing = DEFAULT_PRICING
        self.features = DEFAULT_FEATURES
        self.company_info = DEFAULT_COMPANY_INFO

    async def _load_product_info(self):
        """Load product information."""
        path = self.knowledge_path / "product_info.json"
        if path.exists():
            with open(path, "r") as f:
                self.product_info = json.load(f)
        else:
            self.product_info = DEFAULT_PRODUCT_INFO
            self._save_json(path, self.product_info)

    async def _load_faqs(self):
        """Load FAQs."""
        path = self.knowledge_path / "faqs.json"
        if path.exists():
            with open(path, "r") as f:
                self.faqs = json.load(f)
        else:
            self.faqs = DEFAULT_FAQS
            self._save_json(path, self.faqs)

    async def _load_pricing(self):
        """Load pricing information."""
        path = self.knowledge_path / "pricing.json"
        if path.exists():
            with open(path, "r") as f:
                self.pricing = json.load(f)
        else:
            self.pricing = DEFAULT_PRICING
            self._save_json(path, self.pricing)

    async def _load_features(self):
        """Load features information."""
        path = self.knowledge_path / "features.json"
        if path.exists():
            with open(path, "r") as f:
                self.features = json.load(f)
        else:
            self.features = DEFAULT_FEATURES
            self._save_json(path, self.features)

    async def _load_company_info(self):
        """Load company information."""
        path = self.knowledge_path / "company_info.json"
        if path.exists():
            with open(path, "r") as f:
                self.company_info = json.load(f)
        else:
            self.company_info = DEFAULT_COMPANY_INFO
            self._save_json(path, self.company_info)

    def _save_json(self, path: Path, data: Any):
        """Save data to JSON file."""
        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def get_context_for_query(self, query: str, intent: Optional[str] = None) -> str:
        """Get relevant context for a query."""
        context_parts = []

        # Always include basic product info
        context_parts.append(f"Product: {self.product_info.get('name', 'AgentCare')}")
        context_parts.append(f"Description: {self.product_info.get('description', '')}")

        # Add intent-specific context
        if intent == "pricing":
            context_parts.append("\nPricing Plans:")
            for plan in self.pricing.get("plans", []):
                context_parts.append(f"- {plan['name']}: ${plan['price']}/month - {plan['description']}")

        elif intent == "features":
            context_parts.append("\nKey Features:")
            for feature in self.features:
                context_parts.append(f"- {feature['name']}: {feature['description']}")

        elif intent == "company_info":
            context_parts.append(f"\nCompany: {self.company_info.get('name', '')}")
            context_parts.append(f"About: {self.company_info.get('about', '')}")

        elif intent == "faq":
            context_parts.append("\nFrequently Asked Questions:")
            for faq in self.faqs[:5]:
                context_parts.append(f"Q: {faq['question']}")
                context_parts.append(f"A: {faq['answer']}\n")

        elif intent == "registration":
            context_parts.append("\nFree Trial Information:")
            context_parts.append("- 30-day free trial available")
            context_parts.append("- No credit card required")
            context_parts.append("- Full access to all features")
            context_parts.append("- Dedicated onboarding support")

        return "\n".join(context_parts)

    def get_suggestions_for_intent(self, intent: str, language: str = "en") -> List[Dict[str, str]]:
        """Get suggestion chips based on intent."""
        suggestions = INTENT_SUGGESTIONS.get(intent, INTENT_SUGGESTIONS["default"])
        if language == "ar":
            return [{"label": s["label_ar"], "value": s["value"]} for s in suggestions]
        return [{"label": s["label"], "value": s["value"]} for s in suggestions]


# Default knowledge base data
DEFAULT_PRODUCT_INFO = {
    "name": "AgentCare",
    "tagline": "AI-Powered Maintenance Service Management",
    "description": "AgentCare is a comprehensive AI-powered platform for maintenance service management. It helps businesses streamline operations, automate customer interactions, and manage service requests efficiently.",
    "key_benefits": [
        "AI-powered customer support 24/7",
        "Automated service request management",
        "Real-time technician tracking",
        "Smart scheduling and dispatch",
        "Automated invoicing and payments",
        "Comprehensive analytics and reporting"
    ],
    "target_audience": [
        "Property management companies",
        "Facility management services",
        "Home maintenance providers",
        "HVAC and plumbing services",
        "Electrical maintenance companies"
    ]
}

DEFAULT_FEATURES = [
    {
        "name": "AI-Powered Assistant",
        "description": "Intelligent AI chatbot that handles customer inquiries, creates service requests, and provides instant support 24/7.",
        "icon": "robot"
    },
    {
        "name": "Real-Time Tracking",
        "description": "Track service requests, technician locations, and job progress in real-time from anywhere.",
        "icon": "location"
    },
    {
        "name": "Smart Scheduling",
        "description": "Automatically assign the right technician based on skills, location, and availability.",
        "icon": "calendar"
    },
    {
        "name": "Mobile Apps",
        "description": "Native mobile apps for customers, technicians, and managers on iOS and Android.",
        "icon": "mobile"
    },
    {
        "name": "Automated Invoicing",
        "description": "Generate and send invoices automatically when jobs are completed. Accept payments online.",
        "icon": "invoice"
    },
    {
        "name": "Analytics Dashboard",
        "description": "Gain insights into operations with detailed reports and performance dashboards.",
        "icon": "chart"
    }
]

DEFAULT_PRICING = {
    "currency": "USD",
    "trial_days": 30,
    "plans": [
        {
            "name": "Starter",
            "price": 99,
            "billing": "monthly",
            "description": "Perfect for small businesses",
            "features": [
                "Up to 5 technicians",
                "100 requests/month",
                "AI Chat Assistant",
                "Mobile Apps",
                "Email Support"
            ]
        },
        {
            "name": "Professional",
            "price": 299,
            "billing": "monthly",
            "description": "For growing service companies",
            "features": [
                "Up to 25 technicians",
                "Unlimited requests",
                "AI Chat + Voice",
                "Custom Branding",
                "Priority Support",
                "Advanced Analytics"
            ],
            "popular": True
        },
        {
            "name": "Enterprise",
            "price": "Custom",
            "billing": "monthly",
            "description": "For large organizations",
            "features": [
                "Unlimited technicians",
                "Unlimited requests",
                "Multi-location support",
                "Custom integrations",
                "Dedicated support",
                "SLA guarantee"
            ]
        }
    ]
}

DEFAULT_FAQS = [
    {
        "question": "What is AgentCare?",
        "answer": "AgentCare is an AI-powered maintenance service management platform that helps businesses automate customer interactions, manage service requests, schedule technicians, and handle invoicing - all in one place."
    },
    {
        "question": "How does the free trial work?",
        "answer": "Our free trial gives you full access to all features for 30 days. No credit card is required to start. You can upgrade to a paid plan anytime during or after the trial."
    },
    {
        "question": "Can I integrate AgentCare with my existing systems?",
        "answer": "Yes! AgentCare offers APIs and integrations with popular tools like QuickBooks, Zapier, and various CRM systems. Enterprise plans include custom integration support."
    },
    {
        "question": "Is my data secure?",
        "answer": "Absolutely. AgentCare uses enterprise-grade security with SSL encryption, regular backups, and compliance with international data protection standards."
    },
    {
        "question": "What support do you offer?",
        "answer": "We offer email support for all plans, priority support for Professional plans, and dedicated account managers for Enterprise customers. We also have extensive documentation and video tutorials."
    },
    {
        "question": "Can I cancel anytime?",
        "answer": "Yes, you can cancel your subscription at any time. There are no long-term contracts or cancellation fees."
    },
    {
        "question": "Do you support Arabic language?",
        "answer": "Yes! AgentCare fully supports Arabic with right-to-left interface and Arabic-speaking AI assistants."
    },
    {
        "question": "What payment methods do you accept?",
        "answer": "We accept all major credit cards (Visa, MasterCard, American Express), as well as bank transfers for Enterprise plans."
    }
]

DEFAULT_COMPANY_INFO = {
    "name": "AgentCare Technologies",
    "about": "AgentCare Technologies is a leading provider of AI-powered service management solutions. Founded with the mission to transform how businesses handle maintenance and customer service, we combine cutting-edge artificial intelligence with intuitive design to deliver exceptional results.",
    "mission": "To empower service businesses with intelligent automation that delights customers and drives growth.",
    "founded": "2024",
    "headquarters": "Dubai, UAE",
    "regions": ["GCC", "Middle East", "North Africa", "Global"],
    "contact": {
        "email": "hello@agentcare.com",
        "sales": "sales@agentcare.com",
        "support": "support@agentcare.com"
    }
}

INTENT_SUGGESTIONS = {
    "greeting": [
        {"label": "Tell me about AgentCare", "label_ar": "أخبرني عن AgentCare", "value": "What is AgentCare?"},
        {"label": "See pricing plans", "label_ar": "عرض الأسعار", "value": "What are your pricing plans?"},
        {"label": "Start free trial", "label_ar": "ابدأ التجربة المجانية", "value": "I want to start a free trial"},
        {"label": "View features", "label_ar": "عرض المميزات", "value": "What features do you offer?"}
    ],
    "product_info": [
        {"label": "Key features", "label_ar": "المميزات الرئيسية", "value": "What are the key features?"},
        {"label": "Who uses AgentCare?", "label_ar": "من يستخدم AgentCare?", "value": "Who is AgentCare for?"},
        {"label": "Start free trial", "label_ar": "ابدأ التجربة", "value": "I want to try AgentCare"},
        {"label": "See pricing", "label_ar": "عرض الأسعار", "value": "How much does it cost?"}
    ],
    "pricing": [
        {"label": "Compare plans", "label_ar": "قارن الخطط", "value": "What's the difference between plans?"},
        {"label": "Start free trial", "label_ar": "ابدأ التجربة", "value": "I want to start a free trial"},
        {"label": "Enterprise pricing", "label_ar": "أسعار المؤسسات", "value": "Tell me about enterprise pricing"},
        {"label": "Payment methods", "label_ar": "طرق الدفع", "value": "What payment methods do you accept?"}
    ],
    "features": [
        {"label": "AI Assistant", "label_ar": "المساعد الذكي", "value": "How does the AI assistant work?"},
        {"label": "Mobile apps", "label_ar": "تطبيقات الجوال", "value": "Tell me about mobile apps"},
        {"label": "Integrations", "label_ar": "التكاملات", "value": "What integrations are available?"},
        {"label": "Start free trial", "label_ar": "ابدأ التجربة", "value": "I want to try these features"}
    ],
    "registration": [
        {"label": "Continue registration", "label_ar": "متابعة التسجيل", "value": "Let's continue with registration"},
        {"label": "Trial details", "label_ar": "تفاصيل التجربة", "value": "What's included in the trial?"},
        {"label": "Ask a question", "label_ar": "طرح سؤال", "value": "I have a question first"},
        {"label": "Talk to sales", "label_ar": "تحدث مع المبيعات", "value": "I'd like to talk to someone"}
    ],
    "default": [
        {"label": "About AgentCare", "label_ar": "عن AgentCare", "value": "Tell me about AgentCare"},
        {"label": "Pricing", "label_ar": "الأسعار", "value": "What are your prices?"},
        {"label": "Features", "label_ar": "المميزات", "value": "What features do you have?"},
        {"label": "Start trial", "label_ar": "ابدأ التجربة", "value": "I want to start a free trial"}
    ]
}


# Singleton instance
knowledge_base = KnowledgeBase()
