from db import global_cursor, tenant_cursor
from module.order.order_repo import get_order_by_number, get_order_items

def insert_order_akana(order_header: dict, order_detail: list, tenant_db: dict, nama_user: str):
    """
    Insert order into Akana POS (tenant database) based on SmartOrder payload.

    This public/demo version assumes sanitized data and omits any external integrations.
    It writes item details and header into POS tables, then updates the global order with sync info.
    """
    id_penjualan = None

    with tenant_cursor(tenant_db) as cur:
        tgl = order_header['tanggal_transaksi']
        dt = tgl

        wkt = order_header['paid_at']
        tm = wkt.strftime("%H:%M")

        cur.execute("""SELECT nextval('pos.tr_penjualan_id_penjualan_seq') id_penjualan;""")
        row = cur.fetchone()
        id_penjualan = row['id_penjualan']

        # inser detail
        for item in order_detail:
            
            kode_barang = item['kode_barang']
            qty = item['qty']
            qty_terkecil = qty
            harga = item['harga']
            ppn = item['ppn']
            id_row_cabang = order_header['id_cabang']
            diskon = 0
            ket = item['catatan']
            bayar = True
            id_satuan = item['id_satuan']

            cur.execute("""INSERT INTO pos.tr_item_penjualan
                (id_penjualan, qty, kode_barang, id_satuan, harga, bayar, qty_terkecil, id_row_cabang, diskon, tanggal, ppn, ket)
                VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,[id_penjualan, qty, kode_barang, id_satuan, harga, bayar, qty_terkecil, id_row_cabang, diskon, dt, ppn, ket])
        
        # insert header   
        pengiriman = order_header['qris_unique_id'] 
        total = order_header['total'] + pengiriman
        diskon = 0
        id_member = order_header['id_member']
        id_row_cabang = order_header['id_cabang']
        diskon = 0
        id_trans = order_header['id_trans']
        tgl_penjualan= dt
        status_bayar = 'tunai'
        sudah_bayar = True
        
        waktu = tm
        kasir = nama_user
        akun_kas = 1999
        ppn = 0
        tgl_input = tgl
        bayar1 = total
        kembali = 0
        bayar2 = 0

        cur.execute( """
            INSERT INTO pos.tr_penjualan
            (id_penjualan, total, id_member, id_row_cabang, diskon, id_trans, tgl_penjualan, status_bayar, sudah_bayar, pengiriman, akun_kas, kasir, waktu, tgl_input, ppn, bayar1, kembali, bayar2)
            VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) returning id_penjualan;
        """,[id_penjualan, total, id_member, id_row_cabang, diskon, id_trans, tgl_penjualan, status_bayar, sudah_bayar, pengiriman, akun_kas, kasir, waktu, tgl_input, ppn, bayar1, kembali, bayar2 ])
     
        
    # update sync_at     
    with global_cursor() as cur:
        cur.execute(""" 
            UPDATE order_header
            SET sync_at = NOW(),
            id_penjualan_akana = %s
            WHERE id_order = %s
        """, [id_penjualan, order_header['id_order']])

    return id_penjualan


def get_order_on_akana(id_trans: str, tenant_db: dict):
    """
    Fetch Akana POS sales record by transaction id (id_trans) from tenant database.
    Returns a single row containing id_penjualan or None if not found.
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
            SELECT id_penjualan
            FROM pos.tr_penjualan
            WHERE id_trans = %s
        """, (id_trans,))
        return cur.fetchone()
       


