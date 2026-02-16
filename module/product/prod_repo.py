"""
Product repository for SmartOrder (demo/public version).

Provides data access helpers for listing products and fetching product detail
for a given tenant and branch. Uses parameterized queries and avoids sensitive data.
"""

from db import tenant_cursor
from module.branch.branch_repo import get_tenant_branch_by_id
from module.tenant.tenant_service import get_tenant_db
from typing import List, Dict, Optional

QUERY = """ SELECT a.id_row_barang, a.kode_barang, a.nama_barang, a.id_kategori_barang, 
                a.id_satuan, a.id_row_cabang, a.non_stok, a.foto, a.tampil_toko_online,
                b.nama_satuan , c.nama_kategori , coalesce(d.harga::numeric,0) as harga, %s*coalesce(d.harga::numeric,0) as ppn
            FROM pos.ms_barang a
            left join pos.ms_satuan b on b.id_satuan = a.id_satuan 
            left join pos.ms_kategori_barang c on c.id_kategori = a.id_kategori_barang 
            left join pos.tr_harga_barang d on d.id_row_barang = a.id_row_barang and d.id_satuan = a.id_satuan 
            where 1=1 
            and a.tampil_toko_online = true 
            and coalesce(d.harga::numeric,0) > 0 
            and a.id_row_cabang = %s """

ORDER = """
            ORDER BY 
                (a.foto IS NULL OR a.foto = '') ASC,
                a.nama_barang ASC"""

def get_product_list(user_id: int, id_cabang: int) -> List[Dict]:
    """Return list of products for a tenant branch with computed PPN."""
    tenant_db = get_tenant_db(user_id)
    ppn = 0
    tenant_branch = get_tenant_branch_by_id(user_id, id_cabang)
    if tenant_branch and tenant_branch['ppn'] == 1:
        ppn = tenant_branch['nilai_ppn'] / 100

    with tenant_cursor(tenant_db) as cur:
        params = (ppn, id_cabang)
        cur.execute(QUERY + ORDER, params)
        return cur.fetchall()
    
def get_product_by_id(user_id: int, id_cabang: int, id_barang: int) -> Optional[Dict]:
    """Return single product by id for a tenant branch with computed PPN."""
    tenant_db = get_tenant_db(user_id)
    ppn = 0
    tenant_branch = get_tenant_branch_by_id(user_id, id_cabang)
    if tenant_branch and tenant_branch['ppn'] == 1:
        ppn = tenant_branch['nilai_ppn'] / 100

    with tenant_cursor(tenant_db) as cur:
        params = (ppn, id_cabang, id_barang)
        cur.execute(QUERY +  " and a.id_row_barang = %s ", params)
        return cur.fetchone()
