from db import global_cursor, tenant_cursor

def get_tenant_credential_by_email(email: str):
    """
    Retrieve tenant credential from the global database by email.
    Returns a single row containing user and tenant connection info.
    """

    with global_cursor() as cur:
        cur.execute("""
            SELECT user_id, user_name, pswd, email, kode2, kode1, expired_dt::text as dt_expired, is_demo
            FROM public.user_dashboard where email = %s
        """, (email,))

        return cur.fetchone()
    
def get_tenant_credential_by_id(user_id: int):
    """
    Retrieve tenant credential from the global database by user_id.
    Returns a single row containing user and tenant connection info.
    """

    with global_cursor() as cur:
        cur.execute("""
            SELECT user_id, user_name, pswd, email, kode2, kode1, expired_dt::text as dt_expired, is_demo
            FROM public.user_dashboard where user_id = %s
        """, (user_id,))

        return cur.fetchone()

def get_tenant_user_by_username(user_id: int, username: str):
    """
    Resolve tenant user by username using tenant database resolved from global credential.
    Returns a single tenant user row or None.
    """
    cred = get_tenant_credential_by_id(user_id)
    if cred:    
        email = cred['email']
        db_password = cred['kode2']
        tenant_db = {"db_name": email, "db_user": email, "db_password": db_password}

        with tenant_cursor(tenant_db) as cur:
            cur.execute("""
                SELECT nama, id_user, "password", id_row_cabang, keterangan, semua_cabang
                FROM pos.ms_user where nama = %s;
            """, (username,))
            return cur.fetchone()

def get_tenant_user_by_id(tenant_user_id: int, tenant_db: dict):
    """
    Retrieve tenant user by id from tenant database.
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("""
            SELECT nama, id_user, "password", id_row_cabang, keterangan, semua_cabang
            FROM pos.ms_user where id_user = %s;
        """, (tenant_user_id,))
        return cur.fetchone()

def get_tenant_user_role_by_id(user_id: int, tenant_user_id: int):
    """
    Get role mapping for a tenant user in global database.
    """
    with global_cursor() as cur:
        cur.execute("""
            SELECT a.id_user_role, a.user_id, a.tenant_user_id, a.id_row_cabang, a.role_id, a.create_at, b.role_name
            FROM public.ms_user_role a 
            left join public.ms_role b on a.role_id = b.role_id
            where a.user_id = %s and a.tenant_user_id = %s;
        """, (user_id, tenant_user_id))

        return cur.fetchall()

def get_tenant_user_role_list(user_id: int):
    """
    List all role mappings for a given user_id.
    """
    with global_cursor() as cur:
        cur.execute("""
            SELECT a.id_user_role, a.user_id, a.tenant_user_id, a.id_row_cabang, a.role_id, a.create_at, b.role_name
            FROM public.ms_user_role a 
            left join public.ms_role b on a.role_id = b.role_id
            where a.user_id = %s;
        """, (user_id,))

        return cur.fetchall()
    
def get_tenant_user_list(user_id: int, tenant_db: dict):
    """
    List tenant users and their branch information from tenant database.
    """
    with tenant_cursor(tenant_db) as cur:
        cur.execute("""SELECT a.nama, a.id_user, a.id_row_cabang, a.keterangan, a.semua_cabang, b.nama_cabang
            FROM pos.ms_user a 
            left join pos.ms_cabang b on b.id_row_cabang = a.id_row_cabang
            order by nama;""")
        row = cur.fetchall()
        return row
    
def get_master_role_list():
    """
    Retrieve master role list from global database.
    """
    with global_cursor() as cur:
        cur.execute("""
            SELECT role_id, role_name
            FROM public.ms_role order by role_id;
        """)
        return cur.fetchall()

def get_role_by_id(role_id: int):
    """
    Retrieve a single role by role_id from global database.
    """
    with global_cursor() as cur:
        cur.execute("""
            SELECT role_id, role_name
            FROM public.ms_role where role_id = %s order by role_id;
        """, (role_id,))
        return cur.fetchone()

def add_user_role(user_id: int, tenant_user_id: int, role_id: int, id_row_cabang: int):
    """
    Add role mapping for a tenant user.
    Returns the created id_user_role.
    """
    with global_cursor() as cur:
        cur.execute("""
            INSERT INTO public.ms_user_role
                (user_id, tenant_user_id, id_row_cabang, role_id)
            VALUES(%s, %s, %s, %s) returning id_user_role;
        """, (user_id, tenant_user_id, id_row_cabang, role_id))
        row = cur.fetchone()
        return row['id_user_role']
    
def delete_user_role(user_id: int, tenant_user_id: int, role_id: int, id_row_cabang: int):
    """
    Delete role mapping for a tenant user.
    Returns number of rows affected.
    """
    with global_cursor() as cur:
        cur.execute("""
            DELETE FROM public.ms_user_role
            WHERE user_id = %s and tenant_user_id = %s and role_id = %s;
        """, (user_id, tenant_user_id, role_id))
        return cur.rowcount