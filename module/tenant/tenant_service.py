"""
Tenant service layer for SmartOrder (demo/public version).

Provides helper to resolve tenant database connection configuration
based on a user_id. Sensitive credentials are retrieved from the
central auth repository and not stored in this module.
"""

from module.auth.auth_repo import get_tenant_credential_by_id
class TenantNotFoundError(Exception):
    pass


def get_tenant_db(user_id: int) -> dict:
    """Return tenant database connection info for the given user_id."""
    row = get_tenant_credential_by_id(user_id)
    if not row:
        raise TenantNotFoundError(f"Tenant DB not found for user_id={user_id}")

    return {
        "db_name": row.get("email"),
        "db_user": row.get("email"),
        "db_password": row.get("kode2")
    }