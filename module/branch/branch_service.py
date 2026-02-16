"""
Branch service layer for SmartOrder (demo/public version).

Provides transformation and validation helpers on top of branch repository data.
"""

from module.branch.branch_repo import createAccountCashForSmartOrder, get_cash_acount_by_name, get_member_by_name, get_tenant_branch_by_id, get_tenant_branch_by_kode, get_tenant_branch_list
from module.tenant.tenant_service import get_tenant_db

def s_get_tenant_branch_list(user_id: int) -> list:
    """
    Return a simplified list of tenant branches for API responses.
    """
    branch = get_tenant_branch_list(user_id)
    
    if not branch:
        return []

    branches = []
    for b in branch:
        branches.append(
            {
            "id_cabang": b['id_row_cabang'],
            "kode_cabang": b['kode_cabang'],
            "nama_cabang": b['nama_cabang'],
            "alamat": b['alamat'],
            "telp": b['telp'],
            }
        )
    return branches

def s_get_tenant_branch_by_id(user_id: int, id_cabang: int) -> dict:
    """
    Return a single tenant branch by id as a normalized dict.
    """
    branch = get_tenant_branch_by_id(user_id, id_cabang)
    
    if not branch:
        return {}

    branches = {
            "id_cabang": branch['id_row_cabang'],
            "kode_cabang": branch['kode_cabang'],
            "nama_cabang": branch['nama_cabang'],
            "alamat": branch['alamat'],
            "telp": branch['telp'],
            "ppn": branch['ppn'],
            "nilai_ppn": branch['nilai_ppn']
            }
    return branches

def s_get_tenant_branch_by_kode(user_id: int, kode_cabang: str) -> dict:
    """
    Return a single tenant branch by branch code (kode_cabang).
    """
    branch = get_tenant_branch_by_kode(user_id, kode_cabang)
    
    if not branch:
        return {}       

    return branch

def member_by_name_get(user_id: int, name: str) -> int:
    """
    Resolve member by name and return its id_member from tenant database.
    """
    tenant_db = get_tenant_db(user_id)
    member = get_member_by_name(name, tenant_db)
    if not member:
        raise Exception("Member not found")

    return member['id_member']   

def initAccounCash(user_id: int) -> str | dict:
    """
    Ensure default QRIS SmartOrder cash account exists for tenant.
    Returns created account number (str) or existing account row (dict).
    """
    tenant_db = get_tenant_db(user_id)
    account_cash = get_cash_acount_by_name('QRIS SmartOrder', tenant_db)
    if not account_cash:
        no_akun =  createAccountCashForSmartOrder(tenant_db=tenant_db)
        return no_akun

    if account_cash['is_system'] == 0:
        raise Exception("Invalid QRIS SmartOrder cash account configuration. Please contact support.")

    return account_cash
