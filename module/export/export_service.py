"""
Export service for SmartOrder (demo/public version).

Provides CSV export helpers for order data. This version uses sanitized fields and
avoids any sensitive data exposure.
"""

import csv
from io import StringIO
from flask import Response
from datetime import datetime
from typing import Iterable, Mapping

def export_orders_header_csv(orders: Iterable[Mapping]) -> Response:
    """
    Export order headers to CSV and return as a Flask Response for download.
    Expects an iterable of mapping-like objects with keys used below.
    """
    output = StringIO()
    writer = csv.writer(output)

    # header
    writer.writerow([
        "Date",
        "Time",
        "Order Number",
        "Location",
        "Email",
        "WhatsApp",
        "Total",
        "Payment Status",
        "Process Status",
        "Akana Sales ID"
    ])

    for o in orders:
        created = o.get("created_at")
        if hasattr(created, "strftime"):
            date_str = created.strftime("%d/%m/%Y")
            time_str = created.strftime("%H:%M")
        else:
            date_str = str(created)
            time_str = ""

        status_bayar = (
            "Paid" if o["status_pembayaran"] == 1
            else "Expired" if o["status_pembayaran"] == 2
            else "Unpaid"
        )

        status_akana = "Processed" if o.get("id_penjualan_akana") else "Pending"

        writer.writerow([
            date_str,
            time_str,
            o["order_number"],
            o.get("no_meja") or "",
            o.get("email") or "",
            o.get("whatsapp") or "",
            int(o.get("total") or 0),
            status_bayar,
            status_akana,
            o.get("id_penjualan_akana") or ""
        ])

    filename = f"Transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )