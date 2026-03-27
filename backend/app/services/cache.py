import json
import logging
import os
import redis.asyncio as redis
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Initialize Redis client (typically configured centrally).
redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


async def get_revenue_summary(property_id: str, tenant_id: str) -> Dict[str, Any]:
    """
    Fetches revenue summary, utilizing caching to improve performance.
    Cache keys are tenant-scoped to prevent cross-tenant leakage.
    If the DB call fails, return a safe default and avoid writing mocked data to cache.
    """
    cache_key = f"revenue:{tenant_id}:{property_id}"

    # Try to get from cache
    try:
        cached = await redis_client.get(cache_key)
        if cached:
            try:
                return json.loads(cached)
            except Exception:
                logger.warning("Failed to parse cached revenue JSON for %s", cache_key)
    except Exception as e:
        logger.warning("Redis GET failed for %s: %s", cache_key, e)

    # Revenue calculation is delegated to the reservation service.
    from app.services.reservations import calculate_total_revenue

    # Calculate revenue (but do not cache if the calculation raised an error)
    try:
        result = await calculate_total_revenue(property_id, tenant_id)
    except Exception as e:
        logger.error("Revenue calculation failed for %s (tenant: %s): %s", property_id, tenant_id, e)
        # Return a safe default (do not cache mocked error state)
        return {
            "property_id": property_id,
            "tenant_id": tenant_id,
            "total": "0.00",
            "currency": "USD",
            "count": 0,
        }

    # Cache the result for 5 minutes (only after successful DB calculation)
    try:
        await redis_client.setex(cache_key, 300, json.dumps(result))
    except Exception as e:
        logger.warning("Redis SETEX failed for %s: %s", cache_key, e)

    return result
