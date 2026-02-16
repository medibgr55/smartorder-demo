"""
Kitchen routes for SmartOrder (demo/public version).

Provides login, dashboard, processing, printing, polling API, and WS token endpoints
for kitchen/monitoring roles. Sensitive data is not exposed.
"""

from flask import Blueprint, json, render_template, request, redirect, session

from module.akana_bridge.akana_service import BridgeToAkanaError, insert_order_to_akana
from module.auth.auth_service import login
from module.branch.branch_service import s_get_tenant_branch_by_id
from module.order.order_repo import get_order_by_number, get_order_items, get_paid_order_to_proccess, mark_order_printed
from utils.gen_ws_token import generate_ws_token
from utils.auth import has_any_role_kitchen, has_role_kitchen
from utils.auth_guard import kitchen_required
from utils.redis import get_redis

kitchen_bp = Blueprint(
    "kitchen",
    __name__,
    url_prefix="/kitchen"
)

@kitchen_bp.route("/logout")
def kitchen_logout():
    """Logout kitchen session and redirect to login."""
    session.pop("kitchen_user", None)
    return redirect("/kitchen/login")

@kitchen_bp.route("/login", methods=["GET", "POST"])
def kitchen_login_page():
    """Render login page and handle login POST for kitchen roles."""
    if request.method == "POST":
        try:
            result = login(
                email=request.form["email"],
                username=request.form["username"],
                password=request.form["password"],
                kode_cabang=request.form["kode_cabang"]
            )

            if not any(r in ["admin", "kitchen", "monitor"] for r in result["role"]):
                return render_template("role_forbidden.html")

            session["kitchen_user"] = {
                "user_id": result["user_id"],
                "id_user_tenant": result["id_user_tenant"],
                "nama": result["nama"],
                "kode_cabang": request.form["kode_cabang"],
                "id_cabang": result['id_cabang'],
                "roles": result["role"]  
            }

            return redirect("/kitchen")

        except Exception as e:
            return render_template(
                "kitchen/login.html",
                error=str(e),
                email=request.form.get("email"),
                username=request.form.get("username"),
                kode_cabang=request.form.get("kode_cabang")
            )

    return render_template("kitchen/login.html")

@kitchen_bp.route("/")
@kitchen_required("admin", "monitor", "kitchen")
def kitchen_dashboard():
    """Render kitchen dashboard with pending paid orders for the branch."""
    kitchen_user = session.get("kitchen_user")
    user_id = kitchen_user["user_id"]
    id_cabang = kitchen_user["id_cabang"]
    data_cabang = s_get_tenant_branch_by_id(user_id, id_cabang)
    orders = get_paid_order_to_proccess(user_id, id_cabang)

    order_list = []
    for o in orders:
        order_list.append({
            "order_number": o["order_number"],
            "no_meja": o["no_meja"],
            "total": o["total"],
            "created_at": o["created_at"],
            "id_penjualan_akana": o["id_penjualan_akana"]
            # nanti bisa ditambah total_item dari query / subquery
        })
    
    return render_template(
        "kitchen/monitoring.html",
        user=kitchen_user,
        orders=order_list,
        data_cabang=data_cabang
    )


@kitchen_bp.route("/process/<order_number>", methods=["POST"])
@kitchen_required("admin", "kitchen")
def kitchen_process(order_number):
    """Process an order into Akana POS for the current tenant user."""
    kitchen_user = session.get("kitchen_user")
    if not kitchen_user:
        return {"status": "ERROR", "message": "Unauthorized"}, 401

    tenant_user_id = kitchen_user["id_user_tenant"]

    try:
        id_penjualan = insert_order_to_akana(
            order_number=order_number,
            tenant_user_id=tenant_user_id,
        )

        return {
            "status": "OK",
            "message": "Order processed into Akana POS",
            "id_penjualan": id_penjualan
        }

    except BridgeToAkanaError as e:
        return {
            "status": "ERROR",
            "message": str(e)
        }, 400

    except Exception as e:
        return {
            "status": "ERROR",
            "message": str(e)
        }, 500

@kitchen_bp.route("/print/<order_number>")
@kitchen_required("admin", "kitchen")
def kitchen_print(order_number):
    """Render printable receipt view and mark order as printed (idempotent)."""
    order = get_order_by_number(order_number)
    if not order:
        return "Order not found", 404
    
    # 🔒 SUDAH PERNAH DICETAK
    if order.get("printed_at"):
        return render_template(
            "kitchen/already_printed.html",
            order_number=order_number,
            printed_at=order["printed_at"]
        )
    
    items = get_order_items(order["id_order"])
    data_cabang = s_get_tenant_branch_by_id(order["user_id"], order["id_cabang"])

    # update status cetak
    mark_order_printed(order["id_order"])

    return render_template(
        "kitchen/print_struk.html",
        order=order,
        items=items,
        data_cabang=data_cabang
    )

@kitchen_bp.route("/api/orders")
def kitchen_orders_api():
    """Return JSON list of paid orders pending processing for polling UI."""

    kitchen_user = session.get("kitchen_user")
    if not kitchen_user:
        return {"error": "unauthorized"}, 401

    user_id = kitchen_user["user_id"]
    id_cabang = kitchen_user["id_cabang"]

    orders = get_paid_order_to_proccess(user_id, id_cabang)

    data = []
    for o in orders:
        created = o.get("created_at")
        if hasattr(created, "strftime"):
            waktu = created.strftime("%d/%m/%Y %H:%M")
        else:
            waktu = str(created)
        data.append({
            "id_order": o.get("id_order"),
            "order_number": o.get("order_number"),
            "no_meja": o.get("no_meja"),
            "total": int(o.get("total") or 0),
            "waktu": waktu,
            "is_notified": o.get("is_notified"),
            "qris_unique_id": o.get("qris_unique_id"),
            "id_penjualan_akana": o.get("id_penjualan_akana")
        })

    return {"orders": data}


@kitchen_bp.route("/ws/token", methods=["POST"])
@kitchen_required("kitchen", "admin", "monitor")
def generate_kitchen_ws_token():
    """Generate short-lived WS token stored in Redis for kitchen scope."""
    kitchen_user = session.get("kitchen_user")
    if not kitchen_user:
        return {"error": "unauthorized"}, 401

    user_id = kitchen_user["user_id"]
    id_cabang = kitchen_user["id_cabang"]

    redis = get_redis()

    token = generate_ws_token()

    redis_key = f"ws:token:{token}"
    redis.setex(
        redis_key,
        60,  # token hidup 60 detik
        json.dumps({
            "user_id": user_id,
            "id_cabang": id_cabang,
            "used": False,
            "scope": "kitchen_ws"
        })
    )

    return {
        "token": token,
        "expires_in": 60
    }
