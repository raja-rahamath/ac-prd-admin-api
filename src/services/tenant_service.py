"""Tenant service for managing tenant registration and provisioning."""

import structlog
import secrets
import string
import re
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict
from uuid import UUID
from passlib.context import CryptContext

from src.models.tenant import Tenant, TenantCreate, TenantStatus, CustomerType
from src.config import settings

logger = structlog.get_logger()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TenantService:
    """Service for managing tenants."""

    def __init__(self):
        # In-memory storage for development
        # In production, this would use a database
        self._tenants: Dict[str, Tenant] = {}

    async def create_tenant(self, data: TenantCreate) -> Tuple[Tenant, str]:
        """Create a new tenant and return tenant with temporary password."""
        # Check if email already exists
        if not await self.is_email_available(data.admin_email):
            raise ValueError("Email already registered")

        # Check if short code is available
        if not await self.is_short_code_available(data.short_code):
            raise ValueError("Short code already taken")

        # Use the provided short_code as subdomain
        subdomain = data.short_code.lower()

        # Generate temporary password
        temp_password = self._generate_temp_password()
        password_hash = pwd_context.hash(temp_password)

        # Calculate trial dates
        trial_start = datetime.utcnow()
        trial_end = trial_start + timedelta(days=30)

        # Create tenant
        tenant = Tenant(
            customer_type=data.customer_type,
            company_name=data.company_name,
            admin_first_name=data.admin_first_name,
            admin_last_name=data.admin_last_name,
            admin_email=data.admin_email,
            admin_phone=data.admin_phone,
            country=data.country,
            city=data.city,
            industry=data.industry,
            company_size=data.company_size,
            timezone=data.timezone,
            preferred_language=data.preferred_language,
            status=TenantStatus.PENDING,
            subdomain=subdomain,
            temp_password_hash=password_hash,
            must_reset_password=True,
            trial_start_date=trial_start,
            trial_end_date=trial_end,
        )

        # Store tenant
        self._tenants[str(tenant.id)] = tenant

        logger.info(
            "Tenant created",
            tenant_id=str(tenant.id),
            company=data.company_name,
            subdomain=subdomain
        )

        return tenant, temp_password

    async def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get a tenant by ID."""
        return self._tenants.get(tenant_id)

    async def get_tenant_by_email(self, email: str) -> Optional[Tenant]:
        """Get a tenant by admin email."""
        for tenant in self._tenants.values():
            if tenant.admin_email.lower() == email.lower():
                return tenant
        return None

    async def is_email_available(self, email: str) -> bool:
        """Check if email is available for registration."""
        tenant = await self.get_tenant_by_email(email)
        return tenant is None

    async def get_tenant_by_short_code(self, short_code: str) -> Optional[Tenant]:
        """Get a tenant by short code."""
        for tenant in self._tenants.values():
            if tenant.subdomain.lower() == short_code.lower():
                return tenant
        return None

    async def is_short_code_available(self, short_code: str) -> bool:
        """Check if short code is available for registration."""
        # Reserved short codes that cannot be used
        reserved_codes = [
            'www', 'app', 'api', 'admin', 'support', 'help', 'docs',
            'blog', 'mail', 'ftp', 'cdn', 'static', 'assets', 'test',
            'staging', 'prod', 'production', 'dev', 'development',
            'login', 'signup', 'register', 'auth', 'oauth', 'sso',
        ]
        if short_code.lower() in reserved_codes:
            return False
        tenant = await self.get_tenant_by_short_code(short_code)
        return tenant is None

    async def provision_tenant(self, tenant_id: str):
        """Provision tenant resources (database, storage, etc.)."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            logger.error("Tenant not found for provisioning", tenant_id=tenant_id)
            return

        try:
            # Update status to provisioning
            tenant.status = TenantStatus.PROVISIONING
            self._tenants[tenant_id] = tenant

            logger.info("Starting tenant provisioning", tenant_id=tenant_id)

            # In production, this would:
            # 1. Create tenant database schema
            # 2. Set up storage buckets
            # 3. Configure tenant settings
            # 4. Create initial admin user
            # 5. Set up default data

            # Simulate provisioning (remove in production)
            import asyncio
            await asyncio.sleep(2)

            # Update status to active
            tenant.status = TenantStatus.ACTIVE
            tenant.provisioned_at = datetime.utcnow()
            self._tenants[tenant_id] = tenant

            logger.info(
                "Tenant provisioned successfully",
                tenant_id=tenant_id,
                subdomain=tenant.subdomain
            )

        except Exception as e:
            logger.error("Tenant provisioning failed", tenant_id=tenant_id, error=str(e))
            tenant.status = TenantStatus.PENDING
            self._tenants[tenant_id] = tenant

    async def update_tenant_status(self, tenant_id: str, status: TenantStatus):
        """Update tenant status."""
        tenant = await self.get_tenant(tenant_id)
        if tenant:
            tenant.status = status
            tenant.updated_at = datetime.utcnow()
            self._tenants[tenant_id] = tenant

    async def list_tenants(self, status: Optional[TenantStatus] = None) -> list[Tenant]:
        """List all tenants, optionally filtered by status."""
        tenants = list(self._tenants.values())
        if status:
            tenants = [t for t in tenants if t.status == status]
        return sorted(tenants, key=lambda t: t.created_at, reverse=True)

    def _generate_subdomain(self, company_name: str) -> str:
        """Generate a subdomain from company name."""
        # Convert to lowercase and replace spaces with hyphens
        subdomain = company_name.lower().strip()
        subdomain = re.sub(r'[^a-z0-9\s-]', '', subdomain)
        subdomain = re.sub(r'[\s]+', '-', subdomain)
        subdomain = re.sub(r'-+', '-', subdomain)
        subdomain = subdomain.strip('-')

        # Ensure uniqueness by adding random suffix if needed
        base_subdomain = subdomain[:20]  # Limit length
        final_subdomain = base_subdomain

        # Check for conflicts (in production, check database)
        counter = 1
        while any(t.subdomain == final_subdomain for t in self._tenants.values()):
            final_subdomain = f"{base_subdomain}-{counter}"
            counter += 1

        return final_subdomain

    def _generate_temp_password(self, length: int = 12) -> str:
        """Generate a secure temporary password."""
        # Ensure password has at least one of each required character type
        lowercase = secrets.choice(string.ascii_lowercase)
        uppercase = secrets.choice(string.ascii_uppercase)
        digit = secrets.choice(string.digits)
        special = secrets.choice("!@#$%^&*")

        # Fill the rest with random characters
        remaining_length = length - 4
        all_chars = string.ascii_letters + string.digits + "!@#$%^&*"
        remaining = ''.join(secrets.choice(all_chars) for _ in range(remaining_length))

        # Combine and shuffle
        password_chars = list(lowercase + uppercase + digit + special + remaining)
        secrets.SystemRandom().shuffle(password_chars)

        return ''.join(password_chars)

    async def verify_password(self, tenant_id: str, password: str) -> bool:
        """Verify a password for a tenant."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant or not tenant.temp_password_hash:
            return False
        return pwd_context.verify(password, tenant.temp_password_hash)


# Singleton instance
tenant_service = TenantService()
