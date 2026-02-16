from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib import colors
from datetime import datetime

def generate_order_pdf(order, items, branch):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    left = 18 * mm
    right = w - 18 * mm
    y = h - 18 * mm

    # === HEADER ===
    c.setFont("Helvetica-Bold", 16)
    c.drawString(left, y, "Detail Transaksi SmartOrder")
    y -= 8 * mm

    c.setFont("Helvetica", 10)
    cabang_nama = (branch.get("nama_cabang") if branch else None) or "-"
    c.setFillColor(colors.grey)
    c.drawString(left, y, f"Cabang: {cabang_nama}")
    c.setFillColor(colors.black)
    y -= 10 * mm

    # === INFO ORDER ===
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left, y, f"Order: {order['order_number']}")
    y -= 6 * mm

    c.setFont("Helvetica", 10)

    def safe(v): return v if v else "-"

    waktu = order["created_at"].strftime("%d/%m/%Y %H:%M") if order.get("created_at") else "-"
    status = order.get("status_pembayaran", 0)
    status_txt = "Paid" if status == 1 else ("Expired" if status == 2 else "Unpaid")

    lines = [
        f"Lokasi   : {safe(order.get('no_meja'))}",
        f"Waktu     : {waktu}",
        f"Email     : {safe(order.get('email'))}",
        f"WhatsApp  : {safe(order.get('whatsapp'))}",
        f"Pembayaran: {status_txt}",
        f"AKANA     : {order.get('id_penjualan_akana') or 'Belum diproses'}",
    ]

    for ln in lines:
        c.drawString(left, y, ln)
        y -= 5 * mm

    y -= 5 * mm
    c.line(left, y, right, y)
    y -= 8 * mm

    # === TABLE HEADER ===
    c.setFont("Helvetica-Bold", 10)
    c.drawString(left, y, "Item")
    c.drawRightString(left + 125*mm, y, "Qty")
    c.drawRightString(left + 150*mm, y, "Harga")
    c.drawRightString(right, y, "Subtotal")
    y -= 6 * mm

    c.setFont("Helvetica", 10)

    def new_page():
        nonlocal y
        c.showPage()
        y = h - 18 * mm
        c.setFont("Helvetica-Bold", 11)
        c.drawString(left, y, f"Order: {order['order_number']} (lanjutan)")
        y -= 10 * mm
        c.setFont("Helvetica", 10)

    for it in items:
        nama = it.get("nama_barang") or "-"
        qty = int(it.get("qty") or 0)
        harga = int(it.get("harga") or 0)
        subtotal = int(it.get("subtotal") or harga * qty)

        if y < 30 * mm:
            new_page()

        c.drawString(left, y, nama)
        c.drawRightString(left + 125*mm, y, str(qty))
        c.drawRightString(left + 150*mm, y, f"{harga:,}".replace(",", "."))
        c.drawRightString(right, y, f"{subtotal:,}".replace(",", "."))
        y -= 6 * mm

        cat = (it.get("catatan") or "").strip()
        if cat:
            c.setFillColor(colors.grey)
            c.drawString(left, y, f"* {cat}")
            c.setFillColor(colors.black)
            y -= 5 * mm

    if y < 30 * mm:
        new_page()

    c.line(left, y, right, y)
    y -= 8 * mm

    total = int(order.get("total") or 0)
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(right, y, f"Total: Rp {total:,}".replace(",", "."))

    y -= 12 * mm
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.grey)
    c.drawString(left, y, f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    c.save()
    buf.seek(0)
    return buf