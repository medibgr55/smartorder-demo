"""
Branch repository layer for SmartOrder (demo/public version).

Provides data access helpers for tenant branches, members, and cash accounts.
"""

from db import global_cursor, tenant_cursor
from module.tenant.tenant_service import get_tenant_db

def get_tenant_branch_list(user_id: int) -> list:
    """
    List all branches for a tenant by user_id from tenant database.
    """
    tenant_db = get_tenant_db(user_id)

    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
            select id_row_cabang, kode_cabang, nama_cabang, alamat, telp , ppn, nilai_ppn
            from pos.ms_cabang mc
            order by kode_cabang """)
        return cur.fetchall()

def get_tenant_branch_img(user_id: int, id_cabang: int) -> dict | None:
    """
    Retrieve branch image/metadata from global database by tenant branch id.
    """
    with global_cursor() as cur:
        cur.execute("""select * from ms_cabang where user_id = %s and tenant_cabang_id = %s""", (user_id, id_cabang))
        return cur.fetchone()


def get_tenant_branch_by_id(user_id: int, id_cabang: int) -> dict | None:
    """
    Retrieve a single tenant branch by id from tenant database.
    """
    tenant_db = get_tenant_db(user_id)

    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
            select id_row_cabang, kode_cabang, nama_cabang, alamat, telp, ppn, nilai_ppn 
            from pos.ms_cabang where id_row_cabang = %s
            """, (id_cabang,))
        return cur.fetchone()
    
def get_tenant_branch_by_kode(user_id: int, kode_cabang: str) -> dict | None:
    """
    Retrieve a single tenant branch by branch code (kode_cabang) from tenant database.
    """
    tenant_db = get_tenant_db(user_id)

    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
            select id_row_cabang, kode_cabang, nama_cabang, alamat, telp 
            from pos.ms_cabang where kode_cabang = %s
            """, (kode_cabang,))
        return cur.fetchone()
    
def get_member_by_name(name: str, tenant_db: dict = None) -> dict | None:
    """
    Retrieve member by name from tenant database (case-insensitive).
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("select * from pos.ms_member where lower(nama) = lower(%s)", (name,))
        return cur.fetchone()

def get_cash_acount_by_name(name: str, tenant_db: dict = None) -> dict | None:
    """
    Retrieve cash account by name from tenant database (case-insensitive).
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("select * from pos.ms_akun where lower(nama) = lower(%s)", (name,))
        return cur.fetchone()
    
def createAccountCashForSmartOrder(tenant_db: dict) -> str:
    """
    Create default cash account for SmartOrder (QRIS) in tenant database if not exists.
    Returns created account number (no_akun).
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
        INSERT INTO pos.ms_akun
        (no_akun, nama, ket, id_group, is_system, is_akun_kas)
        VALUES(%s, %s, %s, %s, %s, %s) returning no_akun""", ['1999', 'QRIS SmartOrder', 'QRIS SmartOrder', 1, 1, True] )
        row = cur.fetchone()
        return row['no_akun']