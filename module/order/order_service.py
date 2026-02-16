"""
Order service layer for SmartOrder (demo/public version).

Provides order creation, QRIS payment status checking, and status mapping helpers.
No sensitive data is stored in this module.
"""

from datetime import datetime, timezone
from flask import current_app
# import requests
from curl_cffi import requests
from module.order.order_repo import (
    get_order_by_number,
    insert_order_header,
    insert_order_detail,
    update_order_payment_status
)
from typing import Dict, Tuple, Optional, Any

def create_order(ctx: Dict, cart: list, customer: Dict, is_demo: bool) -> Tuple[int, str, int]:
    """
    Create order header and detail, returning (id_order, order_number, total).
    """
    payment_env = 'SANDBOX' if is_demo else 'PROD'
    
    id_order, order_number = insert_order_header(
        user_id=ctx["user_id"],
        id_cabang=ctx["id_cabang"],
        no_meja=ctx["no_meja"],
        email=customer["email"],
        whatsapp=customer["whatsapp"],
        total=0,
        id_member=ctx["id_member"],
        payment_env= payment_env
    )

    total = insert_order_detail(
        user_id=ctx["user_id"],
        id_cabang=ctx["id_cabang"],
        id_order=id_order,
        items=cart
    )

    return id_order, order_number, total

def check_qris_payment_status(order_number: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """
    Check QRIS payment status via provider API and update local order status.
    Returns a tuple of (payment_data_or_order, status_code).
    """
    order = get_order_by_number(order_number)
    if not order:
        return None, "ORDER_NOT_FOUND"

    if not order.get("qris_id"):
        return None, "QRIS_NOT_FOUND"
    
    url = f"https://example.com/api/payment/qris/{order['qris_id']}/status"

    headers = {
        "X-API-Token": current_app.config["QRIS_API_TOKEN"],
        "Accept": "application/json",
    }

    try:
        resp = requests.get(
            url,
            headers=headers,
            impersonate="chrome110",
            timeout=10
        )
    except Exception as e:
        return order, f"REQUEST_FAILED: {e}"

    if resp.status_code != 200:
        return order, f"HTTP_ERROR_{resp.status_code}"

    try:
        data = resp.json()
    except Exception:
        return order, "INVALID_JSON"

    if data.get("status") != "success":
        return order, "PG_ERROR"

    payment = data["data"]

    status = payment.get("payment_status")

    # === mapping status ===
    if status == "paid":
        update_order_payment_status(
            order_id=order.get("id_order"),
            status_pembayaran=1,
            paid_at=payment.get("paid_at")
        )

    elif status == "expired":
        update_order_payment_status(
            order_id=order.get("id_order"),
            status_pembayaran=2
        )

    return payment, status


def _to_dt_utc(x) -> Optional[datetime]:
    """
    Normalize input to UTC datetime if possible.
    """
    if x is None:
        return None

    # kalau sudah datetime
    if isinstance(x, datetime):
        # kalau naive, anggap UTC
        if x.tzinfo is None:
            return x.replace(tzinfo=timezone.utc)
        return x.astimezone(timezone.utc)

    # kalau string ISO (misal: "2026-01-21T09:44:56+00:00")
    if isinstance(x, str):
        return datetime.fromisoformat(x.replace("Z", "+00:00")).astimezone(timezone.utc)

    return None

def map_order_status(row: Dict) -> str:
    """
    Map DB row fields into a high-level order status string.
    """
    # 1 = paid (paling prioritas)
    if row.get("status_pembayaran") == 1:
        return "paid"

    exp = row.get("qris_expired_at")
    if not exp:
        return "pending"

    # DB simpan UTC tapi kadang datetime-naive → anggap UTC
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)

    if exp <= now:
        return "expired"

    return "pending"
