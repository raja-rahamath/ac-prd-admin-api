"""Registration handler for chat-based tenant registration."""

import structlog
import re
from typing import Dict, Any, Optional, List
from email_validator import validate_email, EmailNotValidError

from src.services.tenant_service import tenant_service

logger = structlog.get_logger()


def _validate_customer_type(value: str) -> bool:
    """Validate customer type selection."""
    normalized = value.strip().lower()
    return normalized in ['individual', 'company', '1', '2', 'i', 'c']


def _normalize_customer_type(value: str) -> str:
    """Normalize customer type to standard value."""
    normalized = value.strip().lower()
    if normalized in ['individual', '1', 'i']:
        return 'individual'
    elif normalized in ['company', '2', 'c']:
        return 'company'
    return value.strip()


def _validate_short_code(value: str) -> bool:
    """Validate short code for tenant portal routing and database schema name.

    Rules:
    - 3-6 characters only
    - Must start with a letter (database schema naming requirement)
    - Only lowercase letters and numbers allowed (no special characters)
    """
    code = value.strip().lower()

    # Length check: 3-6 characters
    if len(code) < 3 or len(code) > 6:
        return False

    # Must start with a letter (not a number - database requirement)
    if not code[0].isalpha():
        return False

    # Only alphanumeric characters allowed (no hyphens, no special chars)
    if not code.isalnum():
        return False

    return True


# Required fields for registration
REGISTRATION_FIELDS = [
    {
        "key": "customer_type",
        "prompt_en": "Are you registering as an Individual or a Company?\n\n1️⃣ Individual\n2️⃣ Company\n\n(Type 'Individual' or 'Company', or just 1 or 2)",
        "prompt_ar": "هل تسجل كفرد أم شركة؟\n\n1️⃣ فرد\n2️⃣ شركة\n\n(اكتب 'فرد' أو 'شركة'، أو فقط 1 أو 2)",
        "validation": lambda x: _validate_customer_type(x),
        "error_en": "Please select either 'Individual' or 'Company' (or type 1 or 2).",
        "error_ar": "الرجاء اختيار 'فرد' أو 'شركة' (أو اكتب 1 أو 2).",
        "normalize": _normalize_customer_type,
    },
    {
        "key": "company_name",
        "prompt_en": "What's your company/business name?",
        "prompt_ar": "ما هو اسم شركتك/عملك؟",
        "prompt_en_individual": "What name would you like for your account?",
        "prompt_ar_individual": "ما الاسم الذي تريده لحسابك؟",
        "validation": lambda x: len(x.strip()) >= 2,
        "error_en": "Please provide a valid name (at least 2 characters).",
        "error_ar": "الرجاء إدخال اسم صحيح (حرفين على الأقل).",
    },
    {
        "key": "short_code",
        "prompt_en": "Choose a unique short code for your portal (3-6 characters).\n\nRules:\n• Letters and numbers only (no special characters)\n• Must start with a letter\n\nExamples: 'acme01' → acme01.agentcare.com\n         'tech99' → tech99.agentcare.com\n         'abc123' → abc123.agentcare.com",
        "prompt_ar": "اختر رمزاً مختصراً فريداً لبوابتك (3-6 أحرف).\n\nالقواعد:\n• أحرف وأرقام فقط (بدون رموز خاصة)\n• يجب أن يبدأ بحرف\n\nأمثلة: 'acme01' → acme01.agentcare.com\n       'tech99' → tech99.agentcare.com",
        "validation": lambda x: _validate_short_code(x),
        "error_en": "Invalid short code. Must be 3-6 characters, letters and numbers only, starting with a letter. Examples: 'acme01', 'tech99', 'abc123'",
        "error_ar": "رمز غير صالح. يجب أن يكون 3-6 أحرف، أحرف وأرقام فقط، يبدأ بحرف. أمثلة: 'acme01', 'tech99'",
        "check_unique_code": True,
    },
    {
        "key": "admin_first_name",
        "prompt_en": "What's your first name?",
        "prompt_ar": "ما هو اسمك الأول؟",
        "validation": lambda x: len(x.strip()) >= 2,
        "error_en": "Please provide a valid first name.",
        "error_ar": "الرجاء إدخال اسم أول صحيح.",
    },
    {
        "key": "admin_last_name",
        "prompt_en": "And your last name?",
        "prompt_ar": "وما هو اسمك الأخير؟",
        "validation": lambda x: len(x.strip()) >= 2,
        "error_en": "Please provide a valid last name.",
        "error_ar": "الرجاء إدخال اسم أخير صحيح.",
    },
    {
        "key": "admin_email",
        "prompt_en": "What's your email address? This will be your login.",
        "prompt_ar": "ما هو بريدك الإلكتروني؟ سيكون هذا تسجيل الدخول الخاص بك.",
        "validation": lambda x: _validate_email(x),
        "error_en": "Please provide a valid email address.",
        "error_ar": "الرجاء إدخال بريد إلكتروني صحيح.",
        "check_unique": True,
    },
    {
        "key": "admin_phone",
        "prompt_en": "What's your phone number?",
        "prompt_ar": "ما هو رقم هاتفك؟",
        "validation": lambda x: _validate_phone(x),
        "error_en": "Please provide a valid phone number.",
        "error_ar": "الرجاء إدخال رقم هاتف صحيح.",
    },
    {
        "key": "country",
        "prompt_en": "Which country are you based in?",
        "prompt_ar": "في أي بلد تقع؟",
        "validation": lambda x: len(x.strip()) >= 2,
        "error_en": "Please provide a valid country name.",
        "error_ar": "الرجاء إدخال اسم بلد صحيح.",
    },
    {
        "key": "city",
        "prompt_en": "And which city?",
        "prompt_ar": "وفي أي مدينة؟",
        "validation": lambda x: len(x.strip()) >= 2,
        "error_en": "Please provide a valid city name.",
        "error_ar": "الرجاء إدخال اسم مدينة صحيح.",
    },
]


def _validate_email(email: str) -> bool:
    """Validate email address."""
    try:
        validate_email(email.strip())
        return True
    except EmailNotValidError:
        return False


def _validate_phone(phone: str) -> bool:
    """Validate phone number."""
    # Basic validation - at least 8 digits
    digits = re.sub(r'[^\d]', '', phone)
    return len(digits) >= 8


class RegistrationHandler:
    """Handles chat-based registration flow."""

    async def process_message(
        self,
        message: str,
        session_id: str,
        current_state: Optional[Dict[str, Any]],
        language: str = "en",
    ) -> Dict[str, Any]:
        """Process a message in the registration flow."""

        # Initialize state if not present - this is the first interaction
        is_first_interaction = not current_state
        if not current_state:
            current_state = {
                "collected_fields": {},
                "current_field_index": 0,
                "errors": [],
            }

        collected = current_state.get("collected_fields", {})
        current_index = current_state.get("current_field_index", 0)

        # If this is the first interaction (registration just started),
        # don't validate - just ask for the first field
        if is_first_interaction:
            # Skip to asking for first field
            first_field = REGISTRATION_FIELDS[0]
            prompt_key = "prompt_ar" if language == "ar" else "prompt_en"
            progress = f"(1/{len(REGISTRATION_FIELDS)})"
            return {
                "state": current_state,
                "message": f"{progress} {first_field[prompt_key]}",
                "complete": False,
            }

        # If we have a current field, try to validate the message as input
        if current_index < len(REGISTRATION_FIELDS):
            field = REGISTRATION_FIELDS[current_index]

            # Validate the input
            is_valid = field["validation"](message)

            if not is_valid:
                # Return error and ask again
                error_key = "error_ar" if language == "ar" else "error_en"
                return {
                    "state": current_state,
                    "message": field[error_key],
                    "complete": False,
                }

            # Check uniqueness for email
            if field.get("check_unique") and field["key"] == "admin_email":
                email_available = await tenant_service.is_email_available(message.strip())
                if not email_available:
                    error_msg = (
                        "هذا البريد الإلكتروني مسجل بالفعل. الرجاء استخدام بريد آخر."
                        if language == "ar"
                        else "This email is already registered. Please use a different email."
                    )
                    return {
                        "state": current_state,
                        "message": error_msg,
                        "complete": False,
                    }

            # Check uniqueness for short_code
            if field.get("check_unique_code") and field["key"] == "short_code":
                code_available = await tenant_service.is_short_code_available(message.strip().lower())
                if not code_available:
                    error_msg = (
                        "هذا الرمز المختصر مستخدم بالفعل. الرجاء اختيار رمز آخر."
                        if language == "ar"
                        else "This short code is already taken. Please choose a different one."
                    )
                    return {
                        "state": current_state,
                        "message": error_msg,
                        "complete": False,
                    }

            # Apply normalization if available
            value = message.strip()
            if field.get("normalize"):
                value = field["normalize"](message)

            # For short_code, always lowercase
            if field["key"] == "short_code":
                value = value.lower()

            # Store the valid value
            collected[field["key"]] = value
            current_index += 1

            current_state = {
                "collected_fields": collected,
                "current_field_index": current_index,
                "errors": [],
            }

        # Check if we have all required fields
        if current_index >= len(REGISTRATION_FIELDS):
            # All fields collected - registration complete
            confirm_msg = self._get_confirmation_message(collected, language)
            return {
                "state": current_state,
                "message": confirm_msg,
                "complete": True,
                "data": collected,
            }

        # Ask for the next field
        next_field = REGISTRATION_FIELDS[current_index]

        # Determine the correct prompt based on customer_type and language
        customer_type = collected.get("customer_type", "company")

        if language == "ar":
            # Check for individual-specific prompt in Arabic
            if customer_type == "individual" and "prompt_ar_individual" in next_field:
                prompt = next_field["prompt_ar_individual"]
            else:
                prompt = next_field["prompt_ar"]
        else:
            # Check for individual-specific prompt in English
            if customer_type == "individual" and "prompt_en_individual" in next_field:
                prompt = next_field["prompt_en_individual"]
            else:
                prompt = next_field["prompt_en"]

        # Build progress indicator
        progress = f"({current_index + 1}/{len(REGISTRATION_FIELDS)})"

        return {
            "state": current_state,
            "message": f"{progress} {prompt}",
            "complete": False,
        }

    def _get_confirmation_message(self, data: Dict[str, str], language: str) -> str:
        """Get confirmation message with collected data."""
        customer_type = data.get('customer_type', 'company')
        short_code = data.get('short_code', '')
        portal_url = f"{short_code}.agentcare.com"

        # Format customer type for display
        customer_type_display_en = "Individual" if customer_type == "individual" else "Company"
        customer_type_display_ar = "فرد" if customer_type == "individual" else "شركة"

        # Use appropriate label for company/account name
        name_label_en = "Account Name" if customer_type == "individual" else "Company"
        name_label_ar = "اسم الحساب" if customer_type == "individual" else "الشركة"

        if language == "ar":
            return f"""
ممتاز! لدي كل المعلومات التي أحتاجها.

📋 ملخص التسجيل:
• نوع الحساب: {customer_type_display_ar}
• {name_label_ar}: {data.get('company_name')}
• رابط البوابة: {portal_url}
• الاسم: {data.get('admin_first_name')} {data.get('admin_last_name')}
• البريد الإلكتروني: {data.get('admin_email')}
• الهاتف: {data.get('admin_phone')}
• الموقع: {data.get('city')}, {data.get('country')}

سأقوم الآن بإنشاء حسابك. ستتلقى رسالة بريد إلكتروني تحتوي على بيانات تسجيل الدخول الخاصة بك قريباً!
"""
        else:
            return f"""
Excellent! I have all the information I need.

📋 Registration Summary:
• Account Type: {customer_type_display_en}
• {name_label_en}: {data.get('company_name')}
• Portal URL: {portal_url}
• Name: {data.get('admin_first_name')} {data.get('admin_last_name')}
• Email: {data.get('admin_email')}
• Phone: {data.get('admin_phone')}
• Location: {data.get('city')}, {data.get('country')}

I'll now create your account. You'll receive an email with your login credentials shortly!
"""

    def get_missing_fields(self, current_state: Optional[Dict[str, Any]]) -> List[str]:
        """Get list of missing fields."""
        if not current_state:
            return [f["key"] for f in REGISTRATION_FIELDS]

        collected = current_state.get("collected_fields", {})
        return [f["key"] for f in REGISTRATION_FIELDS if f["key"] not in collected]


# Singleton instance
registration_handler = RegistrationHandler()
