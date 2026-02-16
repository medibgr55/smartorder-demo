"""
Order email service for SmartOrder (demo/public version).

Provides helper to send order-created notification emails using sanitized data.
No sensitive credentials are stored in this module.
"""

from flask import render_template, current_app
from module.branch.branch_service import s_get_tenant_branch_by_id
from utils.mailer import send_email
from module.order.order_repo import get_order_by_number, get_order_items
from typing import Dict, List, Optional

def send_order_created_email(order_number) -> bool:
    """
    Send order created email to the customer.

    Returns True if the email was sent successfully, False otherwise.
    """
    order = get_order_by_number(order_number)
    if not order:
        return False

    if not order.get("email"):
        return False

    branch_data = s_get_tenant_branch_by_id(order.get("user_id"), order.get("id_cabang"))

    items = get_order_items(order.get("id_order"))

    html = render_template(
        "email/order_created.html",
        branch_data=branch_data,
        order=order,
        items=items,
        order_url=f"{current_app.config['BASE_URL']}/order/detail/{order_number}"
    )

    try:
        send_email(
            to_email=order.get("email"),
            subject=f"Your Order #{order_number}",
            html_body=html
        )
        return True
    except Exception:
        return False