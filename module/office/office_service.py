"""
Office service layer for SmartOrder (demo/public version).

Provides QR link generation and payout (pencairan) query helpers.
Sensitive data and external integrations are omitted in this public demo.
"""

from datetime import date, timedelta
from typing import Optional, List, Dict
from db import BASE_URL
from module.auth.auth_repo import get_tenant_credential_by_id
from module.office.office_repo import get_pencairan_by_date_range

def get_qr_code_link(user_id: int, id_cabang: int, meja: str) -> str:
    """
    Build QR order link for a specific tenant user, branch, and table/location.
    Returns a fully qualified HTTPS URL.
    """
    base_url = BASE_URL
    branch = get_tenant_credential_by_id(user_id)
    if not branch:
        raise Exception("Tenant not found")
    kode = branch['kode1']

    link = f"https://{base_url}/order/{user_id}/{id_cabang}/{meja}?kode={kode}"

    return link


def pencairan_list_get(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    status: Optional[str] = None,
    keyword: Optional[str] = None
) -> List[Dict]:
    """
    Fetch payout (pencairan) list for a user with optional date range and filters.

    Defaults to the last 7 days when no dates are provided.
    Dates must be in YYYY-MM-DD format.
    """
    today = date.today()

    # default: 7 hari terakhir
    if not end_date:
        end_date = today
    else:
        try:
            end_date = date.fromisoformat(end_date)
        except Exception:
            raise Exception("Invalid end_date format, expected YYYY-MM-DD")

    if not start_date:
        start_date = end_date - timedelta(days=6)
    else:
        try:
            start_date = date.fromisoformat(start_date)
        except Exception:
            raise Exception("Invalid start_date format, expected YYYY-MM-DD")

    return get_pencairan_by_date_range(
        user_id=user_id,
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
        status=status,
        keyword=keyword
    )