#!/usr/bin/env python3
"""
Simple script to query quarterly revenue by calling the backend service logic directly.

Usage:
  python scripts/query_quarter.py <property_id> <tenant_id> <year> <quarter>

Example:
  python scripts/query_quarter.py prop-001 tenant-abc 2025 3
"""
import sys
import asyncio
from decimal import Decimal

from app.services.reservations import calculate_monthly_revenue


async def main(property_id: str, tenant_id: str, year: int, quarter: int) -> None:
    months_map = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}
    if quarter not in months_map:
        print(f"Invalid quarter: {quarter}. Must be 1-4.")
        return

    months = months_map[quarter]
    total = Decimal('0.00')

    for m in months:
        val = await calculate_monthly_revenue(property_id, tenant_id, m, year)
        # val is Decimal (quantized) from the service
        print(f"Month {m}: {val}")
        total += val

    total = total.quantize(Decimal('0.01'))
    print("-----------------------------")
    print(f"Quarter {quarter} total for property {property_id}, tenant {tenant_id}, year {year}: {total}")


if __name__ == '__main__':
    if len(sys.argv) != 5:
        print("Usage: python scripts/query_quarter.py <property_id> <tenant_id> <year> <quarter>")
        sys.exit(1)

    _, prop, tenant, yr, q = sys.argv
    try:
        year = int(yr)
        quarter = int(q)
    except ValueError:
        print("Year and quarter must be integers")
        sys.exit(1)

    asyncio.run(main(prop, tenant, year, quarter))
