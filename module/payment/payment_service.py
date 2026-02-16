"""
Payment service for SmartOrder (demo/public version).

Provides helpers to request QRIS payments and Xendit invoices/sessions.
This module does not store sensitive credentials.
"""

from curl_cffi import requests
from typing import Dict, Any

QRIS_URL = "https://api.qrispy.id/api/payment/qris/generate"

def request_qris(order_number: str, amount: int, api_token: str) -> Dict[str, Any]:
    """
    Request QRIS payment generation from provider API.
    Returns provider response data payload.
    """
    headers = {
        "X-API-Token": api_token,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    payload = {
        "payment_reference": order_number,
        "amount": amount
    }

    try:
        response = requests.post(
            QRIS_URL,
            json=payload,
            headers=headers,
            impersonate="chrome110",
            timeout=15
        )
    except Exception as e:
        raise Exception(f"QRIS_REQUEST_FAILED: {e}")

    # ⬇️ JANGAN pakai raise_for_status
    if response.status_code < 200 or response.status_code >= 300:
        raise Exception(
            f"QRIS_HTTP_ERROR {response.status_code}: {response.text}"
        )

    try:
        data = response.json()
    except Exception:
        raise Exception("QRIS_INVALID_JSON_RESPONSE")

    if data.get("status") != "success":
        raise Exception(f"QRIS_GENERATE_FAILED: {data}")

    return data["data"]

def request_inv_xendit(order_number: str, amount: int, customer_email: str, api_key: str, success_url: str, failure_url: str) -> Dict[str, Any]:
    """
    Create a Xendit invoice for QRIS payment.
    Returns the full API response JSON.
    """
    import requests
    import base64

    url = "https://api.xendit.co/v2/invoices"
    # Basic Auth: base64(api_key + ":")
    auth_str = f"{api_key}:".encode()
    auth_b64 = base64.b64encode(auth_str).decode()
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    payload = {
        "external_id": order_number,
        "amount": amount,
        "payer_email": customer_email,
        "description": f"Payment Order #{order_number}",
        "currency": "IDR",
        "success_redirect_url": success_url,
        "failure_redirect_url": failure_url,
        "payment_methods": ["QRIS"],
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
    except Exception as e:
        raise Exception(f"XENDIT_REQUEST_FAILED: {e}")
    if response.status_code < 200 or response.status_code >= 300:
        raise Exception(f"XENDIT_HTTP_ERROR {response.status_code}: {response.text}")
    try:
        data = response.json()
    except Exception:
        raise Exception("XENDIT_INVALID_JSON_RESPONSE")
    return data


def request_session_xendit(order_number: str, amount: int, customer_email: str, api_key: str, success_url: str, failure_url: str) -> Dict[str, Any]:
    """
    Create a Xendit payment session (payment link mode).
    Returns the full API response JSON.
    """
    import requests
    import base64

    url = "https://api.xendit.co/sessions"
    # Basic Auth: base64(api_key + ":")
    auth_str = f"{api_key}:".encode()
    auth_b64 = base64.b64encode(auth_str).decode()
    headers = {
        "Authorization": f"Basic {auth_b64}",
        "Content-Type": "application/json"
    }
    payload = {
        "reference_id": order_number,
        "session_type": "PAY",
        "mode": "PAYMENT_LINK",
        "amount": amount,
        "currency": "IDR",
        "country": "ID",
        "customer": {
            "reference_id": order_number,
            "type": "INDIVIDUAL",
            "email": customer_email,
            "individual_detail": {
                "given_names":customer_email,
                "surname": customer_email
            }
        },
        "allowed_payment_channels": ["QRIS"],
        "capture_method": "AUTOMATIC",
        "locale": "id",
        "description": f"Order {order_number}",
        "success_return_url": success_url,
        "cancel_return_url": failure_url
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
    except Exception as e:
        raise Exception(f"XENDIT_REQUEST_FAILED: {e}")
    if response.status_code < 200 or response.status_code >= 300:
        raise Exception(f"XENDIT_HTTP_ERROR {response.status_code}: {response.text}")
    try:
        data = response.json()
    except Exception:
        raise Exception("XENDIT_INVALID_JSON_RESPONSE")
    return data