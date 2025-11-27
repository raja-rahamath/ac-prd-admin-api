"""Admin endpoints for product management."""

import structlog
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from src.models.tenant import Tenant, TenantResponse, TenantStatus
from src.services.tenant_service import tenant_service
from src.config import settings

router = APIRouter()
logger = structlog.get_logger()

# Simple admin key for development
ADMIN_API_KEY = "agentcare-product-admin-key-2024"


async def verify_admin_key(x_admin_key: str = Header(None)):
    """Verify admin API key."""
    if not x_admin_key or x_admin_key != ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin key")
    return True


class TenantListResponse(BaseModel):
    """Response for tenant list."""
    tenants: List[TenantResponse]
    total: int
    page: int
    per_page: int


class TenantStatsResponse(BaseModel):
    """Response for tenant statistics."""
    total_tenants: int
    active_tenants: int
    pending_tenants: int
    trial_tenants: int
    recent_signups: int  # Last 7 days


@router.get("/tenants", response_model=TenantListResponse)
async def list_tenants(
    status: Optional[TenantStatus] = None,
    page: int = 1,
    per_page: int = 20,
    _: bool = Depends(verify_admin_key),
):
    """List all tenants with optional filtering."""
    all_tenants = await tenant_service.list_tenants(status)

    # Pagination
    start = (page - 1) * per_page
    end = start + per_page
    paginated = all_tenants[start:end]

    return TenantListResponse(
        tenants=[
            TenantResponse(
                id=t.id,
                company_name=t.company_name,
                admin_first_name=t.admin_first_name,
                admin_last_name=t.admin_last_name,
                admin_email=t.admin_email,
                status=t.status,
                subdomain=t.subdomain,
                trial_start_date=t.trial_start_date,
                trial_end_date=t.trial_end_date,
                created_at=t.created_at,
            )
            for t in paginated
        ],
        total=len(all_tenants),
        page=page,
        per_page=per_page,
    )


@router.get("/tenants/stats", response_model=TenantStatsResponse)
async def get_tenant_stats(_: bool = Depends(verify_admin_key)):
    """Get tenant statistics."""
    all_tenants = await tenant_service.list_tenants()

    now = datetime.utcnow()
    seven_days_ago = datetime(now.year, now.month, now.day - 7) if now.day > 7 else now

    active = len([t for t in all_tenants if t.status == TenantStatus.ACTIVE])
    pending = len([t for t in all_tenants if t.status == TenantStatus.PENDING])
    in_trial = len([t for t in all_tenants if t.trial_end_date and t.trial_end_date > now])
    recent = len([t for t in all_tenants if t.created_at and t.created_at > seven_days_ago])

    return TenantStatsResponse(
        total_tenants=len(all_tenants),
        active_tenants=active,
        pending_tenants=pending,
        trial_tenants=in_trial,
        recent_signups=recent,
    )


@router.get("/tenants/{tenant_id}")
async def get_tenant(tenant_id: str, _: bool = Depends(verify_admin_key)):
    """Get detailed tenant information."""
    tenant = await tenant_service.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    return {
        "id": str(tenant.id),
        "company_name": tenant.company_name,
        "admin_first_name": tenant.admin_first_name,
        "admin_last_name": tenant.admin_last_name,
        "admin_email": tenant.admin_email,
        "admin_phone": tenant.admin_phone,
        "country": tenant.country,
        "city": tenant.city,
        "industry": tenant.industry,
        "company_size": tenant.company_size,
        "timezone": tenant.timezone,
        "preferred_language": tenant.preferred_language,
        "status": tenant.status,
        "subdomain": tenant.subdomain,
        "trial_start_date": tenant.trial_start_date.isoformat() if tenant.trial_start_date else None,
        "trial_end_date": tenant.trial_end_date.isoformat() if tenant.trial_end_date else None,
        "created_at": tenant.created_at.isoformat() if tenant.created_at else None,
        "provisioned_at": tenant.provisioned_at.isoformat() if tenant.provisioned_at else None,
    }


@router.patch("/tenants/{tenant_id}/status")
async def update_tenant_status(
    tenant_id: str,
    status: TenantStatus,
    _: bool = Depends(verify_admin_key),
):
    """Update tenant status."""
    tenant = await tenant_service.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    await tenant_service.update_tenant_status(tenant_id, status)
    logger.info("Tenant status updated", tenant_id=tenant_id, new_status=status)

    return {"message": "Status updated successfully", "status": status}


@router.get("/dashboard")
async def get_dashboard_data(_: bool = Depends(verify_admin_key)):
    """Get dashboard data for admin portal."""
    all_tenants = await tenant_service.list_tenants()

    now = datetime.utcnow()

    # Calculate stats
    stats = {
        "total_tenants": len(all_tenants),
        "active_tenants": len([t for t in all_tenants if t.status == TenantStatus.ACTIVE]),
        "pending_tenants": len([t for t in all_tenants if t.status == TenantStatus.PENDING]),
        "provisioning_tenants": len([t for t in all_tenants if t.status == TenantStatus.PROVISIONING]),
    }

    # Recent tenants (last 5)
    recent_tenants = sorted(all_tenants, key=lambda t: t.created_at, reverse=True)[:5]

    return {
        "stats": stats,
        "recent_tenants": [
            {
                "id": str(t.id),
                "company_name": t.company_name,
                "admin_email": t.admin_email,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in recent_tenants
        ],
    }
