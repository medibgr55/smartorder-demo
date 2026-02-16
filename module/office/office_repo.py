"""
Office repository layer for SmartOrder (demo/public version).

Provides data access helpers for payout (pencairan) queries with optional filtering.
"""

from typing import Optional, List, Dict
from db import global_cursor


def get_pencairan_by_date_range(
    user_id: int,
    start_date: str,
    end_date: str,
    status: Optional[str] = None,
    keyword: Optional[str] = None
) -> List[Dict]:
    """
    Fetch payout (pencairan) records for a user within a date range with optional status and keyword filters.

    Parameters:
    - user_id: tenant user identifier
    - start_date, end_date: inclusive date range (YYYY-MM-DD)
    - status: optional status filter (use 'all' to ignore)
    - keyword: optional ILIKE filter applied to bukti_transfer_url

    Returns:
    - List of rows as dictionaries ordered by tanggal_transaksi DESC.
    """
    base_query = """
        SELECT
            id_pencairan,
            tanggal_transaksi,
            total_gross,
            fee_platform,
            total_net,
            status,
            bukti_transfer_url,
            transferred_at,
            created_at
        FROM pencairan
        WHERE user_id = %s
          AND tanggal_transaksi BETWEEN %s AND %s
    """

    params = [user_id, start_date, end_date]

    if status and status != "all":
        base_query += " AND status = %s"
        params.append(status)

    if keyword and str(keyword).strip():
        base_query += " AND bukti_transfer_url ILIKE %s"
        params.append(f"%{str(keyword).strip()}%")

    base_query += " ORDER BY tanggal_transaksi DESC"

    with global_cursor() as cur:
        cur.execute(base_query, params)
        return cur.fetchall()