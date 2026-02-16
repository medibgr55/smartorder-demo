"""
Order routes for SmartOrder (demo/public version).

Handles customer ordering flow, cart management, payment via Xendit/QRIS,
webhooks, and order history. This public version omits sensitive data.
"""
from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, session
import requests

from module.auth.auth_repo import get_tenant_credential_by_id
from module.branch.branch_repo import get_tenant_branch_img
from module.branch.branch_service import initAccounCash, member_by_name_get, s_get_tenant_branch_by_id
from module.order.order_mail_service import send_order_created_email
from module.order.order_repo import get_order_by_id, get_order_by_number, get_order_items, mark_order_qris_failed, update_order_payment_status, update_order_qris
from module.order.order_service import check_qris_payment_status, create_order, map_order_status
from module.payment.payment_service import request_qris, request_session_xendit
from module.product.prod_service import get_kategori_list, get_product_tenant, s_get_product_tenant_by_id
from utils.qrispy import verify_qrispy_signature
from utils.xendit import parse_xendit_paid_at_to_wib_date

order_bp = Blueprint("order", __name__)

@order_bp.route("/dev/flush-session")
def dev_flush_session():
    """Clear current session (dev helper)."""
    session.clear()
    return """
        <h3>Session Cleared</h3>
        <p>All session data has been cleared.</p>
        <a href=\"/\">Back</a>
    """

@order_bp.route("/order/<int:id_user>/<int:id_cabang>/<no_meja>")
def order_page(id_user: int, id_cabang: int, no_meja: str):
    """Initialize order context from QR and redirect to menu."""

    for k in ["order_history", "cart", "order_context"]:
        session.pop(k, None)
    
    kode = request.args.get("kode") or ''
    tenan_cred = get_tenant_credential_by_id(id_user)
    if not tenan_cred or kode != tenan_cred["kode1"]:
        return render_template("customer/need_scan.html"), 403

    try:
        member_id = member_by_name_get(id_user, no_meja)
    except Exception as e:
        return render_template(
            "customer/error.html",
            title="Setup Error",
            message="Your table/location is not registered in the system. Please contact the restaurant."
        ), 404
    try:
        no_akun = initAccounCash(id_user)
    except Exception as e:
        return render_template(
            "customer/error.html",
            title="Setup Error",
            message= str(e)
        ), 404
    
    
    if kode == tenan_cred["kode1"]:
        branch_img = None
        branch = get_tenant_branch_img(id_user, id_cabang)
        if branch:
            branch_img = branch['img']

        session["order_context"] = {
            "user_id": id_user,
            "id_cabang": id_cabang,
            "branch_img": branch_img,
            "no_meja": no_meja,
            "id_member": member_id,
            "no_akun": no_akun
        }


    return redirect("/order/menu")
    # # ambil data cabang
    # branch_data = s_get_tenant_branch_by_id(id_user, id_cabang)
    # print(branch_data)

    # # ambil produk + kategori
    # products_data = get_product_tenant(id_user, id_cabang)

    # kategori_list = get_kategori_list(id_user, id_cabang)

    # session["order_context"] = {
    #     "user_id": id_user,
    #     "id_cabang": id_cabang,
    #     "no_meja": no_meja
    # }

    # print(session.get("order_context"))


    # return render_template(
    #     "order.html",
    #     branch=branch_data,
    #     products=products_data["products"],
    #     kategori=kategori_list,
    #     no_meja=no_meja
    # )

@order_bp.route("/order/product/<int:id_barang>")
def order_product_detail(id_barang: int):
    """Render product detail page for selected item."""

    ctx = session.get("order_context")
    if not ctx:
        # user belum scan QR / session hilang
        return render_template("customer/need_scan.html"), 400

    user_id = ctx["user_id"]
    id_cabang = ctx["id_cabang"]

    # ambil semua produk cabang (sementara)
    products_data = get_product_tenant(user_id, id_cabang)
    products = products_data.get("products", [])

    # cari produk by id_barang
    product = next((p for p in products if p["id_barang"] == id_barang), None)
    if not product:
        return render_template(
            "error.html",
            title="Product Not Found",
            message="Product is unavailable or has been removed."
        ), 404

    return render_template(
        "customer/product_detail.html",
        product=product
    )

@order_bp.route("/order/add-to-cart", methods=["POST"])
def add_to_cart():
    """Add product to session cart."""

    # pastikan context ada
    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400

    # ambil cart lama (kalau belum ada, pakai list kosong)
    cart = session.get("cart", [])

    # ambil data dari form
    id_barang = int(request.form["id_barang"])
    qty = int(request.form["qty"])
    catatan = (request.form.get("catatan") or "").strip()

    if qty <= 0 or qty > 99:
        qty = 1

    # ambil detail produk
    prod = s_get_product_tenant_by_id(ctx["user_id"], ctx["id_cabang"], id_barang)
    if prod == {}:
        return redirect("/order/menu")

    nama_barang = prod["products"]["nama_barang"]
    harga = int(prod["products"]["harga"])
    id_satuan = prod["products"]["id_satuan"]
    ppn = prod["products"]["ppn"]

    # cari apakah item sudah ada di cart
    found = False
    for item in cart:
        if item["id_barang"] == id_barang:
            item["qty"] += qty
            # untuk sekarang: catatan overwrite (simple dulu)
            item["catatan"] = catatan
            found = True
            break

    # kalau belum ada → append item baru
    if not found:
        cart.append({
            "id_barang": id_barang,
            "nama_barang": nama_barang,
            "harga": harga,
            "qty": qty,
            "catatan": catatan,
            "id_satuan": id_satuan,
            "ppn": int(ppn)
        })

    # simpan balik ke session
    session["cart"] = cart


    # balik ke menu
    return redirect("/order/menu")

@order_bp.route("/order/menu")
def order_menu():
    """Render main menu page with products and cart summary."""
    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400


    user_id = ctx["user_id"]
    id_cabang = ctx["id_cabang"]
    no_meja = ctx["no_meja"]
    branch_img = ctx["branch_img"]

    branch_data = s_get_tenant_branch_by_id(user_id, id_cabang)
    products_data = get_product_tenant(user_id, id_cabang)

    cart = session.get("cart", [])
    cart_count = sum(item["qty"] for item in cart)

    history = session.get("order_history", [])
    history_count = len(history)

    return render_template(
        "customer/order.html",
        branch=branch_data,
        products=products_data["products"],
        kategori=products_data["kategori"],
        no_meja=no_meja,
        cart_count=cart_count,
        history_count=history_count,
        branch_img=branch_img
    )

@order_bp.route("/order/cart")
def order_cart():
    """Render cart page with totals."""
    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400

    cart = session.get("cart", [])
    customer = session.get("customer")
    total = sum(((item.get("harga") or 0) + (item.get("ppn") or 0)) * int(item.get("qty") or 0) for item in cart)

    return render_template(
        "customer/cart.html",
        cart=cart,
        total=total,
        no_meja=ctx["no_meja"],
        customer=customer
    )

@order_bp.route("/order/submit-customer", methods=["POST"])
def submit_customer():
    """Create order, request payment session, and redirect to payment link."""
    
    # =========================
    # CONTEXT & CART
    # =========================
    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400

    cart = session.get("cart")
    if not cart:
        return redirect("/order/menu")

    # =========================
    # CUSTOMER INPUT
    # =========================
    email = (request.form.get("email") or "").strip().lower()
    whatsapp = (request.form.get("whatsapp") or "").strip()

    if not email or not whatsapp:
        return redirect("/order/cart")

    customer = {
        "email": email,
        "whatsapp": whatsapp
    }
    session["customer"] = customer

    tenant_info = get_tenant_credential_by_id(ctx["user_id"])
    is_demo = tenant_info["is_demo"]

    

    # =========================
    # CREATE ORDER (DB)
    # =========================
    try:
        order_id, order_number, total = create_order(ctx, cart, customer, is_demo)
    except Exception as e:
        # return gagal
        return render_template(
            "customer/payment_error.html",
            message="Failed to create order. Please try again shortly."
        ), 500
        
    # =========================
    # REQUEST INVOICE XENDIT
    # =========================
    from module.payment.payment_service import request_inv_xendit

    try:
        payment_env = "SANDBOX" if is_demo else "PROD"

        # pilih API key berdasarkan env payment (demo => sandbox)
        if payment_env == "SANDBOX":
            api_key = (
                current_app.config.get("XENDIT_API_KEY_TEST")
            )
        else:
            api_key = (
                current_app.config.get("XENDIT_API_KEY_PROD")
            )

        if not api_key:
            raise Exception("Xendit API key is not configured")
        

        # redirect URL (bisa dioverride via config)
        success_url = "https://" + current_app.config.get("BASE_URL") + "/order/history"
        failure_url = "https://" + current_app.config.get("BASE_URL") + "/order/history"

        inv = request_session_xendit(
            order_number=order_number,
            amount=int(total),
            customer_email=customer["email"],
            api_key=api_key,
            success_url=success_url,
            failure_url=failure_url,
        )

        # validasi minimal response
        if not inv.get("payment_link_url") or not inv.get("payment_session_id"):
            raise Exception("Invalid Xendit invoice response")

        # simpan data invoice ke order
        update_order_qris(
            order_id=order_id,
            qris_id=inv.get("payment_session_id"),
            qris_unique_id=0,
            qris_url=inv.get("payment_link_url"),
            expired_at=inv.get("expires_at") 
        )
        # update_order_qris(
        #     order_id=order_id,
        #     qris_id=inv.get("id"),
        #     qris_unique_id=0,
        #     qris_url=inv.get("invoice_url"),
        #     expired_at=inv.get("expiry_date") 
        # )
        
    except Exception as e:
        return render_template(
            "customer/payment_error.html",
            message="Failed to create payment invoice. Please try again."
        ), 500

    # =========================
    # SAVE HISTORY
    # =========================
    history = session.get("order_history", [])
    history.append({
        "order_id": order_id,
        "order_number": order_number
    })
    session["order_history"] = history

    # =========================
    # CLEAN CART
    # =========================
    session.pop("cart", None)
    session["active_order_number"] = order_number

    send_order_created_email(order_number)

    # =========================
    # REDIRECT TO PAYMENT
    # =========================
    return redirect(inv.get("payment_link_url"))

@order_bp.route("/order/payment/<order_number>")
def order_payment_detail(order_number):
    """Render payment page for pending orders."""

    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400

    order = get_order_by_number(order_number)
    if not order:
        return 'error'

    if order["user_id"] != ctx["user_id"] or order["id_cabang"] != ctx["id_cabang"]:
        return "Forbidden", 403
    
    status = map_order_status(order)
    if status == "paid":
        return redirect(f"/order/status/{order_number}")

    # Kalau EXPIRED → balik ke menu
    if status == "expired":
        return redirect("/order/menu")

    # if status pending
    WIB = timezone(timedelta(hours=7))
    expired_at = order["qris_expired_at"]

    # kalau naive, anggap UTC
    if expired_at and expired_at.tzinfo is None:
        expired_at = expired_at.replace(tzinfo=timezone.utc)

    expired_at_wib = expired_at.astimezone(WIB) if expired_at else None

    return render_template(
        "customer/payment.html",
        order_number=order["order_number"],
        unique_id=order["qris_unique_id"],
        total=order["total"],
        qris_url=order["qris_url"],
        expired_at=expired_at_wib
    )

@order_bp.route("/order/status/<order_number>")
def order_payment_status(order_number):
    """Render payment status page based on QRIS status."""

    payment, status = check_qris_payment_status(order_number)

    if status == "ORDER_NOT_FOUND":
        return "Order not found", 404

    if status == "QRIS_NOT_FOUND":
        return "QRIS not available yet", 400

    return render_template(
        "customer/payment_status.html",
        order_number=order_number,
        payment=payment,
        status=status
    )

@order_bp.route("/webhook/qrispy", methods=["POST"])
def qrispy_webhook():
    """Handle QRISPY webhook for payment received events."""

    # print("HEADERS:", dict(request.headers))
    # print("RAW BODY:", request.data)

    signature = request.headers.get("X-Qrispy-Signature")
    payload = request.get_json(silent=True)

    # print("SIGNATURE:", signature)
    # print("PAYLOAD:", payload)

    if not payload:
        return jsonify({"error": "Invalid payload"}), 400

    secret = current_app.config.get("QRISPY_WEBHOOK_SECRET")

    raw_body = request.data  # bytes mentah
    if not verify_qrispy_signature(raw_body, signature, secret.strip()):
        return jsonify({"error": "Invalid signature"}), 403

    event = payload.get("event")
    data = payload.get("data", {})

    # Kita hanya peduli payment.received
    if event != "payment.received":
        return jsonify({"status": "ignored"}), 200

    order_number = data.get("payment_reference")
    paid_at = data.get("paid_at")

    if not order_number:
        return jsonify({"error": "Missing payment_reference"}), 400

    order = get_order_by_number(order_number)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    # Idempotent: kalau sudah PAID, skip
    if order["status_pembayaran"] == 1:
        return jsonify({"status": "already_paid"}), 200

    # Update status pembayaran
    update_order_payment_status(
        order_id=order["id_order"],
        status_pembayaran=1,
        paid_at=paid_at
    )

    return jsonify({"status": "ok"}), 200

@order_bp.route("/order/history")
def order_history():
    """Render order history from session."""
    ctx = session.get("order_context")
    if not ctx:
        return render_template("customer/need_scan.html"), 400

    history = session.get("order_history", [])
  
    orders = []
    for h in history:
        order = get_order_by_number(h["order_number"])
        if order:
            order["status"] = map_order_status(order)
            orders.append(order)
    return render_template(
        "customer/order_history.html",
        orders=orders
    )

@order_bp.route("/order/detail/<order_number>")
def order_detail(order_number):
    """Render order detail and items."""

    # ctx = session.get("order_context")
    # if not ctx:
    #     return render_template("customer/need_scan.html"), 400

    order = get_order_by_number(order_number)
    if not order:
        return "Order not found", 404

    # validasi milik tenant
    # if order["user_id"] != ctx["user_id"] or order["id_cabang"] != ctx["id_cabang"]:
    #     return "Forbidden", 403

    items = get_order_items(order["id_order"])

    status = map_order_status(order)

    return render_template(
        "customer/order_detail.html",
        order=order,
        items=items,
        status=status
    )

@order_bp.route("/order/cart/remove", methods=["POST"])
def remove_cart_item():
    """Remove item from session cart."""

    cart = session.get("cart", [])
    id_barang = request.form.get("id_barang")

    if not id_barang or not cart:
        return redirect("/order/cart")

    # filter item yg TIDAK dihapus
    new_cart = [
        item for item in cart
        if str(item.get("id_barang")) != str(id_barang)
    ]

    session["cart"] = new_cart

    return redirect("/order/cart")

@order_bp.route("/webhook/xendit", methods=["POST"])
def xendit_webhook():
    """Handle Xendit payment webhook and update order status."""

    # =========================
    # HEALTH CHECK (UPTIME KUMA)
    # =========================
    if request.headers.get("X-Health-Check") == "uptime-kuma":
        return jsonify({
            "status": "ok",
            "service": "xendit-webhook",
            "time": datetime.utcnow().isoformat()
        }), 200
    
    # =========================
    # VALIDATE WEBHOOK TOKEN
    # =========================
    callback_token = request.headers.get("X-Callback-Token")
    if not callback_token:
        return jsonify({"error": "Missing callback token"}), 403

    env = None
    for k, v in current_app.config["XENDIT_WEBHOOK_TOKENS"].items():
        if v and callback_token == v:
            env = k
            break

    if not env:
        return jsonify({"error": "Invalid webhook token"}), 403

    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "Invalid JSON"}), 400
    
    data = payload.get("data") or {}

    order_number = data.get("reference_id")

    order = get_order_by_number(order_number)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    
    if order["payment_env"] != env:
        return jsonify({
            "error": "Payment environment mismatch"
        }), 400

    status = payload.get("event")
    paid_at = data.get("updated")

    if status != "payment_session.completed":
        return jsonify({"status": "ignored"}), 200

    if order["status_pembayaran"] == 1:
        return jsonify({"status": "already_paid"}), 200

    dt_wib, tanggal_transaksi = parse_xendit_paid_at_to_wib_date(paid_at)

    update_order_payment_status(
        order_id=order["id_order"],
        status_pembayaran=1,
        paid_at=dt_wib,
        tanggal_transaksi=tanggal_transaksi
    )

    # =========================
    # PUSH TO WS SERVER
    # =========================
    try:
        ws_url = "https://example.com/ws/push/order"
        ws_api_key = current_app.config.get("WS_API_KEY")

        if ws_api_key:
            requests.post(
                ws_url,
                json={
                    "user_id": str(order["user_id"]),
                    "id_cabang": str(order["id_cabang"]),
                    "order_number": order["order_number"]
                },
                headers={
                    "X-API-Key": ws_api_key
                },
                timeout=3
            )

    except Exception as e:
        pass

    return jsonify({"status": "ok"}), 200

    