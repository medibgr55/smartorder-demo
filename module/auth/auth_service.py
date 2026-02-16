import hashlib
from module.auth.auth_repo import add_user_role, delete_user_role, get_tenant_credential_by_email, get_tenant_credential_by_id, get_tenant_user_by_username, get_tenant_user_list, get_tenant_user_role_by_id, get_tenant_user_role_list
from module.branch.branch_service import s_get_tenant_branch_by_kode


"""
Authentication service layer for SmartOrder (demo/public version).

Provides tenant credential lookup, login validation, and role management helpers.
Sensitive integrations are omitted for demonstration purposes.
"""

class TenantNotFoundError(Exception):
    pass

def get_credential_by_email(email: str) -> dict:
    """
    Fetch tenant credential by email from global database and return as dict.
    Raises TenantNotFoundError if not found.
    """
    row = get_tenant_credential_by_email(email)
    if not row:
        raise TenantNotFoundError(f"Tenant Credential not found for email: {email}")
    
    return dict(row)

def get_credential_by_id(user_id: int) -> dict:
    """
    Fetch tenant credential by user_id from global database and return as dict.
    Raises TenantNotFoundError if not found.
    """
    row = get_tenant_credential_by_id(user_id)
    if not row:
        raise TenantNotFoundError(f"Tenant credential not found for user_id={user_id}")
    
    return dict(row)

def login(email: str, username: str, password: str, kode_cabang: str) -> dict:
    """
    Validate tenant login and resolve branch access and roles.

    Steps:
    1. Resolve tenant credential by email
    2. Resolve tenant user by username
    3. Validate active status and password
    4. Resolve branch by kode_cabang and validate access
    5. Load user roles and return session payload
    """
    cred = get_credential_by_email(email)
    user_id = cred['user_id']

    user = get_tenant_user_by_username(user_id, username)
    if not user:
        raise TenantNotFoundError(f"User tenant not found for name: {username}")
    
    if user['keterangan'] != 'Aktif':
        raise TenantNotFoundError(f"User is inactive") 
    
    stored_hash = user['password']
    password_hash = hashlib.md5(password.encode("utf-8")).hexdigest()
    if stored_hash != password_hash:
        raise TenantNotFoundError(f"Invalid password for user: {username}")

    tenant_cabang = s_get_tenant_branch_by_kode(user_id, kode_cabang)
    if not tenant_cabang:
        raise TenantNotFoundError(f"Tenant Branch not found for kode: {kode_cabang}")
    
    tenant_cabang_id = tenant_cabang['id_row_cabang']

    is_all_branch = user['semua_cabang']
    if not is_all_branch:
        if user['id_row_cabang'] != tenant_cabang_id:
            raise TenantNotFoundError(f"User has no access to branch: {kode_cabang}")

    tenant_user_role = get_tenant_user_role_by_id(user_id, user['id_user'])
    if not tenant_user_role:
        raise TenantNotFoundError(f"User has no role for this branch: {kode_cabang}")
    
    role = []
    for x in tenant_user_role:
        role.append(x['role_name'])

    result = {"nama": user['nama'], "id_user_tenant": user['id_user'], "user_id": user_id, "id_cabang": tenant_cabang_id, "role": role}       

    return result

def tenant_user_list_get(user_id: int, tenant_db: dict) -> list:
    """
    List tenant users for a given tenant database.
    """
    return get_tenant_user_list(user_id, tenant_db)

def tenant_user_role_list_get(user_id: int) -> list:
    """
    List all roles for a given user_id.
    """
    return get_tenant_user_role_list(user_id)

def user_role_add(user_id: int, tenant_user_id: int, role_id: int, id_row_cabang: int) -> int:
    """
    Add role to tenant user if not already assigned. Returns id_user_role.
    """
    user_role = get_tenant_user_role_by_id(user_id=user_id, tenant_user_id=tenant_user_id)
    if user_role:
            for x in user_role:
                if x['role_id'] == role_id:
                    raise Exception(f"User already has this role.")
    
    new_user_role = add_user_role(user_id, tenant_user_id, role_id, id_row_cabang)
    return new_user_role

def user_role_delete(user_id: int, tenant_user_id: int, role_id: int, id_row_cabang: int) -> int:
    """
    Delete role mapping for tenant user. Returns number of affected rows.
    """
    effected_row = delete_user_role(user_id, tenant_user_id, role_id, id_row_cabang)
    return effected_row
    
    
    