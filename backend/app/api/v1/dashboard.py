from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from decimal import Decimal, ROUND_HALF_UP
from app.services.cache import get_revenue_summary
from app.core.auth import authenticate_request as get_current_user
from app.services.reservations import calculate_monthly_revenue

router = APIRouter()

@router.get("/dashboard/summary")
async def get_dashboard_summary(
    property_id: str,
    current_user: dict = Depends(get_current_user)
) -> Dict[str, Any]:
    
    tenant_id = getattr(current_user, "tenant_id", "default_tenant") or "default_tenant"
    
    revenue_data = await get_revenue_summary(property_id, tenant_id)
    
    # Use Decimal to avoid floating-point precision issues and return a
    # stable two-decimal string for the frontend to render.
    try:
        total_decimal = Decimal(str(revenue_data.get('total', '0'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:
        total_decimal = Decimal('0.00')

    return {
        "property_id": revenue_data['property_id'],
        "total_revenue": str(total_decimal),
        "currency": revenue_data['currency'],
        "reservations_count": revenue_data['count']
    }


@router.get("/dashboard/quarterly")
async def get_dashboard_quarterly(
    property_id: str,
    year: int,
    quarter: int,
    current_user: dict = Depends(get_current_user)
) -> Dict[str, Any]:
    """Return per-month totals and quarter total for the given property and tenant.

    Example: /dashboard/quarterly?property_id=prop-001&year=2025&quarter=3
    """
    tenant_id = getattr(current_user, "tenant_id", "default_tenant") or "default_tenant"

    months_map = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}
    if quarter not in months_map:
        raise HTTPException(status_code=400, detail="quarter must be 1-4")

    months = months_map[quarter]
    monthly = {}
    quarter_total = Decimal('0.00')

    for m in months:
        val = await calculate_monthly_revenue(property_id, tenant_id, m, year)
        # val is Decimal
        monthly[str(m)] = str(val.quantize(Decimal('0.01')))
        quarter_total += val

    quarter_total = quarter_total.quantize(Decimal('0.01'))

    return {
        "property_id": property_id,
        "year": year,
        "quarter": quarter,
        "monthly": monthly,
        "quarter_total": str(quarter_total),
    }
