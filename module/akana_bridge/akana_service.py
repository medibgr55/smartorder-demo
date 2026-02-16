
from module.akana_bridge.akana_repo import get_order_on_akana, insert_order_akana
from module.auth.auth_repo import get_tenant_user_by_id
from module.order.order_repo import get_order_by_number, get_order_items, mark_order_sync_to_akana
from module.tenant.tenant_service import get_tenant_db

class BridgeToAkanaError(Exception):
    pass

def insert_order_to_akana(order_number: str, tenant_user_id: int) -> int:

    """
    Bridge SmartOrder transaction into Akana POS tenant database.

    Steps:
    1. Fetch order header and detail from SmartOrder
    2. Resolve tenant database connection
    3. Check if order already synchronized to Akana
    4. Insert order into Akana POS tables
    5. Return Akana POS transaction id (id_penjualan)

    This public/demo version assumes sanitized data and does not include external integrations.
    """

    # ambil data order di smart order
    order_header = get_order_by_number(order_number)
    if not order_header:
        raise BridgeToAkanaError(f"Order not found: {order_number}")
    
    tenant_db = get_tenant_db(order_header["user_id"])
    if not tenant_db:
        raise BridgeToAkanaError(f"Tenant DB not found for user_id: {order_header['user_id']}")
    
    # cek apakah order sudah pernah sync ke akana
    order_on_akana = get_order_on_akana(order_header["id_trans"], tenant_db)
    if order_on_akana:
        id_penjualan_akana = order_on_akana["id_penjualan"]
        mark_order_sync_to_akana(order_id = order_header["id_order"], id_penjualan_akana = id_penjualan_akana)
        raise BridgeToAkanaError(f"Order already exists in Akana POS (id_penjualan={id_penjualan_akana}). Please refresh Akana sales report.")

    id_order = order_header["id_order"]
    order_detail = get_order_items(id_order)
    if not order_detail:
        raise BridgeToAkanaError(f"Order detail not found: {order_number}")
    
    tenant_user = get_tenant_user_by_id(tenant_user_id, tenant_db)
    if not tenant_user:
        raise BridgeToAkanaError(f"Tenant user not found in Akana POS for user_id: {order_header['user_id']}")
    nama_user = tenant_user['nama']
    
    try:
        id_penjualan_akana = insert_order_akana(order_header, order_detail, tenant_db, nama_user)
    except Exception as e:
        raise BridgeToAkanaError(f"Failed to insert order into Akana POS: {str(e)}")
    
    return id_penjualan_akana