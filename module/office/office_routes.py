"""
Office routes for SmartOrder (demo/public version).

Provides dashboard, transactions, export, QR code generation, user management,
and payout (pencairan) endpoints for office/admin roles.
Sensitive data is not exposed in this public demo version.
"""
import base64
import io
from flask import Blueprint, render_template, request, redirect, send_file, session
import qrcode

from module.auth.auth_repo import get_master_role_list, get_role_by_id, get_tenant_user_by_id
from module.auth.auth_service import login, tenant_user_list_get, tenant_user_role_list_get, user_role_add, user_role_delete
from module.branch.branch_repo import get_member_by_name
from module.branch.branch_service import s_get_tenant_branch_by_id, s_get_tenant_branch_by_kode
from module.export.export_service import export_orders_header_csv
from module.office.office_service import get_qr_code_link, pencairan_list_get
from module.order.order_pdf_service import generate_order_pdf
from module.order.order_repo import get_order_by_number, get_order_items, get_orders_office
from module.tenant.tenant_service import get_tenant_db
from utils.auth_guard import office_required
from datetime import date, datetime, timedelta

office_bp = Blueprint("office", __name__, url_prefix="/office")

def _make_qr_png_bytes(data: str) -> bytes:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=20,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()

@office_bp.route("/")
@office_required("admin", "office", "finance")
def dashboard():
    """Redirect office root to transactions page."""
    office_user = session.get("office_user")
    # return render_template(
    #     "office/office_dashboard.html",
    #     user=office_user,
    #     active="dashboard"
    # )
    return redirect("/office/transaksi")


@office_bp.route("/login", methods=["GET", "POST"])
def login_page():
    """Render office login page and handle login POST for office roles."""
    if request.method == "POST":
        try:
            result = login(
                email=request.form["email"],
                username=request.form["username"],
                password=request.form["password"],
                kode_cabang=request.form["kode_cabang"]
            )
            if not any(r in ["admin", "office", "finance"] for r in result["role"]):
                return render_template("role_forbidden.html")
            
            session["office_user"] = {
                "user_id": result["user_id"],
                "id_user_tenant": result["id_user_tenant"],
                "nama": result["nama"],
                "kode_cabang": request.form["kode_cabang"],
                "id_cabang": result['id_cabang'],
                "roles": result["role"]  
            }

            return redirect("/office/")

        except Exception as e:
            return render_template(
                "office/office_login.html",
                error=str(e),
                email=request.form.get("email"),
                username=request.form.get("username"),
                kode_cabang=request.form.get("kode_cabang")
            )

    return render_template("office/office_login.html")
    
@office_bp.route("/logout")
def logout():
    """Logout office session and redirect to login."""
    session.pop("office_user", None)
    return redirect("/office/login")

@office_bp.route("/transaksi")
@office_required("admin", "office", "finance")
def office_transaksi():
    """Render transaction list with filtering and date range validation."""

    def parse_date(value):
        return datetime.strptime(value, "%Y-%m-%d").date()
    
    MAX_RANGE_DAYS = 31
    office_user = session.get("office_user")
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    today = date.today().strftime("%Y-%m-%d")

    # === ambil query param + default ===
    start_date = request.args.get("start_date") or today
    end_date = request.args.get("end_date") or today

    def parse_date(value):
        return datetime.strptime(value, "%Y-%m-%d").date()
    
    if start_date and end_date:
        start = parse_date(start_date)
        end = parse_date(end_date)

    status_pembayaran = request.args.get("status_pembayaran")
    if status_pembayaran in (None, ""):
        status_pembayaran = 1
    else:
        status_pembayaran = int(status_pembayaran)

    akana_sync = request.args.get("akana_sync")
    if akana_sync in (None, ""):
        akana_sync = "synced"

    keyword = request.args.get("keyword")
    if keyword:
        keyword = keyword.strip()

    else:
        keyword = None

    branch = s_get_tenant_branch_by_kode(user_id, kode_cabang=office_user["kode_cabang"])

    if (end - start).days > MAX_RANGE_DAYS:
        return render_template(
            "office/transaksi.html",
            branch=branch,
            user=office_user,
            orders=[],
            filters={
                "start_date": start_date,
                "end_date": end_date,
                "status_pembayaran": status_pembayaran,
                "akana_sync": akana_sync,
                "keyword": keyword
            },
            error="Maximum date range is 31 days",
            active="transaksi",
            total_sum= 0
        ), 400
    
   
    
    # === ambil data ===
    orders = get_orders_office(
        user_id=user_id,
        id_cabang=id_cabang,
        start_date=start_date,
        end_date=end_date,
        status_pembayaran=status_pembayaran if status_pembayaran != 3 else None,
        akana_sync=akana_sync if akana_sync != "all" else None,
        keyword=keyword if keyword else None
    )

    total_sum = 0

    for order in orders:    
        total_sum += (order.get("total") or 0)

    # === render ===
    return render_template(
        "office/transaksi.html",
        branch=branch,
        user=office_user,
        orders=orders,
        filters={
            "start_date": start_date,
            "end_date": end_date,
            "status_pembayaran": status_pembayaran,
            "akana_sync": akana_sync,
            "keyword": keyword
        },
        active="transaksi",
        total_sum=total_sum
    
    )

@office_bp.route("/transaksi/<order_number>")
@office_required("admin", "office", "finance")
def office_transaksi_detail(order_number):
    """Render transaction detail partial for a given order."""

    office_user = session.get("office_user")
    id_cabang = office_user["id_cabang"]

    order = get_order_by_number(order_number)
    if not order or order["id_cabang"] != id_cabang:
        return "<div style='color:#fecaca'>Order not found</div>", 404

    items = get_order_items(order["id_order"])

    return render_template(
        "office/_transaksi_detail.html",
        order=order,
        items=items
    )

@office_bp.route("/transaksi/<order_number>/pdf")
@office_required("admin", "office", "finance")
def office_transaksi_pdf(order_number):
    """Generate and return PDF receipt for a transaction."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]

    order = get_order_by_number(order_number)
    if not order or order["user_id"] != user_id:
        return render_template(
            "office/error.html",
            user=office_user,
            title="Order Not Found",
            message="Order is invalid or not found.",
            back_url="/office/transaksi",
            active="transaksi"
        ), 404

    items = get_order_items(order["id_order"])

    branch = s_get_tenant_branch_by_id(order["user_id"], order["id_cabang"])

    buf = generate_order_pdf(order, items, branch)

    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=f"SO_{order_number}.pdf"
    )

@office_bp.route("/transaksi/export")
@office_required("admin", "office", "finance")
def office_transaksi_export():
    """Export filtered transactions to CSV file."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    # === ambil filter (reuse logic transaksi) ===
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    status_pembayaran = request.args.get("status_pembayaran")
    akana_sync = request.args.get("akana_sync")
    keyword = request.args.get("keyword")


    # normalisasi
    if status_pembayaran not in (None, "3",):
        status_pembayaran = int(status_pembayaran)
    else:
        status_pembayaran = None

    if akana_sync in ("", "all", None):
        akana_sync = None

    orders = get_orders_office(
        user_id=user_id,
        id_cabang=id_cabang,
        start_date=start_date,
        end_date=end_date,
        status_pembayaran=status_pembayaran,
        akana_sync=akana_sync,
        keyword=keyword
    )

    branch = s_get_tenant_branch_by_kode(user_id, kode_cabang=office_user["kode_cabang"])

    if not orders:
        return render_template(
            "office/transaksi.html",
            branch=branch,
            user=office_user,
            orders=[],
            filters={
                "start_date": start_date,
                "end_date": end_date,
                "status_pembayaran": status_pembayaran,
                "akana_sync": akana_sync,
                "keyword": keyword
            },
            error="No data available",
            active="transaksi",
            total_sum= 0
        ), 400

    return export_orders_header_csv(orders)

@office_bp.route("/qrcode", methods=["GET", "POST"])
@office_required("admin", "office")
def office_qrcode():
    """Generate QR code for location (meja) with validation against Akana member."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    meja = ""
    qr_link = None
    qr_b64 = None
    error = None

    # POST hanya validasi lalu redirect (PRG)
    if request.method == "POST":
        meja = (request.form.get("meja") or "").strip()
        if not meja:
            return render_template(
                "office/qrcode.html",
                user=office_user,
                active="qrcode",
                error="Location name is required.",
                meja=meja,
            ), 400

        return redirect(f"/office/qrcode?meja={meja}")

    # GET: generate QR jika ada param meja
    meja = (request.args.get("meja") or "").strip()
    if meja:
        akana_cek = get_member_by_name(meja, get_tenant_db(user_id))
        if not akana_cek:
            error = (
                f"No Akana member found with name '{meja}'. Please create a member with the same name as the location in Akana first."
            )
        else:
            qr_link = get_qr_code_link(
                user_id=user_id,
                id_cabang=id_cabang,
                meja=meja
            )
            png_bytes = _make_qr_png_bytes(qr_link)
            qr_b64 = base64.b64encode(png_bytes).decode("utf-8")

    return render_template(
        "office/qrcode.html",
        user=office_user,
        active="qrcode",
        meja=meja,
        qr_link=qr_link,
        qr_b64=qr_b64,
        error=error
    )

@office_bp.route("/qrcode/download")
@office_required("admin", "office")
def office_qrcode_download():
    """Download generated QR code as PNG file."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    meja = (request.args.get("meja") or "").strip()
    if not meja:
        return "MEJA_REQUIRED", 400

    qr_link = get_qr_code_link(user_id=user_id, id_cabang=id_cabang, meja=meja)
    png_bytes = _make_qr_png_bytes(qr_link)

    return send_file(
        io.BytesIO(png_bytes),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"QR_lokasi_{meja}.png"
    )

@office_bp.route("/users")
@office_required("admin")
def office_users():
    """Render user management page with roles mapping."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]

    tenant_db = get_tenant_db(user_id)

    # 1) user dari AKANA
    akana_users = tenant_user_list_get(user_id=user_id, tenant_db=tenant_db)

    # 2) role mapping dari SmartOrder
    role_rows = tenant_user_role_list_get(user_id=user_id)

    # bikin map: tenant_user_id -> list role objects {id, name}
    roles_map = {}
    for r in role_rows:
        tid = r["tenant_user_id"]
        roles_map.setdefault(tid, {})
        roles_map[tid][r["role_id"]] = r["role_name"]

    # bentuk view model
    users_vm = []
    for u in akana_users:
        tid = u["id_user"]  # ini tenant_user_id
        users_vm.append({
            "tenant_user_id": tid,
            "nama": u["nama"],
            "id_row_cabang": u["id_row_cabang"],
            "keterangan": u.get("keterangan"),
            "semua_cabang": bool(u.get("semua_cabang")),
            "nama_cabang": u.get("nama_cabang"),
            "roles": [
                {"id": rid, "name": rname}
                for rid, rname in roles_map.get(tid, {}).items()
            ],
        })

    # opsional: sort biar rapih
    users_vm.sort(key=lambda x: (x["nama"] or "").lower())


    return render_template(
        "office/users.html",
        user=office_user,
        active="users",
        users=users_vm
    )

@office_bp.route("/users/role/revoke", methods=["POST"])
@office_required("admin")
def office_user_role_revoke():
    """Revoke a role from a tenant user."""
    data = request.json or {}

    # =========================
    # VALIDASI PAYLOAD
    # =========================
    try:
        tenant_user_id = int(data.get("tenant_user_id"))
        role_id = int(data.get("role_id"))
    except (TypeError, ValueError):
        return {"message": "Invalid payload"}, 400

    office_user = session["office_user"]
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    # =========================
    # AMBIL TENANT USER (AKANA)
    # =========================
    tenant_db = get_tenant_db(user_id)
    tenant_user = get_tenant_user_by_id(tenant_user_id, tenant_db)

    if not tenant_user:
        return {"message": "User not found"}, 404
    id_cabang = tenant_user["id_row_cabang"]
    # user_id=user_id,
    #         tenant_user_id=tenant_user_id,
    #         role_id=role_id,
    #         id_row_cabang=id_cabang


    # 🔒 PROTECT SYSTEM USER
    if tenant_user["nama"].lower() == "admin":
        return {"message": "Admin user role cannot be modified"}, 403

    # =========================
    # VALIDASI ROLE
    # =========================
    role = get_role_by_id(role_id)
    if not role:
        return {"message": "Invalid role"}, 400

    # =========================
    # DELETE ROLE
    # =========================
    try:
        affected = user_role_delete(
            user_id=user_id,
            tenant_user_id=tenant_user_id,
            role_id=role_id,
            id_row_cabang=id_cabang
        )
    except Exception as e:
        return {"message": str(e)}, 400

    if affected == 0:
        return {"message": "Role not found or already removed"}, 404

    return {
        "status": "OK",
        "revoked_role": {
            "id": role["role_id"],
            "name": role["role_name"]
        }
    }

@office_bp.route("/users/<int:tenant_user_id>/available-roles")
@office_required("admin")
def office_user_available_roles(tenant_user_id):
    """Return list of roles not yet assigned to tenant user."""
    user_id = session["office_user"]["user_id"]

    tenant_db = get_tenant_db(user_id)

    all_roles = get_master_role_list()
    current_roles = tenant_user_role_list_get(user_id=user_id)

    owned_role_ids = {
        r["role_id"]
        for r in current_roles
        if r["tenant_user_id"] == tenant_user_id
    }

    available = [
        {"id": r["role_id"], "name": r["role_name"]}
        for r in all_roles
        if r["role_id"] not in owned_role_ids
    ]

    return {"roles": available}

@office_bp.route("/users/role/add", methods=["POST"])
@office_required("admin")
def office_user_role_add():
    """Assign a role to a tenant user."""
    data = request.json or {}

    # =========================
    # VALIDASI PAYLOAD
    # =========================
    try:
        tenant_user_id = int(data.get("tenant_user_id"))
        role_id = int(data.get("role_id"))
    except (TypeError, ValueError):
        return {"message": "Invalid payload"}, 400

    office_user = session["office_user"]
    user_id = office_user["user_id"]
    id_cabang = office_user["id_cabang"]

    # =========================
    # AMBIL TENANT USER (AKANA)
    # =========================
    tenant_db = get_tenant_db(user_id)
    tenant_user = get_tenant_user_by_id(tenant_user_id, tenant_db)

    if not tenant_user:
        return {"message": "User not found"}, 404

    # 🔒 PROTECT SYSTEM USER
    if tenant_user["nama"].lower() == "admin":
        return {"message": "Admin user is system protected and cannot be modified"}, 403

    # =========================
    # VALIDASI ROLE
    # =========================
    role = get_role_by_id(role_id)
    if not role:
        return {"message": "Invalid role"}, 400

    # =========================
    # INSERT ROLE
    # =========================
    try:
        new_id = user_role_add(
            user_id=user_id,
            tenant_user_id=tenant_user_id,
            role_id=role_id,
            id_row_cabang=id_cabang
        )
    except Exception as e:
        # biasanya duplicate / constraint
        return {"message": str(e)}, 400

    return {
        "status": "OK",
        "id_user_role": new_id,
        "role": {
            "id": role["role_id"],
            "name": role["role_name"]
        }
    }

@office_bp.route("/pencairan")
@office_required("admin", "finance", "office")
def office_pencairan():
    """Render payout (pencairan) page with summary and date validation."""
    office_user = session.get("office_user")
    user_id = office_user["user_id"]

    MAX_RANGE_DAYS = 7
    today_date = date.today()
    today = today_date.strftime("%Y-%m-%d")
    default_start = (today_date - timedelta(days=7)).strftime("%Y-%m-%d")

    start_date = request.args.get("start_date") or default_start
    end_date = request.args.get("end_date") or today
    status = request.args.get("status")  # clearing / transferred / all
    keyword = request.args.get("keyword")

    def parse_date(value):
        return datetime.strptime(value, "%Y-%m-%d").date()

    start = parse_date(start_date)
    end = parse_date(end_date)

    branch = s_get_tenant_branch_by_kode(user_id, kode_cabang=office_user["kode_cabang"])

    if (end - start).days > MAX_RANGE_DAYS:
        return render_template(
            "office/pencairan.html",
            user=office_user,
            rows=[],
            filters={
                "start_date": start_date,
                "end_date": end_date,
            },
            summary={
                "gross": 0,
                "fee": 0,
                "net": 0,
            },
            error="Maximum date range is 8 days",
            active="pencairan",
            branch=branch
        ), 400

    rows = pencairan_list_get(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        status=status,
        keyword=keyword
    )

    summary = {
        "gross": 0,
        "fee": 0,
        "net": 0,
    }

    for r in rows:
        summary["gross"] += (r.get("total_gross") or 0)
        summary["fee"] += (r.get("fee_platform") or 0)
        summary["net"] += (r.get("total_net") or 0)

    

    return render_template(
        "office/pencairan.html",
        user=office_user,
        rows=rows,
        filters={
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "keyword": keyword
        },
        summary=summary,
        active="pencairan",
        branch=branch
    
    )