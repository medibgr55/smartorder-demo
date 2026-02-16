"""
Database utilities for SmartOrder (demo/public version).

Provides helper functions and context managers for connecting to the global
(master) database and tenant-specific databases using psycopg2.
Connections are automatically committed or rolled back using context managers.
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from dotenv import load_dotenv
load_dotenv()

BASE_URL = 'so.medintara.com'

# Global (master) database configuration loaded from environment variables
GLOBAL_DB_CONFIG = {
    "dbname": os.getenv("GLOBAL_DB_NAME"),
    "user": os.getenv("GLOBAL_DB_USER"),
    "password": os.getenv("GLOBAL_DB_PASSWORD"),
    "host": os.getenv("GLOBAL_DB_HOST", "localhost"),
    "port": os.getenv("GLOBAL_DB_PORT", 5432),
}

def get_global_conn() -> psycopg2.extensions.connection:
    return psycopg2.connect(**GLOBAL_DB_CONFIG)

def get_tenant_conn(db_name: str, db_user: str, db_password: str) -> psycopg2.extensions.connection:
    return psycopg2.connect(
        dbname=db_name,
        user=db_user,
        password=db_password,
        host=os.getenv("TENANT_DB_HOST"),
        port=os.getenv("TENANT_DB_PORT"),
    )

@contextmanager
def global_cursor(dict_cursor: bool = True):
    """Yield a cursor for the global database with automatic commit/rollback."""
    conn = get_global_conn()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor if dict_cursor else None)
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

@contextmanager
def tenant_cursor(tenant_db: dict, dict_cursor: bool = True):
    """Yield a cursor for a tenant database using provided credentials."""
    required = {"db_name", "db_user", "db_password"}
    if not required.issubset(tenant_db):
        raise ValueError("Invalid tenant database configuration")

    conn = get_tenant_conn(
        tenant_db["db_name"],
        tenant_db["db_user"],
        tenant_db["db_password"],
    )
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor if dict_cursor else None)
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()