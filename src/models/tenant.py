"""Tenant models for registration and management."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID, uuid4


class TenantStatus(str, Enum):
    """Tenant registration status."""
    PENDING = "pending"
    PROVISIONING = "provisioning"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class CustomerType(str, Enum):
    """Customer type for registration."""
    INDIVIDUAL = "individual"
    COMPANY = "company"


class TenantCreate(BaseModel):
    """Model for creating a new tenant."""
    customer_type: CustomerType = Field(default=CustomerType.COMPANY, description="Customer type")
    short_code: str = Field(..., min_length=3, max_length=6, pattern=r'^[a-z][a-z0-9]{2,5}$', description="Short code for portal URL (3-6 chars, alphanumeric, starts with letter)")
    company_name: str = Field(..., min_length=2, max_length=100, description="Company/Account name")
    admin_first_name: str = Field(..., min_length=2, max_length=50, description="Admin first name")
    admin_last_name: str = Field(..., min_length=2, max_length=50, description="Admin last name")
    admin_email: EmailStr = Field(..., description="Admin email address")
    admin_phone: str = Field(..., min_length=8, max_length=20, description="Admin phone number")
    country: str = Field(..., min_length=2, max_length=100, description="Country")
    city: str = Field(..., min_length=2, max_length=100, description="City")
    industry: str = Field(default="General", description="Industry type")
    company_size: str = Field(default="1-10", description="Number of employees")
    timezone: str = Field(default="Asia/Dubai", description="Timezone")
    preferred_language: str = Field(default="en", description="Preferred language")


class Tenant(BaseModel):
    """Full tenant model with all fields."""
    id: UUID = Field(default_factory=uuid4)
    customer_type: CustomerType = CustomerType.COMPANY
    company_name: str
    admin_first_name: str
    admin_last_name: str
    admin_email: EmailStr
    admin_phone: str
    country: str
    city: str
    industry: str = "General"
    company_size: str = "1-10"
    timezone: str = "Asia/Dubai"
    preferred_language: str = "en"
    status: TenantStatus = TenantStatus.PENDING
    trial_start_date: Optional[datetime] = None
    trial_end_date: Optional[datetime] = None
    subdomain: Optional[str] = None
    temp_password_hash: Optional[str] = None
    must_reset_password: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    provisioned_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TenantResponse(BaseModel):
    """Response model for tenant data."""
    id: UUID
    customer_type: CustomerType
    company_name: str
    admin_first_name: str
    admin_last_name: str
    admin_email: EmailStr
    status: TenantStatus
    subdomain: Optional[str] = None
    trial_start_date: Optional[datetime] = None
    trial_end_date: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
