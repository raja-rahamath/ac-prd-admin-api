"""Registration endpoints for tenant signup."""

import structlog
import traceback
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional

from src.models.tenant import TenantCreate, TenantResponse, TenantStatus, CustomerType
from src.services.tenant_service import tenant_service
from src.services.email_service import email_service
from src.core.session_manager import session_manager

router = APIRouter()
logger = structlog.get_logger()


class RegistrationRequest(BaseModel):
    """Registration request from chat."""
    session_id: Optional[str] = None  # Chat session ID for transcript
    customer_type: Optional[str] = "company"
    short_code: str
    company_name: str
    admin_first_name: str
    admin_last_name: str
    admin_email: str
    admin_phone: str
    country: str
    city: str
    industry: Optional[str] = "General"
    company_size: Optional[str] = "1-10"
    timezone: Optional[str] = "Asia/Dubai"
    preferred_language: Optional[str] = "en"


class RegistrationResponse(BaseModel):
    """Registration response."""
    success: bool
    message: str
    tenant_id: Optional[str] = None
    subdomain: Optional[str] = None
    error_type: Optional[str] = None  # For frontend to handle specific errors


@router.post("/register", response_model=RegistrationResponse)
async def register_tenant(
    request: RegistrationRequest,
    background_tasks: BackgroundTasks,
):
    """Register a new tenant for free trial."""
    logger.info(
        "Registration request",
        company=request.company_name,
        email=request.admin_email,
        short_code=request.short_code,
        session_id=request.session_id,
    )

    # Helper function to get chat messages for failure notification
    async def get_chat_messages():
        if request.session_id:
            context = await session_manager.get_session(request.session_id)
            if context and context.messages:
                return [
                    {
                        "role": msg.role.value if hasattr(msg.role, 'value') else msg.role,
                        "content": msg.content,
                        "timestamp": msg.timestamp.strftime("%H:%M") if hasattr(msg, 'timestamp') and msg.timestamp else "",
                    }
                    for msg in context.messages
                ]
        return []

    # Helper function to clear registration state on failure
    async def clear_registration_state():
        if request.session_id:
            await session_manager.update_registration_state(request.session_id, None)

    try:
        # Convert customer_type string to enum
        customer_type = CustomerType.INDIVIDUAL if request.customer_type == "individual" else CustomerType.COMPANY

        # Create tenant data
        tenant_data = TenantCreate(
            customer_type=customer_type,
            short_code=request.short_code.lower(),
            company_name=request.company_name,
            admin_first_name=request.admin_first_name,
            admin_last_name=request.admin_last_name,
            admin_email=request.admin_email,
            admin_phone=request.admin_phone,
            country=request.country,
            city=request.city,
            industry=request.industry or "General",
            company_size=request.company_size or "1-10",
            timezone=request.timezone or "Asia/Dubai",
            preferred_language=request.preferred_language or "en",
        )

        # Create tenant and get temporary password
        tenant, temp_password = await tenant_service.create_tenant(tenant_data)

        # Send welcome email in background
        background_tasks.add_task(
            email_service.send_welcome_email,
            tenant=tenant,
            temp_password=temp_password,
        )

        # Provision tenant resources in background
        background_tasks.add_task(
            tenant_service.provision_tenant,
            tenant_id=str(tenant.id),
        )

        # Clear registration state on success
        await clear_registration_state()

        logger.info("Tenant registered successfully", tenant_id=str(tenant.id))

        return RegistrationResponse(
            success=True,
            message=f"Registration successful! A welcome email has been sent to {request.admin_email} with your login credentials.",
            tenant_id=str(tenant.id),
            subdomain=tenant.subdomain,
        )

    except ValueError as e:
        error_msg = str(e)
        logger.warning("Registration validation error", error=error_msg, session_id=request.session_id)

        # Send failure notification email
        messages = await get_chat_messages()
        registration_data = {
            "customer_type": request.customer_type,
            "short_code": request.short_code,
            "company_name": request.company_name,
            "admin_email": request.admin_email,
            "admin_phone": request.admin_phone,
            "country": request.country,
            "city": request.city,
        }

        background_tasks.add_task(
            email_service.send_session_failure_email,
            session_id=request.session_id or "unknown",
            error_message=f"Validation Error: {error_msg}",
            messages=messages,
            registration_data=registration_data,
        )

        # Clear registration state so user can try again
        await clear_registration_state()

        # Return user-friendly error instead of raising HTTPException
        return RegistrationResponse(
            success=False,
            message=f"Registration failed: {error_msg}. Please try again or contact support.",
            error_type="validation_error",
        )

    except Exception as e:
        error_msg = str(e)
        stack_trace = traceback.format_exc()
        logger.error("Registration failed", error=error_msg, traceback=stack_trace, session_id=request.session_id)

        # Send failure notification email with full traceback
        messages = await get_chat_messages()
        registration_data = {
            "customer_type": request.customer_type,
            "short_code": request.short_code,
            "company_name": request.company_name,
            "admin_email": request.admin_email,
            "admin_phone": request.admin_phone,
            "country": request.country,
            "city": request.city,
        }

        background_tasks.add_task(
            email_service.send_session_failure_email,
            session_id=request.session_id or "unknown",
            error_message=f"System Error: {error_msg}\n\nStack Trace:\n{stack_trace}",
            messages=messages,
            registration_data=registration_data,
        )

        # Clear registration state so user can try again
        await clear_registration_state()

        # Return user-friendly error instead of raising HTTPException
        return RegistrationResponse(
            success=False,
            message="We apologize, but something went wrong during registration. Our team has been notified and will look into this. Please try again or contact support.",
            error_type="system_error",
        )


@router.get("/check-email/{email}")
async def check_email_availability(email: str):
    """Check if email is already registered."""
    is_available = await tenant_service.is_email_available(email)
    return {"email": email, "available": is_available}


@router.get("/status/{tenant_id}", response_model=TenantResponse)
async def get_registration_status(tenant_id: str):
    """Get tenant registration status."""
    tenant = await tenant_service.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    return TenantResponse(
        id=tenant.id,
        customer_type=tenant.customer_type,
        company_name=tenant.company_name,
        admin_first_name=tenant.admin_first_name,
        admin_last_name=tenant.admin_last_name,
        admin_email=tenant.admin_email,
        status=tenant.status,
        subdomain=tenant.subdomain,
        trial_start_date=tenant.trial_start_date,
        trial_end_date=tenant.trial_end_date,
        created_at=tenant.created_at,
    )
