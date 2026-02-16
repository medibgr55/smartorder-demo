"""
Order repository layer for SmartOrder (demo/public version).

Provides data access helpers for order header/detail, payment status, QRIS, and office queries.
All queries use parameterized statements and avoid sensitive data exposure.
"""

from datetime import datetime
from db import global_cursor
from module.product.prod_service import s_get_product_tenant_by_id
from utils.generate_order_number import generate_id_trans, generate_order_number
from typing import List, Dict, Tuple, Optional

def insert_order_header(
    user_id: int,
    id_cabang: int,
    no_meja: str,
    email: str,
    whatsapp: str,
    total: int,
    id_member: Optional[int],
    payment_env: str
) -> Tuple[int, str]:
    """Insert order header and return (id_order, order_number)."""
    order_number = generate_order_number(user_id)
    now = datetime.now()

    with global_cursor() as cur:
        cur.execute("""
            INSERT INTO order_header
            (
                order_number,
                user_id,
                id_cabang,
                no_meja,
                email,
                whatsapp,
                total,
                status_pembayaran,
                created_at,
                tanggal_transaksi,
                id_trans,
                id_member,
                payment_env
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s,
                0,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id_order, order_number
        """, (
            order_number,
            user_id,
            id_cabang,
            no_meja,
            email,
            whatsapp,
            total,
            now,
            now.date(),
            generate_id_trans(),
            id_member,
            payment_env
        ))

        row = cur.fetchone()
        return row["id_order"], row["order_number"]

def insert_order_detail(id_order: int, items: List[Dict], user_id: int, id_cabang: int) -> int:
    """Insert order detail rows and update header total. Returns computed total."""
    with global_cursor() as cur:
        for item in items:
            prod = s_get_product_tenant_by_id(
                user_id,
                id_cabang,
                item["id_barang"]
            )

            harga = int(prod["products"]["harga"])
            ppn = prod["products"]["ppn"]
            qty = int(item["qty"])
            nama_barang = prod["products"]["nama_barang"]
            id_satuan = prod["products"]["id_satuan"]
            kode_barang = prod["products"]["kode_barang"]


            if qty <= 0 or qty > 99:
                qty = 1

            subtotal = int(item.get("harga") or 0) * int(item.get("qty") or 0)

            cur.execute("""
                INSERT INTO order_detail
                (id_order, id_barang, nama_barang, harga, qty, subtotal, catatan, id_satuan, ppn, kode_barang)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                id_order,
                item["id_barang"],
                nama_barang,
                harga,
                qty,
                subtotal,
                item.get("catatan"),
                id_satuan,
                ppn,
                kode_barang
            ))

        cur.execute("""
            select coalesce(sum((harga + ppn) * qty),0) as total from order_detail where id_order = %s
        """, (id_order,))
        tot = cur.fetchone()
        
        cur.execute("""
            update order_header set total = %s where id_order = %s
        """, (tot["total"], id_order))

        return tot['total']

def update_order_qris(
    order_id,
    qris_id,
    qris_unique_id,
    qris_url,
    expired_at
) -> None:
    """Update QRIS fields for an order."""
    with global_cursor() as cur:
        cur.execute("""
            UPDATE order_header
            SET qris_id = %s,
                qris_unique_id = %s,
                qris_url = %s,
                qris_expired_at = %s
            WHERE id_order = %s
        """, (
            qris_id,
            qris_unique_id,
            qris_url,
            expired_at,
            order_id
        ))

def get_order_by_id(order_id: int) -> Optional[Dict]:
    """Fetch order by id."""
    with global_cursor() as cur:
        cur.execute("""
            SELECT
                id_order,
                order_number,
                user_id,
                id_cabang,
                no_meja,
                email,
                whatsapp,
                total,
                status_pembayaran,
                qris_id,
                qris_unique_id,
                qris_url,
                qris_expired_at,
                created_at
            FROM order_header
            WHERE id_order = %s
        """, (order_id,))

        return cur.fetchone()
    
def get_order_by_date(user_id: int, id_cabang: int, start_date: str, end_date: str) -> List[Dict]:
    """Fetch orders by date range (created_at)."""
    with global_cursor() as cur:
        cur.execute("""
            SELECT
                id_order,
                order_number,
                user_id,
                id_cabang,
                no_meja,
                email,
                whatsapp,
                total,
                status_pembayaran,
                qris_id,
                qris_unique_id,
                qris_url,
                qris_expired_at,
                created_at
            FROM order_header
            WHERE user_id = %s
              AND id_cabang = %s
              AND created_at >= %s::date
              AND created_at < (%s::date + INTERVAL '1 day')
            ORDER BY created_at DESC
        """, (user_id, id_cabang, start_date, end_date))

        return cur.fetchall()

def update_order_payment_status(
    order_id: int,
    status_pembayaran: int,
    paid_at=None,
    tanggal_transaksi=None
) -> None:
    """Update payment status and timestamps."""
    with global_cursor() as cur:
        cur.execute("""
            UPDATE order_header
            SET
                status_pembayaran = %s,
                paid_at = %s,
                tanggal_transaksi = %s,
                updated_at = NOW()
            WHERE id_order = %s
        """, (
            status_pembayaran,
            paid_at,
            tanggal_transaksi,
            order_id
        ))

def get_order_by_number(order_number: str) -> Optional[Dict]:
    """Fetch order by order_number."""
    with global_cursor() as cur:
        cur.execute("""
            SELECT
                id_order,
                user_id,
                id_cabang,
                no_meja,
                order_number,
                email,
                total,
                status_pembayaran,
                qris_url,
                qris_id,
                qris_unique_id,
                qris_expired_at,
                created_at,
                printed_at,
                id_trans,
                id_member,
                id_penjualan_akana,
                whatsapp,
                payment_env,
                tanggal_transaksi,
                paid_at
            FROM order_header
            WHERE order_number = %s
        """, (order_number,))
        return cur.fetchone()
    
def mark_order_qris_failed(order_id: int) -> None:
    """Mark order QRIS payment as failed."""
    with global_cursor() as cur:
        cur.execute("""
            UPDATE order_header
            SET status_pembayaran = -1
            WHERE id_order = %s
        """, (order_id,))

def get_order_items(id_order: int) -> List[Dict]:
    """List order items for an order."""
    with global_cursor() as cur:
        cur.execute("""
            SELECT
                nama_barang,
                harga,
                qty,
                subtotal,
                catatan,
                ppn,
                id_satuan,
                id_barang,
                kode_barang
            FROM order_detail
            WHERE id_order = %s
            ORDER BY nama_barang
        """, (id_order,))
        return cur.fetchall()
    
def get_paid_order_to_process(user_id: int, id_cabang: int) -> List[Dict]:
    """List paid orders pending sync to Akana."""
    with global_cursor() as cur:
        cur.execute("""
            SELECT id_order, user_id, id_cabang, no_meja, email, whatsapp, total, status_pembayaran, created_at, order_number, qris_url, 
                qris_expired_at, qris_id, qris_unique_id, paid_at, printed_at, is_notified, id_penjualan_akana
            FROM order_header where user_id = %s and id_cabang = %s and status_pembayaran = 1 and id_penjualan_akana is null
        """, (user_id, id_cabang))
        return cur.fetchall() 
    
def mark_order_printed(order_id: int) -> None:
    """Mark order as printed and notified."""
    with global_cursor() as cur:
        cur.execute("""
            UPDATE order_header
            SET printed_at = NOW(),
                is_notified = true
            WHERE id_order = %s
        """, (order_id,))

def mark_order_sync_to_akana(order_id: int, id_penjualan_akana: int) -> None:
    """Mark order as synced to Akana with id_penjualan_akana."""
    with global_cursor() as cur:
        cur.execute("""
            UPDATE order_header
            SET sync_at = NOW(),
                id_penjualan_akana = %s
            WHERE id_order = %s
        """, (id_penjualan_akana, order_id))

def get_orders_office(
    user_id,
    id_cabang,
    start_date,
    end_date,
    status_pembayaran=None,
    akana_sync=None,
    keyword=None
) -> List[Dict]:
    """
    Office transaction query using tanggal_transaksi (DATE derived from paid_at).
    Supports optional filters for payment status, Akana sync, and keyword search.
    """

    base_query = """
        SELECT
            id_order,
            order_number,
            user_id,
            id_cabang,
            no_meja,
            email,
            whatsapp,
            total,
            status_pembayaran,
            qris_id,
            qris_unique_id,
            qris_url,
            qris_expired_at,
            created_at,
            tanggal_transaksi,
            id_penjualan_akana,
            sync_at,
            paid_at
        FROM order_header
        WHERE user_id = %s
          AND id_cabang = %s
          AND tanggal_transaksi >= %s
          AND tanggal_transaksi <= %s
    """

    params = [user_id, id_cabang, start_date, end_date]

    if status_pembayaran is not None:
        base_query += " AND status_pembayaran = %s"
        params.append(status_pembayaran)

    if akana_sync == "synced":
        base_query += " AND id_penjualan_akana IS NOT NULL"
    elif akana_sync == "unsynced":
        base_query += " AND id_penjualan_akana IS NULL"

    if keyword and str(keyword).strip():
        kw = f"%{str(keyword).strip()}%"
        cols = ["order_number", "whatsapp", "email", "no_meja"]
        likes = " OR ".join([f"{c} ILIKE %s" for c in cols])
        base_query += f" AND ({likes})"
        params.extend([kw] * len(cols))

    base_query += " ORDER BY tanggal_transaksi DESC, created_at DESC"

    with global_cursor() as cur:
        cur.execute(base_query, params)
        return cur.fetchall()